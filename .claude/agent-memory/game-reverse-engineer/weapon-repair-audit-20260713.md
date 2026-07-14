---
name: weapon-repair-audit-20260713
description: Verified facts for Weapon/EnergyWeapon/PhaserBank/TorpedoTube/RepairSubsystem — class sizes, vtables, offsets, real function names; corrects combat-mechanics-re.md §4/§5
metadata:
  type: project
---

# Weapon + Repair audit (2026-07-13, source-of-truth pass)

Audited `docs/gameplay/combat-mechanics-re.md` §4/§5 against `reference/decompiled/`.
Names recovered via [[swig-name-recovery-technique]].

## Corrected class hierarchy (sizes from scalar deleting dtors)
| Class | vtable | size |
|---|---|---|
| ShipSubsystem | 0x00892FC4 | 0x88 |
| PoweredSubsystem | 0x00892D98 | — |
| RepairSubsystem | 0x00892E24 | 0xC0 |
| **Weapon** | **0x00893834** | — |
| EnergyWeapon | 0x008930D8 | — |
| PhaserBank | 0x00893194 | 0x128 |
| TorpedoTube | 0x00893630 | 0xB0 |
| TractorBeamProjector | 0x008936F0 | 0x100 |
| TractorBeamSystem | 0x00893794 | 0x100 |

**0x00892FC4 is ShipSubsystem, not Weapon** (docs had this wrong).

> **2026-07-13 SUPERSEDED on parentage.** This memo asserted TorpedoTube descends from
> EnergyWeapon — that is WRONG. Per the SWIG oracle (App.py shadow classes + `ancestors:` comments
> + ctor chains), **TorpedoTube derives Weapon directly**, and **Weapon derives ShipSubsystem
> directly** (not PoweredSubsystem). See [weapon-class-hierarchy.md](weapon-class-hierarchy.md) for
> the definitive tree, sizes, IsA IDs and the real vtable slot names. The vtable addresses and sizes
> in the table above are correct.

## Offsets (getter+setter agreement)
- ShipSubsystem: +0x18 property, +0x1C child count, +0x24 **parent system ptr**,
  +0x30 Condition (absolute), +0x34 **ConditionPercentage (0..1)**, +0x40 owner Ship ptr
- PoweredSubsystem: +0x78 NormalPowerWanted, +0x88 PowerReceived, +0x8C PowerWanted,
  +0x90 PowerPctWanted, +0x94 PowerPct, +0x98 NormalPowerPct, **+0x9C IsOn**
- Weapon: +0x88 IsFiring flag, +0x8C TargetID. `CanFire` = **virtual at vtable+0x84**
  (NOT a field, NOT property+0x48)
- EnergyWeapon: **+0xA0 ChargeLevel**, +0xAC PowerSetting
- EnergyWeaponProperty: +0x68 MaxCharge, +0x6C RechargeRate, +0x70 NormalDischargeRate,
  +0x74 MinFiringCharge, +0x78 MaxDamage, +0x7C MaxDamageDistance, +0x80 FireSound,
  +0x84 IndicatorIconNum, +0x88/+0x8C icon X/Y  — **all six doc offsets CONFIRMED**
- PhaserSystem: **+0xF0 = PowerLevel** (target of SetPhaserLevel / opcode 0x12)
- TorpedoTube: +0xA0 NumReady, +0xA4 LastFireTime, +0xA8 SkewFire,
  **+0xAC = float* (pointer to heap timer array)**, not an inline array
- TorpedoTubeProperty: +0x84 ImmediateDelay, +0x88 ReloadDelay, +0x8C MaxReady
- TorpedoSystem: +0xF4 ammo-count array (indexed by type), +0x114 CurrentAmmoType,
  +0x118 total NumReady
- RepairSubsystem: +0xA8 count, +0xAC head, +0xB0 tail, +0xB4 node freelist,
  +0xB8 chunk list, +0xBC grow=2. Queue node: +0 payload, +4 next, +8 prev (append at tail)
- RepairSubsystemProperty: +0x4C MaxRepairPoints, +0x50 NumRepairTeams — CONFIRMED

## Real function names
| Addr | Name |
|---|---|
| 0x00572B80 | PhaserBank::UpdateCharge(dt, powerFrac) |
| 0x00572B00 | PhaserBank discharge-rate-by-PowerLevel (0→0.35, 1→1.0, 2→1.0, else 0.0) |
| 0x00562210 | **PoweredSubsystem::Cast** (type 0x801C) — NOT "ship is alive" |
| 0x0056C350 | **ShipSubsystem::IsDisabled** (recursive) — NOT "is alive" |
| 0x0056B960 | ShipSubsystem::GetDisabledPercentage (property+0x40) |
| 0x0056C470 | ShipSubsystem::SetCondition (writes +0x30, derives +0x34 = cond/maxCond) |
| 0x0057B230 | **TorpedoSystem**::SetAmmoType(int type, char flag) |
| 0x0057D8A0 | TorpedoTube::ReloadTorpedo |
| 0x0057D9A0 | TorpedoTube::UnloadTorpedo |
| 0x0057C9E0 | TorpedoTube::Fire (Weapon::Fire override) |
| 0x00565520 | **RepairSubsystem::AddSubsystem** |
| 0x00565900 | RepairSubsystem::AddToRepairList |
| 0x00565890 | RepairSubsystem::IsBeingRepaired (scans only first NumRepairTeams nodes) |
| 0x00564FE0 | RepairSubsystem::GetProperty |

## Key behavioral corrections
- **Phaser recharge** = RechargeRate(prop+0x6C) × **weapon's own ConditionPercentage(+0x34)**
  × dt × powerFrac. The doc's "power_level" term is actually the bank's health ratio.
  Non-local-player ships get a flat **×1.25** (a literal, not `DAT_00890550`); gate is
  `DAT_0097FA89 (GameLive)` + `PlayWindow(0x0097E238)+0x54 != weapon+0x40`.
- **Charge freezes** while firing at PowerLevel 0/1 — recharge only runs when IsFiring==0,
  discharge only when IsFiring==1 AND PhaserBank+0xF4 ∈ {2,3}. Third state exists.
- **Torpedo fire opcode 0x19 is sent by BOTH client and host**, gated on `DAT_0097FA89`
  (GameLive), not "if host". Host → SendTGMessageToGroup("Forward"); client → unicast to host.
- **RepairSubsystem::AddToRepairList** posts event **0x008000DF** only when
  `DAT_0097FA89 && DAT_0097FA8A` (live MP AND host) — an AND, not "host or single-player".
- **The repair-rate function does not exist in the decompiled dump.** Region
  0x005651C0..0x00565520 is undisassembled; `FUN_005652A0` cited by the docs is not a
  function entry. The min()/divisor formula is currently **unverifiable** from source.
- ReloadTorpedo posts event **0x00800065**; SetAmmoType posts **0x00800067**
  (+ **0x00800068** when flag==1).
</content>
