"""Cross-reference the STBC demo build against retail by masked-content matching.

The demo (./stbcdemo/stbc.exe, md5 127cc1c…, linked 2002-02-09) is a second
independent link of the same source tree as retail (214c7978…, 2002-04-09).

FINDING (2026-07-14): a second link does NOT reveal .obj boundaries here, because
the two builds share link order. Matched functions show a piecewise-constant
(demo_addr - retail_addr) delta that changes ONLY where an .obj's size diverged
between the two builds — ~24 points in the game band, not ~526. Those changepoints
ARE genuine .obj boundaries (a size change can only occur at one), but they are a
small subset. Full .obj reconstruction needs the PDB.

What this module DOES deliver and persist:
  * a verified demo<->retail function correspondence (masked-content match)
  * the set of hard .obj boundaries (delta changepoints)

See docs/engine/link-order-reconstruction.md.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from capstone import Cs, CS_ARCH_X86, CS_MODE_32

from decomp.tools.binary import Binary

DEMO_PATH = "./stbcdemo/stbc.exe"
DEMO_MD5 = "127cc1cae1169300b600fcaf01730187"
DEMO_FUNCS = Path("decomp/demo_functions.txt")
IMAGE_LO, IMAGE_HI = 0x00401000, 0x00900000

_md = Cs(CS_ARCH_X86, CS_MODE_32)


def load_demo() -> Binary:
    return Binary(DEMO_PATH, require_md5=DEMO_MD5)


def demo_function_addrs() -> list[int]:
    return sorted(
        int(line.split("\t")[0], 16)
        for line in DEMO_FUNCS.read_text().splitlines()
        if line.strip()
    )


def _trim(code: bytes) -> bytes:
    e = len(code)
    while e > 0 and code[e - 1] in (0xCC, 0x90):
        e -= 1
    return code[:e]


def masked_fingerprint(b: Binary, va: int, size: int) -> str | None:
    """md5 of a function's bytes with link-variant fields masked out.

    Masks near-branch rel operands and any 4-byte window whose LE value is an
    in-image absolute address. Two builds of the same function hash identically;
    a function whose code changed does not. Returns None for functions too small
    or that don't cleanly disassemble.
    """
    try:
        code = _trim(b.read_va(va, min(size, 0x4000)))
    except ValueError:
        return None
    if len(code) < 16:
        return None

    out = bytearray(code)
    off = 0
    for insn in _md.disasm(code, va):
        ib, ln = insn.bytes, insn.size
        masked: set[int] = set()
        if ib and ib[0] in (0xE8, 0xE9):                       # call/jmp rel32
            for k in range(ln - 4, ln):
                out[off + k] = 0; masked.add(k)
        elif len(ib) > 1 and ib[0] == 0x0F and 0x80 <= ib[1] <= 0x8F:  # jcc rel32
            for k in range(ln - 4, ln):
                out[off + k] = 0; masked.add(k)
        elif ib and (0x70 <= ib[0] < 0x80 or ib[0] == 0xEB):   # short branch
            out[off + ln - 1] = 0; masked.add(ln - 1)
        for k in range(0, ln - 3):
            if k in masked:
                continue
            v = ib[k] | (ib[k + 1] << 8) | (ib[k + 2] << 16) | (ib[k + 3] << 24)
            if IMAGE_LO <= v < IMAGE_HI:
                for j in range(k, k + 4):
                    out[off + j] = 0
        off += ln
        if off >= len(code):
            break
    if off < 16:
        return None
    return hashlib.md5(bytes([off & 0xFF, (off >> 8) & 0xFF]) + bytes(out[:off])).hexdigest()


def _sizes(addrs: list[int], text_end: int) -> dict[int, int]:
    return {a: (addrs[i + 1] if i + 1 < len(addrs) else text_end) - a
            for i, a in enumerate(addrs)}


def match_functions(retail: Binary, demo: Binary,
                    retail_funcs: list[tuple[int, int]]) -> dict[int, int]:
    """retail addr -> demo addr, for functions with a unique 1:1 masked-content
    match. retail_funcs is [(addr, size)]."""
    daddr = demo_function_addrs()
    dsize = _sizes(daddr, demo.text.va + demo.text.vsize)

    r_by: dict[str, list[int]] = {}
    for a, sz in retail_funcs:
        fp = masked_fingerprint(retail, a, sz)
        if fp:
            r_by.setdefault(fp, []).append(a)
    d_by: dict[str, list[int]] = {}
    for a in daddr:
        fp = masked_fingerprint(demo, a, dsize[a])
        if fp:
            d_by.setdefault(fp, []).append(a)

    out = {}
    for fp, ra in r_by.items():
        da = d_by.get(fp)
        if da and len(ra) == 1 and len(da) == 1:
            out[ra[0]] = da[0]
    return out


def hard_obj_boundaries(matches: dict[int, int], lo: int, hi: int) -> list[int]:
    """Retail addresses where the demo-retail delta changes within [lo,hi).
    Each is a ground-truth .obj boundary (a size divergence can only fall on one)."""
    ms = sorted((r, d) for r, d in matches.items() if lo <= r < hi)
    bounds = []
    for i in range(1, len(ms)):
        if (ms[i][1] - ms[i][0]) != (ms[i - 1][1] - ms[i - 1][0]):
            bounds.append(ms[i][0])
    return bounds
