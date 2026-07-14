# damage-system.md audit (2026-07-13, 2nd pass) — verdict MOSTLY-CONFIRMED, 6 real errors

Audits the **rewritten** `docs/gameplay/damage-system.md` (the one produced from
[[hp-damage-pipeline]] + [[visible-damage-vs-hp-damage]]). Its central thesis (two systems; HP =
subsystem condition; 0x29 is cosmetic) is CONFIRMED. These are the residual errors.

## 1. DamageSystem has NO live-MP bypass (doc's biggest error)
`ShipClass::DamageSystem` 0x005AF4A0 reads NEITHER 0x0097FA89 nor 0x0097FA8A. Its two early-outs
are unconditional:
- `this == PlayWindow(0x0097E238)+0x54 && *(0x0097E238+0x60) != 0` -> return 0   (SP god-mode)
- `ship+0x2EA == 0` -> return 0   (**Hurtable**)
The GameLive bypass the doc attributes to DamageSystem lives ONLY in the collision handler's own
pre-check (0x005AFAD0). **Consequence: Hurtable(+0x2EA) is absolute. A dedicated server whose ships
have Hurtable=0 applies ZERO damage through every path.** Doc's dedicated-server implication #6 is
inverted and dangerous.

## 2. Ship flag names recovered from SWIG (doc used descriptive placeholders)
| offset | SWIG name | wrapper |
|---|---|---|
| ship+0x2E9 | **Invincible** | swig_ShipClass_IsInvincible 0x00609CF0 / SetInvincible 0x00609C70 |
| ship+0x2EA | **Hurtable** | swig_ShipClass_IsHurtable 0x00609DF0 / SetHurtable 0x00609D70 |
| ship+0x2EC | **CollisionDamageDisabled** | IsCollisionDamageDisabled 0x0060C1C0 / DisableCollisionDamage 0x0060C140 |

## 3. 0x00593C10 is `DamageableObject::ApplySplashDamage`, not "DoAreaOfEffectDamage"
SWIG settles the field names: `SetSplashDamage(damage, radius)` 0x00609200 writes **+0x154 damage,
+0x158 radius**; GetSplashDamage 0x00609290 / GetSplashDamageRadius 0x00609300.
**`loadspacehelper.py:100` sets it on EVERY ship: `SetSplashDamage(hull.GetMaxCondition()*0.1,
ship.GetRadius()*2.0)`** — every ship's death blast = 10% of its own max hull over 2x its radius.
Extra gate the doc omits: also requires `self+0x20 != 0 && *(self+0x20 + 0xF4) != 0`.

## 4. FUN_00434E00 DOES apply the 0x8003 type filter — doc's "downgrade to unverified" is wrong
Body: if param_1 != 0 -> `FUN_0040fde0(0x8003, id)`; else hash-lookup then
`if (!obj->IsA(0x8003)) return NULL;`. The 0x8003 filter is real on BOTH paths.

## 5. TakeWeaponDamage's hull gate is on the FIRING PHASER BANK, not the target's shields
`FUN_00570b20` = **PhaserBank::Cast** (IsA 0x802C) — proved by swig_PhaserBank_Cast 0x006186A0.
0x005AF630 does: `bDamageHull = 1; if (desc+0x08 == 1) { pb = PhaserBank::Cast(FIRER);
if (pb && pb->+0xAC == 0) bDamageHull = 0; }`. PhaserBank+0xAC = EnergyWeapon PowerSetting.
=> low-power phasers are barred from absorbing on the hull (subsystem-only damage) — the shipped
"set phasers to low to disable subsystems" mechanic. Nothing shield-related happens here.
0x005AF630 also applies a **physics impulse** to firers passing IsA(0x8006) (uses firer+0xD8 mass) —
undocumented.

## 6. Subsystem positions are UNIT-NORMALIZED by the ship's bounding radius
`GetWorldPosition` 0x0056C7B0 = shipNode.pos(+0x88) + M(+0x64) * (sub.pos(+0x78) * shipNode.
boundingRadius(+0x94)). The collision path divides its contact point by +0x94 before calling
ApplyDamageAtPoint, so it matches. **Therefore radiusBonus=1.5f and property radius +0x44 are in
units of the ship's bounding radius** -> a 1.5-radius sphere around a hull-surface contact engulfs
essentially every subsystem. Collision applies the FULL damage to ~every targetable subsystem.
OQ1 (world-space points from AddDamage / ApplySplashDamage) is confirmed and is worse than stated:
those points are neither rotated nor normalized.

## 7. All 6 "byte-confirmed" DAT_ float symbols in the doc are FABRICATED
Zero occurrences in the corpus: DAT_008944BC, DAT_008944B8, DAT_00888A78, DAT_00893F28,
DAT_0088BF28, DAT_008887A8. The VALUES (900/500/0.01/0.1/0.1/0.5) are correct — Ghidra folds them
as literals. Never cite a DAT_ address for a float.
Real ones that DO exist: DAT_008E5C1C (DamageGeometryEnabled), DAT_008E5C18 (the "infinite
lifetime" sentinel; compared in SetCondition, Update 0x00592C00, and ApplySplashDamage's target
filter). DamageVolume vtable is `PTR_LAB_0088c6c4` (address correct).

## 8. Event-handler registration table (from 0x005AB6A0 / 0x00593xxx registrars)
| name string | fn | event |
|---|---|---|
| ShipClass::WeaponHitHandler | FUN_005AF010 | 0x00800064 |
| ShipClass::CollisionEffectHandler | LAB_005AF9C0 | 0x00800050 | **doc never mentions this one** |
| ShipClass::HostCollisionEffectHandler | **LAB_005AFAB0** (body 0x005AFAD0) | 0x008000FC |
| DamageableObject::CollisionEffectHandler | LAB_005952B0 (-> DoDamage_CollisionContacts 0x005952D0) | 0x00800050 AND 0x008000FC |

## 9. Only the REFRESH SCHEDULER is MP-gated, not the geometry system
0x00593F30's gate `(ship+0x1C4 == 0) && DAT_008E5C1C && (GameLive == 0)`. DoDamage, ProcessDamage,
volume alloc, handler dispatch and chunk enqueue all still run in a live MP game. "Geometry is
disabled in live MP" is an overstatement.
ProcessDamage also calls `FUN_00593EE0(volume)` (refs it, hands it to FUN_004B2120) between the
handler loop and the scheduler — the doc's walker prose omits this call entirely.
ProcessDamage has 3 callers: DoDamage, Handler_Explosion_0x29, and **FUN_00595890** (undocumented).

See [[hp-damage-pipeline]], [[visible-damage-vs-hp-damage]], [[swig-name-recovery-technique]].
