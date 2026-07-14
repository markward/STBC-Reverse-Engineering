# Visible Damage Geometry (BC's "scorch marks") — it is MESH CARVING, not decals

Established 2026-07-14 from `reference/decompiled/` + shipped scripts. Supersedes any reading that
treats the 0x38-byte "DamageVolume" as a decal/vertex-colour system.

## What it actually is
A **CSG-lite mesh carver with connected-component splitting**, run on a **cloned** copy of the ship's
NiTriShapeData. Damage volumes (spheres) mark vertices/triangles for removal; the survivor mesh is
re-labelled into connected islands; the **largest island stays as the ship**, islands with
**> 9** elements are **spawned as free-floating debris objects**, smaller ones are discarded.

Chain: `DoDamage` 0x00594020 → `ProcessDamage` 0x00593E50 → per-handler dispatch 0x004B1FF0
  - geometry path (handler+0x20) → 0x004B4B40  (immediate world-space sphere query)
  - chunk path   (handler+0x1C) → 0x004BD9F0  (enqueue volume; deferred)
Deferred processing: 0x004B2030 → **0x004BEFA0** — the carver. It memsets two **bit arrays**
(per-vertex at chunk+0xCC / count +0xC8; per-triangle at chunk+0xA8 / count +0xA4), reads the mesh
straight out of `NiTriShapeData` (`chunk+0x9C` = NiTriShape, `+0xD0` = its data; vert count u16 @
data+0x08, vert array @ data+0x20, tri count u16 @ data+0x34, tri array @ data+0x3C), then
`FUN_004BDAB0`/`FUN_004BE1B0` iterate the islands.

`FUN_00592580` (per-chunk refresh) — gate is `DAT_008E5C1E != 0 && GameLive(0x0097FA89) == 0`.
NOTE: **two** enable globals, `DAT_008E5C1C` (DamageGeometryEnabled, SWIG) and `DAT_008E5C1E`.
`FUN_00591EE0` = debris spawner: NiAlloc(0xE8)=sizeof(NiNode), new NiNode, random rand()-based
ejection direction, mass/HP scaled by `pieceCount / totalCount` (chunk+0x3C over chunk+0x30),
then calls **DisableGlowAlphaMaps** on the new fragment.

## DamageableObject field map (dword indices in decomp × 4)
| Off | Meaning | Proof |
|---|---|---|
| +0x1C | render-model root NiAVObject (**not +0x18**) | DisableGlowAlphaMaps 0x005942D0 |
| +0x128 / +0x130 | damage-handler array / count | ProcessDamage |
| +0x13C | chunk/piece container | RemoveVisibleDamage 0x005918F0 |
| +0x140 | damage-model reference (gate in DoDamage) | |
| +0x144 | PropertySet | swig_GetPropertySet |
| **+0x148** | **cloned model root** | `HasClonedModel` = `+0x148 != 0` (0x00608780) |
| +0x1B8 / +0x1BC | VisibleDamageRadius/StrengthModifier | SWIG |
| **+0x1E0** | **cloned-model count** | `GetClonedModelCount` (0x00608800) |

## DisableGlowAlphaMaps — 0x005942D0
Applies to **both** `+0x1C` (live model) and `+0x148` (cloned model). Body per node:
`FUN_0045C540(node)` = **recursive subtree walk**:
1. `NiAVObject::GetProperty(0x0D)` — **0x007DC390** (NI 3.1 property lookup by type enum)
2. `IsKindOf(NiRTTI @ DAT_009A2268)` via GetRTTI()->parent chain (vtable slot 0 = GetRTTI)
3. frees the buffer at `prop+0x1C → +0x10` (NiFree 0x00718CF0 + alloc accounting 0x00453AE0)
4. `IsKindOf(NiRTTI @ DAT_009A1870)` (= NiNode) → recurse over children (count +0xD4, array +0xC8)
So "glow alpha maps" = a per-node NiProperty of **type 13** carrying an alpha/glow map buffer.
Identify the class by reading the name string at `*(char**)0x009A2268`.

## ⚠️ NiAVObject +0x94 is WORLD SCALE, not bounding radius
`NiTriShape::Draw` calls `SetWorldTransform(NiMatrix3& @+0x64, NiPoint3& @+0x88, float @+0x94)`
(renderer vtable slot 42 "scales the 3×3"). So the world transform block is
**rot +0x64 (36B), trans +0x88 (12B), scale +0x94**. The **world bound** is at **+0x1C**
(centre +0x1C..+0x28, radius **+0x28**), and `vt+0x34` returns `&m_kWorldBound` —
`GetClonedModelRadius` (0x006086F0) reads `vt[0x34]()->+0x0C` = that radius.

**Consequence:** `damage-system.md`'s "normalized by the node's BOUNDING RADIUS" (DoDamage,
`ShipSubsystem::GetWorldPosition` 0x0056C7B0) is a **mislabel of the world-scale field**. Damage
volume centres and hardpoint subsystem positions are plain **model-local units** (both live in the
±3 range in the shipped scripts — e.g. `DamageGalor.py`, `ships/Hardpoints/*.py`), converted to
world by `worldTrans + worldRot × (v × worldScale)`.

## Shipped authoring data
`reference/scripts/Maelstrom/**/Damage*.py`, `Hulk*Damaged.py` — literally lists of
`AddObjectDamageVolume(x, y, z, radius, strength)` followed by `DamageRefresh(1)`.
Only two presets ship: `(r=0.4, s=300)` and `(r=1.0, s=600)`. Strength is always 500×radius+100 →
strength is almost certainly **not** a shading intensity but a second size/energy knob from the
damage-painting tool.

## NI 3.1 mechanisms confirmed present in stbc.exe (from rtti-class-catalog.md)
NiVertexColorProperty, NiAlphaProperty, NiMaterialProperty, NiSpecularProperty,
NiTextureProperty (single-stage), **NiMultiTextureProperty**, NiTextureModeProperty,
**NiTextureEffect** (projected texture), **NiTriShapeDynamicData** (mutable vertex data),
**NiCloneExtraData** (NI 3.1's clone-mapping mechanism — there is no Gamebryo-2.x NiCloningProcess).
**No `NiRendered*` class exists** → no render-to-texture, so no dynamic decal atlas was possible.
Per-vertex colour reaches D3D via `D3DFVF_DIFFUSE` iff `NiGeometryData+0x28 != 0`
(PackVertexBuffer 0x007CB8E0).

## Cache invalidation (why cloning is mandatory)
The renderer caches one `IDirect3DVertexBuffer7` **per NiGeometryData**, keyed by the u16 id at
`+0x30`, invalidated only by the revision stamp at `+0x32` (NiD3DRender::GetVertexBufferForGeometry
0x007C3ED0). Mutating a *shared* NiTriShapeData would corrupt every instance of that ship class and
thrash the single shared VB. Example of the correct in-place mutation idiom (dirty byte at data+0x1C,
stamp++ at data+0x32, wrapping 0→1): **0x0042EEC0**.
