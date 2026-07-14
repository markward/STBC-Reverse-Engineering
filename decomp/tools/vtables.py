"""Vtable and adjustor-thunk discovery — .reloc-anchored.

CRITICAL — the game is built /GR- (RTTI OFF). Only 21 MSVC type descriptors
exist in the whole binary and they are all CRT/STL. Consequences:

  * Vtables have NO -4 Complete Object Locator pointer. The vtable symbol IS
    slot 0. Do not skip 4 bytes looking for a COL.
  * Compiling our source with /GR would shift every vtable by 4 bytes and
    nothing in the game would match.

HOW VTABLES ARE FOUND. Two earlier designs of this exact tool failed, and the
failure mode is seductive — DO NOT re-invent them (see the post-mortem in
tools/ghidra_recover_vtable_functions.py):

  v1: scan every readable block for runs of "code pointers".
      -> 10,073 vtables / 172,284 slots. Cause: .reloc IS LITERALLY A TABLE OF
         ADDRESSES and matches that shape perfectly.

  v2: restrict to .rdata/.data, still a bare range check for "is this a code
      pointer".
      -> 34,072 functions to create — MORE THAN EXIST IN THE WHOLE BINARY.
         Cause: .rdata/.data are full of ints, offsets and struct fields that
         land in 0x401000..0x860000 by coincidence.

  v3 (this one): anchor on a FACT ABOUT THE PROGRAM, not a guess about bytes.
      A real vtable is written into an object by its constructor
      (`MOV [reg], <vtable>`), so its address is REFERENCED FROM EXECUTABLE
      MEMORY. Only such addresses are vtable starts.

We recover "referenced from executable memory" OFFLINE, without Ghidra, via
.reloc: every absolute address embedded in code is relocated. Walk the fixups;
for each whose LOCATION is in .text, read the dword there; if it is dword-aligned
and lands in .rdata/.data, it is an anchor.

Each vtable's slot walk is BOUNDED BY THE NEXT ANCHOR. MSVC packs vtables
contiguously, so a vtable ends exactly where the next one begins. Without this
bound the walks run straight through their neighbours (the earlier script saw
236,675 slots collapse to 6,744 distinct targets — the fingerprint of exactly
that bug).

An adjustor thunk (MSVC, non-virtual MI) is:
    83 E9 <imm8>   sub ecx, imm8      (or 81 E9 <imm32> for large adjusts)
    E9 <rel32>     jmp target

Virtual inheritance would instead emit a vtordisp thunk that LOADS the
displacement from memory. There are none — confirmed, and a test guards it.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass

from decomp.tools.binary import Binary

# 2 produces false positives. The proven script uses 3.
MIN_SLOTS = 3
# Belt-and-braces against a runaway walk. NiRender, the largest in the NI tree,
# has 55 slots.
MAX_SLOTS = 256

# First byte of a plausible function entry. The odd-looking ones are here ON
# PURPOSE — leaving them out drops real virtuals:
#   0xB8  mov eax, imm32  -- NI's GetRTTI stub is literally `mov eax,<ms_RTTI>; ret`
#   0xC3  ret             -- NiObject slot 11 is a bare no-op `ret`
#   0xC2  ret imm16       -- the empty LinkObject base is `ret 4`
#   0xE9  jmp rel32       -- thunks
PROLOGUE_BYTES = frozenset([
    0x50, 0x51, 0x52, 0x53, 0x54, 0x55, 0x56, 0x57,   # push reg
    0x8B, 0x8D, 0x89,                                  # mov / lea
    0x83, 0x81,                                        # add/sub/cmp imm
    0xB8, 0xA1,                                        # mov eax, imm32 / moffs32
    0x33, 0x31,                                        # xor
    0x6A, 0x68,                                        # push imm
    0xE9, 0xEB,                                        # jmp (thunk)
    0xC3, 0xC2,                                        # ret / ret imm16
    0xD9, 0xDD,                                        # fld / fstp
    0x0F,                                              # two-byte opcodes
    0xF3,                                              # rep prefix
    0x64,                                              # fs: prefix (SEH prologue)
])


@dataclass(frozen=True)
class Thunk:
    addr: int
    adjust: int
    target: int


def _is_code(b: Binary, va: int) -> bool:
    return b.text.va <= va < b.text.va + b.text.vsize


def _in_rdata_or_data(b: Binary, va: int) -> bool:
    for sec in (b.rdata, b.data):
        if sec.va <= va < sec.va + sec.vsize:
            return True
    return False


def _looks_like_entry(b: Binary, va: int) -> bool:
    try:
        return b.read_va(va, 1)[0] in PROLOGUE_BYTES
    except (ValueError, IndexError):
        return False


def code_anchors(b: Binary) -> set[int]:
    """Dword-aligned .rdata/.data addresses that are embedded in .text.

    Recovered from the .reloc section: every absolute address baked into code is
    relocated, so the fixup list IS the set of code-embedded addresses. This is
    the offline equivalent of Ghidra's "referenced from executable memory".
    """
    reloc = next((s for s in b.sections if s.name == ".reloc"), None)
    if reloc is None:
        raise ValueError("no .reloc section — cannot anchor vtables")

    anchors: set[int] = set()
    off = reloc.raw_ptr
    end = reloc.raw_ptr + min(reloc.raw_size, reloc.vsize)

    while off + 8 <= end:
        page_rva, block_size = struct.unpack_from("<II", b.raw, off)
        if block_size < 8 or off + block_size > end:
            break
        page_va = page_rva + 0x400000
        for i in range((block_size - 8) // 2):
            entry = struct.unpack_from("<H", b.raw, off + 8 + i * 2)[0]
            typ, ofs = entry >> 12, entry & 0xFFF
            if typ != 3:  # IMAGE_REL_BASED_HIGHLOW
                continue
            fixup_va = page_va + ofs
            if not _is_code(b, fixup_va):
                continue  # only fixups located IN CODE tell us what code references
            try:
                target = b.u32_va(fixup_va)
            except ValueError:
                continue
            if target % 4 == 0 and _in_rdata_or_data(b, target):
                anchors.add(target)
        off += block_size

    return anchors


def find_vtables(b: Binary) -> dict[int, list[int]]:
    """vtable VA -> slot targets, in slot order.

    Only code-referenced anchors are considered as starts, and each walk is
    bounded by the next anchor (vtables are packed contiguously by MSVC).
    """
    anchors = sorted(code_anchors(b))
    out: dict[int, list[int]] = {}

    for i, start in enumerate(anchors):
        sec = b.section_for_va(start)
        if sec is None:
            continue
        sec_end = sec.va + min(sec.vsize, sec.raw_size)
        # A vtable ends where the next anchor begins.
        nxt = anchors[i + 1] if i + 1 < len(anchors) else sec_end
        limit = min(sec_end, nxt)

        # Walk slots while the dword is a code pointer, bounded by the next
        # anchor. Do NOT apply the prologue whitelist here — a legitimate slot may
        # point at a function whose first byte is not in PROLOGUE_BYTES, and
        # stopping on that truncates the vtable. The whitelist is for triaging
        # which targets to CREATE (reconcile.py), not for bounding the walk.
        slots: list[int] = []
        va = start
        while va + 4 <= limit and len(slots) < MAX_SLOTS:
            try:
                target = b.u32_va(va)
            except ValueError:
                break
            if not _is_code(b, target):
                break
            slots.append(target)
            va += 4

        if len(slots) >= MIN_SLOTS:
            out[start] = slots

    return out


def find_adjustor_thunks(b: Binary) -> list[Thunk]:
    """Find every `sub ecx, imm ; jmp rel32` MI adjustor thunk in .text that is
    installed in a vtable slot.

    The slot-reference requirement is what kills false positives: a `sub ecx`
    that happens to precede a `jmp` mid-function is never pointed at by a vtable.
    """
    slot_targets: set[int] = set()
    for slots in find_vtables(b).values():
        slot_targets.update(slots)

    out: list[Thunk] = []
    data = b.raw
    for va in sorted(slot_targets):
        off = b.va_to_off(va)
        adjust = None
        jmp_off = None
        # 83 E9 imm8 : sub ecx, imm8
        if data[off] == 0x83 and data[off + 1] == 0xE9:
            adjust = data[off + 2]
            jmp_off = off + 3
        # 81 E9 imm32 : sub ecx, imm32
        elif data[off] == 0x81 and data[off + 1] == 0xE9:
            adjust = struct.unpack_from("<I", data, off + 2)[0]
            jmp_off = off + 6

        if adjust is None or data[jmp_off] != 0xE9:
            continue
        rel = struct.unpack_from("<i", data, jmp_off + 1)[0]
        target = b.off_to_va(jmp_off + 5) + rel
        if _is_code(b, target):
            out.append(Thunk(addr=va, adjust=adjust, target=target))
    return out
