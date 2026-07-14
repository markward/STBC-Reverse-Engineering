# Self-destruct / damage primitive audit (2026-07-14)

Audit of `docs/gameplay/self-destruct-pipeline.md` against `reference/decompiled/` + raw PE disasm.
The doc is **substantially wrong on the core primitive**. Ground truth:

## Names (all from SWIG wrappers in 07_audio_input.c — ground truth)
| Addr | Real name | Notes |
|---|---|---|
| 0x005AF5F0 | **ShipClass::DestroySystem(ShipSubsystem*)** | swig 0x0060BEE0. `__thiscall`, ECX=ship, 1 stack arg. NOT "DoDamageToSelf" |
| 0x005AF4A0 | **ShipClass::DamageSystem(sys, float dmg, attacker, int forceKill)** | swig 0x0060BDE0 ("OOf|Oi"). `ret 0x10`. General primitive, NOT a self-destruct "_Inner" |
| 0x0056C310 | ShipSubsystem::GetMaxCondition | = property(+0x18)+0x20 |
| 0x0056C330 | **ShipSubsystem::IsCritical** | = property+0x24 (byte) |
| 0x0056B960 | **ShipSubsystem::GetDisabledPercentage** | = property+0x40 (float) |
| 0x0056C470 | ShipSubsystem::SetCondition | raises ET_SUBSYSTEM_HIT 0x0080006B |
| 0x005AFEA0 | ShipClass::Die/OnDeath | single caller = DamageSystem |
| 0x006A1AA0 | GetShipFromPlayerID | scans Sets, matches ship+0x2E4 == NetPlayerID |
| 0x004069B0 | GetPlayerShip | `*(DAT_0097E238 /*PlayWindow*/ + 0x54)` |

## Ship field map (SWIG-settled)
- +0x2C4 = **Hull** (`ShipClass::GetHull`, swig 0x00609Fxx) — **NOT the PowerSubsystem**
- +0x2E4 = NetPlayerID · +0x2E9 = **Invincible** · +0x2EA = **Hurtable** · +0x2EB = DestroyBrokenSystems
- +0x14C = death time, init'd to FLT_MAX (DAT_008E5C18) by ctor 0x00590CB0; `< FLT_MAX` == already dying
- Subsystem +0x40 = parent ship (`GetParentShip`), +0x44 = Invincible, +0x30 = condition, +0x34 = ratio

## DamageSystem (0x005AF4A0) exact behavior
1. `this == GetPlayerShip() && PlayWindow[+0x60] != 0` → return 0.0f (god mode)
2. `ship+0x2EA (Hurtable) == 0` → return 0.0f
3. `new = sys[+0x30] - dmg`; return value = overkill (`-new` if new<=0, else 0)
4. if `new<=0 || forceKill` → new = 0
5. if `ship+0x2E9 (Invincible)==1 && sys->IsCritical()==1` → new = maxCond * **0.01f** (DAT_00888A78), overkill=0, forceKill=0 → **ship survives** (this is NOT a "cascade self-destruct" branch)
6. if `sys+0x44 (Invincible)==1 && new/max < GetDisabledPercentage()` → new = (disabledPct + 0.01f) * max
7. `SetCondition(sys, new)` — the COMPUTED value, not literal 0
8. death iff `(new<=0 || forceKill) && sys->IsCritical()` → `ShipClass::Die(attacker)` 0x005AFEA0

`DestroySystem(sys)` = `DamageSystem(sys, sys->GetMaxCondition(), NULL, 1)`. Ship comes from **ECX**, never from sys+0x40.

## DestroySystem call sites (6, byte-scanned)
0x0050D132 (UI self-destruct; Ghidra hole) · 0x005AFD56 (ShipClass self-destruct executor, Ghidra hole ~0x005AFCB0-0x005AFD6B) · 0x005B355B (Ghidra hole, subsystem-list destroy loop) · 0x0060BF64 (swig) · 0x006A01D3 (opcode 0x13 handler) · 0x006A0E18 (**MultiplayerGame::DeletePlayerHandler**, registered at 0x006A0CA0)

## Repair-list chain (closes doc's internal contradiction)
SetCondition → **ET_SUBSYSTEM_HIT 0x0080006B** (only when cond<max AND ship not already dying: `ship==0 || ship+0x14C >= FLT_MAX`) → RepairSubsystem handlers (0x005658D0 HandleHitEvent / 0x00565A10) → **FUN_00565900** posts **ET_ADD_TO_REPAIR_LIST 0x008000DF** when GameLive && IsHost. So repair-list traffic on death is REAL; the doc's appendix "not involved" is wrong.
