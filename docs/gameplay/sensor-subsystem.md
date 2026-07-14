> [docs](../README.md) / [gameplay](README.md) / sensor-subsystem.md

---
title: SensorSubsystem (ship+0x2C8) — RE Analysis
type: reference + explanation
audience: re-engineer
validated: 2026-07-14
methodology: FUNCTION_DOC_WORKFLOW_V5 + 4-agent adversarial re-audit
binary:
  name: stbc.exe
  size: 6182400
  base: 0x00400000
status: verified
supersedes:
  - "2026-05-28 v5 pass (same path) — see § Corrections Applied. That pass was marked `status: verified` but carried errors in every section: the IsA chain, the instance field table, the inherited PoweredSubsystem field names, the identity of 0x005671C0, the entire IsObjectVisible algorithm, two of six event-handler addresses, four of five sensor event IDs, and the StateUpdate byte counts."
evidence:
  - claim: "SensorSubsystem instance lives at ship+0x2C8; Ship_SetupProperties case 0x8139 (CT_SENSOR_PROPERTY) allocates 0xCC bytes, ctors via 0x00566D10, calls vtable+0x60 (SetProperty), stores to ship+0x2C8"
    address: 0x005B3FB0
    function: Ship_SetupProperties
    confidence: high
    note: "`push 0xCC` at 0x005B429B (NOT 0x005B428B as the 2026-05-28 pass claimed); allocator call 0x0040F030 at 0x005B42A5; ctor call at 0x005B42B2. Corroborated independently by swig_new_SensorSubsystem (0x00619D40) and swig_SensorSubsystem_Create (0x00619EA0), which both allocate 0xCC and call the same ctor. The same switch confirms ship+0x2C0 = ShieldSubsystem (0x15C), ship+0x2C4 = HullSubsystem (0x88), ship+0x2DC = CloakingSubsystem (0xBC, case 0x813A)."
  - claim: "Class ID 0x8023 (CT_SENSOR_SUBSYSTEM), vtable 0x00892EAC, GetTypeID 0x00566D70"
    address: 0x00892EAC
    function: null
    confidence: high
    note: "Ctor writes vtable 0x00892EAC. GetTypeID at 0x00566D70 byte-confirmed `B8 23 80 00 00 C3`. Name from the Appc CT_ constant table (record pairs a literal class-name string with the value)."
  - claim: "IsA chain: 0x8023 -> 0x801C (PoweredSubsystem) -> 0x801B (ShipSubsystem) -> 0x102 (TGEventHandlerObject) -> 4 (TGTemplatedAttrObject) -> 3 (TGAttrObject) -> 2 (TGObject)"
    address: 0x00566D80
    function: SensorSubsystem__IsA
    confidence: high
    note: "CORRECTION. The 2026-05-28 pass read the tail as `0x102 = DamageableObject` and stopped at four IDs. The IsA ladder tests SEVEN ids. 0x102 is TGEventHandlerObject: ShipSubsystem's ctor (0x0056B970) chains to 0x006D8F90 (the TGEventHandlerObject ctor per event-system-architecture.md), and the SWIG ancestor annotations on every swig_SensorSubsystem_* wrapper spell the chain out. DamageableObject (CT_DAMAGEABLE_OBJECT = 0x8007) is NOT an ancestor of any subsystem."
  - claim: "GetSensorRange formula: range = property[+0x4C] * instance[+0x98] * instance[+0x34] = BaseSensorRange * NormalPowerPercentage * ConditionPercentage; returns 0.0 if IsDisabled() OR !IsOn"
    address: 0x00567190
    function: SensorSubsystem__GetSensorRange
    confidence: high
    note: "Formula CONFIRMED; operand NAMES corrected. +0x98 is NormalPowerPercentage (swig 0x0060E960), not `PowerPercentage` (that is +0x94, swig 0x0060E8F0). +0x34 is ConditionPercentage (swig 0x0060D070), a 0..1 ratio — NOT max condition. Gate is TWO conditions ANDed: !IsDisabled() (0x0056C350, compares condPct against property+0x40 DisabledPercentage) AND IsOn (+0x9C byte)."
  - claim: "0x005671C0 is SensorSubsystem::GetIdentificationTime, returning a hard 4.0f — it is NOT GetBaseSensorRange and it is NOT dead"
    address: 0x005671C0
    function: SensorSubsystem__GetIdentificationTime
    confidence: high
    note: "CORRECTION (closes 2026-05-28 OQ-3). Body is FLD [0x00888B5C] / RET; 0x00888B5C byte-reads `00 00 80 40` = 4.0f. swig_SensorSubsystem_GetIdentificationTime (0x0061A210) is the only SWIG wrapper calling it. Two live C++ callers: ScanAllObjects (0x00567960) spaces scan actions by it, and the identify scheduler (0x00568AD0) fires the completion event at gameTime + 4.0s. The REAL GetBaseSensorRange has no standalone body — MSVC inlined it into swig_SensorSubsystem_GetBaseSensorRange (0x00619FF0) as a direct read of property+0x4C."
  - claim: "IsObjectVisible: gates on disabled/off, cloak, same-Set, then a >1.2 power-boost override, then range (IsObjectFar), then recursive probe delegation, then nebula interference, then falls back to IsObjectKnown"
    address: 0x005671D0
    function: SensorSubsystem__IsObjectVisible
    confidence: high
    note: "CORRECTION — the 2026-05-28 algorithm was wrong in 3 of its 4 steps. There is NO faction/group check (this+0x40 is GetParentShip, and the compare is ownerShip+0x20 vs target+0x20 = same-Set test on ObjectClass's containing-set pointer). There is NO retry-budget loop: 0x800E is CT_NEBULA and FUN_0040AFE0 is Set::GetClassObjectList(classType, &outCount) — the loop enumerates NEBULAE and tests whether either ship is inside one (sensor interference). There is NO distance walk over +0xB0 — that list is the PROBE list, and the walk recursively asks each probe's own SensorSubsystem. Distance lives in IsObjectFar (0x00567640)."
  - claim: "Probe list at instance+0xAC..+0xBC: count / head / tail / node-freelist / node-block-list. Nodes hold OBJECT IDs, not pointers."
    address: 0x00567010
    function: SensorSubsystem__AddProbe
    confidence: high
    note: "CORRECTION — the 2026-05-28 pass called this the `visible-object list`. swig_SensorSubsystem_AddProbe (0x0061A360) has PyArg format `Ol` and takes an object ID. IDs are resolved through the ObjectClass hash lookup (0x005AB5A0) at walk time, and dead probes are garbage-collected onto the +0xB8 freelist. Probes are a sensor-range EXTENSION mechanism (a deployed probe's sensors see for you), which is why IsObjectVisible recurses into probe+0x2C8."
  - claim: "instance+0xC8 is the live NumProbes counter (int), seeded from property+0x50 (MaxProbes) by SetProperty"
    address: 0x0061A280
    function: swig_SensorSubsystem_GetNumProbes
    confidence: high
    note: "CORRECTION — the 2026-05-28 pass called +0xC8 a `cached property+0x50 (likely MaxProbes)`. SWIG is ground truth: GetNumProbes (0x0061A280) / SetNumProbes (0x0061A2E0) both read/write instance+0xC8 (decimal 200). property+0x50 IS MaxProbes (swig_SensorProperty_GetMaxProbes 0x00643680) — SetProperty seeds the counter from the maximum. The 2026-05-28 SWIG address 0x00916098 is refuted: that offset lands inside a .data string blob, not a function."
  - claim: "instance+0xA8 is the cached last-computed sensor range; Update (0x005670B0, vtable+0x64) recomputes range and fires a script action when it changes on the player's ship"
    address: 0x005670B0
    function: SensorSubsystem__Update
    confidence: medium
    note: "Update has no Ghidra function object (.rdata vtable blind spot); recovered by raw PE disassembly. It calls PoweredSubsystem::Update (0x00562470), recomputes GetSensorRange, and compares against +0xA8. This is the natural producer of ET_SENSORS_RANGE_CHANGED (0x800087). Marked medium because the change-notify edge was read from disassembly, not traced to the event alloc."
  - claim: "instance+0xC0 = 2 is set by the ctor and NEVER READ anywhere in the class. It is a write-only field; `powerMode` is not a supported name."
    address: 0x00566D1F
    function: SensorSubsystem_Ctor
    confidence: high
    note: "CORRECTION. +0xC0 lies beyond the end of PoweredSubsystem (sizeof 0xA8, per its scalar dtor 0x00562330 freeing 0xA8), so the base class cannot read it. A full disassembly of the sensor .text block (0x00566C90-0x00568490) finds one write and zero reads. Note the 2026-05-28 pass quoted Ghidra's `param_1[0x30] = 2`, which is an INDEX on a 4-byte pointer = byte offset 0xC0 — the doc's own `+0xC0` row was accidentally right. Do not quote Ghidra index form in docs."
  - claim: "Six event handlers registered by 0x00566F50 into the global callback-name registry (ECX=0x0097F838) via 0x006DA130 (member/thiscall) and 0x006DA160 (static/cdecl)"
    address: 0x00566F50
    function: SensorSubsystem__RegisterEventHandlers
    confidence: high
    note: "CORRECTION to the handler table. True addresses: HandleSetPlayer 0x00567CF0 (cdecl — the only static one), HandleEnterSet 0x00567F60, HandleExitSet 0x00567FF0, HandleShipIdentified 0x00568080, HandleShipDecloaked 0x00568040, HandlePeriodicScanEvent 0x005680C0. The 2026-05-28 pass gave HandleSetPlayer as 0x00567CD0 (that is an unrelated power-off override that zeroes +0x8C) and aliased HandleExitSet onto HandleShipDecloaked's address. There is no alias path — they are distinct functions 0xB0 bytes apart. These calls register a NAME->function-pointer binding; actual event binding happens later by name via 0x006DB380 / 0x006D92B0."
  - claim: "Sensor event IDs: 0x800087 RANGE_CHANGED, 0x800088 SHIP_IDENTIFIED, 0x800089 SHIP_NEAR_PROXIMITY, 0x80008A SHIP_FAR_PROXIMITY, 0x80008B PERIODIC_SCAN"
    address: null
    function: null
    confidence: high
    note: "CORRECTION — the 2026-05-28 pass was SHIFTED BY THREE on four of these. Recovered byte-for-byte from the Appc constant table in .data (0x20-byte records pairing a name string with an int). 0x800085 is ET_TRACTOR_TARGET_DOCKED and 0x800086 is ET_TORPEDO_START_HOMING — they belong to other systems entirely. Independently corroborated by the declaration ORDER in reference/scripts/App.py:12969-12973, which lists RANGE_CHANGED, SHIP_IDENTIFIED, NEAR, FAR, PERIODIC_SCAN in exactly that sequence. There is NO ET_SENSORS_SHIP_DECLOAKED: HandleShipDecloaked binds to the generic 0x80007A ET_DECLOAK_COMPLETED."
  - claim: "The periodic scan interval is 1.0 second, hard-coded at DAT_008E50F4, with no data-table override"
    address: 0x008E50F4
    function: null
    confidence: high
    note: "CLOSES 2026-05-28 OQ-2. Bytes read `00 00 80 3F` = 1.0f. Exactly two .text xrefs: 0x00567F0F (HandleSetPlayer's initial seed) and 0x0056814E (HandlePeriodicScanEvent's self-reschedule)."
  - claim: "The scan is scheduled on exactly ONE instance — the local player's SensorSubsystem — and its body sweeps a global contact-manager singleton at 0x0098C000 over every CT_PHYSICS_OBJECT in the player's Set"
    address: 0x00568520
    function: SensorContactManager__Sweep
    confidence: high
    note: "CORRECTION — the 2026-05-28 pass called it a `recurring per-NPC scan tick`. NPC SensorSubsystems never receive the 0x80008B event: both creation sites (the HandleSetPlayer seed and the handler's own reschedule) address it to playerShip+0x2C8. The sweep bails immediately if there is no player ship (0x004069B0 returns 0), which is exactly the dedicated-server case."
  - claim: "Wire format via inherited PoweredSubsystem::WriteState (vtable+0x70 -> 0x00562960). Sensor does NOT override it."
    address: 0x00562960
    function: PoweredSubsystem__WriteState
    confidence: high
    note: "condition_byte = ftol((instance+0x30 / GetMaxCondition()) * 255.0). The 2026-05-28 pass printed the divisor as instance+0x34, which is dimensionally wrong — max condition is property+0x20, fetched via GetMaxCondition (0x0056C310, fallback 1.0f when the property ptr is NULL). Symmetric reader 0x0056D390 confirms the 1/255 scale."
  - claim: "The WriteState power bit is a per-RECIPIENT test on the host, not an own-ship-vs-remote test"
    address: 0x005B17F0
    function: Ship_WriteStateUpdate
    confidence: high
    note: "CORRECTION. The flag handed to vtable+0x70 is set iff (ship owner == the peer currently being serialized for) AND IsHost. WriteState emits the power byte when that flag is CLEAR. Net: the host sends power data for every ship EXCEPT the recipient's own. The same predicate suppresses position/orientation dirty bits for that peer's own ship — it is the general don't-echo-the-owner-their-own-state gate. Clients never execute this path at all."
  - claim: "Sensor state, sensor events, and visibility decisions are NOT REPLICATED by any opcode"
    address: null
    function: null
    confidence: medium
    note: "DOWNGRADED from high. This is strong argument-from-absence plus a positive call-graph argument, not proof of independent client conclusions. 09_multiplayer_game.c contains zero references to sensors, visibility, class 0x8023, ship slot 0x2C8, or any event ID in the sensor range. IsObjectVisible's only callers are UI/HUD (04_ui_windows.c) and local game/AI code. No opcode in the 0x00-0x2A or Python 0x2C-0x39 ranges carries sensor data. Correct phrasing is 'not replicated', not 'proven to diverge'."
  - claim: "Cloaked ships are still fully replicated; concealment is entirely a client-side decision"
    address: 0x005B17F0
    function: Ship_WriteStateUpdate
    confidence: high
    note: "No cloak gate exists anywhere in the per-object serialization path. The cloak device is read only to EMIT its status bit (dirty flag 0x40). Position, speed, and subsystem health of a cloaked ship keep flowing. Consequence: BC's cloak is not anti-cheat-safe — a modified client can render cloaked ships. NOTE the two-field distinction: the wire carries cloak+0x9C (device status); IsObjectVisible's invisibility gate reads cloak+0xAC (fully-cloaked flag)."
  - claim: "ComputeSubsystemIntegrityHash slot 4 (container+0x4C == ship+0x2C8) folds property+0x4C (BaseSensorRange); dead in MP"
    address: 0x005B5EB0
    function: ComputeSubsystemIntegrityHash
    confidence: high
    note: "Confirmed: exactly one extra float beyond the base-subsystem fold, at property+0x4C — the same offset GetSensorRange loads. The container aliases ship+0x27C, so +0x4C resolves to ship+0x2C8. Hash remains dead in MP per subsystem-integrity-hash.md (mutually exclusive sender/receiver gates)."
companions:
  - docs/gameplay/hull-subsystem.md
  - docs/gameplay/power-system.md
  - docs/gameplay/cloaking-state-machine.md
  - docs/protocol/subsystem-integrity-hash.md
  - docs/protocol/stateupdate-subsystem-wire-format.md
  - docs/engine/rtti-class-catalog.md
---

# SensorSubsystem (ship+0x2C8) — Reverse Engineering Analysis

> [!WARNING]
> **This document was rewritten on 2026-07-14 after a four-agent adversarial re-audit against `reference/decompiled/` and raw PE disassembly.** The prior version was marked `status: verified` under the v5 campaign and was nevertheless wrong in every major section. If you have cited it — particularly its event IDs, its `IsObjectVisible` algorithm, or its instance field table — re-check against the [Corrections Applied](#corrections-applied) table at the bottom. This is a second data point for the [v5 blind spot](../gameplay/v5-validation-status.md): v5 docs are reliable on *addresses* and unreliable on *semantics and completeness*.

> [!NOTE]
> **SensorSubsystem** (class `0x8023` = `CT_SENSOR_SUBSYSTEM`, at `ship+0x2C8`) decides what the **local player** can see. Effective range is `BaseSensorRange × NormalPowerPercentage × ConditionPercentage`. Visibility is gated by cloak, by Set membership, by **nebula interference**, and by a **>120% power-boost override that reveals everything in the Set**. Deployed **probes** extend vision recursively. None of it is replicated: the sensor contact/identification layer is scheduled on exactly one instance — the player's ship — and **does not run at all on a dedicated server**.

---

## Overview

SensorSubsystem answers one question — *can my ship see that object?* — and maintains the contact bookkeeping that drives the HUD, the sensor/science menus, and mission scripts.

Three things about it are structurally surprising, and all three were missed by the previous pass:

1. **It is player-centric, not per-ship.** Every ship in the game *has* a SensorSubsystem, and any of them will answer a range or visibility query on demand. But the recurring **scan sweep**, the **contact lists**, and the **identification** machinery all live on a single global manager singleton (`0x0098C000`) driven by exactly one instance: the local player's. NPC sensor subsystems are inert data holders. On a dedicated server with no local player ship, the whole layer is a no-op.
2. **Probes are a first-class range extension.** The list at `instance+0xAC..+0xBC` is not a cache of visible objects — it is a list of deployed probe **object IDs**, and `IsObjectVisible` recurses into *each probe's own SensorSubsystem*. A probe parked near the enemy gives you vision as if you were standing there.
3. **Sensors have an over-boost escape hatch.** Push sensor power above **120%** and, absent nebula interference, every object in the Set becomes visible regardless of distance. This is a real, shipped gameplay rule and it is nowhere in the prior documentation.

---

## Class Identity

| Attribute | Value | Evidence |
|---|---|---|
| Class name | `SensorSubsystem` | Six vtable-owned handler strings at `0x008E5130`–`0x008E51EC`; `CT_SENSOR_SUBSYSTEM` in the Appc constant table |
| Class ID | `0x8023` | `GetTypeID` at `0x00566D70`, byte-confirmed |
| vtable | `0x00892EAC` | Written by the ctor |
| IsA chain | `0x8023` → `0x801C` PoweredSubsystem → `0x801B` ShipSubsystem → **`0x102` TGEventHandlerObject** → `4` TGTemplatedAttrObject → `3` TGAttrObject → `2` TGObject | IsA ladder at `0x00566D80`; corroborated by SWIG ancestor annotations |
| Property class | `0x8139` (`CT_SENSOR_PROPERTY`) | `Ship_SetupProperties` switch case |
| Instance size | `0xCC` (204) | `push 0xCC` at `0x005B429B`; scalar dtor frees `0xCC` |
| Ship slot | `ship+0x2C8` | `Ship_SetupProperties` stores the ctor result there |

> **The IsA chain does not contain `DamageableObject`.** The prior doc read the `0x102` tail as DamageableObject. It is **TGEventHandlerObject** — which is exactly why a subsystem can receive events at all. `CT_DAMAGEABLE_OBJECT` is a real class (`0x8007`) but it is not an ancestor of any subsystem.

### Constructor (0x00566D10) — misname correction, retained

The ctor was at some point misnamed `CloakingSubsystem_Ctor` in the Ghidra DB. That correction still stands and is now over-determined: `swig_new_SensorSubsystem` calls `0x00566D10`, the allocation is `0xCC`, and the vtable it writes yields type ID `0x8023`. The **real** CloakingSubsystem ctor is `0x0055E2B0` (vtable `0x00892C04`, type ID `0x8024`, allocation `0xBC`, `SetupProperties` case `0x813A`, ship slot `0x2DC`).

The ctor chains to the PoweredSubsystem base ctor (`0x00562240`), writes the vtable, writes `2` to `+0xC0`, and zero-fills eight fields (`+0xA8`, `+0xAC`, `+0xB0`, `+0xB4`, `+0xB8`, `+0xBC`, `+0xC4`, `+0xC8`).

---

## Field Layout

### Inherited — PoweredSubsystem / ShipSubsystem

Every row below is settled by a SWIG accessor, which per project policy is ground truth (derived from the PyMethodDef table). **Three of these were wrong in the prior doc.**

| Offset | Shipped name (SWIG) | Meaning | Accessor |
|---|---|---|---|
| +0x18 | `Property` | Pointer to the CT_SENSOR_PROPERTY | `swig_SensorSubsystem_GetProperty` 0x00619F10 |
| +0x30 | `Condition` | Absolute current HP (float) | `swig_ShipSubsystem_GetCondition` 0x0060CF90 |
| +0x34 | **`ConditionPercentage`** | HP **ratio** 0..1 — **NOT max condition** | `swig_ShipSubsystem_GetConditionPercentage` 0x0060D070 |
| +0x88 | `PowerReceived` | Power actually delivered this tick | 0x0060E880 |
| +0x8C | `PowerWanted` | Power demanded this tick | 0x0060E680 |
| +0x90 | `PowerPercentageWanted` | The player's slider, 0.0–1.25 — **this is the value on the wire** | 0x0060E590 |
| +0x94 | **`PowerPercentage`** | = received / wanted (power-system.md calls this `efficiency`) | 0x0060E8F0 |
| +0x98 | **`NormalPowerPercentage`** | = received / full-power (power-system.md calls this `conditionRatio`) — **this is the factor `GetSensorRange` uses** | 0x0060E960 |
| +0x9C | `IsOn` | bool byte, init 1 | 0x0060EB50 |
| +0xA0 | `PowerSource` | | 0x0060E7E0 |

Two naming systems describe `+0x94`/`+0x98`: the **shipped SWIG names** above, and the **derived semantics** in [power-system.md](power-system.md) (`efficiency` = received/wanted; `conditionRatio` = received/full). They are the same fields. The distinction matters here: a sensor throttled to 20% that receives its full 20% has `PowerPercentage` = 1.0 but `NormalPowerPercentage` = 0.2 — and **range scales by the latter**, which is the "am I at full strength" ratio. Conflating them is an easy reimplementation bug.

> **Max condition is not an instance field.** It lives at **`property+0x20`** and is fetched through `GetMaxCondition` (`0x0056C310`, falling back to `1.0f` when the property pointer is NULL). `SetCondition` (`0x0056C470`) maintains the invariant `+0x34 = +0x30 / GetMaxCondition()`. The project-wide claim that "subsystem `+0x34` = max condition" is **wrong** and warrants a cascade correction wherever it appears.

### Sensor-specific (0xA8–0xC8)

| Offset | Field | Notes |
|---|---|---|
| +0xA8 | **cachedSensorRange** (float) | Last computed range. `Update` (`0x005670B0`) recomputes and compares; the change edge is the natural source of `ET_SENSORS_RANGE_CHANGED`. Also read by the manager's sweep as the sensors-alive gate. |
| +0xAC | probeCount (int) | Incremented by `AddProbe`, decremented when a dead probe is garbage-collected |
| +0xB0 | probeList **head** | Node = `{objectID, next, prev}` — **object IDs, not pointers** |
| +0xB4 | probeList **tail** | `AddProbe` appends here |
| +0xB8 | node **freelist** head | Evicted nodes are pushed here. Nothing ever pops it and the dtor does not walk it — insertion allocates fresh from the global TG node allocator. It is effectively a leak/graveyard, not a reuse pool. |
| +0xBC | node-block list head | A **second** list, with a different node convention, and the one the destructor actually frees |
| +0xC0 | *(write-only)* | Ctor writes `2`; **zero readers anywhere in the class**. `powerMode` is not a defensible name — `+0xC0` is past the end of PoweredSubsystem (sizeof `0xA8`), so the base cannot read it either. |
| +0xC4 | TG handle | A timer/callback handle; the dtor releases it via `0x006DC470` if non-NULL. Written by the periodic-scan scheduler. |
| +0xC8 | **`NumProbes`** (int) | Live counter. `swig_SensorSubsystem_GetNumProbes` (0x0061A280) / `SetNumProbes` (0x0061A2E0) read/write instance offset 200 = `0xC8`. Seeded from `property+0x50` (`MaxProbes`) by `SetProperty`. |

The instance is `0xCC` bytes, so the last valid dword is `+0xC8`. (The prior doc's table listed a field *at* `+0xCC`, which is off the end of the object.)

---

## SensorProperty (CT_SENSOR_PROPERTY = 0x8139)

Hierarchy: `SensorProperty` → `PoweredSubsystemProperty` → `SubsystemProperty` → `TGModelProperty` → `TGObject`. Only two fields are its own.

| Offset | Type | Field | Accessor |
|---|---|---|---|
| +0x20 | float | **MaxCondition** | `swig_SubsystemProperty_GetMaxCondition` 0x0063A630 |
| +0x24 | bool | Critical | 0x0063A6A0 |
| +0x25 | bool | Targetable | 0x0063A720 |
| +0x26 | bool | Primary | 0x0063A7A0 |
| +0x28..+0x30 | vec3 | Position | 0x0063ACF0 |
| +0x3C | float | RepairComplexity | 0x0063A820 |
| +0x40 | float | **DisabledPercentage** — the `IsDisabled` threshold | 0x0063A890 |
| +0x44 | float | Radius | 0x0063A900 |
| +0x48 | float | NormalPowerPerSecond | 0x0063B240 |
| **+0x4C** | float | **BaseSensorRange** | `swig_SensorProperty_GetBaseSensorRange` **0x00643590** |
| **+0x50** | int | **MaxProbes** | `swig_SensorProperty_GetMaxProbes` **0x00643680** |

---

## Methods

### `GetSensorRange` @ 0x00567190

Returns **0.0** if the subsystem is *disabled* (condition percentage below `property+0x40`, checked recursively over child subsystems by `0x0056C350`) **or** if `IsOn` (`+0x9C`) is clear. Otherwise:

**`range = BaseSensorRange (property+0x4C) × NormalPowerPercentage (+0x98) × ConditionPercentage (+0x34)`**

A power-starved sensor and a battle-damaged sensor both shrink range proportionally; either one at zero collapses it. Note that `NormalPowerPercentage` can exceed 1.0 when the player over-boosts the sensor slider — which is what makes the >1.2 rule below reachable.

### `GetIdentificationTime` @ 0x005671C0

Returns a hard-coded **4.0 seconds**. This is the object-identification dwell time — how long a contact must be held before it resolves from an unknown blip into a named, identified target. It is Python-exposed and has two live callers: the scan-action builder spaces successive scan actions by it, and the identify scheduler arms the completion event at `gameTime + 4.0s`.

> The prior doc identified this function as `GetBaseSensorRange` and called it "likely dead". Both halves were wrong. The real `GetBaseSensorRange` has **no standalone body** — the compiler inlined the one-line property read directly into its SWIG wrapper (`0x00619FF0`), which is precisely the kind of function that looks "missing" and invites a misattribution to the neighbouring address.

### `IsObjectVisible` @ 0x005671D0

The visibility decision. Evaluated in order:

1. **Health/power gate.** Disabled or switched off → not visible.
2. **Cloak gate.** If the target casts to a ship, owns a CloakingSubsystem at `+0x2DC`, and that device's fully-cloaked flag (`cloak+0xAC`) is set → **not visible**, regardless of anything else.
3. **Set gate.** The owner ship's containing-Set pointer (`+0x20`) must equal the target's. Different Set → not visible. *(This is a Set-membership test, not a faction test — the prior doc's "faction/group match" does not exist.)*
4. **Nebula interference.** Enumerate every `CT_NEBULA` (`0x800E`) object in the Set and test whether the **owner ship** or the **target** is inside one. The result is a single boolean: *sensors are jammed*.
5. **Over-boost override.** If `NormalPowerPercentage > 1.2` **and** there is no nebula interference → **visible**, unconditionally, at any range. Over-boosted sensors reveal the entire Set.
6. **Range check.** Delegate to `IsObjectFar(target)` — the actual distance test. In range → visible.
7. **Probe delegation.** Walk the probe list; resolve each probe ID to a live object (garbage-collecting dead ones); **recursively call `IsObjectVisible` on the probe's own SensorSubsystem**. If any probe can see the target → visible.
8. **Fallback.** If sensors are nebula-jammed → not visible. Otherwise return `IsObjectKnown(target)` — i.e. a previously identified contact stays on the board even after it drops out of range.

### `IsObjectNear` @ 0x00567440 · `IsObjectFar` @ 0x00567640

The two range bands. Both check same-Set membership, compute the Euclidean distance between the owner's and target's world locations, and compare — `IsObjectNear` against **half** the sensor range, `IsObjectFar` against the **full** sensor range. Both also fall back to walking the probe list, so a probe can put a target in your "near" band. Both return TRUE when the object is *within* the band (the names read as predicates on proximity, not on remoteness).

These two are what drive the `ET_SENSORS_SHIP_NEAR_PROXIMITY` / `ET_SENSORS_SHIP_FAR_PROXIMITY` transitions.

### `SetProperty` @ 0x00567080 (vtable +0x60)

Calls `ShipSubsystem::SetProperty` (`0x0056BDC0`), which stores the property pointer at `+0x18` and sets condition to max. Then it **type-checks the property** (`SensorProperty::Cast`, `0x0068F360`, an `IsA(0x8139)`) and only on a successful cast copies `property+0x50` (`MaxProbes`) into `instance+0xC8` (`NumProbes`). **A property of the wrong class silently leaves the probe count untouched** — worth knowing when debugging a modded ship whose probes don't work.

### Other recovered methods

| Address | Method | Role |
|---|---|---|
| 0x00567010 | `AddProbe(objectID)` | Appends an ID node to the probe list, bumps the count |
| 0x005670B0 | `Update(float)` | vtable +0x64. Runs the PoweredSubsystem update, recomputes range, compares against the `+0xA8` cache |
| 0x00567830 | `IsObjectKnown(obj)` | Player-ship only; delegates to the global contact manager |
| 0x00567880 | `IdentifyObject(obj)` | Player-ship only; schedules a deferred identification |
| 0x005678B0 | `ForceObjectIdentified(obj)` | Immediate identification, bypassing the dwell time |
| 0x00567960 | `ScanAllObjects()` | Builds a Python scan-action chain, spaced by the 4.0s identification time; skips self, already-known objects, and asteroid-model objects that aren't ships |
| 0x00566E50 | destructor | Frees probe nodes and node blocks, releases the `+0xC4` TG handle |
| 0x00568190 / 0x00568210 | Save / Load binary | Serializes `+0xA8`, the probe count, every probe ID, and `+0xC4` |

> **Four of this class's methods have no Ghidra function object** (`SetProperty`, `Update`, and the save/load pair) — they are reachable only through the `.rdata` vtable, which Ghidra auto-analysis does not follow. They disassemble cleanly from the PE. An MCP "no function found" on any of them is a tooling artifact, not evidence of absent code. This single class contributes four more data points to the force-disassemble-vtable-targets tooling recommendation in CLAUDE.md.

---

## The Global Contact Manager (0x0098C000)

Everything about *contacts* — proximity bands, identification, sensor memory — lives on a singleton, not on the subsystem. **Every entry point into it is gated on `GetParentShip() == GetPlayerShip()`.**

| Address | Role |
|---|---|
| 0x005683A0 / 0x00568400 | ctor / dtor |
| 0x00568520 | **The sweep.** Runs once per periodic-scan tick |
| 0x005685B0 | Per-target contact evaluation |
| 0x00568AD0 | Schedules a deferred identification |
| 0x00568C00 / 0x00568EB0 | Commit an identification / drop the pending record |
| 0x00568D40 / 0x00568E40 | Purge a departing ship / wipe the manager |
| 0x00568F40 | `IsObjectKnown` backing store |

**The sweep** bails immediately if there is no local player ship, no SensorSubsystem on it, or no containing Set. It then gates on the player's sensor being alive (via the `+0xA8` / power state), enumerates every `CT_PHYSICS_OBJECT` (`0x8006`) in the Set through `Set::GetClassObjectList`, and evaluates each non-player object.

**Per-target evaluation** maintains two membership lists inside the singleton — a **near** list and a **far** list, keyed by object ID — and diffs the current `IsObjectNear` / `IsObjectFar` / `IsObjectKnown` predicates against membership:

- Crossing into or out of the near band → fire `ET_SENSORS_SHIP_NEAR_PROXIMITY` (`0x800089`), with an **entered-vs-left boolean carried in the event** (a bit at `event+0x19`).
- Crossing into or out of the far band → fire `ET_SENSORS_SHIP_FAR_PROXIMITY` (`0x80008A`), same entered/left bit.
- In the near band and not yet identified → schedule an identification: build an event carrying the target's object ID, arm it for `gameTime + 4.0s`, and park it on a pending list. When it fires, `HandleShipIdentified` resolves the ID, commits the contact to the identified set, and drops the pending record.

Decloak and set-entry are additional triggers into the same machinery: `HandleShipDecloaked` re-runs the near check and can force an immediate identify; `HandleEnterSet` evaluates an arriving ship once; `HandleExitSet` purges a departing ship, and if the *player* left, wipes the singleton.

---

## Event Layer

Six handlers are registered by `0x00566F50` into the **global callback-name registry** (`0x0097F838`). These calls bind a *name to a function pointer* — they do not bind an event. Actual event binding happens later, by name. `0x006DA130` registers member (thiscall) handlers; `0x006DA160` registers the one static (cdecl) handler.

| Handler | Address | Bound event | Notes |
|---|---|---|---|
| `HandleSetPlayer` | **0x00567CF0** | `0x80000E` `ET_SET_PLAYER` | The only **static/cdecl** handler — global, no owning object. Rebinds the four per-instance handlers onto the new player's SensorSubsystem, unbinds them from the old one, and **seeds the first periodic-scan timer**. |
| `HandleEnterSet` | 0x00567F60 | `0x80005D` `ET_ENTERED_SET` | Evaluates the arriving ship once |
| `HandleExitSet` | **0x00567FF0** | `0x80005F` `ET_EXITED_SET` | Purges the departing ship |
| `HandleShipIdentified` | 0x00568080 | `0x800088` `ET_SENSORS_SHIP_IDENTIFIED` | Consumes the deferred identify event |
| `HandleShipDecloaked` | 0x00568040 | `0x80007A` **`ET_DECLOAK_COMPLETED`** | There is **no** sensor-specific decloak event |
| `HandlePeriodicScanEvent` | 0x005680C0 | `0x80008B` `ET_SENSORS_PERIODIC_SCAN` | Runs the sweep, then reschedules itself |

### Sensor event IDs — corrected

Recovered byte-for-byte from the Appc constant table in `.data`, and independently corroborated by the declaration order in `reference/scripts/App.py` (lines 12969–12973).

| ID | Name | Prior doc said |
|---|---|---|
| `0x800087` | `ET_SENSORS_RANGE_CHANGED` | ❌ 0x800088 |
| `0x800088` | `ET_SENSORS_SHIP_IDENTIFIED` | ❌ 0x800085 |
| `0x800089` | `ET_SENSORS_SHIP_NEAR_PROXIMITY` | ❌ 0x800086 |
| `0x80008A` | `ET_SENSORS_SHIP_FAR_PROXIMITY` | ❌ 0x800087 |
| `0x80008B` | `ET_SENSORS_PERIODIC_SCAN` | ✅ correct |

> **The prior doc's four sensor event IDs were shifted by three.** `0x800085` is `ET_TRACTOR_TARGET_DOCKED` and `0x800086` is `ET_TORPEDO_START_HOMING` — they belong to the tractor and torpedo systems. Any code or doc that fired on the old constants was listening to the wrong systems entirely.

### The periodic scan

`HandlePeriodicScanEvent` runs the global sweep, then rebuilds its own next tick: it allocates a TGEvent (type `0x80008B`, source and destination both the player's sensor), allocates a timer record, reads the current game time from the **UtopiaApp singleton** (`0x009A09D0`, `+0x90`), adds the interval, stores the timer handle at `instance+0xC4`, and enqueues on the timed-event queue (`0x0097F898`). The identical sequence appears inline in `HandleSetPlayer`, which is what seeds the very first tick.

**The interval is 1.0 second**, hard-coded at `0x008E50F4` (`00 00 80 3F`), with exactly two references in the whole binary — the seed and the reschedule. There is no data-table override. *(This closes the prior doc's OQ-2.)*

---

## Wire Format (StateUpdate flag 0x20)

SensorSubsystem does **not** override `WriteState` — no serializer exists anywhere in its code block. It inherits `PoweredSubsystem::WriteState` (vtable `+0x70` → `0x00562960`), with the symmetric reader at `0x005629D0` (vtable `+0x74`).

Emitted per subsystem visit:

| Field | Encoding |
|---|---|
| condition | 1 byte = `ftol((Condition / GetMaxCondition()) * 255.0)` |
| hasPowerData | 1 bit |
| powerPctWanted | 1 byte = `ftol(PowerPercentageWanted × 100.0)`, **only if the bit is set** |

Numerically the condition byte equals `ConditionPercentage × 255`, but the **divisor in the code is `GetMaxCondition()` (`property+0x20`, falling back to 1.0f)** — not the instance's `+0x34`, as the prior doc printed. The reader rescales by 1/255 and multiplies back by max condition.

**Byte counts** (the prior doc's were wrong): the `hasPowerData` bit occupies its own bit-group byte, because the surrounding byte writes break every bit group.

- Ship **owned by the recipient**: **2 bytes** — `[condition][0x20]`
- Any **other** ship: **3 bytes** — `[condition][0x21][powerPct]`

### The power bit is a per-recipient test, not an own-ship test

This is the correction that matters most for OpenBC. The flag handed to `WriteState` is computed in `Ship_WriteStateUpdate` (`0x005B17F0`) as:

> **set iff (this ship's owner == the peer we are currently serializing for) AND we are the host**

and `WriteState` emits the power byte when that flag is **clear**. So the host **sends power data for every ship except the recipient's own**. The same predicate also suppresses the position/orientation dirty bits for that peer's own ship — it is the general *don't echo the owner their own state* gate, consistent with client-authoritative movement. A client never reaches this code at all (clients send WPN, the host sends SUB).

Reading the bit as "own ship vs remote" will lead a reimplementer to test *"is this the server's ship"*, which is a different and wrong predicate.

### Two details the prior doc omitted

- **Staleness guard.** The reader keeps a per-subsystem timestamp at `+0x84` and **drops out-of-order StateUpdates**. The power byte is applied only if the incoming timestamp is newer.
- **`ConditionPercentage` (`+0x34`) is never refreshed from the wire.** The reader writes only the absolute condition (`+0x30`); the ratio at `+0x34` — the very multiplier `GetSensorRange` reads — is maintained purely by the receiver's local damage simulation. This is a plausible source of client/host sensor-range divergence.
- **Child recursion exists, and runs first.** `ShipSubsystem::WriteState` loops over child subsystems *before* the power bit is written. It emits nothing here only because `Ship_LinkAllSubsystemsToParents` (`0x005B3E20`) **flattens** the hardpoint tree into the top-level list before the first StateUpdate, leaving every node with zero children. That is a general fact about all subsystems, not a property of sensors.

---

## Multiplayer Authority

**No sensor state, sensor event, or visibility decision is carried by any opcode.** The multiplayer corpus contains zero references to sensors, visibility, class `0x8023`, ship slot `0x2C8`, or any event ID in the sensor range. `IsObjectVisible`'s only callers are the HUD/UI and local game code. Each machine runs its own sensor logic against replicated ship state.

That is strong argument-from-absence plus a positive call-graph argument — it is **not** proof that two clients reach different conclusions. Divergence requires the *inputs* (`+0x34`, `+0x98`, the cloak flag) to actually differ, which the `+0x34` gap above makes plausible but does not demonstrate.

**Cloaked ships are still fully replicated.** There is no cloak gate anywhere in the serialization path — the cloak device is read only to *emit* its status bit (dirty flag `0x40`). A cloaked ship's position, speed, and subsystem health keep flowing to every client. Concealment is entirely a client-side render/HUD decision, which means **BC's cloak is not anti-cheat-safe**: a modified client can see cloaked ships. Note also the two-field distinction — the wire carries the cloak device's *status* byte (`cloak+0x9C`), while `IsObjectVisible`'s invisibility gate reads the *fully-cloaked* flag (`cloak+0xAC`).

**Integrity hash.** Slot 4 of `ComputeSubsystemIntegrityHash` (`0x005B5EB0`) resolves to `ship+0x2C8` and folds exactly one extra float beyond the base-subsystem fold: `property+0x4C`, `BaseSensorRange`. The hash remains **dead in MP**, so a mod-induced range mismatch will not trigger a kick — it will silently diverge gameplay.

---

## OpenBC Implications

- **A dedicated server does not need a sensor implementation at all.** The scan sweep, the contact lists, the proximity events, and the identification machinery are all gated on there being a local player ship. With none, they are no-ops. Sensor *range* and *visibility* remain queryable, but nothing calls them.
- **Do not replicate `NormalPowerPercentage` (`+0x98`).** The wire byte sets `PowerPercentageWanted` (`+0x90`) — the *demand*. The multiplier that actually feeds `GetSensorRange` is `+0x98`, which the receiver **re-derives locally** from its own power-distribution tick. A server that ships `+0x98` directly, or a client that treats the wire byte as the effective multiplier, will diverge from stock.
- **Get the power bit's predicate right.** It is `NOT (IsHost AND ship.owner == destinationPeer)` — evaluated **per recipient**, on the host. Budget 2 bytes for the recipient's own ship and 3 for every other ship.
- **`BaseSensorRange` must match across participants**, and nothing enforces it. It is baked into `CT_SENSOR_PROPERTY`; the integrity hash that would have caught a mismatch is dead in MP. A modded ship with a different base range produces silent, un-diagnosable divergence in what each client can see.
- **Cloak is client-enforced.** If OpenBC wants cheat-resistant cloak, it must add server-side culling that stock BC does not have — a deliberate protocol divergence, not a bug fix.
- **The >120% power-boost reveal and nebula interference are real rules.** Any clean-room sensor implementation that omits them will visibly mismatch stock behavior.

---

## Corrections Applied (2026-07-14)

| Area | Prior claim | Corrected |
|---|---|---|
| IsA chain | `0x102` = DamageableObject; 4 IDs | `0x102` = **TGEventHandlerObject**; **7** IDs |
| `+0x34` | max condition | **ConditionPercentage** (0..1). Max condition is `property+0x20` |
| `+0x94` / `+0x98` | isMaster / PowerPercentage | **PowerPercentage** / **NormalPowerPercentage** (doc was shifted one slot) |
| `+0xAC..+0xBC` | "visible-object list" | **Probe list** (object IDs); `+0xBC` is a second list the dtor frees |
| `+0xC0` | `powerMode = 2` | Write-only; **zero readers**. Not a power field |
| `+0xC8` | cached `property+0x50` | Live **`NumProbes`** counter, seeded from MaxProbes |
| `+0xCC` | listed as a field | **Off the end of the object** (sizeof = 0xCC) |
| `0x005671C0` | `GetBaseSensorRange`, returns 4.0f, "likely dead" | **`GetIdentificationTime`** — 4.0s dwell time, two live callers. Real `GetBaseSensorRange` is **inlined** into its SWIG wrapper |
| `IsObjectVisible` | faction/group match; `0x800E` retry-budget loop; distance walk over `+0xB0` | **Set-membership** test; `0x800E` = **CT_NEBULA** enumeration (interference); `+0xB0` walk is **recursive probe delegation**. Plus an undocumented **>1.2 power-boost reveal** |
| Handler addresses | HandleSetPlayer 0x00567CD0; ExitSet aliased onto Decloaked | HandleSetPlayer **0x00567CF0**; HandleExitSet **0x00567FF0** (distinct functions) |
| Sensor event IDs | 0x800085/86/87/88 | **0x800088/89/8A/87** — prior values were **shifted by three** and collided with tractor/torpedo events |
| Decloak event | `ET_SENSORS_*` decloak | Generic **`0x80007A ET_DECLOAK_COMPLETED`**; no sensor-specific decloak event exists |
| Periodic scan | "per-NPC scan tick" | Scheduled on **exactly one instance** (the player's); sweeps a global singleton |
| Scan interval (OQ-2) | unknown | **1.0 second**, hard-coded |
| Condition byte | divisor `+0x34` | divisor **`GetMaxCondition()`** = `property+0x20` |
| Power bit | own-ship vs remote | **Per-recipient** test on the host |
| Byte counts | 1 byte / 2 bytes + straddled bit | **2 bytes** / **3 bytes** |
| Client-local claim | `confidence: high` | **`confidence: medium`** — "not replicated", not "proven divergent" |

---

## Open Questions

- ~~**OQ-1**~~ — **CLOSED by [hull-subsystem.md](hull-subsystem.md) § ReadState bypass.** `ReadState` writes `+0x30` **directly, bypassing `SetCondition`**, so on a receiving client the cached ratio at `+0x34` is genuinely **stale** — and no damage event fires from the wire. Both are refreshed on the subsystem's next `Update` tick (up to a third of a second later). For sensors this means **a client's effective sensor range lags wire-driven damage by up to one Update tick**, and any UI hung off the damage event misses network-driven sensor damage entirely. The divergence is transient, not permanent.
- **OQ-2** — The manager's sweep gates on a "sensors alive" edge flag whose polarity reads inverted (the first tick after sensors die appears to be skipped, while subsequent dead-sensor ticks do sweep and drop every contact). Determine whether this is a shipped bug or a deliberate one-tick grace period.
- **OQ-3** — The `+0xB8` node freelist is written but never read, and the destructor does not walk it. Confirm this is a genuine (small, bounded) leak rather than a reuse path we have not found.
- **OQ-4** — The full `CT_*` class-ID table (190 IDs, `0x8001`–`0x8147`) was recovered byte-for-byte from the Appc constant records during this audit and is a **better oracle for game-class IDs than the RTTI catalog**. It should be extracted into `docs/engine/class-type-ids.md`. Several IDs it settles are already load-bearing elsewhere (`0x8006` CT_PHYSICS_OBJECT, `0x8008` CT_SHIP, `0x8009` CT_TORPEDO, `0x800E` CT_NEBULA, `0x8016` CT_CHARACTER).

---

## Related Documents

- [power-system.md](power-system.md) — PoweredSubsystem parent; the `+0x94` vs `+0x98` distinction is load-bearing for `GetSensorRange`
- [hull-subsystem.md](hull-subsystem.md) — Sibling subsystem at `ship+0x2C4`
- [cloaking-state-machine.md](cloaking-state-machine.md) — CloakDevice at `ship+0x2DC`; `+0xAC` is the flag `IsObjectVisible` reads, `+0x9C` is the one on the wire
- [docs/protocol/stateupdate-subsystem-wire-format.md](../protocol/stateupdate-subsystem-wire-format.md) — Round-robin subsystem encoding
- [docs/protocol/subsystem-integrity-hash.md](../protocol/subsystem-integrity-hash.md) — Slot 4 folds `property+0x4C`; dead in MP
- [docs/engine/rtti-class-catalog.md](../engine/rtti-class-catalog.md) — Class IDs (see OQ-4 for a better oracle)
