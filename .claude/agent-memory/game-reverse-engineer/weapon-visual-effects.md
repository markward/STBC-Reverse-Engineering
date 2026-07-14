---
name: weapon-visual-effects
description: Weapon visual/audio effect layer RE - phaser beam assembly, PulseWeapon projectiles, TractorBeamProjector; locality gating is SOUND VOLUME not draw depth; headless stub list
metadata:
  type: project
---

# Weapon visual-effect infrastructure (2026-07-14 Ghidra pass)

## Corrections to docs/gameplay/weapon-firing-mechanics.md
1. **`0x00575270` is NOT "beam scale by PowerSetting".** It is
   `PulseWeapon::GetDamageScale` (proved: `swig_PulseWeapon_GetDamageScale` @ 0x00619400 calls it).
   Reads `weapon+0xAC` (PowerSetting 0/1/2) -> 4 float constants. It scales the pulse
   PROJECTILE's damage field (`projectile+0x144`), not any visual. Only 3 xrefs:
   0x005762b0, 0x00576080, the SWIG wrapper. Nothing beam-related touches it.
2. **The "beam draw depth 0.9 local / 0.6 otherwise" claim is wrong.** That constant pair is
   **3D sound volume** at `soundInstance+0x68`, in `PhaserBank::Fire` (0x00571f40):
   `v = _DAT_0088bf24; if (firingShip != GetLocalPlayerShip()) v = 0.6f;`
   start-sound gets `v - _DAT_00888a78`, loop-sound gets `v`. Nothing to do with the renderer.
   `_DAT_0088bf24` value is NOT byte-recoverable from the decompile (Ghidra keeps it symbolic).

## Key addresses
| Addr | Meaning |
|---|---|
| 0x00571f40 | `PhaserBank::Fire` — beam-on, sound, events, beam state machine |
| 0x00572800 | `PhaserBank::BeamOn` — allocs 0xF8 beam assembly, AttachChild to ship node |
| 0x00572950 | `PhaserBank::SetBeamEndpoints` — writes weapon+0xD8 (start), +0xE4..0xEC (unit dir), +0xF0 (len) |
| 0x004e6ab0 | Beam-assembly ctor (0xF8, vtable **0x0088d5a4**) |
| 0x004e40a0 | Procedural tube mesh ctor (0x138, vtable 0x0088d410) = **PhaserGraphic** |
| 0x004e4050 | NiRTTI reg `"PhaserGraphic"` |
| 0x004e6e90 | Beam-assembly init/lights (attaches 2 NiDirectionalLight via owner vtable+0xD8) |
| 0x004e78b0 | Beam-assembly geometry update (start, dir, len, gameTime) |
| 0x00576080 | `PulseWeapon::Fire` |
| 0x005762b0 | `PulseWeapon::FireAtTarget` |
| 0x00578180 | Pulse **projectile factory** (0x170 obj; calls Python module `Create()`) |
| 0x00578340 | Projectile `GetLaunchSpeed` — **Python call** on the module name |
| 0x0057f580 | `TractorBeamProjector::Fire` |
| 0x0057f8c0 | `TractorBeamProjector::Update` — 6-mode switch on `TractorBeamSystem+0xF4` |
| 0x004f8990 | TractorBeamGraphic geometry update (same signature as 0x004e78b0) |
| 0x004f5de0 | NiRTTI reg `"TractorBeamGraphic"` |
| 0x004069b0 | **GetLocalPlayerShip** = `*(DAT_0097e238 + 0x54)` (PlayWindow+0x54) |
| 0x0056f920 | `EnergyWeapon::GetFireSound` = `property+0x80` |
| 0x0056fc10 | `GetFireStartSound` = FireSound + `"Start"`, cached `weapon+0xC0` |
| 0x0056fcc0 | `GetFireLoopSound`  = FireSound + `"Loop"`,  cached `weapon+0xC4` |

## Field maps
- `ShipSubsystem+0x18` = **Property\*** (settles it: TractorBeamProjector::GetProperty 0x0057ea90 = `*(this+0x18)`)
- `Weapon+0x40` = owning ShipClass; `ship+0x18` = NiNode; `ship+0x20` = Set; `set+0xA4` = set root node; `set+0x74` = sound scene
- `EnergyWeapon+0xAC` = PowerSetting; `+0x88` = isFiring; `+0xA4/+0xA8` = playing sound handles
- `PhaserBank`: `+0xD8` start pos, `+0xE4..0xEC` unit dir, `+0xF0` length, `+0xF4` beam state (1/2/3), `+0xF8` beam assembly ptr
- `TractorBeamProjector`: same `+0xD8..+0xF0`, but `+0xF8` = **current target object ID** (offset collision with PhaserBank's beam ptr), `+0xCC` = unique id from global counter `DAT_0098eed4`
- `PhaserProperty` / `TractorBeamProperty` share an **identical** procedural-tube schema:
  `+0xD4/+0xE4/+0xF4/+0x104` = 4 RGBA colors (Outer/InnerShell, Outer/InnerCore; `+0x104` = InnerCoreColor, byte-confirmed), `+0x114` = NumSides, `+0x118` = MainRadius, `+0x11C..+0x138` = taper/scale/tile/speed, `+0x13C` = TextureName
- `PulseWeaponProperty+0xCC` = **ModuleName** (Python projectile module)
- `TorpedoTubeProperty` has **no sound field** — FireSound is EnergyWeaponProperty-only

## Architecture conclusions
- **No shared C++ beam base class was recovered.** Phaser and tractor have *parallel but separate*
  graphic classes (PhaserGraphic / TractorBeamGraphic, both NiRTTI-registered). What they share is
  (a) the property schema, (b) the `owner->vtable+0xD8 / +0xDC` effect attach/detach pair,
  (c) an identical `Update(start, dir, len, gameTime)` shape. Do NOT claim a common base.
  `FUN_004e40a0` has exactly ONE caller — the tractor does not reuse the phaser tube builder.
- **A pulse is a projectile, not a beam.** Created by `FUN_00578180(property->ModuleName, &pos, bNet)`,
  which calls a **Python module's `Create()`** to build the visual, then `Set::AddObject`.
  Speed also comes from Python (`GetLaunchSpeed`). Lifetime = a TGEvent (0x00800086) scheduled at
  `gameTime + N`. This makes pulses (and by symmetry torpedoes) **script-driven visuals**.
- Tractor mode handlers (0x0057fcd0 / 0x0057ff60 / 0x00580590 / 0x00580740 / 0x00580910) are
  **pure physics** — force/impulse on the target, return leftover energy. No visuals, no damage.
  Confirms repair-tractor-analysis.md.

## Headless / dedicated-server implications (IMPORTANT)
- **Sound is NOT locality-gated in the skip sense.** `GetLocalPlayerShip()` returning NULL on a
  headless server only selects the *quieter volume branch*; the play sequence still runs.
  The real guards are `ship->Set (+0x20) != 0` and `set+0x74 != 0` (sound scene). If either is
  NULL the audio block is skipped entirely — that is what saves the headless server today.
- `DAT_0097fa89` (**GameLive**) in the pulse path is NOT a visual gate: it only decides whether the
  projectile records the firing ship's net ID (`ship+0x2E4` -> `projectile+0x14C`).
- Scene-graph touchpoints that must be stubbed: `PhaserBank::BeamOn` (NiAlloc 0xF8 + AttachChild),
  `FUN_004e6e90` (NiDirectionalLight x2 + AttachEffect), `FUN_004e78b0` / `FUN_004f8990`
  (geometry rebuild), `FUN_00578180` (Python `Create()` -> NIF nodes).

## Unrecovered
- Class name for the 0xF8 beam assembly (vtable 0x0088d5a4). Ghidra has **no function** at its
  vtable slot 0 (0x004e6e50) — the classic vtable-only-code gap. Needs the pefile+capstone
  escape hatch. It is NOT PhaserGraphic (that is the 0x138 child).
- Value of `_DAT_0088bf24` (the local-player volume constant) and `_DAT_00888a78`.
- The two 0x144 children built by `FUN_004e60c0` (glow/flare billboards?) — not named.
