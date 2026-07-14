# Phaser / EnergyWeapon audit (2026-07-13) — corrects weapon-firing-mechanics.md Part 1

## THE BIG ONE: three different "power/mode" fields were conflated

| Field | Real identity | Oracle |
|---|---|---|
| EnergyWeapon **this+0xAC** | **PowerSetting** (int, per-bank, default 1 from ctor 0x0056F950 `in_ECX[0x2b]=1`) | `swig_EnergyWeapon_GetPowerSetting` 0x00617E70 reads +0xAC |
| PhaserSystem **parent+0xF0** | **PowerLevel** (int; what opcode 0x12 SetPhaserLevel sets) | `swig_PhaserSystem_GetPowerLevel` 0x00618550 reads +0xF0 |
| PhaserBank **this+0xF4** | **BEAM STATE MACHINE** (1=ramp-up, 2=lasing, 3=sustain) — *** NOT intensity *** | writes at 0x00572800 (=1) and 0x00571F40 (=2, =3) |
| PhaserBank **this+0xF0** | **beam LENGTH** (distance to hit; own field, distinct from parent+0xF0) | 0x00572440 / 0x005722B0 use it to scale the beam dir vector |

`weapon-firing-mechanics.md` called +0xF4 "intensity_mode 0=LOW/1=MED/2=HIGH". Flat wrong.

## ShipSubsystem field map (SWIG-confirmed, 07_audio_input.c)
+0x18 Property, +0x1C NumChildSubsystems, +0x20 ChildSubsystems, +0x24 ParentSubsystem,
+0x30 **Condition** (absolute), +0x34 **ConditionPercentage** (0..1), +0x3C LastUpdateLength,
+0x40 **ParentShip**, +0x44 Invincible, +0x54 Position.
Weapon: +0x88 IsFiring/SetFiring (byte), +0x8C TargetID.
EnergyWeapon: +0xA0 ChargeLevel, +0xAC PowerSetting, +0xB0 = &(+0xBC) charge watcher, +0xBC ChargePercentage.
**this+0x34 is CONDITION PERCENTAGE, never a power level.** The doc's "+0x34 power_level" is wrong everywhere.

SubsystemProperty: +0x20 MaxCondition, +0x40 **DisabledPercentage** (NOT "condition/1000.0").
PoweredSubsystem: **+0x9C = IsOn**, +0x8C PowerWanted, +0x94 PowerPercentage.

## Corrected function semantics
- **0x00572B80 UpdateCharge(dt, powerFrac)**: `bVar2` gate reads **DAT_0097fa89 = GameLive** (NOT IsHost).
  Bonus 1.25x (folded literal; **DAT_00890550 does not exist**) applies when GameLive && PlayWindow(0x0097e238)+0x54 != this+0x40 ownerShip.
  Recharge = RechargeRate(prop+0x6C) * **ConditionPercentage(+0x34)** * dt * powerFrac.
  **FROZEN third state**: is_firing==1 && beamState(+0xF4) ∉ {2,3} → neither branch runs (beam ramp-up).
- **0x00572B00 discharge rate**: reads **parent+0xF0 PowerLevel**: 0→0.35, 1→1.0, 2→1.0, else 0.0. All folded literals; 0x0089317C/80/84 **do not exist**.
- **0x00572A50 damage**: `MaxDamage * OverallConditionPct * min(MaxDamageDistance / beamLength, 1.0) * scale * dt`.
  OverallConditionPct = this+0x34 * parent+0x34 (= `swig_Weapon_GetOverallConditionPercentage` 0x0060FCC0).
  **The doc's `charge / max_damage_distance` divisor is wrong** — it's maxDist/dist, a distance falloff, and charge is not in the formula.
  scale table from parent+0xF0: 0→0.25, 1→0.5, 2→0.5. **BUG: scale is left UNINITIALIZED when parent+0xF0 ∉ {0,1,2}.**
- **0x0056C350 = ShipSubsystem::IsDisabled** (`swig_ShipSubsystem_IsDisabled` 0x0060D7A0 calls it).
  = `condPct(+0x34) < prop+0x40 DisabledPercentage` OR (has children && *all* children disabled). Doc's pseudocode is wrong.
- **0x00562210 = PoweredSubsystem::Cast** (vtable+8 IsA 0x801C). NOT "GetShipFromParent".
- **0x0056FDF0 GetChargePercentage**: Cast(parent) → if `sys->IsOn (+0x9C)` && !IsDisabled → return +0xBC else 0.0. Nothing to do with "ship alive".
- **0x00574200 = PhaserSystem::SetPowerLevel**: posts event 0x008000E0, fans out to every child bank's **vtable+0x90** with the level, then writes system+0xF0. Resolves doc OQ1: the SYSTEM writes +0xF0, the banks receive SetPowerSetting.
- **0x00571F40 = the real PhaserBank::Fire body** (zero xrefs in corpus → only caller is the un-promoted vtable+0x7C 0x00570FE0). Starts beam via 0x00572800 (sets +0x88=1, +0xF4=1, +0xF0=0), posts events **0x00800081** and **0x0080007C (ET_WEAPON_FIRED)**, then runs the +0xF4 state machine 1→2→3.
- **0x00575480 = BeamFire (0x1A) sender**. Gate = **TGWinsockNetwork (0x0097FA78) != NULL** — NOT GameLive, NOT IsHost.
  Routing branches on **DAT_0097fa8a (IsHost)**: host/SP → SendTGMessageToGroup(Forward group DAT_008E5528); client → FUN_006b4c10(net+0x20, msg, 0).
  Wire matches handler 0x0069FBB0: `[0x1A][objid:i32][byte @param+0x14C][CV3 pos][flags:byte][opt target:i32 if bit1]`.
- **0x005722B0** applies the beam damage (calls 0x00572A50, resets time accumulator this+0x118).

## Not in the corpus (Ghidra never promoted; no Ghidra MCP / no binary this session)
0x00570FE0 Fire, 0x00571E60 CanFire, 0x00570F60 SetPowerSetting, 0x0056FA10, 0x0056FA00, 0x00570D58, 0x00571200.
Any claim about their bodies in the doc is **unverifiable from reference/decompiled** — the doc's 6-item CanFire gate list is explicitly labeled "reconstructed" and must not be treated as evidence.
