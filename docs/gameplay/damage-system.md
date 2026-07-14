> [docs](../README.md) / [gameplay](README.md) / damage-system.md

---
title: Bridge Commander Damage System
type: reference + explanation
audience: re-engineer
validated: 2026-07-14
methodology: FUNCTION_DOC_WORKFLOW_V5 (re-audited against reference/decompiled)
binary:
  name: stbc.exe
  size: 6182400
  base: 0x00400000
status: partial
evidence:
  - claim: "There are TWO independent damage systems. The HP system (subsystem condition) and the visible-damage-geometry system (scorch decals / cloned damaged models) share entry points but never touch each other's state."
    address: 0x005B0060
    function: ShipClass__AddDamage
    confidence: high
    note: "MAJOR CORRECTION 2026-07-13. The pre-2026-07-13 version of this doc described the geometry system throughout while calling it the damage pipeline. ShipClass::AddDamage is the function that calls into BOTH, which is what fused them in earlier passes."
  - claim: "The SWIG surface names the geometry system explicitly: DamageableObject_AddObjectDamageVolume (0x00608CB0), SetVisibleDamageRadiusModifier (0x006088D0 -> ship+0x1B8), SetVisibleDamageStrengthModifier (0x00608950 -> ship+0x1BC), SetDamageGeometryEnabled (0x00609510 -> DAT_008E5C1C)"
    address: 0x00608CB0
    function: SWIG DamageableObject block
    confidence: high
    note: "reference/decompiled/07_audio_input.c, DamageableObject SWIG block. Sibling methods RemoveVisibleDamage / DamageRefresh / HasClonedModel / GetClonedModelCount confirm the class of behavior."
  - claim: "There is no hull-HP field on the ship. All HP in the game is ShipSubsystem condition at subsystem+0x30. The hull is an ordinary subsystem instance at ship+0x2C4."
    address: 0x0060CF90
    function: swig_ShipSubsystem_GetCondition
    confidence: high
    note: "GetCondition returns subsystem+0x30. swig_ShipClass_GetHull (0x00609F70) returns *(ship+0x2C4). See hull-subsystem.md."
  - claim: "ship+0x14C is LifeTime, NOT hull HP. It is counted down by DamageableObject::Update (0x00592C00), which fires event 0x0080004F and triggers area-of-effect damage on expiry."
    address: 0x00608F90
    function: swig_DamageableObject_SetLifeTime
    confidence: high
    note: "CORRECTION. Prior passes carried '+0x14C = DamageableObject HP slot' from protocol leaf #18. SetLifeTime (0x00608F90) / GetLifeTime (0x00609010) write and read it. The only other consumer is a gate inside ShipSubsystem::SetCondition that suppresses damage events on an already-exploding ship."
  - claim: "ShipClass::DamageSystem (0x005AF4A0) is the sole HP decrementer. Signature (ShipSubsystem*, float damage, DamageableObject* attacker, bool bDestroy); returns overflow damage."
    address: 0x005AF4A0
    function: ShipClass__DamageSystem
    confidence: high
    note: "swig_ShipClass_DamageSystem parses format 'OOf|Oi' and calls it. Writes condition via ShipSubsystem::SetCondition (0x0056C470)."
  - claim: "ShipSubsystem::SetCondition (0x0056C470) is the only writer of subsystem+0x30 outside of network ReadState. Clamps to GetMaxCondition (property+0x20), recomputes the ratio at +0x34, notifies the condition watcher, fires event 0x0080006B on the parent ship when condition < max."
    address: 0x0056C470
    function: ShipSubsystem__SetCondition
    confidence: high
  - claim: "Ship::ApplyDamageAtPoint (0x005AFD70) is the convergence point for every HP path. Signature (NiPoint3* hitPoint, float* pDamage IN/OUT, float radiusBonus, DamageableObject* attacker, int bDamageHull)."
    address: 0x005AFD70
    function: Ship__ApplyDamageAtPoint
    confidence: high
    note: "CORRECTION. Previously documented as 'SubsystemDamageDistributor' with a 'shieldScale' parameter. The float is a bounding-sphere fattening term (radiusBonus), not a shield multiplier. It performs no shield absorption at all."
  - claim: "ApplyDamageAtPoint gathers candidate subsystems by sphere test (0x005AECC0 -> recursive 0x005AEB90) against subsystem position +0x78 and property radius +0x44, gated on IsTargetable and condition > 0. The hull (ship+0x2C4) is ALWAYS appended, then erased only if bDamageHull==0 and other subsystems were hit."
    address: 0x005AECC0
    function: Ship__CollectSubsystemsNearPoint
    confidence: high
  - claim: "Each collected subsystem receives the FULL *pDamage, not a share. *pDamage is written back as the SUM of per-subsystem overflows."
    address: 0x005AFD70
    function: Ship__ApplyDamageAtPoint
    confidence: high
    note: "The loop reads *pDamage fresh each iteration and never mutates it inside the loop. This is why an in/out pointer is used: the caller sees leftover damage, not remaining damage."
  - claim: "Weapon hits apply HP via Ship::TakeWeaponDamage (0x005AF630), NOT via WeaponHitHandler. WeaponHitHandler (0x005AF010, event 0x00800064) is a VISUAL-ONLY reaction handler."
    address: 0x005AF010
    function: ShipClass__WeaponHitHandler
    confidence: high
    note: "CORRECTION. Handler registered by name at 0x005AB6A0 as 'ShipClass::WeaponHitHandler'. On a shield hit it draws the shield bubble and calls Python Effects.TorpedoShieldHit; on a hull hit it calls Python Effects.PhaserHullHit / TorpedoHullHit and then spawns the cosmetic scorch. It applies zero HP."
  - claim: "WeaponHitEvent+0x58 is a BYTE bHitHull, precomputed by the weapon-hit resolver — not a shield ray-test performed by the handler."
    address: 0x005AF010
    function: ShipClass__WeaponHitHandler
    confidence: high
  - claim: "Explosion / area-of-effect HP damage is produced LOCALLY by DamageableObject::ApplySplashDamage (0x00593C10), whose only caller is the LifeTime countdown in DamageableObject::Update (0x00592C00). It is never triggered by a network message."
    address: 0x00593C10
    function: DamageableObject__ApplySplashDamage
    confidence: high
    note: "MAJOR CORRECTION. Damage at self+0x154, radius at self+0x158. Falloff (1 - dist/radius). This is the only place in the corpus that drains shield facings on the damage side."
  - claim: "Shield facing absorption on the damage side happens ONLY inside ApplySplashDamage: 6 facings at shield+0xA8..+0xBC, each absorbing at most damage/6."
    address: 0x00593C10
    function: DamageableObject__ApplySplashDamage
    confidence: high
    note: "The other two writers of shield+0xA8 are Recharge (0x0056A420) and RedistributeShields (0x0056A9C0). The weapon-vs-shield absorb routine is NOT in reference/decompiled — see OQ2."
  - claim: "Opcode 0x29 (Explosion_Net, 0x006A0080) applies ZERO HP damage. It reads objectID, a CompressedVector4 position, and two CF16 floats, then builds a geometry volume and calls the geometry walker. It is a visible-damage replication message."
    address: 0x006A0080
    function: Explosion_Net
    confidence: high
    note: "MAJOR CORRECTION. The two CF16 values are RADIUS then STRENGTH, in that order — confirmed independently by the volume ctor's argument order in three call sites."
  - claim: "DoDamage (0x00594020) signature is (float* dirLocal, float radius, float strength) — the pre-2026-07-13 doc had damage and radius transposed."
    address: 0x00594020
    function: DoDamage_Geometry
    confidence: high
    note: "The second argument is divided by the target node's bounding radius before being stored as the volume radius; the third passes through untouched to the volume's strength field. A length cannot be a damage value."
  - claim: "DoDamage_CollisionContacts (0x005952D0) computes its scale factor ONCE before the loop, and that scale is the volume RADIUS (0.1..0.5), not a damage fraction. Strength is a hard-coded 6000.0f."
    address: 0x005952D0
    function: DoDamage_CollisionContacts
    confidence: high
    note: "CORRECTION. The pre-2026-07-13 doc read 6000.0f as 'max_damage' and 0.1..0.5 as a damage fraction. Collision energy scales the SIZE of the scorch mark, not its magnitude."
  - claim: "The FUN_00593F30 notification gate is (DamageGeometryEnabled != 0) && (GameLive == 0) — i.e. geometry refresh is scheduled only outside a live multiplayer game. It is NOT a client-vs-host gate."
    address: 0x00593F30
    function: ScheduleDamageGeometryRefresh
    confidence: high
    note: "CORRECTION. DAT_008E5C1C is DamageGeometryEnabled (SWIG SetDamageGeometryEnabled 0x00609510), and DAT_0097FA89 is GameLive per the CLAUDE.md flag correction — not IsHost. Both host and client skip this during live MP."
  - claim: "HostCollisionEffectHandler (0x005AFAD0) entry gate is (IsHost || !GameLive) — an AUTHORITY gate, meaning 'host in a live MP game, or anyone in single-player'."
    address: 0x005AFAD0
    function: ShipClass__HostCollisionEffectHandler
    confidence: high
    note: "CORRECTION of the flag reading. DAT_0097FA8A is IsHost and DAT_0097FA89 is GameLive per CLAUDE.md. Pure clients skip the whole function and consume replicated results instead."
  - claim: "Collision damage formula: dmg = (energy / mass) / contactCount; if dmg > 0.01 then dmg = dmg * 900.0 + 500.0. The 0.01 is a scale threshold, not a dead zone — smaller values pass through unscaled."
    address: 0x005AFAD0
    function: ShipClass__HostCollisionEffectHandler
    confidence: high
    note: "CORRECTED 2026-07-14: the VALUES 900.0f / 500.0f / 0.01f are right, but the symbols DAT_008944BC / DAT_008944B8 / DAT_00888A78 DO NOT EXIST (zero corpus hits — Ghidra folds .rdata float loads into literals). The addresses were invented and stamped 'byte-confirmed'. Cite the values, not the addresses."
  - claim: "The collision handler passes &dmg by reference to every contact in sequence, so damage CASCADES: each contact consumes the previous contact's overflow rather than applying the full amount."
    address: 0x005AFAD0
    function: ShipClass__HostCollisionEffectHandler
    confidence: high
  - claim: "The collision path is the only HP caller that converts the hit point into ship-local model space before calling ApplyDamageAtPoint. ShipClass::AddDamage and ApplySplashDamage pass WORLD-space points into a test that compares against local-space subsystem positions."
    address: 0x005AFD70
    function: Ship__ApplyDamageAtPoint
    confidence: medium
    note: "OQ1 — likely a shipped BC bug. Consequence: those two paths effectively only ever damage the always-appended hull. See Open Questions."
  - claim: "DestroyObject_Net (0x006A01E0, opcode 0x14) branches on parent-vs-no-parent (obj+0x20), not on a type check."
    address: 0x006A01E0
    function: DestroyObject_Net
    confidence: high
    note: "Confirmed. The '0x8003 type filter' claim on the lookup FUN_00434E00 could NOT be reproduced from reference/decompiled — the literal 0 in the first argument slot is the context argument. Downgraded to unverified."
  - claim: "DamageVolume (geometry) is 0x38 bytes, ctor 0x004BBDE0, vtable 0x0088C6C4, layout {vtable +0, refcount +4, center +0x08..0x10, radius +0x14, radius^2 +0x18, strength +0x1C, AABB min +0x20..0x28, AABB max +0x2C..0x34}"
    address: 0x004BBDE0
    function: DamageVolume_Ctor
    confidence: high
    note: "CORRECTION. +0x1C is the STRENGTH float (the ctor's third argument), not a sourceRef. The AABB is a cube: center +/- radius on all three axes. NOTE (2026-07-14): the trailing 'Struct ends at 0x34, not 0x38' was WRONG and is struck — the AABB-max float AT +0x34 occupies bytes 0x34-0x38, the allocation is NiAlloc(0x38), and this doc's own layout table agrees. The struct IS 0x38 bytes."
  - claim: "ship+0x13C is a refcounted container (vtable PTR_LAB_00893D28) related to the damage-geometry chunk / cloned-model system, NOT a 'hull damage receiver'."
    address: 0x0059EE00
    function: null
    confidence: medium
    note: "CORRECTION of the label. The FUN_00593EE0 link could not be proven because Ghidra loses the ECX for both calls in that chain; FUN_004B2120 resolves to array-growth bookkeeping, not damage application."
companions:
  - docs/gameplay/hull-subsystem.md
  - docs/gameplay/shield-system.md
  - docs/gameplay/repair-system.md
  - docs/protocol/collision-effect-protocol.md
  - docs/protocol/cf16-explosion-encoding.md
  - docs/networking/ship-death-lifecycle.md
  - docs/gameplay/collision-shield-interaction.md
  - docs/gameplay/collision-detection-system.md
---

> [!WARNING]
> **Rewritten 2026-07-13 after a re-audit against `reference/decompiled/`.** The previous version of this document (v5, "validated 2026-05-28") described the **visible damage-geometry system** — scorch decals and cloned damaged models — from top to bottom while calling it the damage pipeline. `DoDamage`, `ProcessDamage`, and the 0x38-byte "DamageVolume" do not touch hull points, subsystem condition, or shields. The real HP pipeline is a separate set of functions that converge on `Ship::ApplyDamageAtPoint` (0x005AFD70) and terminate in `ShipSubsystem::SetCondition` (0x0056C470).
>
> If you built anything against the old version, the load-bearing corrections are: **opcode 0x29 applies no damage**; **`ship+0x14C` is LifeTime, not HP**; **there is no hull HP field** (the hull is a subsystem); **`WeaponHitHandler` is a visual handler**; and **`DoDamage`'s last two arguments are radius and strength, not damage and radius**.

> [!NOTE]
> **2026-07-14 re-audit: the doc's central thesis HELD.** An independent pass re-derived the two-system split, the HP-lives-in-subsystem-condition model, the cosmetic nature of opcode 0x29, and `DoDamage`'s radius/strength arguments — all reproduce. Six material errors were found and are fixed inline; the worst (**`Hurtable` has no MP bypass**) inverted a dedicated-server implication, and one place had *demoted a correct claim* to "unverified".

# Bridge Commander Damage System

Reverse-engineered from `stbc.exe` via Ghidra decompilation, the SWIG binding surface, and the shipped hardpoint scripts. Addresses are absolute (image base 0x00400000).

> [!CAUTION]
> **Function and field names in this doc are a mix of shipped and invented — check before you cite one.**
>
> These names are **real**, recovered from the SWIG binding surface or from literal strings in the binary:
>
> | Offset / address | **Shipped name** | Recovered via |
> |---|---|---|
> | `ship+0x2E9` | **`Invincible`** | `IsInvincible` 0x00609CF0 / `SetInvincible` 0x00609C70 |
> | `ship+0x2EA` | **`Hurtable`** | `IsHurtable` 0x00609DF0 / `SetHurtable` 0x00609D70 |
> | `ship+0x2EC` | **`CollisionDamageDisabled`** | `IsCollisionDamageDisabled` 0x0060C1C0 |
> | `+0x154` / `+0x158` | **`SplashDamage`** / **`SplashDamageRadius`** | `SetSplashDamage` 0x00609200 |
> | `0x005AF010` | **`WeaponHitHandler`** | registered by literal string |
> | `0x005AFAD0` | **`HostCollisionEffectHandler`** | registered by literal string |
> | `0x00594020` | **`DoDamage`** | named in the corpus |
>
> These names are **inventions of this document** — descriptive, semantically accurate, but **not in the binary**: `ApplyDamageAtPoint`, `TakeWeaponDamage`, `CollectSubsystemsNearPoint`, `DamageSystem`, `DoDamage_CollisionContacts`, and the retired `ApplySplashDamage` (the shipped concept is **splash damage**). The frontmatter presents several of them in `function:` fields at `confidence: high`, which reads as evidence when it is only a label. Do not cite them as recovered symbols.

## The two systems

Bridge Commander has two things that both get called "damage", and the reason earlier passes fused them is that one public entry point — `ShipClass::AddDamage` — invokes both, one after the other.

**The HP system** decrements subsystem condition. Everything a player experiences as damage — losing shields, losing warp drive, dying — lives here. Its state is `subsystem+0x30` (current condition), and exactly one function writes it during gameplay.

**The visible-damage-geometry system** spawns scorch marks and swaps in pre-damaged model geometry. Its state is a list of 0x38-byte volumes attached to the ship's render model. It is purely cosmetic and can be switched off wholesale from script (`SetDamageGeometryEnabled`). Its per-ship tuning knobs are `ship+0x1B8` and `ship+0x1BC`, which the SWIG bindings name `VisibleDamageRadiusModifier` and `VisibleDamageStrengthModifier`.

> [!IMPORTANT]
> **Corrected 2026-07-14 — only the *refresh scheduler* is MP-gated, not "the geometry system".** The prior revision said the whole system "is disabled during live multiplayer by an internal gate." The GameLive check lives inside a single function (`0x00593F30`) whose gate is `(ship+0x1C4 == 0) && DamageGeometryEnabled && (GameLive == 0)`.
>
> **`DoDamage`, `ProcessDamage`, volume allocation, handler dispatch, and chunk enqueue all still run in a live MP game.** A client in a live game still builds a damage volume on every opcode 0x29 it receives. What's suppressed is only the deferred model *refresh*. (The dedicated-server advice below still stands — a headless server has no reason to run any of it — but the reason is "it's cosmetic", not "the engine already turns it off for you".)

The two systems never read each other's fields. The rest of this document treats them separately.

---

# Part 1 — The HP system

## Where HP actually lives

There is no hull HP variable on the ship. Every hit point in the game is a **subsystem condition** value, and the hull is an ordinary subsystem instance parked at the named slot `ship+0x2C4`.

| Field | Meaning |
|---|---|
| `subsystem+0x30` | **current condition — this is the HP** |
| `subsystem+0x34` | condition percentage (cached ratio, recomputed on write) |
| `subsystemProperty+0x20` | max condition (per-ship, set from the hardpoint script) |
| `subsystemProperty+0x24` | IsCritical — condition reaching zero kills the ship |
| `subsystemProperty+0x25` | IsTargetable — eligible for the sphere test |
| `subsystemProperty+0x40` | disabled percentage — below this the subsystem stops working |
| `ship+0x2C0` | ShieldClass instance |
| `shield+0xA8 .. +0xBC` | the six shield facings (current energy) |
| `ship+0x2C4` | HullClass instance (the "hull" is the one flagged IsPrimary) |
| `ship+0x284` | subsystem linked-list head (network round-robin) |
| `ship+0x29C` | subsystem update-list head (per-tick Update, excludes weapons) |
| `ship+0xD8` | mass |
| `ship+0x14C` | **LifeTime** — *not* HP (see below) |

`ship+0x14C` was documented as the hull HP slot for a long time and it is not. The SWIG bindings expose it as `SetLifeTime` / `GetLifeTime`, `DamageableObject::Update` counts it down, and when it reaches zero the object fires an expiry event and detonates. The single other place it is read is a gate inside `SetCondition` that suppresses damage events on an object that is already exploding — which is almost certainly how the "hull HP mirror" theory got started.

## The convergence point

Every HP path in the game ends up in the same two functions.

**`Ship::ApplyDamageAtPoint` (0x005AFD70)** takes a hit point, an in/out damage float, a radius bonus, an attacker, and a flag saying whether the hull may absorb.

1. It collects candidate subsystems (0x005AECC0, recursing through child subsystems at 0x005AEB90) by testing whether the hit point falls inside the subsystem's bounding sphere — its position at `+0x78`, fattened by the caller's radius bonus. Only targetable subsystems with condition above zero are eligible.
2. **The hull is always appended to the list**, whether or not it passed the sphere test.
3. If the caller said the hull may *not* absorb, and at least one other subsystem was hit, the hull is removed again. So `bDamageHull` really means "the hull may absorb even when something else was hit" — and when nothing else was hit, the hull absorbs regardless.
4. Every subsystem in the list is then handed the **full** damage value — not a share of it. The value is re-read from the pointer each iteration and is never modified inside the loop.
5. The in/out float is finally overwritten with the **sum of the per-subsystem overflows** — the damage that exceeded each subsystem's remaining condition. That is what the caller reads back, and it is why the parameter is a pointer.

The `radiusBonus` float is a bounding-sphere fattening term, nothing more. Earlier passes called it `shieldScale`; this function performs no shield absorption of any kind.

> [!CAUTION]
> **RETRACTED 2026-07-14 (second pass). The "everything is in bounding-radius units" box that stood here was FALSE, and so was the gameplay conclusion it drew.**
>
> The retracted claim was: *"`ShipSubsystem::GetWorldPosition` resolves a subsystem as `shipNode.pos + M × (sub.pos × shipNode.boundingRadius)`, so `radiusBonus = 1.5` is 1.5 **bounding radii** and therefore swallows essentially every subsystem on the ship."*
>
> **`NiAVObject+0x94` is the world SCALE, not the bounding radius.** The world bound is a *separate* `NiBound` at `+0x1C` (centre `+0x1C..+0x24`, radius `+0x28`). The shipped function is `ShipSubsystem::GetWorldLocation` (`0x0056C7B0`, SWIG-confirmed) and it computes the ordinary NI world transform `world = R × (s × local) + t`, with `s` a single float scaling all three components. **Nothing is normalized by anything.** Confirmed five independent ways, including `NiNode` vtable slot `+0x34` = `GetWorldBound()` = `lea eax,[ecx+0x1C]; ret` (`0x004341C0`) — the only such stub in `.text` — and `swig_DamageableObject_GetClonedModelRadius`, which calls that slot and reads `+0x0C` of the result.
>
> **The HP sphere collector never calls `GetWorldLocation` at all.** Its per-subsystem test (`0x005AEB90`) is plain model-local: `dist²(hitPoint, subsys+0x78) < (property+0x44 + damageRadius)²`. Subsystem positions at `+0x78` are loaded once from the hardpoint property and never normalized or world-cached. So `radiusBonus = 1.5` is a small **model-unit** bonus added to each subsystem's own hardpoint radius, and on a BC ship (hundreds of units long) it swallows essentially **nothing**.
>
> **The real mechanism was already in this document, two paragraphs up:** step 2 — **the hull is unconditionally appended to the damage list regardless of distance.** *That* is why every collision hurts. The retracted box reached the right feel ("ramming wrecks everything") through a mechanism that does not exist.
>
> This also means [OQ1](#open-questions) is **not** made worse by a normalization mismatch — the world-vs-local space bug stands on its own, unchanged.

**`ShipClass::DamageSystem` (0x005AF4A0)** is the only thing that decrements HP. It takes a subsystem, a damage amount, an attacker, and a force-destroy flag, and returns the overflow. In order:

- Single-player invulnerability cheat: if the target is the local player's ship and the invulnerability byte in the PlayWindow structure is set, it returns immediately.
- A per-ship damage-enabled gate — **`Hurtable`** (`ship+0x2EA`). If zero, it returns immediately.
- New condition = current − damage. Overflow = the negative remainder, or zero.
- If the result would be zero-or-below (or the caller forced destruction), the condition is clamped at zero — **unless** the ship is flagged **`Invincible`** (`ship+0x2E9`) and this subsystem is critical, in which case the condition is floored at 1% of max and the destroy is cancelled.

> [!CAUTION]
> **Corrected 2026-07-14 — `DamageSystem` has NO live-MP bypass. Both gates above are ABSOLUTE.**
>
> The prior revision claimed the god-mode check and the `Hurtable` gate are "bypassed in a live MP game." **`DamageSystem` (`0x005AF4A0`) reads neither `GameLive` nor `IsHost`.** Its two early-outs are unconditional.
>
> The GameLive bypass exists **only** in the collision handler's own pre-check (`0x005AFAD0`) — and that bypass is **self-defeating**: it lets the collision path proceed into `ApplyDamageAtPoint`, which then calls `DamageSystem`, which returns 0 for every subsystem anyway.
>
> **Consequence:** a ship with `Hurtable == 0` takes **zero damage through every path**, live MP or not. See the corrected dedicated-server implication #6 — the prior revision had it exactly backwards.
- If the subsystem itself is flagged invincible (`subsystem+0x44`), the condition is floored just above its disabled threshold instead.
- The result is written through `ShipSubsystem::SetCondition`.
- If the subsystem ended up destroyed **and** its property says IsCritical, the ship's `Destroyed` routine (0x005AFEA0) fires, which raises event `0x0080004E`.

Note what this means: **"hull destroyed ⇒ ship dies" is a data flag, not a code path.** IsCritical is set on the hull by the hardpoint script — and on other subsystems too. The Akira, for instance, marks its Bridge critical as well.

**`ShipSubsystem::SetCondition` (0x0056C470)** clamps to max condition (read from the property, not from the instance), writes `+0x30`, recomputes the ratio at `+0x34`, notifies the condition watcher, and raises event `0x0080006B` on the parent ship when the new condition is below max — gated on the ship not already being mid-explosion.

## HP entry points

### Collision — `ShipClass::HostCollisionEffectHandler` (0x005AFAD0)

Registered against the host-collision event (`0x008000FC`). Its entry gate reads the two multiplayer globals and, with the corrected flag semantics from `CLAUDE.md`, means **"only run on the authoritative side"**: the host in a live MP game, or anybody when no MP game is running (i.e. single-player). A pure client skips the function entirely and consumes replicated results instead. This is an authority gate, not the "IsClient" check earlier passes read it as.

Inner gates: the handler's *own* pre-check waives the god-mode byte and the `Hurtable` byte once a live MP game is running, and a per-ship **`CollisionDamageDisabled`** flag (`ship+0x2EC`) suppresses the whole thing.

> [!NOTE]
> That GameLive waiver is **cosmetic**. It only lets the handler proceed *into* `ApplyDamageAtPoint` — which calls `DamageSystem`, which re-checks `Hurtable` with **no** bypass and returns zero. A ship with `Hurtable == 0` still takes nothing. The waiver changes which code runs, not what damage lands.

Damage:

```
dmg = (collisionEnergy / shipMass) / contactCount
if dmg > 0.01:  dmg = dmg * 900.0 + 500.0
```

The 0.01 is a **scale threshold, not a dead zone** — values at or below it pass through unscaled (and are therefore negligible), rather than being discarded.

Then, for each contact point, the handler transforms the world-space contact into ship-local model space and calls `ApplyDamageAtPoint` with a radius bonus of 1.5, the other object as attacker, and hull-absorption enabled. Because the damage float is passed **by reference**, each contact consumes the previous contact's overflow — the damage **cascades** across contacts rather than being applied in full at each one.

Before the damage loop, if the ship has an active sensor/AI hook, the handler posts a collision-notification event (`0x00800053`) that the repair and AI systems listen for.

### Weapons — `Ship::TakeWeaponDamage` (0x005AF630)

This is where a phaser or torpedo hit becomes HP loss. It takes the hit point, the in/out damage, the weapon descriptor, and the firing object, then calls `ApplyDamageAtPoint` with the descriptor's radius.

> [!IMPORTANT]
> **Corrected 2026-07-14 — the hull gate reads the FIRING PHASER BANK, not the target's shields.**
>
> The prior revision said: *"If the descriptor says the weapon is shield-piercing-restricted, it checks the target's shield state and clears the hull-absorb flag accordingly."* **Nothing shield-related happens in this function.**
>
> What it actually does: when the descriptor's flag at `+0x08` is set, it casts the **firer** to a `PhaserBank` (`0x00570B20` = `PhaserBank::Cast`, IsA `0x802C`, settled via the SWIG wrapper at `0x006186A0`) and reads that bank's **`PowerSetting`** (`+0xAC`). **If the firing phaser bank is at power setting 0, the hull is barred from absorbing** — so the damage goes to subsystems instead.
>
> This is the shipped **"set phasers to low to knock out subsystems without destroying the ship"** mechanic, recovered. It is a property of the *shooter*, not the target.

> [!NOTE]
> **Also undocumented: weapon hits impart momentum.** Before the damage work, this function applies a **physics impulse** to the target when the firer passes `IsA(0x8006)` — scaling the firer's mass (`+0xD8`) by a direction and applying it at the world-space hit point. The doc treats weapon damage as purely a HP transaction; it is not.

**`ShipClass::WeaponHitHandler` (0x005AF010) applies no HP at all.** It is a reaction handler bound to the weapon-hit event (`0x00800064`), and it is a pure visual/audio responder:

- The hit event carries a precomputed **byte** at `+0x58` — `bHitHull` — set by the weapon-hit resolver. The handler does not perform any shield ray test; earlier passes were right that this is a cached flag and wrong about what it gates.
- If the hit landed on shields, it draws the shield-bubble glow and, for torpedoes, calls into Python (`Effects.TorpedoShieldHit`).
- If the hit reached the hull, it calls Python (`Effects.PhaserHullHit` / `Effects.TorpedoHullHit`) and then spawns a cosmetic scorch volume.

The weapon-hit event structure (built at 0x00595500, 0x60 bytes) carries: weapon type at `+0x2C` (0 = phaser, 1 = torpedo), direction at `+0x30`, position at `+0x3C`, radius at `+0x4C`, target condition at `+0x50`, damage at `+0x54`, the `bHitHull` byte at `+0x58`, and — written only when the game is live and we are the host — the firer's network object ID at `+0x5C`.

### Explosions and area-of-effect — `DamageableObject::ApplySplashDamage` (0x00593C10)

> [!NOTE]
> **The shipped name is "splash damage", not "area of effect".** The SWIG surface names the fields outright: `SetSplashDamage(damage, radius)` (`0x00609200`) writes **`+0x154` = damage** and **`+0x158` = radius**, with `GetSplashDamage` / `GetSplashDamageRadius` accessors. `ApplySplashDamage` is an invented name and has been retired.

This is the real explosion damage routine, and it is **entirely local**. Its only caller is the LifeTime countdown inside `DamageableObject::Update` (0x00592C00): when an object's lifetime hits zero it fires the expiry event (`0x0080004F`), marks itself expired, and detonates.

> [!IMPORTANT]
> **The shipped tuning — the most gameplay-relevant number in this document, and the prior revision omitted it.** `reference/scripts/loadspacehelper.py` sets splash on **every ship at load**:
>
> ```
> SetSplashDamage(hull.GetMaxCondition() * 0.1,  ship.GetRadius() * 2.0)
> ```
>
> So every ship's death blast is **10% of its own max hull, spread over twice its own radius, with linear falloff**. A big ship's explosion is proportionally devastating; a shuttle's is trivial. This is data, not code — an OpenBC server that hard-codes an explosion constant will get ship-class balance wrong across the board.

Per target found by the sphere query (skipping itself and already-expired objects):

```
dmg = scale * self.damage * (1 - distance / self.radius)      # self+0x154 damage, self+0x158 radius
if dmg > 0:
    if target has shields, shields are up, and the shield subsystem is not disabled:
        for each of the 6 facings:
            absorbed_i = min(facing_energy_i, dmg / 6)
            facing_energy_i -= absorbed_i
        dmg -= sum(absorbed_i)
    if dmg > 0:
        target.ApplyDamageAtPoint(explosionWorldPos, &dmg, self.radius, self, bDamageHull=1)
```

This is the only place in the decompiled **corpus** that drains shield facings — but see the retraction below, because that is a statement about `reference/decompiled/`, not about the game. Note the absorption model *here*: each facing independently absorbs up to one sixth of the incoming damage, so a fully-charged shield grid absorbs the whole hit and a stripped one absorbs nothing — direction does not enter into it at this layer.

> [!CAUTION]
> **RETRACTED 2026-07-14 — "the only shield drain in the corpus" was true of the corpus and false of the game. [OQ2 is CLOSED.](#open-questions)**
>
> The weapon path drains shield facings too, via `ShieldClass::SetCurShields` (`0x0056A5C0`), called from `0x005AEF75`. The routine that does it — **`ShipClass::ApplyWeaponHit` (`0x005AED90`)** — and the `bHitHull` resolver — **`ShipClass::TestHit` (`0x005AE730`)** — are `.rdata`-vtable-only bodies with **no Ghidra function object and zero xrefs**, which is exactly why they never appeared in any corpus grep. (OQ2's guessed location, `0x0056AE30–0x0056B830`, is a genuine Ghidra hole but is unrelated.)
>
> **Two completely different shield models ship side by side:**
> - **Splash** (this function): all six facings, each capped at `damage/6`, direction irrelevant.
> - **Weapons**: **one** facing, chosen by dominant axis, with a leak ramp — ≥60% charge absorbs 100%, below 60% it leaks up to 60% pass-through, and **below 10% the facing is not even ray-tested** and the shot goes straight to hull geometry.
>
> Full treatment in **[damage-vfx-rendering.md § 1.2](damage-vfx-rendering.md)**.

Because the trigger is a local lifetime expiry, **both host and client compute explosion damage independently.** No network message carries explosion HP.

### Script — `DamageableObject::AddDamage` (SWIG) → `ShipClass::AddDamage` (0x005B0060)

This is the function earlier passes called `CollisionDamageWrapper`, and it is the source of the two-systems confusion. It is the virtual at vtable slot `+0x154`, reachable from Python, and it does both things in sequence:

1. Applies HP: `ApplyDamageAtPoint` with the source node's **world** translation, the given radius, no attacker, hull-absorb enabled.
2. Spawns the cosmetic scorch volume for the same hit.

Its second parameter is the **radius** and its third is the **damage** — matching the geometry system's `(position, radius, strength)` convention. Because it passes `attacker = NULL`, kills caused by script-driven `AddDamage` get no attribution.

Python can also bypass all of this and hit a subsystem directly: `ShipClass.DamageSystem(sub, dmg, attacker, bDestroy)` and `ShipClass.DestroySystem(sub)` (0x005AF5F0, which is just `DamageSystem` with damage = max condition and force-destroy set).

### Self-destruct (opcode 0x13)

The self-destruct handler (0x006A01B0) is one line of meaning: if we are the host, look up the requesting player's ship and call `DestroySystem` on `ship+0x2C4`. Self-destruct is literally "destroy the hull subsystem" — and it kills the ship because the hull's property is flagged critical.

## Corrected HP call graph

```
COLLISION  (authoritative side only: IsHost || !GameLive)
  ShipClass::HostCollisionEffectHandler        0x005AFAD0
    dmg = (energy/mass)/contacts;  if dmg > 0.01: dmg = dmg*900 + 500
    per contact (world -> ship-local):
      Ship::ApplyDamageAtPoint(localPt, &dmg, 1.5, other, hull=1)   [dmg cascades]

WEAPON
  [weapon-hit resolver — see OQ2, not present in reference/decompiled]
    -> Ship::TakeWeaponDamage(pt, &dmg, descriptor, firer)          0x005AF630
         -> Ship::ApplyDamageAtPoint(pt, &dmg, desc.radius, firer, hullFlag)
    -> weapon-hit event 0x00800064
         -> ShipClass::WeaponHitHandler                             0x005AF010   [VISUAL ONLY]

EXPLOSION / AoE  (local, lifetime-driven — NOT network-driven)
  DamageableObject::Update                     0x00592C00   (LifeTime at +0x14C reaches 0)
    -> event 0x0080004F, mark expired
    -> ApplySplashDamage(1.0)                 0x00593C10
         falloff (1 - d/R)
         -> 6 shield facings absorb <= dmg/6 each                   [the ONLY shield drain]
         -> Ship::ApplyDamageAtPoint(worldPos, &dmg, R, self, hull=1)

SCRIPT
  DamageableObject.AddDamage(node, radius, damage) -> vtable+0x154 -> 0x005B0060
    -> Ship::ApplyDamageAtPoint(worldPos, &damage, radius, NULL, hull=1)   [HP]
    -> DoDamage_FromPosition(...)                                          [cosmetic]
  ShipClass.DamageSystem(sub, dmg, attacker, bDestroy)               0x005AF4A0   [HP, direct]
  ShipClass.DestroySystem(sub)                                       0x005AF5F0

SELF-DESTRUCT (opcode 0x13, host only)                              0x006A01B0
  -> DestroySystem(ship+0x2C4)   i.e. destroy the hull subsystem

=========================  CONVERGENCE  =========================
  Ship::ApplyDamageAtPoint                                          0x005AFD70
    collect subsystems by sphere test (0x005AECC0 / 0x005AEB90)
    hull (ship+0x2C4) ALWAYS appended; erased only if !bDamageHull && others hit
    for each: ShipClass::DamageSystem(sub, *dmg /* FULL, not a share */, attacker, 0)
                -> ShipSubsystem::SetCondition                      0x0056C470
                     *** subsystem+0x30 written here — the only gameplay HP write ***
                     -> event 0x0080006B (subsystem damaged)
                -> if destroyed && IsCritical: Ship::Destroyed      0x005AFEA0
                     -> event 0x0080004E (ship destroyed)
    *dmg = sum of per-subsystem overflows
```

## Conditions that disable HP damage

| Condition | Location | Effect |
|---|---|---|
| Target is local player ship and the PlayWindow invulnerability byte is set | `DamageSystem` | Damage returns 0. **Ignored once a live MP game is running.** |
| `Hurtable == 0` (`ship+0x2EA`) | `DamageSystem` | Damage returns 0. **ABSOLUTE — no MP bypass.** Blocks every path. |
| `Invincible` (`ship+0x2E9`) set and subsystem IsCritical | `DamageSystem` | Condition floored at 1% of max; destruction cancelled. |
| `subsystem+0x44` (invincible) | `DamageSystem` | Condition floored just above the disabled threshold. |
| `ship+0x2EC` (collision immune) | `HostCollisionEffectHandler` | Collision damage skipped entirely. |
| Not the authority (`!IsHost && GameLive`) | `HostCollisionEffectHandler` | Client never computes collision damage; it consumes replicated state. |
| Subsystem not targetable, or condition already 0 | sphere collector | Excluded from the candidate list (the hull is appended anyway). |
| Shield facings charged | `ApplySplashDamage` only | Each facing absorbs up to damage/6. Does **not** apply to collision or weapon paths at this layer. |

---

# Part 2 — The visible-damage-geometry system

> [!IMPORTANT]
> **This part is now a summary. The full system is documented in its own file: [damage-vfx-rendering.md](damage-vfx-rendering.md).**
>
> **And "scorch decals" is wrong.** A 2026-07-14 audit (live Ghidra, two agents converging independently, plus an adjudication pass) established that this system **carves triangles out of the hull mesh** via a voxel occupancy grid, **re-partitions the mesh into connected components**, and **spawns every severed component larger than nine elements as a free-floating physics debris object** with a random ejection impulse and proportional mass. It is a destructible-mesh system, not a decal system. NI 3.1 has no render-to-texture, so a dynamic decal atlas is not even buildable.
>
> It writes no HP and reads no condition — that much stands, and it is the only sense in which "cosmetic" is accurate. But it **does create real, colliding game objects**, so "purely cosmetic, ignore it" is too weak a statement for a server implementer. (In practice the whole carve chain is gated off in live MP — see that doc's Part 6, including the volume leak that gating causes.)
>
> The rest of this Part is retained as the *creation-side* summary; it remains correct.

Everything below is **non-HP**. It writes no HP and reads no condition.

The SWIG surface is what settles this: the class exposes `AddObjectDamageVolume`, `SetVisibleDamageRadiusModifier`, `SetVisibleDamageStrengthModifier`, `SetDamageGeometryEnabled` / `IsDamageGeometryEnabled`, `RemoveVisibleDamage`, `DamageRefresh`, `HasClonedModel`, `GetClonedModelCount`, `GetClonedModelRadius`, and `DisableGlowAlphaMaps` — all model-cloning and decal APIs, sitting alongside the HP-bearing `AddDamage`.

## DoDamage (0x00594020) — the volume factory

Signature: `__thiscall(ECX = object, float* directionLocal, float radius, float strength)`, callee-cleans 3 arguments.

**The last two arguments are radius and strength.** The pre-2026-07-13 doc had them as damage and radius. The proof is in what the function does with them: the second argument is divided by the target node's bounding radius before being handed to the volume constructor — a normalization that only makes sense for a length — while the third passes through untouched into the volume's strength field.

Gates (volume silently not created if either fails): the object's scene node (`+0x18`) and its damage-model reference (`+0x140`) must both be non-NULL.

The math, which the old doc omitted:

- The incoming direction is a unit vector in the **source** node's local frame. It is scaled by the source node's bounding radius and rotated into world space, giving a point on the source's bounding sphere.
- That world point is then rotated into the **target** node's local frame and normalized by the target's bounding radius, giving the volume centre in target-local, unit-normalized coordinates.
- The volume radius is likewise the incoming radius divided by the target's bounding radius.

Two matrix helpers are involved, not one: a local→world transform (0x00813A40) and its world→local transpose (0x00813AA0). Both operate on the 3×3 rotation block at node `+0x64`; positions come from node `+0x88`, bounding radius from node `+0x94`.

**Robustness note for a clean-room port:** if the allocator returns NULL, the function calls the walker with a NULL volume, which then dereferences it unguarded.

## ProcessDamage (0x00593E50) — the volume walker

Takes the freshly built volume and offers it to the object's damage-geometry handlers.

- If `ship+0x1B8` is not exactly 1.0f, the volume's radius is multiplied by it (and its squared radius and AABB rebuilt). This is `VisibleDamageRadiusModifier`.
- If `ship+0x1BC` is not exactly 1.0f, the volume's **strength** is multiplied by it. This is `VisibleDamageStrengthModifier`. The old doc called it a "falloff multiplier" and described it as scaling damage; it scales the scorch's strength.
- Both comparisons are exact bit-compares against the 1.0f pattern, so the multiply is skipped only on an exactly-1.0 value. A value of 0.0 produces a zero-radius / zero-strength volume, which is why "0.0 = immune" was observationally true and mechanically misdescribed.
- It then walks the handler array at `ship+0x128` (count at `ship+0x130`, unsigned) and dispatches each through 0x004B1FF0:
  - **Geometry path** (handler `+0x20`, gated on a byte at that object's `+0x18`): builds a world-space sphere from the volume and runs a geometry query.
  - **Chunk path** (handler `+0x1C`, gated on bytes at `+0x08` / `+0x09`): an AABB-vs-AABB overlap test against the chunk's bounds; on overlap it **enqueues** the volume into a per-chunk linked list (head/tail/count at the chunk's `+0x38` / `+0x3C` / `+0x34`) for deferred processing. It does not apply anything immediately.
  - Neither pointer is NULL-guarded.
- Finally it calls the refresh scheduler unconditionally.

> [!NOTE]
> **`ship+0x13C` SETTLED 2026-07-14.** It is a **refcounted dynamic array of `DamageVolume*`** — the ship's master list of every volume ever applied to it. Element array at **`+0x0C`** (the earlier guess of `+0x04` was wrong), count at `+0x14`, capacity `+0x10`, growBy `+0x1C`; constructed in `0x00590CB0`, appended by `0x00593EE0`, walked and released by `RemoveVisibleDamage`. It is also read by the mesh-clone path so that a cloned piece inherits the damage intersecting it. It is **not** a "hull damage receiver".
>
> Also note **`ship+0x140` and `ship+0x148` are different fields** and earlier passes conflated them: `+0x140` is the damage-frame model root ([OQ3](#open-questions), now closed), `+0x148` is the **cloned model** (`HasClonedModel` is literally `+0x148 != 0`), with its count at `+0x1E0`. Full field map in [damage-vfx-rendering.md § 2.6](damage-vfx-rendering.md).

## The refresh scheduler (0x00593F30)

Called unconditionally by the walker. Its internal gate is:

> **damage geometry is enabled** (the global set by `SetDamageGeometryEnabled`) **and we are not in a live multiplayer game.**

This is a straight correction of the old reading, which called the first global a "damage event enable flag" and the second `IsHost`. Per the `CLAUDE.md` flag correction, that byte is **GameLive**. So during a live MP game **neither host nor client** schedules a geometry refresh — visible damage geometry is a single-player / pre-game feature. That, not an authority split, is why the dedicated server never sees these callbacks.

The function also has a first block the old doc missed entirely: if a handler is already pending at `ship+0x1C4` and its stored mode tag differs from the incoming one, the old handler is released first. So the argument the walker passes is a **mode tag stored on the handler**, not a boolean "send event".

## The geometry volume (ctor 0x004BBDE0)

0x38 bytes allocated from the engine allocator.

| Offset | Field |
|---|---|
| `+0x00` | vtable (0x0088C6C4) |
| `+0x04` | refcount |
| `+0x08 .. +0x10` | centre (target-local, normalized) |
| `+0x14` | radius |
| `+0x18` | radius² (precomputed) |
| `+0x1C` | **strength** |
| `+0x20 .. +0x28` | AABB min |
| `+0x2C .. +0x34` | AABB max |

`+0x1C` was documented as `sourceRef`; it is the constructor's third float. The AABB is a cube — centre ± radius on all three axes — so the struct's meaningful content ends at `+0x34`.

## The four callers of DoDamage

The old doc's graph showed two or three. There are four:

| Caller | Address | Role |
|---|---|---|
| `DoDamage_FromPosition` | 0x00593650 | Single-point spawn. Gates only on the scene node. Direction is the delta between the two objects' world positions, rotated into **its own** local frame and normalized by **its own** bounding radius. Both other arguments pass straight through. |
| `DoDamage_CollisionContacts` | 0x005952D0 | Multi-contact collision scorch. See below. |
| *(script bridge)* | 0x005941B0 | Thin 5-argument wrapper `(x, y, z, radius, strength)` — the target of the Python `AddObjectDamageVolume` binding. **Absent from the old doc.** |
| *(weapon scorch)* | 0x005AF420 | Called by `WeaponHitHandler` for phaser (type 0) and torpedo (type 1) only. Passes **2× the event's radius** and **0.5× the event's strength**. The old doc read this as "doubles damage, halves radius" — the multipliers are on the other two fields. |

### DoDamage_CollisionContacts (0x005952D0) — corrected

```
raw   = (collisionEnergy / shipMass) / contactCount
scale = min(raw * 0.1 + 0.1, 0.5)          # computed ONCE, before the loop
for each contact point:
    DoDamage(contactPointLocal, radius = scale, strength = 6000.0)
```

The corrections against the old doc:

- **`scale` is the volume RADIUS, not a damage fraction.** Collision energy scales the *size* of the scorch mark.
- **6000.0f is the STRENGTH**, hard-coded and identical for every contact — it is not a "max damage" cap. (6000 HP per contact point would also be absurd on a ship whose hull is a few thousand points.)
- **`scale` is computed once, before the loop.** Every contact gets an identically-sized volume; there is no per-contact energy weighting.
- The divisions happen **before** the contact-count check, so a zero contact count divides by zero (producing inf/NaN) before the loop is skipped. There is no guard on zero mass either.
- Contact points come out of the collision result in **world space**.

> [!WARNING]
> **Constants corrected 2026-07-14.** The **values** are right — `0.1f`, `0.1f`, `0.5f` — but the symbols `DAT_00893F28`, `DAT_0088BF28`, `DAT_008887A8` **do not exist**. Zero occurrences anywhere in the corpus. Ghidra folds `.rdata` float loads into literals, so a named `DAT_` for a float constant is usually *not* recoverable from the decompile; these six addresses (three here, three in the collision formula) were invented by an earlier pass and stamped "byte-confirmed".
>
> **Cite the values, not the addresses.** The only real globals in this area are `DAT_008E5C1C` (DamageGeometryEnabled) and `DAT_008E5C18` (the infinite-lifetime sentinel).

---

# Part 3 — Network handlers

## Explosion (opcode 0x29, 0x006A0080) — applies no damage

This is the headline network correction. The handler reads an object ID, looks the object up, reads a CompressedVector4 position and **two CF16 floats**, builds a geometry volume, and calls the geometry walker. That is all it does.

**The two CF16 values are radius, then strength** — in that order. This is confirmed independently by the argument order at all three sites that construct the volume. Earlier docs (including `cf16-explosion-encoding.md`) had them as damage-then-radius.

So opcode 0x29 is a **visible-damage replication message**, not a damage message. The actual explosion HP is computed independently on each authoritative machine when the exploding object's lifetime expires (`ApplySplashDamage`, above). Any document claiming 0x29 "applies explosion damage to nearby ships" is wrong, and any clean-room server that applies HP on receipt of 0x29 will double-count.

## DestroyObject (opcode 0x14, 0x006A01E0)

Reads an object ID, looks the object up, and branches on **parent-vs-no-parent** (`obj+0x20`) — confirmed, and confirmed *not* to be a type check:

- **No parent:** resolve the owning container, tell it to hide/mark-dead the object, then invoke the object's scalar-deleting destructor.
- **Has parent:** delegate to the parent's removal slot, passing the object ID.

> [!IMPORTANT]
> **Re-corrected 2026-07-14 — the type filter IS real. This doc's own "correction" was the error.**
>
> A prior revision downgraded the `0x8003` type-filter claim to *"could not be reproduced… the literal `0` in the first argument position is the context argument, not a class tag."* The `0` **is** the context/mode argument — that part was right — but the filter exists independently, on **both** paths of `0x00434E00`:
>
> - argument path → forwards to the typed lookup with `0x8003` explicitly
> - fallthrough path → hash-lookup, then rejects the result unless it passes `IsA(0x8003)`
>
> The original claim is **restored as confirmed**. This is a useful cautionary case: "I couldn't reproduce it" was recorded as "it isn't true", and a correct fact was demoted for six weeks.

---

# Dedicated-server implications

1. **Do not implement the geometry system.** It is disabled during live MP by its own internal gate, and it never touches HP. If your server is spending cycles on `DoDamage`/`ProcessDamage`, it is spending them on scorch marks nobody computes.
2. **Do not apply HP damage on opcode 0x29.** It carries a cosmetic volume. Explosion HP is computed locally on each authoritative machine from the exploding object's lifetime expiry.
3. **Hull HP is a subsystem condition.** Your ship-creation path must produce a HullClass instance at `ship+0x2C4` with a property carrying MaxCondition and IsCritical — otherwise the ship has no hull to damage and nothing to die from. See [hull-subsystem.md](hull-subsystem.md).
4. **`ship+0x284` must be populated** — the sphere collector walks it. And the hull must be reachable from `ship+0x2C4`, since `ApplyDamageAtPoint` appends it by direct slot lookup, not by list walk.
5. **`ship+0xD8` (mass) must be non-zero** — the collision formula divides by it with no guard.
6. **`Hurtable` (`ship+0x2EA`) must be 1 on every ship the server simulates — this is a hard requirement.** ⚠️ **The prior revision had this exactly backwards.** It claimed the flag "is bypassed in live MP, so a server that leaves it zero will still take damage." The truth is the opposite: `DamageSystem` checks `Hurtable` with **no bypass whatsoever**, so a ship with `Hurtable == 0` absorbs **zero damage through every path** — collision, weapon, and splash alike. A server that fails to set it will look like it is running fine and silently apply no damage at all. If damage mysteriously does nothing, **check this flag first.**
7. **The collision path is authority-gated correctly** (host in a live game, or single-player). Our server currently accepts client-sent `CollisionEffect` (0x15) without recomputing — that is the known authority inversion in `CLAUDE.md`'s Known Issues, and this handler is the function the server should be running instead.
8. **`ship+0x1B8` / `ship+0x1BC` do not need to be 1.0 for damage to work.** The old doc warned that leaving them at 0.0 made a ship "effectively invulnerable"; they only affect scorch geometry. This warning is withdrawn.

---

# Open questions

- **OQ1 — Coordinate-space mismatch (likely a shipped bug).** `ShipClass::AddDamage` and `ApplySplashDamage` pass **world-space** hit points into `ApplyDamageAtPoint`, whose sphere collector compares them against subsystem positions stored in **ship-local model space** (confirmed via the subsystem's `GetWorldPosition` accessor, which transforms `+0x78` through the parent ship's node). In practice this means those two paths almost never satisfy any subsystem's sphere test, and therefore only ever damage the always-appended hull. Only the collision path converts to local space correctly. Whether this is a bug or accepted behaviour ("explosions hit the hull; they don't cherry-pick subsystems"), OpenBC needs an explicit decision — it is directly visible in gameplay as "explosions never knock out a specific subsystem".
- **OQ2 — ✅ CLOSED 2026-07-14.** The weapon-vs-shield absorb routine is **`ShipClass::ApplyWeaponHit` (`0x005AED90`)** and the `bHitHull` resolver is its sibling **`ShipClass::TestHit` (`0x005AE730`)** — consecutive vtable slots, overridden in place by `ShipClass` (base `0x00893EC8/0xECC`, override `0x00894480/0x484`). Both are `.rdata`-vtable-only bodies Ghidra never objectified, which is why they were absent from the corpus and from every xref search. The guessed location (`0x0056AE30–0x0056B830`) was wrong. **Recovered by raw PE disassembly.** See [damage-vfx-rendering.md § 1.1–1.2](damage-vfx-rendering.md).
  > **Methodological lesson, and it is the same one this doc already learned once with the `0x8003` type filter:** "it isn't in the corpus" was recorded as "it doesn't exist." An MCP/grep miss on this binary is *never* evidence of absence — it is usually evidence of the `.rdata` vtable blind spot.
- **OQ3 — ✅ CLOSED 2026-07-14.** `ship+0x140` is written at **`0x00591AEA`**, inside `RemoveVisibleDamage` (`0x005918F0`), which rebuilds the damage model (`0x00451AC0`), attaches it via vtable `+0xC0`, and publishes it there. It is an **NiAVObject** — the damage-frame model root — and is non-NULL **only if the model has a damage template**. Every previous offset-grep missed it because Ghidra renders the write as `param_1[0x50]`, not `+ 0x140`.

---

# Companions

- [hull-subsystem.md](hull-subsystem.md) — the hull *is* a subsystem; where its condition lives
- [shield-system.md](shield-system.md) — the six facings; see OQ2 for what remains unverified
- [repair-system.md](repair-system.md) — repair writes condition through the same `SetCondition`
- [docs/protocol/collision-effect-protocol.md](../protocol/collision-effect-protocol.md) — opcode 0x15 wire format
- [docs/protocol/cf16-explosion-encoding.md](../protocol/cf16-explosion-encoding.md) — **needs correction**: the two CF16 values are radius-then-strength, and the message is cosmetic
- [docs/networking/ship-death-lifecycle.md](../networking/ship-death-lifecycle.md) — death and respawn
- [docs/gameplay/collision-shield-interaction.md](collision-shield-interaction.md) — **needs correction**: collision does not drain shield facings
- [docs/gameplay/collision-detection-system.md](collision-detection-system.md) — the physics tick that produces contacts
