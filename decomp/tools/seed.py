"""Seed the function inventory from the Ghidra export. Run once."""
from __future__ import annotations

import sys
from pathlib import Path

from decomp.tools.binary import Binary
from decomp.tools.buckets import classify
from decomp.tools.ghidra_export import parse_functions
from decomp.tools.inventory import Inventory

STBC = "/Users/mward/Documents/Projects/bc_dauntless/game/stbc.exe"
DECOMP_DIR = Path("reference/decompiled")
DB = Path("decomp/inventory.db")


def seed_inventory(binary_path=STBC, decomp_dir=DECOMP_DIR, db_path=DB) -> Inventory:
    b = Binary(binary_path)  # md5-guarded
    funcs = parse_functions(decomp_dir)
    inv = Inventory(db_path)
    inv.create_schema()

    text_end = b.text.va + b.text.vsize
    for i, f in enumerate(funcs):
        # Size = gap to the next function. Approximate (alignment padding is
        # included) but good enough for triage and ordering.
        nxt = funcs[i + 1].addr if i + 1 < len(funcs) else text_end
        size = max(0, nxt - f.addr)
        bucket, module = classify(f.addr)
        # Buckets we will never hand-write get status 'not_ours' so they are
        # excluded from the progress denominator.
        status = "not_ours" if bucket in ("crt", "swig", "python", "gamespy") else "todo"
        inv.upsert_function(
            addr=f.addr, name=f.name, size=size,
            bucket=bucket, module=module, status=status,
        )
    return inv


if __name__ == "__main__":
    inv = seed_inventory()
    print(f"seeded {inv.count()} functions into {DB}")
    for bucket, n in sorted(inv.count_by_bucket().items(), key=lambda kv: -kv[1]):
        print(f"  {bucket:12s} {n:6d}")
    todo = sum(n for bkt, n in inv.count_by_bucket().items() if bkt in ("game", "tg", "netimmerse"))
    print(f"\nfunctions we owe: {todo}")
    sys.exit(0)
