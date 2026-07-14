---
name: visible-damage-geometry-consumer
description: The CONSUMER/rendering side of the visible-damage-geometry system — voxel carving, triangle deletion, connected-component split, debris spawn, cloned models, glow-map stripping. Closes OQ3 (ship+0x140 writer) and settles ship+0x13C.
metadata:
  type: project
---

# Visible-damage geometry: the consumer side (2026-07-14)

`docs/gameplay/damage-system.md` Part 2 documents the CREATION side. This is the other half.
**Headline: this is not a decal system. It is real mesh destruction** — a 3-D voxel grid is carved
by damage volumes, triangles whose vertices fall in carved voxels are deleted, the mesh is
re-partitioned into connected components, and components that fall off become physics debris.

## Field map (DamageableObject; ctor = 0x00590CB0)

| Offset | What | Evidence |
|---|---|---|
| +0x018 | ship scene node (NiAVObject) | DoDamage |
| +0x01C | **ship renderable model root**, RTTI `0x009A21B0`; `+0xE8` = active LOD index | FUN_00592960 |
| +0x108 | (ctor 0) | |
| +0x10C..0x11C | secondary array (count +0x118) | FUN_005918F0 |
| +0x124 | passed to model rebuild | |
| +0x128 | **array of per-LOD damage handlers** | ProcessDamage |
| +0x130 | handler count | |
| +0x13C | **refcounted DamageVolume* array** (sizeof 0x20, vtable `PTR_LAB_00893D28`; array +0x0C, cap +0x10, count +0x14, growBy +0x1C) | ctor + FUN_005918F0 |
| +0x140 | **damage-model reference** — gates DoDamage. **WRITER = RemoveVisibleDamage @0x00591AEA** | raw disasm |
| +0x148 | **cloned model** (NiAVObject) | `swig_HasClonedModel` 0x00608780 |
| +0x14C | ctor = DAT_008E5C18 |
| +0x15C | "needs first pass" byte (ctor 1) | FUN_00592960 |
| +0x1B0 | alternate/previous LOD index | FUN_00592960 |
| +0x1B8 / +0x1BC | VisibleDamageRadius/StrengthModifier | SWIG |
| +0x1C4 | **pending deferred-refresh job** (0x38 bytes, vtable `PTR_FUN_0089130C`, thunk +0x30, ship +0x34, mode tag +0x08) | FUN_00593F30 |
| +0x1E0 | **cloned-model count** | `swig_GetClonedModelCount` 0x00608800 |

## Handler (element of ship+0x128)
+0x1C = **the voxel DamageGrid**; +0x20 = geometry/BSP accel (byte +0x18 = enable);
+0x38 = byte "geometry dirty"; +0x40 = list of per-mesh records (lookup by geometry ptr = FUN_004B8E80).

Per-mesh record: +0x00 key(NiTriShape), +0x04 volCount, +0x08/+0x0C vol list head/tail,
+0x1C flags(bit0=dirty), +0x4C newly-marked-vert bitmap, +0x5C already-done bitmap,
+0x64 deleted-tri mask, +0x74 vert mask, +0x78 tri index array, +0x7C/+0x80 marked-vert list+count.

## The voxel DamageGrid (= *(handler+0x1C))
bytes +8/+9 = the two enable modes; +0x0A/+0x0C/+0x0E = voxel dims (ushort);
+0x10 cell size, +0x14..+0x1C AABB min, +0x20..+0x28 AABB max;
**+0x34 = queued-volume count, +0x38 = queue head, +0x3C = queue tail, +0x40 = free-node pool**;
+0xA0/+0xA8 = occupancy bitmaps; +0xFC..+0x106 = current volume's voxel-space min/max;
**+0x120/+0x124/+0x128 = connected-component list (count/head/tail)**; +0x130 = block-alloc pool.

## The pipeline (all addresses verified)

1. `DoDamage` 0x00594020 — gated on `ship+0x18 && ship+0x140`; builds a 0x38-byte DamageVolume,
   transforming the hit point from the scene node's world frame into **ship+0x140's local frame**.
2. `ProcessDamage` 0x00593E50 — for each handler: `FUN_004B1FF0` 0x004B1FF0 dispatches to
   - **geometry path** `FUN_004B4B40` 0x004B4B40: sphere query `FUN_00464770` over handler+0x20;
     for each hit mesh, enqueue the volume on the mesh record's list AND **mark every hit vertex**
     in the +0x4C bitmap (skipping ones already in +0x5C), appending indices to +0x7C/+0x80.
   - **chunk path** `FUN_004BD9F0` 0x004BD9F0: AABB-vs-AABB test against the DamageGrid;
     on overlap **enqueue the volume on grid+0x38** (this is the deferred queue).
   Then appends the volume to `ship+0x13C` (via 0x00593EE0 → `ADD ECX,8` → 0x004B2120), and calls
   the scheduler 0x00593F30.
3. **THE DRAIN** = `FUN_004BEFA0` 0x004BEFA0, entered via `FUN_004B2030` 0x004B2030.
   Gated on `grid+0x34 != 0`. Loop:
   ```
   c = FUN_004BDAB0();  while (c) { FUN_004BE1B0(); c = FUN_004BDAB0(); }
   ```
   - `FUN_004BDAB0` 0x004BDAB0 = **pop one volume off grid+0x38**, recycle the node onto +0x40,
     decrement +0x34, compute the volume's voxel-space min/max into +0xFC..+0x106 (clamped to dims).
   - `FUN_004BE1B0` 0x004BE1B0 = **rasterize/carve** — triple loop over that voxel box, test the
     source occupancy bit, set the destination bit, `FUN_004BDC30` per newly carved voxel.
     Uses a double-buffered scanline pair (+0x10C/+0x110, +0x114/+0x118).
   Then connected-component extraction: allocates a 0x40-byte record per component (`FUN_004C5A50`)
   into the +0x120/+0x124/+0x128 list, and assigns each a **random 1-of-5 interior material**
   (`DAT_0098454C % 5`, table `DAT_00984478`, stride 3, applied via vtable+0x9C).
4. `FUN_004BA250` 0x004BA250 = **the triangle culler**. For each mesh record: per triangle, test its
   3 vertices against the AABB and the voxel occupancy grid; triangles with carved vertices go into
   the "removed" mask (record+0x64), survivors are re-emitted via `FUN_004B4660`. Sets handler+0x38.
   `FUN_004C2F80` 0x004C2F80 is the paired bitmap-AND / edge-list rebuild.

## Debris (BreakableComponents)
`FUN_00592580` 0x00592580 walks the component list, keeps the component with the **largest** count
(+0x3C), and for every other component with **count > 9** calls `FUN_00591EE0` 0x00591EE0, which
**spawns it as a free-floating game object**: new object (0x00590EC0), new NiNode, copies material
state, **calls DisableGlowAlphaMaps on it**, sets a lifetime from the UtopiaApp clock (0x009A09D0+0x90),
and applies either a random-direction impulse (rand()×3) or an inherited velocity to the physics
body at +0x54/+0x58/+0x5C.
Gated on **`DAT_008E5C1E` = BreakableComponentsEnabled** and `GameLive == 0`.

## The three global enable flags (SWIG ground truth — do not guess these)
- `DAT_008E5C1C` = **DamageGeometryEnabled** (`swig_..._SetDamageGeometryEnabled` 0x00609510)
- `DAT_008E5C1D` = **VolumeDamageGeometryEnabled** (0x00609590)
- `DAT_008E5C1E` = **BreakableComponentsEnabled** (0x00609610)

## The deferred refresh job (ship+0x1C4)
`FUN_00593F30` 0x00593F30 allocates the job and registers it with `FUN_0046F720` 0x0046F720 into a
**global time-budgeted task scheduler** (bucket arrays at `DAT_00981494`/`DAT_0098149C`/`DAT_009814A0`,
indexed by the job's mode tag at +0x08).
`FUN_0046F420` 0x0046F420 is the pump: it keeps a 16-sample rolling frame-time ring (`DAT_00981560`),
derives a **deadline**, and calls each pending job's **vtable slot 0 with that deadline as a double**.
The job's thunk is **0x005927E0** (no Ghidra function — recovered by raw disassembly), which checks
DamageGeometryEnabled then calls **`FUN_00592960` 0x00592960** — the real deferred work:
refresh the active LOD's handler (drain + rebuild + optional debris split), then neighbours,
**bailing out and re-scheduling itself via `FUN_00593F30(1)` / `FUN_00593F30(3)` when the budget expires**.
That is why 0x00593F30's first block frees the old job when the mode tag differs — it is moving the
job between priority buckets.

## Glow alpha maps (Q7)
`swig_DisableGlowAlphaMaps` 0x00608A50 → `FUN_005942D0` 0x005942D0, which calls
`FUN_0045C540` 0x0045C540 on **ship+0x1C (main model)** and **ship+0x148 (cloned model)**.
`FUN_0045C540` = recursive scene-graph walk: `GetProperty(node, 0x0D)` (`FUN_007DC390`), RTTI-check
against `0x009A2268`, free the map at `*(prop+0x1C)+0x10`, then `FUN_00453AE0(arr, 4, NULL)` —
**an NiTArray SetAt that NULLs texture-map slot 4**. In NI's canonical NiTexturingProperty ordering
slot 4 is the **glow map**. Recurses into children via the node's +0xD4 count (RTTI `0x009A1870`).
Design intent: a hull chunk that breaks off must stop showing lit windows.

## Cross-refs
See [hp-damage-pipeline.md](hp-damage-pipeline.md) and
[visible-damage-vs-hp-damage.md](visible-damage-vs-hp-damage.md) — none of the above touches HP.
