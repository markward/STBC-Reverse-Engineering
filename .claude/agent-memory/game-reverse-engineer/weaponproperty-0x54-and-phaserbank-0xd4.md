# OQ-D closed: WeaponProperty+0x54 and PhaserBank+0xD4 (2026-07-14, capstone raw disasm)

## WeaponProperty+0x54 = **DamageRadiusFactor** (float)
SWIG pair proves it: `swig_WeaponProperty_GetDamageRadiusFactor` **0x0063BE40** reads
`*(float*)(prop+0x54)`; `swig_WeaponProperty_SetDamageRadiusFactor` **0x0063BEB0** writes it.
(Adjacent map: +0x48 Dumbfire(bool) · +0x4C WeaponID · +0x50 Groups · **+0x54 DamageRadiusFactor** ·
+0x58 IconNum · +0x5C IconPosX · +0x60 IconPosY.)
Non-virtual C++ getter **`Weapon::GetDamageRadiusFactor` 0x00583260** = `call 0x00583230 /*GetProperty*/;
fld [eax+0x54]; ret`. (0x00583270 = `Weapon::IsDumbfire` → prop+0x48. 0x00583230 = `Weapon::GetProperty`.)
Only 5 callers of 0x00583260: 0x00570F4F, 0x00570FA3 (PhaserBank), 0x0057EE1F (TractorBeamProjector),
**0x005B65A3** (ShipClass AoE/damage-radius code — the *live* consumer, reads the property fresh),
0x0060FD7E (`swig_Weapon_GetDamageRadiusFactor` 0x0060FD30).

## PhaserBank+0xD4 = cached DamageRadiusFactor × powerScale — **DEAD FIELD (no reader)**
Writers (only two in the whole binary, both `fstp [esi+0xD4]`):
- **0x00570F40 `PhaserBank::SetProperty`** (vtable 0x00893194 **+0x60**) → base EnergyWeapon::SetProperty
  (0x0056FBD0) then `+0xD4 = GetDamageRadiusFactor()` (unscaled).
- **0x00570F60 `PhaserBank::SetPowerSetting`** (vtable **+0x90**) → `+0xAC = level`;
  `+0xD4 = GetDamageRadiusFactor() * scale`.
- `TractorBeamProjector::SetProperty` **0x0057EE10** (vtable 0x008936F0 +0x60) caches the same value at
  +0xD4, never scales it. Base `EnergyWeapon::SetPowerSetting` **0x0056FB00** = `this+0xAC = level` only.

**No reader exists.** Exhaustive byte scan of .text for disp32 `D4 00 00 00` memory operands (the ONLY
possible encoding of +0xD4 — 0xD4 can't be a disp8): every float `fld/fmul [reg+0xD4]` site belongs to
**PhysicsObjectClass** (`+0xCC/+0xD0/+0xD4` = angular-velocity direction vec3, scaled by +0xE0 —
sites 0x00579A43, 0x0057FED0, 0x005A0873) or to unrelated classes. Zero reads inside
0x0056E000–0x00581000 (the weapon TU).

### Third "MED == HIGH" shipped quirk
Power-setting scale table read from .rdata: **0x00893188 = 0.5, 0x0089318C = 1.0, 0x00893190 = 1.0**
(raw 3F000000 / 3F800000 / 3F800000); default (level>2) also 1.0. Joins:
phaser damage scale 0x00893170/74/78 = **0.25 / 0.5 / 0.5** and discharge rate {0.35, 1.0, 1.0}.
Moot anyway since +0xD4 is never read.

## Weapon::CanFire / Weapon::FireDumb are fail-safe base stubs — CONFIRMED
- **0x0056FA00 `Weapon::FireDumb`** = `xor al,al; ret 8` (2 stack args → FALSE)
- **0x0056FA10 `Weapon::CanFire`** = `xor al,al; ret` (0 args → FALSE)
Vtable slots **+0x80 = FireDumb, +0x84 = CanFire**. Verified in `Weapon` (0x00893834),
`EnergyWeapon` (0x008930D8 — inherits both unchanged), `PhaserBank` (0x00893194: FireDumb inherited,
CanFire overridden = 0x00571E60), `TractorBeamProjector` (0x008936F0: CanFire = 0x0057F2B0).
They belong to **Weapon**, not EnergyWeapon (the doc's label is off by one class).

## 0x005859D0 = `IsCachedValidTarget(ObjectClass*)` — per-frame valid-target set
Global singly-linked set: head **DAT_0098D32C**, count 0098D328, tail 0098D330, freelist
0098D334/38/3C. Membership test walks `node[0] == obj`, returns bool.
- Rebuilt by **FUN_005856D0(ShipClass*)** (clears, then harvests candidates from the ship's weapon
  systems at +0x2B4/+0x2B8/+0x2BC/+0x2C8/+0x2D4 via FUN_00585910, which resolves each entry through the
  object registry FUN_00434E00 / global 0x0099A67C, then filters with **FUN_005671D0 =
  `Weapon::IsValidTarget(obj)`**: rejects if subsystem inactive (FUN_0056C350 / this+0x9C), if the
  target's ship is **cloaked** (ship+0x2DC cloak subsystem, +0xAC == 1), or if
  `target->+0x20 != owner->+0x20` (different Set — ObjectClass+0x20 = Set*).
- Sole caller of the rebuild: **`SetClass::Update` FUN_0040FFB0 at 0x004100F6** — per ship, per frame,
  immediately before invoking vtable+0x64 (Update) on ship+0x2B8 (PhaserSystem) and ship+0x2D4
  (TractorSystem). So the set is scratch state scoped to one ship's weapon tick.
- Consumers: **PhaserBank::Fire @0x0057106E** and **TractorBeamProjector::Fire @0x0057EE8C**. Both do
  `call 0x005852A0` (arc/range gate, thiscall, 3 args) then `call 0x005859D0(target)`; either failing →
  `vtable+0x78` (StopFiring) and return FALSE.
