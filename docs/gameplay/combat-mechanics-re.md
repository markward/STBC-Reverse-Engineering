---
title: Combat Mechanics — Consolidated Reverse Engineering
type: reference
audience: RE engineers, OpenBC implementers
validated: 2026-07-13
methodology: FUNCTION_DOC_WORKFLOW_V5
binary_fingerprint: stbc.exe (base 0x400000, 32-bit Windows)
status: partially-verified
supersedes: []
evidence:
  - claim: "DoDamage/ProcessDamage are the VISIBLE-DAMAGE (hull-breach geometry) system, not the HP system. DoDamage is reached from the public API DamageableObject::AddDamage(pos, radius, damage) — SWIG wrapper 0x00608D50, dispatched through vtable slot +0x154."
    address: 0x00594020
    confidence: high
    note: "SWIG naming oracle + shipped script Effects.py:698 calls AddDamage(pos, fRadius, fDamage). Supersedes the pre-2026-07-13 reading of this function as the HP pipeline."
  - claim: "DoDamage signature is (localPos, radius, damage) — 2nd arg is RADIUS, 3rd is STRENGTH/damage. Arg 2 is divided by the target node scale (a length); arg 3 is not."
    address: 0x00594020
    confidence: high
  - claim: "Damage descriptor (0x38 bytes, vtable PTR_LAB_0088C6C4): +0x08..0x10 position, +0x14 radius, +0x18 radius squared, +0x1C strength, +0x20..0x34 AABB (pos +/- radius). Ctor 0x004BBDE0; SetRadius 0x004BBE90 (rewrites r2 and AABB); SetStrength 0x004BBEB0; AABB rebuild 0x004BBEC0."
    address: 0x004BBDE0
    confidence: high
  - claim: "Visible-damage falloff: per mesh vertex, field += strength * (1 - d2/r2)^2 for each descriptor whose sphere contains the vertex; the summed scalar field is thresholded to carve hull-breach triangles."
    address: 0x004B4E50
    confidence: high
  - claim: "HP damage is a SEPARATE pipeline: ShipClass::DamageSystem (SWIG 0x0060BDE0) -> 0x005AF4A0 subtracts from subsystem condition (+0x30) and cascades overflow; Subsystem::SetCondition (0x0056C470) writes +0x30 and the normalized ratio +0x34 that StateUpdate flags=0x20 serializes."
    address: 0x005AF4A0
    confidence: high
  - claim: "DoDamage caller set is FOUR: DoDamage_FromPosition (0x00593650), DoDamage_CollisionContacts (0x005952D0), ApplyWeaponDamage (0x005AF420), and the by-value shim 0x005941B0 (reached only from SWIG DamageableObject::AddObjectDamageVolume at 0x00608CB0)."
    address: 0x00594020
    confidence: high
    note: "Corrects the prior 'exactly 3 xrefs' claim. The tractor no-damage conclusion is now anchored on direct call-list enumeration of the five mode handlers, not on this count."
  - claim: "ProcessDamage caller set is THREE: DoDamage (0x00594020), Explosion/VisibleDamage handler (0x006A0080), and the stream-replay path 0x00595890."
    address: 0x00593E50
    confidence: high
  - claim: "Collision visible damage (0x005952D0): per contact, radius = min(0.5, 0.1 + 0.1 * ((energy/mass)/contactCount)); strength = fixed 6000.0f (0x45BB8000). Energy modulates the RADIUS, not the strength."
    address: 0x005952D0
    confidence: high
    note: "Multiplier and addend are literal 0.1f. The previously cited DAT_00893F28 / DAT_0088BF28 do not exist anywhere in the decompiled corpus."
  - claim: "ApplyWeaponDamage (0x005AF420): RADIUS is doubled (hitRecord+0x4C), STRENGTH is halved (hitRecord+0x54). Gates weapon type at +0x2C to 0 (phaser) or 1 (torpedo). Reached only for HULL hits."
    address: 0x005AF420
    confidence: high
    note: "hitRecord+0x54 proven to be weapon Damage by exact-equality compare against Torpedo::Damage (torpedo+0x144). Corrects the prior 'damage doubled, radius halved' reading."
  - claim: "Weapon hit record (0x60 bytes, ctor 0x00595500): +0x08 weapon obj, +0x2C type (0=phaser,1=torpedo), +0x3C..0x44 hit position, +0x4C radius, +0x54 damage, +0x50 shield ripple magnitude, +0x58 hull-vs-shield flag, +0x5C attacker PlayerID. Handler 0x005AF010 routes +0x58==0 to the shield path (0x005AF160) and +0x58!=0 to ApplyWeaponDamage."
    address: 0x00595500
    confidence: high
  - claim: "Opcode 0x29 wire format is [0x29][objID:i32][pos:cv4][radius:cf16][strength:cf16] — radius FIRST. Sender 0x00595C60, handler 0x006A0080. It replicates hull-breach geometry, NOT HP."
    address: 0x006A0080
    confidence: high
    note: "Double-confirmed on both sides of the wire. Corrects the prior [damage][radius] field order."
  - claim: "ship+0x1B8 = VisibleDamageRadiusModifier, ship+0x1BC = VisibleDamageStrengthModifier (SWIG setters 0x006088D0 / 0x00608950). ProcessDamage applies them IN PLACE and PERMANENTLY, short-circuiting when exactly 1.0f."
    address: 0x00593E50
    confidence: high
  - claim: "Subsystem hit-collection: FUN_004BD9F0 is an AABB-vs-AABB overlap (six all-AND float comparisons; no distance math). On overlap it LINKS the descriptor into a list — it does not itself apply damage."
    address: 0x004BD9F0
    confidence: high
  - claim: "Shield facing determination: maximum component projection (rearrange {X,Y,Z}->{Y,Z,X}, max positive among indices 0-2, max negated among 3-5, switch to facing). Facing<->axis map is directly readable from the switch."
    address: 0x0056A8D0
    confidence: high
  - claim: "Ray-to-facing (0x0056A690): subtract ellipsoid centre offsets (NiNode+0x258/0x25C/0x260), rotate to local, normalize by semi-axes (+0x24C/0x250/0x254), segment-vs-unit-sphere (0x004570D0), then feed 2*hit + normalize(hit .* semiAxes) to NormalToFacing. Returns -1 on miss. Its ONLY caller is an AI target-desirability heuristic (~0x00483A80)."
    address: 0x0056A690
    confidence: high
  - claim: "BoostShield (0x0056A420): hpGain = (chargePerSec[facing] * budget) / (shieldProperty+0x48 / 6). Returns LEFTOVER BUDGET (not HP overflow). Its only caller in the decompiled corpus is the SWIG wrapper 0x00616F60."
    address: 0x0056A420
    confidence: medium
    note: "shieldProperty+0x48 has no SWIG accessor and is referenced only here; its prior label 'currentPower' is unsourced. The per-tick shield-update driver is not present in the decompiled export."
  - claim: "Cloak auto-decloak threshold: PoweredSubsystem power efficiency (cloak+0x94 = powerReceived/powerWanted) below 0.8 while CLOAKED forces decloak."
    address: 0x0055E500
    confidence: high
    note: "The previously cited DAT_0088D4EC does not exist in the corpus; the threshold is a literal 0.8f."
  - claim: "Cloak states 0/2/3/5 are the only values ever ASSIGNED; 1 and 4 are compared but never written, and are baked into the public SWIG API (IsCloaking tests 1||2, IsDecloaking tests 4||5)."
    address: 0x0055E500
    confidence: high
  - claim: "On decloak complete (0x0055F7F0), if the shield's POWER PERCENTAGE (+0x90) has fallen to <= 0 it is restored to 1.0 (100% allocation). This is a power-allocation restore, NOT a shield HP restore."
    address: 0x0055F7F0
    confidence: high
    note: "Corrects the prior 'shield HP reset to 1.0' claim, which misread a PoweredSubsystem field as the facing HP array."
  - claim: "IsCloaked: reads ship+0x2DC (cloak subsystem), returns +0xAC == 1 (fully cloaked only, false from the instant decloak begins)."
    address: 0x005AC450
    confidence: high
  - claim: "PhaserBank::UpdateCharge (0x00572B80): recharge = RechargeRate(prop+0x6C) * conditionPct(+0x34) * dt * powerFrac; result multiplied by 1.25 when the weapon is NOT on the local player's ship. Charge is FROZEN while firing at power level 0 or 1."
    address: 0x00572B80
    confidence: high
    note: "The middle term is the bank's own health ratio, not a power level. The previously cited DAT_00890550 does not exist (literal 1.25), and the multiplier is a bonus for AI/remote ships, not a penalty."
  - claim: "Phaser discharge rate is keyed on PhaserSystem+0xF0 (PowerLevel, the field opcode 0x12 SetPhaserLevel writes): level 0 -> 0.35, level 1 -> 1.0, level 2 -> 1.0, otherwise 0.0. Levels 1 and 2 are identical."
    address: 0x00572B00
    confidence: high
  - claim: "CanFire is a VIRTUAL at vtable slot +0x84 (adjacent: +0x7C Fire, +0x80 FireDumb, +0x88 IsFiring). FUN_00562210 is PoweredSubsystem::Cast (type ID 0x801C), not a liveness check; FUN_0056C350 is ShipSubsystem::IsDisabled (conditionPct < property+0x40 DisabledPercentage, recursing over children)."
    address: 0x00572B80
    confidence: high
  - claim: "TorpedoTube::Fire (0x0057C9E0) emits opcode 0x19 from BOTH client and host — gated on GameLive (0x0097FA89), then branching on IsHost (0x0097FA8A) to unicast-to-host vs relay-to-group. The host relays to the 'Forward' group, so the originating client receives its own echo."
    address: 0x0057C9E0
    confidence: high
  - claim: "TorpedoSystem::SetAmmoType (0x0057B230): unload loop always runs; the reload loop is guarded on the flag param being 0, so the multiplayer path (flag=1) leaves every tube empty. TorpedoTubeProperty carries both +0x84 ImmediateDelay and +0x88 ReloadDelay."
    address: 0x0057B230
    confidence: high
  - claim: "ReloadTorpedo (0x0057D8A0): gates on numReady(+0xA0) < MaxReady(prop+0x8C) and ammo availability; increments +0xA0; picks the slot with the LARGEST timer and sets it to -1.0f. +0xAC is a POINTER to a heap float array, not an inline array. Posts event 0x00800065."
    address: 0x0057D8A0
    confidence: high
  - claim: "Tractor mode dispatch lives in the projector tick (0x0057F8C0), switching on TractorBeamSystem+0xF4. Six modes, FIVE handlers: TOW(1) and DOCK_STAGE_1(4) share 0x0057FF60. Names anchored in the SWIG enum TBS_HOLD..TBS_DOCK_STAGE_2."
    address: 0x0057F8C0
    confidence: high
    note: "Resolves the prior OQ-2."
  - claim: "Tractor beam applies no damage: direct call-list enumeration of all five mode handlers (0x0057FCD0, 0x0057FF60, 0x00580590, 0x00580740, 0x00580910) shows only velocity/angular-velocity accessors and vector math — no call to DoDamage, ProcessDamage, or the HP path."
    address: null
    confidence: high
  - claim: "Tractor drag is multiplicative and applies to FOUR quantities via sibling getters: 0x00561230 MaxSpeed (+0x4C), 0x00561330 MaxAccel (+0x50), 0x00561430 MaxAngularVelocity (+0x54), 0x00561530 MaxAngularAccel (+0x58). The three angular/accel variants clamp (1-ratio) into [0,1]; the MaxSpeed variant does not."
    address: 0x00561230
    confidence: high
  - claim: "DestroyObject handler (0x006A01E0): the vtable[0x138](1,0) mark-dead + vtable[0](1) destruct path runs ONLY when obj+0x20 == 0. When an owning manager exists, the handler delegates to manager_vtable[0x5C](objID) instead."
    address: 0x006A01E0
    confidence: high
  - claim: "Sovereign hardpoint values 100% match reference/scripts/ships/Hardpoints/sovereign.py, including RepairComplexity on every subsystem and torpedo ReloadDelay 40.0 on all six tubes."
    address: null
    confidence: high
unverified:
  - claim: "Repair rate formula (rawRepair = MaxRepairPoints * conditionPct * dt; divisor = min(queueCount, NumRepairTeams); gain = perSub / RepairComplexity)"
    address: 0x005652A0
    reason: "Function does not exist in reference/decompiled — Ghidra left an ~0x360-byte hole between 0x005651C0 and 0x00565520. Formula cannot be confirmed or refuted from this corpus. Previously tagged VERIFIED; tag pulled."
  - claim: "CloakTime = 5.0f, ShieldDelay = 1.0f"
    address: 0x008E4E1C
    reason: "Confirmed as class-level statics (SWIG setters take no this pointer), but their VALUES appear nowhere in the decompiled corpus and no shipped script sets them. Needs a cite from the Ghidra data listing."
  - claim: "Per-tick shield recharge driver"
    address: null
    reason: "No function exists in the decompiled export between 0x0056A210 and 0x0056A420. The recharge driver almost certainly lives in that hole. BoostShield's only visible caller is its SWIG wrapper."
  - claim: "Damage-notification gate semantics at 0x00593F30"
    address: 0x00593F30
    reason: "Gate is 3-way, and the flag at 0x0097FA89 is GameLive (not IsHost) per the 2026-05-28 cascade correction. The prior 'CLIENT ONLY' gloss is unsafe and has not been re-derived."
companions:
  - docs/gameplay/damage-system.md
  - docs/gameplay/shield-system.md
  - docs/gameplay/weapon-firing-mechanics.md
  - docs/gameplay/power-system.md
  - docs/gameplay/cloaking-state-machine.md
  - docs/gameplay/repair-tractor-analysis.md
  - docs/protocol/collision-effect-protocol.md
  - docs/protocol/cf16-explosion-encoding.md
---

> [docs](../README.md) / [gameplay](README.md) / combat-mechanics-re.md

# Combat Mechanics — Consolidated Reverse Engineering

> [!CAUTION]
> **2026-07-13 audit against `reference/decompiled/` — MAJOR CORRECTIONS.** The previous revision of this doc was marked "verified — ZERO material corrections." That assessment was wrong. A line-by-line re-audit against the refreshed decompiled corpus found one structural misidentification and roughly a dozen factual errors, several of which would produce incorrect behavior in a clean-room reimplementation. See the [Correction Log](#correction-log) for the full list.
>
> The headline: **`DoDamage` / `ProcessDamage` are not the HP system.** They are the *visible damage* system — the code that carves hull-breach holes in the ship mesh. Bridge Commander has **two independent damage pipelines**, and the previous revision described the cosmetic one while labelling it the gameplay one.

Comprehensive RE analysis of Bridge Commander's combat systems, re-audited against the merged-symbol Ghidra export in `reference/decompiled/` and the shipped Python in `reference/scripts/`.

This document consolidates and, where they conflict, **supersedes**:
- [damage-system.md](damage-system.md) — Damage pipeline *(inherits the visible-vs-HP conflation; needs a cascade fix)*
- [shield-system.md](shield-system.md) — Shield facing, absorption, recharge
- [cloaking-state-machine.md](cloaking-state-machine.md) — Cloak state machine, shield/weapon interactions
- [weapon-firing-mechanics.md](weapon-firing-mechanics.md) — Phaser charge, torpedo reload, fire gates
- [repair-tractor-analysis.md](repair-tractor-analysis.md) — Repair queue, tractor beam drag

---

## 0. The Two Damage Systems

This is the single most important structural fact in this document, and getting it wrong invalidates most of what follows.

| | **Visible Damage** | **HP / Condition Damage** |
|---|---|---|
| Purpose | Carve breach holes in the hull mesh | Reduce subsystem and hull health |
| Public API | `DamageableObject::AddDamage(pos, radius, damage)` | `ShipClass::DamageSystem(...)` |
| Entry | `DoDamage` (`0x00594020`) | `0x005AF4A0` |
| Convergence | `ProcessDamage` (`0x00593E50`) | `Subsystem::SetCondition` (`0x0056C470`) |
| State touched | Per-vertex scalar field on the NIF mesh | Subsystem `+0x30` condition, `+0x34` condition ratio |
| Network | Opcode `0x29` replicates descriptors | StateUpdate `flags=0x20` replicates `+0x34` |
| Can it kill a ship? | **No** | **Yes** |

The two share a vocabulary ("damage", "radius") and are driven from the same events, which is why they were conflated. They share no state. A `DoDamage` call with a strength of 6000 against a Sovereign whose hull maxes at 12,000 does **not** mean "half the hull in one hit" — the numbers are not commensurable, because the 6000 never reaches a condition value.

**How to tell them apart in the binary**: the visible-damage path threads a 0x38-byte descriptor object (vtable `PTR_LAB_0088C6C4`) and ends at mesh vertices. The HP path passes floats and ends at `SetCondition`.

---

## 1. Visible Damage Pipeline (DoDamage / ProcessDamage)

### Signature and descriptor

`DoDamage` takes **`(localPos, radius, strength)`** — radius is the *second* argument. Two independent proofs:

1. The public SWIG entry point is `DamageableObject::AddDamage`, and the shipped effects script calls it as `AddDamage(position, radius, damage)`. The SWIG wrapper dispatches through vtable slot `+0x154`, which is `DoDamage`.
2. `DoDamage` divides argument 2 — and only argument 2 — by the target node's scale factor. A quantity divided by a scale is a length.

The descriptor it builds (`0x004BBDE0`, 0x38 bytes):

| Offset | Field |
|--------|-------|
| +0x08..0x10 | Position (target-model local space) |
| +0x14 | **Radius** |
| +0x18 | Radius² (cached, recomputed on every radius write) |
| +0x1C | **Strength** (field amplitude) |
| +0x20..0x28 | AABB min = position − radius |
| +0x2C..0x34 | AABB max = position + radius |

`0x004BBEC0` rebuilds the AABB from position and radius; the radius setter (`0x004BBE90`) calls it, the strength setter (`0x004BBEB0`) does not. That asymmetry is what nails the field identities.

### Entry Points

| Path | Entry | Address |
|------|-------|---------|
| Collision (single-point) | `CollisionDamageWrapper` → `DoDamage_FromPosition` | `0x005B0060` → `0x00593650` |
| Collision (multi-contact) | `DoDamage_CollisionContacts` | `0x005952D0` |
| Weapon hull hit | `WeaponHitHandler` → `ApplyWeaponDamage` | `0x005AF010` → `0x005AF420` |
| Python script | SWIG `AddDamage` / `AddObjectDamageVolume` → shim | `0x00608D50` / `0x00608CB0` → `0x005941B0` |
| Network (opcode 0x29) | `Handler_Explosion_0x29` → `ProcessDamage` (direct) | `0x006A0080` |
| Object deserialization | stream-replay path → `ProcessDamage` (direct) | `0x00595890` |

`DoDamage` has **four** callers, not three: the three C++ paths plus the by-value shim at `0x005941B0`, which exists solely to serve the SWIG `AddObjectDamageVolume` binding. **Python scripts can inject arbitrary damage volumes directly into the pipeline** — worth knowing for both mod compatibility and server-side trust decisions.

`ProcessDamage` has **three** callers: `DoDamage`, the opcode-`0x29` handler, and the stream-replay path at `0x00595890` (which replays persisted damage volumes when an object is deserialized, so breach geometry survives a save/load or a late-join object sync).

> The previous revision's "DoDamage's complete xref set is exactly three" was both wrong and load-bearing — it was the sole evidence for the tractor-no-damage claim. That claim still holds, but it is now anchored on direct enumeration of the tractor mode handlers' call lists (§6), which is stronger evidence anyway.

### Gate Conditions (DoDamage)

| Gate | Offset | Condition | Effect if NULL |
|------|--------|-----------|----------------|
| Source scene node | ship+0x18 | NiNode* must be non-NULL | Silently dropped |
| Target damage model | ship+0x140 | Must be non-NULL | Silently dropped |

The damage point is transformed out of the source node's frame and into the target node's frame, and the **radius is divided by the target node's scale** (`targetNode+0x94`). Radius is therefore expressed in *target-model local units* — the same space as the NIF mesh vertices, which is exactly what the downstream falloff needs. `CollisionDamageWrapper` performs the same `ship+0x18` NULL check itself before it ever reaches `DoDamage`.

### Collision Formula (DoDamage_CollisionContacts)

Per contact point:

```
radius   = 0.1 + 0.1 * ((collisionEnergy / shipMass) / contactCount)
radius   = min(radius, 0.5)      // hard cap
strength = 6000.0                // fixed
```

Impact energy modulates the **radius of the breach**, not its intensity. The 6000 strength is a saturation constant — it guarantees the hole extends to essentially the full radius instead of tapering off. Note the additive `0.1`: even a zero-energy contact carves a 0.1-unit hole.

The constants previously cited as `DAT_00893F28` and `DAT_0088BF28` **do not exist** anywhere in the decompiled corpus; both the multiplier and the addend are literal `0.1f`. (Same story for `DAT_0088BACC`, the "1/6" area-damage constant — the value is right, the symbol is not in the corpus.)

### Weapon Scaling (ApplyWeaponDamage)

```
radius   = hitRecord.radius * 2.0     // DOUBLED
strength = hitRecord.damage * 0.5     // HALVED
```

**This is the reverse of what the previous revision claimed.** The record field that gets doubled is the radius; the field that gets halved is the damage. Proof: the weapon-hit handler compares the halved field for exact float equality against `Torpedo::Damage` (`torpedo+0x144`, confirmed by its SWIG getter/setter pair) — an exact-equality test only works because the value was copied verbatim from the weapon's damage stat.

Weapon type is gated at `hitRecord+0x2C` to `0` (phaser) or `1` (torpedo); everything else is ignored.

### Weapon Hit Record (0x60 bytes, ctor `0x00595500`)

| Offset | Field |
|--------|-------|
| +0x08 | Weapon object |
| +0x2C | Type: 0 = phaser, 1 = torpedo |
| +0x3C..0x44 | Hit position |
| +0x4C | Radius |
| +0x50 | Shield ripple magnitude |
| +0x54 | Damage |
| +0x58 | **Hull-vs-shield flag** |
| +0x5C | Attacker PlayerID |

`WeaponHitHandler` (`0x005AF010`) branches on `+0x58`:
- **`== 0` (shield hit)** → shield absorption/visual path at `0x005AF160`, fires the `Effects.TorpedoShieldHit` Python callback for torpedoes, and **returns without ever calling `ApplyWeaponDamage`**.
- **`!= 0` (hull hit)** → fires `Effects.PhaserHullHit` / `Effects.TorpedoHullHit`, then calls `ApplyWeaponDamage`.

So weapon *visible* damage only ever appears on hull hits. Shields absorbing a hit produce no breach geometry, which is exactly what you'd expect.

### Per-Ship Modifiers (ProcessDamage)

| Offset | Real name (from SWIG) | Effect |
|--------|----------------------|--------|
| ship+0x1B8 | `VisibleDamageRadiusModifier` | Multiplies descriptor radius |
| ship+0x1BC | `VisibleDamageStrengthModifier` | Multiplies descriptor strength |

Both are skipped when the value is exactly `1.0f`. Ships set them from their Python stats dictionary (`DamageRadMod` / `DamageStrMod`).

**These are applied in place and permanently mutate the descriptor.** That produces a real, reproducible divergence: the opcode-`0x29` sender replays descriptors from the object's stored list — descriptors `ProcessDamage` has *already* scaled — and the receiver runs `ProcessDamage` on them again, applying the modifiers a **second time**. Any ship with a modifier != 1.0 gets it squared on remote clients. Cosmetic-only, but OpenBC must decide whether to replicate the bug or fix it.

### Subsystem Hit Collection (`0x004B1FF0`)

`ProcessDamage` walks the **handler array** at ship+0x128 (count at ship+0x130) — a structure distinct from the subsystem linked list at ship+0x284 — and calls `0x004B1FF0` per non-NULL entry. That function runs two **independent** `if` branches (a handler can take both in one call):

- **Shield path**: pointer at handler+0x20, byte flag at its `+0x18` → `0x004B4B40` (shield mesh sphere query; it takes the square root of the cached radius² to get the query radius — further confirmation of the field identity).
- **Hull path**: pointer at handler+0x1C, **OR** of the byte flags at its `+0x08` and `+0x09` → `0x004BD9F0`.

`0x004BD9F0` is an **AABB-vs-AABB overlap test** — six float comparisons, all ANDed, comparing the damage grid's bounds against the descriptor's `+0x20..0x34` box. There is **no distance computation anywhere in its body**, no Euclidean nearest-subsystem selection, and no "50% overflow" mechanic.

Critically, on overlap it **does not apply anything** — it allocates a list node and links the descriptor into the grid's hit list. It is a *candidate-gathering* pass. The actual effect happens later, per mesh vertex.

### The Falloff (`0x004B4E50`)

This is where the descriptors are finally consumed. For each mesh vertex, summed over every descriptor in the object's hit list:

```
d2 = |vertex - descriptor.position|²
if d2 >= descriptor.radiusSq:
    contribution = 0
else:
    t = 1.0 - d2 / descriptor.radiusSq     // 1 at centre, 0 at the rim
    contribution = descriptor.strength * t * t   // quadratic falloff

field[vertex] = Σ contributions
```

The summed scalar field is thresholded against a per-model value; triangles whose vertices exceed it are cut away into a visible breach. Protected vertices are force-pinned just above the threshold so they never disappear. This is a metaball/implicit-surface construction — the descriptors are field sources.

### HP Damage — the *other* pipeline

For completeness, since the previous revision omitted it entirely:

- `ShipClass::DamageSystem` (SWIG `0x0060BDE0`) → **`0x005AF4A0`**, which subtracts the damage from the subsystem's condition (`+0x30`), clamps at zero, and returns the leftover for cascade to the parent/hull.
- `Subsystem::SetCondition` (**`0x0056C470`**) writes both the absolute condition (`+0x30`) and the normalized ratio `condition / maxCondition` (`+0x34`). **`+0x34` is the value StateUpdate `flags=0x20` serializes** — the tie-in to the subsystem-health replication work.
- Area-of-effect HP damage is a separate pair of stats, `SetSplashDamage(damage, radius)`, which the ship loader initializes as `hull.MaxCondition * 0.1` damage over `ship.Radius * 2.0`.

---

## 2. Shield System

### 6 Shield Facings

| Index | Facing | Ship-Local Axis |
|-------|--------|-----------------|
| 0 | FRONT | +Y (forward) |
| 1 | REAR | −Y (aft) |
| 2 | TOP | +Z (up) |
| 3 | BOTTOM | −Z (down) |
| 4 | LEFT | −X (port) |
| 5 | RIGHT | +X (starboard) |

The index↔axis mapping is **directly readable from the switch table** in `NormalToFacing`, not inferred. Only the human-readable names (FRONT/REAR/…) are the interpretive layer, and they are consistent with BC's Y-forward / Z-up convention.

### Facing Determination (`0x0056A8D0`)

**Maximum component projection**, not dot products:

1. Rearrange the impact normal `{X,Y,Z}` into `{Y,Z,X}`.
2. Scan for the largest positive value among `{+Y,+Z,+X}` (candidate indices 0–2).
3. Continue the same scan against the **negated** values `{−Y,−Z,−X}` (indices 3–5).
4. Map the winning index to a facing via a switch.

Ties favour the lower index. No normalization is performed or required. A degenerate/zero normal falls through to index 0 (FRONT). Computationally this is a "which face of the enclosing cube does this normal point at" test — no trig, no dot products, just comparisons.

### Ray-to-Facing (`0x0056A690`)

1. Fetch the shield's world translate, then **subtract the ellipsoid centre offsets** at NiNode `+0x258/+0x25C/+0x260` (the previous revision omitted these).
2. Rotate both ray endpoints into shield-local space.
3. Divide each component by the semi-axes at `+0x24C/+0x250/+0x254`.
4. Solve segment-vs-**unit sphere** (`0x004570D0`, a quadratic with both roots clamped to t ∈ [0,1]).
5. Feed **`2·hit + normalize(hit ⊙ semiAxes)`** to `NormalToFacing` — a component-wise *multiply*, blended 2:1 with the radial direction. This is **not** the true ellipsoid surface normal; an implementation using `(hx/a, hy/b, hz/c)` will diverge from stock near facing boundaries on non-spherical shields.
6. Returns **−1 on ray miss**.

> [!WARNING]
> **This function's only caller in the entire decompiled corpus is an AI target-desirability heuristic** (~`0x00483A80`), which uses the facing to compare one facing's HP against 20% of the sum of the other five when scoring targets. It is **not** called from the weapon damage path. The previous revision's claim that "directed damage uses geometry intersection against the shield ellipsoid mesh" via this function is **unsupported by any call site**. The actual weapon→shield absorption path runs through the weapon hit record's `+0x58` flag and `0x005AF160` (§1), which is set upstream by the weapon trace, not by this ray test.

### Shield Data Layout

`ShieldClass` — size **0x15C**, vtable `0x00892F34`, RTTI type ID **0x8028**, held at **ship+0x2C0**.

| Offset | Type | Field |
|--------|------|-------|
| +0x18 | ptr | ShieldProperty |
| +0x9C | byte | isOn (inherited PoweredSubsystem enable) |
| +0xA8 | float[6] | **Current HP per facing** (ctor default 1000.0 each) |
| +0xC0 | float[6] | Glow/decay factors (ctor default 1.0) |
| +0xDC | struct[6]×0xC | ShieldWatcher array |
| +0x14C | byte[6] | Shield-damaged flags (read by `IsShieldBreached`) |

`ShieldProperty`: `+0x60` max HP per facing (float[6]), `+0x78` charge-per-second per facing (float[6]). Both confirmed independently via their SWIG accessors.

Per-facing HP writes go through a clamping setter (`0x0056A5C0`) that clamps to the facing's max and floors at zero.

### Area-Effect Absorption (`0x00593C10`)

This is the **ship-explosion AoE**, not a generic area-damage entry point. It only runs when the exploding object has both a non-zero damage factor and a non-zero blast radius, then sweeps a spatial query of that radius.

Per target found:

```
// distance falloff — omitted from the previous revision
damage = baseDamage * damageFactor * (1 - distance/blastRadius)
if damage <= 0: skip target

// shields consulted only if the target HAS shields, they are ON,
// and the subsystem is not disabled
damagePerFacing = damage * (1/6)
for facing in 0..5:
    absorbed = min(damagePerFacing, currentHP[facing])
    currentHP[facing] -= absorbed
    totalAbsorbed += absorbed
overflowToHull = damage - totalAbsorbed
```

The 1/6 split is **not all-or-nothing** — each facing independently absorbs its own share, so a ship with five full facings and one depleted absorbs 5/6 and passes 1/6 to the hull. If the target has no `ShieldClass`, or shields are off, or the subsystem is disabled, **100% goes to the hull**.

### Shield Recharge (`0x0056A420`, `BoostShield`)

```
denominator = shieldProperty[+0x48] / 6
if denominator <= 0: return the budget unspent

currentHP[facing] += (chargePerSecond[facing] * budget) / denominator

if currentHP[facing] > maxHP[facing]:
    rate      = chargePerSecond[facing] / denominator
    leftover  = (rate > 0) ? (currentHP[facing] - maxHP[facing]) / rate : 0
    currentHP[facing] = maxHP[facing]
    return leftover        // LEFTOVER BUDGET, not HP
```

Three corrections to the previous revision:

- **The return value is leftover *power budget***, in the same units as the input budget — not HP overflow. The caller redistributes budget, not health.
- **`shieldProperty+0x48` is not "currentPower."** It has no SWIG accessor and is referenced in exactly one place in the entire corpus: this function. It is a *property* (per-class template) field, whereas "current power" is a per-instance quantity, so the old label is almost certainly wrong. Document it as an unnamed normalization denominator until it can be sourced.
- **The event-ID range `0x0080006D`–`0x00800071` has nothing to do with shield recharge.** Those are generic subsystem-state events consumed by the damage-display and repair-button UI. The **only** event `ShieldClass` registers is `0x0080007B` (`HandleSetShieldState`). The claim that "recharge runs through the event system" is withdrawn.

> [!NOTE]
> **Corpus gap.** No function exists in `reference/decompiled/` between `0x0056A210` and `0x0056A420` — a ~0x210-byte hole in the `ShieldClass` method block. The per-tick shield update almost certainly lives there, which is why the recharge *driver* cannot be traced. `BoostShield`'s only visible caller is its SWIG wrapper. Re-pull this range from Ghidra before treating the recharge cadence as settled.

Key confirmed name: the SWIG binding is `ShieldClass::BoostShield(shieldIndex: int, amount: float)`, exported to Python.

---

## 3. Cloaking Device

### State Machine

| Value | State | Timer Behavior |
|-------|-------|----------------|
| 0 | DECLOAKED | — |
| 2 | CLOAKING | Timer counts UP by dt |
| 3 | CLOAKED | — |
| 5 | DECLOAKING | Timer counts DOWN by dt |

**Ghost states 1 and 4** are never assigned anywhere in the cloak method block — an exhaustive scan of writes to the state field yields only `{0, 2, 3, 5}`. They *are* compared in four places, and — decisively — they are baked into the **public Python API**: `IsCloaking()` returns true for state 1 **or** 2, and `IsDecloaking()` for state 4 **or** 5. That is dead code from a planned six-state design (likely a two-phase cloak with a "beginning" sub-state).

### Transition Flow

```
DECLOAKED(0) → CLOAKING(2) → CLOAKED(3) → DECLOAKING(5) → DECLOAKED(0)
```

Driven per-tick from `0x0055E500`:

- **Cloak requested** (`tryingToCloak` set, state not in {1,2,3}) → begin cloak.
- **Decloak requested** (`tryingToCloak` clear, state in {1,2,3}) → begin decloak.
- **Energy failure**: while **CLOAKED**, if the cloak's **power efficiency drops below 0.8**, force a decloak. Efficiency is the inherited PoweredSubsystem field at `+0x94` = `powerReceived / powerWanted`. The constant previously cited as `DAT_0088D4EC` does not exist in the corpus; the threshold is a literal `0.8`.

**Interrupted transitions resume, they do not restart.** Beginning a cloak zeroes the timer *only if* the current state isn't DECLOAKING; beginning a decloak sets the timer to `CloakTime` *only if* the current state isn't CLOAKING. So a cloak interrupted at 60% decloaks from 60%, not from 100%.

### Tick (`0x0055E500`)

- CLOAKING: `timer += dt`, `progress = timer / CloakTime`, clamp at 1.0 → CloakComplete (state = 3).
- DECLOAKING: `timer -= dt`, `progress = timer / CloakTime`, clamp at 0.0 → DecloakComplete (state = 0).

`progress` drives the material alpha (`1.0 − progress`) on the shader effect object.

### Key Globals

| Address | Type | Name | Value |
|---------|------|------|-------|
| 0x008E4E1C | float | CloakTime (transition duration) | *see note* |
| 0x008E4E20 | float | ShieldDelay (shield disable/enable delay) | *see note* |

Both are confirmed **class-level statics** — their SWIG setters take no `this` pointer, so they are global to all cloaking devices, and a mod changing one changes it for every ship. Their **values (previously stated as 5.0s and 1.0s) do not appear anywhere in the decompiled corpus**, and no shipped script sets them; they come from `.data` initializers. Re-cite from the Ghidra data listing before relying on the numbers.

### Shield Interaction

**Shields do not lose HP when cloaking, and they are not restored to 1 HP on decloak.** Both of those claims in the previous revision were wrong. What actually happens:

1. **On cloak start**: an event sequence is built. A "cloak started" event fires at the ship immediately, and — if the ship has a `ShieldClass` — a `HandleSetShieldState` event (`0x0080007B`) with its boolean payload **cleared** is appended with a delay of **ShieldDelay**. *The shield disable **is** the delayed event*; there is no separate "hide the visuals" step.
2. **On decloak complete**: a "decloak complete" event fires immediately, and a `HandleSetShieldState` event with the payload **set** is registered on a timer for `gameTime + ShieldDelay`.
3. **Also on decloak complete**: if the shield generator's **PowerPercentageWanted** (PoweredSubsystem `+0x90`) has fallen to zero or below, it is restored to `1.0` (100%). This is a *power* restore. The previous revision read the `1.0` as a shield HP value — it is not; the facing HP array at `+0xA8` is never touched by the cloak code. See [cloaking-state-machine.md](cloaking-state-machine.md), which was re-audited independently on the same day and reaches the same conclusion.
4. `InstantCloak` disables shields with **zero** delay.

The `isOn` byte itself is written by `PoweredSubsystem::SetOn` / `SetOff` (`0x00562560` / `0x00562630`), which also post a state-changed event and, when in a live MP game, a network-replication event.

### Cloak Event IDs

| ID | Fired by | Destination | Meaning |
|----|----------|-------------|---------|
| 0x00800077 | begin cloak | ship | Cloak started |
| 0x00800078 | cloak complete / instant cloak | ship | Cloak complete |
| 0x00800079 | begin decloak | ship | Decloak started |
| 0x0080007A | decloak complete / instant decloak | ship | Decloak complete |
| 0x0080007B | cloak start, decloak complete, instant cloak | shield | `ShieldClass::HandleSetShieldState` |
| 0x008000E3 | network (opcode 0x0E) | cloak | `StartCloakingHandler` |
| 0x008000E5 | network (opcode 0x0F) | cloak | `StopCloakingHandler` |

### Weapon Interaction

Weapons are **not** directly gated by cloak state in the C++ weapon code. The gating is indirect:

1. **Subsystem disable**: cloaking disables weapon systems through the PoweredSubsystem layer.
2. **AI/Python layer**: scripts check `ShipClass.IsCloaked()` before initiating fire.
3. **`IsCloaked`** (`0x005AC450`): reads ship+0x2DC, returns `+0xAC == 1` — true only in state 3, and it goes **false the instant a decloak begins**, not when it finishes.

### Object Layout

The cloak-specific fields:

| Offset | Type | Field |
|--------|------|-------|
| +0xAC | byte | isFullyCloaked (state 3 only) |
| +0xAD | byte | tryingToCloak (user intent — this is what StateUpdate flag 0x40 carries) |
| +0xB0 | int | state (0/2/3/5) |
| +0xB4 | float | timer |

…plus the inherited **PoweredSubsystem base block**, recovered this pass and useful well beyond cloaking:

| Offset | Field |
|--------|-------|
| +0x88 | Power received this frame |
| +0x8C | Power wanted this frame (= maxPowerRate × powerPct × dt) |
| +0x90 | **PowerPercentageWanted** (0…1.25) — SWIG `SetPowerPercentageWanted`, setter `0x00562430` |
| +0x94 | **Power efficiency** = received / wanted (clamped to 1.0 when wanted ≤ 0) |
| +0x98 | Secondary normalized power ratio |
| +0x9C | isOn (byte) |
| +0xA0 | Power mode: 0 = main-first, 1 = backup-first, 2 = backup-only |

Ship stores `CloakingSubsystem` at **ship+0x2DC**.

### Network Serialization

StateUpdate flag `0x40` serializes a **single byte — `tryingToCloak` (+0xAD)** — diffed against a per-peer cached copy and force-resent on a >1s timer. The integer state machine value at `+0xB0` is **never transmitted**; the client runs its own local state machine from the intent bit.

---

## 4. Weapon Systems

### Class Hierarchy

The previous revision's tree was wrong at the root. Corrected, with sizes read from each class's deleting destructor:

```
ShipSubsystem            (vtable 0x00892FC4, size 0x88)
  → PoweredSubsystem       (vtable 0x00892D98, size 0xA8)
  │   → WeaponSystem         (vtable 0x008938C4, size 0xF0)
  │       → TorpedoSystem      (vtable 0x00893598)
  │       → PhaserSystem       (vtable 0x00893240)
  │       → PulseWeaponSystem  (vtable 0x008933B0)
  │       → TractorBeamSystem
  → Weapon                 (vtable 0x00893834, size 0xA0)
      → TorpedoTube          (vtable 0x00893630, size 0xB0)
      → EnergyWeapon         (vtable 0x008930D8, size 0xC8)
          → PhaserBank         (vtable 0x00893194, size 0x128)
          → PulseWeapon        (vtable 0x00893318, size 0xD4)
          → TractorBeamProjector (vtable 0x008936F0, size 0x100 …see §6)
```

`0x00892FC4` — labelled "Weapon" in the revision before last — is actually **`ShipSubsystem`**, the root of the whole subsystem hierarchy. `Weapon`'s vtable is `0x00893834`.

> [!IMPORTANT]
> **Corrected 2026-07-13 (supersedes this doc's own prior correction).** Two further errors in the tree above have been fixed:
>
> 1. **`Weapon` derives `ShipSubsystem` *directly*** — it is **not** a `PoweredSubsystem`. Only the *System* containers are powered; an individual weapon has no power state of its own and reads its system's.
> 2. **`TorpedoTube` derives `Weapon` directly, not `EnergyWeapon`.** The earlier claim here was wrong. `TorpedoTube`'s constructor (`0x0057C4B0`) calls the **`Weapon`** constructor (`0x00583280`), not the `EnergyWeapon` constructor (`0x0056F950`), and the size arithmetic closes exactly: `Weapon` 0xA0 plus the tube's four own fields (`+0xA0` NumReady, `+0xA4` LastFireTime, `+0xA8` IsSkewFire, `+0xAC` ReloadTimers) = 0xB0. Torpedoes are not energy weapons, which is why they carry no charge.
>
> Also added above: `WeaponSystem` is a **real class** (not a loose container) and is the base of all four System containers; `PulseWeapon` is an **EnergyWeapon** sibling of `PhaserBank`, not a torpedo-branch class.
>
> Settled from three independent oracles in agreement — the SWIG shadow classes in `reference/scripts/App.py`, the `ancestors:` chains on the SWIG `Cast` wrappers in `07_audio_input.c`, and the C++ constructor chains plus deleting-destructor allocation sizes. See [weapon-firing-mechanics.md](weapon-firing-mechanics.md) for the full slot map and the audit that produced this correction.

### Phaser Charge (`0x00572B80` = `PhaserBank::UpdateCharge(dt, powerFraction)`)

```
isLocalPlayersWeapon = (not in a live MP game) or (weapon's ship == local player's ship)

if firing AND powerLevel in {2, 3}:                      // DISCHARGE
    charge -= dischargeRateFor(powerLevel) * dt
    if charge <= 0: charge = 0; stop firing

else if not firing:                                       // RECHARGE
    charge += RechargeRate * conditionPercentage * dt * powerFraction
    if not isLocalPlayersWeapon: charge *= 1.25
    charge = min(charge, MaxCharge)

// else: firing at power level 0 or 1 — charge is FROZEN, neither branch runs
```

Three corrections:

- **The middle term is the phaser bank's own health ratio** (`ShipSubsystem+0x34`, `condition / maxCondition`), **not a "power level."** A damaged phaser bank recharges proportionally slower. The power term is `powerFraction`, supplied by the caller.
- **`DAT_00890550` does not exist.** The multiplier is a literal `1.25`, and it applies to weapons **not** on the local player's ship — it is a **bonus for AI/remote ships**, not a penalty.
- **There is a third state the previous revision missed**: firing at power level 0 or 1 hits neither branch, so the charge simply holds.

`NormalDischargeRate` (`property+0x70`) exists but is **never read by this path**.

### Phaser Power Level (Discharge Rates)

Discharge is keyed on **`PhaserSystem+0xF0` = PowerLevel** — the same field that opcode `0x12` (`SetPhaserLevel`) writes:

| PowerLevel | Discharge rate |
|------------|----------------|
| 0 | 0.35 |
| 1 | 1.0 |
| 2 | 1.0 |
| anything else | 0.0 |

**Levels 1 and 2 are identical** — either a shipped bug or an unfinished tier. Worth preserving deliberately in OpenBC rather than "fixing" by accident. (The symbols `DAT_0089317C` / `…80` / `…84` are folded literals in the export; the *values* above are definitive, the symbol addresses are not verifiable from this corpus.)

### CanFire

**`CanFire` is a virtual at vtable slot `+0x84`**, not a property flag. Adjacent slots: `+0x7C` Fire, `+0x80` FireDumb, `+0x88` IsFiring. The previous revision's gate list misidentified two of its functions:

- **`0x00562210` is `PoweredSubsystem::Cast`** — a type-check downcast against RTTI type ID `0x801C`. It is not a "ship is alive" check; its real use is casting the parent system so the caller can read `isOn`.
- **`0x0056C350` is `ShipSubsystem::IsDisabled`** — returns *disabled* when `conditionPercentage (+0x34) < DisabledPercentage (property+0x40)`, then recurses over children: if any child is not disabled, the parent is not disabled.

Confirmed gates: charge (`+0xA0`) ≥ `MinFiringCharge` (`property+0x74`). The full override body could not be reached from the SWIG map, so treat the *complete* gate list as **unverified** — but do not carry forward the old list, since two of its entries are misattributed.

### EnergyWeaponProperty Offsets

All six confirmed via getter/setter pairs:

| Offset | Field | Sovereign Phaser |
|--------|-------|------------------|
| +0x68 | MaxCharge | 5.0 |
| +0x6C | RechargeRate | 0.08 |
| +0x70 | NormalDischargeRate | 1.0 (unused by the charge tick) |
| +0x74 | MinFiringCharge | 3.0 |
| +0x78 | MaxDamage | 300.0 |
| +0x7C | MaxDamageDistance | 70.0 |

Also present and previously undocumented: `+0x80` FireSound (string), `+0x84` IndicatorIconNum, `+0x88`/`+0x8C` indicator icon X/Y.

### Torpedo Reload (`0x0057D8A0`)

Gates on `numReady (+0xA0) < MaxReady (property+0x8C)` **and** ammo availability — the ammo check indexes the `TorpedoSystem`'s per-type ammo-count array by the current ammo type and requires it to exceed the count already loaded. On success it increments `numReady`, scans for the slot with the **largest** timer, sets that slot to `-1.0f`, and posts event `0x00800065`.

**`+0xAC` is a pointer to a heap float array**, not an inline array (which is what makes `TorpedoTube`'s 0xB0 size work out). Slot values: `-1.0f` = loaded/ready, `0.0f` = cooldown just started, `> 0.0f` = cooling down. The max-scan is seeded at `-1.0` with a strict comparison, so already-loaded slots are never re-picked.

### Torpedo Fire (`0x0057C9E0`)

Calls `CanFire` (vtable `+0x84`) and early-returns if false; creates the projectile; decrements `numReady`; stamps `LastFireTime (+0xA4)` from the game clock; finds the first timer slot ≤ 0.0 and sets it to `0.0f`.

**The network send is not host-only.** It is gated on **GameLive** (`0x0097FA89`), so *any* live MP participant emits opcode `0x19`; it then branches on **IsHost** (`0x0097FA8A`):

- **Client** → unicast to the host.
- **Host** → relay to the group.

The host relays to the **`"Forward"`** group, not `"NoMe"` — so **the originating client receives its own torpedo echoed back**. This matches BC's client-authoritative torpedo model and is a behavior OpenBC must reproduce.

### Torpedo Type Switch (`0x0057B230` = `TorpedoSystem::SetAmmoType(type, flag)`)

**No explicit lockout timer.** The lockout is implicit and emergent:

1. For each child tube, the **unload loop always runs** (drains `numReady` to zero).
2. The tube's type is set.
3. The **reload loop is guarded on `flag == 0`**. On the multiplayer path (`flag = 1`) it is skipped, so **every tube is left empty**.
4. Tubes must then reload from scratch through the normal cycle → effective lockout = `ReloadDelay` (40.0s for the Sovereign).

`TorpedoTubeProperty` carries **both** `+0x84 ImmediateDelay` and `+0x88 ReloadDelay`, so the flag is better read as "use the slow reload path" than as "immediate." The network send (opcode `0x1B`) fires only when the type actually changes and the game is live.

### Torpedo Wire Format (Opcode 0x19)

```
[0x19] [int32:weapon_obj_id] [byte:torpedo_model_idx] [byte:flags]
[compressed_vec3:velocity] [if has_target: int32 target_id] [compressed_vec4:target_offset]
```

The head (int32, byte, byte, compressed vec3) is confirmed against the handler (`0x0069F930`), which then bit-slices the second byte to gate the optional target fields. The tail is plausible but not independently re-verified this pass.

---

## 5. Repair System

> [!WARNING]
> **The repair rate formula is UNVERIFIED.** The function previously cited as its source, `0x005652A0`, **does not exist in `reference/decompiled/`** — Ghidra left an ~0x360-byte hole between `0x005651C0` and `0x00565520` and never disassembled it. The previous revision tagged this formula "VERIFIED"; that tag is withdrawn. It is reproduced below because it remains the best available hypothesis and is *circumstantially* well-supported (see below), but it must not be treated as evidence-backed until that address is force-disassembled in Ghidra.

### RepairSubsystem Layout

Size `0xC0`, vtable `0x00892E24`, RTTI type ID `0x8029`.

| Offset | Type | Field |
|--------|------|-------|
| +0x9C | byte | isOn (inherited) |
| +0xA8 | int | Queue count |
| +0xAC | ptr | Queue head |
| +0xB0 | ptr | Queue tail |
| +0xB4 | ptr | Node free-list |
| +0xB8 | ptr | Allocated-chunk list |
| +0xBC | int | Pool grow size (= 2) |

Property: `+0x4C` = MaxRepairPoints (float), `+0x50` = NumRepairTeams (int). Queue nodes are `{subsystem, next, prev}` and are appended at the **tail**.

### Repair Rate Formula (hypothesis — see warning above)

```
rawRepairAmount    = MaxRepairPoints * repairSystem.conditionPct * deltaTime
divisor            = min(queueCount, NumRepairTeams)
perSubsystemRepair = rawRepairAmount / divisor
conditionGain      = perSubsystemRepair / subsystem.RepairComplexity
```

**What *is* confirmed** — the "up to NumRepairTeams simultaneously" behavior, from two independent places:

- `IsBeingRepaired` (`0x00565890`) walks the queue but iterates **only `NumRepairTeams` times**: a subsystem is "being repaired" iff it sits within the first N nodes.
- The repair UI panel renders the first `NumRepairTeams` entries through a different code path than the remainder.

So the queue is a **priority list whose head N entries are the active repair slots**. That structural claim stands even though the arithmetic does not.

### Queue Rules (`AddSubsystem` = `0x00565520`)

| Rule | Status |
|------|--------|
| No maximum queue size — dynamically growing linked list | **Confirmed** (no bound check exists) |
| Duplicates rejected — walks the list first, returns 0 on match | **Confirmed** |
| Destroyed subsystems refused — requires absolute condition (`+0x30`) > 0 | **Confirmed** |
| Auto-remove on full repair (`ET_REPAIR_COMPLETED`) | **Unverified** — lives in the missing `0x005652A0` region |
| "Host or not-multiplayer" gate | **WRONG** — see below |

Two corrections:

- **The gate is an AND, not an OR, and it is not a gameplay gate.** `AddToRepairList` (`0x00565900`) calls `AddSubsystem` and then posts the network event `0x008000DF` **only when GameLive AND IsHost**. That is "we are in a live MP game *and* we are the host" — i.e. an emit gate for a network broadcast. In single-player the event is simply never posted because nothing needs to hear it. The previous revision read a network-emit condition as a gameplay condition and inverted it in the process.
- **Refusing a destroyed subsystem posts no event.** There is no `ET_REPAIR_CANNOT_BE_COMPLETED` here. Instead it makes a **local UI/feedback call**, and only when the subsystem belongs to the local player's ship and the UI is enabled. It then **returns 1 — the same value as success** — so callers cannot distinguish "added" from "refused, destroyed." Only the duplicate case returns 0. (An `ET_REPAIR_CANNOT_BE_COMPLETED` event may exist in the missing repair-tick region; it is not in `AddSubsystem`, which is where the previous revision placed it.)

### Sovereign Repair Values

- MaxRepairPoints: 50.0
- NumRepairTeams: 3
- Repair subsystem MaxCondition: 8,000 (RepairComplexity 1.0)

---

## 6. Tractor Beam

### Class Hierarchy

```
WeaponSystem  → TractorBeamSystem     (vtable 0x00893794, size 0x100)
EnergyWeapon  → TractorBeamProjector  (vtable 0x008936F0, size 0x100)
```

Both vtable addresses and both sizes are confirmed twice over: each class's constructor installs its vtable pointer, each deleting destructor frees 0x100 bytes, and both SWIG constructors allocate 0x100.

> The previous revision's **slot-1 vtable claims** (`0x005820C0`, `0x0057ECD0`) are **withdrawn**. `18_data_tables.c` contains no vtable byte dumps, so slot contents cannot be read from this corpus at all — and neither address is a function entry point anywhere in the export. Re-source from Ghidra or drop.

### 6 Modes, 5 Handlers  *(resolves the previous OQ-2)*

Dispatch lives in the **projector tick (`0x0057F8C0`)**, switching on `TractorBeamSystem+0xF4`:

| Value | Mode | Handler |
|-------|------|---------|
| 0 | HOLD | `0x0057FCD0` |
| 1 | TOW | `0x0057FF60` |
| 2 | PULL | `0x00580590` |
| 3 | PUSH | `0x00580740` |
| 4 | DOCK_STAGE_1 | `0x0057FF60` *(shared with TOW)* |
| 5 | DOCK_STAGE_2 | `0x00580910` |
| — | default | passthrough, consumes no force |

**TOW and DOCK_STAGE_1 share a handler** — which is semantically right, since docking stage 1 *is* a tow. That is why there are "five mode handlers" for six modes; it is a real code-sharing fact, not an omission.

Mode names are anchored in the SWIG enum (`TBS_HOLD, TBS_TOW, TBS_PULL, TBS_PUSH, TBS_DOCK_STAGE_1, TBS_DOCK_STAGE_2`, in declaration order → 0–5), corroborated by shipped AI scripts that treat DOCK_STAGE_2 as following DOCK_STAGE_1.

**Force accounting**: each handler returns the force it did *not* use, and the tick accumulates `available − returned` into `TractorBeamSystem+0xFC` — the running total of force **consumed**. That accumulator is what feeds the drag ratio below.

### Tractor Force (`0x00580F50`)

```
distanceRatio = min(1.0, maxDamageDistance / beamDistance)
force = maxDamage * (systemCondition * projectorCondition) * distanceRatio
if (system has a target tracker):
    force *= targetCondition
return force * deltaTime
```

`maxDamage` and `maxDamageDistance` come from the shared `EnergyWeaponProperty` (`+0x78` / `+0x7C`) — they are not fields on the projector. The condition terms are the system's and the projector's own health ratios.

> **Notation fix**: the previous revision wrote these as additive offsets (`*(p1+0x24+0xf0)`). They are **pointer dereferences** — `projector+0x24` holds the `TractorBeamSystem` pointer, which you dereference *before* adding the field offset. An implementer following the old notation will read garbage.

> **Withdrawn**: `DAT_0088B9C0` ("distance-threshold gate = 0.0f") **does not exist** — zero occurrences across the corpus, and this function contains no distance-threshold gate of any kind. Likewise `DAT_00888860` ("drag baseline = 1.0f") in the next subsection. Both appear to have been invented.

Features absent from the OpenBC spec: linear distance falloff beyond `maxDamageDistance`, health scaling on *both* the system and the projector, and optional target-condition scaling.

### Speed Drag (`ImpulseEngineSubsystem`)

**Multiplicative, not additive**, and it applies to **four** quantities, not one:

```
tractorRatio = forceConsumed / totalMaxForce      // 0x005822D0
effective    = base * (1.0 - tractorRatio)
```

| Function | ImpulseEngineProperty field | Quantity | Sovereign |
|----------|----------------------------|----------|-----------|
| `0x00561230` | +0x4C | MaxSpeed | 7.5 |
| `0x00561330` | +0x50 | MaxAccel | 1.6 |
| `0x00561430` | +0x54 | MaxAngularVelocity | 0.3 |
| `0x00561530` | +0x58 | MaxAngularAccel | 0.15 |

All four are gated on the `TractorBeamSystem` pointer at `ImpulseEngine+0xA8` being non-NULL, and all four call the same ratio function. At full tractor output speed drops to zero; at half output it halves.

**Behavioral asymmetry worth preserving**: the three angular/acceleration variants clamp the `(1 − ratio)` factor into [0,1] *before* multiplying. The MaxSpeed variant does **not** — it instead clamps the *result* to ≤ base and floors it at zero. The net effect is similar, but an implementer who copies one formula to all four will diverge if `ratio > 1` is ever reachable.

Also: **drag stacks on top of engine health**, it doesn't replace it. Each getter first walks the child impulse engines and subtracts either the full per-engine share (if the child is dead) or `(1 − childCondition) × share`. The tractor ratio then multiplies whatever survives that.

`0x005822D0` guards divide-by-zero: if the total max force is ≤ 0 it returns 0.0.

> **Offset collision, easy to trip on**: on the **projector**, `+0xF8` is the current target object ID. On the **system**, `+0xF8` is the total max force. Same offset, different class.

### Tractor Beam Applies No Damage

All five mode handlers only manipulate the target's velocity and angular velocity. Direct enumeration of every function each of them calls (`0x0057FCD0`, `0x0057FF60`, `0x00580590`, `0x00580740`, `0x00580910`) yields only ship velocity accessors and vector math — **no call to `DoDamage`, to `ProcessDamage`, or to the HP path at `0x005AF4A0`**.

This is now anchored on the handlers' own call lists rather than on an xref count of `DoDamage` (which the previous revision got wrong — see §1). The conclusion is unchanged and the evidence is stronger.

### Sovereign Tractor Values

- 4 projectors (2 forward, 2 aft), 1,500 MaxCondition each, RepairComplexity 7.0
- Tractor system: 3,000 MaxCondition, RepairComplexity 7.0
- Per-projector MaxDamage 80.0, MaxDamageDistance 114.0
- MaxCharge 5.0, MinFiringCharge 3.0
- RechargeRate: 0.5 (forward), 0.3 (aft)

---

## 7. Ship Death, Explosions, and Respawn

> [!IMPORTANT]
> **Opcode 0x29 does not carry HP damage.** It replicates *visible* (hull-breach) damage descriptors. It is a cosmetic-geometry message. Whatever kills the ship happens elsewhere, through the HP pipeline (§1). The name "Explosion" is historical and misleading; treat it as **VisibleDamage**.

### Opcode 0x29 — wire format (CORRECTED)

```
[0x29] [object_id:i32] [position:cv4] [radius:cf16] [strength:cf16]
```

**Radius comes first.** The previous revision had the two CF16 fields reversed (`[damage][radius]`), which would make any clean-room implementation swap blast radius and damage magnitude. Confirmed on **both** sides of the wire: the sender (`0x00595C60`) writes radius then strength; the handler (`0x006A0080`) reads them in that order and passes them to the descriptor constructor in that order.

The handler resolves the object, builds a descriptor, and calls **`ProcessDamage` (`0x00593E50`) directly, bypassing `DoDamage`** — because the position is already in the target's local space and needs no transform. That is why `DoDamage`'s caller set excludes it.

Note the double-scaling bug documented in §1: the sender replays descriptors that `ProcessDamage` has already scaled by the per-ship visible-damage modifiers, and the receiver scales them again.

### Opcode 0x14 — DestroyObject (`0x006A01E0`)

```
[0x14] [object_id:i32]
```

The handler looks the object up and then **branches**:

- **If the object has no owning manager** (`obj+0x20 == 0`): mark it dead via `vtable[0x138](1, 0)`, then destruct via `vtable[0](1)` (slot 0 with flag 1 — the scalar-deleting destructor; in the TG hierarchy slot 0 is the deleting dtor, not `GetRTTI`).
- **If it does have an owning manager**: **neither** of those happens. The handler delegates to `manager_vtable[0x5C](objectID)` and lets the manager do the teardown.

The previous revision presented the mark-dead + destruct steps as unconditional. They are the **fallback path only**. An implementation that always destructs will double-free managed objects.

### Respawn

**No dedicated respawn mechanism.** Destroy the old object, create a new one (`ObjCreateTeam` 0x03 with fresh HP).

> [!NOTE]
> See [networking/ship-death-lifecycle.md](../networking/ship-death-lifecycle.md) for the full lifecycle, including the observation that DestroyObject (0x14) is suppressed Python-side in pure combat traces.

---

## 8. Sovereign Class Reference Values

**100% script-match** against `reference/scripts/ships/Hardpoints/sovereign.py` — every row re-verified line-by-line this pass. This is the one section of the previous revision that needed no corrections, only additions.

### Hull and Subsystem HP

| Subsystem | MaxCondition | RepairComplexity |
|-----------|-------------|------------------|
| Hull | 12,000 | 3.0 |
| Shield Generator | 10,000 | 2.0 |
| Bridge | 10,000 | 4.0 |
| Sensor Array | 8,000 | 1.0 |
| Phaser Controller | 8,000 | **7.0** |
| Repair | 8,000 | 1.0 |
| Warp Engines (system) | 8,000 | **3.0** |
| Warp Core (reactor) | 7,000 | 2.0 |
| Torpedo System | 6,000 | **3.0** |
| Port/Star Warp (each) | 4,500 | **3.0** |
| Impulse Engines (system) | 3,000 | 3.0 |
| Port/Star Impulse (each) | 3,000 | **3.0** |
| Tractor System | 3,000 | 7.0 |
| Forward Torpedo (each, ×4) | 2,200 | **3.0** |
| Aft Torpedo (each, ×2) | 2,200 | **3.0** |
| Tractor Projector (each, ×4) | 1,500 | 7.0 |
| Phaser Emitter (each, ×8) | 1,000 | **7.0** |

The bolded RepairComplexity values were left as "—" in the previous revision. They are **all present in the script**, and they matter: the repair formula divides by RepairComplexity, so phasers and tractors (7.0) repair roughly **seven times slower** than sensors or the repair bay itself (1.0).

### Shields

| Facing | Max HP | Charge/sec |
|--------|--------|------------|
| Front | 11,000 | 12.0 |
| Rear | 5,500 | 12.0 |
| Top | 11,000 | 12.0 |
| Bottom | 11,000 | 12.0 |
| Left | 5,500 | 12.0 |
| Right | 5,500 | 12.0 |

### Values the previous revision omitted

- **Torpedo ammo**: photon 200, quantum 60, third type 0 (unstocked).
- **Torpedo ReloadDelay**: 40.0s on all six tubes (this is the number that sets the implicit type-switch lockout in §4).
- **NormalDischargeRate**: 1.0 on all phasers and all tractor projectors.
- **NormalPowerPerSecond**: Shield Generator 450, Impulse 200, Tractors 700 — directly relevant to the power-budget shield recharge in §2.
- **Impulse tuning**: MaxSpeed 7.5, MaxAccel 1.6, MaxAngularVelocity 0.3, MaxAngularAccel 0.15 — these are the four bases the tractor drag multiplies (§6).

---

## 9. OpenBC Corrections Summary

| OpenBC Claim | Verdict | Actual |
|-------------|---------|--------|
| `DoDamage` reduces hull/subsystem HP | **WRONG** | It carves mesh breach geometry. HP lives in a separate pipeline (`DamageSystem` → `0x005AF4A0` → `SetCondition`) |
| Collision damage = capped scalar applied to HP | **WRONG** | The capped scalar (0.1–0.5) is a breach **radius**; strength is a fixed 6000 |
| Weapon hit doubles damage, halves radius | **WRONG** | It doubles the **radius** and halves the **damage** |
| Explosion (0x29) wire = `[damage][radius]` | **WRONG** | `[radius][strength]` — radius first, and it carries no HP |
| Cloak states: 0,1,2,3 | **WRONG** | States are 0,2,3,5 (ghost states 1,4 never assigned, but present in the public API) |
| Shields drop to 0 on cloak | **WRONG** | HP preserved; the subsystem is disabled via a ShieldDelay-delayed event |
| Shields reset to 1.0 HP on decloak | **WRONG** | The shield's **power allocation** is restored to 100% if it had fallen to zero. HP is never touched |
| Subsystem damage: 50% overflow to nearest by distance | **WRONG** | AABB overlap collection (`0x004BD9F0`); no distance selection, no 50% split |
| Shield absorption: all-or-nothing per facing | **PARTIALLY WRONG** | AoE splits 1/6 per facing, each absorbing independently, with linear distance falloff |
| Shield recharge: rate × dt | **WRONG** | Power-budget based; returns leftover **budget**. Driver function not present in the export |
| Cloak energy-failure threshold is a named global | **WRONG** | Literal 0.8 on the cloak's PoweredSubsystem power **efficiency** |
| Phaser recharge middle term is power level | **WRONG** | It is the phaser bank's own **health ratio**; ×1.25 **bonus** for non-local ships |
| Phaser discharge has 3 distinct intensity rates | **PARTIALLY WRONG** | Levels 1 and 2 are **identical** (1.0); level 0 = 0.35; anything else = 0.0 |
| Torpedo fire (0x19) is host-only | **WRONG** | Sent by client **and** host; host relays to `"Forward"`, so the shooter gets its own echo |
| Repair queue max 8 | **WRONG** | No limit — dynamically growing linked list |
| Only top-priority repaired | **WRONG** | Head-N entries are active slots (N = NumRepairTeams) — **confirmed independently of the rate formula** |
| Repair rate: `maxPoints × numTeams × dt` | **UNVERIFIED** | Hypothesis in §5; the source function is missing from the export |
| Repair gated on "host or single-player" | **WRONG** | The gate is `GameLive AND IsHost`, and it gates a **network emit**, not the repair itself |
| Tractor drag: `max_damage × dt × 0.1` | **WRONG** | Multiplicative `× (1 − forceUsed/totalMaxForce)`, applied to **four** quantities |
| Tractor damage: `max_damage × dt × 0.02` | **NOT FOUND** | No damage applied by any tractor mode (call-list verified across all five handlers) |
| Torpedo type switch = explicit lockout timer | **CONFIRMED WRONG** | Implicit: all tubes emptied (reload loop skipped), must reload from scratch (40s) |
| DestroyObject always destructs the object | **WRONG** | Only when the object has no owning manager; otherwise it delegates to the manager |
| Sovereign hardpoint values (hull/shields/subsystems) | **CONFIRMED** | See §8 — the previous revision's numbers were all correct |
| Torpedo per-tube independent cooldown | **CONFIRMED** | Timer array reached through a pointer at `+0xAC`, one slot per ready-round |
| 0 HP subsystems not auto-queued | **CONFIRMED** | Explicit condition > 0 check — but it returns *success*, and posts no event |

---

## Correction Log — 2026-07-13 Audit

Corrections applied to the previous ("verified, zero corrections") revision, ordered by severity.

| # | Section | Correction |
|---|---------|-----------|
| C-1 | §0, §1 | **`DoDamage`/`ProcessDamage` are the visible-damage (mesh-breach) system, not the HP system.** The entire damage pipeline section described the wrong subsystem. The real HP path is now documented. |
| C-2 | §1 | `DoDamage`'s argument order is `(pos, radius, damage)`. Every downstream formula in the old §1 had radius and damage transposed. |
| C-3 | §7 | Opcode 0x29's two CF16 fields were reversed. Corrected to `[radius][strength]`, confirmed on both sides of the wire. |
| C-4 | §1 | Weapon scaling: the **radius** is doubled and the **damage** halved, not the reverse. |
| C-5 | §1 | Collision: the impact-energy term (capped 0.5) is the **radius**; strength is a fixed 6000. |
| C-6 | §3 | "Shield HP reset to 1.0 on decloak" was a misread of a PoweredSubsystem power-percentage field. Shields' HP is never touched by cloak code. |
| C-7 | §1 | `DoDamage` has **4** callers, not 3 (the missing one is a SWIG shim — Python can inject damage volumes). The old "exactly 3 xrefs" claim was the sole evidence for the tractor negative claim; that claim is now re-anchored on stronger evidence. |
| C-8 | §4 | Phaser recharge's middle term is the bank's **health ratio**, not a power level. The 1.25 multiplier is a **bonus for remote/AI ships**, not a penalty, and `DAT_00890550` does not exist. |
| C-9 | §4 | Class hierarchy root was wrong: `0x00892FC4` is `ShipSubsystem`, not `Weapon`. |
| C-10 | §4 | `CanFire` is a vtable virtual (`+0x84`); two of the six cited "gate functions" were misidentified (`Cast` and `IsDisabled`). |
| C-11 | §4 | Opcode 0x19 is emitted by **client and host**, gated on GameLive — not host-only. |
| C-12 | §5 | The repair rate formula's source function **does not exist in the export**. "VERIFIED" tag withdrawn. |
| C-13 | §5 | The repair "host or single-player" gate is actually `GameLive AND IsHost`, and it gates a network emit. Destroyed-subsystem refusal posts no event and returns *success*. |
| C-14 | §6 | `DAT_0088B9C0` and `DAT_00888860` do not exist. Tractor vtable slot-1 claims withdrawn (not function entry points). |
| C-15 | §7 | DestroyObject's mark-dead + destruct path is **conditional** on the object having no owning manager. |
| C-16 | §2 | The shield ray-intersect function's only caller is **AI targeting** — the "directed damage uses it" claim is unsourced. Its returned normal is a 2:1 blend, not the true ellipsoid normal. |
| C-17 | §2 | Shield recharge is **not** driven by events `0x0080006D`–`0x00800071` (those are UI events). `ShieldClass` registers only `0x0080007B`. |
| C-18 | §3 | Cloak energy threshold is a literal **0.8** on power **efficiency**; `DAT_0088D4EC` does not exist. |
| C-19 | §1, §2 | Several cited `DAT_` symbols (`0x00893F28`, `0x0088BF28`, `0x0088BACC`, `0x008887A8`) do not appear in the corpus — the *values* are right, the symbols are folded literals and cannot be cited from this source. |
| C-20 | §6 | **OQ-2 resolved**: tractor mode dispatch found at `0x0057F8C0`; six modes, five handlers (TOW and DOCK_STAGE_1 share one). |
| C-21 | §8 | RepairComplexity filled in for every subsystem previously marked "—"; ammo, ReloadDelay, power and impulse tuning values added. |

### Method note for future audits

The decompiled corpus now ships with **merged symbols**, so many functions have real names and a `FUN_<addr>` grep will silently return nothing for a function that does exist. Grep the header comments (`====== 0x00594020`) instead.

The single highest-value naming oracle in this binary is the **SWIG wrapper table** in `07_audio_input.c`: ~4,000 wrappers, each carrying its full ancestor chain in a comment and each either tail-calling the real implementation or inlining the exact field offset it touches. Every offset identity settled in this audit — `VisibleDamageRadiusModifier`, `PowerLevel`, `ConditionPercentage`, `Torpedo::Damage` — was settled by finding its accessor, not by reading more disassembly. Cross-check against the shipped scripts in `reference/scripts/`, which call those bindings with named arguments.

---

## Open Questions

- **OQ-1** (§5): Force-disassemble `0x005651C0`–`0x00565520` in Ghidra and decompile `0x005652A0`. This is the only thing standing between §5 and full verification, and it is invisible to every grep-based workflow in this repo.
- **OQ-2** (§2): Re-pull `0x0056A210`–`0x0056A420`. The per-tick shield update almost certainly lives in that hole; without it the recharge cadence is a hypothesis.
- **OQ-3** (§3): Source the `CloakTime` / `ShieldDelay` values (5.0 / 1.0) from the Ghidra data listing. They are not in the decompiled C and no shipped script sets them.
- **OQ-4** (§1): Re-derive the gate semantics at `0x00593F30`. It is a 3-way gate, and the flag at `0x0097FA89` is **GameLive**, not IsHost — so the old "client-only damage notification" gloss cannot be right as stated.
- **OQ-5** (§4): Recover the `PhaserBank::CanFire` override body to enumerate its true gate list. The old list should not be carried forward.
- **OQ-6** (cascade): The companion docs ([damage-system.md](damage-system.md), [shield-system.md](shield-system.md), [cloaking-state-machine.md](cloaking-state-machine.md), [weapon-firing-mechanics.md](weapon-firing-mechanics.md), [repair-tractor-analysis.md](repair-tractor-analysis.md)) and the OpenBC clean-room specs derived from them inherit corrections C-1 through C-6 in particular. They have **not** been updated. A cascade sweep is needed.
