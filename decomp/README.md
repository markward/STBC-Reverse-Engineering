# Project Utopia — decomp workspace

Matching decompilation of Star Trek: Bridge Commander (`stbc.exe`, MSVC 6, x86-32).
Goal: C/C++ that recompiles to byte-identical machine code, function by function,
scored by [reccmp](https://github.com/isledecomp/reccmp).

Design: [`../docs/superpowers/specs/2026-07-14-utopia-matching-decomp-design.md`](../docs/superpowers/specs/2026-07-14-utopia-matching-decomp-design.md)
Phase 0 plan: [`../docs/superpowers/plans/2026-07-14-utopia-phase0.md`](../docs/superpowers/plans/2026-07-14-utopia-phase0.md)

## Layout

```
tools/            offline analysis toolkit (Python 3, no compiler needed)
  binary.py         md5-guarded PE reader
  ghidra_export.py  parse reference/decompiled/*.c into a function list
  inventory.py      the SQLite function inventory (single source of truth)
  buckets.py        origin classifier (game/tg/swig/netimmerse/python/crt/gamespy)
  seed.py           seed the inventory from the Ghidra export
  strings.py        .data string-literal xref extraction (link-order signal)
  linkorder.py      changepoint segmentation (viable for string-dense bands only)
  demo_align.py     demo<->retail content matching (2,639 correspondences)
  swigsig.py        recover typed signatures from SWIG wrapper format strings
  vtables.py        .reloc-anchored vtable + adjustor-thunk discovery
  reconcile.py      add the ~3,857 vtable-only functions Ghidra never promoted
  genclass.py       emit C++ class skeletons in BINARY vtable order
tests/            pytest suite (60 tests, all offline)
include/Ni/       L1 foundation inline headers (hand-written, Task 7)
include/generated/  L2 class skeletons (generated)
inventory.db      the function inventory (regenerate with the commands below)
demo_functions.txt  18,254 demo function addresses (Ghidra export)
reccmp-project.yml  reccmp target config (hash-pinned)
CMakeLists.txt    MSVC 6 build (unused until Phase 1)
LINK-ORDER-FINDINGS.md  why per-.obj game reconstruction needs the PDB
```

## Rebuild the inventory from scratch

```bash
cd <repo root>
python3 -m decomp.tools.seed          # 18,494 export functions, bucketed
python3 -m decomp.tools.reconcile     # + 3,857 vtable-only  -> 22,351 total
python3 -m pytest decomp/tests/ -q    # 60 tests
```

## Function inventory — the single source of truth

`inventory.db` holds one row per real function: address, name, size, origin
bucket, link-order module, owning class/method, status, and eventual match %.
The aggregate match % across non-`not_ours` rows IS the project's progress number.

**22,351 functions total** — 18,494 from the Ghidra export PLUS 3,857 vtable-only
virtuals Ghidra never promoted (it follows CALLs; virtuals are reached only via
vtable slots). True hand-decompilation scope ≈ 14,800 (game 9,361 + tg 3,355 +
~60% of NI's 3,441).

## Phase 1 (day 1 on the Windows/MSVC 6 box)

1. Install MSVC 6.0 SP5/SP6; `pip install reccmp`.
2. `reccmp-project detect` → build with the flags in `CMakeLists.txt` → `reccmp-reccmp --html`.
3. **HARD GATE:** drive the L1 foundation inlines (`include/Ni/`) to 100% match
   BEFORE any grinding. They are inlined at thousands of sites; if they are wrong,
   nothing above them can match. See `include/Ni/FOUNDATION.md`.
4. Also a Phase 2 prerequisite: run `tools/ghidra_recover_vtable_functions.py`
   with `DRY_RUN=False` and re-export `reference/decompiled/` so the 3,857
   vtable-only functions get bodies.

## Non-negotiable build flags (recovered, see CMakeLists.txt)

`/MT /O2 /GR-`, no `/GF`. `/GR-` (RTTI off) is the sharpest edge: build with `/GR`
and every vtable shifts 4 bytes and nothing matches.
