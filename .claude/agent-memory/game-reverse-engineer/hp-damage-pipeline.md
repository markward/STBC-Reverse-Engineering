# The REAL HP damage pipeline (audited 2026-07-13)

Corrects `docs/gameplay/damage-system.md`. DoDamage/ProcessDamage/DamageVolume = COSMETIC only
(see visible-damage-vs-hp-damage.md). This file = the HP side.

## Where HP lives
- **All HP is subsystem condition.** `ShipSubsystem+0x30` = current condition (SWIG
  `ShipSubsystem_GetCondition` 0x0060CF90). `+0x34` = condition/max cached ratio.
- **Hull = a ShipSubsystem at ship+0x2C4** (SWIG `ShipClass_GetHull` 0x00609F70 returns ship+0x2C4).
  It has `IsCritical=1`, so destroying it kills the ship. THERE IS NO SEPARATE HULL-HP FIELD.
- **Shields = ShieldClass at ship+0x2C0** (SWIG `ShipClass_GetShields`). curShields[6] floats at
  `shield+0xA8..+0xBC` (SWIG Get/SetCurShields). Facing max at `shieldProp+0x60+i*4`.
  `shield+0x9C` = shields-up byte. ShieldClass size 0x15C, vtable 0x00892F34, ctor 0x0056A000.
- `ship+0x14C` = LifeTime (NOT hp); `ship+0x150` = expired flag.

## ShipSubsystem layout (verified via SWIG)
| off | meaning |
|-----|---------|
| +0x18 | SubsystemProperty* (shared template) |
| +0x1C / +0x20 | child count / child array (`GetChild` = FUN_0056C570) |
| +0x30 | **condition (HP)** |
| +0x34 | conditionPercentage |
| +0x40 | parent Ship* |
| +0x44 | byte: "has disabled floor" |
| +0x78..0x80 | position, **SHIP-LOCAL model space** (GetWorldPosition FUN_0056C7B0 transforms it) |
Property: +0x20 maxCondition, +0x24 isCritical, +0x25 isTargetable, +0x40 disabledPct,
+0x44 radius, +0x60+i*4 shield facing max.

## Core functions
| addr | real name | notes |
|------|-----------|-------|
| 0x005AF4A0 | `ShipClass::DamageSystem(sub, dmg, attacker, bDestroy)` | **THE ONLY HP DECREMENTER.** SWIG-confirmed (`ShipClass_DamageSystem`, "OOf\|Oi"). Returns OVERFLOW damage. |
| 0x005AF5F0 | `ShipClass::DestroySystem(sub)` | SWIG-confirmed. = DamageSystem(sub, maxCond, 0, bDestroy=1) |
| 0x0056C470 | `ShipSubsystem::SetCondition(f)` | writes +0x30, clamps to max, recomputes +0x34, fires event 0x0080006B |
| 0x005AFD70 | `Ship::ApplyDamageAtPoint(localPt, float* dmg, radiusBonus, attacker, bDamageHull)` | collects hit subsystems, calls DamageSystem on each, writes SUM OF OVERFLOWS back to *dmg |
| 0x005AECC0 | collect-subsystems-at-point | walks ship+0x284; **always appends hull (ship+0x2C4)** |
| 0x005AEB90 | recursive sphere test | \|pt - sub.pos(+0x78)\|^2 < (sub.radius + radiusBonus)^2; recurses children |
| 0x005AFEA0 | `Ship::Destroyed(attacker)` | fires event 0x0080004E |
| 0x005B0060 | `ShipClass::AddDamage(NiAVObject* src, float radius, float dmg)` | vtable+0x154 (SWIG `DamageableObject_AddDamage`). Calls ApplyDamageAtPoint(src+0x88=**world** pos) AND DoDamage_FromPosition (cosmetic). |
| 0x00593C10 | `DamageableObject::DoAreaOfEffectDamage(scale)` | the explosion HP routine; called from lifetime-expiry (FUN_00592C00) |
| 0x005AFAD0 | `ShipClass::HostCollisionEffectHandler` (entry 0x005AFAB0) | collision HP |
| 0x005AF630 | weapon HP entry (no xrefs — virtual) | calls ApplyDamageAtPoint(pt,&dmg,desc+0xC,src,hullFlag) |
| 0x005AF010 | `ShipClass::WeaponHitHandler` (event 0x00800064) | **visual/Python effects ONLY, no HP** |
| 0x00595500 | MakeWeaponHitEvent(pos,dir,dmg,cond,desc,target,firer) | WeaponHitEvent size 0x60, vtable 0x008944E0, ctor 0x005B8750 |

## DamageSystem (0x005AF4A0) semantics
```
if (this == LocalPlayerShip && *(0x0097E238+0x60)) return 0;   // SP god-mode
if (!ship+0x2EA) return 0;                                     // damage disabled
newCond = sub->cond(+0x30) - dmg;  maxCond = prop+0x20
overflow = (newCond <= 0) ? -newCond : 0
if (newCond <= 0 || bDestroy) {
    newCond = 0
    if (ship+0x2E9 == 1 && sub->IsCritical()) { newCond = 0.01*max; overflow = 0; bDestroy = 0; }
}
if (sub+0x44 == 1 && newCond/max < prop->disabledPct)
    { newCond = (disabledPct + 0.01)*max; overflow = 0; }
sub->SetCondition(newCond)
if ((newCond <= 0 || bDestroy) && sub->IsCritical()) ship->Destroyed(attacker)
return overflow
```
Every subsystem in the hit list gets the **full** damage (not divided). *dmg out = sum of overflows.

## Collision (0x005AFAD0)
Gate: `if (IsHost(0x0097FA8A) || !GameLive(0x0097FA89))` = authoritative side only.
`dmg = (effect+0x40 energy / ship+0xD8 mass) / effect+0x38 contactCount`;
`if (dmg > 0.01) dmg = dmg*900 + 500;` (<=0.01 passes through unscaled, i.e. negligible)
Per contact: world contact -> ship-local, then ApplyDamageAtPoint(local, &dmg, **1.5f = radius
bonus, NOT a shield scale**, effect+0x08 = other object, bDamageHull=1). `dmg` is carried
(overwritten with leftover) across contacts.

## Explosion AoE (0x00593C10)  — self+0x154 = damage, self+0x158 = radius
Sphere query around self; for each DamageableObject target != self:
`dmg = scale * self.damage * (1 - dist/self.radius)`; if shields up
(`target+0x2C0`, `+0x9C != 0`, not disabled) drain the 6 facings, each absorbing at most `dmg/6`;
remainder -> `target->ApplyDamageAtPoint(self.worldPos, &dmg, self.radius, self, 1)`.
**This is the ONLY C++ site that drains curShields[] on the damage side.**

## Network handlers — BOTH ARE COSMETIC-ONLY / NON-HP
- **Explosion 0x29 (0x006A0080)**: objectID -> CompressedVector4 pos -> CF16 radius -> CF16
  strength -> NiAlloc(0x38) DamageVolume -> `ProcessDamage`. **Applies ZERO HP.** It replicates
  the scorch geometry, not the blast. AoE HP is computed locally by 0x00593C10 on the
  authoritative side.
- **DestroyObject 0x14 (0x006A01E0)**: lookup via FUN_00434E00; if obj+0x20 == 0 -> FUN_0059FD30 +
  vtable+0x138(1,0) + scalar-deleting dtor; else delegate to (obj+0x20)->vtable+0x5C(objectID).
- **0x13 HostMsg (0x006A01B0)**: if IsHost -> `DestroySystem(ship+0x2C4)` = destroy hull =
  self-destruct.

## Open / unverified
- **World-vs-local space mismatch**: 0x005B0060 and 0x00593C10 pass WORLD points to
  ApplyDamageAtPoint, but 0x005AEB90 compares against subsys+0x78 which is ship-LOCAL
  (FUN_0056C7B0 proves it). Consequence: those two paths realistically only ever hit the
  always-appended HULL. Either a shipped bug or accepted behavior. Collision (0x005AFAD0)
  correctly converts to local.
- **Weapon shield-facing drain is NOT in the dump.** Only FUN_0056A5C0/0056A420/0056A9C0 write
  curShields, and none is called from a weapon path. `reference/decompiled/` has a gap between
  ~0x0056AE30 and 0x0056B830 (ShieldClass region) — the absorb routine is almost certainly there.
  FUN_005AF630 and FUN_00595500 (both weapon-hit entry points) have ZERO xrefs in the dump, so
  the weapon-hit resolver itself is missing/virtual too.
