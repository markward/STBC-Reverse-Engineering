> [docs](../README.md) / [gameplay](README.md) / collision-shield-interaction.md

---
title: Collision-Shield Interaction
type: reference + explanation
audience: re-engineer
validated: 2026-07-13
methodology: FUNCTION_DOC_WORKFLOW_V5 + decompile-corpus audit + adversarial verification
binary:
  name: stbc.exe
  size: 6182400
  base: 0x00400000
status: partial — one central question OPEN (see OQ-A)
corpus_caveat: |
  Re-audited against reference/decompiled/ (18,494 promoted functions), then independently
  re-verified because the audit's conclusion was thesis-breaking. CRITICAL: the corpus omits
  4,170 pointer-referenced (&LAB_) code blocks — including several PROVABLY in the weapon/shield
  damage path (ShieldClass::HandleSetShieldStat at 0x0056AAE0, ShipClass::CollisionEffectHandler
  at 0x005AF9C0, ShipClass::HostCollisionEffectHandler at 0x005AFAB0). Virtuals and event
  handlers show ZERO callers even when they certainly run. Every negative statement in this doc
  is therefore phrased "absent from the dump", NEVER "does not exist". The prior version of this
  doc reasoned from absence and got a load-bearing claim wrong in BOTH directions.
evidence:
  - claim: "0x005B0060 is Ship::AddDamage — the vtable slot +0x154 override of DamageableObject::AddDamage, exposed to script as DamageableObject.AddDamage(pEmitPos, fRadius, fDamage). It is NOT a 'CollisionDamageWrapper'."
    address: 0x005B0060
    function: Ship_AddDamage
    confidence: high
    note: "C1 [HIGH] — proven by the SWIG wrapper swig_DamageableObject_AddDamage (0x00608D50, PyArg format 'OOff') which dispatches slot 0x154, and corroborated by reference/scripts/Effects.py calling pObject.AddDamage(pEmitPos, fRadius, fDamage) with a comment identifying the first arg as an NiAVObject. The first parameter is a SCENE NODE, not a 'collider'; +0x88 is its world translation."
  - claim: "Ship::AddDamage calls the subsystem damage distributor (HP) and then the DamageVolume chain (cosmetic), back to back. The two are not alternatives — they are the HP half and the visual half of one event."
    address: 0x005B0060
    function: Ship_AddDamage
    confidence: high
  - claim: "FUN_005AFD70 is DamageSubsystemsInRadius. It collects subsystems from the ship+0x284 list within a radius of the damage origin (via FUN_005AECC0), damages each, sums the overflow, and writes the remainder back through its damage pointer."
    address: 0x005AFD70
    function: DamageSubsystemsInRadius
    confidence: high
  - claim: "THESIS CORRECTION: ShieldClass is a SINGLE subsystem (IsA 0x8028, alloc size 0x15C, vtable 0x00892F34, stored at ship+0x2C0). The 6 facings are a float array INSIDE it at shield+0xA8. FUN_005AFD70 / FUN_005AF4A0 / FUN_0056C470 damage the shield subsystem's CONDITION field (+0x30) — the shield GENERATOR's HP — and never touch the facing array."
    address: 0x005AFD70
    function: DamageSubsystemsInRadius
    confidence: high
    note: "C2 [HIGH] — the prior doc's central thesis ('shield facings ARE in this list — they are regular subsystems', 'collision damage does directional per-facing shield absorption') is WRONG. Verified twice, independently."
  - claim: "The complete set of curShields[] (shield+0xA8..+0xBC) writers PRESENT IN THE DUMP is exactly four: ShieldClass::SetCurShields (0x0056A5C0), ShieldClass::BoostShield (0x0056A420), ShieldClass::RedistributeShields (0x0056A9C0), and the death/AoE explosion handler (0x00593C10). Rebuilt from scratch across indexed, base-pointer, int-index and memcpy forms."
    address: 0x0056A5C0
    function: shared
    confidence: high
    note: "Scope-limited to the 18,494 promoted functions — see OQ-A. This is NOT a claim that no other writer exists in the binary."
  - claim: "OQ-A ✅ CLOSED 2026-07-14 — the weapon-hit shield-absorption path is ShipClass::ApplyWeaponHit (0x005AED90), and the code that sets WeaponHitEvent.IsHullHit (+0x58) is its sibling ShipClass::TestHit (0x005AE730). Both are exactly what this doc predicted: unpromoted .rdata-vtable-only blocks with no Ghidra function object and zero xrefs. Recovered by raw PE disassembly."
    address: 0x005AED90
    function: ShipClass_ApplyWeaponHit_INV
    confidence: high
    note: "The diagnosis in this doc was right in every particular except the guessed address ranges (0x0056AAE0-0x0056ACC0 / 0x0056AE10-0x0056B830 / 0x005AF830-0x005AFAD0 do NOT contain it). The two functions sit at consecutive vtable slots: DamageableObject base 0x00893EC8/0xECC, ShipClass override 0x00894480/0x484. Shipped model: facing >=60% absorbs 100%; 10-60% leaks, ramping to 60% pass-through; <10% is not ray-tested at all and the shot falls through to hull. Drain is SetCurShields at 0x005AEF75. See docs/gameplay/damage-vfx-rendering.md."
  - claim: "The 'exactly four curShields[] writers' result above is UNCHANGED as a set — SetCurShields was always on the list — but its CALLER SET was incomplete. The weapon path calls SetCurShields from 0x005AEF75, which no corpus grep could see. So 'the only shield drain is splash/AoE' (asserted in damage-system.md and shield-system.md) is RETRACTED."
    address: 0x0056A5C0
    function: ShieldClass::SetCurShields
    confidence: high
    note: "Two distinct shield models ship side by side: WEAPONS pick one facing by dominant axis and apply a leak ramp; SPLASH/AoE splits evenly across all six facings with a damage/6 cap and ignores direction. Both are correct for their own path."
  - claim: "WeaponHitEvent: ctor 0x005B8750, size 0x60, vtable 0x008944E0, event ID 0x00800064, IsA 0x8127. Fields (SWIG-proven): +0x2C WeaponType (0=phaser, 1=torpedo), +0x30 ObjectHitNormal, +0x3C ObjectHitPoint, +0x48 WeaponInstanceID, +0x4C Radius (ctor default 1.0), +0x50 Condition (ctor default 1.0), +0x54 Damage, +0x58 IsHullHit (byte, ctor default 0), +0x5C FiringPlayerID"
    address: 0x005B8750
    function: WeaponHitEvent_Ctor
    confidence: high
    note: "New — the prior doc referred to this only as an anonymous 'hitInfo' struct."
  - claim: "FUN_0056A690 is a RAY/SEGMENT-vs-SHIELD-ELLIPSOID test, not GetFacingIndex(position). It transforms both segment endpoints into ellipsoid space (radii at ship+0x24C/+0x250/+0x254), calls TGGeomUtils::LineSphereIntersection (FUN_004570D0) against a unit sphere, and maps the hit point to a facing. Returns -1 on no intersection."
    address: 0x0056A690
    function: ShieldClass_RayEllipsoidTest
    confidence: high
    note: "C3 [MED] — the prior doc called it 'the ray-ellipsoid pre-gate' and then, in a later correction, mis-called it GetFacingIndex. It is the ray test, and it is the strongest candidate for the missing absorption path's geometry."
  - claim: "Shield facing map (FUN_0056A8D0, dominant-axis): 0 = +Y fore, 1 = -Y aft, 2 = +Z dorsal, 3 = -Z ventral, 4 = -X port, 5 = +X starboard"
    address: 0x0056A8D0
    function: ShieldClass_FacingFromVector
    confidence: high
    note: "New. Independently corroborated by ShieldClass::GetOppositeShield (0x0056AAD0), which pairs (0,1)(2,3)(4,5) — exactly the +/- axis pairs. Two unrelated functions agree."
  - claim: "ship+0x2C4 is the HULL subsystem (HullClass), exposed as ShipClass::GetHull — NOT the PowerSubsystem"
    address: 0x005AECC0
    function: CollectSubsystemsInRadius
    confidence: high
    note: "C4 [HIGH] — SWIG-authoritative. The prior doc called it the PowerSubsystem and built its entire 'power subsystem exclusion / collisions can hit the warp core' narrative on that. CONFLICTS with power-system.md, which must be re-checked — see OQ-B."
  - claim: "FUN_005AECC0 SKIPS the hull subsystem during the proximity pass and then UNCONDITIONALLY FORCE-ADDS ship+0x2C4 to the hit list at the end. The 6th argument to FUN_005AFD70 is therefore an includeHull flag: when 0 AND more than one subsystem was hit, the hull is REMOVED again."
    address: 0x005AECC0
    function: CollectSubsystemsInRadius
    confidence: high
    note: "C5 [HIGH] — reframes the prior doc's 'isCollision' parameter. The hull is in EVERY hit list regardless of distance; the flag controls whether it is then taken back out."
  - claim: "FUN_005AF4A0 is ShipClass::DamageSystem(subsystem, amount, source, destroyIfZero) — SWIG-confirmed at 0x0060BDE0. Its 5th argument is a FORCE-KILL flag, not an inert hardcoded '\\0'. The self-destruct path (FUN_005AF5F0) passes 1."
    address: 0x005AF4A0
    function: ShipClass_DamageSystem
    confidence: high
    note: "C6 [MED] — the prior doc treated the literal 0 as evidence that 'collision and weapon damage follow identical logic from this point'. The conclusion happens to hold for those two paths, but the parameter is not inert."
  - claim: "FUN_005AF4A0 applies four gates the prior doc omitted: (1) god-mode — if this is the local player ship and the PlayWindow god-mode byte (DAT_0097E238 + 0x60) is set, return 0; (2) ship+0x2EA damageable flag; (3) a force-kill/no-kill mode keyed on ship+0x2E9 that can REVIVE a destroyed subsystem to 1% of max; (4) a MINIMUM-CONDITION FLOOR (subsystem+0x44 flag, threshold from property+0x40) that clamps the new HP and ZEROES the overflow — the subsystem swallows the damage instead of passing it on."
    address: 0x005AF4A0
    function: ShipClass_DamageSystem
    confidence: high
    note: "New. Gate (4) is materially important for OpenBC: floored subsystems absorb damage rather than letting it cascade."
  - claim: "FUN_005AF4A0 forwards its `source` argument to the ship-death handler (FUN_005AFEA0) when the subsystem dies — this is the KILL ATTRIBUTION path"
    address: 0x005AFEA0
    function: ShipDeathHandler
    confidence: high
  - claim: "OQ1 (prior doc) CLOSED — FUN_005AFD70's `source` argument is NON-NULL in 3 of its 4 call sites. Ship::AddDamage passes NULL; the per-contact collision path passes the other colliding object; the weapon path passes the weapon/projectile; the AoE path passes the exploding object."
    address: 0x005AFD70
    function: DamageSubsystemsInRadius
    confidence: high
    note: "`source` is not decorative — it drives kill attribution. OpenBC must plumb it."
  - claim: "The REAL per-contact collision HP path is FUN_005AFAD0 (reached via the ShipClass::HostCollisionEffectHandler thunk at 0x005AFAB0). Damage = (force / mass) / numContacts; if that exceeds 0.01 it is rescaled as damage x 900.0 + 500.0. Per contact it calls FUN_005AFD70 with searchRadius 1.5 and source = the other colliding object."
    address: 0x005AFAD0
    function: Ship_ApplyCollisionDamage
    confidence: high
    note: "C7 [HIGH] — this function is entirely absent from the prior doc. It is where the 1.5 search radius actually comes from (Ship::AddDamage forwards its own fRadius argument instead)."
  - claim: "DoDamage (0x00594020) and its chain are the DamageVolume system — COSMETIC hull scarring. Signature is (localPos, RADIUS, strength): the second parameter is divided by object scale before use, proving it is a size, not a damage amount. Gated on ship+0x140 (the damage-mesh node), so it is a NO-OP on a headless server. It never touches hull or subsystem HP."
    address: 0x00594020
    function: DoDamage_DamageVolume
    confidence: high
    note: "C8 [HIGH] — cascades into damage-system.md and collision-detection-system.md. FUN_005952D0 (DoDamage_CollisionContacts) is therefore also cosmetic, and its clamped 0.1-0.5 value is a volume RADIUS while the inline 6000.0 is the volume STRENGTH — the prior docs had these two parameters swapped."
  - claim: "The merged-symbol dataset names 0x00593650 = DoDamage_FromPosition and 0x00594020 = DoDamage — the INVERSE of the prior doc's C2 attribution. The transform is world -> ship-local (then into the damage-mesh node's space at ship+0x140), not 'scene-root-relative'."
    address: 0x00593650
    function: DoDamage_FromPosition
    confidence: high
    note: "C9 [LOW] — naming only; the behavioral chain the prior doc described was right."
  - claim: "FUN_005AF010 is ShipClass::WeaponHitHandler and is ENTIRELY COSMETIC. It reads WeaponHitEvent+0x58 and branches to a shield-impact glow (+ Effects.TorpedoShieldHit) or to a hull-hit effect (+ a hull-scarring DamageVolume). It applies no HP and NEVER calls FUN_005AFD70."
    address: 0x005AF010
    function: ShipClass_WeaponHitHandler
    confidence: high
    note: "C10 [HIGH] — the prior doc claimed 'weapon damage ALSO calls FUN_005AFD70 (via FUN_005AF630)' from this handler and drew its whole 'weapon vs collision' comparison from it. The weapon HP path exists (FUN_005AF630 does call the distributor) but this handler is not on it."
  - claim: "FUN_005AF630's type check reads the WEAPON/DAMAGE DESCRIPTOR (param 3), not the weapon object: +0x8 = weapon-system type, +0xC = damage radius. Type 1 = PHASER (class 0x802C via FUN_00570B20), not torpedo. The rule is: if the firing system is a phaser AND phaser+0xAC is 0, pass includeHull=0. Default is 1."
    address: 0x005AF630
    function: Weapon_ApplySubsystemDamage
    confidence: high
    note: "C11 [HIGH] — the prior doc read this as a TORPEDO check on the weapon object and called the parameter 'isCollision'. Both wrong. Torpedoes and most weapons take the default (1) and behave like collisions."
  - claim: "The weapon cosmetic path (FUN_005AF420) calls DoDamage with radius = 2x the event radius and strength = 0.5x the event damage — RADIUS doubled, DAMAGE halved."
    address: 0x005AF420
    function: shared
    confidence: high
    note: "C12 [MED] — the prior doc's summary diagram claimed 'DoDamage(damage * 2.0, radius * 0.5)'. The factors are SWAPPED, and this is the cosmetic volume path, not HP."
  - claim: "AoE explosion (FUN_00593C10) VERIFIED: explicit 6-iteration loop over shield+0xA8, per-facing = damage x 1/6, absorbed = min(perFacing, facingHP), SetCurShields per facing, remainder forwarded to FUN_005AFD70. Gates: ship+0x2C0 non-null, shield+0x9C (shields up), not-cloaked (FUN_0056C350)."
    address: 0x00593C10
    function: AoE_ShieldDrain
    confidence: high
    note: "New detail: it also applies a DISTANCE FALLOFF — damage x (1 - dist/radius) — before the 1/6 split, and filters targets on hull HP / not-exploding / not-self."
  - claim: "FUN_0056C470 (ShipSubsystem::SetCondition) VERIFIED: writes +0x30, clamps to GetMaxCondition (FUN_0056C310), writes the condition RATIO to +0x34, and fires a 0x2C-byte TGObjPtrEvent of type 0x0080006B (SUBSYSTEM_HIT). Its receiver is the SUBSYSTEM, not the ship."
    address: 0x0056C470
    function: ShipSubsystem_SetCondition
    confidence: high
    note: "C13 [LOW] — the prior doc's C1 (TGObjPtrEvent, not TGCharEvent) is CONFIRMED, but its pseudocode passed `ship` as the receiver. The event also sets source=NULL and dest=the owning ship, which the prior doc omitted."
  - claim: "The SUBSYSTEM_HIT gate is: newHP < maxHP AND (the subsystem has no owner OR the owner's hull HP at ship+0x14C is above the alive threshold DAT_008E5C18)"
    address: 0x0056C470
    function: ShipSubsystem_SetCondition
    confidence: high
  - claim: "Hull HP is ship+0x14C (float); ship+0x150 is the destroyed byte. The only hull-damage writer in the dump is FUN_00592C00, which fires event 0x0080004F (ShipClass::Destroyed), sets +0x150, and triggers the death AoE. Do NOT confuse ship+0x14C with the HullClass subsystem at ship+0x2C4, which carries its own condition at +0x30."
    address: 0x00592C00
    function: Ship_ApplyHullDamage
    confidence: high
    note: "New. FUN_00592C00 has zero textual callers (it is a virtual), so the DamageSystem -> hull-HP link is not visible in the dump."
  - claim: "ShieldClass layout: +0x9C shields-up byte, +0xA8..+0xBC curShields[6], +0x14C..+0x151 per-facing damaged bytes. Properties: property+0x60+i*4 = GetMaxShields(i), property+0x78+i*4 = charge/sec, property+0x48 = shield power (divided by 6 in BoostShield)."
    address: 0x0056A420
    function: ShieldClass_BoostShield
    confidence: high
    note: "New — SWIG-proven rather than inferred."
  - claim: "Ship subsystem list: ship+0x280 count, +0x284 head, +0x288 tail, +0x28C free list. Ship_SetupProperties (0x005B3FB0) creates ShieldClass from CT property 0x8137 and the hull/power subsystem from 0x8138. Ship_LinkSubsystemToParent removes weapons (0x802A) from the +0x284 list but does NOT remove shields — ShieldClass stays in the list."
    address: 0x005B3FB0
    function: Ship_SetupProperties
    confidence: high
  - claim: "FUN_005AEB90 (per-subsystem range test) uses an ADDITIVE radius test — dist^2 < (subsystemBoundingRadius + searchRadius)^2 — and RECURSES into subsystem children (count at +0x1C, array at +0x20). It gates on the subsystem being targetable (property+0x25) and on curHP > 0, so dead subsystems are never re-hit."
    address: 0x005AEB90
    function: SubsystemInRange
    confidence: high
    note: "C14 [MED] — the prior doc said searchRadius was a MULTIPLICATIVE expansion ('within 1.5x their bounding radius'). It is additive."
  - claim: "Trace statistics in the prior doc (79,605 checks -> 229 damage events; 1,939 weapon hits -> 536 pass shields; '72% stopped at the ray-ellipsoid gate') are runtime figures, not static-analysis results, and the doc cited no source for them."
    address: null
    function: shared
    confidence: low
    note: "C15 — retained only as clearly-labelled unsourced runtime claims, and the 72% figure is doubly unsupported because it was attributed to a gate that is not the gate (C3)."
companions:
  - docs/gameplay/collision-detection-system.md
  - docs/gameplay/damage-system.md
  - docs/gameplay/shield-system.md
  - docs/gameplay/power-system.md
  - docs/protocol/tgobjptrevent-class.md
  - docs/gameplay/collision-rate-limiting.md
supersedes:
  - pre-v5
  - v5-2026-05-28
---

> [!CAUTION]
> **Re-audited and independently re-verified 2026-07-13. The central thesis of the prior version
> is wrong, and its replacement is an OPEN QUESTION rather than a new answer.**
>
> The prior doc asserted that shield facings are ordinary members of the ship's subsystem list and
> that collision damage therefore performs *directional per-facing shield absorption*. It does not.
> `ShieldClass` is a **single** subsystem; the six facings are a float array inside it; and the
> subsystem damage distributor never touches that array (C2).
>
> **[2026-07-14 — the caution below was RIGHT, and OQ-A is now CLOSED. Weapons DO drain shield
> facings, via `ShipClass::ApplyWeaponHit` (`0x005AED90`). See [OQ-A](#oq-a--the-missing-weapon-shield-absorption-path------closed-2026-07-14).
> Note the scope: *weapons* drain facings; *collision* still does not.]**
>
> But the obvious next inference — *"therefore weapon and collision damage do not drain shield
> facings at all"* — **is not a conclusion this corpus can support.** Shields visibly absorb
> phaser and torpedo fire in the shipped game. The code that does it is simply **not in the
> decompiled dump**: the dump omits 4,170 pointer-referenced code blocks, and the producer of the
> shield-absorbed flag is provably one of them (OQ-A).
>
> **Do not implement from this doc's negative space.** The one thing that is now certain is that
> the prior doc's OpenBC recommendation — "switch collision damage from area-effect to directed
> shield absorption via `FUN_005AFD70`" — pointed at a function that does no such thing.

# Collision-Shield Interaction

What happens to a ship's shields, subsystems and hull when something hits it. Detection is the
parent doc, [collision-detection-system.md](collision-detection-system.md).

## The correction, stated plainly                       [C2 — HIGH]

**ShieldClass is one subsystem, not six.**

| Fact | Value |
|------|-------|
| IsA class ID | `0x8028` |
| Allocation size | `0x15C` |
| Vtable | `0x00892F34` |
| Stored at | `ship+0x2C0` (exposed as `ShipClass::GetShields`) |
| Created from | CT property `0x8137`, in `Ship_SetupProperties` (0x005B3FB0) |
| Facing charges | `shield+0xA8 .. +0xBC` — **six floats inside the one subsystem** |
| Shields-up flag | `shield+0x9C` |
| Per-facing damaged bytes | `shield+0x14C .. +0x151` |
| Max per facing | `property+0x60 + i*4` |
| Charge/sec per facing | `property+0x78 + i*4` |
| Shield power | `property+0x48` (divided by 6 in `BoostShield`) |

It appears in the ship's subsystem list (`ship+0x284`) exactly **once**, as one entry. Ship's
subsystem-linking code strips weapons (class `0x802A`) out of that list but leaves shields in.

**The subsystem damage chain damages the shield GENERATOR, not the facings.** When
`DamageSubsystemsInRadius` (`FUN_005AFD70`) finds `ShieldClass` in range of a damage origin, it
passes it to `ShipClass::DamageSystem` (`FUN_005AF4A0`), which subtracts from the subsystem's
**condition** field at `+0x30` and hands it to `ShipSubsystem::SetCondition` (`FUN_0056C470`).
That `+0x30` value is the shield generator's hit points — the thing that reads "Shield Generator"
on the SSDiag. The facing array at `+0xA8` is never referenced anywhere in that chain.

So the prior doc's headline — *"Collision damage does **not** bypass shields... Shields absorb
collision damage per facing, and only the overflow reaches hull and subsystems"* — describes
machinery that is not there.

### Every facing-array writer in the dump

Rebuilt from scratch across indexed forms, base-pointer walks, int-index forms and bulk copies.
Exactly four writers are **present in the corpus**:

| Address | Name | Behavior |
|---------|------|----------|
| 0x0056A5C0 | `ShieldClass::SetCurShields(i, v)` | clamps to `[0, max[i]]` |
| 0x0056A420 | `ShieldClass::BoostShield(i, amt)` | adds charge, clamps to max, returns overflow |
| 0x0056A9C0 | `ShieldClass::RedistributeShields()` | pools all six and refills evenly, spilling over the per-facing max |
| 0x00593C10 | death / AoE explosion | the uniform 1/6 split (below) |

`FUN_005AFD70`, `FUN_005AF4A0` and `FUN_0056C470` appear on none of these paths.

## OQ-A — the missing weapon shield-absorption path     [✅ CLOSED 2026-07-14]

> [!NOTE]
> **OQ-A is closed, and this section's reasoning was vindicated in full.**
>
> The missing consumer is **`ShipClass::ApplyWeaponHit` (`0x005AED90`)**, and the code that decides
> `IsHullHit` is its sibling **`ShipClass::TestHit` (`0x005AE730`)** — consecutive vtable slots
> (`DamageableObject` base `0x00893EC8/0xECC`; `ShipClass` override `0x00894480/0x484`), overridden
> in place. Recovered by raw PE disassembly, because — exactly as predicted below — **they are among
> the unpromoted blocks**: `.rdata`-vtable-only bodies with no Ghidra function object and zero xrefs.
>
> **Every element of the diagnosis below turned out to be right:** the factory's caller is the weapon
> impact code; it computes `Condition`, sets `IsHullHit`, and drains the facing; the building blocks
> (`FUN_0056A690`, `FUN_0056A8D0`, `SetCurShields`) were present and merely lacked their consumer.
> The one thing that was wrong was the *address range* — the guessed windows
> (`0x0056AAE0–0x0056ACC0`, `0x0056AE10–0x0056B830`, `0x005AF830–0x005AFAD0`) do not contain it; the
> code sits at `0x005AE730` / `0x005AED90`.
>
> **The shipped model:** `TestHit` ray-tests the shield ellipsoid and picks a facing by dominant axis;
> `ApplyWeaponHit` then applies a **leak ramp** — a facing at **≥60% absorbs 100%**; between 10% and
> 60% it leaks, ramping linearly to **60% pass-through**; and **below 10% the facing is not ray-tested
> at all**, so the shot falls straight through to hull geometry. The drain is `SetCurShields`
> (`0x0056A5C0`) at call site `0x005AEF75`, gated `(IsHost || !GameLive)`.
>
> This is a **different model from the AoE/splash one** documented elsewhere in this file (even 1/6
> split across all six facings, direction irrelevant). Both ship. Both are correct — for their own
> path.
>
> Full treatment: **[damage-vfx-rendering.md § 1.1–1.2](damage-vfx-rendering.md)**. Promotion tooling:
> [tools/ghidra_create_vtable_functions.py](../../tools/ghidra_create_vtable_functions.py) — the
> "Ghidra pass that force-disassembles the `&LAB_` targets" this section asked for.
>
> **The methodological point is worth keeping.** This doc refused to turn "absent from the dump" into
> "absent from the game," and it was right to. The prose below is preserved as written.

---

*Original text, preserved (the diagnosis, not the conclusion, is what aged well):*

In the shipped game, shields absorb weapon fire. That is not in dispute — it is the core of the
combat model, it is visible on screen, and the engine plainly has the machinery for it. But
**the code that drains a facing on a weapon hit is not in `reference/decompiled/`.**

What we *can* see is the shape of the hole, and it is a very well-defined hole.

**The event.** Weapon impacts produce a `WeaponHitEvent` — ctor `0x005B8750`, size `0x60`, vtable
`0x008944E0`, event ID `0x00800064`, IsA `0x8127`. Its fields are SWIG-proven, not inferred:

| Offset | Field |
|--------|-------|
| 0x2C | `WeaponType` (0 = phaser, 1 = torpedo) |
| 0x30 | `ObjectHitNormal` (vec3) |
| 0x3C | `ObjectHitPoint` (vec3) |
| 0x48 | `WeaponInstanceID` |
| 0x4C | `Radius` (ctor default 1.0) |
| 0x50 | **`Condition`** (ctor default 1.0) |
| 0x54 | `Damage` |
| **0x58** | **`IsHullHit`** (byte, ctor default 0) |
| 0x5C | `FiringPlayerID` |

**The gap.** The event factory `FUN_00595500` fills every field **except `+0x58`**, leaving it at
the constructor's default. So the factory's **caller** decides whether the hit reached the hull —
and `FUN_00595500` has **zero textual callers in the entire corpus**, because it is reached
through a vtable. Its caller is one of the 4,170 unpromoted blocks.

That caller is the weapon-impact code. It is the code that must compute `Condition` (the shield
strength at the hit facing — the cosmetic handler uses `+0x50` to size the shield-impact glow),
decide `IsHullHit`, and drain the facing. **None of it is in the dump.**

**The building blocks are all present, and all unused by anything in the dump** — which is exactly
the signature of a path whose *consumer* is missing rather than one that does not exist:

- `FUN_0056A690` — a **ray/segment-vs-shield-ellipsoid test** (C3). It transforms both segment
  endpoints into ellipsoid space using the shield radii at `ship+0x24C/+0x250/+0x254`, calls
  `TGGeomUtils::LineSphereIntersection` (`FUN_004570D0`) against a unit sphere, and maps the hit
  to a facing. Returns **−1** when the segment misses the shield entirely. Its only caller in the
  dump is AI approach-angle scoring, which uses it *read-only*.
- `FUN_0056A8D0` — the **facing map** (below).
- `ShieldClass::SetCurShields` — the writer.
- The `Condition` and `IsHullHit` fields — the outputs.

**Missing address ranges**, for whoever closes this: the unpromoted blocks in
`0x0056AAE0–0x0056ACC0`, `0x0056AE10–0x0056B830`, and `0x005AF830–0x005AFAD0`, plus roughly 253
`&LAB_` targets across `0x00540000–0x005C0000`. Several are name-provable from adjacent
registration strings — `ShieldClass::HandleSetShieldStat` (0x0056AAE0),
`ShipClass::CollisionEffectHandler` (0x005AF9C0), `ShipClass::HostCollisionEffectHandler`
(0x005AFAB0), `ShipClass::Destroyed` (0x005B00A0).

**Promotion path**: a Ghidra pass that force-disassembles the `&LAB_` targets in
`0x0056A000–0x0056B900` and `0x005AF800–0x005AFB00` and re-exports. The answer lives there.

Until then, this doc says only what it can prove: *the subsystem damage distributor does not drain
facings.* It does **not** say that nothing does.

### The shield facing map                               [new]

`FUN_0056A8D0` (`ShieldClass::GetFacingFromPoint`) maps a **ship-local** vector to a facing index by
dominant signed axis. **This table is confirmed correct** (re-verified 2026-07-14), and the shipped
constant names are now attached:

| Index | Axis | **Shipped constant** | Facing |
|-------|------|------|--------|
| 0 | +Y | `FRONT_SHIELDS` | fore |
| 1 | −Y | `REAR_SHIELDS` | aft |
| 2 | +Z | `TOP_SHIELDS` | dorsal |
| 3 | −Z | `BOTTOM_SHIELDS` | ventral |
| 4 | −X | `LEFT_SHIELDS` | port |
| 5 | +X | `RIGHT_SHIELDS` | starboard |

Names from `App.py` 6329–6336, backed by literal strings in `.rdata`; plus `NO_SHIELD = −1`,
`NUM_SHIELDS = 6`.

> [!CAUTION]
> **The corroboration this section originally offered was unsound — the table is right, but not for
> the reason given.** It claimed `ShieldClass::GetOppositeShield` (`0x0056AAD0`) "pairs (0,1) (2,3)
> (4,5), so two unrelated functions agree." **`GetOppositeShield` is a shipped defect.** Its entire
> body is `MOV EAX,[ESP+4]; DEC EAX; RET 4` — it returns `i − 1`, not `i ^ 1`. It is correct only for
> odd indices; `FRONT (0)` returns `−1` (`NO_SHIELD`), `TOP (2)` returns `REAR`, `LEFT (4)` returns
> `BOTTOM`. It is inert in stock BC (no C++ caller, no script caller), but it is **not** a witness to
> anything.
>
> The table stands on better evidence: the temp array at `0x0056A8DA` is built `{y, z, x}` and the
> two scan loops walk `+y,+z,+x` then `−y,−z,−x` into a six-arm jump table; and the shipped hardpoint
> data independently fixes the axes (`sovereign.py` forward torpedoes at `y = +0.700`, aft at
> `y = −0.650`, port impulse at `x = −0.600`) and the strengths (`FRONT = 11000` vs `REAR/LEFT/RIGHT
> = 5500`).

## The damage entry points

### `Ship::AddDamage` (0x005B0060)                      [C1 — HIGH]

Not a "CollisionDamageWrapper". This is **`Ship::AddDamage`**, the vtable slot `+0x154` override
of `DamageableObject::AddDamage`, exposed to script as
`DamageableObject.AddDamage(pEmitPos, fRadius, fDamage)`. The SWIG wrapper (`0x00608D50`, argument
format `"OOff"`) dispatches that slot, and the shipped `Effects.py` calls it with a comment
identifying the first argument as an **NiAVObject** — a scene node, not a "collider".

It runs both halves of a damage event, back to back:

1. **HP** — `DamageSubsystemsInRadius` (`FUN_005AFD70`), with the node's world translation
   (`+0x88`) as the origin, `source = NULL`, `includeHull = 1`, and the caller's `fRadius`.
2. **Visuals** — the DamageVolume chain (`FUN_00593650` → `FUN_00594020` → `FUN_00593E50`).

The prior doc's "internal inconsistency" (frontmatter said `RET 0xC`, a note said `RET 0x14`) was
**not a contradiction** — those are two different functions. `Ship::AddDamage` takes 3 stack
arguments (`RET 0xC`); `FUN_005AFD70` takes 5 (`RET 0x14`).

No C++ caller of `Ship::AddDamage` exists in the dump — only Python. Given the corpus limits that
means little, but it is consistent with this being primarily a *script-facing* damage API.

### `FUN_005AFAD0` — the real per-contact collision path   [C7 — HIGH]

**Entirely absent from the prior doc**, and it is the function that does what the prior doc
*thought* `0x005B0060` did. Reached through the `ShipClass::HostCollisionEffectHandler` thunk at
`0x005AFAB0`, gated on `IsHost (0x0097FA8A)` **or not** `GameLive (0x0097FA89)`.

```
damage = (collisionForce / shipMass) / numContacts        # force @info+0x40,
                                                          # count @info+0x38,
                                                          # mass  @ship+0xD8
if damage > 0.01:
    damage = damage × 900.0 + 500.0

for each contact point:
    localPos = world → ship-local                # subtract node+0x88 (translation),
                                                 # inverse-rotate by node+0x64,
                                                 # divide by node+0x94 (SCALE)
    DamageSubsystemsInRadius(localPos, &damage,
                             searchRadius = 1.5,
                             source       = the other colliding object,
                             includeHull  = 1)
```

This is where the **1.5** search radius actually comes from. The prior doc attributed it to
`Ship::AddDamage`, which in fact forwards its own `fRadius` argument.

Note `source` — the *other object*. That is what attributes the kill (below).

## `FUN_005AFD70` — DamageSubsystemsInRadius

The common trunk. Both the collision path and the weapon path reach it.

**Signature** (6 arguments; `this` is hidden by `__thiscall`):

| Arg | Meaning |
|-----|---------|
| `this` | the ship taking damage |
| `position` | damage origin |
| `damage` | **pointer** — modified in place |
| `searchRadius` | subsystem search expansion |
| `source` | the attacker/collider — **drives kill attribution** |
| `includeHull` | 1 = keep the hull subsystem in the hit list; 0 = remove it |

**Behavior:**

1. **Collect** subsystems in range via `FUN_005AECC0`, which walks the `ship+0x284` list.
2. **Damage** each one via `ShipClass::DamageSystem` (`FUN_005AF4A0`), accumulating overflow.
3. **Write back** the total overflow through the `damage` pointer, so the caller sees the reduced
   amount.

### C5 — the hull is force-added, then conditionally removed   [HIGH]

`FUN_005AECC0` **skips the hull subsystem during the proximity pass** and then
**unconditionally force-adds `ship+0x2C4` to the hit list at the end** (if not already present).
The hull is therefore in **every** hit list, regardless of distance from the impact.

Only afterwards does `FUN_005AFD70` consult the flag: if `includeHull == 0` **and** more than one
subsystem was hit, the hull entry is **removed again**.

This inverts the prior doc's framing. It called the parameter `isCollision` and described an
"exclusion" — as though the hull/power subsystem were normally absent and collisions specially
let it in. In fact it is always let in, and *weapons under one specific condition* take it back
out.

### C4 — `ship+0x2C4` is the HULL, not the PowerSubsystem   [HIGH]

SWIG-authoritative: `ship+0x2C4` is exposed as **`ShipClass::GetHull`**. The prior doc called it
the PowerSubsystem and built a whole narrative on it — *"collision damage can hit the warp core
directly; weapons exclude it"* — which was the doc's headline explanation for why collisions feel
so lethal. That narrative rests on a misidentified field.

> **⚠ Cross-doc conflict.** [power-system.md](power-system.md) also places the PowerSubsystem at
> `ship+0x2C4`. Both cannot be right. The SWIG accessor name is strong evidence for `GetHull`, but
> this needs an explicit resolution pass before either doc is trusted on this field. **See OQ-B.**

### C14 — the search radius is additive, not multiplicative

`FUN_005AEB90` tests `distance² < (subsystemBoundingRadius + searchRadius)²`. The prior doc said
"within 1.5 × their bounding radius" — an expansion *factor*. It is an additive *margin*. For a
subsystem with a bounding radius of 2.0 and a search radius of 1.5, the real reach is 3.5, not 3.0.

`FUN_005AEB90` also **recurses into subsystem children** (count at `+0x1C`, array at `+0x20`), and
gates on the subsystem being targetable (`property+0x25`) and having `curHP > 0` — so dead
subsystems are never re-hit.

## `FUN_005AF4A0` — ShipClass::DamageSystem              [expanded]

SWIG-confirmed name and signature: `DamageSystem(subsystem, amount, source, destroyIfZero)`. The
prior doc treated the 5th argument as an inert hardcoded zero; it is a **force-kill flag** (the
self-destruct path passes 1).

The prior doc described this function as a three-line subtract-and-clamp. It has **four gates it
never mentioned**, in this order:

1. **God mode.** If this ship is the local player's and the PlayWindow god-mode byte
   (`DAT_0097E238 + 0x60`) is set → return 0.
2. **Damageable flag.** If `ship+0x2EA` is clear → return 0.
3. **Force-kill / no-kill mode.** New HP is `condition − damage`, and overflow is `−newHP` when
   that goes non-positive. But when force-kill is off, a no-kill mode keyed on `ship+0x2E9` can
   **revive a destroyed subsystem to 1% of max** and zero the overflow.
4. **Minimum-condition floor.** If the subsystem has the floor flag (`subsystem+0x44`) and the new
   HP ratio would fall below its minimum (`property+0x40`), the HP is clamped to just above the
   floor **and the overflow is zeroed** — the subsystem *swallows* the damage instead of passing
   it downstream.

Gate 4 is materially important for OpenBC. A floored subsystem is a damage sink: it absorbs
without cascading. An implementation that always passes overflow through will over-damage the
rest of the ship.

Finally, when the subsystem dies, the function forwards its **`source`** argument to the ship-death
handler (`FUN_005AFEA0`). **That is the kill-attribution path** — it is what drives
`ET_OBJECT_EXPLODING` and scoring.

### `FUN_0056C470` — ShipSubsystem::SetCondition

The prior doc's **C1 is confirmed**: this creates a **`TGObjPtrEvent`** (0x2C bytes), not a
`TGCharEvent`. Event type **`0x0080006B`** (SUBSYSTEM_HIT) at `+0x10`, object pointer at `+0x28`.

Two corrections to its pseudocode:

- The **receiver is the subsystem**, not the ship (the prior doc wrote `FUN_0056C470(ship, newHP)`).
- The event also sets **source = NULL** and **dest = the owning ship**, which the prior doc omitted.

It writes the new condition to `+0x30`, clamps it to `GetMaxCondition` (`FUN_0056C310`, which reads
`property+0x20` and returns 1.0 when there is no property), and writes the **condition ratio** to
`+0x34`.

The SUBSYSTEM_HIT event fires only when the new HP is below max **and** either the subsystem has no
owner or the owner's hull HP (`ship+0x14C`) is above the alive threshold.

## OQ1 CLOSED — `source` is usually non-NULL

The prior doc's only open question was whether `FUN_005AFD70`'s `source` argument is ever non-NULL.
It is — in **3 of its 4 call sites**:

| Caller | `source` | `includeHull` | searchRadius |
|--------|----------|---------------|--------------|
| `0x005B0060` `Ship::AddDamage` | **NULL** | 1 | caller's `fRadius` |
| `0x005AFAD0` per-contact collision | **the other colliding object** | 1 | **1.5** |
| `0x005AF630` weapon | **the weapon / projectile** | 1, or 0 iff phaser and `phaser+0xAC == 0` | `descriptor+0xC` |
| `0x00593C10` AoE explosion | **the exploding object** | 1 | explosion radius (`self+0x158`) |

And it is not decorative: `DamageSystem` forwards it to the ship-death handler, which attributes
the kill. **OpenBC must plumb `source` through the whole chain** or kills will be unattributed.

## The weapon path                                      [corrected — C10, C11, C12]

Three separate errors in the prior doc converged to make this section misleading.

**C10 — `FUN_005AF010` is cosmetic.** It is `ShipClass::WeaponHitHandler`. It reads the
`IsHullHit` flag at `WeaponHitEvent+0x58` and branches:

- **flag = 0** → shield-impact glow (sized by the `Condition` field at `+0x50`), plus
  `Effects.TorpedoShieldHit` for torpedo hits.
- **flag ≠ 0** → `Effects.PhaserHullHit` / `TorpedoHullHit`, plus a hull-scarring DamageVolume.

It applies **no HP** and **never calls `FUN_005AFD70`**. The prior doc's "weapon damage ALSO calls
FUN_005AFD70 (via FUN_005AF630)" drew a call edge from this handler that does not exist. The weapon
HP path is real — `FUN_005AF630` does call the distributor — but it is not reached from here.

Note what this means for OQ-A: even the *consumer* of the shield-absorbed flag turns out to be a
visuals handler. The flag's **producer** — the code that would actually drain the facing — is the
missing piece.

**C11 — the phaser/torpedo check was read backwards.** `FUN_005AF630` inspects a **weapon/damage
descriptor** (its third parameter), not the weapon object: `+0x8` is the weapon-system type and
`+0xC` is the damage radius. Type **1 is PHASER** (`FUN_00570B20` casts to class `0x802C`,
PhaserSystem) — not torpedo. The real rule:

> If the firing system is a **phaser** and `phaser+0xAC` is 0, pass `includeHull = 0`
> (hull removed from the list when multiple subsystems are hit). Otherwise pass **1**.

The default is 1, so **torpedoes, pulse weapons and most others behave exactly like collisions**.
The parameter is not an "isCollision" flag at all — it is `includeHull`, and the phaser carve-out
is the only thing that ever clears it.

**C12 — the cosmetic factors are swapped.** The prior doc's diagram claimed weapons call
`DoDamage(damage × 2.0, radius × 0.5)`. The real call passes **radius × 2** and **strength × 0.5**.
And it is on the cosmetic volume path, not the HP path.

## The AoE explosion path                               [verified, expanded]

`FUN_00593C10` — the one place in the dump where facings genuinely are drained, and the prior
doc's description of it is **correct**:

```
gates:  ship+0x2C0 non-null            (has a shield subsystem)
        shield+0x9C != 0               (shields up)
        not cloaked                    (FUN_0056C350)

target filter (new):  hull HP above the alive threshold
                      not already exploding (ship+0x150 == 0)
                      target != self

damage = baseDamage × (1 − distance / radius)      # DISTANCE FALLOFF (new)
perFacing = damage × 1/6

for i in 0..5:
    absorbed = min(perFacing, curShields[i])
    SetCurShields(i, curShields[i] − absorbed)      # clamps to [0, max[i]]
    totalAbsorbed += absorbed

remaining = damage − totalAbsorbed
if remaining > 0:
    DamageSubsystemsInRadius(..., &remaining, ..., source = the exploding object, ...)
```

Two details the prior doc missed: the **distance falloff** applied before the 1/6 split, and the
target filter.

The 1/6 constant is confirmed **by value** (0.1666667) as an inline literal. Its `DAT_0088BACC`
*address* cannot be confirmed from this corpus — Ghidra inlines every float. (Likewise
`DAT_00888B54`, which appears nowhere in the 19 files, and `DAT_008E5C18`, the ship-alive hull
threshold used in about ten places.)

## The DamageVolume system is cosmetic                  [C8 — HIGH]

This correction cascades outward, so state it clearly.

**`DoDamage` (`0x00594020`) does not do damage.** It is the **DamageVolume** system — the visible
hull scarring and scorch geometry. Its signature is `(localPosition, RADIUS, strength)`, and the
proof is in the arithmetic: the second parameter is **divided by the object's scale** before use,
which only makes sense for a size. It allocates a 0x38-byte volume (`FUN_004BBDE0`), scales it by
`ship+0x1B8`/`+0x1BC`, and pushes it into the object's damage-volume array (`ship+0x128[]`, count
at `+0x130`). It never touches hull or subsystem hit points.

It is gated on the damage-mesh node at **`ship+0x140`** — so on a **headless server it is a
complete no-op**, which is worth knowing for OpenBC parity work.

Two consequences:

- **`FUN_005952D0` (`DoDamage_CollisionContacts`) is cosmetic too**, and both the prior version of
  this doc and `damage-system.md` have its parameters backwards. Its clamped **0.1–0.5** value is a
  **volume radius**, and the inline **6000.0** is the volume **strength** — not a "damage cap".
  The prior doc cited it in "Why collisions appear to bypass shields" as applying per-contact
  damage "each going through shield absorption independently". It does nothing of the kind.
- **C9 — the names are inverted.** The merged-symbol dataset names `0x00593650` =
  **`DoDamage_FromPosition`** and `0x00594020` = **`DoDamage`** — the opposite of the prior doc's
  C2 attribution. The behavioral chain it described was right; only the labels were swapped. The
  transform is world → **ship-local** (and then into the damage-mesh node's space), not
  "scene-root-relative".

## Hull HP                                              [new]

| Field | Meaning |
|-------|---------|
| `ship+0x14C` | hull HP (float) |
| `ship+0x150` | destroyed byte |

Proven by two independent alive-tests: `SetCondition` gates the SUBSYSTEM_HIT event on
`owner+0x14C` versus the threshold, and the AoE target filter requires the same.

The **only hull-damage writer in the dump** is `FUN_00592C00`. It subtracts, and when the result
goes negative it fires event **`0x0080004F`** (`ShipClass::Destroyed`), clamps the hull to the
threshold, sets the destroyed byte, and triggers the death AoE (`FUN_00593C10`). It has **zero
textual callers** — it is a virtual — so the link from `DamageSystem` down to hull HP is **not
visible in the dump**.

> **Do not confuse `ship+0x14C` (hull HP) with the HullClass subsystem at `ship+0x2C4`**, which
> carries its own condition at `+0x30`. They are different values, and the force-add behavior in
> C5 concerns the *subsystem*.

## Summary of the three damage paths

```
COLLISION  (per contact — FUN_005AFAD0, via HostCollisionEffectHandler)
  damage = (force/mass)/nContacts;  if > 0.01 → ×900 + 500
  └── DamageSubsystemsInRadius   source = other object, includeHull = 1, radius = 1.5
        ├── collect from ship+0x284 (additive radius test, recurses into children)
        ├── hull force-added, then kept (includeHull = 1)
        └── per subsystem → DamageSystem → SetCondition (+0x30)   ← shield GENERATOR, not facings

WEAPON  (FUN_005AF630)
  └── DamageSubsystemsInRadius   source = weapon, includeHull = 1
                                 (0 only for a phaser with phaser+0xAC == 0)
        └── same trunk as collision
  ── and separately, cosmetically ──
  WeaponHitHandler (FUN_005AF010) reads IsHullHit → shield glow OR hull scar. No HP.
  ── and the facing drain itself ──                              ← ABSENT FROM THE DUMP (OQ-A)

AoE EXPLOSION  (FUN_00593C10)
  damage × (1 − dist/radius)
  ├── explicit 6-facing drain     ← the ONE confirmed facing-drain path; uniform 1/6
  └── DamageSubsystemsInRadius(remaining)   source = exploding object

COSMETIC (all paths)   DoDamage_FromPosition → DoDamage → ProcessDamage
                       hull scarring only; no-op when ship+0x140 is NULL (headless)
```

## Implications for OpenBC

The prior doc's recommendation was: *"OpenBC should switch collision damage from area-effect to
directed shield absorption"* via `FUN_005AFD70`. **Withdraw that.** `FUN_005AFD70` performs no
shield-facing absorption of any kind. Implementing "directed absorption" against it would be
implementing a mechanism that does not exist in the function named.

What can be said with confidence today:

1. **Collision damage reaches subsystem conditions**, including the shield *generator*'s, via
   proximity search from the contact point. It is spatial, but it is spatial over *subsystems*, not
   over shield facings.
2. **The hull subsystem is always in the hit list** (force-added), and only a phaser with a
   specific flag takes it back out (C4/C5/C11). If you want the "collisions wreck your ship
   internals" feel, this is the mechanism — not a power-subsystem carve-out.
3. **`source` must be plumbed** through the whole chain or kills go unattributed (OQ1).
4. **Minimum-condition floors absorb overflow** — subsystems with a floor are damage sinks (gate 4).
5. **The AoE 1/6 uniform split is real** and is the one confirmed facing-drain path — so an
   implementation using area-effect for *explosions* is correct.
6. **The DamageVolume chain is cosmetic** and can be skipped entirely on a headless server.
7. **Do not model the weapon shield-absorption path from this doc.** Get OQ-A resolved first.

## Unsourced runtime claims                             [C15]

The prior doc's statistics — *79,605 collision checks → 229 damage events; 1,939 weapon hits → 536
pass shields (28%); "72% of weapon hits stopped at the ray-ellipsoid gate"* — are **runtime trace
figures, not static-analysis results**, and the doc cited **no source**: no log path, no session, no
capture date. They are retained here only as clearly-labelled unverified claims. The 72% figure is
doubly unsupported, having been attributed to a gate (`FUN_0056A690`) that is not the gate (C3).

Anyone relying on these should re-derive them from a named capture.

## Corpus Limits

See [collision-detection-system.md § Corpus Limits](collision-detection-system.md). The short
version, and it is the most important methodological point in this family of docs:

> `reference/decompiled/` holds 18,494 promoted functions and references **4,170 code blocks it
> does not contain**. Virtuals and event handlers have **zero textual callers** even when they
> certainly run — `FUN_00595500`, `FUN_005AF630`, `FUN_005AFAD0`, `FUN_005952D0` and `FUN_00592C00`
> all have none, and all of them execute.
>
> **A grep miss in this corpus is not evidence.** "Not in the dump" and "not in the game" are
> different statements, and this doc's predecessor conflated them into a confident, wrong thesis.

## Open Questions

- **OQ-A** *(central)* — **Where is the weapon shield-absorption path?** The `IsHullHit` producer
  is the un-dumped caller of `FUN_00595500`. Shields demonstrably absorb weapon fire in the shipped
  game; the code is simply not in the corpus. **Promotion path**: Ghidra pass force-disassembling
  the `&LAB_` targets in `0x0056A000–0x0056B900` and `0x005AF800–0x005AFB00`, then chase xrefs to
  `ShieldClass+0xA8` and to `FUN_0056A690`. Until this is closed, the collision/weapon shield model
  is **not** specified.
- **OQ-B** — **`ship+0x2C4`: hull or power?** The SWIG accessor says `ShipClass::GetHull` (C4), but
  [power-system.md](power-system.md) places the PowerSubsystem there. One of the two docs is wrong
  and the conflict is load-bearing for both. **Promotion path**: check `Ship_SetupProperties`
  (0x005B3FB0) for which CT property (`0x8137` / `0x8138`) lands in which field, and confirm against
  both SWIG accessors.
- **OQ-C** — What sets the `Condition` field (`WeaponHitEvent+0x50`)? It is the shield strength at
  the hit facing, which means whoever computes it has already located the facing — likely the same
  missing code as OQ-A.

## Related Documents

- [collision-detection-system.md](collision-detection-system.md) — parent: how a collision is detected, and the corrected cosmetic-vs-HP split
- [collision-rate-limiting.md](collision-rate-limiting.md) — the per-pair cooldown gate
- [shield-system.md](shield-system.md) — **needs review**: check whether it also treats facings as subsystems (C2)
- [power-system.md](power-system.md) — **conflict**: `ship+0x2C4` ownership (OQ-B)
- [damage-system.md](damage-system.md) — **needs review**: inherits the cosmetic/HP confusion corrected here (C8)
- [tgobjptrevent-class.md](../protocol/tgobjptrevent-class.md) — the event class wrapping SUBSYSTEM_HIT
