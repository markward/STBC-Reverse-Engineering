"""Classify a .text address into its origin bucket and link-order module.

Bands come from the link-order recon (spec 5.2), established by mapping each
function to the mean .data address of the string literals it references. The
binary was built WITHOUT /GF, so literals sit in writable .data, contiguous
per-.obj, in link order — which makes the staircase monotone across all 4.75 MB
of .text.

IMPORTANT — the COMDAT caveat. This classifier reports where code LIVES, which
is a link-order fact, not an authorship fact. MSVC folds header-inline functions
and template instantiations into whichever .obj referenced them first. So
NiObject::GetRTTI (an engine function) sits at 0x00458770, deep in the GAME
band, because the NiRTTI macro defines it inline in a header and a game .obj got
there first. Address-based classification cannot see through this and does not
try to. Expect a low-hundreds overcount in the `game` bucket; those functions are
small and we would get them from NI headers anyway.
"""
from __future__ import annotations

# (lo_va, hi_va, module, bucket) — half-open [lo, hi)
MODULE_BANDS: list[tuple[int, int, str, str]] = [
    # Game core runs to where SWIG definitively starts (0x005BAD40). The two recon
    # passes disagreed on the upper bound (0x5AB000 vs 0x5B4000); ApplyDamageAtPoint
    # at 0x005AFD70 is game code and sits in that disputed gap, so we take the
    # SWIG-start boundary and let the whole gap fall to `game` (the safe side —
    # over-including code we own beats mislabeling it SWIG and skipping it).
    (0x00401000, 0x005BAD40, "utopia",      "game"),
    (0x005BAD40, 0x0074A560, "swig_tg",     "swig"),      # refined by SUB_BANDS
    # Python ends where NetImmerse begins. NiRegister_NiListener is at exactly
    # 0x0078CBD0 (verified); the coarse recon map's 0x792000 was too high and
    # mislabeled 143 NI functions as Python.
    (0x0074A560, 0x0078CBD0, "python152",   "python"),
    (0x0078CBD0, 0x007BBD00, "NiAnimation", "netimmerse"),
    (0x007BBD00, 0x007E6810, "NiDirect3D",  "netimmerse"),
    # NetImmerse ends where the static CRT begins. The CRT anchors _malloc
    # (0x0085B028), entry (0x0085AC73) and __global_unwind2 (0x00859378) are all
    # inside the old NiMain band; the CRT export slice starts at 0x00850F70. The
    # recon map's 0x0086F000 was too high and mislabeled ~772 CRT functions as NI.
    (0x007E6810, 0x00850F70, "NiMain",      "netimmerse"),
    (0x00850F70, 0x00887A00, "msvcrt",      "crt"),
]

# The SWIG/TG band is mixed. These sub-bands split it. Order matters: the first
# match wins, and they are checked BEFORE the coarse bands above.
SUB_BANDS: list[tuple[int, int, str, str]] = [
    (0x005BAD40, 0x00648000, "swig_tg", "swig"),      # SWIG wrapper functions  (redundant with the coarse band, kept explicit)
    (0x00648000, 0x00658000, "swig_tg", "swig"),      # cast thunks + global-table init
    (0x00658000, 0x006A8000, "utopia",  "game"),      # second game block
    (0x006A9930, 0x006AD700, "gamespy", "gamespy"),   # GameSpy QR SDK
    (0x006B0000, 0x0074A560, "swig_tg", "tg"),        # TG* framework runtime
]


def classify(addr: int) -> tuple[str, str]:
    """Return (bucket, module) for a .text virtual address."""
    for lo, hi, module, bucket in SUB_BANDS:
        if lo <= addr < hi:
            return bucket, module
    for lo, hi, module, bucket in MODULE_BANDS:
        if lo <= addr < hi:
            return bucket, module
    return "unknown", "unknown"
