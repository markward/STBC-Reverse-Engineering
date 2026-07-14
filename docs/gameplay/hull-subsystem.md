> [docs](../README.md) / [gameplay](README.md) / hull-subsystem.md

---
title: HullClass (ship+0x2C4) — RE Analysis
type: reference + explanation
audience: re-engineer
validated: 2026-07-13
methodology: FUNCTION_DOC_WORKFLOW_V5 (re-audited against reference/decompiled + shipped hardpoint scripts)
binary:
  name: stbc.exe
  size: 6182400
  base: 0x00400000
status: partial
evidence:
  - claim: "HullClass is a GENERIC damageable-section type, not a hull-only type. HullProperty (0x8138) is used across the shipped hardpoints for Hull, Bridge, Asteroid, Docking Rings, Transmitters, Receivers, Science Module and Cargo Hold. 'The hull' is simply the instance whose property has IsPrimary = 1."
    address: 0x005B3FB0
    function: Ship__SetupProperties
    confidence: high
    note: "MAJOR CORRECTION 2026-07-13. Verified across reference/scripts/ships/Hardpoints/*.py — HullProperty_Create appears ~40x for 'Hull' and dozens more times for other sections. The prior doc's framing ('a typed handle for THE hull, no Hull-specific logic') inverted the relationship."
  - claim: "The write of the new instance into ship+0x2C4 is CONDITIONAL on property+0x26 (IsPrimary) == 1. Every 0x8138 property produces a HullClass instance and joins the subsystem lists; only the primary one claims the named slot."
    address: 0x005B3FB0
    function: Ship__SetupProperties
    confidence: high
    note: "SWIG: SubsystemProperty_IsPrimary (0x0063A7A0) / SetPrimary (0x0063AAF0) read/write property+0x26. akira.py sets SetPrimary(1) on Hull and SetPrimary(0) on Bridge."
  - claim: "Class ID 0x8027, vtable 0x00892C98, instance size 0x88, created by Ship__SetupProperties case 0x8138 via ctor 0x00560470"
    address: 0x00560470
    function: HullClass_Ctor
    confidence: high
    note: "Corroborated independently by swig_new_HullClass (0x006177C0), which allocates 0x88 and calls the same ctor. Class 0x8027 is registered in the class factory table alongside 0x801B (ShipSubsystem) and 0x8028 (Shields)."
  - claim: "The 'HullClass' / '_p_HullClass' / 'HullClassPtr' strings are SWIG TYPE-DESCRIPTOR strings reached through the SWIG type tag, NOT vtable slots 9/10/11"
    address: 0x00892C98
    function: null
    confidence: high
    note: "CORRECTION of the evidence chain (the identity conclusion survives). ShipSubsystem has no GetClassName trio in its SWIG surface. The prior doc's 'definitive proof via vtable slots 9/10/11' described a mechanism that does not exist."
  - claim: "IsA chain: 0x8027 -> 0x801B (ShipSubsystem) -> 0x102 (TGEventHandlerObject). DamageableObject is NOT an ancestor."
    address: 0x00560440
    function: HullClass_Cast
    confidence: high
    note: "CORRECTION. 0x102 is TGEventHandlerObject, not DamageableObject. DamageableObject is 0x8007 and sits in the SHIP's hierarchy (DamageableObject -> PhysicsObjectClass -> ObjectClass -> BaseObjectClass), which is disjoint from the subsystem hierarchy. SWIG ancestor comment on every HullClass wrapper: ShipSubsystem -> TGEventHandlerObject -> TGTemplatedAttrObject -> TGAttrObject -> TGObject. reference/scripts/App.py declares class HullClass(ShipSubsystem)."
  - claim: "Ctor 0x00560470 calls the ShipSubsystem base ctor (0x0056B970) and assigns the vtable. No field init of its own."
    address: 0x00560470
    function: HullClass_Ctor
    confidence: high
  - claim: "The ShipSubsystem base ctor self-registers the subsystem with the network object registry when a live MP game is running (gate: GameLive && arg==0 && !suppressFlag). Ship__SetupProperties passes 0."
    address: 0x0056B970
    function: ShipSubsystem_BaseCtor
    confidence: high
    note: "OMISSION in the prior doc. Server-relevant: in a live MP game every subsystem constructed obtains a network registration at construction time."
  - claim: "maxCondition is NOT an instance field. It lives on the property at property+0x20 and is read via GetMaxCondition (0x0056C310), which defaults to 1.0 when no property is bound."
    address: 0x0056C310
    function: ShipSubsystem__GetMaxCondition
    confidence: high
    note: "MAJOR CORRECTION. The prior doc's field table put maxCondition at instance+0x34. instance+0x34 is the condition PERCENTAGE (swig_ShipSubsystem_GetConditionPercentage, 0x0060D070). The hardpoint scripts set max condition on the property (e.g. akira.py Hull.SetMaxCondition(9000.0))."
  - claim: "Wire format is 1 byte: condition_byte = ftol(instance+0x30 / property+0x20 * 255.0)"
    address: 0x0056D320
    function: ShipSubsystem__WriteState
    confidence: high
    note: "CORRECTION of the denominator. Confirmed by the inverse in ReadState: instance+0x30 = byte * (1/255) * GetMaxCondition(). The prior doc's formula (condition / instance+0x34) would evaluate to maxCondition * 255."
  - claim: "The child-recursion loop is skipped because numChildSubsystems (instance+0x1C) is 0 — NOT because of a 0xFFFF sentinel"
    address: 0x0056D320
    function: ShipSubsystem__WriteState
    confidence: high
    note: "CORRECTION. The 0xFFFF values in the ctor sit at +0x28/+0x2A/+0x2C and are an int16[3] damage-grid cell index (-1 = unassigned), unrelated to child counts."
  - claim: "ShipSubsystem::WriteState is vtable slot +0x70; ReadState is +0x6C; ReadStateWithTime is +0x74; Update is +0x64"
    address: 0x0056D320
    function: ShipSubsystem__WriteState
    confidence: high
    note: "WriteState recurses into children through their own +0x70, which is self-proving. Update at +0x64 confirmed via swig_ShipSubsystem_Update (0x0060E230). Whether Hull overrides any of these is unverifiable from the corpus (no vtable dumps) but is consistent with the minimal ctor."
  - claim: "instance+0x30 is AUTHORITATIVE hull HP. There is NO mirror of ship+0x14C. The prior doc's OQ-1 (the 'sync mechanism') was chasing a relationship that does not exist."
    address: 0x0056C470
    function: ShipSubsystem__SetCondition
    confidence: high
    note: "MAJOR CORRECTION. ship+0x14C is LifeTime (SWIG SetLifeTime 0x00608F90). SetCondition READS it only as an event gate — suppressing the damage event on an already-exploding ship. That single read is the likely origin of the mirror hypothesis. No write to *(*(ship+0x2C4)+0x30) exists outside SetCondition and ReadState."
  - claim: "Hull DOES have a live per-tick Update (inherited, vtable +0x64 -> 0x0056BC60), driven off the ship+0x29C update list at ~0.33s intervals with a randomized per-subsystem phase"
    address: 0x0056BC60
    function: ShipSubsystem__Update
    confidence: high
    note: "MAJOR CORRECTION. The prior doc claimed 'NO dedicated per-tick Update method' and 'never starts a timer'. Update recomputes the condition ratio and combined percentage, notifies both watchers, and does IsDisabled edge-detection, firing event 0x00800072 (disabled) / 0x00800073 (re-enabled). The tick driver is the subsystem update loop at 0x005B0900; instance+0x48 is the time accumulator, seeded with a random phase."
  - claim: "Hull participates in repair through the normal path: ShipSubsystem::Repair (0x0056BD90) adds points / RepairComplexity (property+0x3C) and writes via SetCondition"
    address: 0x0056BD90
    function: ShipSubsystem__Repair
    confidence: high
    note: "akira.py sets Hull.SetRepairComplexity(3.0)."
  - claim: "Ship::AddSubsystem (0x005B3E50) links every subsystem into ship+0x280/0x284/0x288 (count/head/tail — the network round-robin list) AND, unless it is a weapon class, into ship+0x298/0x29C/0x2A0 (the per-tick Update list). Hull is in both."
    address: 0x005B3E50
    function: Ship__AddSubsystem
    confidence: high
    note: "OMISSION in the prior doc, which knew only about the 0x284 list. The named slot at 0x2C4 is IN ADDITION TO list membership, not instead of it."
  - claim: "IsCritical is a data flag on the property (property+0x24), not a hull special case. Ship death fires when ANY critical subsystem's condition reaches zero. The Akira also marks its Bridge critical."
    address: 0x005AF4A0
    function: ShipClass__DamageSystem
    confidence: high
    note: "CORRECTION of framing. 'Hull destroyed => ship dies' is a consequence of the hardpoint script setting SetCritical(1) on the hull, not of any code path that knows about hulls."
  - claim: "CT_HULL_PROPERTY (0x8138) field set: MaxCondition +0x20, IsCritical +0x24, IsTargetable +0x25, IsPrimary +0x26, Position +0x28..+0x30, RepairComplexity +0x3C, DisabledPercentage +0x40, Radius +0x44"
    address: 0x0063A630
    function: SWIG SubsystemProperty block
    confidence: high
    note: "All SWIG-verified and all script-settable. CORRECTION: the prior doc's 'fHullFactor / fHullSelectedChooseAlternate / HullProperty floats' do not exist."
  - claim: "ReadState writes instance+0x30 DIRECTLY, bypassing SetCondition — so on a receiving client the cached ratio at +0x34 is stale and the damage event never fires from the wire. Both are refreshed on the next Update tick."
    address: 0x0056D2B0
    function: ShipSubsystem__ReadState
    confidence: high
    note: "OMISSION. Materially affects any clean-room client that expects wire-driven condition changes to raise damage events."
companions:
  - docs/gameplay/damage-system.md
  - docs/gameplay/repair-system.md
  - docs/gameplay/shield-system.md
  - docs/protocol/subsystem-integrity-hash.md
  - docs/protocol/stateupdate-subsystem-wire-format.md
  - docs/engine/rtti-class-catalog.md
supersedes: []
---

> [!WARNING]
> **Rewritten 2026-07-13 after a re-audit against `reference/decompiled/` and the shipped hardpoint scripts.** The previous version got the identity right (class 0x8027 at `ship+0x2C4`) and almost everything structural wrong. Specifically: the instance field table was wrong in most rows; the wire formula's denominator was wrong; the "hull HP mirrors `ship+0x14C`" premise was false (`ship+0x14C` is LifeTime, and there is no mirror); the "no per-tick Update" claim was false (Hull inherits a live one and is ticked ~3×/second); and the class is **not** hull-specific at all.

# HullClass (ship+0x2C4) — Reverse Engineering Analysis

## What this class actually is

`HullClass` (instance class `0x8027`, built from `HullProperty` / `CT_HULL_PROPERTY` `0x8138`) is the engine's **generic plain-damageable-section** subsystem. It is what you instantiate when you want a chunk of ship that has hit points, can be shot, can be repaired, and has no behaviour of its own.

Across the shipped hardpoint scripts, `HullProperty_Create` is used for the **Hull** (~40 ships), and also for **Bridge**, **Asteroid**, **Docking Ring 1/2/3**, **Transmitter**, **Receiver**, **Science Module**, and **Cargo Hold**. Every one of those becomes a `HullClass` instance in the ship's subsystem lists.

"The hull" is simply the instance whose property carries **`IsPrimary = 1`**. That flag is what causes `Ship::SetupProperties` to write the pointer into the named slot at `ship+0x2C4`; the non-primary `HullClass` instances get created and linked into the lists exactly the same way, they just do not claim the slot.

This reframing matters for OpenBC: you are not implementing "the hull", you are implementing a damageable-section type and then designating one instance as primary.

## Identity

| Attribute | Value | How it is known |
|---|---|---|
| Instance class ID | `0x8027` | Downcast helper at 0x00560440 tests `IsA(0x8027)`; the ID is registered in the class factory table alongside ShipSubsystem (0x801B) and Shields (0x8028). |
| Property class ID | `0x8138` (`CT_HULL_PROPERTY`) | `Ship::SetupProperties` case value. |
| vtable | `0x00892C98` | Assigned by the ctor. |
| Ctor | `0x00560470` | Also reached by `swig_new_HullClass` (0x006177C0), which allocates the same 0x88 bytes. |
| Instance size | `0x88` (136 bytes) | Allocation size in both construction paths. |
| Ship slot | `ship+0x2C4` | `swig_ShipClass_GetHull` (0x00609F70) returns this field with the HullClass SWIG type tag. |
| Script name | `HullClass(ShipSubsystem)` | `reference/scripts/App.py`. |

**On the evidence chain:** the previous doc claimed the identity was proved by vtable slots 9/10/11 returning the strings `"HullClass"` / `"_p_HullClass"` / `"HullClassPtr"`. That mechanism does not exist — `ShipSubsystem` has no `GetClassName` trio in its SWIG surface. Those strings are SWIG **type-descriptor** strings, reached through the module's type-tag table. The conclusion (0x8027 = HullClass at `ship+0x2C4`) is correct and independently confirmed from the consumer side by `GetHull`; only the stated proof was wrong.

**Inheritance:** `0x8027 → 0x801B (ShipSubsystem) → 0x102 (TGEventHandlerObject) → TGTemplatedAttrObject → TGAttrObject → TGObject`. The previous doc labelled `0x102` as `DamageableObject`. It is not. `DamageableObject` is `0x8007` and lives in the **ship's** hierarchy (`DamageableObject → PhysicsObjectClass → ObjectClass → BaseObjectClass`), which is disjoint from the subsystem hierarchy. That mislabel is precisely what produced the bogus "hull mirrors DamageableObject HP" theory in the old doc.

## Construction

`Ship::SetupProperties` (0x005B3FB0), case `0x8138`:

1. Allocate 0x88 bytes and run the ctor (0x00560470). The ctor calls the `ShipSubsystem` base ctor (0x0056B970) and assigns the vtable — that is its entire body. No field initialization of its own, no state machine, no power mode. That minimality is genuinely diagnostic: a `PoweredSubsystem` ctor would zero power fields and set a power mode.
2. Bind the property (virtual slot `+0x60`, SetProperty).
3. **Only if the property's `IsPrimary` byte (`property+0x26`) is set**, write the instance pointer into `ship+0x2C4`.
4. `Ship::AddSubsystem` (0x005B3E50) links it into the ship's lists (below).

**A side effect the old doc missed entirely:** the `ShipSubsystem` base ctor **self-registers the subsystem with the network object registry** when a live multiplayer game is running (its gate combines GameLive, a caller-supplied suppression argument that `SetupProperties` passes as 0, and a global suppression flag). Every subsystem constructed during a live MP game therefore obtains a network registration at construction time. This is directly relevant to our `DeferredInitObject` path.

## List membership

`Ship::AddSubsystem` puts every constructed subsystem into **two** lists:

| List | Fields | Contents |
|---|---|---|
| Network round-robin | `ship+0x280` / `+0x284` / `+0x288` (count / head / tail) | **All** subsystems. This is the list the StateUpdate flag-0x20 sequencer walks. |
| Per-tick Update | `ship+0x298` / `+0x29C` / `+0x2A0` | All subsystems **except** the weapon classes (which are excluded by an IsA test against eight weapon class IDs). |

Hull (class 0x8027) is in **both**. The named slot at `ship+0x2C4` is *in addition to* list membership, not a substitute for it — the previous doc only knew about the `0x284` list, which is why it concluded Hull was a passive rider with no tick.

## Instance field layout (0x88 bytes)

Hull adds **zero fields** beyond the `ShipSubsystem` base — that part of the old doc was right. The layout below is taken from the base ctor (0x0056B970) cross-checked against the SWIG accessors. **The old doc's table was wrong in most rows and should not be used.**

| Offset | Field | Ctor init |
|---|---|---|
| `+0x00` | vtable (`0x00892C98` for Hull) | |
| `+0x14` | *(unidentified u32)* | 0 |
| `+0x18` | **propertyPtr** | 0 |
| `+0x1C` | **numChildSubsystems** (int) | 0 |
| `+0x20` | child array | 0 |
| `+0x24` | **parentSubsystem** | 0 |
| `+0x28`/`+0x2A`/`+0x2C` | **damage-grid cell index**, `int16[3]`, `-1` = unassigned | `0xFFFF` × 3 |
| **`+0x30`** | **currentCondition — the HP** | 1.0 |
| **`+0x34`** | **conditionPercentage** (cached ratio, *not* max) | 1.0 |
| `+0x38` | combinedConditionPercentage | 1.0 |
| `+0x3C` | lastUpdateLength (float) | 1e-3 |
| `+0x40` | **parentShip** | 0 |
| `+0x44` | bInvincible | 0 |
| `+0x45` | bWasDisabled (edge-detect latch) | 0 |
| `+0x48` | **update-time accumulator**, seeded with a random phase (`rand()/32767 × 0.33`) | |
| `+0x4C .. +0x57` | condition watcher (embedded; points at `+0x34`) | |
| `+0x58 .. +0x63` | combined-percentage watcher (points at `+0x38`) | |
| `+0x64 .. +0x74` | five attribute-callback handles | sentinel |
| `+0x78 .. +0x80` | **damagePoint** vec3 — **ship-local model space** | (0,0,0) |
| `+0x84` | lastReadStateTime | 0 |
| `+0x88` | *(end of instance)* | |

Three traps in the old table worth calling out:

- **`+0x34` is not maxCondition.** It is the condition *percentage*, recomputed on every write. Max condition is not an instance field at all — it lives on the **property** at `property+0x20`, read through `GetMaxCondition` (0x0056C310), which returns 1.0 when no property is bound. Hardpoint scripts set it there (the Akira's hull is 9000).
- **The `0xFFFF` values are not child capacities.** They are an `int16[3]` damage-grid cell index initialized to −1.
- **`+0x48` is a scheduler phase seed, not a random number.** It staggers each subsystem's update across the 0.33 s tick so they do not all fire on the same frame. The old doc's "randPhase = rand() × 0x00892FC0" read two Ghidra float-literal *addresses* as *values*; the real constants are 0.33 and 1/32767.

## Where hull HP lives, and the mirror that isn't

**`instance+0x30` is the authoritative hull HP.** Full stop. There is no mirror.

The old doc asserted that `instance+0x30` mirrored `ship+0x14C` and raised an open question about the sync mechanism. Both the assertion and the question were artefacts of the `0x102 = DamageableObject` mislabel:

- **`ship+0x14C` is LifeTime**, not HP (SWIG `SetLifeTime` / `GetLifeTime`). `DamageableObject::Update` counts it down and detonates the object when it reaches zero.
- `SetCondition` **reads** `ship+0x14C` exactly once, as an event gate: it raises the subsystem-damaged event only when the parent ship is not already mid-explosion. That single read is almost certainly what the "mirror" was inferred from.
- No write to the hull instance's condition exists anywhere outside `SetCondition` and the network `ReadState`.

**Delete OQ-1 from your mental model.** For OpenBC: hull HP is one field on one subsystem instance, written by one function.

### Writers of `instance+0x30`

| Writer | Address | Notes |
|---|---|---|
| `ShipSubsystem::SetCondition` | 0x0056C470 | All gameplay paths — damage, repair, script. Clamps to `GetMaxCondition()`, recomputes `+0x34`, notifies the watcher, raises event `0x0080006B` when below max. |
| `ShipSubsystem::ReadState` / `ReadStateWithTime` | 0x0056D2B0 / 0x0056D390 | Receiving client only. **Writes `+0x30` directly, bypassing `SetCondition`.** |

That `ReadState` bypass is a real behavioural quirk and the old doc missed it: on a receiving client, a wire-driven condition change leaves the cached ratio at `+0x34` **stale** and raises **no** damage event. Both are only refreshed on the subsystem's next `Update` tick (up to a third of a second later). Any clean-room client that hangs UI or audio off the damage event will silently miss all network-driven damage.

## Wire format (StateUpdate flag 0x20)

Hull emits through the inherited `ShipSubsystem::WriteState` (vtable `+0x70`, implementation 0x0056D320). The payload is **exactly one byte**:

```
condition_byte = ftol( instance+0x30 / property+0x20 * 255.0 )
                 i.e.  currentCondition / maxCondition, scaled to 0..255
```

The denominator is the **property's** max condition — not `instance+0x34`, as the old doc had it. (Its formula, `condition / instance+0x34`, expands to `maxCondition × 255`, which is not a byte.) The inverse in `ReadState` settles it: the receiver reconstructs condition as `byte × (1/255) × GetMaxCondition()`.

Why the payload is one byte:

- The **child-recursion loop runs zero iterations because `numChildSubsystems` (`instance+0x1C`) is 0** — not because of a `0xFFFF` sentinel, which the old doc misattributed from the damage-grid field.
- Hull is not a `PoweredSubsystem`, so there is no power-data bit and no power-percentage byte trailing it.
- The end marker the old doc mentioned is a call on the **stream** object, not on the subsystem — it emits nothing on Hull's behalf.

**Precision:** one byte over max condition. On the Akira's 9000-point hull, the smallest change a client can observe is ~35 points. Both ends use the same encoding, so there is no host/client divergence — just quantization.

## Update behaviour

The old doc stated Hull "has NO dedicated per-tick Update method… never schedules its own events, never starts a timer." **Hull has no *override*, but it inherits a live one and is ticked.**

`ShipSubsystem::Update` (vtable slot `+0x64`, implementation 0x0056BC60) does real work every tick:

1. Recomputes the condition ratio at `+0x34` from condition ÷ max.
2. Stores the elapsed time at `+0x3C`.
3. Notifies the condition watcher and recomputes the combined percentage at `+0x38`, notifying its watcher too.
4. Edge-detects the disabled state against the latch at `+0x45` and fires event **`0x00800072`** (subsystem disabled) or **`0x00800073`** (re-enabled), carrying the combined percentage.

"Disabled" means the condition ratio has fallen below the property's `DisabledPercentage` (`property+0x40`). **The Akira's hull sets this to 0.75** — so a hull below 75% raises the disabled event. That is shipped, hull-relevant behaviour that the old doc's "no Update" claim denied outright.

The tick driver is the ship's subsystem update loop (0x005B0900). It walks the `ship+0x29C` list, accumulates elapsed time into each subsystem's `+0x48`, and invokes `Update` once the accumulator passes **0.33 seconds** — so Hull ticks roughly three times a second, with a randomized starting phase. (Two named slots, `ship+0x2D0` and `ship+0x2DC`, are special-cased to update every frame; Hull is not one of them.)

## Repair

Hull repairs like any other subsystem. `ShipSubsystem::Repair` (0x0056BD90) adds `points / RepairComplexity` to the current condition and writes it through `SetCondition`. `RepairComplexity` lives on the property at `+0x3C`; the Akira's hull sets it to 3.0, so hull repair costs three times the crew-time of a complexity-1.0 system. See [repair-system.md](repair-system.md).

## Death

Hull destruction kills the ship — but **not because any code knows about hulls**. `ShipClass::DamageSystem` (0x005AF4A0) calls the ship's `Destroyed` routine whenever *any* subsystem's condition reaches zero **and** that subsystem's property has `IsCritical` (`property+0x24`) set. The hardpoint scripts set `SetCritical(1)` on the hull. They also set it on other systems — the Akira's Bridge is critical too, with 8000 points.

So "hull → death" is a **data flag**, not a special case. And self-destruct (opcode 0x13) exploits exactly this: the handler simply calls `DestroySystem(ship+0x2C4)`.

## CT_HULL_PROPERTY field set

All SWIG-verified and all settable from the hardpoint script. The old doc's `fHullFactor` / `fHullSelectedChooseAlternate` fields **do not exist**.

| Offset | Field | Akira's Hull |
|---|---|---|
| `+0x20` | MaxCondition | 9000.0 |
| `+0x24` | IsCritical | 1 |
| `+0x25` | IsTargetable | 1 |
| `+0x26` | **IsPrimary** — claims the `ship+0x2C4` slot | 1 |
| `+0x28 .. +0x30` | Position (ship-local) | |
| `+0x3C` | RepairComplexity | 3.0 |
| `+0x40` | DisabledPercentage | 0.75 |
| `+0x44` | Radius | |

## OpenBC implications

- **Implement `HullClass` as a generic damageable section**, then designate one instance primary. Bridges, docking rings and cargo holds all reuse it.
- **Hull HP is a subsystem condition (`instance+0x30`), clamped against the property's max.** There is no ship-level hull field to keep in sync. Do not build a mirror.
- **The hull must be in the `ship+0x284` list** (for the StateUpdate round-robin) **and reachable from `ship+0x2C4`** (because the damage collector appends it by direct slot lookup, not by walking the list). See [damage-system.md](damage-system.md).
- **Tick it.** Hull needs the inherited `Update` at ~0.33 s intervals, or the disabled/re-enabled events never fire and the cached ratio never refreshes after a wire update.
- **Replicate the `ReadState` bypass carefully.** Stock clients do not raise a damage event on wire-driven condition change. If your client raises one, you will get damage effects that stock never played; if your server assumes the client raised one, you have a desync.
- **Death is `IsCritical`, not "hull".** Wire the destruction check to the flag, not to the slot.
- **Integrity hash for slot 1 is dead in multiplayer** (per [subsystem-integrity-hash.md](../protocol/subsystem-integrity-hash.md)) — modded hull stats do not trigger the anti-cheat kick path.

## Related documents

- [damage-system.md](damage-system.md) — the HP pipeline that writes `instance+0x30`; also **rewritten 2026-07-13**
- [repair-system.md](repair-system.md) — `Repair` → `SetCondition`, and the RepairComplexity divisor
- [shield-system.md](shield-system.md) — the sibling named slot at `ship+0x2C0`
- [docs/protocol/stateupdate-subsystem-wire-format.md](../protocol/stateupdate-subsystem-wire-format.md) — the round-robin encoder; **its condition-byte formula needs the same denominator correction**
- [docs/protocol/subsystem-integrity-hash.md](../protocol/subsystem-integrity-hash.md) — slot 1 hashing; dead in MP
- [docs/engine/rtti-class-catalog.md](../engine/rtti-class-catalog.md) — class ID namespaces (0x8027 instance vs 0x8138 property)
