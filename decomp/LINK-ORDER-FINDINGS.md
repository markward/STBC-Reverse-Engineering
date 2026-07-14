# Link-Order Reconstruction — Findings (2026-07-14)

Reconstructing the original `.obj` layout matters for Project Utopia because MSVC
folds header-inline functions into whichever `.obj` referenced them first, so a
function's *address* is a link-order fact (spec §5). This note records what we
learned trying to recover that layout in Phase 0, **without the compiler, without
the PDB.**

## Bottom line

**Precise per-`.obj` reconstruction of the ~526 game objects is NOT achievable
with the data available in Phase 0.** Two independent methods were tried and both
fail for game/TG code, for different reasons. This is not a blocker — `.obj`
precision is a Phase 2 concern (matching exact addresses); nothing Phase 0
delivers depends on it. It firms up dramatically **if the PDB is found.**

## Method 1 — the string-literal staircase (spec §5.1)

Premise: built without `/GF`, string literals sit in `.data`, contiguous per-`.obj`,
in link order; mapping each function to the mean `.data` address of the literals
it references yields a monotone staircase whose risers are `.obj` boundaries.

Measured rank-correlation of (function `.text` addr) vs (mean referenced string
`.data` addr), and the fraction of functions that reference *any* string literal:

| Bucket | string-literal coverage | rank corr |
|---|---|---|
| netimmerse | 9.9% | **0.98** |
| swig | 96.5% | 0.82 |
| python | 40.2% | 0.82 |
| **game** | **12.6%** | **0.46** |
| **tg** | **7.8%** | **0.30** |

**Verdict:** the premise is TRUE (the recon validated it on NetImmerse, rho 0.98),
but the signal is far too **sparse** for game/TG. Only 892 of 7,103 game functions
reference a string at all — you cannot resolve 526 boundaries from 892 weakly-
ordered points. No estimator recovers structure that isn't in the signal. The
staircase is a coarse **ordering validator** and a **library-banding** tool, not a
per-`.obj` segmenter for game code.

Kept: `decomp/tools/strings.py` (string-literal xref extraction),
`decomp/tools/linkorder.py` (`segment()` changepoint estimator, useful for the
string-dense bands).

## Method 2 — the demo link-diff (the promoted approach)

The STBC v1.0 demo (`./stbcdemo/stbc.exe`, 127cc1c…, 2002-02-09) is a second
independent link of the same source tree. Idea: functions that relocate *together*
between the two builds are one `.obj`.

Matched 2,639 functions 1:1 by masked-content fingerprint (mask branch operands +
in-image absolute addresses, then hash). In the game band, the
`(demo_addr − retail_addr)` delta is piecewise-constant with runs of 477, 279,
209 functions — **only 24 changepoints.**

**Verdict:** a second link does NOT expose `.obj` boundaries here, because the two
builds **share link order.** Every `.obj` sits in the same sequence at the same
relative offset, so the delta shifts uniformly and changes ONLY where an `.obj`'s
*size* diverged between the builds (code edited in the 2-month gap). Those 24
changepoints ARE genuine `.obj` boundaries — a size change can only fall on one —
but they are a tiny subset of the ~526.

Kept and valuable:
- **2,639 verified demo↔retail function correspondences** — a durable cross-map.
- **~24 ground-truth `.obj` boundaries** in the game band (delta changepoints).
- `decomp/tools/demo_align.py`, `decomp/demo_functions.txt` (18,254 demo funcs).

## What actually will reconstruct game `.objs`

1. **The PDB** (`stbc.pdb` / `stbc_s.pdb`) — exact, dissolves the whole problem. Hunt ongoing.
2. **Class grouping** (one-class-per-`.cpp`) — group functions by owning C++ class
   from merged symbols + SWIG (Task 4). Best *available* game-object signal; partial
   (named classes only). To be layered on next.
3. The 24 demo hard-boundaries + the string staircase as cross-checks.

## Why this isn't a Phase 0 blocker

`.obj` reconstruction exists to solve COMDAT placement so header-inline functions
land at the right address — a matching concern that only bites deep in Phase 2.
Phase 0's deliverables (foundation headers, class skeletons, SWIG signatures,
reccmp scaffold, inventory) need none of it. We capture what's cheap and certain
now, and defer precision to the PDB or the compiler-era work.
