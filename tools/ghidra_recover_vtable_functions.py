# Ghidra Jython Script: Recover Vtable-Only-Reachable Functions
# @category STBC
# @description Finds C++ vtables in .rdata/.data, then disassembles and creates a
#   function at every .text target that Ghidra never promoted. Ghidra's auto-analysis
#   does NOT follow .rdata vtable pointers, so any virtual method reached ONLY through a
#   vtable (never via a direct CALL) has no function object: it is invisible to the
#   decompiler, to rename_function_by_address, and to the GhidraMCP bridge.
#
#   This is why the 2026-07-14 renderer census could identify but not NAME ~135 bodies
#   (most of the NiD3DRender vtable, most of the particle system, and the
#   LoadBinary/SaveBinary/GetRTTI/GetType bodies across the NI tree). GhidraMCP 1.4 has
#   no create_function endpoint, so the fix cannot run through the bridge.
#
#   Run from Ghidra Script Manager with stbc.exe loaded.
#   DRY_RUN = True first. Read the report. Then set DRY_RUN = False and re-run.
#
# HOW VTABLES ARE FOUND (this is the crux -- two earlier designs failed here):
#
#   v1 scanned every readable block for runs of "code pointers" and reported 10,073
#   vtables / 172,284 slots. Cause: .reloc IS LITERALLY A TABLE OF ADDRESSES and matches
#   that shape perfectly.
#
#   v2 restricted to .rdata/.data and still reported 34,072 functions to create -- more
#   than the 23,188 functions in the whole binary. Cause: "is this a code pointer" was a
#   bare RANGE CHECK (0x401000..0x860000), and .rdata/.data are full of ints, offsets and
#   struct fields that land in that band by coincidence. The tell was the ratio: only
#   2,608 targets were already functions vs 34,072 that were not. For real vtable slots
#   that ratio is inverted -- Ghidra has already promoted ~18.5k functions, so genuine
#   slots overwhelmingly point at code it already knows about.
#
#   v3 (this one) anchors on a FACT ABOUT THE PROGRAM instead of a guess about bytes:
#   a real vtable is written into an object by a constructor (`MOV [reg], <vtable>`), so
#   its address is REFERENCED FROM EXECUTABLE MEMORY. We take only those addresses as
#   vtable starts, then walk their slots. Targets are additionally checked against a
#   function-prologue whitelist. Precision over recall: a vtable with no ctor xref is
#   missed, and that is the right trade.
#
# See docs/engine/renderer-function-map.md section 12.

from ghidra.app.cmd.disassemble import DisassembleCommand
from ghidra.program.model.symbol import SourceType

# ---------------------------------------------------------------- configuration

# APPLY MODE. Set back to True before committing, so a future invocation of this script
# cannot surprise anyone by writing to the database on first run.
DRY_RUN = False

# Only these blocks are searched for vtables. MSVC emits them into .rdata.
BLOCK_WHITELIST = (".rdata", ".data")

# A vtable start must have >= this many consecutive code-pointer slots.
# NiTPrimitiveArray has a 1-slot vtable, so this WILL miss a few; they are rare and
# must be done by hand. Raising recall here costs precision fast.
MIN_SLOTS = 3

# Hard cap on a single vtable's slot count. NiRender -- the largest in the NI tree -- has
# 55. Game classes run larger but nothing sane approaches this.
#
# This exists because v3 walked each vtable forward until it hit a non-code-pointer, and
# reported 236,675 slots across 1,248 vtables (190 each). The walks were running straight
# through the vtables that follow and re-covering the same ground -- 236,675 slots
# collapsed to just 6,744 distinct targets, which is the fingerprint of exactly that.
#
# The real fix is BOUNDING each walk at the next vtable start (MSVC packs vtables
# contiguously in .rdata, so a vtable ends where the next begins -- and every start is
# code-referenced, so we know where they all are). This cap is the belt to that braces.
MAX_SLOTS = 256

# First byte of a plausible function entry. Includes the odd-looking ones on purpose:
#   0xB8  mov eax, imm32  -- NI's GetRTTI stub is literally `mov eax,<ms_RTTI>; ret`
#   0xC3  ret             -- NiObject slot 11 is a bare no-op `ret`
#   0xC2  ret imm16       -- the empty LinkObject base is `ret 4`
#   0xE9  jmp rel32       -- thunks
# Leaving these out would drop real virtuals; that is not a hypothetical, those exact
# stubs are load-bearing in the NI tree.
PROLOGUE_BYTES = set([
    0x50, 0x51, 0x52, 0x53, 0x54, 0x55, 0x56, 0x57,   # push reg
    0x8B, 0x8D, 0x89,                                  # mov / lea
    0x83, 0x81,                                        # add/sub/cmp imm
    0xB8,                                              # mov eax, imm32  (GetRTTI stub)
    0xA1,                                              # mov eax, moffs32
    0x33, 0x31,                                        # xor
    0x6A, 0x68,                                        # push imm
    0xE9, 0xEB,                                        # jmp (thunk)
    0xC3, 0xC2,                                        # ret / ret imm16
    0xD9, 0xDD,                                        # fld / fstp
    0x0F,                                              # two-byte opcodes
    0xF3,                                              # rep prefix
    0x64,                                              # fs: prefix (SEH prologue)
])

REPORT_PATH = "/tmp/stbc_vtable_recovery_report.txt"

# ---------------------------------------------------------------- helpers

prog = currentProgram
mem = prog.getMemory()
listing = prog.getListing()
af = prog.getAddressFactory()
refmgr = prog.getReferenceManager()
space = af.getDefaultAddressSpace()

_exec_blocks = []
_data_blocks = []
_skipped = []
for b in mem.getBlocks():
    if not b.isInitialized():
        continue
    if b.isExecute():
        _exec_blocks.append(b)
    elif b.isRead():
        if b.getName() in BLOCK_WHITELIST:
            _data_blocks.append(b)
        else:
            _skipped.append(b.getName())


def in_exec(a):
    for b in _exec_blocks:
        if b.contains(a):
            return True
    return False


def code_ptr(val):
    """Return target Address if val lands in an executable block, else None.

    MUST return None (never False) on failure paths -- `False is not None` is True,
    which in v1 smuggled a bool into the target list and crashed getFunctionAt().
    """
    if val is None or val < 0x1000:
        return None
    try:
        a = space.getAddress(val)
    except:
        return None
    return a if in_exec(a) else None


def read_ptr(addr):
    try:
        return mem.getInt(addr) & 0xFFFFFFFF
    except:
        return None


def looks_like_entry(addr):
    try:
        return (mem.getByte(addr) & 0xFF) in PROLOGUE_BYTES
    except:
        return False


def hx(a):
    return "0x%08x" % a.getOffset()


# ---------------------------------------------------------------- phase 0: diagnostics

print("=" * 72)
print("PHASE 0 -- memory map")
print("=" * 72)
for b in _exec_blocks:
    print("  EXEC  %-10s %s .. %s" % (b.getName(), b.getStart(), b.getEnd()))
for b in _data_blocks:
    print("  SCAN  %-10s %s .. %s" % (b.getName(), b.getStart(), b.getEnd()))
print("  skipped: %s" % (", ".join(sorted(set(_skipped))) or "(none)"))

# ---------------------------------------------------------------- phase 1: vtable starts

print("")
print("=" * 72)
print("PHASE 1 -- vtable starts, anchored on constructor xrefs")
print("=" * 72)

# A vtable start = an address in .rdata/.data that (a) is referenced from executable
# memory (some ctor does `MOV [reg], <vtable>`) and (b) begins a run of >= MIN_SLOTS
# code pointers. This is the whole fix: we ask the program where its vtables are
# instead of guessing from byte patterns.
# PASS A -- every dword-aligned data address that code references. These are the
# boundaries: vtable starts, but also plain globals. Collect them ALL first, because a
# vtable's end is the next one's start.
anchors = set()
for b in _data_blocks:
    lo = b.getStart().getOffset()
    hi = b.getEnd().getOffset()
    it = refmgr.getReferenceDestinationIterator(b.getStart(), True)
    while it.hasNext():
        if monitor.isCancelled():
            break
        dest = it.next()
        a = dest.getOffset()
        if a < lo or a > hi or (a & 3):
            continue
        for r in refmgr.getReferencesTo(dest):
            if in_exec(r.getFromAddress()):
                anchors.add(a)
                break

sorted_anchors = sorted(anchors)
anchor_set = anchors

def next_anchor_after(a):
    """First code-referenced address strictly after `a` -- i.e. where this vtable ends."""
    lo_i, hi_i = 0, len(sorted_anchors)
    while lo_i < hi_i:
        mid = (lo_i + hi_i) // 2
        if sorted_anchors[mid] <= a:
            lo_i = mid + 1
        else:
            hi_i = mid
    return sorted_anchors[lo_i] if lo_i < len(sorted_anchors) else None


# PASS B -- walk each anchor's slots, BOUNDED by the next anchor and by MAX_SLOTS.
vtable_starts = []
truncated = []

for b in _data_blocks:
    lo = b.getStart().getOffset()
    hi = b.getEnd().getOffset()
    for a in sorted_anchors:
        if a < lo or a > hi:
            continue
        if monitor.isCancelled():
            break
        stop = next_anchor_after(a)
        limit = hi if stop is None else min(hi, stop)

        slots = []
        p = a
        while p + 4 <= limit and len(slots) < MAX_SLOTS:
            t = code_ptr(read_ptr(space.getAddress(p)))
            if t is None:
                break
            slots.append(t)
            p += 4
        if len(slots) >= MAX_SLOTS:
            truncated.append(space.getAddress(a))
        if len(slots) >= MIN_SLOTS:
            vtable_starts.append((space.getAddress(a), slots))

distinct = set()
for _, sl in vtable_starts:
    distinct.update(sl)

total_slots = sum(len(s) for _, s in vtable_starts)
print("  code-referenced anchors    : %d" % len(anchors))
print("  >>> VTABLES                : %d" % len(vtable_starts))
print("  total slots                : %d" % total_slots)
print("  distinct slot targets      : %d" % len(distinct))
if vtable_starts:
    avg = float(total_slots) / len(vtable_starts)
    print("  mean slots/vtable          : %.1f   (NI classes run 12-55; >100 means runaway)" % avg)
if truncated:
    print("  hit MAX_SLOTS cap          : %d  <-- suspicious, inspect these" % len(truncated))

print("")
print("  10 largest (sanity-check these are real classes, not data arrays):")
for vt, sl in sorted(vtable_starts, key=lambda x: -len(x[1]))[:10]:
    print("    %s  %4d slots" % (hx(vt), len(sl)))

if len(vtable_starts) > 5000:
    print("")
    print("  !! ABORT: %d vtables is implausible (~670 RTTI classes)." % len(vtable_starts))
    if not DRY_RUN:
        raise Exception("Refusing to create functions from an implausible candidate set.")

# ---------------------------------------------------------------- phase 2: triage

print("")
print("=" * 72)
print("PHASE 2 -- triaging slot targets")
print("=" * 72)

already = set()
mid_function = {}
bad_prologue = set()
needs = set()

for t in distinct:
    if getFunctionAt(t) is not None:
        already.add(t)
        continue
    f_in = getFunctionContaining(t)
    if f_in is not None:
        mid_function[t] = f_in
        continue
    if not looks_like_entry(t):
        bad_prologue.add(t)
        continue
    needs.add(t)

print("  already a function        : %d" % len(already))
print("  MID-function (suspects)   : %d" % len(mid_function))
print("  bad prologue (rejected)   : %d" % len(bad_prologue))
print("  >>> NEED CREATION         : %d" % len(needs))

# Health signals.
#
# NOTE -- an earlier version of this script warned when need/already > 1, on the theory
# that "genuine vtable slots mostly point at code Ghidra already knows". THAT REASONING
# WAS WRONG and the gate has been removed. Ghidra discovers functions by following CALL
# instructions; virtuals are exactly the functions that are NEVER called that way. A high
# unpromoted ratio is not contamination -- it IS the finding. (The renderer census found
# ~90% of the NiD3DRender vtable had no Ghidra function; a whole-binary figure near 60%
# is consistent with that.)
#
# The signals that actually discriminate a good run from a contaminated one are the
# STRUCTURAL ones below -- mean slots/vtable, bad-prologue rate, mid-function rate --
# plus the canary check in the header. v2's contamination showed up as 190 slots/vtable,
# not as a bad ratio.
if len(already) > 0:
    print("")
    print("  need/already = %.2f  (a high value is EXPECTED -- Ghidra follows CALLs, and"
          % (float(len(needs)) / float(len(already))))
    print("                       virtuals are never reached by a CALL. Not a red flag.)")

bad_rate = 100.0 * len(bad_prologue) / max(1, len(distinct))
mid_rate = 100.0 * len(mid_function) / max(1, len(distinct))
print("  bad-prologue rate : %.1f%%   (high => slot set contaminated)" % bad_rate)
print("  mid-function rate : %.1f%%   (high => run detection overshooting)" % mid_rate)
if bad_rate > 15.0 or mid_rate > 15.0:
    print("  !! One of these is high. Investigate before applying.")

# ---------------------------------------------------------------- phase 3: create

print("")
print("=" * 72)
print("PHASE 3 -- %s" % ("DRY RUN (nothing written)" if DRY_RUN else "CREATING FUNCTIONS"))
print("=" * 72)

created = []
disasm_failed = []
create_failed = []
ordered = sorted(needs, key=lambda a: a.getOffset())

if not DRY_RUN:
    for t in ordered:
        if monitor.isCancelled():
            break
        if getInstructionAt(t) is None:
            cmd = DisassembleCommand(t, None, True)
            if not cmd.applyTo(prog, monitor) or getInstructionAt(t) is None:
                disasm_failed.append(t)
                continue
        if getFunctionAt(t) is not None:
            continue
        if getFunctionContaining(t) is not None:
            mid_function[t] = getFunctionContaining(t)
            continue
        fn = createFunction(t, None)   # None => Ghidra assigns FUN_<addr>
        if fn is None:
            create_failed.append(t)
        else:
            created.append(t)
    print("  functions CREATED     : %d" % len(created))
    print("  disassembly failed    : %d" % len(disasm_failed))
    print("  createFunction failed : %d" % len(create_failed))
else:
    print("  DRY RUN -- would create %d functions." % len(needs))
    print("  Set DRY_RUN = False and re-run to apply.")

# ---------------------------------------------------------------- report

try:
    fh = open(REPORT_PATH, "w")
    fh.write("STBC vtable-only function recovery (v3, xref-anchored)\n")
    fh.write("mode: %s\n\n" % ("DRY_RUN" if DRY_RUN else "APPLIED"))
    fh.write("vtables              : %d\n" % len(vtable_starts))
    fh.write("distinct slot targets: %d\n" % len(distinct))
    fh.write("already a function   : %d\n" % len(already))
    fh.write("mid-function suspects: %d\n" % len(mid_function))
    fh.write("bad prologue         : %d\n" % len(bad_prologue))
    fh.write("need creation        : %d\n" % len(needs))
    if not DRY_RUN:
        fh.write("CREATED              : %d\n" % len(created))

    fh.write("\n\nVTABLES (start, slot count)\n")
    for vt, sl in sorted(vtable_starts, key=lambda x: x[0].getOffset()):
        fh.write("  %s  %3d slots\n" % (hx(vt), len(sl)))

    fh.write("\n\nCREATED / WOULD CREATE\n")
    for t in ordered:
        fh.write("  %s\n" % hx(t))

    fh.write("\n\nMID-FUNCTION SUSPECTS (slot points INSIDE an existing function --\n")
    fh.write("Ghidra likely merged a real virtual into its neighbour; needs a human)\n")
    for t in sorted(mid_function.keys(), key=lambda a: a.getOffset()):
        f = mid_function[t]
        fh.write("  %s inside %s @ %s\n" % (hx(t), f.getName(), hx(f.getEntryPoint())))

    fh.write("\n\nREJECTED: BAD PROLOGUE (slot value is not a plausible function entry)\n")
    for t in sorted(bad_prologue, key=lambda a: a.getOffset()):
        fh.write("  %s\n" % hx(t))

    fh.close()
    print("")
    print("  report -> %s" % REPORT_PATH)
except Exception, e:
    print("  WARNING: report not written: %s" % e)

print("")
print("Done.")
