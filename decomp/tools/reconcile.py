"""Add vtable-only-reachable functions to the inventory.

Ghidra finds functions by following CALLs. Virtuals are reached ONLY through a
vtable slot, never by a CALL — so Ghidra never promoted them, they have no
decompiled body, and they are missing from reference/decompiled/.

They are real functions and we owe every one of them. This module finds them by
diffing the vtable slot targets against what the Ghidra export knows about, and
inserts the difference into the inventory.
"""
from __future__ import annotations

from pathlib import Path

from decomp.tools.binary import Binary
from decomp.tools.buckets import classify
from decomp.tools.ghidra_export import parse_functions
from decomp.tools.inventory import Inventory
from decomp.tools.vtables import find_vtables

STBC = "/Users/mward/Documents/Projects/bc_dauntless/game/stbc.exe"


def reconcile_vtable_functions(db_path="decomp/inventory.db") -> int:
    """Insert every vtable slot target that the Ghidra export does not know about.
    Returns the number of functions added."""
    b = Binary(STBC)
    known = {f.addr for f in parse_functions(Path("reference/decompiled"))}
    vts = find_vtables(b)

    targets = {t for slots in vts.values() for t in slots}
    missing = sorted(targets - known)

    inv = Inventory(db_path)
    for addr in missing:
        bucket, module = classify(addr)
        status = "not_ours" if bucket in ("crt", "swig", "python", "gamespy") else "todo"
        inv.upsert_function(
            addr=addr,
            name=f"FUN_{addr:08x}",
            size=None,  # unknown: Ghidra never bounded it
            bucket=bucket,
            module=module,
            status=status,
            notes="vtable-only: Ghidra never promoted this; no decompiled body exists",
        )
    return len(missing)


if __name__ == "__main__":
    n = reconcile_vtable_functions()
    inv = Inventory("decomp/inventory.db")
    print(f"added {n} vtable-only functions")
    print(f"inventory now holds {inv.count()} functions")
    for bucket, c in sorted(inv.count_by_bucket().items(), key=lambda kv: -kv[1]):
        print(f"  {bucket:12s} {c:6d}")
