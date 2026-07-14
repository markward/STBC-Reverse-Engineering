# Collision / Shield / Damage distributor — decompile audit (2026-07-13)

Audit of `docs/gameplay/collision-shield-interaction.md` against `reference/decompiled/`
(post merged-symbol refresh). Several load-bearing claims in that doc are WRONG. Key ground truth:

## Function identities (from reference/decompiled/05_game_mission.c)
| Addr | Real identity |
|------|---------------|
| 0x005B0060 | **Ship::AddDamage(NiAVObject* pEmitPos, float fRadius, float fDamage)** — vtable slot 85 (+0x154), SWIG `DamageableObject.AddDamage` (fmt "OOff"). NOT a collision-specific wrapper. Called from Python (Effects.DeathExplosionDamage, mission `*Damaged.py`). No C++ collision caller found. |
| 0x005AFD70 | SubsystemDamageDistributor(pos, float* dmg, radius, source, flag) — __thiscall on ship, 5 stack args (RET 0x14) |
| 0x005AECC0 | BuildSubsystemHitList — walks ship+0x284, SKIPS power ss in proximity pass, then FORCE-ADDS power ss (ship+0x2C4) unconditionally |
| 0x005AEB90 | Proximity test, RECURSES into subsystem children (+0x1C count/+0x20 array). Gate: FUN_0056C340()==1 && curHP>0 && dist² < (GetRadius() + searchRadius)² → **ADDITIVE** radius expansion |
| 0x005AF4A0 | Ship::DamageSubsystem(ss, dmg, source, forceKill) — 4th arg = FORCE-KILL, not "unused". Gates: godmode (this==FUN_004069B0() && *(PlayWindow+0x60)), ship+0x2EA. Min-condition floor via ss+0x44 + FUN_0056B960. On death → FUN_005AFEA0(source) (kill attribution) |
| 0x0056C470 | ShipSubsystem::SetCondition — receiver = **SUBSYSTEM** (not ship). +0x30 HP, +0x34 ratio, +0x40 owner ship, +0x04 objID. Allocs 0x2C = TGObjPtrEvent (ctor 0x00403290), type 0x0080006B |
| 0x00593650 | DoDamage_FromPosition — world→**ship-local** normalize, calls 0x00594020 |
| 0x00594020 | DoDamage — **COSMETIC** damage-volume path; gated on ship+0x18 && **ship+0x140** (damage mesh); NiAlloc(0x38) → FUN_004BBDE0 → ProcessDamage |
| 0x005AFAD0 | **Real per-contact collision HP damage**: converts each contact to ship-local, calls 005AFD70 with radius **1.5f**, source = *(collInfo+8) |
| 0x005952D0 | DoDamage_CollisionContacts — visual only (DoDamage w/ fixed 6000.0f) |
| 0x005AF420 | Weapon visual: DoDamage(pos, radius = 2 × hit+0x4C, damage = 0.5 × hit+0x54) — radius doubled, damage halved (doc had these swapped) |

## THE BIG ONE: shields are NOT per-facing subsystems
- ShieldClass = **ONE** subsystem (IsA **0x8028**, CT prop 0x8137, size 0x15c, vtable 0x00892F34), stored at ship+0x2C0, present once in ship+0x284.
- `curShields[6]` at ShieldClass+0xA8; max at property(+0x18)+0x60+i*4.
- The ONLY code that decrements curShields[] in the whole decompiled corpus: AoE loop (0x00593C10, 1/6 uniform) + SWIG SetCurShields (0x0056A5C0) + RedistributeShields.
- **FUN_005AFD70 never touches curShields[]** — it damages subsystem *condition* (+0x30). For ShieldClass that's the generator's HP, not the facing charge.
- ⇒ The doc's thesis "collision damage is directionally absorbed by shield facings via 005AFD70" is FALSE.

## Misc
- FUN_00570B20 casts to **0x802C = PHASER** (not torpedo). FUN_005AF630's check is: weapon-system type (param_3+8) == 1 (WST_PHASER) && phaser+0xAC == 0 → flag=0 (power-ss carve-out). Default flag = 1.
- Power-ss exclusion polarity confirmed: `flag==0 && hitCount>1` → remove ship+0x2C4.
- ship+0x284 = list head; +0x288 tail; +0x28C freelist; +0x280 count.
- 0x00991438 in the decompile is a **SWIG type descriptor**, not TGEventManager (CLAUDE.md globals table is suspect).
- FUN_006DA2A0 → FUN_006DE330 = event queue append (head/tail/count; event+0x24=next, +0x1A refcount).
