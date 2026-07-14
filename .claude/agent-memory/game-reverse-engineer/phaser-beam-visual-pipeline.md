# Phaser BEAM VISUAL pipeline (2026-07-14, Ghidra MCP + capstone)

## The visual classes (address range 0x004E4xxx-0x004E7xxx)
| Addr | Role |
|---|---|
| **0x004E6AB0** | `PhaserBeam::ctor(PhaserProperty*, ShipClass*)` — 0xF8-byte NiNode subclass, vtable **0x0088D5A4**. prop @+0xE8, ship @+0xEC. Attaches 5 children. |
| **0x004E40A0** | beam-tube mesh ctor (0x138 B, vtable **0x0088D410**) — child 0 |
| **0x004E60C0** | glow-sprite ctor (0x144 B, vtable **0x0088D4F0**) — children 3 & 4. Texture hard-coded `Data/Textures/Tactical/PhaserLights.tga` |
| lights | 0x154 B, vtable **0x008898B0** — children 1 & 2 |
| **0x004E6E90** | `PhaserBeam::StartRampUp(now, dur)` (dur=**0.35 s** const 0x3EB33333) |
| **0x004E7200** | `PhaserBeam::UpdateRampUp(now, aimAngle)` → 1 when t==1 |
| **0x004E75B0** | `PhaserBeam::BeginLasing(now, dur)` (dur=**0.25 s** const 0x3E800000) |
| **0x004E7580** | timer-expired test (now >= +0xF0 + +0xF4) |
| **0x004E78B0** | `PhaserBeam::Update(origin, dir, length, now)` |
| **0x004E4EB0** | beam-mesh `SetDirectionAndLength(dir, len, bHit)` |
| **0x004E5040** | vtable **slot 35 (+0x8C)** — the tapered-tube tessellation |
| **0x004E6030** | `+0x124 += dt * TextureSpeed(+0x10C)` (texture scroll) |
| child accessors | 0x004E7B00=child0, 0x004E7AC0=1, 0x004E7AB0=2, 0x004E7AE0=3, 0x004E7AF0=4 (all -> `NiNode::GetAt` 0x004321A0) |

PhaserBeam fields: **+0xF0 = timer start**, **+0xF4 = timer duration** (NOT the phaser's own +0xF0/+0xF4).

## PhaserBank vtable = **0x00893194**
+0x78 StopFiring 0x00571200 · +0x7C Fire 0x00570FE0 · +0x84 CanFire 0x00571E60 · **+0x90 SetPowerSetting 0x00570F60**
(found by scanning .rdata for the 4 dwords — these 4 funcs are NOT defined in Ghidra)

## Beam state machine (PhaserBank+0xF4)
1 = ramp-up (0.35 s, beam mesh culled, 2 glow sprites + 2 lights converge along emitter arc)
2 = extending (0.25 s, beam length = t * traceLength, tapered tip)
3 = sustain (full length, blunt tip at impact)

## Corrections to docs/gameplay/weapon-firing-mechanics.md
- **"draw depth 0.9 local / 0.6 remote" is WRONG — it is SOUND VOLUME.** The block at
  0x00571F8D-0x0057204C looks up TWO sounds by name (`<FireSound>Start` @+0xC0,
  `<FireSound>Loop` @+0xC4), sets `snd+0x68 = 0.9` (own ship, via 0x004069B0 = PlayWindow+0x54)
  or `0.6` (other ship); Start gets vol-0.01. `snd+0x12=1` = loop flag on the Loop sound.
  Play handles -> PhaserBank **+0xA4 / +0xA8**.
- **0x00575270 is `PulseWeapon::GetDamageScale`, NOT the phaser beam scale.** Proven by
  `swig_PulseWeapon_GetDamageScale` (0x00619400) calling it; other callers are 0x005762B0/0x00576080.
  The PHASER damage scale table is inside 0x00572A50: DAT_00893170/74/78 = **0.25 / 0.5 / 0.5**
  keyed on PhaserSystem+0xF0 PowerLevel.
- PhaserBank::SetPowerSetting has its OWN table 0x00893188/8C/90 = **0.5 / 1.0 / 1.0**;
  writes `this+0xD4 = GetProperty()->+0x54 * scale` (property +0x54 = unidentified WeaponProperty field).

## PhaserProperty field map (SWIG-derived, 0x0063CF50-0x0063ECA0)
+0x94/0x98 ArcWidthAngleMin/Max · +0x9C/0xA0 ArcHeightAngleMin/Max · +0xC8 PhaserTextureStart ·
+0xCC PhaserTextureEnd · +0xD0 PhaserWidth · **+0xD4 OuterShellColor** · **+0xE4 InnerShellColor** ·
**+0xF4 OuterCoreColor** · **+0x104 InnerCoreColor** (each NiColorA, 4 floats) ·
+0x114 NumSides(int) · +0x118 MainRadius · +0x11C TaperRadius · +0x120 CoreScale · +0x124 TaperRatio ·
+0x128 TaperMinLength · +0x12C TaperMaxLength · +0x130 LengthTextureTilePerUnit · +0x134 PerimeterTile ·
+0x138 TextureSpeed · **+0x13C TextureName** · +0x140 Width · +0x144 Length
(inherits EnergyWeaponProperty: +0x68 MaxCharge, +0x6C RechargeRate, +0x70 NormalDischargeRate,
+0x74 MinFiringCharge, +0x78 MaxDamage, +0x7C MaxDamageDistance, +0x80 FireSound)

## Scene-graph parenting
- Created: attached to **ship+0x18** (ship's root NiNode) via NiNode::AttachChild (vtable+0x9C).
- State 1->2: **re-attached to Set+0xA4** (the Set's effects/root node) — beam leaves ship space.
- StopFiring: `parent = beam+0x18 (m_pkParent)`, `parent->vtable[0xA0](out, beam)` = DetachChild,
  then refcount--. **No fade-out.** Sounds stopped in the same function.
- NiAVObject layout confirmed: +0x18 m_pkParent, +0x54..0x5C local translate, +0x60 local scale,
  +0x64 local rotation (3x3), +0x88..0x90 world translate. vtable +0x50 SetAppCulled / +0x54 GetAppCulled.

## Other constants
g_MaxPhaserRange 0x008E53DC = **700.0** · damage tick interval 0x008E53E0 = **0.5 s** ·
0x0088C548 = 10.0 (2nd-raycast overshoot) · 0x009A28D4 = PI (runtime-init) ·
taper clamps 0x0088D4E8 = 0.35, 0x0088D4EC = 0.8
