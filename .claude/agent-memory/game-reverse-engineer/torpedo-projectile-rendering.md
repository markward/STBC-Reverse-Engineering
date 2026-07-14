# Torpedo Projectile: Creation, Rendering, Guidance, Impact (2026-07-14)

Closes OQ1/OQ2/OQ3 in `docs/gameplay/weapon-firing-mechanics.md`.

## THE HEADLINE: torpedo visuals are PYTHON-DRIVEN, not NIF-driven
There is **no torpedo NIF model and no model cache**. `TorpedoSystem+0x104 + N*4 -> desc`,
and `desc+4` is **NOT a numeric type ID — it is a `char*` Python module name**
(e.g. `"Tactical.Projectiles.PhotonTorpedo"`).

`Torpedo::Create` (**0x00578180**) does:
1. `operator new(0x170)` -> `Torpedo::Torpedo` (**0x005783D0**), vtable **0x00893458**
2. strdup the module name into `torp+0x12C`
3. `TG_CallPythonFunction(moduleName, "Create", ..., pTorp)` -> the .py builds the visual
4. writes spawn pos to `torp+0x150..0x158`

So the wire's `u8 torpedoModelIdx` indexes the per-ship desc array; the desc holds a **string**.
Mods add torp types by adding a .py + registering in `Multiplayer/SpeciesToTorp.py`.

## Key addresses
| Addr | Name | Note |
|---|---|---|
| 0x00578180 | `Torpedo::Create(moduleName, &pos, flagByte)` | the factory; calls Python `Create()` |
| 0x005783D0 | `Torpedo::Torpedo` ctor | vtable 0x00893458, sizeof 0x170 |
| 0x00578730 | `Torpedo::CreateTorpedoModel` (SWIG 0x006118B0) | -> FUN_004F4630 |
| 0x005786A0 | `Torpedo::CreateDisruptorModel` (SWIG 0x00611790) | -> FUN_004DD250; sets +0x130 = 1 |
| 0x004F4630 | **the torpedo visual builder** (0xE8-byte NI node) | see below |
| 0x00578A30 | **`Torpedo::Update`** (vtable slot 21, +0x54) | *no Ghidra function — capstone only* |
| 0x00578CB0 | `Torpedo::Guide` / TurnTowardOrientation | the steering step |
| 0x00578800 | disruptor per-frame bolt orientation | only if +0x130 |
| 0x00579010 | **`Torpedo::DetectCollision`** (SWIG 0x00612300) | leaf of collision dispatcher |
| 0x005791D0 | `Torpedo::OnHullHit` | builds WeaponHitEvent, calls `Effects.TorpedoHullHit` |
| 0x005AF010 | `ShipClass::HandleWeaponHitEvent` | picks Shield vs Hull vs Phaser effect |
| 0x0057C770 | **`TorpedoTube::Fire`** (vtable+0x7C) | *no Ghidra function — capstone only* |
| 0x0057C9E0 | `TorpedoTube::FireDumb` (vtable+0x80) | |
| 0x0057D780 | **`TorpedoTube::CanFire`** (vtable+0x84) | *no Ghidra function — capstone only* |
| 0x0057CD90 | shared spawn routine (both Fire paths call it) | |
| 0x0057DA20 | posts launch event 0x00800066 | launch sound/effect |
| 0x0057D110 | `TorpedoTube::FireFromNetwork` | |
| 0x0057C330 | `GetWeaponProperty` -> `tube+0x18` | property+0x84 = reload time |

## Torpedo field map (sizeof 0x170) — settled via SWIG + serializer 0x0057A280
| Off | Name | Ctor default |
|---|---|---|
| +0x24 | byte `bDead` (set on lifetime expiry / impact) | |
| +0x118 | `TargetID` | 0 |
| +0x11C..0x124 | `TargetOffset` vec3 | |
| +0x128 | **`ParentID`** (firing ship — used for self-hit exclusion) | |
| +0x12C | `ModuleName` char* | 0 |
| +0x130 | byte `bIsDisruptorModel` | 0 |
| +0x134 | `MaxAngularAccel` | 0.125 |
| +0x138 | `Lifetime` (counts DOWN) | 60.0 |
| +0x13C | `GuidanceLifetime` **initial** | 4.0 |
| +0x140 | `GuidanceLifetime` **remaining** (counts DOWN) | 4.0 |
| +0x144 | `Damage` | 100.0 |
| +0x148 | byte (the `Create` flag arg) | |
| +0x14C | `PlayerID` | 0 |
| +0x150..0x158 | current world pos (refreshed each Update) | |
| +0x15C..0x164 | **last-known target pos** (cloak fallback cache) | |
| +0x168 | cached global effect singleton (FUN_004F58D0) | 0 |
| +0x16C | byte `bGuidanceEnabled` | 1 |

`SetGuidanceLifetime` writes **both** 0x13C and 0x140. `GetMaxLifetime` (SWIG 0x006116F0) returns a
**hard-coded 60.0** — it is a class constant, not a field.

## Visuals (FUN_004F4630) — all four exist
Root = 0xE8-byte billboard node (vtable 0x0088DC70). Children:
- **(d) LIGHT**: 0x154-byte `NiDirectionalLight`-family node (vtable 0x008898B0), colored by the
  **glow color**, intensity = `coreScale` arg.
- **(a/b) CORE + GLOW**: a 4-vertex quad (verts ±0.5, 6 indices) on a billboard -> the core sprite,
  plus `NiMaterialProperty` emissive passes at alpha 0.8 / 0.4 and an **additive**
  NiAlphaProperty (src=6 SRCALPHA, dst=7 ONE). Textures via `TorpedoCore.tga` / `TorpedoGlow.tga`.
  There is **no mesh** — the torpedo is entirely sprites.
- **(c) FLARES (not a particle system)**: a **procedurally generated star mesh** — loops
  `flareCount` times (8 photon / 12 quantum), each flare = 4 verts (`DAT_008E1060` = 4) at random
  rotations (`rand()` + sin/cos), 12 indices each (double-sided). Colored by flare color.
  Texture `TorpedoFlares.tga`. **NOT NiParticles/NiParticleSystem.**
- An animation controller (0x64 bytes, FUN_004F5520) attached via node vtable+0x40.

`CreateTorpedoModel(coreTex, coreColor, coreSize, coreScale, glowTex, glowColor, glowSize, g2, g3,
flareTex, flareColor, flareCount, f1, f2)` — 14 args, fmt `"OOOffOOfffOOiff"`.

## Motion (Torpedo::Update 0x00578A30)
```
dt = clamp(...)                       # DAT_00888B4C = 0.001 min step
pos -> torp+0x150..0x158
if (torp+0xF0 && torp+0x16C /*guidance on*/ && torp+0x140 > 0):
    Guide(dt)                          # 0x00578CB0
    torp+0x140 -= dt; clamp >= 0
torp+0x138 -= dt                       # Lifetime
if (torp+0x138 <= 0):
    torp+0x24 = 1                      # DEAD — just vanishes, NO expiry explosion
    PhysicsObject::Update(dt); return
if (torp+0x130) DisruptorOrient()      # 0x00578800
... flare modulation via torp+0x168 and the torpedo->parent-ship vector (interpretation)
```
**Constant speed, steering only.** Guide() rotates the velocity vector and renormalizes to the
**pre-existing |v|** — speed is set once at launch and never changes. No acceleration.

**Turn authority decays linearly:**
`maxTurnThisFrame = (remainingGuidanceLifetime / initialGuidanceLifetime) * MaxAngularAccel * dt`
(literally `(torp[0x140] * torp[0x134]) / torp[0x13C] * dt`). At spawn = full authority; at
guidance expiry = 0 -> the torpedo goes ballistic and coasts until Lifetime hits 0.

Guide() also **caches the target's last-known position into +0x15C..0x164 and falls back to it when
the target is cloaked** (FUN_005AC450). Lead prediction via FUN_005A0B50 using target velocity.

**At expiry the torpedo just disappears** — no explosion, no event. Only the dead flag.

## Impact
`Torpedo::DetectCollision` (0x00579010):
- guards: other != NULL, neither is dead, and **`other->ID != torp+0x128 (ParentID)`** — the
  don't-shoot-yourself check.
- IsA branch A (ship-like): a **penetrating damage loop, max 2 iterations** — calls
  `other->vtable[0x144]` (ApplyDamage) with a by-ref `damageRemaining`. If damage remains after the
  first hit (shield), it re-tests and hits again (hull). Damage radius (+0x114) is scaled by
  `remaining/original` between iterations. When remaining <= 0: `torp+0x24 = 1` and the visual node
  is culled via `node->vtable[0x50](1)` (**culled, not destroyed**).
- IsA branch B (non-ship): `Torpedo::OnHullHit` (0x005791D0) — bounding-sphere entry-point solve,
  snap torpedo to the impact point, build a **0x60-byte WeaponHitEvent** (FUN_005B8750), then
  `TG_CallPythonFunction("Effects", "TorpedoHullHit", pOther, pEvent)`.

`ShipClass::HandleWeaponHitEvent` (**0x005AF010**) is the ship-side effect selector:
- `event+0x2C` = weapon type (**0 = phaser/beam, 1 = torpedo**)
- `event+0x58` = byte: **0 = shield hit, nonzero = hull hit**
- shield + torpedo + `event->damage == torpedo->Damage` (shield ate it whole) -> `Effects.TorpedoShieldHit`
- hull + type 0 -> `Effects.PhaserHullHit`; hull + type 1 -> `Effects.TorpedoHullHit`

`Effects.TorpedoHullHit` builds a **TGSequence**: `CreateWeaponExplosion(radius*3, 1.25)` +
(LOD >= MEDIUM) 50% sparks + 20% smoke + a random `g_lsWeaponExplosions` sound, then
`CallNextHandler`. **This is a completely separate system from opcode 0x29 VisibleDamage** — 0x29 is
the cosmetic hull-breach *geometry* deformation; the impact flash/sparks/smoke are TGSequence
actions spawned locally on every client from the hit event. Neither carries HP.

## Launch (TorpedoTube::Fire 0x0057C770) — OQ3 RESOLVED
Fire **duplicates** FireDumb's bookkeeping (it does not delegate), but both **share the spawn
routine 0x0057CD90**. Fire adds:
1. `CanFire()` (vtable+0x84)
2. `FUN_005852A0(tube+0x8C, &out...)` — firing-solution solver. On failure: if a target exists,
   post **TGEvent 0x00800037** (fire-failed) and return false.
3. `FUN_0057DA90(tube, solutionVec)` — firing-arc / LOS check. Same failure event.
4. spawn via 0x0057CD90, then set `torp+0x118 = tube+0x8C` (**TargetID**) and
   `torp+0x11C..0x124 = tube+0x90..0x98` (**TargetOffset**) — FireDumb sets TargetID = 0.
5. identical bookkeeping: `tube+0xA4 = now`, `tube+0xA0 -= 1` (ammo), `FUN_0057B4D0/0057B570`,
   the dead +0xAC loop, `FUN_0057DA20` (launch event **0x00800066**), TGEvent **0x0080007C**,
   `system+0xF0 = now`.
6. `if (GameLive) FUN_0057CB10(tube, torp, target, 0)` — **noTarget = 0**, vs FireDumb's literal 1.
   Confirms the doc's noTarget claim.

**No muzzle/launch flash is created in C++.** The only launch visual/audio hook is event
0x00800066 (0x0057DA20), handled in Python.

## OQ2 RESOLVED — there is no reload cooldown ticker, and there was never meant to be one
The premise was wrong. Reload is **timestamp-based, not a countdown**, so nothing needs to advance
anything. `TorpedoTube::CanFire` (0x0057D780) gates:
1. `tube+0xA0 (ammo) > 0`
2. `tube+0x40` subsystem not disabled (FUN_005AC450)
3. **system-wide stagger**: `now - system+0xF0 > 0.5` (`DAT_008887A8` = **0.5f**)
4. **per-tube reload**: `now - tube+0xA4 >= property->reloadTime` where property = `tube+0x18`,
   reloadTime = `property+0x84`
5. power: `FUN_0056B960(tube) > system+0x34 * tube+0x34`

`tube+0xA4` is a **last-fire timestamp**, not a decrementing timer.

### The +0xAC array is a shipped dead loop (verified at the assembly level in BOTH Fire and FireDumb)
```asm
fld   dword ptr [ecx + ebx*4]   ; tube->0xAC[i]
fcomp dword ptr [0x888b54]      ; DAT_00888B54 == 0.0f  (verified from PE bytes)
test  ah, 0x41
jne   found
...
found:
mov   dword ptr [edx + ebx*4], 0   ; writes 0 to an element already <= 0
```
It scans for the first element `<= 0.0` and writes `0.0` to it. **A no-op.** Nothing else in the
corpus writes this array. It is vestigial — almost certainly the remains of an abandoned
per-tube-slot countdown design that was replaced by the timestamp scheme. Do not implement it.

## Misc constants (read from PE bytes, not inferred)
`DAT_00888B54 = 0.0` · `DAT_008887A8 = 0.5` (system stagger) · `DAT_008936C0 = 0.033` (FireFromNetwork
Right-skew) · `DAT_00893448 = 2` (int; the `Create` flag arg) · `DAT_00888B4C = 0.001` (min dt) ·
`DAT_008E1060 = 4` (verts per flare) · FireFromNetwork guidance scaling: `*1.25` lifetime
(DAT_00890550), `*1.5` angular accel (DAT_0088BEAC).

## NOT recovered
- `FUN_004F5520` (0x64-byte animation controller on the torpedo visual) — never decompiled.
  **Whether there is a pulsing scale / animated texture / spin is UNRESOLVED.**
- `FUN_004F58D0` returns a global singleton by walking a list for `DAT_009A22A0`; identity unknown.
  Its use in Update (with the torpedo->parent vector) is my interpretation, not verified.
- `0x005789B0` (vtable slot 24, +0x60) — no Ghidra function, not disassembled.
- `FUN_005852A0` (firing solution) and `FUN_0057DA90` (arc check) — not decompiled.
- The NI class names inside FUN_004F4630 come from the merged-symbol pass and may be approximate
  (`NiBezierMesh_ctor` on a billboard root is suspicious). Structure is trustworthy; names are not.

## Reusable lessons
- **Vtable-only functions strike again**: `TorpedoTube::Fire`, `CanFire`, and `Torpedo::Update` all
  have **no Ghidra function** (reachable only via vtable DATA). The capstone escape hatch from
  MEMORY.md was required for all three. Always try it before declaring a body unrecoverable.
- A capstone helper script must **not** be named `dis.py` — it shadows the stdlib `dis` module that
  `capstone` imports via `inspect`, producing a bogus circular-import traceback.
- When a "type ID" is passed to something that immediately `strlen`s it, it's a **string**.
