# DoDamage / ProcessDamage = VISIBLE damage geometry, NOT HP damage (2026-07-13)

Audit of `docs/gameplay/damage-system.md` core funnel. **The doc's central framing is misattributed.**

## The proof (SWIG name recovery, `07_audio_input.c`)
| SWIG wrapper | addr | writes / calls |
|---|---|---|
| `DamageableObject_AddObjectDamageVolume` (`Offfff`) | 0x00608cb0 | -> FUN_005941b0 -> **DoDamage** |
| `DamageableObject_SetVisibleDamageRadiusModifier` | 0x006088d0 | ship **+0x1B8** |
| `DamageableObject_SetVisibleDamageStrengthModifier` | 0x00608950 | ship **+0x1BC** |
| `DamageableObject_SetDamageGeometryEnabled` | 0x00609510 | **DAT_008e5c1c** |
| `DamageableObject_SetLifeTime` / `GetLifeTime` | 0x00608f90 / 0x00609010 | ship **+0x14C** (NOT HP!) |
| `DamageableObject_AddDamage` (`OOff`) | 0x00608d50 | virtual **vtable+0x154** = the real HP path (Ship::AddDamage 0x005B0060) |
| `PhysicsObjectClass_SetMass` | 0x00607140 | ship **+0xD8** (mass — confirmed) |

Siblings in the same SWIG block: RemoveVisibleDamage, DamageRefresh, HasClonedModel,
GetClonedModelCount, GetClonedModelRadius, DisableGlowAlphaMaps -> all cosmetic model cloning.

## Real signatures (doc had damage/radius SWAPPED)
- `DoDamage(0x00594020)` = __thiscall(ECX=ship, **float* dirLocal, float radius, float strength**), RET 0xC
- `DamageVolume::ctor(0x004BBDE0)` = (vec3 center, **float radius**, **float strength**)
- `DoDamage_CollisionContacts(0x005952D0)`: `v = (energy/mass/count)*0.1 + 0.1`, clamp 0.5
  -> passed as **RADIUS**. `0x45BB8000` (6000.0f) is the constant **STRENGTH**. Computed ONCE
  before the loop, not per contact.

## DamageVolume layout (0x38, vtable 0x0088C6C4)
+0 vtable | +4 refcount | +0x08..0x10 center | **+0x14 radius** | +0x18 radius^2 |
**+0x1C strength** (NOT sourceRef) | +0x20..0x28 AABB min | +0x2C..0x34 AABB max
AABB = center ∓ radius on all 3 axes (a cube), rebuilt by FUN_004BBEC0.
`FUN_004BBE90` = SetRadius (also r^2 + AABB). `FUN_004BBEB0` = SetStrength (no AABB rebuild).

## FUN_00593F30 gate — doc's interpretation is wrong
Literal gate `(DAT_008e5c1c != 0) && (DAT_0097fa89 == 0)` is confirmed, but it means
**"damage GEOMETRY enabled AND NOT in a live MP game"** (0x0097FA89 = GameLive), i.e.
single-player / pre-game only. Doc read it as "event-enabled AND client". Both halves wrong.
Corroboration: `01_core_engine.c:1485` (`fa89 && !fa8a && net`), `05_game_mission.c:18616`
(`!fa89 || fa8a` = the classic authority gate).

## Coordinate helpers (both used by DoDamage; doc mentions only one)
- `FUN_00813A40` = `M * v` (local->world), matrix in **ECX** (Ghidra drops it) = node+0x64
- `FUN_00813AA0` = `M^T * v` (world->local), matrix as **explicit param_3** = node+0x64

## Callers actually present
DoDamage: 0x00593650, 0x005952D0, **0x005941B0** (SWIG wrapper — doc misses it),
**0x005AF420** (radius = 2x fld+0x4C, strength = 0.5x fld+0x54 — doc misses the address).
ProcessDamage: DoDamage, Handler_Explosion_0x29 (0x006A0080), FUN_00595890. (3 — doc correct.)

## Lead: FUN_00593C10 (0x00593c10) is the REAL AoE HP/shield damage
Sphere query (FUN_005A78E0/8320/AB670), per-target falloff `(1 - dist/radius) * dmg`, then
6-facing shield array at shieldSubsys+0xA8..+0xBC absorbing up to dmg/6 each, remainder to
FUN_005AFD70. Sits right next to ProcessDamage and is absent from damage-system.md.

See also [[swig-name-recovery-technique]], [[collision-shield-damage-audit]].
