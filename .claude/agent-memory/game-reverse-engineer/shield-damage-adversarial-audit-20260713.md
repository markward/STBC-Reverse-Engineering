# Shield / Collision Damage — adversarial re-audit (2026-07-13)

Independent verification of a prior agent's thesis on `docs/gameplay/collision-shield-interaction.md`.
Verdict: **PARTIALLY-CONFIRMED**. The mechanics are right; the *negative* conclusion ("does not
exist") is unsupportable because the corpus has a large, systematic hole.

## THE CORPUS HOLE (most important standing lesson)

`reference/decompiled/` contains **18,494** function bodies. It also references **4,170 distinct
address-taken `&LAB_00xxxxxx` symbols that are NOT function headers** — Ghidra never promoted them,
so their bodies are ABSENT from the dump. 253 of them fall in 0x00540000–0x005C0000 (ship / weapon /
damage). Named examples proven by adjacent registration strings:

| Addr | Real name (from registration string) |
|------|--------------------------------------|
| 0x0056AAE0 | `ShieldClass::HandleSetShieldStat` |
| 0x005AF9C0 | `ShipClass::CollisionEffectHandler` |
| 0x005AFAB0 | `ShipClass::HostCollisionEffectHandler` (thunk → FUN_005AFAD0) |
| 0x005AFCA0 | `ShipClass::PlanetCollisionHandler` |
| 0x005B00A0 | `ShipClass::Destroyed` |
| 0x005B0760/0810/0BF0/0C70/0E00/2810/2870 | other ShipClass handlers |

**Corollary — "zero grep hits for callers" proves NOTHING in this corpus.** Virtual methods and
event handlers are reached only through vtables / function pointers, so Ghidra prints no call site.
Confirmed zero-textual-caller functions that obviously *do* run: FUN_00595500, FUN_005AF630,
FUN_005AFAD0, DoDamage_CollisionContacts (0x005952D0), FUN_005791D0, FUN_00592C00.
=> Always distinguish **"absent from the dump"** from **"does not exist in the binary."**

## ShieldClass (single subsystem, ship+0x2C0)

SWIG-authoritative (mine `07_audio_input.c`):
- ship+0x2C0 = ShieldClass (`ShipClass::GetShields`); ship+0x2C4 = HullClass (`ShipClass::GetHull`).
  Both are ordinary members of the ship+0x284 subsystem linked list.
- shield+0xA8..+0xBC = `curShields[6]` (floats)
- shieldProps(+0x18)+0x60+i*4 = `GetMaxShields(i)`; +0x78+i*4 = `GetShieldChargePerSecond(i)`;
  +0x48 = total shield power (divided by 6 in BoostShield)
- shield+0x9C = shields-up byte; shield+0x14C..0x151 = per-facing "damaged" bytes
  (`IsShieldDamaged` / `SetShieldDamaged`)
- shield+0x40 = owner Ship. Ship+0x24C/0x250/0x254 = shield ellipsoid radii.

| Addr | SWIG name |
|------|-----------|
| 0x0056A420 | `ShieldClass::BoostShield(i, amount)` — cur[i] += (rate[i]*amt)/(power/6), clamp to max, return overflow |
| 0x0056A540 | `ShieldClass::GetShieldPercentage()` — min over 6 facings; 0 if cloaked or shields down |
| 0x0056A5C0 | `ShieldClass::SetCurShields(i, v)` — clamps to [0, max[i]] |
| 0x0056A620 | `ShieldClass::IsShieldBreached(i)` |
| 0x0056A670 | `ShieldClass::IsAnyShieldBreached()` |
| 0x0056A9C0 | `ShieldClass::RedistributeShields()` — pools all 6, refills evenly with max-clamp spillover |
| 0x0056AAD0 | `ShieldClass::GetOppositeShield(i)` — pairs (0,1)(2,3)(4,5) |
| 0x0056A690 | ray/segment → facing index or -1 (ellipsoid test, **AI-only caller in the dump**) |
| 0x0056A8D0 | dominant-axis → facing index |

### Facing index map (DEFINITIVE)
FUN_0056A8D0 scans candidates in order (+Y, +Z, +X, −Y, −Z, −X) and remaps → (0, 2, 5, 1, 3, 4):

`0 = +Y fore · 1 = −Y aft · 2 = +Z dorsal · 3 = −Z ventral · 4 = −X port · 5 = +X starboard`

Independently corroborated by `GetOppositeShield` pairing (0,1)(2,3)(4,5).

### Writers of curShields[] (rebuilt from scratch — prior agent's list of 4 is CORRECT *for the dump*)
Only: `SetCurShields` (0x0056A5C0), `BoostShield` (0x0056A420), `RedistributeShields` (0x0056A9C0),
and `FUN_00593C10` (death/AoE explosion — uniform 1/6 split per facing, calls SetCurShields).
No indirect/memcpy/base-pointer writer exists anywhere else in the 19 files.

## WeaponHitEvent (the +0x58 struct) — IDENTIFIED
Ctor `FUN_005B8750`, size **0x60**, vtable **0x008944E0**, event ID **0x00800064**, IsA **0x8127**.
Field map is SWIG-proven:

| Off | Field |
|-----|-------|
| 0x2C | WeaponType (0=phaser, 1=torpedo) |
| 0x30 | ObjectHitNormal vec3 |
| 0x3C | ObjectHitPoint vec3 |
| 0x48 | WeaponInstanceID |
| 0x4C | Radius (default 1.0f) |
| 0x50 | Condition (default 1.0f) — shield strength at hit; drives the shield-glow size |
| 0x54 | Damage |
| **0x58** | **IsHullHit** (byte, ctor default 0) |
| 0x5C | FiringPlayerID |

Serialize 0x005B8A50 / deserialize 0x005B8B10 / copy 0x005B89D0. `FUN_005B88E0`=GetWorldHitPoint,
`FUN_005B8980`=GetWorldHitNormal.

**Producer of IsHullHit: NOT IN THE CORPUS.** The factory `FUN_00595500` builds the event but leaves
+0x58 at the ctor default; it has zero textual callers → its caller (the weapon impact / shield
absorption code) is in the un-promoted set. `FUN_005AF010` (= `ShipClass::WeaponHitHandler`, event
0x00800064) only *reads* +0x58 and is **100% cosmetic** (shield glow via FUN_005AF160 + Python
`Effects.TorpedoShieldHit` / `PhaserHullHit` / `TorpedoHullHit`, then a DamageVolume for hull scarring).

## Collision: two independent pipelines, BOTH run
- **HP path** — `FUN_005AFAD0` (reached via `ShipClass::HostCollisionEffectHandler` thunk @0x005AFAB0).
  Gate: `IsHost(0x0097FA8A) || !GameLive(0x0097FA89)`.
  `dmg = (force@contact+0x40 / mass@ship+0xD8) / nContacts@contact+0x38`; `if (dmg > 0.01) dmg = dmg*900 + 500`.
  Per contact → `FUN_005AFD70(localPos, &dmg, 1.5f, otherObject, includeHull=1)`.
- **VISUAL path** — `DoDamage_CollisionContacts` (0x005952D0): `radius = clamp((force/mass/n)*0.1 + 0.1, .., 0.5)`,
  then `DoDamage(contactPos, radius, 6000.0f)`.
  **`DoDamage` (0x00594020) is the DamageVolume/hull-scarring system, NOT HP.** Its params are
  (localPos, RADIUS, strength) — param_2 is divided by object scale, proving it's a size. It gates on
  ship+0x140, NiAllocs 0x38 bytes, calls `FUN_004BBDE0` → volume, then `ProcessDamage` (0x00593E50)
  scales by ship+0x1B8/+0x1BC and pushes it through ship+0x128[] (count ship+0x130) via FUN_004B1FF0.
  The `6000.0f` is a volume-strength constant, not damage.
- `CollisionDamageWrapper` (0x005B0060) calls BOTH (`FUN_005AFD70` then `DoDamage_FromPosition`) —
  direct proof the HP and visual systems coexist.

## Subsystem damage chain
`FUN_005AFD70` = Ship::DamageSubsystemsInRadius(pos, &dmg, radius, source, includeHull).
  → `FUN_005AECC0` collects subsystems from ship+0x284 within radius (always appends the hull
    subsystem ship+0x2C4; if includeHull==0 and >1 candidate, *removes* it)
  → per subsystem: `FUN_005AF4A0` = **`ShipClass::DamageSystem(subsys, amt, source, destroyIfZero)`**
    (SWIG-confirmed via 0x0060BDE0); accumulates overflow, writes total back to *param_2
  → `FUN_0056C470` = `ShipSubsystem::SetCondition(v)` — writes +0x30, clamps to max, updates the
    condition fraction at +0x34, fires event 0x0080006B.
`FUN_005AF5F0` = `ShipClass::DestroySystem(subsys)` (SWIG 0x0060BEE0).
**None of these touch shield+0xA8.** Damaging a ShieldClass only damages the shield *generator*.

## Hull HP
`ship+0x14C` = hull HP (float); `ship+0x150` = destroyed byte. Proven by two independent alive-tests:
`FUN_0056C470` gates its event on `owner+0x14C >= DAT_008E5C18`, and `FUN_00593C10`'s AoE target
filter requires `target+0x14C >= DAT_008E5C18 && target+0x150 == 0`.
Sole damage writer in the dump: **`FUN_00592C00`** — subtracts, and on going negative fires event
**0x0080004F (`ShipClass::Destroyed`)**, clamps hull, sets +0x150 = 1, and calls `FUN_00593C10(1.0f)`
(the death AoE). Its entry float-compare decompiles inverted vs. every other alive-test — Ghidra
artifact, read it as `>=`. Other +0x14C writes are serialization only (0x00595650 write / 0x00595890 read).
`FUN_00592C00` has zero textual callers (virtual) — so the DamageSystem → hull-HP link is not visible.

## Misc confirmed names
- `FUN_004570D0` = `TGGeomUtils::LineSphereIntersection` (SWIG 0x005E8820)
- `FUN_005AF630` = Ship's weapon-damage entry (virtual): builds a hit visual, then calls FUN_005AFD70
- `FUN_00483940` = AI approach-angle scorer; the ONLY dumped consumer of the shield facing test
