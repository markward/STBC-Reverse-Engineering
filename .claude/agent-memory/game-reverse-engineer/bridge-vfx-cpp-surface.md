---
name: bridge-vfx-cpp-surface
description: The C++ visual-effects surface of the bridge — BridgeObjectClass field map, the EffectController/EmitterController particle family behind BridgeEffectAction, the vertex-color-LUT "lighting" system, LCARS flicker, ZoomCamera shake math, and the random-hardpoint emitter picker.
metadata:
  type: reference
---

# Bridge VFX — C++ surface (Ghidra pass, 2026-07-14)

Companion to [[bridge-crew-game-layer]] (crew reactions) and [[bridge-camera-and-speech]].
**Headline: the bridge has NO NiLight manipulation and NO particle code of its own.** "Lighting"
is a per-vertex-color LUT remap; particles all come from the *general-purpose* EffectController
family, which BridgeEffectAction merely parameterises.

## BridgeObjectClass (0x8019) — sizeof **0x144**
Ctor `FUN_00661460`; alloc `FUN_00717b70(0x144)` in `BridgeObjectClass_Create` (0x00661360).
vtable `PTR_FUN_008946f0`. Scene refs bound by **`FUN_00661e40` = InitFromSet** (called from ctor).

| Off | Meaning | Evidence |
|---|---|---|
| +0x14 | last-update gameTime (base ObjectClass) | Update 0x006631d0 |
| +0x18 | bridge scene-graph root node | CreateEffect passes it as attach parent |
| +0x1C | NIF root NiAVObject (name lookups) | InitFromSet `FUN_0045d6c0(this+0x1C, "…")` |
| +0x20 | the Set (character enumeration) | DoCrewReactions |
| +0x70 | **alert level byte** 0=green/yellow, 1=red | GoToRedAllert writes 1 |
| +0x74 | red-alert pulse LUT cache | Update |
| +0x78 | last hull-effect timestamp (rate limit) | OnHullDamageEvent |
| +0x7C | light-lerp remaining time (-1 = idle) | Update |
| +0x80 | light-lerp total duration | SetLightLevel |
| +0x84 | **current light level 0..1** (ctor 1.0) | ApplyLightLevel |
| +0x88 / +0x8C | lerp from / to | SetLightLevel |
| +0x90 | **LCARS state: 0=ON, 1=FLICKER, 2=OFF** (ctor 2) | Turn/Flicker |
| +0x94 | state to restore after flicker | FlickerLCARs |
| +0x98 | flicker remaining seconds | FlickerLCARs |
| +0x9C | "Gamma" node (vertex-color LUT target) | InitFromSet |
| +0xA0 | **"LCARs" NiMaterialProperty** (type 3) | TurnLCARsOn/Off |
| +0xA4 | **"Dim_Material" NiMaterialProperty** | ApplyLightLevel |
| +0xE0/+0xF8/+0x110/+0x128 | 4 embedded 0x18-byte TG containers; add-target is base+0xC | ctor + InitFromSet |

Container contents (from `FUN_00661e40`): +0xE0←"Normal", +0xF8←"Dim_Maps",
+0x110←"Red_Off_GlowAlpha", +0x128←"Blinking_GlowAlpha". ("Red_On_GlowAlpha" is found and
immediately hidden.)

**NiMaterialProperty color triple = +0x40/+0x44/+0x48, dirty bit = `+0x14 |= 1`.** Every LCARS/dim
write uses exactly this. ON color = `DAT_009a2820/24/28`, OFF = `DAT_009a2800/04/08` (both **.bss —
values NOT readable from the image**).

## The "lighting" system is FAKE — vertex-color LUT remap
* `FUN_006638c0` = **SetLightLevel(dur, target)**: no-op if |target−cur| <= 0.01 (`DAT_00956fa4`).
* `FUN_00663910` = **ApplyLightLevel()**: writes grayscale `level` into Dim_Material's color triple;
  builds two 256-byte LUTs (`FUN_00459130/00459160`) — one from `level`, one from the steeper
  `clamp((level−0.4)/0.6, 0, 1)` (`DAT_0088c5ac`=0.4, `DAT_00894814`=1/0.6) — and applies them.
* `FUN_00663a40` = **ApplyLUTToVertexColors(NiAVObject*, byte lut[256])**: recursive; on NiGeometry
  (RTTI `DAT_009a1bb8`) rewrites geomData(+0xD0)→colors(+0x28) as `lut[origRGB] * (1/255)`
  (`DAT_00894818`), bumps the dirty rev at geomData+0x32. Original RGB is cached as a packed
  byte-triple tail appended by **`FUN_00662640`** (reallocs the color array to `count*0x13`).
* Red alert → SetLightLevel(0.5s, **0.4**); Green **and Yellow** → SetLightLevel(0.5s, 1.0).

## Alert level — C++-driven, and YELLOW IS A NO-OP
`GoToGreenAllert` 0x00664840 · `GoToYellowAllert` 0x00664860 · `GoToRedAllert` 0x00664880.
**Yellow is byte-identical to Green** (both set +0x70=0, call `FUN_00663790`, SetLightLevel(0.5,1.0)).
Callers: **`0x006647D0` = OnAlertLevelChangedEvent** (undefined in Ghidra; Ghidra folds it into
DoCrewReactionsAll) — dispatches on `event+0x28` ∈ {0,1,2} when `event+0x0C == Game`; and
`FUN_00444840` = **savegame load**, which restores from `Game+0x238`.

## LCARS flicker (Update 0x006631d0)
`FlickerLCARs(dur)` 0x00663580 sets +0x90=1, +0x94=prev, +0x98=dur. Update then, **every frame while
+0x90==1, writes `rand() * DAT_00888dbc` as a GRAYSCALE triple into the LCARs material** — white-noise
brightness. On expiry it restores the ON/OFF constant. `TurnLCARsOn/Off` (0x00663620/0x006635E0) have
**zero callers except their SWIG wrappers → exposed-but-dead API.** FlickerLCARs likewise has no C++
caller (Python-only).

## Particles: EffectController family (NOT bridge-specific)
Hierarchy (from SWIG metadata comments):
`EffectController → EmitterController → PointParticleController → {Spark, Explode, Debris}ParticleController`
`BridgeEffectAction → EffectAction → TGTimedAction → TGAction → TGObject`

**BridgeEffectAction sizeof 0x34.** +0x2C = the controller, +0x30 = strdup'd hardpoint name.
All five factories funnel into **`FUN_004DC660(this, type, f1, f2, f3, pBridge, pcHardpoint, pcTexture)`**:

| type | Python factory | controller ctor | extra args | emitter hardpoint class |
|---|---|---|---|---|
| 0 | `Create` (flames) | `FUN_004D0EA0` PointParticleController | — | **0x8141** |
| 1 | `CreateSmoke` | `FUN_004D0EA0` PointParticleController | — | **0x8142** |
| 2 | `CreateSparks` | `FUN_004D2430` SparkParticleController | 35.0, 90.0 | **0x8143** |
| 3 | `CreateExplosion` | `FUN_004CDCB0` ExplodeParticleController | 55.0, 150.0 | **0x8144** |
| 4 | `CreateDebris` | `FUN_004C8900` DebrisParticleController | 55.0, 20.0 | **0x8144** |

Three accessors are **checked downcasts of the single +0x2C field**: GetController→EmitterController
(RTTI `DAT_00984CE8`), GetSparkController→SparkParticleController (`DAT_00985450`),
GetExplosionController→ExplodeParticleController (`DAT_00984DB0`). Debris/flames/smoke use
GetController because they all derive from EmitterController.

Field offsets on EmitterController: **+0xCC** EmitVelocity, **+0xD4** AngleVariance,
**+0xF0/F4/F8** Gravity(x,y,z); SparkParticleController **+0x104** TailLength.
EffectController AddColorKey = **vtable +0x6C**.

## THE RANDOM CONSOLE PICKER — `BridgeObjectClass::GetHardpointProperty` 0x00663DB0
```
if (name != NULL) classID = 0x8141;          // by-name search uses the BASE class
list = FUN_006EB590(classID);                // all objects of that class in the set
if (name == NULL) {                          // NO NAME => UNIFORM RANDOM PICK
    n = FUN_0071AEC0(list->count);           // RNG @ 0x0099C6B0, rand() % count
    iter = begin(); while (n--) ++iter;
} else { linear search by name }
```
**This is the mechanism that decides which console blows up.** Class IDs map to the Python property
classes: 0x8141 EffectEmitterProperty (base), 0x8142 Smoke, 0x8143 Spark, 0x8144 Explode.
`DoCrewReactions` reads the *same* IDs back off the picked property (vt+0x04) to choose the verb:
0x8142→no reaction, 0x8143→"React", 0x8144→"HitHard". Smoke never disturbs the crew.

`FUN_00663F30` turns the picked property into a **0xE8-byte NiAVObject-derived node** placed at the
hardpoint with its fwd/up basis; **node +0x54/+0x58/+0x5C = position triple** (read as the hardpoint
world position in DoCrewReactions).

## Camera shake — `ZoomCameraObjectClass`
`SetShake(mag, dur)` **0x0067A8D0**: +0x154=mag, +0x158=dur, +0x15C=0; mag==0 or dur<=0 cancels and
zeroes the node triple.
**`ZoomCameraObjectClass::Update` = 0x0067A490 — UNDEFINED in Ghidra** (recovered by raw capstone;
0x0067A000–0x0067A7B0 contains zero defined functions). Shake block @ 0x0067A5E5:
* +0x15C counts down; on <=0 it resets to **0.1f** → the shake **re-randomises at 10 Hz**, not per-frame.
* duration (+0x158) decremented by the real elapsed time; when < 0 → `SetShake(0,0)` cancels.
* offset = `normalize(randVec3 in [-1,1]) * magnitude` (RNG @0x0099C6B0, `rand()%1000 − 500`, ×0.002),
  written to **cameraNode(+0x18) +0x54/+0x58/+0x5C**.
OnHullDamage: hull <= **0.25** (`DAT_00889190`) → SetShake(4.0, 2.0); else SetShake(2.0, 1.0).
DoHullDamage rate limit = **0.5 s** (`DAT_008887A8`).

## Negative results (explicitly checked)
* **No NiParticleSystem / NiParticles / particle-system creation anywhere in BridgeObjectClass.**
* **No NiLight / NiAmbientLight / NiDynamicEffect touched by BridgeObjectClass.**
* The bridge path (`FUN_004DC660`, `CreateEffect`) **never consults EffectController::GetEffectLevel**
  (the LOW/MED/HIGH quality gate). Whether the controllers consult it in their own Update is untested.
