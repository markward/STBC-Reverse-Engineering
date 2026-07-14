> [docs](../README.md) / [gameplay](README.md) / targeting-system.md

---
title: Ship Targeting State Machine
type: reference
audience: re-engineer
validated: 2026-07-14
methodology: adversarial re-audit (4 agents) against reference/decompiled + raw PE disassembly
binary:
  name: stbc.exe
  size: 6394712
  base: 0x00400000
status: corrected — supersedes the 2026-05-28 "verified" v5 pass, which was wrong in its headline claim
evidence:
  - claim: "Target state IS replicated: client -> host, opcode 0x0D, on every target change of the local player's own ship"
    address: 0x006A1A70
    function: MultiplayerGame::ChangedTargetHandler
    completeness: high
    confidence: high
    note: "Body recovered by raw PE disassembly (Ghidra never created a function here). Gates on IsHost==0 (client) and on evt.dest == MultiplayerGame+0x54 (the local player's ship), then calls SendEventMessage(evt, 0x0D) at 0x006A17C0. Registration at 0x0069EA5B is likewise gated IsHost==0 — CLIENT-ONLY, not SP-only."
  - claim: "The event type rides the wire: TGEvent base serializer writes evt+0x10 (the event ID) into the stream"
    address: 0x006D6130
    function: TGEvent::WriteBinary
    completeness: high
    confidence: high
    note: "Writes RTTI class id, then evt+0x10 (event type), then source obj id and dest obj id. TGObjPtrEvent's override at 0x006D6DC0 appends evt+0x28. So the host reconstructs ET_TARGET_WAS_CHANGED with full addressing."
  - claim: "Host does not relay target changes to peers"
    address: 0x0069F880
    function: MultiplayerGame::ReceiveGenericEvent (opcodes 0x06 and 0x0D)
    completeness: high
    confidence: high
    note: "Deserializes the event and posts it locally. Has no forward-to-peers branch, unlike the event-forward handler at 0x0069FDA0. Corroborated by stock-dedi wire audit: opcode 0x0D observed 31x C->S, 0x S->C."
  - claim: "Target fields are absent from StateUpdate (0x1C) in both directions"
    address: 0x005B17F0
    function: ShipClass::WriteStateUpdate
    completeness: high
    confidence: high
    note: "Full body plus ShipClass::ReadStateUpdate (0x005B21C0) inspected. None of +0x21C/+0x220/+0x224/+0x228..+0x230 appear. The 0x20 (subsystem) and 0x80 (weapon) round-robin windows are byte-budgeted (10 and 6 bytes) with no room for an aim vector."
  - claim: "Event IDs confirmed against the SWIG constant table in .data (ground truth)"
    address: 0x0090342C
    function: (SWIG constant table)
    completeness: high
    confidence: high
    note: "ET_TARGET_WAS_CHANGED=0x800058, ET_TARGET_OFFSET_CHANGED=0x800059, ET_TARGETED_SUBSYSTEM_CHANGED=0x80005A, ET_RESTORE_PERSISTENT_TARGET=0x80005B, ET_SET_TARGET=0x8000E1. 255 ET_ constants recovered by name->value join. No ID shift."
  - claim: "ShipClass::SetTargetHandler (0x005B0E00) is bound to ET_SET_TARGET (0x8000E1), NOT to ET_TARGET_WAS_CHANGED"
    address: 0x005B0E00
    function: ShipClass::SetTargetHandler
    completeness: medium
    confidence: high
    note: "Class-level binding in the ShipClass static event table at 0x005AB7C0. 0x8000E1 has exactly ONE reference in the whole corpus — that registration — and ZERO producers in C++ or in the shipped Python. The handler body is a Ghidra hole. See Open Questions OQ1."
  - claim: "WeaponSystem vtable +0x90 is StopFiring, not OnTargetChanged — so 0x005B0BB0 is ShipClass::StopFiringWeapons (exact shipped name, per swig_ShipClass_StopFiringWeapons @0x0060a640 and App.py binding)"
    address: 0x005B0BB0
    function: ShipClass::StopFiringWeapons
    completeness: high
    confidence: high
    note: "SWIG-confirmed: swig_WeaponSystem_StopFiring (0x006109E0) dispatches vtable+0x90. Corroborated by the function's other caller, the ship-death path 0x005AFEA0, where 'stop firing' is the only sensible reading."
  - claim: "GetNextTarget is a cyclic binary search over the Set's sorted object array, not a linked-list walk"
    address: 0x005AE6D0
    function: ShipClass::GetNextTarget
    completeness: high
    confidence: high
    note: "Calls SetClass::GetNextObject (0x0040FE80), which binary-searches the sorted array at set+0x30 (count at set+0x34) and returns index+1 modulo count. There is no set+0x68 linked list. Candidate filter is vtable+0xCC = ObjectClass::CanTargetObject (SWIG-confirmed)."
  - claim: "SetTargetSubsystem's change-guard compares the wrong field (shipped defect)"
    address: 0x005AE2F7
    function: ShipClass::SetTargetSubsystem
    completeness: high
    confidence: high
    note: "Byte-verified: the guard compares the new subsystem's object id against ship+0x21C (the TARGET SHIP id) instead of ship+0x220 (the target SUBSYSTEM id). IDs are unique, so the guard never hits and ET_TARGETED_SUBSYSTEM_CHANGED is re-posted on every call."
  - claim: "The weapon-system aim refresh in SetTargetSubsystem runs only for the local player's ship"
    address: 0x005AE2C0
    function: ShipClass::SetTargetSubsystem
    completeness: high
    confidence: high
    note: "Whole 4-call cascade is gated on this == GetPlayerShip() (0x004069B0, which returns PlayWindow+0x54). Never runs for AI or remote ships — including host-side."
companions:
  - docs/gameplay/ship-navigation.md
  - docs/gameplay/weapon-firing-mechanics.md
  - docs/gameplay/collision-rate-limiting.md
  - docs/protocol/pythonevent-wire-format.md
  - docs/protocol/tgobjptrevent-class.md
  - docs/protocol/stateupdate.md
  - docs/engine/event-system-architecture.md
supersedes:
  - the 2026-05-28 v5 pass of this same doc (status was "verified"; its §5/§10 conclusion was inverted)
---

# Ship Targeting State Machine

> [!WARNING]
> **This doc was rewritten on 2026-07-14 and reverses its own previous headline.**
> The 2026-05-28 "v5-verified" version claimed target state is *never* transmitted and
> that OpenBC needs *zero work* for targeting replication. **That is wrong.** A
> multiplayer client sends its target change to the host on **every change**, as
> **opcode 0x0D**. The error came from reading `DAT_0097FA8A` under its old, inverted
> label: the gate means **"I am a client"**, not "I am in single-player". This is the
> same flag-name cascade CLAUDE.md warns about, caught in the wild.

> [!NOTE]
> **What is actually true about the wire.** Targeting is *asymmetrically* replicated:
> - **Client → host: YES.** Every target change on a client's own ship is serialized and
>   sent as opcode `0x0D`. Confirmed in the binary and in a stock-dedi capture (31 C→S, 0 S→C).
> - **Host → peers: NO.** The receive handler has no relay branch. Other players' targets
>   never reach you.
> - **StateUpdate (0x1C): NO.** None of the six target fields appear in the per-tick
>   replication path, in either direction.
>
> So an OpenBC server **does** receive targeting information and should not discard it —
> see [§7](#7-openbc-implications). "Zero work" was the wrong conclusion.

Full reverse-engineering of the `ShipClass` targeting subsystem: the six-field state
block, the authoritative (SWIG-derived) function names, the four events, the real
client→host replication path, weapon and AI integration, and three shipped defects.

---

## 0. Correction log vs the 2026-05-28 pass

Every row below is a claim the previous version made that this audit falsified.

| # | Old claim | Corrected finding |
|---|-----------|-------------------|
| C1 | "Target state is NOT replicated. `ChangedTargetHandler` is double-gated **SP-only**. Zero work needed for OpenBC." | **INVERTED.** The gate is `IsHost == 0`, i.e. **client-only**. Clients transmit every target change as **opcode 0x0D**. (And a handler registered by the `MultiplayerGame` constructor cannot be "SP-only" — that object is never constructed in single-player.) |
| C2 | `ShipClass::SetTargetHandler` (0x005B0E00) is one of the handlers for event 0x800058. | **WRONG EVENT.** It is bound to **`ET_SET_TARGET` (0x8000E1)** in the ShipClass class-level event table. 0x8000E1 has zero producers anywhere in the binary or the shipped scripts. See OQ1. |
| C3 | "8 handlers registered via `FUN_006DA130` for `DAT_00800058`." | **API misread.** `FUN_006DA130` takes *no event key* — it is a name→function registrar. Event binding is `FUN_006DB380`. There are **6** real subscribers, and 4 of the 5 addresses the old doc listed were **constructors that register**, not handler bodies. |
| C4 | "TGObjPtrEvent, factory ID 0x2C." | **`FUN_00717B70(N)` is `operator new(N)` — N is a size.** 0x2C is `sizeof(TGObjPtrEvent)`. The real factory ID is **0x010C**. This removes an apparent contradiction with [tgobjptrevent-class.md](../protocol/tgobjptrevent-class.md). |
| C5 | "`evt+0x28` = the new target's ID." | **It is the PREVIOUS target's ID** — captured before the field is overwritten. Hence the event's real name: *TARGET_**WAS**_CHANGED*. |
| C6 | "`Ship_NotifySubsystemsTargetChanged` calls `subsys.vtable[+0x90]` = OnTargetChanged." | **vtable +0x90 is `WeaponSystem::StopFiring`** (SWIG-confirmed). 0x005B0BB0 is **`ShipClass::StopFiringWeapons`**: changing target *stops all fire*. (Exact shipped name — no "All" — confirmed 2026-07-14 against the SWIG export table and the `App.py` binding.) |
| C7 | "`Ship_CycleNextTarget` walks a linked list: count `set+0x34`, head `set+0x68`." | **`set+0x68` is fabricated.** It is a **cyclic binary search** over the Set's *sorted object array* at `set+0x30`. |
| C8 | "`+0x228..+0x230` = manual cursor world position / auto-tracked world pos." | **It is an offset in the TARGET'S LOCAL FRAME**, not world space. Both the auto and manual paths prove it. |
| C9 | "`DAT_009A2878` is the world-center origin sentinel." | It is an **uninitialized BSS zero vec3** (`TGPoint3::ZERO`) reused across a dozen unrelated classes. In context it means "aim at the target's local origin", not "the world origin". |
| C10 | "`Ship_InitTargetState` (0x005AB970) initialises the target state." | It is a **general `ShipClass` member-init routine** writing ~45 fields from +0x0D8 to +0x2FC. The 6 target fields are a slice of it. Naming it after targeting misleads. **Callers (the old doc's open question): the two ShipClass constructors, 0x005ABDC0 and 0x005ABF30.** |
| C11 | "`SetTargetSubsystem` calls `FUN_00585580` 4x for 5 slot heads incl. `ship+0x70C`." | **4 calls, 4 slots** (+0x2B8, +0x2B4, +0x2BC, +0x2D4). **`+0x70C` does not exist** — it is Ghidra's decimal `700` (= 0x2BC) misread as hex. |
| C12 | "Cascades to the subsystem aim cache at `subsys+0x40..+0x4C`." | **Fabricated offsets.** `ShipSubsystem+0x40` is `parentShip`. The real caches are a per-target record list at `weaponSystem+0xC4` and the per-weapon block `weapon+0x8C` (target id) / `+0x90..+0x98` (aim offset). |
| C13 | "Phaser fire functions never read the target; it is fetched upstream and passed down." | The **weapon fire loop at 0x00584600** reads the ship's target directly through `GetTarget`/`GetTargetOffsetTG` and lazily fills the per-weapon cache. |
| C14 | "AI scoring adds `_DAT_00888860` (the shared-target weight)." | **`_DAT_00888860` does not exist anywhere in the corpus.** The scorer uses **nine per-AI weights** read from a config object at `+0xA0..+0xC0`. |
| C15 | "Event 0x80005B is consumed by `FUN_0054B6E0`." | **Fabricated.** 0x80005B (`ET_RESTORE_PERSISTENT_TARGET`) has **zero** subscribers — it is a *second* orphan event. `FUN_0054B6E0` is a teardown helper that **un**registers a handler. |
| C16 | "`FUN_00538FC0` is the mouse-click subsystem handler." | It is the **persistent-target restore** path — it fires only when you have *no* target. |
| C17 | "`FUN_00567C20` clears the target if a just-died ship was non-friendly." | It is the **targetability-changed** path (`SetTargetable(false)` → clear the player's target). Nothing to do with death or faction. The real death path is **0x005AFEA0**. |
| C18 | "`DEAD_Ship_SaveCheckpoint` (0x005B0FA0) — zero callers, cut savegame code." | **"Dead" is not established.** The evidence was a byte-pattern search for direct calls — exactly the method that **cannot see vtable dispatch**. It sits in a live, virtual-dispatched object Save chain. **Drop the `DEAD_` prefix.** |

What **survived** the audit: the six-field layout, the event ID numbering (no shift), the
0x800059 orphan finding (in fact *strengthened*), and the negative StateUpdate result.

---

## 1. Field Layout

Six fields on `ShipClass`, written by the constructor's member-init routine (0x005AB970).

| Offset | Size | Type | Name | Init | Notes |
|--------|------|------|------|------|-------|
| +0x21C | 4 | u32 | `targetId` | 0 | **Object ID, not a pointer.** Resolved against the ship's own Set. 0 = no target |
| +0x220 | 4 | u32 | `targetSubsystemId` | 0 | Subsystem object ID, resolved via the *global* ID hash. Defaults to the target's **hull** |
| +0x224 | 1 | u8 | `bUseTargetOffset` | 0 | 1 = use the explicit offset below; 0 = derive it from the targeted subsystem |
| +0x225..+0x227 | 3 | — | padding | — | struct align |
| +0x228 | 4 | f32 | `targetOffset.x` | 0.0 | **Offset in the TARGET'S LOCAL FRAME** |
| +0x22C | 4 | f32 | `targetOffset.y` | 0.0 | |
| +0x230 | 4 | f32 | `targetOffset.z` | 0.0 | |

**The offset is target-local, not world-space** (correcting C8). Two independent proofs:

- **Auto path** (`GetTargetOffsetTG`, 0x005AE650): copies the *targeted subsystem's* damage
  point — a ship-local vec3. Callers that want it in world space must rotate it by the
  target's orientation and add the target's world position, which is exactly what the HUD
  code at 0x004F… does.
- **Manual path** (`0x00509CE0`): takes the picked world point, subtracts the target's world
  position, divides by the target's scale, and **un-rotates it by the target's orientation**
  before handing it to `UseTargetOffsetTG(1, v)`.

The consequence is worth stating plainly: an aim offset **rides the target as it moves and
turns**. It is a point *on the enemy hull*, not a point in space.

`DAT_009A2878/7C/80` (correcting C9) is not a "world-center sentinel". It lives past the
end of `.data`'s file-backed range — it is **BSS, zero-filled at load**, never written
anywhere in the corpus, and reused as a shared `TGPoint3::ZERO` by unrelated classes. Here
it means *"aim at the target's local origin"*.

---

## 2. Authoritative Names (SWIG)

The previous pass invented `Ship_*` names. Every one of them has a **real** name, recovered
from the SWIG `PyMethodDef` table — which per CLAUDE.md is ground truth. Use these.

| Address | Real name | Old invented name |
|---------|-----------|-------------------|
| 0x005AE170 | `ShipClass::GetTarget()` | Ship_GetTargetObject |
| 0x005AE1B0 | `ShipClass::SetTarget(objectId)` | Ship_SetTargetByObjectHandle |
| 0x005AE1E0 | `ShipClass::SetTarget(name)` — the Python-visible one | Ship_SetTargetByName |
| 0x005AE210 | `ShipClass::SetTarget(ObjectClass*, ShipSubsystem*)` — internal 2-arg hub | Ship_SetTarget |
| 0x005AE2C0 | `ShipClass::SetTargetSubsystem()` | (same) |
| 0x005AE430 | `ShipClass::UseTargetOffsetTG(bool, TGPoint3*)` | Ship_SetTargetOffset |
| 0x005AE630 | `ShipClass::GetTargetSubsystem()` | (same) |
| 0x005AE650 | `ShipClass::GetTargetOffsetTG()` | Ship_GetTargetOffsetVec |
| 0x005AE6D0 | `ShipClass::GetNextTarget()` | Ship_CycleNextTarget |
| 0x005AE070 | `ShipClass::SetTargetable(bool)` | (missed) |
| 0x005B0BB0 | `ShipClass::StopFiringWeapons()` | Ship_NotifySubsystemsTargetChanged ❌ |
| 0x005AB970 | `ShipClass::InitMembers()` (~45 fields) | Ship_InitTargetState ❌ |
| 0x0040FE80 | `SetClass::GetNextObject(id)` | (missed) |
| 0x0040FF00 | `SetClass::GetPreviousObject(id)` | (missed) |
| vt +0xC8 | `ObjectClass::IsTargetable()` | (missed) |
| vt +0xCC | `ObjectClass::CanTargetObject(ObjectClass*)` | "IsValidTargetCandidate" |
| WeaponSystem vt +0x90 | `WeaponSystem::StopFiring()` | "OnTargetChanged" ❌ |

Note `GetTargetOffsetTG` is a **mutating getter**: on the auto path it recomputes and
*writes back* +0x228..+0x230 before returning them. Worth knowing before you model it as pure.

---

## 3. State Machine

### `ShipClass::SetTarget(obj, subsys)` — 0x005AE210, the one hub

Every other setter funnels here, and this is one of only **three** places in the entire
binary that write `+0x21C` (the others are the constructor init and the stale-target
auto-clear inside `GetTarget`). Sequence:

1. Resolve the **current** target (`GetTarget`).
2. Guard: proceed only if the current target is NULL **or** differs from the new one.
   (Quirk: a currently-NULL target always enters the block, even when setting NULL again.)
3. Write `+0x21C` = the new object's ID — or **0** if the new object is NULL *or is not in a
   Set*. Object-not-in-a-set is treated as no target.
4. Call **`StopFiringWeapons`** (0x005B0BB0). Changing target **stops all fire** — this is
   the single most consequential behavior the old doc got wrong (C6). It walks the
   subsystem list at `ship+0x284`, keeps only entities of type `0x801D` (WeaponSystem), and
   calls `StopFiring` on each.
5. Post **`ET_TARGET_WAS_CHANGED`** (0x800058) as a `TGObjPtrEvent`: `dest` = the ship,
   `source` = the subsystem argument, and payload `+0x28` = the **previous** target's ID (C5).
6. **Unconditionally** — outside the change guard — call `SetTargetSubsystem(subsys)`.

### `ShipClass::SetTargetSubsystem()` — 0x005AE2C0

- **Defaulting:** if called with NULL, and the current target is a `ShipClass` (type 0x8008),
  it selects the target's **hull** (`target+0x2C4`) as the target subsystem. Targeting a
  ship therefore auto-aims at its hull. Targeting a non-ship (planet, nav point) clears
  `+0x220` and still posts the event.
- **Shipped defect (D1):** the "did it change?" guard compares the new subsystem's ID against
  **`+0x21C` (the target *ship* ID)** instead of `+0x220`. Object IDs are unique, so the guard
  effectively never hits: `+0x220` is rewritten, the aim offset is reset, and
  `ET_TARGETED_SUBSYSTEM_CHANGED` is re-posted on **every call** — including when you
  re-select the subsystem you already had. Byte-verified at 0x005AE2F7.
- Calls `UseTargetOffsetTG(0, NULL)` to return to auto-aim.
- **Local-player-only gate (missed by the old doc):** the weapon-system aim refresh below runs
  only when `this == GetPlayerShip()`. It never runs for AI ships or, on a host, for remote
  players' ships.
- Refreshes aim on **four** weapon-system slots (C11) — `ship+0x2B8`, `+0x2B4`, `+0x2BC`,
  `+0x2D4` — via `WeaponSystem::SetTargetAimPoint` (0x00585580), passing the new subsystem's
  damage point. That function updates the per-target aim record and then **invalidates** every
  weapon still locked on the old whole-ship target.
- Posts `ET_TARGETED_SUBSYSTEM_CHANGED` (0x80005A).

### `ShipClass::UseTargetOffsetTG(bUse, offset)` — 0x005AE430

Writes the flag at `+0x224` unconditionally. Then:

- **bUse = 1 with a vector:** stores it at `+0x228..+0x230` and cascades it.
- **bUse = 0 (clear):** **early-returns if the flag did not change** — so the
  `UseTargetOffsetTG(0, NULL)` call inside `SetTargetSubsystem` is a **no-op whenever the ship
  was already in auto mode**. Otherwise it recomputes the auto offset from the targeted
  subsystem's damage point and cascades that.
- **The cascade** (correcting C12) walks the ship's WeaponSystems and, for each:
  - finds the per-target aim record in the list at `weaponSystem+0xC4` (record layout:
    `+0x0` target id, `+0x4..+0xC` offset) and writes the offset there;
  - then loops the weapon array and, for every weapon whose cached target
    (`weapon+0x8C`) is the current target, writes `weapon+0x90..+0x98` = the offset.
- Posts `ET_TARGET_OFFSET_CHANGED` (0x800059) — **which nothing listens to.** See §4.

### `ShipClass::GetTarget()` — 0x005AE170

A resolver with a side effect: it looks the ID up in the ship's Set and **auto-clears
`+0x21C`** if the object is gone *or has left its Set*. Two consequences worth designing for:

- A target that leaves your Set is silently dropped — no event, no notification.
- If the *ship itself* has no Set, it returns "no target" **without** clearing the field.

### `ShipClass::GetNextTarget()` — 0x005AE6D0

The "next target" cycle. Correcting C7, it is **not** a linked-list walk:

- Seeds its cursor from `+0x21C` — the current target — which the old doc did get right.
  (This is also the resolution of the old "`+0x87` fabricated field" claim: `[0x87]` is
  DWORD-array indexing, and `0x87 * 4 = 0x21C`. Same field.)
- Calls `SetClass::GetNextObject` (0x0040FE80), which **binary-searches the Set's sorted
  object array** at `set+0x30` (count at `set+0x34`) and returns the element at
  `foundIndex + 1`, **wrapping to 0**. Literally "the object after this ID, cyclically".
- Filters each candidate through the ship's **`CanTargetObject`** (vtable +0xCC) — the *only*
  filter in this function. Any cloak / faction / range / alive rule lives inside that virtual,
  whose body is **not in the corpus** (a vtable blind-spot function).
- Bounded by the object count, so it terminates; calls `SetTarget` on the first accepted
  candidate.

There is **no `GetPreviousTarget`** on ShipClass, and no "nearest enemy" helper nearby.
`SetClass::GetPreviousObject` exists and is SWIG-exposed, but ShipClass never calls it.

---

## 4. Events

All four IDs are **confirmed against the SWIG constant table in `.data`** — a name→value join
that is ground truth. **There is no ID shift** (unlike the sensor subsystem, where the old docs
were off by three).

| ID | Real name | Posted by | Subscribers |
|----|-----------|-----------|-------------|
| 0x800058 | `ET_TARGET_WAS_CHANGED` | `SetTarget` (sole site) | **6** — see below |
| 0x800059 | `ET_TARGET_OFFSET_CHANGED` | `UseTargetOffsetTG` (sole site) | **ZERO — orphan** |
| 0x80005A | `ET_TARGETED_SUBSYSTEM_CHANGED` | `SetTargetSubsystem` (sole site) | 1 C++ (`STTargetMenu`) + 1 Python |
| 0x80005B | `ET_RESTORE_PERSISTENT_TARGET` | the persistent-target restore path (0x00538FC0) | **ZERO — orphan** |
| 0x8000E1 | `ET_SET_TARGET` | **nothing, anywhere** | 1 C++ (`ShipClass::SetTargetHandler`) + 2 Python bridge menus |

### 0x800058 — the six real subscribers

Correcting C3: binding is done by `FUN_006DB380`, and these are the only six sites. The
address is the **registrar** (usually a constructor); the name is the handler.

| Registrar | Handler | Note |
|-----------|---------|------|
| 0x004FE560 | `MapWindow::TargetChangedHandler` | starmap |
| 0x00537BE0 | `STTargetMenu::TargetChanged` | target-info panel |
| 0x00546DC0 | `ShipDisplay::HandleChangeTarget` | HUD |
| 0x00547B10 | `TacWeaponsCtrl::HandleTargetChanged` | HUD |
| 0x0054B2F0 | `WeaponsDisplay::HandleTargetChanged` | HUD (un-registered again by 0x0054B6E0 on teardown) |
| 0x0069E590 | `MultiplayerGame::ChangedTargetHandler` | **registered only on clients — see §5** |

Plus one Python subscriber the old doc missed: `Camera.py` hooks `ET_TARGET_WAS_CHANGED` on
the player's ship instance.

### 0x800059 — orphan, and *deliberately* so

`ET_TARGET_OFFSET_CHANGED` is posted on every offset change and **nothing consumes it** — zero
C++ registrations, and the shipped Python subscription for it is **commented out**, with its
handler function re-pointed at `ET_TARGETED_SUBSYSTEM_CHANGED` instead. The handler still
exists. That is not an unwired event; that is an event somebody **abandoned on purpose**.

Weapons still learn about offset changes — but by the direct cache write in §3, not by
broadcast. If OpenBC wants a manual-aim reticle, it must drive its own UI path.

### 0x80005B — a second orphan

`ET_RESTORE_PERSISTENT_TARGET` is posted by the persistent-target restore path and has **zero**
subscribers (correcting C15).

---

## 5. Network Behavior — asymmetric replication

This is the section the previous pass got backwards.

### The gate says *client*, not *single-player*

The `MultiplayerGame` constructor registers `ChangedTargetHandler` for `ET_TARGET_WAS_CHANGED`
**only when `DAT_0097FA8A == 0`**. Per the corrected flag table in CLAUDE.md, `0x0097FA8A` is
**IsHost** (1 = host or SP, 0 = client). So:

- The handler is registered **only on multiplayer clients**.
- It cannot be "SP-only" — `MultiplayerGame` is **never constructed in single-player**.

The polarity is independently confirmed *within the same constructor*: the same flag `!= 0`
guards the block that registers `HostEventHandler` and the checksum handlers, and
`ShipClass::WriteStateUpdate` uses `== 0` to select the client-side wire law (weapon
round-robin + anti-cheat hash) that matches 30k+ captured packets.

### The handler body (recovered by raw disassembly)

Ghidra never created a function at 0x006A1A70, so it is absent from `reference/decompiled`.
Disassembled from the PE, it is eleven instructions and does exactly three things:

1. **Return immediately if `IsHost != 0`.** (Redundant with the registration gate — same predicate.)
2. **Return unless the event's `dest` is the local player's own ship** (`MultiplayerGame+0x54`).
   A client reports *only its own* target, never an AI's or another player's.
3. Otherwise call `SendEventMessage(event, 0x0D)` at 0x006A17C0.

`SendEventMessage` serializes the event through its own virtual writer and ships it with a
leading opcode byte, reliably, to the host. And the **event type rides the wire**: the base
`TGEvent` serializer writes the RTTI class id, then `evt+0x10` — the event ID itself — then the
source and dest object IDs; `TGObjPtrEvent` appends `evt+0x28`. So the host reconstructs a
fully-addressed `ET_TARGET_WAS_CHANGED`.

### What the host does with it

The dispatcher routes **opcode 0x06 and 0x0D to the same handler** (0x0069F880), which
reconstructs the event from the stream, re-resolves its object IDs to local pointers, and
**posts it locally**. It has **no forward-to-peers branch** — unlike the generic event-forward
handler at 0x0069FDA0, which explicitly relays when it is the host.

The stock-dedi capture agrees exactly: **opcode 0x0D — 31 packets client→server, 0 server→client.**

### Summary of the wire

```
CLIENT                                       HOST                         OTHER CLIENTS
  SetTarget()                                                                  
    ship+0x21C = id                                                            
    post ET_TARGET_WAS_CHANGED  ──┐                                            
                                  │                                            
  ChangedTargetHandler            │  (registered iff IsHost == 0)              
    [own ship only]               │                                            
    SendEventMessage(evt, 0x0D) ──┼── opcode 0x0D ──►  reconstruct event       
                                                       post locally            
                                                       (no relay)  ──── ✗ ────► nothing
```

- **Not in StateUpdate (0x1C).** Verified against the full bodies of both
  `WriteStateUpdate` (0x005B17F0) and `ReadStateUpdate` (0x005B21C0). The subsystem and weapon
  round-robin windows are byte-budgeted (10 and 6 bytes respectively) — there is physically no
  room for a 12-byte aim vector. This negative result from the old doc **stands**.
- **Not in ObjCreate (0x02/0x03).** The ship deserializer reads position, orientation, speed,
  two strings and subsystem health. No target fields.
- **Not broadcast to peers.** Other players' targets are genuinely invisible to you. A HUD that
  wants to show "X is targeting Y" must infer it from firing events — the generic `TGEvent`
  wire layout carries source and dest object IDs, so `StartFiring` (0x07) inherently identifies
  the target.

### The unresolved half: does the host *apply* it?

Honest limit of this audit. The received event is `ET_TARGET_WAS_CHANGED` (0x800058), and **no
C++ handler bound to 0x800058 writes a remote ship's `+0x21C`** — the five non-MP subscribers
are all UI. The one function that *would* write it, `ShipClass::SetTargetHandler` (0x005B0E00),
is bound to **`ET_SET_TARGET` (0x8000E1)** — a different event, which **nothing in the binary
or the shipped scripts ever posts**. Its body is a Ghidra hole.

So the shape is unmistakably that of a client→host target-report channel with a matching
remote-apply handler, but the two ends do not visibly connect in the recoverable code. See
**OQ1**. What is *certain* is the transmission: the packets are sent, and a stock dedicated
server receives 31 of them a session.

---

## 6. Weapons, AI, and UI integration

### Weapons

- **Changing target stops all fire** (`StopFiringWeapons`, §3 step 4). This is a *behavioral*
  rule, not a bookkeeping detail — OpenBC must reproduce it or weapons will keep firing through
  a target switch.
- The per-weapon aim cache is `weapon+0x8C` (target ID, SWIG-confirmed by `Weapon::GetTargetID`)
  and `weapon+0x90..+0x98` (aim offset). It is filled **lazily inside the weapon fire loop**
  (0x00584600), which reads the ship's `GetTarget()` and `GetTargetOffsetTG()` whenever a weapon
  has no cached target — correcting C13. `UseTargetOffsetTG` then refreshes `+0x90..+0x98` for
  weapons already locked on that target.
- The WeaponSystem also keeps a **per-target aim record list** at `weaponSystem+0xC4`, so an
  aim point is remembered *per target*, not just for the current one.

### Collision rate limiting

`FUN_005A22A0` reads targets, but the old doc had the **direction inverted**. The test is
*"is that other ship targeting **me**?"* — it resolves the other ship and compares *its* target
against `this`. On a match it **skips the distance-band cooldown inflation** and uses the base
cooldown. (The old doc's "Ship vtable +0x13C" attribution is also unsupported.)

> [!CAUTION]
> **RETRACTED 2026-07-14 — this section's operational conclusion was BACKWARDS.**
>
> It used to read: *"A server that ignores opcode 0x0D evaluates that gate against a permanently-zero
> target on every remote ship — a plausible contributor to the unexplained collision-event storm."*
> **That hypothesis predicts the opposite of the observed bug and is dead.**
>
> The mechanism described above is correct, but note what it *means*: matching the gate **skips the
> distance-band inflation and keeps the small base cooldown**. A smaller cooldown permits **more**
> events. So the gate is a **bonus, not a penalty** — and a permanently-zero target means the ladder
> **always** runs, the cooldown is **always** inflated, and the server becomes **stricter**. It predicts
> **fewer** collision events, not a 1000× storm.
>
> The refutation is stronger still: the ladder only inflates at **range** (`d >= 114` on the tight
> ladder, `d >= 170` on the loose one — `05_game_mission.c:52342-52360`). At actual collision range
> (`d ≈ 0`) **the ladder does nothing at all**, targeted or not. The gate is irrelevant to colliding
> ships by construction.
>
> The storm's cause remains **unknown**. Three other hypotheses have also been refuted; see
> [CLAUDE.md § Known Issues](../../CLAUDE.md) for the current state and the one measurement that would
> move it forward (recovering `ShipClass::CollisionEffectHandler` @ `0x005AF9C0`, which has no Ghidra
> body and is the rate limiter's missing caller).

The opcode-0x0D replication finding stands on its own merits (target state **is** replicated
client→host), but it does **not** bear on the collision-event storm.

### AI

`FUN_00489BD0` is the **AI target-selection scorer** (its caller builds a candidate list and
takes the argmax). Correcting C14, the fabricated `_DAT_00888860` "shared target weight" does
not exist. The score is a **nine-term weighted sum**, with all nine weights read from a per-AI
config object at `+0xA0..+0xC0`. Terms include: whether this is already my target (matched by
*name* or by ID depending on an AI mode flag), a **count** of how many other ships in the Set are
targeting this candidate (× a per-AI weight — the real "shared target" mechanism), shield state,
subsystem count, an inverse-distance term, and a **`"Priority"` key pulled from a Python dict on
the candidate**. That Python hook is a genuine extension point the old doc missed entirely.

### UI and the persistent target

- **0x00538590** — left-click target acquisition. Gated on `CanTargetObject`.
- **0x00538FC0** — **persistent-target restore** (correcting C16), not a subsystem click. It
  fires only when you have *no* target, re-resolves a remembered object/subsystem ID pair
  (recorded by 0x00538560 and 0x00538690), checks the ship is still **alive** and still
  targetable, posts `ET_RESTORE_PERSISTENT_TARGET`, then re-targets. This is how your target
  survives a transition that would otherwise drop it.
- **0x00509CE0** — the manual-aim pick: raycasts the target's geometry and inverse-transforms
  the hit into target-local space (§1).
- **0x005AFEA0** — the **real** death path: clears the target and stops all weapons.
- **0x00567C20** — targetability-changed: when an object becomes untargetable, the *player's*
  target is cleared if it was that object (correcting C17).

---

## 7. OpenBC Implications

**Revised from the previous pass, which told you to do nothing.**

- **The server must parse opcode 0x0D.** Clients send it on every target change of their own
  ship. It is a generic serialized-event message (shared with opcode 0x06), so decoding it means
  decoding the `TGEvent` wire layout — see [pythonevent-wire-format.md](../protocol/pythonevent-wire-format.md).
  At minimum, do not treat it as unknown/garbage.
- **Track each client's declared target server-side.** It is the only targeting signal you get,
  and at least one shipped gameplay gate — the collision-rate-limiter's "is that ship targeting
  me" test — reads it. Ignoring 0x0D means that gate is permanently false for remote ships.
- **Do not broadcast targets to peers.** Stock does not, and matching the stock HUD means a
  client can only infer other players' targets from firing events.
- **Do not put target state in StateUpdate.** Stock does not, and the round-robin windows have
  no room for it anyway.
- **Reproduce "changing target stops all fire."** This is a real gameplay rule (§6).
- **Aim offsets are target-local.** Store and replicate them in the target's frame, not world space.
- **Manual-aim feedback has no engine broadcast.** Event 0x800059 is orphan by design; wire your
  own UI path.

---

## 8. Shipped Defects

| # | Defect | Effect |
|---|--------|--------|
| **D1** | `SetTargetSubsystem`'s change-guard compares the new subsystem's ID against `+0x21C` (the target **ship** ID) instead of `+0x220` (the target **subsystem** ID). Byte-verified at 0x005AE2F7. | The guard never hits. `+0x220` is rewritten, the aim offset is reset to auto, and `ET_TARGETED_SUBSYSTEM_CHANGED` is re-posted on **every** call — even when re-selecting the subsystem you already had. |
| **D2** | `ET_TARGET_OFFSET_CHANGED` (0x800059) is posted on every offset change with zero subscribers; the shipped Python subscription is commented out. | Dead broadcast every time a player drags their aim point. Harmless but pure waste. |
| **D3** | `ET_RESTORE_PERSISTENT_TARGET` (0x80005B) is posted with zero subscribers. | Same — dead broadcast. |

---

## 9. Open Questions

- **OQ1 (the important one): how does a host apply a received target change?** The receive path
  posts `ET_TARGET_WAS_CHANGED`; the only function that writes a ship's target from an event
  payload (`ShipClass::SetTargetHandler`, 0x005B0E00) is bound to `ET_SET_TARGET` (0x8000E1),
  which has **no producer** in the binary or the shipped scripts. Both that handler's body and
  `ChangedTargetHandler`'s original Ghidra function are vtable/handler blind spots. Resolving
  this needs either a raw disassembly of 0x005B0E00 or a live packet-capture experiment
  (change target on a client, watch whether the host's ship object updates). **Until then, do not
  claim the host applies it — only that the client sends it.**
- **`ObjectClass::CanTargetObject` (vtable +0xCC)** — the sole candidate filter for target
  cycling, and its body is not in the corpus. Every cloak / faction / range / alive rule for
  targeting lives inside it. High-value recovery target.
- **0x005B0FA0** — a stream Save serializer that writes the whole ship field block. The old doc
  branded it dead code from a byte-pattern search that cannot see vtable dispatch; it sits in a
  live virtual Save chain. Whether the savegame feature actually shipped is still open — but
  the `DEAD_` prefix is unearned. Cross-check with
  [cut-content-analysis.md](../analysis/cut-content-analysis.md) and note that
  [tgset-system.md](tgset-system.md) currently repeats the "cut savegame" claim on this doc's
  old authority.

---

## 10. Corpus Gaps

Stated explicitly, because the previous pass's confidence came partly from not noticing these.
The following have **no Ghidra function body** and are absent from `reference/decompiled/` —
an MCP or grep miss on them is **not** evidence the code is absent (see CLAUDE.md's `.rdata`
vtable blind-spot warning):

- **0x006A1A70** `MultiplayerGame::ChangedTargetHandler` — recovered here by raw PE disassembly.
- **0x005B0E00** `ShipClass::SetTargetHandler` — **not** recovered; drives OQ1.
- **0x005B0FA0** — the Save serializer.
- **`ObjectClass::CanTargetObject`** (vtable +0xCC) and the whole 0x006A0C60–0x006A1A70 MP handler block.
