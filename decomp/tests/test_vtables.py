import pytest
from decomp.tools.binary import Binary
from decomp.tools.vtables import code_anchors, find_vtables, find_adjustor_thunks

STBC = "/Users/mward/Documents/Projects/bc_dauntless/game/stbc.exe"


@pytest.fixture(scope="module")
def b():
    return Binary(STBC)


@pytest.fixture(scope="module")
def vts(b):
    return find_vtables(b)


def test_reloc_anchors_are_found(b):
    """Anchors = dword-aligned .rdata/.data addresses embedded in .text, recovered
    from .reloc. This is the offline equivalent of 'referenced from executable
    memory' — the ctor's `MOV [reg], <vtable>`."""
    anchors = code_anchors(b)
    assert len(anchors) > 2000, f"only {len(anchors)} anchors — .reloc parse is wrong"
    assert all(a % 4 == 0 for a in anchors)


def test_vtable_count_is_hundreds_not_thousands(vts):
    """The working xref-anchored Ghidra script found 730 vtables. Our independent
    .reloc-anchored method finds ~626 — the same order of magnitude, NOT the
    thousands that the v1/v2 failures produced (10,073 / implied 34,072).

    The exact count differs by a segmentation nuance, not a coverage gap: our
    distinct-slot-target count is actually HIGHER than the script's (see
    test_slot_target_count), so we capture more slot content but group it into
    slightly fewer/longer vtables (we merge where the script splits at a global
    sitting between two vtables). The precise convergence evidence is the
    distinct-target count and the 17 adjustor thunks, asserted separately.
    """
    assert 550 <= len(vts) <= 820, (
        f"found {len(vts)} vtables; expected ~626-730. A count in the thousands "
        "means the anchoring is broken (v1/v2 failure reproduced)."
    )


def test_no_complete_object_locator(b, vts):
    """The game is built /GR- (RTTI off). There is no -4 COL pointer, so slot 0
    of every vtable must be a real .text function, not a .rdata type descriptor."""
    lo, hi = b.text.va, b.text.va + b.text.vsize
    for vt_va, slots in vts.items():
        assert lo <= slots[0] < hi, f"vtable 0x{vt_va:08X} slot 0 is not code"


def test_known_vtables_are_found(vts):
    """Spot-checks from the script's report and the MI recon."""
    assert 0x0088857C in vts          # first big vtable, 24 slots
    assert len(vts[0x0088857C]) == 24
    for secondary in (0x0088B314, 0x0088BC64, 0x0089344C, 0x00896454):
        assert secondary in vts, f"secondary vftable 0x{secondary:08X} missing"


def test_slot_target_count(vts):
    """The script found 6,152 distinct slot targets. We should land close."""
    distinct = {t for slots in vts.values() for t in slots}
    assert 5800 <= len(distinct) <= 6500, f"{len(distinct)} distinct slot targets"


def test_exactly_17_adjustor_thunks(b):
    """MI recon ground truth: 17 thunks, 4 MI classes, zero virtual inheritance."""
    thunks = find_adjustor_thunks(b)
    assert len(thunks) == 17, f"expected 17 adjustor thunks, found {len(thunks)}"


def test_all_thunks_are_constant_displacement(b):
    """Virtual inheritance would need vtordisp thunks that LOAD the displacement
    from memory. Every thunk here is a constant `sub ecx, imm`. If this ever
    fails, virtual inheritance exists and the decomp gets much harder."""
    thunks = find_adjustor_thunks(b)
    assert all(t.adjust > 0 for t in thunks)
    assert sorted({t.adjust for t in thunks}) == [0x08, 0x20, 0x28, 0x108]
