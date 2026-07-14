# Create Ghidra Function objects for bodies reachable only through .rdata vtables.
#
# Ghidra's auto-analysis does not follow .rdata vtable pointers, so hundreds of real
# function bodies in stbc.exe have no Function object. decompile_function_by_address and
# rename_function_by_address both fail on them, and GhidraMCP 1.4 has no create_function
# endpoint -- so they cannot be recovered over the MCP bridge at all.
#
# Run from the Ghidra GUI Script Manager (Window -> Script Manager) with stbc.exe open.
# The GUI path edits the same live database the MCP bridge is serving, so new functions
# become visible to MCP immediately. Headless (analyzeHeadless -postScript) also works,
# but Ghidra must be CLOSED first -- the project holds an exclusive lock, and closing it
# kills the MCP bridge.
#
# Two modes, selected by MODE below:
#   "targets" - create + name functions at the explicit TARGETS list. Safe, surgical.
#   "sweep"   - walk .rdata for pointers into .text and create functions at each.
#               High-leverage but unnamed; expect it to recover a large number of bodies.
#
# @category STBC
# @menupath Tools.STBC.Create Vtable Functions

from ghidra.app.cmd.disassemble import DisassembleCommand
from ghidra.app.cmd.function import CreateFunctionCmd
from ghidra.program.model.symbol import SourceType

MODE = "targets"

# Bodies recovered during the 2026-07-14 damage-VFX audit that Ghidra never objectified.
# _INV suffix marks an INVENTED (descriptive) name, not a symbol recovered from the binary.
# See docs/gameplay/damage-vfx-rendering.md.
TARGETS = [
    (0x005AE730, "ShipClass_TestHit_INV"),
    (0x005AED90, "ShipClass_ApplyWeaponHit_INV"),
    (0x00594310, "DamageableObject_TestHit_INV"),
    (0x00594430, "DamageableObject_ApplyWeaponHit_INV"),
    (0x004EA3E0, "ShieldGlowPatch_Update_INV"),
    (0x005927E0, "DamageRefreshJob_Run_INV"),
]


def ensure_function(addr, name=None):
    """Create a Function at addr if absent, then optionally name it.

    Returns one of: "exists", "created", "disassembled+created", "failed".
    """
    existing = getFunctionAt(addr)
    if existing is None:
        # Ghidra may already have decoded the bytes (it emits xrefs from inside these
        # bodies) and simply not wrapped them. Only disassemble if it truly has not.
        if getInstructionAt(addr) is None:
            DisassembleCommand(addr, None, True).applyTo(currentProgram, monitor)
            status = "disassembled+created"
        else:
            status = "created"

        if not CreateFunctionCmd(addr).applyTo(currentProgram, monitor):
            return "failed"
        existing = getFunctionAt(addr)
        if existing is None:
            return "failed"
    else:
        status = "exists"

    if name:
        existing.setName(name, SourceType.USER_DEFINED)
    return status


def run_targets():
    counts = {}
    for ea, name in TARGETS:
        addr = toAddr(ea)
        status = ensure_function(addr, name)
        counts[status] = counts.get(status, 0) + 1
        print("%s  %-44s %s" % (addr, name, status))
    print("\n%s" % counts)


def run_sweep():
    """Walk .rdata; every dword that points into .text is a candidate function entry."""
    mem = currentProgram.getMemory()
    rdata = mem.getBlock(".rdata")
    text = mem.getBlock(".text")
    if rdata is None or text is None:
        print("ERROR: could not find .rdata / .text blocks")
        return

    listing = currentProgram.getListing()
    created = 0
    skipped_existing = 0
    skipped_interior = 0
    failed = 0

    addr = rdata.getStart()
    end = rdata.getEnd()
    while addr.compareTo(end) < 0:
        try:
            value = mem.getInt(addr)
        except:
            addr = addr.add(4)
            continue

        # getInt is signed; mask back to a 32-bit address value.
        target = toAddr(value & 0xFFFFFFFF)

        if text.contains(target):
            if getFunctionAt(target) is not None:
                skipped_existing += 1
            elif listing.getFunctionContaining(target) is not None:
                # Interior of an existing function -- creating here would carve a bogus
                # entry point out of a body Ghidra already understands.
                skipped_interior += 1
            else:
                if ensure_function(target) == "failed":
                    failed += 1
                else:
                    created += 1
                    print("created %s" % target)

        addr = addr.add(4)

    print(
        "\nsweep: created=%d  already_functions=%d  interior_skipped=%d  failed=%d"
        % (created, skipped_existing, skipped_interior, failed)
    )


if MODE == "targets":
    run_targets()
elif MODE == "sweep":
    run_sweep()
else:
    print("ERROR: unknown MODE %r" % MODE)
