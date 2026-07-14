"""Extract per-function references to STRING LITERALS in .data.

The link-order staircase (spec 5.1) is specifically about string literals, which
— because the binary was built without /GF — live in writable .data, contiguous
per-.obj, in link order. Ghidra names a string-literal reference `s_<text>_<addr>`
(and occasionally a bare `DAT_<addr>` for an unlabelled one). We harvest ONLY
those, and ONLY when the address lands in .data.

Do NOT count .rdata references or general DAT_ globals: .rdata holds vtables and
const pointers whose ordering is unrelated to the .data string staircase, and
mixing them in destroys the signal (measured 2026-07-14: full-token rho 0.39 vs
string-literal rho 0.82, and NI 0.98).
"""
from __future__ import annotations

import re

from decomp.tools.binary import Binary
from decomp.tools.ghidra_export import GhidraFunc

# Ghidra string-literal label: s_<optional text>_<8 hex>. The address is the
# trailing 8 hex digits.
STRLIT_RE = re.compile(r"\bs_[A-Za-z0-9_]*?([0-9a-fA-F]{8})\b")


def data_xrefs(b: Binary, funcs: list[GhidraFunc]) -> dict[int, list[int]]:
    """function VA -> sorted distinct .data string-literal VAs it references."""
    lo_d, hi_d = b.data.va, b.data.va + b.data.vsize
    out: dict[int, list[int]] = {}
    for f in funcs:
        hits = set()
        for m in STRLIT_RE.finditer(f.body):
            va = int(m.group(1), 16)
            if lo_d <= va < hi_d:
                hits.add(va)
        if hits:
            out[f.addr] = sorted(hits)
    return out
