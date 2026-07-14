from pathlib import Path
import pytest

from decomp.tools.binary import Binary
from decomp.tools.ghidra_export import parse_functions
from decomp.tools.vtables import find_vtables


def test_vtable_targets_include_functions_absent_from_export():
    """The load-bearing claim behind reconcile: a large set of vtable slot targets
    are NOT in the Ghidra export (they are the vtable-only virtuals). This is the
    ~3,678-function hole the script measured."""
    b = Binary("/Users/mward/Documents/Projects/bc_dauntless/game/stbc.exe")
    known = {f.addr for f in parse_functions(Path("reference/decompiled"))}
    targets = {t for slots in find_vtables(b).values() for t in slots}
    missing = targets - known
    # The proven script reported 3,678 need-creation. We land in that neighbourhood.
    assert 3000 <= len(missing) <= 4500, f"{len(missing)} vtable-only functions"


def test_getrtti_comdat_is_among_the_missing():
    """0x00458770 (NiObject::GetRTTI) is the canonical vtable-only function — a
    header-inline COMDAT reached only through vtable slots. It must be in the
    missing set, closing the loop with test_ghidra_export."""
    b = Binary("/Users/mward/Documents/Projects/bc_dauntless/game/stbc.exe")
    known = {f.addr for f in parse_functions(Path("reference/decompiled"))}
    targets = {t for slots in find_vtables(b).values() for t in slots}
    assert 0x00458770 in (targets - known)
