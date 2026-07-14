> [docs](../README.md) / [gameplay](README.md) / ship-navigation.md

---
title: Ship Navigation, Movement & In-System Warp
type: reference + explanation
audience: re-engineer
validated: 2026-07-14
methodology: corpus re-audit against reference/decompiled + SWIG name oracle
binary:
  name: stbc.exe
  build: Retail CD v1.1
  base: 0x00400000
  note: >
    Size deliberately omitted — see docs/engine/binary-variants.md. Five stbc.exe builds exist
    (demo 1.0, retail CD 1.0, retail CD 1.1, retail CD 1.1 cracked, GOG digital). This project
    targets Retail CD v1.1. The two sizes propagated through v5 frontmatter (6182400 / 6394712)
    were never measured against a binary in this checkout and at most one can be correct; the only
    exe on disk is the demo (6,168,647). Cite the build by name, not by size.
status: re-audited — supersedes the 2026-05-28 v5 pass
evidence:
  # ---------------------------------------------------------------------------
  # NAME ORACLE. Every "real name" below is taken from the SWIG export table
  # (reference/decompiled/07_audio_input.c) or the Python bindings
  # (reference/scripts/App.py). These are shipped names, not inferences.
  # The 2026-05-28 pass invented names and then reasoned from them; that is the
  # root cause of nearly every error corrected in this revision.
  # ---------------------------------------------------------------------------

  # ---- Targeting (see targeting-system.md for the authoritative treatment) ----
  - claim: "0x005ae210 = ShipClass::SetTarget(ObjectClass*, ShipSubsystem*) — the hub. Two params, not one."
    address: 0x005ae210
    function: ShipClass__SetTarget
    confidence: high
  - claim: "0x005ae2c0 = ShipClass::SetTargetSubsystem — an active setter, NOT a passive 'OnTargetChanged' hook"
    address: 0x005ae2c0
    function: ShipClass__SetTargetSubsystem
    confidence: high
    note: "C6. SWIG: swig_ShipClass_SetTargetSubsystem @0x0060bb40. Carries a shipped bug — see §1.3."
  - claim: "0x005ae430 = ShipClass::UseTargetOffsetTG(BOOL, TGPoint3*) — an aim-offset setter, NOT 'UpdateWeaponTargets'"
    address: 0x005ae430
    function: ShipClass__UseTargetOffsetTG
    confidence: high
    note: "C6. SWIG: swig_ShipClass_UseTargetOffsetTG @0x0060bd10. The weapon-list walk is a side effect."
  - claim: "0x005ae650 = ShipClass::GetTargetOffsetTG — auto-compute path copies the TARGETED SUBSYSTEM'S DAMAGE POINT, not a bounding box"
    address: 0x005ae650
    function: ShipClass__GetTargetOffsetTG
    confidence: high
    note: "C7. The prior 'auto-computes from target bounding box' claim was fabricated; no bounding-box math exists in the body."
  - claim: "0x005ae630 = ShipClass::GetTargetSubsystem — flat hash lookup in the global object registry; no Set scoping, no type check"
    address: 0x005ae630
    function: ShipClass__GetTargetSubsystem
    confidence: high
    note: "C8. The prior 'resolves via ForwardEvent' claim was fabricated."
  - claim: "0x005ae6d0 = ShipClass::GetNextTarget — cycles the Set's FULL SORTED OBJECT ARRAY, filtered by vtable+0xCC CanTargetObject; commits via SetTarget and returns None"
    address: 0x005ae6d0
    function: ShipClass__GetNextTarget
    confidence: high
    note: "C9. There is no 'sorted target list'. The CanTargetObject filter was omitted entirely from the prior pass."
  - claim: "0x005b0bb0 = ShipClass::StopFiringWeapons — walks +0x284, IsA(0x801D), calls vtable+0x90"
    address: 0x005b0bb0
    function: ShipClass__StopFiringWeapons
    confidence: high
    note: "SWIG-confirmed (swig_ShipClass_StopFiringWeapons @0x0060a640 calls it directly). targeting-system.md misnames this one — cascade owed."

  # ---- Turn computation ----
  - claim: "0x005ad4d0 = ShipClass::TurnTowardDifference — a MINIMUM-TIME MANEUVER SOLVER. Bisects the maneuver duration T over [0,30]s, tol 1/16 s, initial guess 5.0s."
    address: 0x005ad4d0
    function: ShipClass__TurnTowardDifference
    confidence: high
    note: "C10 HIGH. It does NOT command an angular velocity. It installs a linearly-interpolated angular-ACCELERATION profile. The prior 'iterative bisection on collision/intercept' was wrong about what is bisected — there is no collision or intercept in the body."
  - claim: "0x005ad910 = ShipClass::TurnDirectionsToDirections — axis-angle math, 3 required + 2 OPTIONAL up-vector params"
    address: 0x005ad910
    function: ShipClass__TurnDirectionsToDirections
    confidence: high
    note: "Closes OQ2/OQ3. SWIG format string is 'OOO|OO' — the two 'mystery override params' are simply optional orientation constraints with a default sentinel. Not a mystery; the prior pass never checked the binding."
  - claim: "0x0041cbd0 is TGPoint3 scalar multiply — NOT 'quaternion-from-matrix'"
    address: 0x0041cbd0
    function: TGPoint3__scalar_multiply
    confidence: high
    note: "C11 HIGH. Retracts a load-bearing C2 supporting detail from the prior pass."
  - claim: "ship+0xE0 is a FLOAT (angular speed); the angular-velocity AXIS is at +0xCC..+0xD4. It is not an orientation matrix."
    address: null
    function: PhysicsObjectClass__angular_velocity
    confidence: high
    note: "C11. Confirmed by swig_PhysicsObjectClass_GetAngularVelocity @0x00607b20, which reconstitutes the vector as axis * magnitude."
  - claim: "0x005ad090 installs the angular-acceleration profile and CLEARS ship+0x1E5"
    address: 0x005ad090
    function: Ship__install_angular_profile
    confidence: high
    note: "C12. Consequence: any TurnToward* silently cancels a pending SetTargetAngularVelocityDirect. The two are mutually-exclusive control modes multiplexed through one byte."

  # ---- The movement model (ENTIRELY ABSENT from the prior pass) ----
  - claim: "0x005adbd0 = the per-tick command applier. Sole reader of +0x1E4/+0x1E5/+0x1F4/+0x1F8/+0x1FC..+0x208. A VELOCITY P-CONTROLLER: accel = clamp(desiredVelocity - currentVelocity, maxAccel)."
    address: 0x005adbd0
    function: Ship__ApplyMovementCommands
    confidence: high
    note: "C13 HIGH — the doc previously never identified what consumes the commanded fields. Vtable-only; zero direct callers in the corpus."

  # ---- Impulse ----
  - claim: "0x005ac470 = ShipClass::SetImpulse — throttle clamped to [-1, +1], NOT [0, 1]. Reverse impulse is a first-class feature."
    address: 0x005ac470
    function: ShipClass__SetImpulse
    confidence: high
    note: "C14. Field layout (+0x1F8 scalar / +0x1FC..+0x204 direction) is CONFIRMED — the prior pass's C1 survives, corroborated independently by the Python signature 'OfOi' and by the InSystemWarp call site."
  - claim: "0x00561230 = ImpulseEngineSubsystem::GetMaxSpeed and 0x00561330 = GetMaxAccel — the prior pass had these SWAPPED"
    address: 0x00561230
    function: ImpulseEngineSubsystem__GetMaxSpeed
    confidence: high
    note: "C15 HIGH. SWIG: swig_..._GetMaxSpeed @0x0061b480 -> 0x00561230; swig_..._GetMaxAccel @0x0061b4f0 -> 0x00561330."
  - claim: "ImpulseEngine+0xA8 is the TRACTOR BEAM SYSTEM pointer. The (1 - ratio) term in the max-* formulas is TRACTOR DRAG, not 'power efficiency'."
    address: null
    function: ImpulseEngineSubsystem__tractor_drag
    confidence: high
    note: "C16 HIGH. swig_ImpulseEngineSubsystem_GetTractorBeamSystem @0x0061b800 reads +0xA8. The prior 'power_efficiency' reading is semantically INVERTED — under it, full power would yield zero speed."
  - claim: "+0x90 (PowerPercentageWanted) is on the SUBSYSTEM, not the ship. The prior pass's 'ship+0x90' is wrong."
    address: null
    function: PoweredSubsystem__PowerPercentageWanted
    confidence: high
    note: "C17. swig_PoweredSubsystem_GetPowerPercentageWanted @0x0060e590."
  - claim: "ImpulseEngine+0xAC/+0xB0/+0xB4/+0xB8 are CACHED, network-replicated live limits (CurMaxSpeed/Accel/AngularVelocity/AngularAccel) — not static 'base max speed'"
    address: null
    function: ImpulseEngineSubsystem__cached_limits
    confidence: high
    note: "C18. Base values live on the property at +0x4C..+0x58. The refresher that recomputes the cache is vtable-only and ABSENT from the corpus."

  # ---- In-system warp (section substantially rewritten) ----
  - claim: "0x005ac6e0 = ShipClass::InSystemWarp(ObjectClass* pTarget, float fStandoffDist = 575.0f) -> bool"
    address: 0x005ac6e0
    function: ShipClass__InSystemWarp
    confidence: high
    note: "C19 HIGH — RETRACTS the prior pass's C4. The engage distance is a PARAMETER (target radius + standoff), not a binary constant. C++ default 575.0; the AI script overrides it to 295.0. The old '295' was substantially right; C4 'corrected' it into an unrelated constant."
  - claim: "ship+0x84 DOES NOT EXIST. The prior '+0x84 warp-engaged flag' and '+0x210 warp-active flag' are THE SAME FIELD counted twice."
    address: null
    function: warp_flag_phantom
    confidence: high
    note: "C20 HIGH. Ghidra int*-indexing artifact (0x84 * 4 = 0x210) — the exact trap the prior pass congratulated itself for catching in C3, reintroduced two sections later. Confirmed by swig_ShipClass_IsDoingInSystemWarp, which reads a byte at +0x210."
  - claim: "50.0f is the OBSTACLE-SWEEP RADIUS and clearance pad, not the engage distance"
    address: null
    function: warp_sweep_radius
    confidence: high
    note: "C19."
  - claim: "75.0f is the ABSOLUTE warp speed in units/sec, applied to a unit vector — not a 'velocity multiplier'"
    address: null
    function: warp_speed
    confidence: high
  - claim: "cos(15 deg) is a FACING gate that ABORTS the warp, not an 'arrival threshold'"
    address: null
    function: warp_facing_gate
    confidence: high
    note: "C21."
  - claim: "ship+0x214 = warp target's object ID; ship+0x218 = the standoff distance argument. Neither is a 'warp delta'."
    address: null
    function: warp_state_fields
    confidence: high
  - claim: "Event 0x008000EF = ET_IN_SYSTEM_WARP, a TGBoolEvent. The bool DISTINGUISHES engage from stop."
    address: null
    function: ET_IN_SYSTEM_WARP
    confidence: high
    note: "C22 — REFUTES the prior pass's C5, which claimed listeners must consult ship state because the two paths are indistinguishable. They are distinguishable: engage sets the flag, stop leaves it clear. Shipped Python reads it via GetBool()."
  - claim: "ET_EXITED_WARP is a REAL shipped constant with live handlers in 5 missions — the prior pass called it 'fabricated'"
    address: null
    function: ET_EXITED_WARP
    confidence: high
    note: "C22. It belongs to the WARP ENGINE (leaving the system), a different feature. C5 threw out a true name to fix a false claim."
  - claim: "Opcode 0x10 / ET_START_WARP (0x008000ED) belongs to the WARP ENGINE, not in-system warp. Filing it under in-system warp is a category error."
    address: null
    function: opcode_0x10_category_error
    confidence: high
    note: "C23. Handler ShipClass::StartWarpHandler @0x005b2810 has no Ghidra function body — its behavior is UNVERIFIABLE from the corpus."
  - claim: "In-system warp has NO C++ per-tick driver. The Python AI re-issues InSystemWarp every tick (~0.4s), which re-plans from scratch and re-writes velocity directly."
    address: null
    function: warp_driver_is_python
    confidence: high
    note: "C24 — a major omission in the prior pass. Also: warp state is NEVER replicated (zero references to +0x210/+0x214/+0x218 in the MP code)."
  - claim: "In-system warp gates on the IMPULSE engine (GetMaxAccel > 0), not the warp engine. No cloak gate."
    address: null
    function: warp_gates_on_impulse
    confidence: high

  # ---- Object lookup / scene graph (section substantially rewritten) ----
  - claim: "0x00434e70 = ObjectClass::GetObject(SetClass*, const char* name) — lookup BY NAME. The prior 'FindObjectByID' is wrong."
    address: 0x00434e70
    function: ObjectClass__GetObject
    confidence: high
    note: "C25. The prior pass had this crossed with 0x00434e00. DAT_0097e9cc is a SET COUNT, not 'scene roots'."
  - claim: "0x00434cd0 = TGPoint3::GetModelForward — returns the compile-time constant (0, 1, 0). BC's model-space forward is +Y."
    address: 0x00434cd0
    function: TGPoint3__GetModelForward
    confidence: high
    note: "C26. Not a scene-graph function, and DAT_00980df0 is not a mutable 'global forward direction'."
  - claim: "0x006d5e80 = TGEvent::SetNotSaved — a flags bit on a TGEvent. NOT a ship dirty-flag, NOT on a NiNode."
    address: 0x006d5e80
    function: TGEvent__SetNotSaved
    confidence: high
    note: "C27 — the prior 'TGObject__SetDirtyFlag / marks for StateUpdate' claim is wholly wrong. Row DELETED from this doc."
  - claim: "There is no TGSceneGraph class. These are per-class static template instantiations (GetObjectByID / GetObject / Cast); the container is SetClass."
    address: null
    function: no_such_class_TGSceneGraph
    confidence: high

  # ---- Subsystems ----
  - claim: "0x0056c340 = ShipSubsystem::IsTargetable — property+0x25 is TARGETABLE, not 'Active'"
    address: 0x0056c340
    function: ShipSubsystem__IsTargetable
    confidence: high
    note: "C28. swig_ShipSubsystem_IsTargetable @0x0060d640."
  - claim: "0x005822d0 returns a RAW RATIO — it is NOT clamped internally. Callers clamp, asymmetrically."
    address: 0x005822d0
    function: ratio_unclamped
    confidence: high
    note: "C29. The result can exceed 1.0. GetMaxSpeed clamps the result to [0, base]; the other three clamp the multiplier to [0,1] instead. Shipped quirk — reproduce it."
  - claim: "ship+0x29C/+0x2A0 is the THROTTLED (~3 Hz) subsystem update list, populated by EXCLUSION of 8 weapon/engine classes — NOT a 'weapon-classified sub-list'"
    address: 0x005b3e50
    function: ShipClass__AddSubsystem
    confidence: high
    note: "C30 HIGH — the prior pass had this exactly INVERTED. The 8 excluded classes are precisely the weapon banks/tubes/projectors and the phaser/tractor/warp/cloak systems. Sole reader is ShipClass::UpdateSubsystems @0x005b0900."
  - claim: "AddSubsystem populates NO cached pointers. All 12 cached subsystem pointers are written by Ship_SetupProperties @0x005b3fb0."
    address: 0x005b3fb0
    function: Ship__SetupProperties
    confidence: high
    note: "C31. Includes the correction ship+0x2C4 = HullClass and ship+0x2B0 = PowerSubsystem."

  # ---- Proximity queries ----
  - claim: "0x005a7cf0 = ProximityManager::GetLineIntersectObjects(start, end, radius, bAddPlanetRadius) — a SEGMENT query, not a general 'collision query'"
    address: 0x005a7cf0
    function: ProximityManager__GetLineIntersectObjects
    confidence: high
    note: "C32. Sweep-and-prune on the min-extent axis IS real, but this is the query-side pipeline, not the per-frame contact pipeline."
  - claim: "0x004570d0 = TGGeomUtils::LineSphereIntersection — a SEGMENT-sphere test (t clamped to [0,1]), not an infinite ray"
    address: 0x004570d0
    function: TGGeomUtils__LineSphereIntersection
    confidence: high

  # ---- Network authority (section substantially rewritten) ----
  - claim: "The host does NOT relay opcode 0x1C. The 0x1C handler contains no send call. The host RE-AUTHORS StateUpdate from its own object graph each tick."
    address: 0x0069ee50
    function: MultiplayerGame__SendStateUpdates
    confidence: high
    note: "C33 HIGH — refutes the prior 'relay-all' claim for 0x1C. A server that forwards client 0x1C bytes verbatim produces a different wire stream than stock."
  - claim: "Client movement authority is implemented by the host OMITTING the kinematic bits toward the ship's own owner"
    address: null
    function: own_ship_kinematic_suppression
    confidence: high
    note: "C33. This is the actual byte-level mechanism; the prior pass asserted the policy without identifying it."
  - claim: "Dirty bits: 0x01 absolute position, 0x02 position DELTA, 0x04 orientation forward, 0x08 orientation up, 0x10 scalar speed, 0x20 subsystems (host), 0x40 cloak, 0x80 weapons (client)"
    address: null
    function: stateupdate_dirty_bits
    confidence: high
    note: "C34 — the prior '0x01 + 0x02 = position + orientation' is wrong three ways. Velocity is NEVER sent as a vector, only a signed scalar speed. This also contradicted the doc's own cross-link to stateupdate.md, which had it right."
  - claim: "Receivers DEAD-RECKON. There is a network motion controller plus ballistic extrapolation on stale updates, and per-field monotonic gameTime gates."
    address: null
    function: dead_reckoning
    confidence: high
    note: "C35 — refutes 'there is no desync correction in stock BC'."
  - claim: "There is NO movement-input opcode. Only the resulting kinematics cross the wire."
    address: null
    function: no_movement_input_opcode
    confidence: high
    note: "Confirmed by exhausting the MultiplayerGame jump table. This part of the prior §9 was correct."
companions:
  - docs/gameplay/targeting-system.md
  - docs/gameplay/ai-architecture.md
  - docs/gameplay/power-system.md
  - docs/gameplay/collision-detection-system.md
  - docs/protocol/stateupdate.md
---

> [!WARNING]
> **Re-audited 2026-07-14 against `reference/decompiled/`. Every section contained material errors, and two of the previous pass's own five "corrections" were regressions.**
>
> **Root cause: the 2026-05-28 pass invented function names and then reasoned from them.** The shipped
> names were available the whole time in the SWIG export table (`reference/decompiled/07_audio_input.c`)
> and the Python bindings (`reference/scripts/App.py`). Once a function was called
> "`Ship__UpdateWeaponTargets`", its actual job (setting an aim offset) became invisible, and the
> invented name propagated into the call graph, the field tables, and the OpenBC cascade notes.
>
> **The two regressions, retracted here:**
> - **C4 was wrong.** In-system warp's engage distance is a *parameter* — target radius plus a standoff
>   that defaults to **575.0** in C++ and is overridden to **295.0** by the shipped AI. The original
>   "295" was substantially right. C4 replaced it with an unrelated 50.0f constant that is actually the
>   obstacle-sweep radius.
> - **C5 was wrong.** `ET_EXITED_WARP` is a real shipped constant with live handlers in five missions.
>   It belongs to the *warp engine* (leaving the system), which also means **opcode 0x10 never belonged
>   in the in-system-warp section at all**. And the two in-system-warp paths *are* distinguishable —
>   the event carries a bool.
>
> **The prior pass also reintroduced the very bug it fixed.** C3 correctly identified Ghidra's
> `int*`-indexing artifact (index × 4). Two sections later, "`ship+0x84` warp-engaged flag" is the same
> artifact: `0x84 × 4 = 0x210`. **There is no `ship+0x84`** — it and "`+0x210`" were the same field,
> counted twice.
>
> **What survives:** **C1** (the impulse speed/direction field layout — now corroborated twice
> independently) and **C3**. **OQ2 and OQ3 are closed** (see §2).
>
> Names in this revision are SWIG-verified. Where a name is inferred, it says so.

# Ship Navigation, Movement & In-System Warp

The C++ functions that AI scripts and player input call to steer a ship: targeting, turning, the
impulse model, in-system warp, and how any of it reaches other players.

> [!NOTE]
> **Targeting is covered authoritatively in [targeting-system.md](targeting-system.md).** That document
> independently got the targeting call graph right where this one got it wrong. §1 below is a summary
> plus the corrections owed; treat targeting-system.md as the source of truth for the state machine.
> (One cascade runs the other way: targeting-system.md misnames `0x005B0BB0` as
> `Ship_NotifySubsystemsTargetChanged`. The SWIG table shows it is `ShipClass::StopFiringWeapons`.)

---

## 1. Targeting

### Real names

| Address | Shipped name | Notes |
|---|---|---|
| 0x005ae170 | `ShipClass::GetTarget` | Reads `+0x21C`; **self-healing** — clears the field if the target is gone |
| 0x005ae1b0 | `ShipClass::SetTarget(objectID)` | By-ID entry. **Omitted entirely from the prior pass.** C++-internal |
| 0x005ae1e0 | `ShipClass::SetTarget(name)` | By-name entry (SWIG `ShipClass_SetTarget`) |
| 0x005ae210 | `ShipClass::SetTarget(ObjectClass*, ShipSubsystem*)` | **The hub.** Two parameters, not one |
| 0x005ae2c0 | `ShipClass::SetTargetSubsystem` | An active **setter**, not a passive hook |
| 0x005ae430 | `ShipClass::UseTargetOffsetTG(bool, TGPoint3*)` | An aim-**offset** setter |
| 0x005ae630 | `ShipClass::GetTargetSubsystem` | Flat global-registry hash lookup |
| 0x005ae650 | `ShipClass::GetTargetOffsetTG` | Not const — caches into `+0x228` |
| 0x005ae6d0 | `ShipClass::GetNextTarget` | Really *CycleTargetForward* — commits, returns nothing |
| 0x005b0bb0 | `ShipClass::StopFiringWeapons` | Walks `+0x284`, `IsA(0x801D)`, calls vtable `+0x90` |

### Call chain

```
SetTarget(name)  0x005ae1e0 ─┐
SetTarget(id)    0x005ae1b0 ─┴─► SetTarget(obj, subsys)  0x005ae210   [hub]
                                   ├─ post ET_TARGET_WAS_CHANGED (0x800058)  — carries the OLD target ID
                                   ├─ StopFiringWeapons        0x005b0bb0
                                   └─ SetTargetSubsystem       0x005ae2c0   [unconditional]
                                        └─ UseTargetOffsetTG   0x005ae430   [forces an offset recompute]
                                             └─ post 0x800059
                                        └─ post ET_TARGET_SUBSYSTEM_SET (0x80005A)
```

### 1.3 Shipped bug in `SetTargetSubsystem`

Its "did the subsystem actually change?" guard compares the **new subsystem's** object ID against the
ship's **target-object** ID field (`+0x21C`) — where it should compare against the **target-subsystem**
ID field (`+0x220`). It then writes `+0x220` regardless. Because a subsystem's object ID can never
equal the target ship's object ID, **the guard never short-circuits**: re-selecting the same subsystem
still forces an offset recompute and still fires `ET_TARGET_SUBSYSTEM_SET`. Reproduce it or event
counts will not match stock.

### 1.4 Corrections to the prior pass

- **`GetTargetOffsetTG`'s auto-compute copies the targeted subsystem's damage point.** There is no
  bounding-box computation anywhere in the function. The "auto-computes from target bounding box"
  claim was fabricated.
- **`GetTargetSubsystem` does a flat hash lookup** in the global object registry — no Set scoping, no
  type check. "Resolves via ForwardEvent" was fabricated.
- **`GetNextTarget` does not search a "target list."** It binary-searches the Set's **full sorted
  object array** (by object ID, wrapping at the end) and tests each candidate through the
  `CanTargetObject` virtual at vtable `+0xCC` — a filter the prior pass omitted entirely. It then
  *commits* the new target via `SetTarget`; it does not return the object.
- **"Validates target alive"** means one specific thing: the object's **name pointer is non-NULL**. A
  torn-down object has a NULL name, so this is the game's cheap validity test.
- **`SetTarget(NULL)` on a ship with no target still runs the full path** — clears the field, stops
  weapons, and fires the event. The early-out only triggers when the old target is non-NULL *and*
  identical.

### Target fields

| Offset | Type | Field |
|---|---|---|
| +0x21C | int32 | Current target **object** ID |
| +0x220 | int32 | Target **subsystem** object ID |
| +0x224 | byte | Use-manual-offset flag |
| +0x228, +0x22C, +0x230 | TGPoint3 | Target aim offset |

> Written as three dwords, not a `+0x228..+0x230` byte range — as a byte range it would be
> `+0x228..+0x233`.

---

## 2. Turn Computation

### Entry points — there are five, not three

| Address | Shipped name | Input |
|---|---|---|
| 0x005ad3a0 | `ShipClass::TurnTowardLocation` | World position |
| 0x005ad450 | `ShipClass::TurnTowardDirection` | Unit direction |
| 0x005ad490 | `ShipClass::TurnTowardOrientation` | Direction + up (dispatched via vtable `+0x12C`) |
| 0x005ad4d0 | `ShipClass::TurnTowardDifference` | Rotation vector (axis × angle) |
| 0x005ad910 | `ShipClass::TurnDirectionsToDirections` | Two direction pairs + scalar |

Plus the direct angular-velocity setters:

| Address | Shipped name | Notes |
|---|---|---|
| 0x005ad290 | `ShipClass::SetTargetAngularVelocityDirect` | Writes `+0x1E8..+0x1F0`, sets `+0x1E5`, **saves the angular-direction type into `+0x1F4`** |
| 0x005ad2d0 | `ShipClass::SetTargetAngularVelocityFraction` | Scales by the engine's max angular velocity, then delegates |
| 0x005ad310 | `ShipClass::GetTargetAngularVelocityTG` | Returns the commanded value as a fraction of max |

### Call chain

```
TurnTowardLocation  0x005ad3a0
  └─► TurnTowardDirection  0x005ad450
        └─► TurnDirectionsToDirections  0x005ad910      (axis-angle extraction)
              └─► TurnTowardDifference  0x005ad4d0      ◄── the sink
                    └─► install angular-acceleration profile  0x005ad090
```

The prior pass got the **call direction right** (C2 stands) but was wrong about what the sink *does*
and wrong about both supporting details.

### 2.1 What `TurnTowardDifference` actually does — C10

It is a **minimum-time maneuver solver**, not an angular-velocity computation and not "iterative
bisection on collision/intercept" (there is no collision or intercept anywhere in the body).

Given a rotation vector (axis × angle) and the ship's current angular velocity, it bisects on the
**maneuver duration T**:

1. Start with `T = 5.0` s, search bounds `[0, 30]` s.
2. For a candidate `T`, compute the two endpoint angular accelerations of a cubic Hermite rotation
   that starts at the current angular velocity and ends at **rest**.
3. If either endpoint acceleration exceeds the engine's max angular acceleration, the maneuver is
   infeasible in time `T` — raise the lower bound. Otherwise lower the upper bound.
4. Halve and repeat until the bracket is under **1/16 s**.

It then recomputes the two accelerations at the solved `T` and **installs a linearly-interpolated
angular-acceleration profile** (start accel, end accel, ramp duration), returning `T`.

**So turning is an acceleration *profile*, not a rate command.** A clean-room implementation that sets
an angular velocity will not match stock.

### 2.2 Retractions — C11

Two supporting details the prior pass used to justify C2 are wrong:

- **`0x0041cbd0` is not "quaternion-from-matrix."** It is a `TGPoint3` scalar multiply — a
  vector times a float.
- **`ship+0xE0` is not an orientation matrix.** It is a **float**: the angular *speed*. The angular
  velocity **axis** lives at `+0xCC..+0xD4`. Every apparent "read the orientation matrix at `+0xE0`"
  is just *reconstitute the angular velocity vector as axis × magnitude*.

The angular-velocity accessor confirms this directly.

### 2.3 OQ2 and OQ3 are CLOSED

`0x005ad910` is the shipped `TurnDirectionsToDirections`. Its Python signature takes **three required
and two optional** arguments, and the optional pair defaults to a sentinel vector.

- **OQ2 (the "mystery override params") — closed.** They are simply the **optional orientation
  constraints**: the up/right vectors. `TurnTowardDirection` passes the sentinel for both, meaning
  *unconstrained*; `TurnTowardOrientation` supplies them. They were never mysterious — the prior pass
  did not check the binding.
- **OQ3 ("slerp-style is speculative") — closed, and the replacement is not "linear vector
  blending" either.** The math is **axis-angle**: extract the rotation axis via a cross product and the
  angle via an arc-cosine of the dot product, with a defined antiparallel case. When both orientation
  constraints are supplied, it composes two axis-angle rotations and re-extracts. The "conditional
  sign-flip" the prior pass noticed is just the opposite angle convention falling out of that
  composition.

Vtable `+0xAC` is **GetWorldForward** (the object's current world forward vector), not
"GetOrientationOrInverse". Vtable `+0xB0` is used *only* as the fallback axis when the rotation axis
degenerates; the prior pass's "GetForwardDirection" label for it is **unverified** and geometrically
suspect.

### 2.4 The two command modes are mutually exclusive — C12

`+0x1E4` (impulse pending) and `+0x1E5` (angular pending) are **mode latches**, not per-tick dirty
bits.

- `+0x1E5` is **cleared** by the angular-profile installer (i.e. by *any* `TurnToward*`) and by
  `StopInSystemWarp`.
- `+0x1E4` is **never cleared** outside the ship constructor. Once you call `SetImpulse` once, the
  impulse branch runs forever.

**Consequence: issuing any `TurnToward*` silently cancels a pending
`SetTargetAngularVelocityDirect`, and vice versa.** Miss this and ship rotation will be subtly wrong.

---

## 3. The Movement Model — `0x005adbd0`

**The prior pass never identified what consumes the commanded fields.** This function is the per-tick
command applier and the sole reader of `+0x1E4`, `+0x1E5`, `+0x1F4`, `+0x1F8`, `+0x1FC..+0x204`,
`+0x208`, `+0x20C`, and `+0x1E8..+0x1F0`. It is reached through a vtable slot and has **zero direct
callers in the corpus**.

Per tick, in order:

1. **Bail** if the ship has no impulse engine, or is dead.
2. **Spawn grace.** While the ship's lifetime is below a threshold, force **zero linear and zero
   angular acceleration** and return. (The same lifetime threshold gates targeting eligibility
   elsewhere — a newly spawned ship can neither be targeted nor accelerate.)
3. **If the engine is alive and powered:**
   - *Impulse latch set* → build the desired velocity: take the commanded direction (transformed to
     world space if the coordinate-space flag says model space), scale by the commanded throttle and
     by the engine's current max speed. Then set acceleration to the **velocity error**
     (`desired − current`), clamped to the engine's max acceleration.
   - *Angular latch set* → restore the saved angular-direction type, then set angular acceleration to
     the **angular-velocity error**, clamped to max angular acceleration. (This branch returns early.)
4. **If the engine is destroyed or switched off** → **auto-brake**: accelerate *against* the current
   velocity at a magnitude of `min(|v|, 0.1)`. Not free drift.

**The model, stated plainly: it is a velocity P-controller.** The raw velocity *error* is fed in as an
acceleration — no damping term, no drag, no gain. An unconstrained ship converges on its commanded
velocity in roughly one simulated second. Two clamps (max linear accel, max angular accel) do all the
shaping; max *speed* enters only as the scale on the commanded direction.

**Coordinate-space polarity (the prior pass named the flag but never stated it):** `+0x208 == 0` means
**model/local** space; non-zero means **world** space.

---

## 4. Impulse

| Address | Shipped name | Notes |
|---|---|---|
| 0x005ac470 | `ShipClass::SetImpulse(throttle, direction, space)` | Silent no-op with no impulse engine |
| 0x005ac4f0 | `ShipClass::IsReverse` | True when the commanded direction opposes forward |
| 0x005ac590 | `ShipClass::SetSpeed` | Divides by the engine's **current** max speed, then delegates |
| — | `ShipClass::GetImpulse` | Reads the throttle at `+0x1F8` |

### 4.1 The throttle clamp is [−1, +1] — C14

**Not 0..1.** Reverse impulse is a first-class feature — `IsReverse` exists precisely to detect it.
Note the two mechanisms compose: you can reverse via a negative throttle *or* a rearward direction
vector.

`SetSpeed` **saturates** rather than erroring when handed a speed above the current maximum, and
yields zero throttle on a dead engine.

### 4.2 Commanded movement fields (C1 — confirmed, and it stands)

| Offset | Type | Field |
|---|---|---|
| +0x1E4 | byte | Impulse latch (set by `SetImpulse`; never cleared) |
| +0x1E5 | byte | Angular latch (cleared by any `TurnToward*`) |
| +0x1E8, +0x1EC, +0x1F0 | TGPoint3 | Commanded angular velocity |
| +0x1F4 | int | Saved angular-direction type |
| **+0x1F8** | **float** | **Impulse throttle, clamped [−1, +1]** |
| **+0x1FC, +0x200, +0x204** | **TGPoint3** | **Impulse direction** |
| +0x208 | byte | Coordinate space (**0 = model**, non-zero = world) |
| +0x20C | float | Auto-brake rate (0.1) |

The C1 correction holds up under two independent checks: the Python signature is
`(self, float speed, object direction, int space)`, and the in-system-warp code calls `SetImpulse`
with a float literal in the throttle position.

Actual velocity lives on the scene-graph node at `ship+0x18`, offsets `+0x98/+0x9C/+0xA0`.

### 4.3 Engine limits — the prior pass had the getters swapped and the formula inverted

| Address | Shipped name | Property source |
|---|---|---|
| 0x00561230 | `ImpulseEngineSubsystem::GetMaxSpeed` | property `+0x4C` |
| 0x00561330 | `ImpulseEngineSubsystem::GetMaxAccel` | property `+0x50` |
| 0x00561430 | `ImpulseEngineSubsystem::GetMaxAngularVelocity` | property `+0x54` |
| 0x00561530 | `ImpulseEngineSubsystem::GetMaxAngularAccel` | property `+0x58` |

**C15: `0x00561230` and `0x00561330` were swapped in the prior pass** (it called them
"GetEffectiveAcceleration" and "GetEffectiveSpeed" respectively — both the names and the mapping were
wrong).

All four share one shape. Starting from the base value on the property:

1. Return **zero** immediately if the subsystem is disabled or switched off.
2. Subtract, for each child subsystem, its share of the base (base ÷ declared child count), scaled by
   the child's damage. **A fully disabled child costs its entire share.**
3. Multiply by `(1 − tractor_drag_ratio)` **if a tractor-beam system is attached**.
4. Multiply by the subsystem's **power-percentage-wanted**.
5. Clamp at zero.

**C16 — the `(1 − x)` term is TRACTOR DRAG, not "power efficiency."** The pointer it reads is the
**tractor-beam system**. The prior pass's reading is semantically inverted: if that term were
efficiency, a fully powered engine would produce **zero** speed.

**C17 — the power-percentage field is on the *subsystem*, not the ship.** The prior pass's "ship+0x90"
is wrong.

**C29 — the ratio is not clamped internally, and the callers clamp *asymmetrically*.** Max-speed
clamps its *result* to the base value but does not clamp the multiplier; the other three clamp the
*multiplier* to [0,1] but not the result. That asymmetry is shipped behavior — a heavily tractored
ship behaves differently under each. Reproduce it.

**Quirk:** the child loop divides by the *declared* child count but skips NULL children, so a NULL
child silently donates its share back, *raising* the maximum.

### 4.4 Cached vs. base limits — C18

| Offset | Cached live limit |
|---|---|
| +0xAC | Current max speed |
| +0xB0 | Current max acceleration |
| +0xB4 | Current max angular velocity |
| +0xB8 | Current max angular acceleration |
| +0xA8 | Tractor-beam system pointer |

These are **caches**, already reduced by damage, power, and tractor drag — and they are
**network-replicated**. `SetSpeed` divides by the cached `+0xAC`, and the movement model clamps
against the cached `+0xB0`/`+0xB8`. The prior pass called `+0xAC` "base max speed"; the **base** values
live on the property at `+0x4C..+0x58`.

**The function that refreshes the cache from the `GetMax*` formulas is vtable-only and absent from the
corpus.** A clean-room server must recompute these each tick, or ships will move at their
last-serialized limits.

Constructor `0x00561050` sets vtable `0x00892d10`; instance size is `0xBC`. Its zero-initialization
range lands exactly on the tractor pointer plus the four cached limits — independent confirmation of
this field map.

---

## 5. In-System Warp

> [!IMPORTANT]
> **This section is a rewrite. The prior version's C4 and C5 were both regressions, and its
> `ship+0x84` field does not exist.** See the banner at the top.

### API

| Address | Shipped name |
|---|---|
| 0x005ac6e0 | `ShipClass::InSystemWarp(target, standoffDistance = 575.0)` → bool |
| 0x005acdb0 | `ShipClass::StopInSystemWarp()` |
| — | `ShipClass::IsDoingInSystemWarp()` → reads `+0x210` |

### 5.1 The engage distance is a PARAMETER — C19, retracting C4

The engage condition is **`distance > target_radius + standoffDistance`**.

- The C++ default standoff is **575.0**.
- The shipped `Intercept` AI overrides it to **295.0** (its own source comment notes the default "used
  to be 575").

So the *original* doc's "295" was substantially right, and **C4 replaced it with a number that gates
something else entirely.** The 50.0f constant C4 latched onto serves two unrelated roles: it is the
**radius of the obstacle sweep**, and it is reused as the **per-obstacle clearance pad**. There is
also a degenerate-distance floor at the same value.

### 5.2 Warp state — C20: there is no `ship+0x84`

| Offset | Type | Field |
|---|---|---|
| +0x210 | byte | Warp active — **the only warp flag** |
| +0x214 | int32 | Warp target's **object ID** |
| +0x218 | float | The **standoff distance** argument |

The prior pass's "`+0x84` warp-engaged flag" is a Ghidra `int*`-indexing artifact: `0x84 × 4 = 0x210`.
It and "`+0x210` warp-active" were **the same field listed twice**. `+0x214` and `+0x218` are not
"warp deltas."

### 5.3 What the function does

1. **Gate on the impulse engine** — bail if absent, or if its max acceleration is zero (disabled or
   unpowered). **It does not gate on the warp engine, and it does not gate on cloak.**
2. Compute the destination: a point short of the target by the standoff distance.
3. **Obstacle sweep.** Query the proximity manager for objects whose bounding spheres the path segment
   pierces, using a 50-unit sweep radius. Ignore four non-solid classes (below). For each real hit,
   compute a bypass point; if the bypass is *closer* than the current destination, **replace the
   destination** and keep re-planning. (The prior pass described only the ignore-list and missed the
   deflection entirely.) If an obstacle's center is within its radius + 50 of the ship, **abort**.
4. **Facing gate — C21.** If the ship is not pointed within **15°** of the *destination*, call
   `StopInSystemWarp` and fall back to full impulse. **This is an abort, not an "arrival threshold."**
5. Otherwise turn toward the destination and **write velocity directly**: the unit direction scaled by
   **75.0 units/sec**. That is an **absolute speed**, not a "velocity multiplier" — the operand is a
   unit vector.
6. Post `ET_IN_SYSTEM_WARP`.

`StopInSystemWarp` clamps the ship's velocity magnitude back down to the impulse engine's max speed,
zeroes the throttle, clears the state, and posts the same event.

### 5.4 The event carries a bool — C22, refuting C5

**`0x008000EF` is `ET_IN_SYSTEM_WARP`**, and it is a **TGBoolEvent**. Engage sets the bool; stop
leaves it clear. Shipped Python reads it directly to tell the two apart.

The prior pass's C5 claimed listeners "must consult ship state rather than dispatching on event ID
alone." That is unnecessary — the payload distinguishes them.

C5 also declared `ET_EXITED_WARP` "fabricated." **It is a real shipped constant with live handlers in
five missions.** It belongs to the **warp engine** — the leave-the-system feature — alongside
`ET_START_WARP_NOTIFY`, `ET_START_WARP`, and `ET_SET_WARP_SEQUENCE`.

### 5.5 Ignored classes (identities corrected)

The prior pass guessed these were "fighter, projectile, dynamic-effect, AI-flag" classes. All four
guesses were wrong. They are a coherent set: **non-solid volume and marker classes.**

| Class ID | Class |
|---|---|
| 0x800E | Nebula |
| 0x80DE | PlacementObject |
| 0x80E2 | GridClass |
| 0x8125 | ProximityCheck |

### 5.6 There is no C++ per-tick warp driver — C24

**Nothing in C++ reads the warp flag in order to move the ship.** The motion is driven entirely from
Python: the `Intercept` AI calls `InSystemWarp` **every AI tick** (~0.4 s), and each call **re-plans
from scratch** — recompute the destination, re-run obstacle avoidance, re-issue the turn, re-write the
velocity.

So a warping ship **glides in a straight line at a constant 75 u/s**, steered by the normal turn
controller — and if its heading drifts past 15°, the *next* call drops it out of warp. No teleport, no
acceleration curve.

**Shipped quirk:** on the 15°-misalignment path the function tears down the warp but **returns
success**, so the AI believes it is still warping on that tick.

### 5.7 Warp is not replicated, and weapons are disabled during it

- **Not replicated.** The warp fields never appear in the multiplayer code — not in object creation,
  not in StateUpdate. There is no in-system-warp opcode. Remote peers just see a fast-moving ship via
  ordinary position/velocity replication. **An OpenBC server needs to do nothing for in-system warp.**
- **Weapons are hard-disabled while warping** — two weapon-system paths bail on the owner's warp flag.
  A gameplay rule the prior pass never mentioned.

### 5.8 Opcode 0x10 does not belong here — C23

The prior pass filed opcode **0x10 / `ET_START_WARP` (0x008000ED)** under in-system warp. **That is a
category error.** `ET_START_WARP` drives the **WarpEngineSubsystem** — leaving the system — which is a
different feature with a different subsystem, different events, and its own state enum.

The wiring itself is real (the jump table dispatches 0x10 to the generic event-forward handler, which
posts `0x008000ED`, handled by `ShipClass::StartWarpHandler` at `0x005b2810`). But **Ghidra has no
function body for that handler**, so its behavior is **unverifiable from the corpus** — see OQ1.

---

## 6. Object Lookup

> [!IMPORTANT]
> **C25/C26/C27 — there is no `TGSceneGraph` class.** These are per-class static template
> instantiations that every game class receives (`GetObjectByID`, `GetObject`, `Cast`). The container
> being searched is **`SetClass`**. The prior pass's section title, class name, and three of its seven
> rows were wrong.

| Address | Shipped name | Notes |
|---|---|---|
| 0x00434e00 | `ObjectClass::GetObjectByID(set, id)` | With a set → two-level binary search. Without → global ID hash map, then a type check |
| 0x00434e70 | `ObjectClass::GetObject(set, name)` | **Lookup BY NAME.** The prior pass called this "FindObjectByID" — it had the two crossed |
| 0x00434cd0 | `TGPoint3::GetModelForward()` | Returns the compile-time constant **(0, 1, 0)** |
| 0x005ab670 | `ShipClass::Cast` | Type check against `0x8008` |
| 0x005a04c0 | `PhysicsObjectClass::SetVelocity` | Writes node `+0x98/+0x9C/+0xA0` via `ship+0x18` |
| 0x005a05a0 | `PhysicsObjectClass::GetVelocity` | Returns the zero vector when there is no node |
| 0x0040fe80 | `SetClass::GetNextObject` | Binary search in the sorted array, **wraps at the boundary**. This is the target-cycling primitive |

**C26 — BC's model-space forward is +Y.** `DAT_00980df0` is not a mutable "global forward direction";
it is a constant written once by a static initializer. (Its sibling constant is model-space
*backward*.)

**C27 — the "`TGObject__SetDirtyFlag` / marks for StateUpdate" row has been deleted.** `0x006d5e80` is
`TGEvent::SetNotSaved` — a flags bit on a **TGEvent**, not on a ship and not on a scene node. It has
nothing to do with ships, the scene graph, or state replication.

### Class IDs (exact — from the `Cast` wrappers)

| ID | Class | | ID | Class |
|---|---|---|---|---|
| 0x8003 | ObjectClass | | 0x8025 | WarpEngineSubsystem |
| 0x8004 | Planet | | 0x8026 | ImpulseEngineSubsystem |
| 0x8008 | ShipClass | | 0x8027 | HullClass |
| 0x801B | ShipSubsystem | | 0x8028 | ShieldClass |
| 0x801C | PoweredSubsystem | | 0x8029 | RepairSubsystem |
| 0x801D | WeaponSystem | | 0x802A | Weapon |
| 0x801E | TorpedoSystem | | 0x802B | EnergyWeapon |
| 0x801F | PhaserSystem | | 0x802C | PhaserBank |
| 0x8020 | PulseWeaponSystem | | 0x802D | PulseWeapon |
| 0x8021 | TractorBeamSystem | | 0x802E | TractorBeamProjector |
| 0x8022 | PowerSubsystem | | 0x802F | TorpedoTube |
| 0x8023 | SensorSubsystem | | 0x8125 | ProximityCheck |
| 0x8024 | CloakingSubsystem | | | |

---

## 7. Subsystems

| Address | Shipped name | Notes |
|---|---|---|
| 0x00560fc0 | `ShipSubsystem::GetProperty` | Returns `+0x18` |
| 0x0056c340 | `ShipSubsystem::IsTargetable` | **Not "IsActive"** — property `+0x25` is *targetable* (C28) |
| 0x0056b940 | `ShipSubsystem::GetRadius` | Property `+0x44`. **No NULL guard** — latent crash |
| 0x0056c570 | `ShipSubsystem::GetChildSubsystem` | Bounds-checked index into the child array. `WeaponSystem::GetWeapon(i)` is the same function |
| 0x005822d0 | (ratio helper) | Returns received ÷ wanted. **Not clamped internally** (C29) |
| 0x005ac370 | `ShipClass::StartGetSubsystemMatch` | Allocates an 8-byte iterator: `{class ID, current node}` |
| 0x005ac390 | `ShipClass::GetNextSubsystemMatch` | Walks the list, filtering by the type check at vtable `+0x8` |
| 0x005b3e50 | `ShipClass::AddSubsystem` | Appends at the **tail** |
| 0x005b3fb0 | `Ship_SetupProperties` | **Writes all 12 cached subsystem pointers** |

### 7.1 `+0x29C` is an EXCLUSION list, not a weapon list — C30

The prior pass claimed weapon-classified subsystems are "additionally threaded onto a separate
sub-list." **That is exactly backwards.**

A subsystem is appended to the `+0x29C`/`+0x2A0` list **only when it matches *none* of eight
classes** — PhaserSystem, TractorBeamSystem, PhaserBank, TorpedoTube, TractorBeamProjector,
PulseWeapon, WarpEngineSubsystem, CloakingSubsystem. The weapons are precisely what is **kept out**.

Its sole reader is `ShipClass::UpdateSubsystems` (`0x005b0900`), and its purpose is now clear: it is
the **throttled update list**. Entries on it accumulate elapsed time and update only about every
**0.33 s** (~3 Hz), whereas the warp engine and cloak are updated **every frame**. The eight excluded
classes are the ones that must not be coarsely ticked.

Rename accordingly in any clean-room port.

### 7.2 Cached subsystem pointers — C31

**`AddSubsystem` populates none of these.** They are all written by `Ship_SetupProperties`, each via
its class's own cast helper.

| Offset | Subsystem | | Offset | Subsystem |
|---|---|---|---|---|
| +0x2B0 | **PowerSubsystem** | | +0x2C8 | SensorSubsystem |
| +0x2B4 | TorpedoSystem | | +0x2CC | **ImpulseEngineSubsystem** |
| +0x2B8 | PhaserSystem | | +0x2D0 | WarpEngineSubsystem |
| +0x2BC | PulseWeaponSystem | | +0x2D4 | TractorBeamSystem |
| +0x2C0 | ShieldClass | | +0x2D8 | RepairSubsystem |
| +0x2C4 | **HullClass** | | +0x2DC | CloakingSubsystem |

### 7.3 Subsystem list fields

| Offset | Field |
|---|---|
| +0x280 | List count |
| +0x284 | List head |
| +0x288 | List tail |
| +0x298 | Throttled-list count |
| +0x29C | Throttled-list head (see §7.1) |
| +0x2A0 | Throttled-list tail |

---

## 8. Proximity Queries

| Address | Shipped name |
|---|---|
| 0x005a7cf0 | `ProximityManager::GetLineIntersectObjects(start, end, radius, addPlanetRadius)` |
| 0x005a8320 | `ProximityManager::GetNextObject` |
| 0x005a8350 | `ProximityManager::EndObjectIteration` |
| 0x004570d0 | `TGGeomUtils::LineSphereIntersection` |

**C32 — this is a *segment* query, not a general "collision query."** Sweep-and-prune is genuinely
involved: the broad phase walks the proximity manager's sorted endpoint list along the segment's
**minimum-extent axis**, then the narrow phase tests each candidate's bounding sphere against the
segment. But it returns only objects whose spheres the **path segment pierces** — it is the
line-of-sight / obstacle-avoidance query, i.e. the **query-side** pipeline of the two described in
[collision-detection-system.md](collision-detection-system.md), not the per-frame contact pipeline.

`LineSphereIntersection` returns 0, 1, or 2 hits. Note it is a **segment** test (the parameter is
clamped to the segment), so the prior "RaySphereIntersect" name is a real, if small, misnomer.

---

## 9. Network Authority

> [!IMPORTANT]
> **This section is a rewrite. Three of the prior version's five claims were false**, and its dirty-bit
> table contradicted the doc's own cross-link to [stateupdate.md](../protocol/stateupdate.md), which
> had it right.

### 9.1 The host does NOT relay StateUpdate — C33

The prior pass described a "relay-all" flow: host receives 0x1C, forwards to other clients. **The 0x1C
handler contains no send call of any kind.** It decodes the message into the host's own copy of the
object and returns.

What actually happens: a **per-tick sender** (`0x0069ee50`) walks the peer table and, **for each peer**,
re-serializes the ship state **from the host's own object graph**. The host *re-authors* every
StateUpdate rather than forwarding bytes.

This matters concretely: a clean-room server that forwards a client's 0x1C verbatim will emit a
different wire stream than stock — wrong timestamps, wrong dirty-bit selection, wrong round-robin
cursor — and it will **echo a client's own position back at it**, which stock explicitly refuses to do.

### 9.2 Client authority is implemented by *omission* — C33

Stock's client movement authority is not a policy statement; it is a specific line of behavior:

**When serializing a ship toward the peer who owns it, the host omits every kinematic bit.** Position,
orientation, speed, and cloak are simply not sent back to the ship's owner. The owner is the authority
on its own kinematics, so the host declines to argue.

Implement this or your server will fight each client's local physics.

### 9.3 Dirty bits — C34

| Bit | Meaning |
|---|---|
| 0x01 | **Absolute** position (plus an optional integrity hash) |
| 0x02 | Position **delta** (compressed) — *the alternative to 0x01, not orientation* |
| 0x04 | Orientation **forward** |
| 0x08 | Orientation **up** |
| 0x10 | **Scalar speed** (signed; negative when reversing) |
| 0x20 | Subsystems — **host only** |
| 0x40 | Cloak |
| 0x80 | Weapons — **client only** |

The prior pass's "position/orientation/velocity … bits 0x01 + 0x02" is wrong three ways: **0x02 is not
orientation**, orientation is **0x04 + 0x08**, and **velocity is never sent as a vector** — only a
signed scalar speed.

Absolute position is forced when the last absolute send is older than **1.0 s**; otherwise a quantized
delta goes out if it changed. A second 1.0 s timer force-sends every field.

0x20 and 0x80 are **role-determined, not negotiated**: clients always send weapons and never
subsystems; hosts do the reverse.

### 9.4 Receivers dead-reckon — C35

"There is no server-side movement simulation or desync correction in stock BC" is **false** as written.
Receivers do not snap the transform. They:

1. Write the received kinematics into a **network motion controller** as an *interpolation target*.
2. **Dead-reckon** from it each tick, and steer the ship toward the target position — textbook
   prediction plus error correction.
3. **Ballistically extrapolate** (position, velocity, acceleration) when updates go stale for more
   than a second.
4. **Reject stale packets per field** via a monotonic timestamp gate, so out-of-order UDP is dropped
   field-by-field rather than packet-by-packet.

The *server* is not a physics authority, but it is not a dumb relay either.

### 9.5 There is no movement-input opcode

Confirmed by exhausting the dispatcher's jump table. `SetImpulse`, `SetSpeed`, and the `TurnToward*`
family exist **only** as local script entry points. Only the *resulting* kinematics cross the wire.
(Opcode 0x10 is the one apparent exception, and it is a movement **mode** change belonging to the warp
engine — see §5.8.)

### 9.6 What a clean-room dedicated server must actually do

1. Apply incoming StateUpdate to its authoritative copy, honoring the per-field timestamp gates.
2. **Re-serialize** its own copy, per peer, per tick — maintaining a per-peer replication state table
   (round-robin cursors, last-sent quantized values, 1.0 s force timers).
3. **Suppress the kinematic bits toward each ship's owner.**
4. Send subsystems (0x20) only; never weapons (0x80).
5. Recompute the engine's cached limits each tick (§4.4) — nothing else will.
6. Do **nothing** for in-system warp, and nothing for targeting: both are entirely client-side.

---

## Open Questions

1. **OQ1 — `ShipClass::StartWarpHandler` (0x005b2810) has no function body in Ghidra.** Opcode 0x10's
   wiring is confirmed, but what the handler *does* is unverifiable from the corpus. Recover it by raw
   disassembly. (This is the warp *engine*, not in-system warp — see §5.8.)
2. **OQ2 — the per-tick command applier (`0x005adbd0`) has no recoverable callers.** It is reached
   through a vtable slot; Ghidra has no xrefs. Its *content* is fully decoded (§3), but its scheduling
   (which update phase, at what rate) is inferred, not proven.
3. **OQ3 — the impulse-engine cache refresher is absent from the corpus.** Something recomputes the
   four cached limits from the `GetMax*` formulas each tick; it is vtable-only. Presumed
   `ImpulseEngineSubsystem::Update`.
4. **OQ4 — the network motion controller's class name is not recoverable** from `reference/decompiled/`,
   nor are `ship+0xF1` (a second gate on the whole kinematic block) or the per-peer "should replicate"
   predicate at vtable `+0x13C`. All three need a vtable dump from the PE.
5. **OQ5 — the binary fingerprint is unresolved project-wide.** *(Downgraded 2026-07-14 — taxonomy now
   documented.)* **Five** `stbc.exe` builds exist; this project targets **Retail CD v1.1**. See
   [binary-variants.md](../engine/binary-variants.md). What remains open is purely mechanical: the
   retail binary is absent from this checkout (`game/` is unpopulated), so the two sizes propagated
   through v5 frontmatter (`6182400` / `6394712`) still cannot be adjudicated. One measurement against
   a populated install retires this permanently.

---

## Cascade — APPLIED 2026-07-14

All three sibling corrections identified by this re-audit have been made.

- **[targeting-system.md](targeting-system.md)** — ✅ **applied.** That doc had already been re-audited
  and correctly identifies `0x005B0BB0` as a stop-firing call; the only fix needed was the exact
  shipped name, **`ShipClass::StopFiringWeapons`** (no "All"). **Treat it as authoritative for
  targeting** — it is more accurate than this doc was.
- **[subsystem-integrity-hash.md](../protocol/subsystem-integrity-hash.md)** — ✅ **applied, and the
  conclusion is REVERSED.** The anti-cheat hash is **LIVE in stock multiplayer**, not dead code. The
  entire "dead code" proof rested on mislabeling `DAT_0097fa8a` as `IsMultiplayer`; it is **`IsHost`**.
  With the right label the sender gate (*I am a client*) and receiver gate (*I am the host*) are
  **complements**: every client emits the hash, the host validates it, at least once per second per
  ship. **This means `PatchSubsystemHashCheck` (0x005b22b5) is load-bearing, not a safety no-op** — it
  is what stops our dedicated server booting every player who joins. (The observed false kicks were
  never consistent with dead code; that was the tell.)
- **[stateupdate.md](../protocol/stateupdate.md)** — ✅ **applied.** Its dirty-bit table was already
  correct (this doc was the one in error). Fixed: the same `IsHost` mislabel in the flag-0x01 hash
  discussion, and the 0x20/0x80 explanation (they are **role-determined**, not negotiated; the
  player-count gate degrades subsystem updates to ~1 Hz rather than skipping them). Its **OQ5 is closed
  at the value level** — the force-send threshold is a literal **1.0 s** at both sites.

### One root cause, three documents

All of the above trace to a **single mislabeled global**. `DAT_0097fa8a` was named `IsMultiplayer`,
and that one wrong name silently inverted a security conclusion in one doc, mis-explained a wire format
in another, and left this project believing a load-bearing patch was a no-op. This is exactly the
cascade CLAUDE.md's Key Globals note warns about — and it is the same class of failure as the invented
function names corrected throughout this document.

### OpenBC links removed

The prior version linked to `../OpenBC/docs/ship-movement.md` and declared a "BLOCKING cascade."
**No OpenBC checkout exists at that path**, so those links were dangling.

---

## Related Documents

- [targeting-system.md](targeting-system.md) — the authoritative targeting state machine
- [ai-architecture.md](ai-architecture.md) — the behavior tree that drives these functions
- [power-system.md](power-system.md) — power delivery into the engine limits
- [collision-detection-system.md](collision-detection-system.md) — the two collision pipelines
- [../protocol/stateupdate.md](../protocol/stateupdate.md) — the StateUpdate wire format
