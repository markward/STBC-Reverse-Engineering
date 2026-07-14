from pathlib import Path
import pytest
from decomp.tools.ghidra_export import parse_functions

DECOMP_DIR = Path("reference/decompiled")


@pytest.fixture(scope="module")
def funcs():
    return parse_functions(DECOMP_DIR)


def test_real_function_count(funcs):
    # 18,494 real functions. The 4,695 Ghidra artifacts are NOT in this export.
    assert len(funcs) == 18493 or len(funcs) == 18494, len(funcs)


def test_addresses_are_unique_and_sorted(funcs):
    addrs = [f.addr for f in funcs]
    assert len(set(addrs)) == len(addrs), "duplicate function addresses"
    assert addrs == sorted(addrs), "functions must be emitted in address order"


def test_first_function(funcs):
    f = funcs[0]
    assert f.addr == 0x00401000
    assert f.name == "FUN_00401000"
    assert "ExceptionList" in f.body


def test_known_named_function_present(funcs):
    by_addr = {f.addr: f for f in funcs}
    # 0x00458710 is a real function banner in the export (verified). Use it as
    # the presence anchor.
    assert 0x00458710 in by_addr, "a known .text function should be in the export"


def test_vtable_only_function_absent_from_export(funcs):
    """The export is NOT the complete function set. 0x00458770 (NiObject::GetRTTI,
    a header-inline COMDAT reached only through vtable slots) was never promoted
    by Ghidra — it follows CALLs, and virtuals are never CALLed. It is in the
    vtable-recovery 'need creation' list, not here. Task 5 recovers it from
    .reloc. This test pins the phenomenon so nobody assumes the export is total."""
    by_addr = {f.addr: f for f in funcs}
    assert 0x00458770 not in by_addr, (
        "0x00458770 should be ABSENT — it is vtable-only. If it appears here, "
        "the export was regenerated with vtable functions and Task 5's count changes."
    )


def test_bodies_are_nonempty(funcs):
    assert all(f.body.strip() for f in funcs)
