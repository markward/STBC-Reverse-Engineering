# The `stbc.pdb` Hunt

**Verdict (first pass, 2026-07-14): no surviving `stbc.pdb` located. Negative, not
exhaustive.** Worth a deeper community hunt, but nothing turned up in an initial web
sweep.

## Why we're hunting

The shipped `stbc.exe` carries the build path `C:\Utopia\current\code\ReleaseSymbols\stbc.pdb`
in its PE debug directory, and the build config was literally named `ReleaseSymbols`
— so a PDB **was produced**. A surviving copy would hand us function names, exact
function boundaries, struct layouts, and source filenames with line numbers,
**obsoleting most of the reconstruction work** (link-order, class skeletons, the
3,857 vtable-only recoveries). This is the highest-value external artifact for the
project; it is worth revisiting periodically.

## What was searched (so nobody repeats it)

- BC modding hubs: ModDB, GameFront, Nexus, bridgecommander.wikidot, bc-central.
- The official **Totally Games SDK v1.1**.
- Kobayashi Maru / Foundation mod ecosystems.
- Generic web search for `stbc.pdb`, debug symbols, Totally Games source.

## Findings

1. **The official SDK is a *modding* toolkit, not source.** SDK v1.1 ships ship/
   texture/bridge/scripting tools and NIF conversion — no C++ source, no `.lib`, no
   `.pdb`. (Still worth downloading once to confirm by hand.)

2. **FALSE LEAD — "BCDebug" is not the compiler PDB.** The Foundation modding stack
   includes a component called *BCDebug*. It is a **Python-level debug console** for
   mod development, **not** MSVC debug symbols. Do not confuse the two; they share
   nothing.

3. No demo/beta/press build with symbols surfaced. The **demo** build on disk was
   checked directly: its PE debug directory names `stbc_s.pdb` but **the file is not
   present** in the demo tree, and the demo is `NDEBUG` (leaks only
   `KeyboardBinding.cpp`).

## Leads still worth pursuing (physical, not web)

- Download the official SDK v1.1 and inspect every file (small chance of a stray
  `.pdb`/`.map`/`.lib`).
- Ask directly in surviving BC communities (Discord, bc-central, wikidot) whether
  anyone archived a **debug build** or a `.pdb` — modders sometimes hoard oddities.
- Archive.org: search for BC beta/press/review builds and any Totally Games or
  Activision developer disc image.
- Totally Games shared tech with the X-Wing/TIE Fighter line; a leaked internal SDK
  from that lineage could carry NetImmerse symbols.

## Bottom line

Proceed with Phase 0's reconstruction as if no PDB exists — it is the safe default
and everything built so far assumes it. Keep the hunt open: if a PDB appears, it is
a step-change, and re-scoring against it is cheap.
