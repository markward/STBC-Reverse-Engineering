> [docs](../README.md) / [gameplay](README.md) / cloaking-state-machine.md

---
title: Cloaking Device State Machine — Complete Reverse Engineering
type: reference + explanation
audience: re-engineer
validated: 2026-07-13
methodology: FUNCTION_DOC_WORKFLOW_V5
binary:
  name: stbc.exe
  size: 6182400
  base: 0x00400000
status: partial
evidence:
  - claim: "CloakingSubsystem is 0xBC bytes; PoweredSubsystem base occupies 0x00-0xA7; cloak's own fields are 0xA8-0xBB"
    address: 0x0055E400
    function: CloakingSubsystem_ScalarDeletingDtor
    confidence: high
    note: "Allocation size confirmed at both the ship-setup allocation site and the scalar-deleting destructor's operator delete size. Sensor (0xCC) and ShieldGenerator (0x15C) differ."
  - claim: "ship+0x2DC = CloakingSubsystem*, ship+0x2C0 = ShieldGenerator*, ship+0x2C8 = SensorSubsystem* (all populated by the ship subsystem-setup switch, property class IDs 0x813A / 0x8137 / 0x8139)"
    address: 0x005B3FB0
    function: Ship__SetupProperties
    confidence: high
  - claim: "CloakingSubsystem ctor at 0x0055E2B0 installs vtable 0x00892C04, chains to PoweredSubsystem base ctor 0x00562240 (vtable 0x00892D98), zeros exactly +0xA8/+0xAC/+0xAD/+0xB0/+0xB4, and overrides the inherited power-curve selector at +0xA0 to 2"
    address: 0x0055E2B0
    function: CloakingSubsystem_Ctor
    confidence: high
    note: "2026-07-13 audit: the previous revision's ctor description (zeroing +0xB8/+0xBC/+0xC4/+0xC8 and setting +0xC0=2) was SensorSubsystem_Ctor's body, left behind by the rev-2 identity fix. Those offsets do not exist on a 0xBC-byte object."
  - claim: "CloakingSubsystem destructors: 0x0055E430 (base, restores vtable, releases the refcounted effect object at +0xA8, chains to PoweredSubsystem dtor 0x00562380) and 0x0055E400 (scalar deleting, frees 0xBC bytes)"
    address: 0x0055E430
    function: CloakingSubsystem_Dtor
    confidence: high
    note: "2026-07-13 audit: corrects the prior claim of 0x00566E50, which is SensorSubsystem's dtor (it frees a linked list hanging off +0xBC — an offset the cloak object does not have)."
  - claim: "Tick FUN_0055E500 drives the timer (state 2 counts up, state 5 counts down, progress = timer / CloakTime), retries cloak engagement every frame while tryingToCloak is set, and force-decloaks at state 3 when efficiency (+0x94) drops below 0.8"
    address: 0x0055E500
    function: CloakingSubsystem_Update
    confidence: high
    note: "The 0.8 threshold is an inlined literal. The symbol DAT_0088D4EC cited by the prior revision does not exist anywhere in the decompiled corpus."
  - claim: "Energy-failure decloak issues two BeginDecloak calls (StopCloaking already begins a decloak, then the tick falls through and begins another) — ET_DECLOAK_BEGINNING is posted twice and the Uncloak sound restarts"
    address: 0x0055E500
    function: CloakingSubsystem_Update
    confidence: high
    note: "2026-07-13 audit: previously undocumented shipped quirk."
  - claim: "FUN_0055F110 is the shared Begin(De)Cloak entry: param==1 cloaks (early-returns with no state change when the power check FUN_0056C350 refuses), anything else decloaks"
    address: 0x0055F110
    function: CloakingSubsystem_BeginTransition
    confidence: high
  - claim: "0x0055F538 and 0x0055F725 are interior instruction addresses, not functions: 0x0055F538 is the ET_CLOAK_COMPLETED post site inside InstantCloak (FUN_0055F3E0); 0x0055F725 is the same post site inside CloakComplete (FUN_0055F6D0)"
    address: 0x0055F3E0
    function: CloakingSubsystem_InstantCloak
    confidence: high
    note: "2026-07-13 audit: the prior revision's evidence block listed both as function addresses."
  - claim: "Event 0x00800077 = ET_CLOAK_BEGINNING, posted only from the cloak path of FUN_0055F110; no C++ handler is registered for it"
    address: 0x0055F110
    confidence: high
  - claim: "Event 0x00800078 = ET_CLOAK_COMPLETED, posted from CloakComplete (FUN_0055F6D0) and InstantCloak (FUN_0055F3E0); consumed by STTargetMenu::ObjectCloaked and the AI's target-gone handlers (0x00489470 / 0x00489570)"
    address: 0x0055F6D0
    confidence: high
  - claim: "Event 0x0080007B = ET_SHIELDS_SET_STATE, a bool-payload event targeted at the ShieldGenerator; sole registered handler is ShieldClass::HandleSetShieldState"
    address: 0x0055F110
    confidence: high
    note: "2026-07-13 audit: prior revision called this an unnamed 'shield visibility delayed event'. The bool lives in the event's flag word; the cloak paths clear it (shields off) and the decloak path sets it (shields on) — the two idioms the prior doc reported as 'flag 0xFEFF' and 'flag |= 0x01' are the same bit written to opposite values."
  - claim: "DecloakComplete restores the shield generator's POWER MULTIPLIER (+0x90) to 1.0 via PoweredSubsystem::SetPowerMultiplier (FUN_00562430) when it has fallen to <= 0 — it does not touch shield HP"
    address: 0x0055F7F0
    function: CloakingSubsystem_DecloakComplete
    confidence: high
    note: "2026-07-13 audit: corrects the prior revision's 'resets shield HP to 1.0' claim. No cloak function writes the shield HP array."
  - claim: "0x008000E2/0x008000E4 are the MultiplayerGame-side NOTIFY events (outbound relay, become opcodes 0x0E/0x0F); 0x008000E3/0x008000E5 are the inbound subsystem commands"
    address: 0x0069E590
    confidence: high
  - claim: "The real inbound network handlers are CloakingSubsystem::StartCloakingHandler (FUN_0055F9D0) and StopCloakingHandler (FUN_0055FA00). They set +0xAD and call FUN_0055F110 directly, bypassing StartCloaking/StopCloaking, bracketed by an echo-suppression guard at +0xB8"
    address: 0x0055F9D0
    confidence: high
    note: "2026-07-13 audit: the prior revision attributed this role to FUN_00549A50, which is actually TacWeaponsCtrl::HandleCloakToggle (a tactical-console UI handler bound to event 0x008000B0)."
  - claim: "Handler registration is a two-stage pair: FUN_0055E4A0 binds handler names to functions; FUN_0055E4D0 binds event IDs 0x008000E3/0x008000E5 to those names on the CloakingSubsystem class registry"
    address: 0x0055E4D0
    confidence: high
  - claim: "StateUpdate flag 0x40 replicates the PoweredSubsystem isOn byte (+0x9C) as a single packed bit, tracked against tracker+0x2E; the reader consumes the bit BEFORE its NULL check on ship+0x2DC, so the stream never desyncs on cloakless ships"
    address: 0x005B17F0
    function: Ship_WriteStateUpdate
    confidence: high
  - claim: "A SECOND replication channel exists: CloakingSubsystem::WriteState (FUN_0055F970) / ReadState (FUN_0055F9A0) participate in the StateUpdate flag-0x20 subsystem round-robin and replicate tryingToCloak (+0xAD) as a raw byte with no state-machine kick"
    address: 0x0055F970
    confidence: high
    note: "2026-07-13 audit: entirely absent from the prior revision."
  - claim: "ShipClass::IsCloaked at 0x005AC450 reads ship+0x2DC and returns (cloak+0xAC == 1) — true only in state 3, never during transitions"
    address: 0x005AC450
    function: ShipClass_IsCloaked
    confidence: high
  - claim: "Cloak state is saved to savegames: CloakingSubsystem::WriteToStream (FUN_0055FA30) / ReadFromStream (FUN_0055FAA0) round-trip five fields — +0xAC, +0xAD, +0xB0, +0xB4, +0xB8"
    address: 0x0055FA30
    confidence: high
  - claim: "Weapon FIRING is not cloak-gated in C++; weapon TARGETING is — the sensor visibility predicate (0x005671D0) and the contact-list builder (0x00489910) both reject ships whose cloak+0xAC is set. ShipClass::CompleteStop (0x005B0780) force-decloaks"
    address: 0x005671D0
    confidence: high
  - claim: "ET_CLOAKED_COLLISION = event 0x00800053. It IS posted, from the ShipClass collision-effect handler (FUN_005AFAD0), host-gated, on the branch where the colliding ship is fully cloaked. It has no C++ or Python consumer."
    address: 0x005AFAD0
    confidence: medium
    note: "2026-07-13 audit: corrects the prior revision's 'exists in the string table but has 0 xrefs — dead content'. Producer is live; the event ID<->name binding rests on the App.py constant ordering (high) rather than a direct string xref."
  - claim: "The visual-effect constants are inlined literals, not data symbols. Shimmer threshold 0.4; random scale 0.4/32767; decloak coefficients 1.4 / -0.4; player alpha floor 0.3; effect-node scale 1/3."
    address: 0x0055EE10
    function: CloakingSubsystem_ApplyCloakAlpha
    confidence: high
    note: "2026-07-13 audit: DAT_0088D4EC, DAT_0088C5AC, DAT_00892C94, DAT_00892C90, DAT_0088CB58, DAT_0088BA90, DAT_00888860 and DAT_00888B54 appear ZERO times in the decompiled corpus. 0x00892C90/0x00892C94 lie inside the CloakingSubsystem vtable body (which spans 0x00892C04 up to the next vtable at 0x00892C98) and cannot be floats at all."
  - claim: "Cloak alpha is written as per-vertex colour alpha into the geometry data's colour array (bumping its revision counter), not via NiMaterialProperty. FUN_0055E840 exists to guarantee the colour array and the alpha/vertex-colour/shade properties are present first."
    address: 0x0055EE10
    confidence: high
  - claim: "The player's own ship gets an alpha floor of 0.3 and an unconditional clamp; other ships get neither, and reach true alpha 0"
    address: 0x0055EE10
    confidence: high
  - claim: "DAT_008E4E1C (CloakTime) and DAT_008E4E20 (ShieldDelay) are class-level globals shared by every ship, mutable at runtime from Python via CloakingSubsystem_SetCloakTime / SetShieldDelay. No shipped script calls either setter."
    address: 0x008E4E1C
    confidence: high
  - claim: "CloakTime default = 5.0f, ShieldDelay default = 1.0f"
    address: 0x008E4E1C
    confidence: medium
    note: "Provenance is a raw .rdata byte read (00 00 A0 40 / 00 00 80 3F) from a prior Ghidra pass. The decompiled corpus contains no initializers and cannot corroborate this; the 2026-07-13 audit could neither confirm nor refute it. Downgraded from high to medium pending an independent byte read."
open_questions:
  - "Vtable slots +0x7C and +0x80 (called by StartCloaking / StopCloaking, deliberately bypassed by the network handlers) are not in the decompiled corpus. Nothing in the corpus posts 0x008000E2 or 0x008000E4, which makes these slots the only plausible posters — and they are also Enable/Disable-shaped, which would explain how the isOn byte (and hence StateUpdate flag 0x40) comes to track cloak engagement at all. Needs a Ghidra vtable dump to close."
  - "The MultiplayerGame send-side handlers LAB_006A18F0 / LAB_006A1900 are bare, unpromoted code. Their opcode assignment (0x0E / 0x0F) is positional inference from the surrounding thunk run; the wire payload is unread."
  - "+0xB8 is written (0 then 1) by both network handlers and is serialised to savegames, but has no reader anywhere in the corpus. Presumed consumed by the +0x7C/+0x80 virtuals."
companions:
  - docs/gameplay/power-system.md
  - docs/gameplay/shield-system.md
  - docs/protocol/stateupdate-subsystem-wire-format.md
  - docs/engine/tg-hierarchy-vtables.md
  - ../OpenBC/docs/cloaking-system.md
---

> [!IMPORTANT]
> **2026-07-13 — full re-audit against `reference/decompiled/`.** The state machine, the field offsets, the wire flag and the event-ID corrections from the 2026-05-28 pass all survive. Almost everything *around* them did not. Nine substantive corrections:
>
> 1. **The constructor description and the tail of the object-layout table were SensorSubsystem's**, left behind when the rev-2 pass fixed the class identity but did not re-derive the body. The object is **0xBC bytes** — offsets +0xBC, +0xC0, +0xC4, +0xC8 do not exist on it.
> 2. **The destructor address was the sensor's.** The real ones are 0x0055E430 / 0x0055E400.
> 3. **`FUN_00549A50` is not the network cloak handler.** It is `TacWeaponsCtrl::HandleCloakToggle`, the tactical-console UI toggle (event 0x008000B0). The real handlers are `FUN_0055F9D0` / `FUN_0055FA00`.
> 4. **The entire visual-effect constants table was fabricated.** None of those DAT symbols exist; three of the addresses point into the cloak vtable.
> 5. **DecloakComplete restores the shield generator's power multiplier, not its HP.**
> 6. **Event 0x0080007B has a name and a handler**: ET_SHIELDS_SET_STATE → `ShieldClass::HandleSetShieldState`.
> 7. **ET_CLOAKED_COLLISION is live, not dead content** — it is posted, host-gated, on cloaked collisions. It simply has no consumer.
> 8. **A second cloak replication channel exists** (subsystem WriteState under StateUpdate flag 0x20) that the doc never mentioned.
> 9. **The energy-failure path decloaks twice.** Shipped quirk, now documented.
>
> Both open questions from the prior pass are closed (see Open Questions for the new ones).

---

# Cloaking Device State Machine

## Overview

`CloakingSubsystem` is a `PoweredSubsystem` subclass that manages ship cloaking. It runs a
four-state machine driven by a transition timer, takes the ship's shields down and brings them
back through a delayed bool event, and hides the ship by driving **per-vertex colour alpha**
through the scene graph — not by any material or visibility flag on the model itself.

| | |
|---|---|
| **Vtable** | `0x00892C04` (body runs to just before the next vtable at `0x00892C98`) |
| **Parent vtable** | `0x00892D98` (PoweredSubsystem, installed by `FUN_00562240`) |
| **Constructor** | `FUN_0055E2B0` |
| **Destructors** | `FUN_0055E430` (base) / `FUN_0055E400` (scalar deleting, frees 0xBC) |
| **Instance size** | `0xBC` bytes |
| **Ship slot** | `ship+0x2DC` |

The three sibling subsystems this doc touches are easy to confuse, and the previous revision did:

| Class | Ship slot | Size | Ctor | Vtable |
|---|---|---|---|---|
| ShieldGenerator | `ship+0x2C0` | 0x15C | `FUN_0056A000` | — |
| SensorSubsystem | `ship+0x2C8` | 0xCC | `FUN_00566D10` | `0x00892EAC` |
| **CloakingSubsystem** | **`ship+0x2DC`** | **0xBC** | **`FUN_0055E2B0`** | **`0x00892C04`** |

## Object Layout

PoweredSubsystem occupies `0x00`–`0xA7`; the cloak's own fields are `0xA8`–`0xBB`.

### Cloak fields

| Offset | Size | Field | Notes |
|---|---|---|---|
| +0xA8 | 4 | `effectObject` | Refcounted pointer to the 0x148-byte shimmer effect (an **NiDynamicEffect** subclass, *not* an NiNode). Allocated lazily, and **only for the local player's ship**. Released by the destructor. |
| +0xAC | 1 | `isFullyCloaked` | Set on entry to state 3, cleared on entry to state 5. This is what `IsCloaked()` returns. |
| +0xAD | 1 | `tryingToCloak` | Player/AI intent. The tick retries engagement every frame while this is set. |
| +0xB0 | 4 | `state` | State machine value (see below). |
| +0xB4 | 4 | `timer` | Transition progress in seconds. |
| +0xB8 | 1 | `applyingRemoteChange` | **Not unused.** Held at 0 across a network-applied transition, restored to 1 afterwards. Serialised to savegames. Never read anywhere in the decompiled corpus — presumed consumed by the +0x7C/+0x80 virtuals (see Open Questions). |

The constructor zeros exactly `+0xA8`, `+0xAC`, `+0xAD`, `+0xB0`, `+0xB4`. It does **not**
initialise `+0xB8`.

### Inherited fields the cloak code actually uses

| Offset | Field | Notes |
|---|---|---|
| +0x34 | operability threshold | Read by the power-availability check `FUN_0056C350`. Base ctor sets 1.0f. The prior revision's "maxPower" label is unsupported — nothing in the power path treats it as a maximum. |
| +0x40 | `ownerShip` | The `Ship*`. |
| +0x88 | power **granted** | Result of running the request through the curve selected by +0xA0. |
| +0x8C | power **wanted** | Recomputed each parent tick. (The prior revision had these two reversed.) |
| +0x90 | `powerMultiplier` | Restored on the shield generator by DecloakComplete. |
| +0x94 | `efficiency` | `granted / wanted`. The auto-decloak threshold reads this. |
| +0x9C | `isOn` | PoweredSubsystem enable byte. **Base ctor initialises it to 1, not 0.** Flipped only by `PoweredSubsystem::Enable` (0x00562560) / `Disable` (0x00562630). This — not any cloak field — is what StateUpdate flag 0x40 replicates. |
| +0xA0 | power-curve selector | Base ctor sets 0; **the cloak ctor overrides it to 2**, selecting the third response curve in the parent tick. This is the write the prior revision reported as "+0xC0 = 2, possibly render mode". |
| +0xA4 | `isNetworkable` | Gates the MP relay in Enable/Disable. |

## State Machine

### Active states

| Value | Name | Timer | Entered by | Leaves to |
|---|---|---|---|---|
| 0 | DECLOAKED | idle | `FUN_0055F7F0` | 2, via the tick |
| 2 | CLOAKING | counts **up** by dt | `FUN_0055F110`(cloak) | 3, when progress reaches 1.0 |
| 3 | CLOAKED | idle | `FUN_0055F6D0` | 5, via the tick |
| 5 | DECLOAKING | counts **down** by dt | `FUN_0055F110`(decloak) | 0, when progress reaches 0.0 |

### Ghost states 1 and 4

States 1 and 4 are read in three places — the `IsCloaking` / `IsDecloaking` SWIG accessors and
the alpha function's formula selector — but are **never written** anywhere in the binary. They are
vestiges of a planned six-state design. `IsCloaking` returns true for 1 or 2; `IsDecloaking` for 4
or 5.

### Transitions

```
                  timer/CloakTime >= 1.0                     timer <= 0.0
  DECLOAKED(0) ──────────────────────> CLOAKING(2) ──> CLOAKED(3) ──> DECLOAKING(5) ──> DECLOAKED(0)
       ▲            tick, while                            │                                  │
       │            tryingToCloak == 1                     │ efficiency < 0.8                 │
       │                                                   └──────────────────────────────────┘
       └───────────────────────────────────────────────────────────────────────────────────────
```

Two things about this diagram that the prior revision got wrong or omitted:

- **Cloak engagement is a per-frame retry, not a one-shot.** If the power check refuses, the
  Begin-cloak call returns having changed nothing at all — and the tick calls it again next frame,
  and every frame after, for as long as `tryingToCloak` is set. That is the "cloak won't engage"
  behaviour players see: it is not a failure, it is an indefinite retry.
- **A decloak that starts mid-cloak preserves the timer.** The Begin-decloak path only resets the
  timer to `CloakTime` when the ship was *not* already in state 2, so an aborted cloak unwinds from
  wherever the animation had got to rather than snapping to full opacity first.

## Transition Timer

| Global | Meaning | Default |
|---|---|---|
| `DAT_008E4E1C` | **CloakTime** — full transition duration | 5.0f *(see caveat)* |
| `DAT_008E4E20` | **ShieldDelay** — shield off/on lag | 1.0f *(see caveat)* |

Both are **class-level globals shared by every ship in the game**, not per-instance fields and not
hardpoint properties. The only writers are the SWIG static setters
`CloakingSubsystem_SetCloakTime` (0x0061AD00) and `SetShieldDelay` (0x0061AD70), exposed to Python
as module-level functions. **No shipped script calls either**, so the compiled-in defaults stand in
stock play — but a mod calling `SetCloakTime` changes cloak duration *game-wide*, which is a
wire-timing-relevant fact for any reimplementation.

> **Caveat on the defaults.** The 5.0f / 1.0f values come from a raw `.rdata` byte read in a prior
> Ghidra pass. The decompiled corpus contains no initialisers and cannot corroborate them; the
> 2026-07-13 audit could neither confirm nor refute. Confidence downgraded to **medium** pending an
> independent byte read. What *is* confirmed is that they are globals and that Python can move them.

## Tick — `FUN_0055E500`

Per frame, in order:

1. Run the parent (PoweredSubsystem) tick, which recomputes power wanted/granted/efficiency from
   scratch.
2. **If state 2**: add dt to the timer, divide by CloakTime, clamp at 1.0, and on reaching 1.0 call
   CloakComplete. **If state 5**: subtract dt, clamp at 0.0, and on reaching 0.0 call
   DecloakComplete. **Any other state**: skip straight to step 4 without touching the visuals.
3. Push the resulting progress value into the alpha system.
4. If `isOn` is clear, run the parent tick a *second* time and return. (The duplicate call is
   wasted work rather than double power drain — the parent tick is a pure recompute — but it is
   real, and it only happens while the subsystem is off.)
5. **Retry**: if `tryingToCloak` is set and the state is outside the cloak chain {1,2,3}, begin a
   cloak and return.
6. **Release**: if `tryingToCloak` is clear and the state is inside the cloak chain, fall through to
   a decloak.
7. **Energy failure**: if the state is 3 and efficiency has dropped below **0.8**, call StopCloaking
   and fall through to a decloak.

### The double-decloak quirk

Step 7 calls StopCloaking — which, because `isFullyCloaked` is set, *itself* begins a decloak — and
then falls through and begins a *second* one. The end state is identical (the second call sees
state 5 and rewrites a timer that is already at CloakTime), but **`ET_DECLOAK_BEGINNING` is posted
twice and the "Uncloak" sound restarts**. This looks like a genuine 2002 bug rather than intent;
anything replaying stock event traces needs to expect the duplicate.

The `0.8` threshold is an **inlined literal**. The `DAT_0088D4EC` symbol the prior revision cited
does not exist in the decompiled corpus.

## Entry Points

| Address | Name | Behaviour |
|---|---|---|
| 0x0055F360 | `StartCloaking` | Calls vtable slot **+0x7C**, then sets `tryingToCloak`. The state change happens on the next tick. |
| 0x0055F380 | `StopCloaking` | If state is 1 or 2 **or `isFullyCloaked` is set**, begins a decloak; then clears `tryingToCloak`; then calls vtable slot **+0x80**. |
| 0x0055F110 | `BeginTransition(param)` | The shared engine. `param == 1` cloaks; anything else decloaks. |
| 0x0055F3E0 | `InstantCloak` | Skips the timer entirely. |
| 0x0055F560 | `InstantDecloak` | **Not actually instant** — see below. |
| 0x0055F6D0 | `CloakComplete` | State → 3. |
| 0x0055F7F0 | `DecloakComplete` | State → 0. |
| 0x0055F930 | `ForceOff` | Powers the subsystem down and, if cloaked or trying to, tears the cloak down. Called from the ctor under a mode guard; otherwise reached virtually (the death/disable path). |
| 0x0055F5F0 | `RefreshCloakVisual` | Recomputes alpha from the current timer. Used by model/set re-attach paths, not by the tick. |

**The StopCloaking gate reads `isFullyCloaked` (+0xAC), not `tryingToCloak` (+0xAD)** — the prior
pass's C1 correction is confirmed. `tryingToCloak` is cleared *afterwards* and never tested here.
Semantically: "force a decloak if we are mid-cloak or already cloaked."

### Begin-cloak, in order

1. Ask the power system whether the device can run (`FUN_0056C350`, which recurses over child
   subsystems). If it refuses, **return immediately having changed nothing** — no state, no timer,
   no event.
2. Build the animation-controller chain.
3. If the ship has a shield generator, build an **ET_SHIELDS_SET_STATE (0x0080007B)** event carrying
   a **false** payload, targeted at the generator, and chain it to fire **ShieldDelay seconds
   behind** the cloak-begin event.
4. Post **ET_CLOAK_BEGINNING (0x00800077)** at the ship.
5. Run the chain.
6. Zero the timer — **but only if the state is not already 5.**
7. State → 2, then hand off to the visual/audio entry (`FUN_0055F660`), which sets up the cloak
   effect and plays the "Cloak" sound.

The "Cloak" sound is played in `FUN_0055F660`, not in the transition function itself — the prior
revision attributed it to the wrong function.

### Begin-decloak, in order

1. Post **ET_DECLOAK_BEGINNING (0x00800079)** at the ship.
2. If the state is not 2, set the timer to CloakTime (count down from full).
3. State → 5, then hand off to `FUN_0055F770`, which clears `isFullyCloaked`, un-hides the model for
   non-player ships, and plays the "Uncloak" sound.

Note the decloak path does **not** consult the power system — you can always drop a cloak.

### CloakComplete

Sets state 3 *first*, posts **ET_CLOAK_COMPLETED (0x00800078)**, hides the model, and sets
`isFullyCloaked` *last*. The hide is **skipped for the local player's own ship** — your own hull
stays rendered, and you see it through the shimmer alpha instead. (The prior revision presented the
hide as unconditional.)

### DecloakComplete

Sets state 0, posts **ET_DECLOAK_COMPLETED (0x0080007A)**, and then, if the ship has a shield
generator:

- Schedules an **ET_SHIELDS_SET_STATE** event carrying **true**, timestamped at
  `gameTime + ShieldDelay`.
- If the generator's **power multiplier** (+0x90) has fallen to zero or below, restores it to 1.0
  via `PoweredSubsystem::SetPowerMultiplier` (0x00562430), which also rescales the generator's
  granted power proportionally.

**This is not a shield-HP reset.** The prior revision read `+0x90` as HP; it is the power multiplier,
and **no function in the cloak family writes shield HP anywhere.**

Finally it tears down the cloak visual state.

### The Instant variants

**`InstantCloak`** (0x0055F3E0) guards on not-already-cloaked, then does the whole thing at once:
start, set up the effect, hide the model, fire the shield-off event with **zero delay** (not
ShieldDelay), post ET_CLOAK_COMPLETED, state → 3, `isFullyCloaked` → 1. It **never posts
ET_CLOAK_BEGINNING** — instant cloak skips that notification entirely.

**`InstantDecloak`** (0x0055F560) is misnamed. It calls StopCloaking (which begins a *normal*
timed decloak, state → 5, timer → CloakTime), then clears `isFullyCloaked`, un-hides the model, and
posts ET_DECLOAK_COMPLETED immediately. Consequences worth knowing:

- The ship is *marked* uncloaked and visible at once, but the state machine still runs a full
  CloakTime-long decloak and calls DecloakComplete at the end of it.
- **ET_DECLOAK_COMPLETED therefore fires twice** — once immediately, once ~CloakTime later.
- **InstantDecloak does not itself restore shields.** They come back only via the DecloakComplete
  tail, so shields stay down for roughly `CloakTime + ShieldDelay` after an "instant" decloak.

## Events

| ID | Name | Posted by | Consumed by |
|---|---|---|---|
| 0x00800053 | `ET_CLOAKED_COLLISION` | ShipClass collision-effect handler (`FUN_005AFAD0`), host-authoritative branch only, when the colliding ship is fully cloaked | **Nobody.** No C++ handler, no script binding. |
| 0x00800077 | `ET_CLOAK_BEGINNING` | Begin-cloak path only (sole poster) | **No C++ handler.** Python only: the bridge `PowerDisplay`, and two Maelstrom episode scripts. |
| 0x00800078 | `ET_CLOAK_COMPLETED` | CloakComplete, InstantCloak | `STTargetMenu::ObjectCloaked`; the AI's target-gone handlers (0x00489470, 0x00489570). **This — not 0x77 — is what breaks an enemy target lock.** |
| 0x00800079 | `ET_DECLOAK_BEGINNING` | Begin-decloak path | `OSTEventHandler::ObjectDecloaked` |
| 0x0080007A | `ET_DECLOAK_COMPLETED` | DecloakComplete, InstantDecloak | `STTargetMenu::ObjectDecloaked` |
| 0x0080007B | `ET_SHIELDS_SET_STATE` | Begin-cloak (payload false, delayed), InstantCloak (payload false, immediate), DecloakComplete (payload true, scheduled) | `ShieldClass::HandleSetShieldState` |
| 0x0080006C | `ET_SUBSYSTEM_STATE_CHANGED` | PoweredSubsystem Enable/Disable | `PoweredSubsystem::StateChangedHandler`, weapons display |
| 0x008000B0 | (tac-console cloak toggle) | Tactical console UI | `TacWeaponsCtrl::HandleCloakToggle` (`FUN_00549A50`) |
| 0x008000E2 | `ET_START_CLOAKING_NOTIFY` | *unresolved — see Open Questions* | `MultiplayerGame::StartCloakingHandler` → wire opcode 0x0E |
| 0x008000E3 | `ET_START_CLOAKING` | Inbound opcode 0x0E, via the generic event forwarder | `CloakingSubsystem::StartCloakingHandler` (`FUN_0055F9D0`) |
| 0x008000E4 | `ET_STOP_CLOAKING_NOTIFY` | *unresolved* | `MultiplayerGame::StopCloakingHandler` → wire opcode 0x0F |
| 0x008000E5 | `ET_STOP_CLOAKING` | Inbound opcode 0x0F | `CloakingSubsystem::StopCloakingHandler` (`FUN_0055FA00`) |

Two corrections to the prior revision's table are load-bearing:

- **0xE2/0xE4 and 0xE3/0xE5 are not the same events under different names.** The `_NOTIFY` pair is
  the MultiplayerGame-side *outbound* relay (local intent → wire opcode); the bare pair is the
  *inbound* command delivered to the subsystem. The prior table gave both pairs the same name.
- **0x0080007B is `ET_SHIELDS_SET_STATE` and it carries a boolean.** The event class clears the bool
  in its own constructor, so the cloak paths' explicit clear is redundant — which is why the prior
  pass saw an unexplained "flag 0xFEFF" write and read it as a separate mechanism from the decloak
  path's "flag |= 0x01". They are the same bit, written false and true.

### ET_CLOAK_BEGINNING has no consumer on a dedicated server

It is posted exactly once in the binary and no C++ code registers for it. Its only consumers are
Python: the bridge power display and two single-player Maelstrom missions. **In headless
multiplayer there is no bridge UI and no Maelstrom mission, so this event has zero consumers** and
nothing in the cloak state machine depends on it. (This closes the prior revision's OQ1.)

## Shield Interaction

The cloak never touches shield HP and never calls into the shield code directly. It communicates
with the shield generator entirely through **one event** — `ET_SHIELDS_SET_STATE`, carrying a
boolean — handled by `ShieldClass::HandleSetShieldState`.

| Transition | Payload | Timing |
|---|---|---|
| Begin cloak | **false** (shields off) | Chained behind the cloak-begin event, fires **ShieldDelay after cloak begins** |
| InstantCloak | **false** | **Immediate** — no ShieldDelay |
| DecloakComplete | **true** (shields on) | Scheduled off the game clock at **gameTime + ShieldDelay** |
| InstantDecloak | *(none)* | Relies on the eventual DecloakComplete |

So: shields are **disabled, not destroyed**. HP is preserved across a cloak. On the way back up, the
generator's power multiplier is restored if it had collapsed. All of this logic lives in the cloak
code — the shield code itself never checks cloak state.

## Network

### Inbound command path (opcodes 0x0E / 0x0F)

The MultiplayerGame dispatcher routes opcodes 0x0E and 0x0F into the **generic event forwarder**
(`FUN_0069FDA0`, the same one used for the whole 0x07–0x12 / 0x1B group), which does two things:

1. **Relay (host only).** Clones the message, looks up the `"Forward"` peer group, temporarily
   removes the originating peer, sends to the rest of the group, and re-adds the peer. So a cloak
   command from one client **is relayed to all other clients** by the host.
2. **Apply locally** (when the sender is not us). Deserialises the payload, overwrites the event ID
   with `0x008000E3` / `0x008000E5`, and posts it — landing on
   `CloakingSubsystem::StartCloakingHandler` (`FUN_0055F9D0`) or `StopCloakingHandler`
   (`FUN_0055FA00`).

Those handlers set `tryingToCloak` and call the transition function **directly**, deliberately
bypassing `StartCloaking` / `StopCloaking` and therefore the vtable +0x7C/+0x80 calls those
wrappers make — bracketed by clearing and restoring the `+0xB8` guard. This is textbook
**echo suppression**: a remotely-originated cloak must not re-broadcast.

Registration is a two-stage pair, and the prior revision only found half of it:

- `FUN_0055E4A0` binds the handler *names* to the handler *functions*.
- `FUN_0055E4D0` binds event IDs `0x008000E3` / `0x008000E5` to those names on the CloakingSubsystem
  class registry. It makes **exactly these two registrations** — no save/load, no subsystem-status.

### `FUN_00549A50` is not part of this path

The prior revision documented a "CloakEventHandler" at `FUN_00549A50` that read the player ship,
pulled "event data", and dispatched on a field at `+0x174`. The dispatch polarity it reported is
right, but the function is **`TacWeaponsCtrl::HandleCloakToggle`** — the tactical console's cloak
button, bound to event **0x008000B0** on the TacWeaponsCtrl registry. It gets the ship from the
PlayWindow, and `+0x174` is a **UI toggle-widget field**, not event data. It belongs in a UI doc,
not here.

### Replication channel 1 — StateUpdate flag 0x40

The StateUpdate writer (`FUN_005B17F0`) reads `ship+0x2DC`, takes the cloak's **`isOn` byte
(+0x9C)**, compares it to a tracker byte at `tracker+0x2E`, and on a change (or on the periodic
forced full update) sets dirty flag **0x40**. The emit is a **single packed bit**.

The reader (`FUN_005B21C0`) consumes the bit and dispatches: **1 → StartCloaking, 0 → StopCloaking**.

Two details that matter for a reimplementation:

- **The reader consumes the bit *before* it NULL-checks `ship+0x2DC`.** A ship with no cloak
  subsystem still eats the bit, so the bitstream stays aligned. Get this wrong and every field after
  the cloak bit desyncs on cloakless ships.
- **The field being replicated is the power-enable byte, not a cloak field.** `isOn` is flipped only
  by PoweredSubsystem Enable/Disable — nothing in the cloak transition functions writes it. So flag
  0x40 literally replicates *"the cloak device was powered on/off"*, and the receiver reinterprets
  that as *"cloak/decloak"*. In practice these coincide (see the vtable Open Question), but the
  consequence is real: **disabling the cloak subsystem on the host — through damage, a power-down,
  or death — will make remote clients decloak the ship**, with no cloak command ever sent.

### Replication channel 2 — StateUpdate flag 0x20 (subsystem round-robin)

Undocumented until now. `CloakingSubsystem` overrides the subsystem network `WriteState` /
`ReadState` pair (`FUN_0055F970` / `FUN_0055F9A0`), which participate in the flag-0x20 subsystem
round-robin. After the PoweredSubsystem base state, they write and read **one byte:
`tryingToCloak` (+0xAD)** — as raw data, with **no state-machine kick**.

So cloak state reaches remote clients by **three** routes: the intent-carrying opcode 0x0E/0x0F
event forward, the flag-0x20 raw `tryingToCloak` byte, and the flag-0x40 `isOn` bit. Only the first
two are semantically about cloaking; the third is a power flag being read as one.

### Save/load

Cloak state persists to savegames through the subsystem stream pair (`FUN_0055FA30` /
`FUN_0055FAA0`), which round-trip exactly five fields in this order: `isFullyCloaked` (+0xAC),
`tryingToCloak` (+0xAD), `state` (+0xB0), `timer` (+0xB4), and the `+0xB8` guard byte. The effect
object pointer at +0xA8 is correctly not serialised.

## Weapons, Targeting and Detection

The prior revision's claim — "weapons are not gated by cloak in C++; the check is at the Python/AI
level" — is **half right, and the missing half is the important one.**

**Weapon *firing* is genuinely ungated in C++.** Every function in the decompiled corpus that
dereferences `ship+0x2DC` was enumerated; none is in the weapon-fire path. `WeaponSystem::CanFire`
does read a plain byte at `weaponSystem+0xAB`, and `Weapon::CanFire` is a per-weapon-type virtual;
neither consults cloak.

**Weapon *targeting* is gated in C++**, in two places:

| Address | Role | Cloak check |
|---|---|---|
| 0x005671D0 | Sensor / target-visibility predicate | Rejects any target whose `cloak+0xAC` is set — **a fully-cloaked ship is undetectable** |
| 0x00489910 | Contact / target-list builder | Same filter |
| 0x005B0780 | `ShipClass::CompleteStop` | **Force-decloaks** if cloaked or mid-cloak |

The Python-level checks the prior revision quoted are real (the AI's target-selection preprocessor
skips cloaked targets, and the AI has its own cloak driver), but they sit *on top of* a C++
detection gate, not in place of one.

So the accurate statement is: **a cloaked ship can still fire — it simply cannot be targeted**, by
either the C++ sensor layer or the AI. And because cloaking takes the shields down, firing while
cloaked is a trade, not an exploit.

### Collision while cloaked

The ShipClass collision-effect handler (`FUN_005AFAD0`) has a dedicated cloaked branch: on the
host-authoritative side, if the colliding ship has a cloak subsystem and is **fully cloaked**, it
posts event **0x00800053 (`ET_CLOAKED_COLLISION`)** with the ship as source and the collider as
target.

The event has **no C++ handler and no script binding** — so it is a live producer with no consumer,
i.e. a modder hook, not dead code. The prior revision's "exists in the string table but has 0
xrefs — dead/unused content" is wrong on the xref count; the *behavioural* conclusion (collisions
while cloaked take the normal damage path, with no special cloaked-collision logic) is right.

## Visual Effect System

> [!WARNING]
> **The prior revision's visual-constants table was fabricated.** None of `DAT_0088D4EC`,
> `DAT_0088C5AC`, `DAT_00892C94`, `DAT_00892C90`, `DAT_0088CB58`, `DAT_0088BA90`, `DAT_00888860` or
> `DAT_00888B54` appears anywhere in the decompiled corpus — every one of those values is an inlined
> literal. Worse, three of the addresses are demonstrably **inside vtable regions** and cannot hold
> floats: the CloakingSubsystem vtable begins at `0x00892C04` and runs up to the next vtable at
> `0x00892C98`, which places `0x00892C90` and `0x00892C94` inside its body; `0x0088BA90` and
> `0x0088C5AC` each sit exactly four bytes before a known vtable pointer. Do not propagate those
> symbols.

### How the ship is hidden

Not with a material property, and not with a visibility flag on the model. The cloak walks the
ship's scene-graph subtree and writes **per-vertex colour alpha** directly into each geometry's
colour array, then bumps the geometry data's revision counter so the renderer re-uploads it.

That only works if the geometry *has* a colour array and the right render properties — and most ship
models ship with neither. `FUN_0055E840` exists to guarantee them: for every geometry in the
subtree it allocates a colour array if absent (seeded from a global default colour), and ensures a
vertex-colour property, an alpha-blend property, and a shade property are present. **This is why
cloak works at all.** A better name for it is `EnsureVertexAlphaProperties`.

### The alpha formula

`FUN_0055EE10` recurses the subtree, selecting a formula from the state:

| Condition | Alpha |
|---|---|
| state 1 or 2, or `isFullyCloaked` (cloaking / cloaked) | below a **0.4** threshold: `random × p`; above it: `(p − 0.4 + random) × p` |
| state 4 or 5 (decloaking) | `(p × 1.4 − 0.4 + random) × p`, clamped |
| otherwise | passthrough |

`random` is `rand()` scaled by `0.4 / 32767` — i.e. a uniform value in **[0, 0.4]**. That is the
shimmer.

**The player's own ship and everyone else's take structurally different paths**, and this is a
shipped divergence the prior revision missed entirely:

- **Own ship**: an offset of **+0.3** is added and the result is clamped to [0,1] unconditionally.
  Your own hull therefore has an **alpha floor of 0.3** — you can always faintly see it while
  cloaked. This is the classic BC behaviour, and it is implemented *here*, not by a separate rule.
- **Every other ship**: no offset at all, and the clamp applies only on the decloak formula. Enemy
  ships reach true alpha 0 and go fully invisible.

Additionally, `CloakComplete` / the decloak entry hard-hide and un-hide the model via a scene-node
virtual — **but only for ships that are not the local player's**. The player gets the shimmer
instead of the hide. A headless server emulates the *non-player* path, which is the simpler of the
two.

### Supporting functions

| Address | Name | What it does |
|---|---|---|
| 0x0055E640 | `UpdateVisibility` | Guards progress to [0,1]. For the **player's ship only**, drives the shimmer effect object (writes `progress × 1/3` into it and bumps its dirty counter). Then, unconditionally, applies `1 − progress` alpha to the ship's render root. |
| 0x0055EE10 | `ApplyCloakAlpha` | The recursive per-vertex alpha writer above. |
| 0x0055E6B0 | `SetupCloakEffect` | Pushes a render-property override onto the ship subtree; ensures the vertex-alpha machinery exists; and, **for the player's ship only**, lazily allocates the 0x148-byte shimmer effect and attaches it to the scene node. |
| 0x0055E800 | `TearDownCloakEffect` | The exact inverse: pops the render override, detaches the effect. (The prior revision's name "RestoreNiNode" is misleading.) |
| 0x0055E840 | `EnsureVertexAlphaProperties` | See above. |

Two more corrections here:

- **The 0x148-byte allocation is not an NiNode.** NI 3.1's NiNode is 0xE8 bytes. It is an
  **NiDynamicEffect** subclass, attached via `NiDynamicEffect::AttachAffectedNode` and detached by
  the teardown. The parent-chain walk the prior revision found mysterious is just NetImmerse's
  inlined `IsKindOf` idiom, guarding that attach.
- **`FUN_00593270` does not "disable shield rendering".** It is a **refcounted push of a
  render-property override** onto the ship's subtree (with `FUN_00593550` as the matching pop),
  nest-counted so overlapping effects compose. It has four call sites in the whole binary and none
  of them is shield-related.

### Sound

"Cloak" (string at 0x008E42C8) and "Uncloak" (0x008E4EB8) are **named keys into the ship's sound
bank**, played by the cloak and decloak visual-state entries respectively. Both silently no-op if
the ship has no sound bank or the named sound is missing. Note the audio emitter attaches to
`ship+0x18` while the renderer walks `ship+0x1C` — **different nodes**.

(The "Cloak" string is *also* consumed by a TGL UI-label lookup elsewhere. Same constant, unrelated
consumer — do not infer that the sound path goes through TGL.)

## SWIG / Python Surface

| Address | Python name | Reads / does |
|---|---|---|
| 0x0060B6C0 | `ShipClass.IsCloaked` | → `FUN_005AC450`: `cloak+0xAC == 1` |
| 0x0060A4B0 | `ShipClass.GetCloakingSubsystem` | `ship+0x2DC` |
| 0x0061AAE0 | `CloakingSubsystem.IsCloaked` | `+0xAC != 0` (note: `!= 0`, where ShipClass tests `== 1`) |
| 0x0061AB60 | `CloakingSubsystem.IsTryingToCloak` | `+0xAD` |
| 0x0061ABE0 | `CloakingSubsystem.IsCloaking` | state ∈ {1, 2} — one of only two readers of ghost state 1 |
| 0x0061AC70 | `CloakingSubsystem.IsDecloaking` | state ∈ {4, 5} — reader of ghost state 4 |
| 0x0061A920 / 0x0061A990 | `StartCloaking` / `StopCloaking` | → 0x0055F360 / 0x0055F380 |
| 0x0061AA00 / 0x0061AA70 | `InstantCloak` / `InstantDecloak` | → 0x0055F3E0 / 0x0055F560 |
| 0x0061AD00 / 0x0061AD40 | `CloakingSubsystem_SetCloakTime` / `Get` | the **global** CloakTime |
| 0x0061AD70 / 0x0061ADB0 | `CloakingSubsystem_SetShieldDelay` / `Get` | the **global** ShieldDelay |
| 0x00643940 / 0x006439B0 | `CloakingSubsystemProperty.Get/SetCloakStrength` | hardpoint property |

## Function Address Summary

| Address | Name | Role |
|---|---|---|
| 0x0055E2B0 | `CloakingSubsystem::ctor` | Vtable 0x00892C04; zeros +0xA8/+0xAC/+0xAD/+0xB0/+0xB4; sets inherited +0xA0 = 2 |
| 0x0055E400 | `CloakingSubsystem::scalar deleting dtor` | Frees 0xBC bytes |
| 0x0055E430 | `CloakingSubsystem::dtor` | Releases the effect object at +0xA8 |
| 0x0055E4A0 | (registration, name → function) | Binds the two network handler names |
| 0x0055E4D0 | (registration, event → name) | Binds 0x008000E3 / 0x008000E5 |
| 0x0055E500 | `CloakingSubsystem::Update` | Timer, retry, energy-failure decloak |
| 0x0055E640 | `UpdateVisibility` | Progress → alpha |
| 0x0055E6B0 | `SetupCloakEffect` | Render override + effect object |
| 0x0055E800 | `TearDownCloakEffect` | Inverse of the above |
| 0x0055E840 | `EnsureVertexAlphaProperties` | Guarantees colour array + render properties |
| 0x0055EE10 | `ApplyCloakAlpha` | Recursive per-vertex alpha, shimmer, player/non-player split |
| 0x0055F110 | `BeginTransition(param)` | Cloak (1) / decloak (else) |
| 0x0055F360 | `StartCloaking` | vtable +0x7C; sets `tryingToCloak` |
| 0x0055F380 | `StopCloaking` | Decloaks if state 1/2 or `isFullyCloaked`; clears `tryingToCloak`; vtable +0x80 |
| 0x0055F3E0 | `InstantCloak` | (event post at 0x0055F538 — an interior address, not a function) |
| 0x0055F560 | `InstantDecloak` | Not actually instant |
| 0x0055F5F0 | `RefreshCloakVisual` | Recompute alpha on model re-attach |
| 0x0055F660 | (cloak visual/audio entry) | Sets state 2, plays "Cloak" |
| 0x0055F6D0 | `CloakComplete` | State 3 (event post at 0x0055F725 — interior) |
| 0x0055F770 | (decloak visual/audio entry) | Clears `isFullyCloaked`, state 5, plays "Uncloak" |
| 0x0055F7F0 | `DecloakComplete` | State 0; shield-on event; restores shield power multiplier |
| 0x0055F930 | `ForceOff` | Power down + tear down cloak (death/disable path) |
| 0x0055F970 / 0x0055F9A0 | `WriteState` / `ReadState` | Network subsystem round-robin (`tryingToCloak` byte) |
| 0x0055F9D0 / 0x0055FA00 | `StartCloakingHandler` / `StopCloakingHandler` | Inbound network handlers |
| 0x0055FA30 / 0x0055FAA0 | `WriteToStream` / `ReadFromStream` | Savegame serialisation |
| 0x005AC450 | `ShipClass::IsCloaked` | `cloak+0xAC == 1` |
| 0x005AFAD0 | (ShipClass collision effect) | Posts ET_CLOAKED_COLLISION when cloaked |
| 0x005B0780 | `ShipClass::CompleteStop` | Force-decloaks |
| 0x005671D0 | (sensor visibility predicate) | Cloaked ships are undetectable |
| 0x00489910 | (contact-list builder) | Same filter |
| 0x00549A50 | `TacWeaponsCtrl::HandleCloakToggle` | UI cloak button (event 0x008000B0) — **not** a network handler |
| 0x0056C350 | (power availability check) | Recursive; gates cloak engagement |
| 0x00562470 / 0x00562560 / 0x00562630 / 0x00562430 | PoweredSubsystem tick / Enable / Disable / SetPowerMultiplier | Inherited |

## Comparison with the OpenBC Clean-Room Spec

The OpenBC spec models four states as DECLOAKED=0, CLOAKING=1, CLOAKED=2, DECLOAKING=3. The binary
uses **0, 2, 3, 5**, with 1 and 4 as ghost states that are read but never written:

| OpenBC | Binary |
|---|---|
| DECLOAKED = 0 | 0 ✓ |
| CLOAKING = 1 | **2** |
| CLOAKED = 2 | **3** |
| DECLOAKING = 3 | **5** |

The state *values* only matter to the extent that anything serialises them — and the wire never
does (only `isOn` and `tryingToCloak` cross the network; the state machine is re-run locally on each
client). They **do** matter for savegame compatibility, where the raw state integer is written out.

Beyond the state values, the clean-room spec should pick up:

- **CloakTime = 5.0s, not 3.0s** (medium confidence — see the caveat above), and **ShieldDelay = 1.0s**.
  Both are **global**, not per-ship, and Python-mutable.
- **Cloak engagement is an indefinite per-frame retry** under insufficient power, not a failure.
- **Shields go down via a delayed bool event**, come back one ShieldDelay after decloak completes,
  and **HP is never zeroed**.
- **Cloaked ships are undetectable, not un-armed** — the C++ gate is on targeting, not firing.
- **The energy-failure decloak double-fires** its begin event and sound.
- **StateUpdate flag 0x40 carries the power-enable bit, not a cloak bit** — and the reader must
  consume that bit even for ships with no cloak subsystem.

## Open Questions

- **What are vtable slots +0x7C and +0x80?** `StartCloaking` and `StopCloaking` call them; the
  network handlers deliberately bypass them. Two facts constrain the answer: (a) **nothing in the
  decompiled corpus posts `0x008000E2` or `0x008000E4`**, which makes these slots the only plausible
  posters of the MP notify events — and that would exactly explain why the inbound handlers skip
  them (echo suppression); (b) they are an adjacent Enable/Disable-shaped pair, and *something* must
  be flipping the `isOn` byte when a player cloaks, or StateUpdate flag 0x40 would never fire. Both
  may be true — a CloakingSubsystem override that enables the device *and* posts the notify.
  **Needs a Ghidra vtable dump at 0x00892C04 to close.** This is the single biggest remaining gap.

- **What do `LAB_006A18F0` / `LAB_006A1900` put on the wire?** These are the MultiplayerGame
  send-side handlers for the cloak notify events. Ghidra never promoted them to functions; their
  opcode assignment (0x0E / 0x0F) is positional inference from the surrounding thunk run. The
  payload shape is unread.

- **Who reads `+0xB8`?** It is written by both network handlers and saved to disk, but has no reader
  in the corpus. If the +0x7C/+0x80 hypothesis above is right, they are the reader.

- **Confirm the CloakTime / ShieldDelay defaults with an independent byte read.** The decompiled
  corpus cannot show initialisers.

---

## Dataset hygiene note

Two symbol problems in `reference/decompiled/` surfaced during this audit and will mislead future
readers:

1. **`Handler_PythonEvent_0x06` in `09_multiplayer_game.c` is actually `0x0069FDA0`, the generic
   event forwarder** (opcodes 0x07–0x12, 0x1B) — not the PythonEvent handler, which is `FUN_0069F880`.
2. `MultiplayerGame::StartCloakingHandler` / `StopCloakingHandler` exist only as bare `LAB_` code and
   were never promoted to functions.
