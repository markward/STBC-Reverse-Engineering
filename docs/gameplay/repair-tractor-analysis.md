> [docs](../README.md) / [gameplay](README.md) / repair-tractor-analysis.md

---
title: Repair System & Tractor Beam Mechanics — Reverse Engineering Analysis
type: reference + explanation
audience: re-engineer
validated: 2026-05-28
reaudited: 2026-07-13
methodology: FUNCTION_DOC_WORKFLOW_V5
binary:
  name: stbc.exe
  size: 6182400
  base: 0x00400000
status: partial
evidence:
  # ---- REPAIR ----
  - claim: "RepairSubsystem: vtable 0x00892e24, size 0xC0, RTTI type ID 0x8029"
    address: 0x00565190
    function: RepairSubsystem__ScalarDeletingDtor
    confidence: high
    note: "Deleting dtor frees 0xC0. Ctor 0x00565090 stores the vtable. Cast helper 0x00565060 tests IsA(0x8029); class factory registered with 0x8029."
  - claim: "RepairSubsystem::Update at 0x005652A0 IS NOT PRESENT IN THE DECOMPILED CORPUS"
    address: 0x005652a0
    function: null
    confidence: high
    note: "RE-AUDIT 2026-07-13. Function-entry enumeration jumps 0x005651C0 -> 0x00565520; ~0x360 bytes of code were never promoted to a function by Ghidra. Everything that lives ONLY inside Update — the repair rate formula, the per-tick host gate, the ET_REPAIR_COMPLETED / ET_REPAIR_CANNOT_BE_COMPLETED post sites — is UNVERIFIABLE from this corpus. The prior 'byte-confirmed' tag is WITHDRAWN."
  - claim: "Repair rate formula (MaxRepairPoints * conditionPct * dt / min(queueCount, NumRepairTeams) / RepairComplexity) is UNVERIFIED"
    address: null
    function: null
    confidence: low
    note: "RE-AUDIT 2026-07-13. Sourced from an out-of-band objdump pass, not reproducible here. Only the '/ RepairComplexity' term is independently proven (see next row). Do not treat as spec."
  - claim: "RepairComplexity is a DIVISOR on repair points — proven independently of Update"
    address: 0x0056bd90
    function: ShipSubsystem__Repair
    confidence: high
    note: "Repair() adds repairPoints/RepairComplexity to condition. The algebraic inverse GetRepairPointsNeeded (SWIG wrapper 0x0060d1c0) computes (maxCondition - condition) * RepairComplexity. Two independent anchors; survives the loss of 0x005652A0."
  - claim: "The HEAD N entries of the repair queue are the active repair slots (N = NumRepairTeams)"
    address: 0x00565890
    function: RepairSubsystem__IsBeingRepaired
    confidence: high
    note: "IsBeingRepaired bounds its walk by property+0x50. EngRepairPane::Update (0x005512e0) independently renders exactly NumRepairTeams rows from the head of the same list."
  - claim: "AddSubsystem (0x00565520): no max queue size; duplicates rejected (returns 0); requires condition (+0x30) > 0"
    address: 0x00565520
    function: RepairSubsystem__AddSubsystem
    confidence: high
  - claim: "Refusing a destroyed subsystem posts NO event, makes a local-player-only UI call, and RETURNS SUCCESS (1)"
    address: 0x00565520
    function: RepairSubsystem__AddSubsystem
    confidence: high
    note: "CORRECTION 2026-07-13. Only the duplicate case returns 0."
  - claim: "AddToRepairList (0x00565900) posts network event 0x008000DF only when GameLive AND IsHost — an AND, gating a NETWORK EMIT, not the repair"
    address: 0x00565900
    function: RepairSubsystem__AddToRepairList
    confidence: high
    note: "CORRECTION 2026-07-13. Prior docs read this as a gameplay gate ('host or not-multiplayer') and inverted it. The queue insert happens unconditionally BEFORE the gate."
  - claim: "AddToRepairList takes TWO args: (ShipSubsystem*, int bPostEvent=1). HandleSubsystemRebuilt passes 0 for a silent re-queue."
    address: 0x00565900
    function: RepairSubsystem__AddToRepairList
    confidence: medium
    note: "SWIG wrapper 0x0061b0d0 parses 'OO|i' with the int defaulting to 1. Ghidra's 1-param signature is arg-loss. Semantics of arg2 inferred, not byte-proven."
  - claim: "ShipSubsystem+0x44 is the Invincible flag, NOT isDisabled"
    address: 0x0056c050
    function: ShipSubsystem__SetInvincible
    confidence: high
    note: "CORRECTION 2026-07-13. SetInvincible (SWIG 0x0060dee0) writes +0x44 and recurses into children. 'IsDisabled' is never stored — it is computed on demand by 0x0056c350."
  - claim: "The repair queue is a chunk-pooled doubly-linked list: 12-byte nodes {data,next,prev}, grow=2"
    address: 0x00486be0
    function: PoolAllocNode
    confidence: high
    note: "Control block at RepairSubsystem+0xA8: count/head/tail/free-list/chunk-list/grow. Remover is 0x005666e0."
  - claim: "0x00565D40 is a HANDLER-NAME REGISTRATION routine, not HandleHitEvent. The real HandleHitEvent is 0x005658D0."
    address: 0x00565d40
    function: RepairSubsystem__RegisterHandlerNames
    confidence: high
    note: "CORRECTION 2026-07-13. 0x005658D0 body is itself inside a corpus hole."
  # ---- TRACTOR ----
  - claim: "TractorBeamSystem: vtable 0x00893794, size 0x100, RTTI type ID 0x8021; ctor 0x00582080 sets mode=1 (TBS_TOW) and +0xA0=1"
    address: 0x00582170
    function: TractorBeamSystem__ScalarDeletingDtor
    confidence: high
  - claim: "TractorBeamProjector: vtable 0x008936f0, size 0x100, RTTI type ID 0x802E"
    address: 0x0057ed80
    function: TractorBeamProjector__ScalarDeletingDtor
    confidence: high
  - claim: "TractorBeamSystem::Update at 0x00582460 IS NOT PRESENT IN THE DECOMPILED CORPUS"
    address: 0x00582460
    function: null
    confidence: high
    note: "RE-AUDIT 2026-07-13. Entry points run 0x00582430 -> 0x00582490. Same Ghidra-hole failure as the repair-side twin. Its described behavior is CORROBORATED INDIRECTLY — SumProjectorMaxDamage (0x00582280) has zero callers in the corpus, and system+0xF8 is written nowhere but the ctor, so something in the hole must call it. Plausible, not verified. The prior 'completeness 70 / byte-confirmed' tag is WITHDRAWN."
  - claim: "Mode dispatch lives in the PROJECTOR tick (0x0057f8c0), switching on TractorBeamSystem+0xF4. Six modes, FIVE handlers — TOW(1) and DOCK_STAGE_1(4) share 0x0057ff60."
    address: 0x0057f8c0
    function: TractorBeamProjector__FireTick
    confidence: high
    note: "Names anchored in the SWIG enum TBS_HOLD..TBS_DOCK_STAGE_2. Switch default is a pass-through no-op."
  - claim: "ComputeTractorForce (0x00580f50) returns an IMPULSE (force*deltaTime), not a force"
    address: 0x00580f50
    function: ComputeTractorForce
    confidence: high
    note: "force = MaxDamage * sysCondPct * projCondPct * min(1.0, MaxDamageDistance/beamDistance) * dt, times the targeted subsystem's averaged condition when system+0xF0 is set. The 1.0 clamp is real; the constant is a folded literal, not a DAT_ symbol."
  - claim: "Force accounting: mode handlers RETURN UNUSED impulse; the tick accumulates (available - returned) into system+0xFC = impulse CONSUMED"
    address: 0x0057f8c0
    function: TractorBeamProjector__FireTick
    confidence: high
  - claim: "GetForceRatio (0x005822d0) = +0xFC / +0xF8, with the zero-guard on the DENOMINATOR (+0xF8 <= 0 -> return 0)"
    address: 0x005822d0
    function: TractorBeamSystem__GetForceRatio
    confidence: high
    note: "CORRECTION 2026-07-13. Prior doc put the guard on forceUsed. A system with no projectors yields ratio 0 and therefore no drag."
  - claim: "Tractor drag applies to FOUR quantities, each with its own getter, all gated on ImpulseEngine+0xA8 != 0 and all calling GetForceRatio"
    address: 0x00561230
    function: ImpulseEngine__GetEffectiveMaxSpeed
    confidence: high
    note: "0x00561230 MaxSpeed (prop+0x4C), 0x00561330 MaxAccel (+0x50), 0x00561430 MaxAngularVelocity (+0x54), 0x00561530 MaxAngularAccel (+0x58). Exactly 4 call sites of GetForceRatio in the whole corpus."
  - claim: "Drag STACKS ON TOP of engine health: each getter first subtracts dead/damaged child-engine shares, then the tractor ratio multiplies the remainder"
    address: 0x00561230
    function: ImpulseEngine__GetEffectiveMaxSpeed
    confidence: high
  - claim: "CLAMP ASYMMETRY: the three angular/accel getters clamp (1-ratio) into [0,1] before multiplying; the MaxSpeed getter clamps the RESULT instead"
    address: 0x00561230
    function: ImpulseEngine__GetEffectiveMaxSpeed
    confidence: high
    note: "NEW 2026-07-13."
  - claim: "PULL (0x00580590) and PUSH (0x00580740) always consume exactly 70% of available impulse and return 30%, regardless of effect"
    address: 0x00580590
    function: TractorMode_PULL
    confidence: high
    note: "NEW 2026-07-13. Implies a fixed engine drag of x0.30 on the tractoring ship whenever either mode connects."
  - claim: "TOW/DOCK_1 move the target by DIRECT POSITION TRANSLATION (target vtable+0x78), capped at 3.0 units/sec; DOCK_2 uses the same path capped at 1.0 units/sec"
    address: 0x0057ff60
    function: TractorMode_TOW_or_DOCK1
    confidence: high
    note: "CORRECTION 2026-07-13. Prior doc said TOW 'applies impulse toward source' — it does not. The 3.0 and 1.0 caps are folded literals; the prior DAT_008936e8 anchor DOES NOT EXIST."
  - claim: "DOCK_STAGE_2 completion posts ET_TRACTOR_TARGET_DOCKED (0x00800085) and resets the system mode to 1 (TBS_TOW)"
    address: 0x00580910
    function: TractorMode_DOCK2
    confidence: high
    note: "NEW 2026-07-13. Absent from the prior doc entirely."
  - claim: "Docking suppresses collision: the projector fire driver saves CanCollide and calls EnableCollisionsWith(ship, target, 0) while in mode 4 or 5"
    address: 0x0057f580
    function: TractorBeamProjector__Fire
    confidence: high
    note: "NEW 2026-07-13. Explains why the projector ctor initialises +0xFC = 1."
  - claim: "OFFSET COLLISION: all four of +0xF0/+0xF4/+0xF8/+0xFC mean different things on TractorBeamSystem vs TractorBeamProjector"
    address: null
    function: null
    confidence: high
    note: "NEW 2026-07-13. Both classes are 0x100 bytes. See the instance-layout appendices. The prior doc conflated them."
  - claim: "Tractor state IS network-replicated: WriteState/ReadState serialize targeted-subsystem ID, mode, totalMaxDamage and forceUsed"
    address: 0x00582710
    function: TractorBeamSystem__WriteState
    confidence: high
    note: "NEW 2026-07-13. Clients receive the host's forceUsed, so engine drag is host-authoritative, not locally recomputed."
  - claim: "Tractor beam applies NO direct damage"
    address: null
    function: null
    confidence: high
    note: "Re-anchored 2026-07-13. The prior evidence ('DoDamage has exactly 3 xrefs') was WRONG — it has 4. Correct evidence is direct callee enumeration of all five mode handlers (0x0057fcd0, 0x0057ff60, 0x00580590, 0x00580740, 0x00580910): none reaches DoDamage, ProcessDamage, the HP path at 0x005af4a0, or any shield field."
  - claim: "The friendly-tractor penalty is a PYTHON mission mechanic. The three UtopiaModule floats exist but NO C++ code reads them."
    address: 0x005eaee0
    function: swig_UtopiaModule_GetFriendlyTractorTime
    confidence: high
    note: "CORRECTION 2026-07-13. Implemented in reference/scripts/MissionLib.py. Terminates in ET_FRIENDLY_FIRE_GAME_OVER (mission failure). There is NO forced release. Effectively single-player-only; the warning handler early-outs in MP with a text banner."
  - claim: "TractorBeamProjector::Update (0x00581020) caches MaxCharge (prop+0x68) into +0xA0 every tick — NOT MaxDamage"
    address: 0x00581020
    function: TractorBeamProjector__Update
    confidence: high
    note: "CORRECTION 2026-07-13. Consequence: a tractor projector is refilled to full charge every tick, so MinFiringCharge / MaxCharge / RechargeRate / NormalDischargeRate never gate tractor fire. Those four hardpoint fields are inert for tractors."
  - claim: "EnergyWeaponProperty: MaxCharge +0x68, RechargeRate +0x6C, NormalDischargeRate +0x70, MinFiringCharge +0x74, MaxDamage +0x78, MaxDamageDistance +0x7C"
    address: 0x0056f930
    function: Weapon__GetMaxDamage
    confidence: high
  - claim: "WITHDRAWN: DAT_0088b9c0, DAT_00888860, DAT_00888b54, DAT_00888b58, DAT_008936e8 DO NOT EXIST"
    address: null
    function: null
    confidence: high
    note: "RE-AUDIT 2026-07-13. Zero occurrences for all five across the entire corpus. They are folded literals (x87 FLD1 / immediate loads). The prior 'Appendix D: Key Constants' table was fabricated and has been deleted."
companions:
  - docs/gameplay/repair-system.md
  - docs/gameplay/repair-event-object-ids.md
  - docs/gameplay/combat-mechanics-re.md
  - docs/gameplay/damage-system.md
  - docs/gameplay/power-system.md
  - docs/gameplay/ship-navigation.md
  - docs/protocol/pythonevent-wire-format.md
  - docs/gameplay/v5-validation-status.md
---

# Repair System & Tractor Beam Mechanics — Reverse Engineering Analysis

> [!WARNING]
> **Re-audited 2026-07-13 against `reference/decompiled/`. Two "FULLY DECOMPILED" functions do not exist in the corpus, and one appendix was fabricated.**
>
> This document previously carried v5 `byte-confirmed` tags on two centrepiece functions — `RepairSubsystem::Update` (0x005652A0) and `TractorBeamSystem::Update` (0x00582460). **Neither address is a function entry point in the decompiled corpus.** Ghidra left un-promoted code holes at both. Their bodies were reconstructed in an earlier pass from an out-of-band objdump run that cannot be reproduced here, so every claim resting *solely* on them — most importantly **the repair rate formula** — is downgraded to **unverified**. They are not refuted; they are unsourced.
>
> The old **"Appendix D: Key Constants"** table cited five `DAT_` symbols (`0x0088b9c0`, `0x00888860`, `0x00888b54`, `0x00888b58`, `0x008936e8`). **All five have zero occurrences in the corpus** — they are folded literals, and the table has been deleted rather than re-sourced.
>
> Substantive corrections this pass: the repair host gate is a *network-emit* gate, not a gameplay gate; `ShipSubsystem+0x44` is **Invincible**, not `isDisabled`; the tractor's `+0xA0`/`+0xA4` were both mislabelled; TOW moves its target by **direct translation**, not impulse; PULL and PUSH burn a **flat 70%** of tractor capacity; the friendly-tractor penalty is a **Python mission script**, not a C++ mechanic; and tractor state is **network-replicated**, making engine drag host-authoritative.

Analysis of the repair subsystem and tractor beam system in Star Trek: Bridge Commander (`stbc.exe`), reverse engineered from Ghidra decompilation and cross-referenced against the SWIG binding table and the shipped Python hardpoint/mission scripts.

**Corpus caveat.** Everything below is sourced from `reference/decompiled/` unless marked otherwise. Two important functions are missing from that corpus (see the warning above). A hole means *Ghidra never promoted the bytes to a function* — it does **not** mean the code is absent from the shipped binary. Claims that depend on a hole are flagged **UNVERIFIED** inline and must not be treated as spec by OpenBC.

---

## Part 1: Repair Queue Mechanics

### Class Hierarchy

Recovered from the SWIG ancestor chains:

```
TGObject -> TGAttrObject -> TGTemplatedAttrObject -> TGEventHandlerObject
  -> ShipSubsystem      (vtable 0x00892FC4, size 0x88)
    -> PoweredSubsystem (vtable 0x00892D98, size 0xA8)
      -> RepairSubsystem (vtable 0x00892E24, size 0xC0, RTTI type 0x8029)

TGObject -> TGModelProperty -> SubsystemProperty
  -> PoweredSubsystemProperty -> RepairSubsystemProperty
```

`ShipSubsystem`'s size is exactly `0x88` (its deleting destructor at `0x0056BB60` frees that much); prior docs said `>= 0x88`.

### ShipSubsystem Instance Layout

| Offset | Field | Notes |
|--------|-------|-------|
| +0x00 | vtable | |
| +0x04 | **network object ID** | Not in prior doc. Copied into event payload slot +0x28 by `SetCondition` and by the Engineering panel. |
| +0x18 | `SubsystemProperty*` | |
| +0x1C | child count | |
| +0x20 | **child array pointer** | Not in prior doc. |
| +0x30 | condition (float) | Current HP. |
| +0x34 | condition percentage (float) | condition / MaxCondition. |
| +0x38 | **CombinedConditionPercentage** (float) | Real name, from `swig_ShipSubsystem_GetCombinedConditionPercentage`. Cache for the recursive average computed by `0x0056C740`. The prior doc's "averaged condition." |
| +0x3C | frameTime | Written from the Update delta each tick. |
| +0x40 | parent ship pointer | |
| +0x44 | **Invincible flag** | **CORRECTED.** Prior doc said `isDisabled`. `SetInvincible` (`0x0056C050`) writes this byte and recurses into every child. *IsDisabled is never stored anywhere* — it is computed on demand. |
| +0x45 | wasDisabled latch | Edge-detection for the disabled↔enabled transition in `ShipSubsystem::Update`. Zeroed in the ctor. |
| +0x6C / +0x70 / +0x74 | **three recurring-timer handles** | Not in prior doc. See the events table. |

### SubsystemProperty Layout

Recovered from the property text-serializer in `09_multiplayer_game.c`, which emits each setter name directly from its backing field — a complete, self-labelling offset map:

| Offset | Field |
|--------|-------|
| +0x20 | MaxCondition |
| +0x24 | Critical |
| +0x25 | Targetable |
| +0x26 | Primary |
| +0x28..+0x30 | Position (vec3) |
| +0x34 / +0x38 | Position2D |
| +0x3C | **RepairComplexity** |
| +0x40 | **DisabledPercentage** |
| +0x44 | Radius |

`RepairSubsystemProperty` adds exactly two fields, and SWIG exposes no others:

| Offset | Field | Setter |
|--------|-------|--------|
| +0x4C | MaxRepairPoints (float) | `SetMaxRepairPoints` (0x00643CE0) |
| +0x50 | NumRepairTeams (int) | `SetNumRepairTeams` (0x00643D60) |

There is **no priority field and no queue-size field.**

### RepairSubsystem Instance Layout

`+0xA8` is not five loose fields — it is a **six-word pool-allocator control block**, and the pool allocator (`0x00486BE0`) tells us exactly what each word is:

| Offset | Field |
|--------|-------|
| +0xA8 | node count |
| +0xAC | list head (first repair slot) |
| +0xB0 | list tail |
| +0xB4 | **free-list head** (prior doc: "unknown, init 0") |
| +0xB8 | **chunk list** (prior doc: "unknown, init 0") |
| +0xBC | **pool grow count** = 2 |

Nodes are **12 bytes: `{data, next, prev}`** — a doubly-linked list. When the free list empties, the allocator `NiAlloc`s an 8-byte chunk header plus `grow × 0xC` bytes of nodes and threads them onto the free list. With grow = 2, the pool extends two nodes at a time, forever. The destructor (`0x005651C0`) tears down the **chunk list**, not the node list.

### Key Functions

| Address | Name | Notes |
|---------|------|-------|
| 0x00565060 | `RepairSubsystem::Cast` | `IsA(0x8029)` |
| 0x00565090 | ctor | Chains to PoweredSubsystem ctor `0x00562240`; zeroes the pool control block; sets grow = 2 |
| 0x00565190 | scalar deleting dtor | Frees 0xC0 → class size |
| 0x005651C0 | dtor | Frees the pool **chunks** |
| **0x005652A0** | *(claimed `Update`)* | **NOT A FUNCTION IN THIS CORPUS.** ~0x360-byte Ghidra hole. See §"The Missing Update". |
| 0x00565520 | `AddSubsystem` | Queue insert. See below. |
| 0x005658D0 | **`HandleHitEvent`** | **CORRECTED address** (prior doc pointed at 0x00565D40). Body is itself inside a hole. |
| 0x00565890 | `IsBeingRepaired` | Walks the head of the queue, bounded by `NumRepairTeams` |
| 0x00565900 | `AddToRepairList` | Network-aware wrapper. **Two args** (see below). |
| 0x00565980 | `HandleRepairCompleted` | Resolves the subsystem from the event's **object ID at event+0x28**, unlinks it, refreshes the UI |
| 0x00565A10 | `HandleSubsystemRebuilt` | Resolves the subsystem from the event's **source at event+0x08** (a different extraction path); re-queues if `condition < MaxCondition`, **silently** (bPostEvent = 0) |
| 0x00565A80 | `HandleRepairCannotBeCompleted` | Registered handler; body in a hole |
| 0x00565B50 | `HandleIncreasePriority` | Registered handler; body in a hole |
| 0x00565D40 | **handler-name registration** | **CORRECTED.** Not `HandleHitEvent`. Registers seven function pointers against name strings. |
| 0x005666E0 | list-remove | Unlinks a node and pushes it onto the free list |
| 0x0056BD90 | `ShipSubsystem::Repair` | `SetCondition(condition + points / RepairComplexity)`. No guards at all. |
| 0x0056BC60 | `ShipSubsystem::Update` | Base tick; posts the disabled/enabled edge events |
| 0x0056C310 | `GetMaxCondition` | `property+0x20`, **returns 1.0 if the property pointer is NULL** (unmentioned fallback) |
| 0x0056B950 | `GetRepairComplexity` | `property+0x3C`; no NULL guard |
| 0x0056C470 | `SetCondition` | Clamps against MaxCondition; **no lower clamp** — negative conditions are representable |
| 0x0056C350 | `IsDisabled` | See below — it is **not** a simple threshold test |
| 0x0056C740 | `GetCombinedConditionPercentage` | Recursive mean over self + children |

### `IsDisabled` is recursive — prior doc was incomplete

`0x0056C350` compares `+0x34` against `property+0x40` (DisabledPercentage) and returns true if below. **If it is not below, it recurses into all children**: if *any* child is not disabled → not disabled; if there are no children → not disabled; otherwise → **disabled**. So a subsystem in perfect health still reports disabled when every one of its children is disabled. This matters for engines and weapon banks, which are exactly the parent-with-children shape.

### `AddSubsystem` (0x00565520)

Behavior, in order:

1. **Duplicate check.** Walks the node list from `+0xAC`. A pointer match → **return 0** (the *only* failure return in the function).
2. **Liveness gate.** `condition (+0x30) > 0.0`. Destroyed subsystems are never queued.
3. **Insert at tail.** Node comes from the pool; count increments.
4. **Destroyed-subsystem branch — CORRECTED.** If the condition gate fails, the function does **not** post `ET_REPAIR_CANNOT_BE_COMPLETED`, and does not post anything at all. It makes a purely **local UI call** — and only if the subsystem's parent ship is the *local player's* ship and the Engineering panel global (`0x0098B188`) is non-NULL — then **returns 1 (success)**. Prior docs implied an event here. There is none.

**No maximum queue size.** There is no count check anywhere in the function; the pool grows without bound. OpenBC's "queue of up to 8 subsystem indices" remains **refuted**, and this finding is independent of the missing Update.

### `AddToRepairList` (0x00565900) — the host gate was misread

The queue insert happens **first and unconditionally** (via `AddSubsystem`). Only *after* it succeeds does the function evaluate a three-way AND:

> `AddSubsystem() != 0` **AND** `GameLive (0x0097FA89)` **AND** `IsHost (0x0097FA8A)`

and that AND wraps **only the construction and posting of network event `0x008000DF`**. It is a **network-emit gate, not a gameplay gate.** Prior docs described this as "host or not-multiplayer" and inverted its sense — a client's repair still enters the client's own queue; it simply does not broadcast.

The function takes **two arguments**: `(ShipSubsystem*, int bPostEvent = 1)`. The SWIG wrapper (`0x0061B0D0`) parses `"OO|i"` with the int defaulting to 1, and `HandleSubsystemRebuilt` deliberately passes **0** — a silent re-queue with no network traffic. Ghidra's one-parameter signature is argument loss. *(The exact semantics of arg 2 are inferred from that call pattern, not byte-proven — a defaulted flag a caller explicitly zeroes has no other plausible meaning, but flag it as such.)*

**Call graph.** `AddSubsystem` has exactly two callers: `AddToRepairList` and its own SWIG wrapper. `AddToRepairList` is called by `HandleSubsystemRebuilt`, its SWIG wrapper, and (per the registration table) the two hole-resident handlers `HandleHitEvent` and `HandleAddToRepairList`. **No in-corpus path reaches the queue without passing through `AddToRepairList`**, so on the host, essentially every queue insert emits the network event.

### `ShipSubsystem::Repair` (0x0056BD90) — RepairComplexity is a divisor

`Repair(points)` sets condition to `condition + points / RepairComplexity`, then calls `SetCondition` (which clamps at the top). There is no zero-complexity guard, no NULL-property guard, and no clamp inside `Repair` itself.

**This is the one piece of the rate formula that survives the missing Update**, and it has a second, independent anchor: the SWIG-exposed `GetRepairPointsNeeded` (wrapper `0x0060D1C0`) computes `(MaxCondition − condition) × RepairComplexity` — the exact algebraic inverse. Two functions agreeing on the inverse relationship is a stronger proof than the pseudocode ever was.

### The Missing Update (0x005652A0) — what we can and cannot say

**UNVERIFIED.** The address is not a function entry in this corpus; enumeration jumps from `0x005651C0` straight to `0x00565520`. The following claims existed *only* inside the reconstructed body and now have **no reproducible source**:

- The rate expression `MaxRepairPoints × repairSystemConditionPct × dt`.
- The `÷ min(queueCount, NumRepairTeams)` split.
- The per-tick host/multiplayer gate in the pseudocode (which, given how badly the *real* gate in `AddToRepairList` was misread, deserves particular suspicion).
- The post sites for `ET_REPAIR_COMPLETED` (0x00800074) and `ET_REPAIR_CANNOT_BE_COMPLETED` (0x00800075) — **neither event has a post site anywhere in the corpus**; both appear only as subscriptions in the MultiplayerGame host-event handler.

Do not ship these to OpenBC as spec. Re-deriving them requires a fresh disassembly pass over the hole.

**What survives, and how.** The single most load-bearing behavior — *the head N entries of the queue are the N active repair slots* — is proven **without** Update, twice over:

1. `IsBeingRepaired` (`0x00565890`) fetches `NumRepairTeams` from `property+0x50` and bounds its walk by it. A subsystem sitting deeper in the queue than N reports *not being repaired*.
2. `EngRepairPane::Update` (`0x005512E0`) independently walks the same list from `+0xAC` and renders exactly `NumRepairTeams` rows through a different code path than the remainder.

Both only make sense if the top N of the list are concurrently serviced. That refutes OpenBC's "only index 0 is repaired" claim on its own.

### Repair Queue Events

| Event ID | Name | Posted by | Notes |
|----------|------|-----------|-------|
| 0x008000DF | ET_ADD_TO_REPAIR_LIST | `AddToRepairList` (0x00565900) | Gated on `GameLive && IsHost`. Bound to `HandleAddToRepairList` (0x00565B30). Two wire paths — see below. |
| 0x00800074 | ET_REPAIR_COMPLETED | **no post site in corpus** | Only a subscription in the MP host-event handler. Presumed to live in the 0x005652A0 hole. **UNVERIFIED.** |
| 0x00800075 | ET_REPAIR_CANNOT_BE_COMPLETED | **no post site in corpus** | Same. A dedicated handler *is* registered (`0x00565A80`), which corroborates the event's existence and name but not its producer. **UNVERIFIED.** |
| 0x00800076 | ET_REPAIR_INCREASE_PRIORITY | **Engineering repair panel, 0x005519E0** | **The prior doc never named the producer.** Payload slot +0x28 carries the subsystem's object ID. Handled by `HandleIncreasePriority` (0x00565B50); relayed in MP as opcode 0x11. |
| 0x0080006B | ET_SUBSYSTEM_HIT | `SetCondition` (0x0056C470) | **Two additions** — see below. |
| 0x0080006F / 0x00800070 / 0x00800071 | periodic subsystem ticks | scheduled by `0x0056BDE0` | **CORRECTED**: scheduled from `SetParentShip` (0x0056BC50), **not** the ctor. Only 0x00800070 (ET_SUBSYSTEM_REBUILT) has a RepairSubsystem handler. |
| **0x00800072 / 0x00800073** | subsystem **disabled / online** edges | `ShipSubsystem::Update` (0x0056BC60) | **Entirely absent from the prior doc.** Fired off the `+0x45` latch, carrying the combined-condition value at +0x28. Subscribers include the tactical weapons controller. These are the canonical "subsystem went offline / came back" notifications. |

**Two things the prior doc missed about `ET_SUBSYSTEM_HIT`:**

1. It is gated on ship lifetime — the parent ship must be NULL, or `ship+0x14C` (LifeTime) must exceed a global threshold. This suppresses spurious hit events during ship spawn.
2. The test is **`condition < MaxCondition`**, not "condition decreased." So **every repair tick that leaves a subsystem short of full also fires ET_SUBSYSTEM_HIT.** The hit handler's re-queue attempt then lands on `AddSubsystem`'s duplicate check and is discarded. That is a lot of self-cancelling event traffic, and it is by design — or at least, by consequence.

**Wire paths for 0x008000DF** (unchanged from the prior pass; detail lives in [repair-system.md](repair-system.md#three-network-paths-for-repair-events)):

| Path | Wire opcode | Direction |
|------|-------------|-----------|
| Host auto-queue (after a hit) | 0x06 (PythonEvent), factory 0x0100 (base TGEvent), 16B | Host → All |
| Client manual repair (Engineering button) | 0x0B (AddToRepairList), relayed by GenericEventForward | Client → Host → All |

### Per-Ship Repair Values

From `reference/scripts/ships/Hardpoints/`. The property object's script name varies (`Engineering`, `RepairSystem`, `RepairSubsystem`, `Repair`), which is why prior passes only ever sampled one ship.

| Ship | MaxRepairPoints | NumRepairTeams |
|------|-----------------|----------------|
| Sovereign | 50.0 | 3 |
| Galaxy | 50.0 | 3 |
| Enterprise | 120.0 | 4 |
| Akira | 36.0 | 3 |
| Ambassador | 40.0 | 3 |
| Nebula / Peregrine | 40.0 | 3 |
| Warbird | 28.0 | 4 |
| Vor'cha | 32.0 | 2 |
| Bird of Prey | 16.0 | 1 |
| Galor | 16.0 | 2 |
| Keldon | 20.0 | 2 |
| Marauder | 36.0 | 4 |
| Kessok Heavy / Light | 140.0 / 90.0 | 4 / 4 |
| Federation Starbase | 80.0 | 4 |
| Drydock / Cardassian Starbase | 40.0 | 4 |
| Freighter / Cardassian Freighter | 8.0 / 6.0 | 2 / 1 |

RepairComplexity (Sovereign) — **this refutes the prior doc's worked example**, which assumed phaser complexity 3.0:

| Subsystem | RepairComplexity | DisabledPercentage |
|-----------|------------------|--------------------|
| All 8 phasers | **7.0** | 0.75 |
| All 4 tractors | **7.0** | 0.75 |
| Torpedoes | 3.0 | 0.75 |
| Hull / Warp Engines / Impulse | 3.0 | — |
| Shield Generator / Warp Core | 2.0 | — |
| Bridge | 4.0 | 0.00 |

Phasers and tractors are the two slowest things on the ship to repair, by a factor of 3.5 over the shield generator.

---

## Part 2: Tractor Beam Mechanics

### Class Hierarchy

```
ShipSubsystem (0x00892FC4)
  -> PoweredSubsystem (0x00892D98)
    -> WeaponSystem (0x008938C4)
      -> TractorBeamSystem (vtable 0x00893794, size 0x100, RTTI 0x8021)

ShipSubsystem
  -> Weapon -> EnergyWeapon
    -> TractorBeamProjector (vtable 0x008936F0, size 0x100, RTTI 0x802E)
```

Both sizes are confirmed by their deleting destructors (`0x00582170` and `0x0057ED80` free 0x100 each).

### ⚠ The +0xF0 Offset Collision

**Both classes are 0x100 bytes and both use +0xF0 through +0xFC — for four completely different purposes.** The prior doc's Appendix B silently mixed them. This is the single easiest way to get a tractor reimplementation wrong.

| Offset | **TractorBeamSystem** | **TractorBeamProjector** |
|--------|----------------------|--------------------------|
| +0xF0 | **Targeted `ShipSubsystem*`** (nullable). When set, `ComputeTractorForce` multiplies the impulse by this subsystem's averaged condition. *Prior doc called it a "target tracker" — it is a subsystem pointer.* | **Beam length** (float). Seeds the ray, then is **overwritten each tick with the actual hit distance.** |
| +0xF4 | **Mode** (TBS enum). Ctor sets **1 = TBS_TOW**. | **Beam visual effect object** (refcounted, allocated at beam-on). |
| +0xF8 | **totalMaxDamage** (float) — sum over projectors | **Current target object ID** |
| +0xFC | **forceUsed** (float) — impulse consumed this tick | **Saved CanCollide flag** of the dock target (byte; ctor inits to 1) |

### TractorBeamSystem Instance Layout — two more corrections

| Offset | Field | Notes |
|--------|-------|-------|
| +0x44..+0x4C | **dock reference offset** (local vec3 on the parent ship) | **Not in prior doc.** Getter `0x00582430`; consumed by `ComputeDockPoint` (0x00582300). |
| +0xA0 | **PoweredSubsystem power-draw class** | **CORRECTED.** Prior doc: "AI tractor mode." It is a base-class field: `PoweredSubsystem::Update` (0x00562470) uses it as a three-way selector for the power-draw routine. The tractor ctor sets it to 1. **Nothing to do with AI.** |
| +0xA4 | **event/network broadcast enable** | **CORRECTED.** Prior doc: "firing state." `StopFiringHandler` (0x005826A0) zeroes it, calls CeaseFire (vtable slot 36), then restores it to 1 — i.e. it *suppresses* re-broadcast across the cease-fire call. The two event emitters (0x00582490, 0x005825A0) gate on `GameLive && +0xA4 && +0xA8`. |

### Tractor Beam Modes

Names are anchored in the SWIG enum. **Six modes, five handlers** — TOW and DOCK_STAGE_1 share one.

| Value | Constant | Handler | One-line behavior |
|-------|----------|---------|-------------------|
| 0 | TBS_HOLD | 0x0057FCD0 | Kill the target's linear velocity; damp its angular velocity if underpowered |
| 1 | TBS_TOW | 0x0057FF60 | Stop the target, then **translate** it toward an anchor 10 units ahead of the projector, ≤ 3.0 units/sec |
| 2 | TBS_PULL | 0x00580590 | Fixed 70%-of-capacity impulse toward the projector |
| 3 | TBS_PUSH | 0x00580740 | Fixed 70%-of-capacity impulse away from the projector |
| 4 | TBS_DOCK_STAGE_1 | 0x0057FF60 *(shared with TOW)* | TOW, plus a proximity/alignment test that promotes to stage 2 |
| 5 | TBS_DOCK_STAGE_2 | 0x00580910 | Translate toward the ship's dock point, ≤ 1.0 units/sec; posts the docked event on arrival |

Dispatch lives in the **projector** tick (`0x0057F8C0`), switching on **`TractorBeamSystem+0xF4`**. The switch `default` is a pass-through no-op (returns the input impulse unchanged, so nothing is consumed and no drag is applied).

### Key Functions

| Address | Name | Notes |
|---------|------|-------|
| 0x00582050 | `TractorBeamSystem::Cast` | `IsA(0x8021)` |
| 0x00582080 | system ctor | vtable 0x00893794; mode = 1 (TOW); +0xA0 = 1; zeroes +0xF0/+0xF8/+0xFC |
| 0x00582170 | system deleting dtor | Frees 0x100 |
| 0x005821B0 / 0x005821F0 | handler registration | StartFiring (ET 0x008000D7), StopFiring (0x008000D9), StopFiringAtTarget (0x008000DB) |
| 0x00582280 | `SumProjectorMaxDamage` | Walks children, casts each via `IsA(0x802E)`, sums `GetMaxDamage`. **Zero callers in the corpus** — see below. |
| 0x005822D0 | `GetForceRatio` | `+0xFC / +0xF8`; **returns 0 when the denominator +0xF8 ≤ 0** |
| 0x00582300 | `ComputeDockPoint` | Parent ship's world position + rotated/scaled dock offset (+0x44) |
| 0x00582430 | dock-offset getter | |
| **0x00582460** | *(claimed `Update`)* | **NOT A FUNCTION IN THIS CORPUS.** Entry points run 0x00582430 → 0x00582490. |
| 0x00582490 / 0x005825A0 | event emitters | Post 0x008000D8 / 0x008000DC; gated on `GameLive && +0xA4 && +0xA8` |
| 0x005826A0 | `StopFiringHandler` | Suppress-emit → CeaseFire (vtable slot 36) → restore |
| **0x00582710 / 0x00582780** | **`WriteState` / `ReadState`** | **New this pass.** See "Tractor state is replicated." |
| 0x0057EA60 | `TractorBeamProjector::Cast` | `IsA(0x802E)` |
| 0x0057EC70 | projector ctor | vtable 0x008936F0; +0xFC = 1 (saved-CanCollide default) |
| 0x0057ED80 | projector deleting dtor | Frees 0x100 |
| 0x00581020 | `TractorBeamProjector::Update` | **CORRECTED** — caches **MaxCharge**, not MaxDamage. See below. |
| 0x0057F580 | **projector fire driver** | **New this pass.** Beam spawn, docking collision suppression, event posts, then FireTick. |
| 0x0057F7E0 | **tow anchor point** | **New this pass.** Mount position + 10.0 × projector forward, in ship space. |
| 0x0057FBB0 | **beam intersection test** | **New this pass.** Nearest-hit ray query. |
| 0x0057F8C0 | `FireTick` | Ray test, hit/lost events, force computation, mode dispatch, force accounting |
| 0x00580D70 | beam-on | Allocates the beam visual, clears the target ID, starts the beam sound |
| 0x00580E90 | beam geometry update | Writes origin (+0xD8), direction (+0xE4), length (+0xF0) |
| 0x00580F50 | `ComputeTractorForce` | See below |
| 0x0056F900 / 930 / 940 | `GetMaxCharge` / `GetMaxDamage` / `GetMaxDamageDistance` | property +0x68 / +0x78 / +0x7C |
| 0x0056C740 | `GetAveragedCondition` | Recursive average of +0x34 over self + children, cached at +0x38 |

### The Missing System Update (0x00582460)

**UNVERIFIED**, exactly as on the repair side. But here the reconstruction is *strongly corroborated by absence*: `SumProjectorMaxDamage` (0x00582280) has **zero callers anywhere in the corpus**, and `system+0xF8` (totalMaxDamage) is **written nowhere except the constructor**. Something inside that hole must call the summation and write +0xF8, or `GetForceRatio` would divide by a constant zero and the drag system would never engage — which it demonstrably does. So the described behavior (sum projector MaxDamage into +0xF8, reset forceUsed +0xFC to zero each tick) is the only reading consistent with the rest of the class. Treat it as **highly plausible, not verified.**

### `ComputeTractorForce` (0x00580F50) — it returns an impulse

Signature `(deltaTime, beamDistance)` on a **projector**. The system pointer is reached by dereferencing `projector+0x24` — these are pointer hops, not additive offsets on a single object.

1. `ratio = MaxDamageDistance / beamDistance`, **clamped to a maximum of 1.0**. The clamp is real (an x87 compare against a folded literal — there is no `DAT_` symbol, contrary to the prior doc). There is **no lower clamp**: at extreme range the ratio decays toward zero but never floors.
2. Multiply `MaxDamage` by the **system's** condition percentage and the **projector's** condition percentage, and by that ratio.
3. **If the system has a targeted subsystem (`system+0xF0`)**, multiply again by that subsystem's *averaged* condition.
4. **Multiply by deltaTime** and return.

That final `× dt` means the value is an **impulse (force·seconds), not a force** — which is why everything downstream compares it against `mass × speed` and budgets it against `mass × distance`. Any reimplementation that treats it as a force will be wrong by a factor of the frame time.

`MaxDamage` and `MaxDamageDistance` come from the shared **EnergyWeaponProperty**, not from the projector instance:

| Offset | Field |
|--------|-------|
| +0x68 | MaxCharge |
| +0x6C | RechargeRate |
| +0x70 | NormalDischargeRate |
| +0x74 | MinFiringCharge |
| +0x78 | **MaxDamage** |
| +0x7C | **MaxDamageDistance** |

### Charge gating is dead for tractors

`TractorBeamProjector::Update` (0x00581020) caches **`GetMaxCharge` (property+0x68)** into the EnergyWeapon current-charge field `+0xA0` every tick, then calls the parent `Weapon::Update`. The prior doc said it caches MaxDamage. It does not, and the consequence is a real gameplay fact:

> **A tractor projector is refilled to full charge on every single tick.** `MinFiringCharge`, `MaxCharge`, `RechargeRate` and `NormalDischargeRate` therefore **never gate tractor fire** — the four values every hardpoint file sets for tractors are inert. Tractors are power-limited (via `NormalPowerPerSecond` on the system), not charge-limited.

### `FireTick` (0x0057F8C0)

Requires the parent ship to be in a set (`ship+0x40 → +0x20`). Then, each tick:

1. Extend a ray from the beam origin (+0xD8) along the beam direction (+0xE4) by the current beam length (+0xF0); run the intersection test (`0x0057FBB0`); **store the returned hit distance back into +0xF0.**
2. **On target change**: post `ET_TRACTOR_BEAM_STOPPED_HITTING` (**0x00800080**) for the *old* target — resolved by object ID — then `ET_TRACTOR_BEAM_STARTED_HITTING` (**0x0080007E**) for the new one.
3. **On no hit with a live previous target**: post 0x00800080 and clear the target ID.
4. Compute the impulse via `ComputeTractorForce`.
5. **Dispatch on `system+0xF4`** to one of the five handlers.
6. **Accumulate consumption**: `system->forceUsed += (available − handlerReturn)`. Handlers return what they *didn't* use.

**The beam intersection test (0x0057FBB0)** is a genuine ray query, not a distance check: it iterates the parent ship's set, skips self, filters candidates by `IsA(0x8007)`, calls each candidate's ray-intersect virtual, and keeps the **nearest** hit. **The tractor can therefore be blocked by an interposing object.**

### Mode Handlers — actual behavior

All five open with the same guard: **if the target is flagged immovable (`target+0x104 == 1`), return 0 unused impulse.** Zero returned means *all* of it is counted as consumed, which means **maximum drag**. Tractoring a starbase pins your engines at zero for no benefit whatsoever.

**HOLD (0) — 0x0057FCD0.** Computes `needed = target.mass × |relative velocity|`.
- Target already stationary (`needed ≤ 0`) → zero the velocity vector and **return the entire impulse unused**. Holding a stationary object is free — no drag.
- `needed ≤ available` → apply the full stopping impulse, **return the excess**.
- `needed > available` → apply what there is, **and scale the target's angular velocity by `(1 − available/needed)`**, return 0. *(The prior doc missed both the angular damping and the free-stationary case.)*

**TOW (1) / DOCK_STAGE_1 (4) — 0x0057FF60.**
1. **Stop phase**, as HOLD: if underpowered, scale both linear *and* angular velocity down by `(1 − available/needed)` and return 0. Otherwise zero both and subtract `needed` from the budget.
2. Fetch the **tow anchor** (`0x0057F7E0`) — a point **10 units in front of the projector**, in ship space. `dist = |targetPos − anchor|`.
3. **Cap `dist` at `deltaTime × 3.0`** — a folded literal, *not* the fictitious `DAT_008936E8`. **The tow speed cap is 3.0 units/sec.**
4. **Move phase — by direct position translation** (the target's set-position virtual, vtable+0x78), **not by an impulse.** The prior doc's "TOW applies impulse toward source" is wrong. If `mass × dist ≤ available`, translate the full vector and return the leftover; otherwise translate a proportionally-scaled partial vector and return 0.
5. **DOCK_STAGE_1 only:** promote the system to mode 5 when `dist < 0.5`, or when the target's alignment angle against the ship's dock axis falls under a threshold derived from a startup-initialized global. *(The global's value is not resolvable from the decompile; if it is π the threshold is 20°. Flag as unverified.)*

**PULL (2) — 0x00580590 / PUSH (3) — 0x00580740.** Byte-for-byte mirrors of each other; only the direction subtraction is reversed. Each normalizes the vector between the projector and the target, applies **`direction × (available × 0.7)`** as a genuine impulse at the target's world position, and **always returns `available × 0.3`**. There is no mass term, no velocity zeroing, and no distance term.

> **Consequence the prior doc missed entirely: PULL and PUSH consume a flat 70% of the tractor system's capacity every tick, regardless of what they accomplish.** That imposes a fixed **`speed × 0.30`** drag on the tractoring ship for as long as either mode is connected. HOLD's and TOW's drag, by contrast, is load-dependent — it scales with how hard the target is fighting.

**DOCK_STAGE_2 (5) — 0x00580910.**
1. Same stop phase as TOW.
2. Destination is **`ComputeDockPoint` (0x00582300)** — the ship's dock reference point (system+0x44 rotated into world space) — *not* the tow anchor.
3. **Move cap is `deltaTime × 1.0`** — three times slower than TOW. Final approach is deliberately gentle.
4. Same mass × distance budget, same direct translation.
5. **On arrival (`dist < 0.5`)**: call system vtable slot 38 with the target, post **`ET_TRACTOR_TARGET_DOCKED` (0x00800085)** with the target's object ID, and **reset the system mode back to 1 (TBS_TOW)**. *(The docking completion path is absent from the prior doc.)*

**Docking suppresses collision.** In the projector fire driver (`0x0057F580`), while the system is in mode 4 or 5 with a live target, the driver saves the current `DamageableObject::CanCollide(ship, target)` result into `projector+0xFC` and calls `EnableCollisionsWith(ship, target, 0)`. Without this the docking approach would simply bounce off. This is why the projector constructor initializes `+0xFC` to 1.

### Tractor Beam Applies No Direct Damage

**CONFIRMED — but the prior doc's evidence was wrong and has been replaced.** It claimed the negative rested on `DoDamage` having "exactly 3 xrefs." `DoDamage` has **four**. The correct evidence is direct callee enumeration: the full call lists of all five mode handlers (`0x0057FCD0`, `0x0057FF60`, `0x00580590`, `0x00580740`, `0x00580910`) contain **no** `DoDamage`, **no** `ProcessDamage` (`0x00593E50`), **no** hull-HP path (`0x005AF4A0`), and **no shield reads of any kind**. They touch velocity, angular velocity, position, and the physics impulse path — nothing else. The only event post among them is DOCK_STAGE_2's dock-completion notification.

OpenBC's `tractor damage: max_damage * dt * 0.02` is **refuted**, not merely "not found."

### Speed Drag — Four Quantities, and an Asymmetry

The ImpulseEngineSubsystem holds a `TractorBeamSystem*` at **+0xA8** (set from hardpoint scripts). `GetForceRatio` has **exactly four call sites in the entire corpus**, one per engine stat:

| Getter | Stat | Property offset |
|--------|------|-----------------|
| 0x00561230 | MaxSpeed | prop+0x4C |
| 0x00561330 | MaxAccel | prop+0x50 |
| 0x00561430 | MaxAngularVelocity | prop+0x54 |
| 0x00561530 | MaxAngularAccel | prop+0x58 |

Each getter, in order:

1. Starts from the property's base value.
2. **Subtracts the share of every dead or damaged child engine** — a disabled engine costs its full share; a damaged one costs `(1 − conditionPct) × share`.
3. **Then** multiplies the remainder by `(1 − tractorRatio)`, where `tractorRatio = forceUsed / totalMaxDamage`.

So **tractor drag stacks multiplicatively on top of engine damage** — it does not replace it, and a half-wrecked engine under a full tractor lock is not merely halved.

> **Clamp asymmetry (new this pass).** The three angular/accel getters clamp `(1 − ratio)` into `[0,1]` **before** multiplying. The MaxSpeed getter instead clamps **the result**. In normal operation the ratio is in `[0,1]` and both forms agree — but they diverge for a ratio above 1 (achievable when several projectors saturate against an immovable target, since each returns zero unused impulse). Reimplementations should preserve the asymmetry rather than "fixing" it.

`GetForceRatio` (0x005822D0) guards the **denominator**: if `totalMaxDamage (+0xF8) ≤ 0` it returns 0. A tractor system with no projectors produces no drag. *(The prior doc put the guard on `forceUsed`.)*

### Tractor state is replicated — drag is host-authoritative

**New this pass.** `TractorBeamSystem::WriteState` (0x00582710) and `ReadState` (0x00582780) chain to the WeaponSystem base serializer, then write four fields: the **targeted subsystem's object ID** (0 if none), the **mode** (+0xF4), **totalMaxDamage** (+0xF8) and **forceUsed** (+0xFC).

The implication matters for OpenBC: **clients receive the host's `forceUsed` over the wire.** Engine drag is not recomputed locally from a client's own view of the beam — it is authoritative from the host, like subsystem health. A client-side reimplementation that recomputes drag from local beam state will desync.

### Friendly-Tractor Penalty — a Python mechanic, not a C++ one

**CORRECTED.** The three `UtopiaModule` floats do exist and are SWIG-exposed:

| Offset | Field |
|--------|-------|
| +0x4C | FriendlyTractorTime |
| +0x50 | FriendlyTractorWarning |
| +0x54 | MaxFriendlyTractorTime |

**But no C++ code reads any of them.** The entire mechanic lives in `reference/scripts/MissionLib.py`:

- Handlers hook `ET_TRACTOR_BEAM_STARTED_HITTING` / `STOPPED_HITTING` plus a 5-second recurring action, and accumulate elapsed firing time.
- Time accrues **only** if the target is in the mission's *friendly group* **and not** in its *tractor group* — an explicit whitelist of legally towable friendlies.
- Crossing a warning multiple posts `ET_FRIENDLY_TRACTOR_REPORT` → an XO voice line.
- On `FriendlyTractorTime ≥ MaxFriendlyTractorTime` it posts **`ET_FRIENDLY_FIRE_GAME_OVER`** — **mission failure.**

There is **no forced release**, anywhere. The prior doc's "progressive penalty system … maximum before forced release" describes a mechanic that does not exist. The warning handler additionally early-outs in multiplayer with nothing but a text banner, so **the penalty is effectively single-player-only.**

### Hardpoint Configuration (Galaxy vs Sovereign)

Both ships use the identical structure — a 3000-HP tractor *system* parenting four 1500-HP *projectors*, everything at RepairComplexity 7.0. The prior doc's Galaxy block omitted the projector count, the projector MaxCondition, and the repair complexity, and mashed the forward/aft variants together.

| | Galaxy | Sovereign |
|---|---|---|
| System MaxCondition / RepairComplexity | 3000 / 7.0 | 3000 / 7.0 |
| System NormalPowerPerSecond | 600 | — |
| Projectors | 4 (2 fwd, 2 aft) | 4 (2 fwd, 2 aft) |
| Projector MaxCondition / RepairComplexity | 1500 / 7.0 | 1500 / 7.0 |
| MaxDamage (fwd / aft) | **50 / 80** | **80 / 80** |
| MaxDamageDistance | 118 | 114 |
| MaxCharge / MinFiringCharge | 5.0 / 3.0 | 5.0 / 3.0 |
| RechargeRate (fwd / aft) | 0.3 / 0.5 | 0.3 / 0.5 |
| DisabledPercentage | 0.75 | 0.75 |

Remember that **MaxCharge, MinFiringCharge and RechargeRate are inert for tractors** (see "Charge gating is dead"). The only values that actually drive behavior are **MaxDamage** (the impulse budget), **MaxDamageDistance** (the falloff knee) and the system's **NormalPowerPerSecond**.

Sovereign impulse bases, for computing what the drag acts on: MaxSpeed 7.5, MaxAccel 1.6, MaxAngularVelocity 0.3, MaxAngularAccel 0.15.

---

## Part 3: OpenBC Claims vs Binary Evidence

### Repair System

| Claim | Verdict | Evidence |
|-------|---------|----------|
| Queue of up to 8 subsystem indices | **WRONG** | No count check in `AddSubsystem`; unbounded chunk-pooled list. Independent of the missing Update. |
| Only top-priority (index 0) repaired each tick | **WRONG** | `IsBeingRepaired` and the Engineering panel both bound their walk by `NumRepairTeams`. Two independent proofs, neither requiring Update. |
| Rate = `max_repair_points × num_repair_teams × dt` | **WRONG in form, but the correct formula is UNVERIFIED** | Only the `÷ RepairComplexity` term is independently proven (`Repair` + `GetRepairPointsNeeded`). The `× repairSystemHealthPct` and `÷ min(queueCount, numTeams)` terms live only in the 0x005652A0 hole. **Do not ship the full formula as spec.** |
| Subsystems below disabled threshold auto-queued | **PARTIALLY CONFIRMED** | `HandleSubsystemRebuilt` queues on `condition < MaxCondition`, which is strictly *broader* than the disabled threshold. |
| Subsystems at 0 HP NOT auto-queued | **CONFIRMED** | Explicit `condition > 0` gate in `AddSubsystem`. |
| Auto-removed when fully repaired | **DOWNGRADED to PLAUSIBLE** | The removal itself is verified (`HandleRepairCompleted` → list-remove). Its *trigger* — the ratio ≥ 1.0 test that posts 0x00800074 — is in the hole, and 0x00800074 has no post site in the corpus. |
| Linked list, not fixed array | **CONFIRMED** | Doubly-linked, 12-byte `{data,next,prev}` nodes, chunk-pooled, grow = 2. |
| Repair system's own health scales the rate | **UNVERIFIED** | Sole evidence was the missing Update. |

### Tractor Beam

| Claim | Verdict | Evidence |
|-------|---------|----------|
| Speed drag `max_damage × dt × 0.1` | **WRONG** | Drag is multiplicative: `× (1 − forceUsed/totalMaxDamage)`, applied to all four engine stats. |
| Tractor damage `max_damage × dt × 0.02` | **REFUTED** *(upgraded from "not found")* | Exhaustive callee enumeration of all five mode handlers reaches no damage entry point. |
| Auto-release when distance > MaxDamageDistance | **REFUTED as stated** | There is **no distance-based release.** Force falls off as `MaxDamageDistance/beamDistance` with no lower bound — it asymptotes toward zero while the beam stays attached. Release happens only when the **ray test finds no geometry.** Falloff ≠ release. |
| Auto-release when the tractor subsystem is destroyed | **UNVERIFIABLE from the tractor path** *(downgraded from "plausible")* | No `IsDisabled` check exists in `FireTick` or any handler. If such a gate exists it lives in the WeaponSystem base fire loop, which was not audited. |
| Auto-release when either ship is destroyed | **CONFIRMED, via a different mechanism than claimed** | The old-target lookup is **by object ID**. A destroyed ship's ID stops resolving and its geometry leaves the set, so the next tick takes the no-hit branch and posts 0x00800080. Release is a *consequence of the object vanishing*, not an explicit check. |
| 6 modes (HOLD/TOW/PULL/PUSH/DOCK1/DOCK2) | **CONFIRMED** | Five handlers; TOW and DOCK_1 share one; `default` is a no-op pass-through. |
| Shield interaction | **CONFIRMED ABSENT** *(upgraded to a positive negative)* | No mode handler reads any shield field or calls any shield function. |
| Friendly tractor time penalty | **CORRECTED** | The UtopiaModule floats are **inert in C++**. The mechanic is entirely `MissionLib.py`, is single-player-only in effect, is gated on friendly-group∖tractor-group membership, and ends in **mission failure**, not forced release. |
| Force scaled by system/projector health | **CONFIRMED, and incomplete** | Also multiplied by the *targeted subsystem's* averaged condition when `system+0xF0` is set. |
| Distance falloff | **CONFIRMED** | `min(1.0, MaxDamageDistance / beamDistance)`. The clamp is real; the constant is a folded literal. |
| Tractor affects all four engine stats | **CONFIRMED** | Four call sites of `GetForceRatio`, one per stat — and the drag **stacks on top of** engine damage rather than replacing it. |

---

## Open Questions

1. **The repair rate formula.** Requires a fresh disassembly of `0x005652A0`–`0x00565517`, which Ghidra never promoted to a function. Until then, only the `÷ RepairComplexity` divisor is spec-grade.
2. **Post sites for 0x00800074 / 0x00800075.** Presumed to live in the same hole. Both appear in the corpus only as MP host-event *subscriptions*.
3. **`TractorBeamSystem::Update` (0x00582460).** Same hole problem, but heavily corroborated by the orphaned `SumProjectorMaxDamage` and the write-once `+0xF8`.
4. **The DOCK_STAGE_1 alignment threshold.** Derived from a startup-initialized global whose value is not resolvable from the decompile. If the global is π, the cone is 20°.
5. **The projector fire driver's two event posts** (`0x0080007D` and `0x0080007C`). `App.py` names `ET_TRACTOR_BEAM_STARTED_FIRING` / `STOPPED_FIRING` in this band, but which numeric maps to which was not pinned.
6. **Does a cloaked ship's tractor fire?** No cloak gate exists anywhere in the projector fire driver, `FireTick`, or any mode handler. If one exists it is in the unaudited WeaponSystem base fire loop. **Do not assume either answer.**
7. **`AddToRepairList`'s second argument.** The `bPostEvent` reading is inferred from the SWIG default (1) plus `HandleSubsystemRebuilt` explicitly passing 0. Not byte-proven.

---

## Related Documents

- [repair-system.md](repair-system.md) — Consolidated repair RE with full wire-format details
- [combat-mechanics-re.md](combat-mechanics-re.md) — Consolidated combat RE (audited 2026-07-13; the source of this doc's corrected repair-gate and tractor-mode findings)
- [damage-system.md](damage-system.md) — Full damage pipeline
- [power-system.md](power-system.md) — Power/reactor system (the tractor system draws via `NormalPowerPerSecond`)
- [ship-navigation.md](ship-navigation.md) — Impulse model, where the tractor drag lands
- [pythonevent-wire-format.md](../protocol/pythonevent-wire-format.md) — PythonEvent (opcode 0x06) wire format
- [v5-evidence-header.md](../guides/v5-evidence-header.md) — v5 evidence header schema
