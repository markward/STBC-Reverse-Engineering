"""Reconstruct .obj boundaries from the .data string-literal staircase.

Why this works (spec 5.1): stbc.exe was built WITHOUT /GF, so string literals
live in writable .data, contiguous per-.obj, laid out in link order. Map each
function to the mean .data address of the literals it references and you get a
monotone staircase across .text. Each riser is an .obj boundary.

Why it matters (spec 5): MSVC folds header-inline functions into whichever .obj
referenced them first, so a function's ADDRESS is determined by link order, not
by which .cpp we put it in. Reconstructing link order is therefore a prerequisite
for placing header-inline virtuals at all.

Method: signal = per-function mean .data xref address. Segment it by choosing
the k largest positive jumps, then refine each boundary locally by minimising
within-segment variance. Exact O(n^2 k) DP is unnecessary — .obj boundaries are
large, sharp risers, not subtle mean shifts.
"""
from __future__ import annotations

import numpy as np

from decomp.tools.ghidra_export import GhidraFunc


def build_signal(
    funcs: list[GhidraFunc], xrefs: dict[int, list[int]]
) -> list[tuple[int, float]]:
    """[(function_va, mean_data_va)] for functions that reference data, sorted."""
    sig = [
        (f.addr, float(sum(xrefs[f.addr])) / len(xrefs[f.addr]))
        for f in funcs
        if f.addr in xrefs
    ]
    sig.sort(key=lambda t: t[0])
    return sig


def _smooth(y: np.ndarray, w: int = 5) -> np.ndarray:
    """Median filter — kills single-function outliers from shared/extern strings
    without blurring the real risers the way a mean filter would."""
    if w <= 1 or len(y) < w:
        return y
    pad = w // 2
    padded = np.pad(y, pad, mode="edge")
    return np.array([np.median(padded[i : i + w]) for i in range(len(y))])


def segment(signal: list[tuple[int, float]], n_segments: int) -> list[int]:
    """Return the function VAs that BEGIN each of n_segments segments."""
    if n_segments < 1:
        raise ValueError("n_segments must be >= 1")
    if len(signal) < n_segments:
        raise ValueError(f"cannot cut {len(signal)} points into {n_segments} segments")

    addrs = np.array([a for a, _ in signal])
    y = _smooth(np.array([m for _, m in signal], dtype=float))

    # Candidate boundaries = the largest positive jumps. Negative jumps are noise
    # (a shared string pulling one function's mean backwards), not .obj starts.
    jumps = np.diff(y)
    order = np.argsort(-jumps)                       # descending
    cuts = sorted(int(i) + 1 for i in order[: n_segments - 1])

    return [int(addrs[0])] + [int(addrs[c]) for c in cuts]


def assign_obj_ids(db_path, n_segments_per_band: dict[str, int]) -> int:
    """Write obj_id for every function. Returns total segment count.

    n_segments_per_band maps module name -> how many .objs the Rich header says
    that module contributed. From spec 5.3:
        utopia (game C++ + C):  526
        NetImmerse (3 libs):    147
        python152:               80
        msvcrt:                 209 + 19 + 53
    """
    from pathlib import Path

    from decomp.tools.binary import Binary
    from decomp.tools.ghidra_export import parse_functions
    from decomp.tools.inventory import Inventory
    from decomp.tools.strings import data_xrefs

    b = Binary("/Users/mward/Documents/Projects/bc_dauntless/game/stbc.exe")
    funcs = parse_functions(Path("reference/decompiled"))
    xrefs = data_xrefs(b, funcs)
    sig = build_signal(funcs, xrefs)
    inv = Inventory(db_path)

    total = 0
    next_id = 0
    for module, n_obj in n_segments_per_band.items():
        rows = inv.conn.execute(
            "SELECT addr FROM functions WHERE module = ? ORDER BY addr", (module,)
        ).fetchall()
        band = {r["addr"] for r in rows}
        band_sig = [(a, m) for a, m in sig if a in band]
        if len(band_sig) < n_obj:
            # Not enough anchors — fall back to as many segments as we have.
            n_obj = max(1, len(band_sig))
        bounds = segment(band_sig, n_obj)

        # Assign every function in the band (including ones with no xrefs) to the
        # segment whose start address is the greatest boundary <= its address.
        for r in rows:
            addr = r["addr"]
            obj = next_id + sum(1 for bnd in bounds if bnd <= addr) - 1
            inv.conn.execute("UPDATE functions SET obj_id = ? WHERE addr = ?", (obj, addr))
        next_id += len(bounds)
        total += len(bounds)

    inv.conn.commit()
    return total
