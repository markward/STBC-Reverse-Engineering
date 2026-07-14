from pathlib import Path
import pytest

from decomp.tools.binary import Binary
from decomp.tools.ghidra_export import parse_functions
from decomp.tools.strings import data_xrefs
from decomp.tools.linkorder import build_signal, segment

STBC = "/Users/mward/Documents/Projects/bc_dauntless/game/stbc.exe"
DECOMP_DIR = Path("reference/decompiled")


@pytest.fixture(scope="module")
def signal():
    b = Binary(STBC)
    funcs = parse_functions(DECOMP_DIR)
    xrefs = data_xrefs(b, funcs)
    return build_signal(funcs, xrefs)


def test_signal_covers_a_useful_fraction_of_functions(signal):
    # Not every function references a string. We need enough anchors for the
    # staircase to be meaningful.
    assert len(signal) > 3000, f"only {len(signal)} functions carry .data xrefs"


def _rho(pairs):
    import numpy as np
    a = np.array([x for x, _ in pairs], dtype=float)
    m = np.array([y for _, y in pairs], dtype=float)
    return np.corrcoef(a.argsort().argsort(), m.argsort().argsort())[0, 1]


def test_staircase_validates_link_order_for_netimmerse(signal):
    """The core §5 premise — .text order agrees with .data string order — is TRUE
    where the code is string-rich. NetImmerse is the cleanest witness: the recon
    validated the premise here, and it holds strongly (rho ~0.98)."""
    ni = [(a, m) for a, m in signal if 0x0078CBD0 <= a < 0x00850F70]
    assert len(ni) > 100
    assert _rho(ni) > 0.95, f"NI staircase rho {_rho(ni):.3f} — §5 premise broken"


def test_staircase_is_too_sparse_for_game_obj_reconstruction(signal):
    """The load-bearing NEGATIVE finding (2026-07-14). Game code barely references
    string literals, so the staircase cannot resolve the ~526 game .objs — the
    signal is not there for any estimator to recover. This is WHY per-.obj game
    reconstruction is deferred to the PDB (see demo_align.py for the demo diff,
    which also can't do it). If this ever flips (game becomes string-dense), the
    plan's Task 3 can be revisited."""
    from pathlib import Path as _P
    from decomp.tools.ghidra_export import parse_functions as _pf
    game_total = sum(1 for f in _pf(_P(DECOMP_DIR))
                     if 0x00401000 <= f.addr < 0x005BAD40)
    game_anchored = sum(1 for a, _ in signal if 0x00401000 <= a < 0x005BAD40)
    coverage = game_anchored / game_total
    assert coverage < 0.20, (
        f"game string-literal coverage {coverage:.1%} — unexpectedly dense; "
        "the staircase may now be viable for game .obj reconstruction"
    )


def test_segment_is_mechanically_correct(signal):
    """segment() still works and is used for the string-dense bands (NI, swig,
    python) where the staircase IS viable."""
    bounds = segment(signal, n_segments=50)
    assert len(bounds) == 50
    assert bounds == sorted(bounds)
    assert bounds[0] == signal[0][0]
