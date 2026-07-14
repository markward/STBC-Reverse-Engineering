# Targeting system — adversarial audit of docs/gameplay/targeting-system.md (2026-07-14)

Verdict: the doc's field map (+0x21C/+0x220/+0x224/+0x228..0x230) is CORRECT. Almost everything
else about consumers, weapons, AI and network authority is wrong or fabricated.

## SWIG ground truth (authoritative names, from 07_audio_input.c)
| Addr | Real name |
|---|---|
| 0x005AE070 | ShipClass::SetTargetable (writes ship+0x2E8, then calls 0x00567C20) |
| 0x005AE140 | ShipClass::IsPlayerShip |
| 0x005AE170 | **ShipClass::GetTarget** (resolve +0x21C via Set at ship+0x20; auto-clear) |
| 0x005AE1B0 | ShipClass::SetTarget(objHandle) |
| 0x005AE1E0 | **ShipClass::SetTarget(name)** — the Python-visible SetTarget |
| 0x005AE210 | ShipClass::SetTarget(ObjectClass*, ShipSubsystem*) — internal hub |
| 0x005AE2C0 | **ShipClass::SetTargetSubsystem** |
| 0x005AE430 | **ShipClass::UseTargetOffsetTG(bool, TGPoint3*)** (doc calls it Ship_SetTargetOffset) |
| 0x005AE630 | ShipClass::GetTargetSubsystem (+0x220 → global registry FUN_006F0EE0) |
| 0x005AE650 | ShipClass::GetTargetOffsetTG |
| 0x005AE6D0 | **ShipClass::GetNextTarget** |
| 0x0040FE80 | **SetClass::GetNextObject(id)** — binary search of SORTED ARRAY at set+0x30, count +0x34, idx+1 wrap |
| 0x0040FF00 | **SetClass::GetPreviousObject(id)** — same, idx-1 wrap (NO ShipClass::GetPrevTarget exists) |
| vtable +0xC8 | ObjectClass::IsTargetable |
| vtable +0xCC | **ObjectClass::CanTargetObject(obj)** (doc's "IsValidTargetCandidate") |
| WeaponSystem vtable +0x90 | **StopFiring()** — NOT "OnTargetChanged" |
| Weapon +0x8C | targetID (swig_Weapon_GetTargetID); +0x90..+0x98 = target offset vec |
| WeaponSystem +0xC4 | target list head; entry = {+0:targetID, +4..+0xC: offset} |
| 0x00584080/90, 0x00584750, 0x00584CC0, 0x005845A0 | WeaponSystem IsInTargetList / RemoveFromTargetList / ClearTargetList / UpdateTargetList / StopFiringAtTarget |

## Big corrections
- **0x005B0BB0 is ShipClass::StopFiringAllWeapons**, not "NotifySubsystemsTargetChanged":
  walks ship+0x284, filters type 0x801D (WeaponSystem), calls vtable+0x90 = StopFiring.
- **Target change IS sent on the wire from CLIENTS.** MultiplayerGame ctor registers
  `MultiplayerGame::ChangedTargetHandler` for 0x800058 under `if (DAT_0097fa8a == 0)` —
  0x0097FA8A = **IsHost**, so the gate is CLIENT-ONLY, not "SP-only". The doc's headline
  ("not replicated, zero work for OpenBC") is wrong for the client→host direction.
  (09_multiplayer_game.c:6291.) Only StateUpdate 0x1C truly carries no target fields.
- **`_DAT_00888860` does not exist in the corpus — fabricated.** AI scoring (0x00489BD0) is a
  9-term weighted sum with per-AI weights at cfg+0xA0..+0xC0; the "other ships targeting my
  candidate" term is a COUNT × weight(+0xC0), and there's a Python dict lookup of key "Priority".
- 0x005B0E00 "ShipClass_SetTargetHandler" and 0x005B0FA0 "DEAD_Ship_SaveCheckpoint" are ABSENT
  from reference/decompiled. No function outside ShipClass's own methods writes +0x21C.
  0x005B0E80 is Ship_InitObject (overlaps the doc's claimed spans).
- Target offset vector is in **target-local space** (0x00509CE0 raycasts the target hull and
  inverse-transforms the hit), not world space.
- 0x00567C20 = "object targetability changed" (clears the PLAYER's target when
  obj->IsTargetable()==false) + sensor-contact refresh. Ship death clears target at **0x005AFEA0**
  (calls SetTarget(0) + StopFiringAllWeapons).
- Suspected shipped bug: 0x005AE2C0 compares **ship+0x21C** (target obj id) against the new
  subsystem's id (+4) instead of ship+0x220 → the "changed" test is effectively always true.
