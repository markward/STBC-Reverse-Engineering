from pathlib import Path
import pytest

from decomp.tools.binary import Binary
from decomp.tools.ghidra_export import parse_functions
from decomp.tools.demo_align import (
    load_demo, DEMO_MD5, demo_function_addrs, match_functions, hard_obj_boundaries,
)

RETAIL = "/Users/mward/Documents/Projects/bc_dauntless/game/stbc.exe"


@pytest.fixture(scope="module")
def demo():
    return load_demo()


def test_demo_loads_with_its_own_hash(demo):
    assert demo.md5 == DEMO_MD5
    assert demo.text.va == 0x00401000  # same base as retail


def test_demo_is_not_the_retail_binary(demo):
    assert demo.md5 != "214c7978057557d51ba61881e3b4dc8c"
    assert demo.text.vsize != 0x4869F2  # a different link


def test_demo_function_list_present():
    addrs = demo_function_addrs()
    assert len(addrs) > 18000, f"only {len(addrs)} demo functions"
    assert addrs == sorted(addrs)


@pytest.fixture(scope="module")
def matches(demo):
    retail = Binary(RETAIL)
    rfuncs = parse_functions(Path("reference/decompiled"))
    addrs = [f.addr for f in rfuncs]
    tend = retail.text.va + retail.text.vsize
    rf = [(a, (addrs[i + 1] if i + 1 < len(addrs) else tend) - a)
          for i, a in enumerate(addrs)
          if 0x00401000 <= a < 0x005BAD40]      # game band only, keeps the test fast
    return match_functions(retail, demo, rf)


def test_content_matching_yields_many_correspondences(matches):
    """A second link of the same source must produce a large set of byte-content
    matches. If this collapses, the two files are not the same codebase (or the
    fingerprint is broken)."""
    assert len(matches) > 1000, f"only {len(matches)} demo<->retail matches"


def test_hard_boundaries_are_a_small_certain_subset(matches):
    """The delta-changepoint boundaries are GROUND TRUTH but SPARSE: the two
    builds share link order, so the delta changes only where an .obj's size
    diverged. This pins the finding that the demo diff yields a small set of
    certain boundaries, NOT a full ~526-object segmentation."""
    bounds = hard_obj_boundaries(matches, 0x00401000, 0x005BAD40)
    # Dozens, not hundreds — the whole point of the finding.
    assert 5 <= len(bounds) < 120, f"{len(bounds)} boundaries — re-examine the premise"
