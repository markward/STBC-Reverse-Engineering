# Adjudication: NiAVObject transform, DamageableObject field map, carve chain (2026-07-14)

Settled six disputes between two prior agents with raw PE bytes + SWIG ground truth.
**`docs/gameplay/damage-system.md`'s boxed "added 2026-07-14" claim is FALSE and must be pulled.**

## 1. NiAVObject +0x94 is the world SCALE. Not a bounding radius. (CERTAIN)

`NiAVObject` world transform is one `NiTransform` at **+0x64**:
- `+0x64..+0x87` = world rotation, 3x3 row-major (9 floats)
- `+0x88/+0x8C/+0x90` = world translation
- **`+0x94` = uniform world scale (1 float)**

Local transform occupies the preceding 0x34 bytes; `+0x14` = parent; **`+0x1C..+0x2B` = NiBound**
(centre `+0x1C..+0x24`, **radius `+0x28`**).

Five independent proofs:
1. `ShipSubsystem::GetWorldLocation` @**0x0056C7B0** (shipped name, from `swig_ShipSubsystem_GetWorldLocation` @0x0060D3CD):
   `0056c802 fld [esi+0x94]` -> multiplies all three components -> `0056c80d lea ecx,[esi+0x64]`
   -> `call 0x813a40` (a 3x3 * vec3 multiply, reads ecx+0x00..0x20) -> adds `[esi+0x88/8c/90]`.
   That is `world = R * (s * local) + t`. Textbook.
2. `DamageableObject::DoDamage` @0x00594020 uses **`1.0 / *(float*)(node+0x94)`** as the inverse
   transform's scale factor. A bounding radius never appears as a reciprocal scale.
3. `NiNode` vtable (0x0088D310, found via GetRTTI stub `b8 70 18 9a 00 c3` @0x004E3640) has
   **slot +0x34 = 0x004341C0 = `lea eax,[ecx+0x1C]; ret`** = `GetWorldBound()`. Only ONE such
   stub exists in the whole .text.
4. `swig_DamageableObject_GetClonedModelRadius` calls **vtable +0x34** on the node at +0x148 and
   reads **`+0xC` of the result** -> `GetWorldBound()->radius`. SWIG = ground truth.
5. `ShipClass` collision damage @0x005AFAD0 divides the world contact offset by `node+0x94` to get
   model units.

## 2. The "collision swallows every subsystem" conclusion ALSO dies. (CERTAIN)

The HP damage-selection path **never calls GetWorldLocation at all**:
- `ApplyDamageAtPoint` **0x005AFD70** -> `CollectSubsystemsInRadius` **0x005AECC0** -> per-subsystem
  test **0x005AEB90** (recursive over child subsystems via `+0x1C` count / `GetChild` 0x0056C570).
- 0x005AEB90 test: `dist2(hitPoint, subsys[+0x78..+0x80]) < (GetRadius(subsys) + damageRadius)^2`
  - gates: `IsTargetable` (0x0056C340 = `property(+0x18)->byte +0x25`) and `condition(+0x30) > 0.0`
  - `GetRadius` = **0x0056B940** = `property(+0x18)->float +0x44`
- **`subsys+0x78..+0x80` is MODEL-LOCAL**, loaded once from the hardpoint property at 0x0056D14C
  (via property vtable +0x70, three times) and initialised from a constant vec3 @0x009A2878 in the
  ctor. **There is no per-frame world-position cache and no normalization anywhere.**
- 0x005AFAD0 converts each collision contact from world to model-local
  (`(world - t) * R^T * (1.0/scale)`; the `1.0` is `_DAT_00888860` = **1.0f**, a shared literal --
  NOT an "AI shared-target weight") and passes radius **`0x3fc00000` = 1.5f**.

So 1.5 is a small model-unit bonus added to each subsystem's own hardpoint radius. On BC ships
(hundreds of units long) it swallows nothing. What actually makes every collision hurt is different:
**`CollectSubsystemsInRadius` unconditionally appends the HULL (`ship+0x2C4`) to the damage list
regardless of distance.** Hull + whatever hardpoint spheres the contact actually touches.

Collision damage magnitude @0x005AFAD0: `d = (contacts[+0x40] / ship[+0xD8]) / numContacts`;
`if (d > 0.01f) d = d * 900.0f + 500.0f`.

## 3. DamageableObject field map (sizeof 0x1E4, ctor 0x00591410, vtable 0x00893D88)

From the ctor's index writes + SWIG wrappers. `+0x18`/`+0x1C` live in the **base** (ObjectClass).

| Off | Meaning | Evidence |
|---|---|---|
| +0x18 | **scene NiNode** (parent) | `ObjectClass::SetModel` vtable+0xC0 = 0x00430B70 calls `[+0x18]->vtable+0xA0` = DetachChild(old model) |
| +0x1C | **model root** (child of +0x18) | same fn reassigns +0x1C; `IsKindOf(NiLODNode)` tested on it @0x00592960 |
| +0x108 | model-name string | ctor [0x42] |
| +0x10C..+0x120 | NiTArray (vtable 0x00893EF4) | ctor |
| +0x124..+0x138 | **NiTArray of per-LOD damage contexts** (data +0x128, count +0x130) | ProcessDamage, 0x00592960 |
| +0x13C | **DamageVolume list** (count at [+0x13C]+0x14) | ctor [0x4f]; freed in RemoveVisibleDamage |
| +0x140 | **damage-frame model root** -- non-NULL ONLY if the model has a damage template | set at `SetModelName` 0x00591B60 [0x50], only in the `FUN_004526D0(name) != 0` branch |
| +0x144 | aux object | ctor [0x51] |
| +0x148 | **cloned model root** | `swig_DamageableObject_HasClonedModel` = `+0x148 != 0` |
| +0x15C | "dirty / needs refresh" byte | 0x00592960 |
| +0x1B0/+0x1B4 | LOD-builder outputs | 0x00591B60 |
| +0x1B8 | **VisibleDamageRadiusModifier** | `swig_..._SetVisibleDamageRadiusModifier` |
| +0x1BC | **VisibleDamageStrengthModifier** | `swig_..._SetVisibleDamageStrengthModifier` |
| +0x1C4 | deadline-budgeted carve job | 0x00593F30 |
| +0x1E0 | **cloned model count** | `swig_DamageableObject_GetClonedModelCount` |

`DisableGlowAlphaMaps` = **0x005942D0** (shipped name, `swig_DamageableObject_DisableGlowAlphaMaps`)
reads **+0x1C and +0x148** -- both model roots, not +0x18. Both docs were half-right; +0x18 and
+0x1C are distinct fields with distinct roles and DoDamage genuinely gates on +0x18 **and +0x140**.

## 4. RTTI name strings (read via the ctor pattern, NOT from the file bytes)

These NiRTTI globals are in **uninitialized .data** (past `.data` SizeOfRawData @0x97E000) -- the
file bytes are ZERO. Recover the name by finding `b9 <&ms_RTTI> e8` (`mov ecx, rtti; call NiRTTI::ctor`)
and reading the two preceding `push imm32` (push base, push name):

| ms_RTTI | Class | Base |
|---|---|---|
| 0x009A2268 | **NiMultiTextureProperty** | NiProperty (0x009A1528) |
| 0x009A1870 | **NiNode** | NiAVObject (0x009A1578) |
| 0x009A21B0 | **NiLODNode** (NOT NiNode) | 0x009A2030 |
| 0x009A1528 | NiProperty | 0x009A1500 |

So a "glow alpha map" is a texture stage on an **NiMultiTextureProperty**, and
`DamageableObject::Refresh` (0x00592960) requires the model root to be an **NiLODNode** -- it reads
`lodNode+0xE8` as the current LOD index and drives a **separate damage context per LOD level**.
(`NiNode` sizeof 0xE8, so +0xE8 is NiLODNode's first own field. Consistent.)

## 5. The carve chain does NOT bump the geometry revision -- and does NOT need to. NO BUG.

The real dirty idiom (53 sites, all inlined; e.g. tail of the fn at 0x0042EEC0, ending 0x0042F0AF):
`geom = obj[+0x130][+0xD0]; geom->byte[+0x1C] = 1; if (++geom->word[+0x32] == 0) geom->word[+0x32] = 1;`
(it skips 0 on wrap because **revision 0 means "static, never re-upload"**).

Consumer = the D3D7 VB cache @**0x007C3F20**: cache entry `{vb, revision:+4, flag:+8}`;
`0x007C3F8F cmp cached_rev, word[geom+0x32]` -> mismatch = re-fill the vertex buffer;
`0x007C4027` writes the new revision back.

**Zero occurrences of the idiom in 0x4B0000-0x4C9000, and zero in 2,352 functions reachable within
3 call hops of the carve module.** But the carve only mutates the **index list** (`geomdata+0x3C`):
- `0x004BA250` classifies triangles against the voxel bitmap; only **reads** verts (`geomdata+0x20`).
- `0x004C2F80` degenerates removed triangles in place: `idx[1] = idx[2] = idx[0]` over `geomdata+0x3C`.

And the draw call is `call [edx+0x80]` @**0x007C41F6** = **IDirect3DDevice7::DrawIndexedPrimitiveVB
(vtable slot 32)**, which takes `lpwIndices` as a **system-memory pointer every call**. Only vertices
live in the VB. Index mutation therefore needs no invalidation. Damaged ships render damaged.

## 6. The whole carve/debris chain IS gated off when GameLive (0x0097FA89) != 0 -- and it LEAKS.

Three independent `DAT_0097FA89 == 0` gates, all verified:
- **0x00592580** (debris spawn, calls 0x00591EE0): `if ((1 < count) && (DAT_0097fa89 == '\0'))`
- **0x00592960** (incremental refresh): `if ((DAT_008E5C1E == '\0') || (DAT_0097fa89 != '\0')) bVar4 = false;`
  -- `bVar4` gates all four `FUN_00592910` (drain) call sites.
- **0x00593F30** (job scheduler): `if ((obj[+0x1C4] == 0) && (DAT_008E5C1C != '\0') && (DAT_0097fa89 == '\0'))`
  -- only then does it `NiAlloc(0x38)` the job and register callback `LAB_005927E0`.

**The leak is real.** `FUN_00592960`'s *only* caller is 0x005927FA inside `LAB_005927E0` -- the job
body. No job in MP => no refresh => `FUN_004B2030` never runs => `FUN_004BEFA0` (the queue drain)
never runs (its only caller is 0x004B2041 in FUN_004B2030).

Meanwhile **`ProcessDamage` (0x00593E50) has NO GameLive gate**. Every call:
1. applies the +0x1B8/+0x1BC modifiers,
2. `FUN_004B1FF0` -- **enqueues the volume into every per-LOD chunk queue**,
3. `FUN_00593EE0` -- refcount++ and appends to the **+0x13C** volume list,
4. `FUN_00593F30(1)` -- which no-ops in MP.

And `Handler_Explosion_0x29` (**0x006A0080**) calls **ProcessDamage directly** (not DoDamage --
the wire point is already model-local, which is why opcode 0x29 sends a model-local
CompressedVector4). So in a live MP game **every 0x29 packet allocates a 0x38-byte DamageVolume,
enqueues it into every LOD queue, and appends it to +0x13C, with nothing ever draining it.**

Bounded only by `RemoveVisibleDamage` (**0x005918F0**, shipped name via
`swig_DamageableObject_RemoveVisibleDamage`), which empties the queues and the +0x13C list --
i.e. the leak is per-life, reset on respawn/model change.

Corollary worth stating loudly: **destructible mesh damage and debris are effectively
single-player-only in stock BC.** The 0x29 traffic and the allocations still happen in MP; the
geometry just never carves.

## Dispute 3 verdict (voxel vs flood-fill)

Agent A right, Agent B wrong.
- **0x004BDAB0** = pop a volume off the chunk queue (head `+0x38`, count `+0x34`, free list `+0x40`),
  read its AABB (min at payload `+0x20`, max at `+0x2C`), convert to a voxel index box:
  `idx = floor((coord - origin[i]) / cellSize)`, origin at `chunk+0x14`, cellSize at `chunk+0x10`,
  grid dims (u16) at `chunk+0x0A`; result written to `chunk+0xFC..+0x100` (min) and
  `chunk+0x102..+0x106` (max). **Not a flood-fill.**
- **0x004BE1B0** = triple-nested i/j/k loop over exactly that index box, testing/setting bits in
  occupancy bitmaps (`chunk+0xA0`->`+0x38`, and `chunk+0xA8`), with cached global scratch arrays at
  0x00984528/2C/30/34 sized by the slab area (high-water mark at 0x00984538). **A voxel rasterizer.**
- The connected-component / split logic is a *different* function: **0x004C2F80**.

## Naming hygiene note
The merged DB's `DamageableObject_RefreshIncremental_INV` (0x00592960) and
`DamageGrid_RebuildFromQueue_INV` (0x004BEFA0) carry an explicit **`_INV` = INVENTED** suffix.
Addresses are right; treat the names as guesses. Shipped names recovered here from SWIG:
`ShipSubsystem::GetWorldLocation` (0x0056C7B0), `DamageableObject::DisableGlowAlphaMaps` (0x005942D0),
`DamageableObject::RemoveVisibleDamage` (0x005918F0), `HasClonedModel`, `GetClonedModelRadius`,
`GetClonedModelCount`, `SetVisibleDamageRadiusModifier`, `SetVisibleDamageStrengthModifier`,
`SetSpecularKs`, `CanCollide` (0x005946A0).
