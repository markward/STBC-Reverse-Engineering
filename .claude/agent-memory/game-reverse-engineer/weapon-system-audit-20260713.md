# WeaponSystem audit (2026-07-13) — weapon-firing-mechanics.md Parts 3/4 + net handlers

## Weapon vtable — SETTLED by SWIG (07_audio_input.c)
| Slot | Name | Oracle |
|---|---|---|
| +0x78 | `Weapon::StopFiring` | swig_Weapon_StopFiring (0x0060F910) calls vtable+0x78 |
| +0x7C | `Weapon::Fire(dt,flag)` | swig_Weapon_Fire (0x0060F980) |
| +0x80 | `Weapon::FireDumb(dt,flag)` | swig_Weapon_FireDumb (0x0060FA20) — **NOT "supplementary fire"** |
| +0x84 | `Weapon::CanFire` | swig_Weapon_CanFire (0x0060FAC0) |
WeaponSystem vtable +0x94 = `SetGroupFireMode` (swig_WeaponSystem_SetGroupFireMode 0x00610EB0).

**0x005833F0 is `Weapon::StopFiring` base impl** (`this->targetID(+0x8C) = 0`), NOT an
"abstract return-0 stub". The 2026-05-28 "C1" correction that renamed it was wrong; the
ORIGINAL doc (+0x78 = StopFiring) was right.

## Field offsets — SETTLED by SWIG
Weapon: +0x18 property, +0x24 parentSystem, +0x88 `IsFiring`(byte), +0x8C `TargetID`,
+0x90/94/98 target offset vec3 (written by FUN_00584F70), +0x9C fire-delay timer.
WeaponProperty: +0x48 `Dumbfire`(byte), +0x50 `Groups`(uint bitmask).
WeaponSystem: +0x1C numWeapons, +0x20 weapon array, +0xA8 `IsTryingToFire`,
+0xAC `ForceUpdate`(bool), +0xB0 `GroupFireMode`, +0xB4 lastWeaponIdx, +0xB8 `FiringChainMode`,
+0xBC `LastGroupFired`, +0xC0 targetListCount, +0xC4/+0xC8 target list head/tail, +0xCC freelist,
+0xD8 `NumFiringChains`, +0xDC firing-chain list head.
WeaponSystemProperty: +0x50 `SingleFire`, +0x51 `AimedWeapon`.

**FUN_00583270 = `Weapon::IsDumbFire()`** (property+0x48) — doc's "GetCanFireFlag" is a
misidentification. It gates the FireDumb fallback in UpdateWeapons.
**FUN_00583240 = `Weapon::IsMemberOfGroup(g)`** (property+0x50 bitmask).

## Firing chains / groups
A **group** = one bit in `WeaponProperty::Groups` (1-based id, ≤32).
A **firing chain** = a node in the list at WeaponSystem+0xDC whose first dword is a uint
**group bitmask**. FUN_00586220 = GetFirstGroup (lowest set bit +1), FUN_00586250(g) =
GetNextGroup. Chains are authored as a STRING (`WeaponSystemProperty::GetFiringChainString`).
FUN_00584FC0(i) = GetFiringChain(i); FUN_00584FA0 = SetFiringChainMode (guards on +0xD8).

## Network
- **BeamFire (0x1A) serializer = FUN_00575480** (previously undocumented). Wire:
  `[0x1A][i32 weaponObjId][u8 beamTypeIdx(+0x14C)][cvec3 dir][u8 flags b0=param2,b1=hasTarget][if b1: i32 targetId]`
- TorpedoFire (0x19) serializer = FUN_0057CB10.
- **Both serializers dual-path on `DAT_0097FA8A` (IsHost)**: `==0` (CLIENT) →
  `FUN_006B4C10(net+0x20, msg, 0)` send-to-host; `!=0` (HOST) → `FUN_006B4DE0(&DAT_008E5528, msg)`
  send-to-named-group. It is **client-vs-host, NOT MP-vs-SP** — the doc's "Clar2" is wrong.
- **FUN_006B4DE0(char* groupName, msg)** = SendTGMessageToGroupByName (binary search over
  net+0xF4 comparing strings). So **DAT_008E5528 is a group-NAME STRING, not an int group id.**
  It is a *different* string from `s_Forward_008d94a0` ("Forward") — group registration at
  0x0069E590 registers both as separate groups.
- Receive-side relay (0x0069FBB0/0x0069F930/0x0069FDA0) resolves the group by the literal
  name "Forward" via FUN_006A2FC0, temporarily removes the sender from the group
  (FUN_006A2E60), broadcasts with FUN_006B4EC0, then re-adds (FUN_006A2D90). Gate = IsHost
  (+ "sender != self" for the two weapon handlers).

## Constants table = LARGELY FABRICATED
**Zero** of these DAT_ symbols appear anywhere in reference/decompiled: 0x00888B54, 0x00888B58,
0x00888860, 0x00890550, 0x00893170/74/78/7C/80/84, 0x00893830, 0x008936C0, 0x0088B9C0,
0x0088BEAC, 0x0088BF24. Ghidra folds .rdata float loads into literals, so the *values* are
recoverable from the decompiles but the *addresses* are unverifiable without the binary.
- 0x008E53DC is **NOT a constant**: it's `PhaserBank::g_MaxPhaserRange`, a mutable static
  exposed via SWIG (swig_PhaserBank_Get/SetMaxPhaserRange @ 0x00618F30 / 0x00618F60).
- 0x0088BEAC/0x0088BF24 were attributed to "TorpedoTube::SetupTorpedo (FUN_0057DA20)" —
  **FUN_0057DA20 is not SetupTorpedo**, it posts event 0x00800066 (ET_TORPEDO_FIRED). No floats.

## Gotcha
`FUN_00859B2A` (the "rand_float" in TryFireWeapon) decompiles to `__cintrindisp2()` — Ghidra
could not resolve it. "Random float" is plausible from context but UNVERIFIED.
