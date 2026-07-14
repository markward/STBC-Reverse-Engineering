# Matching-Decomp Constraints (NI portion of stbc.exe)

Assessment done 2026-07-14. Question: how much of the NetImmerse portion of stbc.exe can be
satisfied from the Gamebryo 1.2 source rather than hand-decompiled?

## Premise corrections (both were wrong in the asking)

1. **`engine/` is gitignored** (`.gitignore:12` `engine/**`, `!engine/readme.md`). The Gb 1.2
   source, MWSE headers, and nif.xml are **NOT on disk** in a fresh clone. `engine/readme.md`
   contains only `https://archive.org/download/gamebryo-1.2-source`. Any claim of the form
   "we already have the Gb 1.2 source in the repo" must be re-verified before relying on it.
2. **"MWSE NI 4.0.0.2 sizes are identical to NI 3.1" is FALSE.** Per the project's own
   v5-validated data in `docs/engine/gamebryo-cross-reference.md`: identical only for
   NiObject (0x08) and NiObjectNET (0x14). NiAVObject is 0xC8 in NI 3.1 vs 0x90 in MWSE, and
   NiNode is 0xE8 vs 0xB0 — **+0x38**, living in three V3.1-only fields (Velocity,
   Has Bounding Volume, Bounding Volume) that NI 4.0 removed. MWSE field offsets do NOT
   translate below NiObjectNET.

## The killer constraint: vtable order is a permutation, not a match

In MSVC, vtable slot order == virtual declaration order. `docs/engine/netimmerse-vtables.md`
already documents an NI 3.1 vs Gb 1.2 slot-order table for the 12-slot NiObject root vtable,
and it is a **permutation**:

- NI 3.1 slot 0 = **GetRTTI**; the MSVC scalar deleting destructor is at **slot 10**.
- Gb 1.2 slot 0 = destructor; GetRTTI at slot 1; ProcessClone/PostLinkObject move from
  Gb slots 10/11 down to NI slots 2/3.

Consequence: **Gb 1.2 headers are actively wrong as headers.** The virtual *set* is largely the
same (so Gb method bodies are reusable), but declaration order must be re-derived from the
binary's vtable for every polymorphic class. Gb 1.2 is a semantics/naming oracle, not a header donor.

## Build flags (verified)

- **`/GR-` — MSVC RTTI DISABLED** for all game and engine code (`docs/engine/rtti-class-catalog.md`,
  "Key Finding"). Only 21 CRT/STL TypeDescriptors + 1 throw-type (TGStreamException) exist.
  So: **no -4 COL pointer in vtables** (vtable base == slot 0), no `dynamic_cast`. NiRTTI is
  the substitute. Compiling with `/GR` would shift every vtable by 4 bytes.
- **C++ exceptions ON** in at least some TUs — TGStreamException uses real throw/catch, and
  `reference/decompiled/19_exception_unwind.c` exists. Per-TU EH flags may differ; check prologs.
- **Custom allocator**: `NiAlloc` is already a named symbol; 1385 refs in `16_netimmerse.c` alone.
  Factories call `NiAlloc(<sizeof>)` directly (e.g. NiNode factory `NiAlloc(0xE8)`) — consistent
  with an **inline class-scoped `operator new`**. Get this wrong and every allocation site mismatches.

## COMDAT / link-order artifact (high matching risk)

Several NI base-class virtuals live in the *game* address band, far from the NI band (0x0078–0x0085):

- NiObject GetRTTI @ `0x00458770`, CreateClone @ `0x00458780` (16 bytes apart)
- NiObject ProcessClone @ `0x00438ff0`, PostLinkObject @ `0x00439000` (16 bytes apart)
- NiNode GetRTTI @ `0x004e3640`, NiTriShape GetRTTI @ `0x004e7d10`
- Universal slot-11 no-op @ `0x0040da50` (single `C3`), shared across NiObject/NiObjectNET/NiAVObject/NiNode

Best explanation: these are **inline virtuals defined in headers** (the NiRTTI macro emits
`GetRTTI` inline), so they become COMDATs emitted in *every* including TU; the linker keeps one
copy, chosen by **link order** — which is why they land among game objects. The slot-11 no-op is
additionally identical-COMDAT-folded across classes.

Matching implication: **physical function placement for header-inline virtuals is a link-order
artifact, not a source-file artifact.** Reproducing addresses requires reconstructing the .obj/.lib
link order, not just the source. Do not assume a function's address band tells you which class owns it.

## Address banding of the NI region (approximate, from 16_netimmerse.c, 2196 fns)

Bands 0x0078–0x0084. Core scene-graph ctors cluster at 0x007d8–0x007f3 (NiObject 0x007d87a0,
NiObjectNET 0x007dac80, NiAVObject 0x007dc0c0, NiNode 0x007e5450, NiGeometry 0x007edd10,
NiTriBasedGeom 0x007ef260, NiTriShape 0x007f31f0). Stream helpers at 0x0081x (0x00817170,
0x00818a00). The 0x0078–0x007c band (~1120 fns) is the largest and is NOT scene graph —
likely renderer/DX7, which has **no Gb 1.2 counterpart** (Gb 1.2 is DX9).

## Bottom line

Gb 1.2 covers ~88 of 129 NI classes **by name**, but class count != function count. The matched
classes (properties, lights, math, containers) are individually tiny; the function *mass* sits in
the DX7 renderer, streaming, geometry, and the old animation system — the most-diverged areas.
Realistic split: ~30% liftable-with-adaptation, ~30% Gb-as-structural-hint, ~40% pure hand-decompile.
Gb 1.2 cuts RE/naming time substantially but does **not** reduce the byte-matching iteration loop,
which is the bulk of matching-decomp cost.

## Known-wrong datum to watch

`netimmerse-vtables.md` lists NiTriShape's canonical vtable as "~48 slots" while its base
NiTriBasedGeom has 68. A derived class cannot have fewer slots — the ~48 is a boundary-detection
artifact and the doc flags it as "per-slot map TBD". Do not build a header off that number.
