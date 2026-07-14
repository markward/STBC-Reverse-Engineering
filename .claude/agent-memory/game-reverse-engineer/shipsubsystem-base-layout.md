---
name: shipsubsystem-base-layout
description: Definitive ShipSubsystem (0x801B) + SubsystemProperty instance layouts, vtable slots, and the HullClass (0x8027) audit that corrected docs/gameplay/hull-subsystem.md
metadata:
  type: project
---

# ShipSubsystem / SubsystemProperty — verified layouts (2026-07-13)

Recovered from `reference/decompiled/05_game_mission.c` (ctor/accessors) +
`07_audio_input.c` (SWIG wrappers) + `reference/scripts/ships/Hardpoints/*.py` (data side).
Supersedes the field table in `docs/gameplay/hull-subsystem.md`, which was largely fabricated.

## ShipSubsystem instance — 0x88 bytes (base ctor FUN_0056b970, vtable 0x00892fc4)
| Off | Field | Init | Source |
|---|---|---|---|
| 0x00 | vtable | | |
| 0x14 | (unknown u32) | 0 | |
| 0x18 | **propertyPtr** (SubsystemProperty*) | 0 | GetMaxCondition 0x0056c310 reads *(this+0x18)+0x20 |
| 0x1C | **numChildSubsystems** (int) | 0 | swig GetNumChildSubsystems |
| 0x20 | **childArray** (ptr) | 0 | GetChild 0x0056c570 |
| 0x24 | **parentSubsystem** | 0 | swig GetParentSubsystem |
| 0x28/0x2A/0x2C | int16[3] **damage-grid cell** | -1/-1/-1 (0xFFFF) | assigned by FUN_005b3740 |
| 0x30 | **currentCondition** (float HP) | 1.0 | swig GetCondition |
| 0x34 | **conditionPercentage** (cond/max, 0..1) | 1.0 | swig GetConditionPercentage — **NOT maxCondition** |
| 0x38 | **combinedConditionPercentage** | 1.0 | swig GetCombinedConditionPercentage |
| 0x3C | **lastUpdateLength** (float dt) | 1e-3 (0x3a83126f) | swig GetLastUpdateLength |
| 0x40 | **parentShip** | 0 | swig GetParentShip |
| 0x44 | **bInvincible** (bool) | 0 | swig IsInvincible |
| 0x45 | bWasDisabled (edge-detect latch) | 0 | Update FUN_0056bc60 |
| 0x48 | **accumulated update time** | rand()/32767*0.33 (random phase stagger) | Ship update loop 0x005b0900 |
| 0x4C..0x57 | **conditionWatcher** (embedded; [0]=&this+0x34) | | swig GetConditionWatcher |
| 0x58..0x63 | **combinedPercentageWatcher** ([0]=&this+0x38) | | swig GetCombinedPercentageWatcher |
| 0x64..0x74 | 5 attr-callback handles | DAT_0098039c (invalid sentinel) | FUN_0056bde0 |
| 0x78..0x80 | **damagePoint** vec3 | (0,0,0) | swig GetDamagePoint |
| 0x84 | **lastReadStateTime** | 0 | FUN_0056d390 |

**MAX CONDITION IS NOT AN INSTANCE FIELD.** It lives in the property at prop+0x20.

## SubsystemProperty (TGModelProperty) — SWIG-verified
| Off | Field |
|---|---|
| 0x20 | **MaxCondition** (float) |
| 0x24 | **IsCritical** (bool) |
| 0x25 | **IsTargetable** (bool) |
| 0x26 | **IsPrimary** (bool) — gates the ship named-slot write in Ship_SetupProperties |
| 0x28..0x30 | Position vec3 |
| 0x3C | **RepairComplexity** |
| 0x40 | **DisabledPercentage** |
| 0x44 | **Radius** |

## ShipSubsystem vtable slots (recovered from call sites)
- +0x58 SetParentShip (0x0056bc50: this+0x40 = ship)
- +0x5C SetParentSubsystem
- +0x60 **SetProperty** (0x0056bdc0: this+0x18 = prop; then SetCondition(GetMaxCondition()))
- +0x64 **Update(float dt)** (0x0056bc60) — recomputes 0x34/0x38, sets 0x3C, notifies watchers,
  fires event **0x00800072** (disabled) / **0x00800073** (enabled) on edge via latch at +0x45
- +0x6C ReadState (0x0056d2b0)
- +0x70 **WriteState** (0x0056d320)
- +0x74 ReadStateWithTime (0x0056d390, guards on this+0x84)
- +0xD8 is on the STREAM object, not the subsystem (WriteState calls stream->vt[0xD8] at the end)

## Wire format (WriteState 0x0056d320)
`byte = ftol(this+0x30 / GetMaxCondition() * 255.0)` then recurse children (+0x1C count).
ReadState inverse confirms: `this+0x30 = byte * (1/255) * GetMaxCondition()`.
**ReadState writes +0x30 directly, bypassing SetCondition** → no event 0x0080006B and no +0x34
recompute on the receiving client until the next Update() tick.

## Per-tick scheduling — Ship subsystem update loop @ 0x005b0900
Walks the **ship+0x29C** list (second list, built by Ship::AddSubsystem 0x005b3e50), accumulates dt
into subsystem+0x48, and calls vtable+0x64 when accumulated > 0.33s (or property+0xAC forces it).
Ship+0x2D0 and ship+0x2DC get updated every frame. So subsystems tick ~3x/sec with a random phase.

## Ship::AddSubsystem (0x005b3e50)
Appends every subsystem to list ship+0x280(count)/0x284(head)/0x288(tail) — the network/round-robin
list. Then, if the subsystem is NOT IsA any of {0x801f,0x8021,0x8024,0x8025,0x802c,0x802d,0x802e,
0x802f} (weapon classes), it ALSO goes into ship+0x298/0x29C/0x2A0 — the per-tick Update list.

## HullClass (0x8027 / CT_HULL_SUBSYSTEM)
- ctor 0x00560470 = base ctor + vtable 0x00892c98. Size 0x88. No new fields. Confirmed by
  swig_new_HullClass (0x006177c0) which allocs 0x88 and calls 0x00560470.
- Cast helper 0x00560440 does IsA(0x8027).
- **SWIG ancestors: ShipSubsystem -> TGEventHandlerObject -> TGTemplatedAttrObject -> TGAttrObject
  -> TGObject.** HullClass does NOT inherit DamageableObject. 0x102 = TGEventHandlerObject;
  DamageableObject = **0x8007** (ancestors PhysicsObjectClass -> ObjectClass -> BaseObjectClass).
- **HullProperty (0x8138) is a generic "plain hull-like damageable" property**, not hull-only.
  Hardpoints use it for: Hull(40), Asteroid(8), Bridge(7), Docking Rings, Transmitters, Receivers,
  Science Module, Cargo Hold. Only the one with `SetPrimary(1)` lands in ship+0x2C4.
  Akira's Bridge is HullProperty with SetCritical(1) and SetPrimary(0) → destroying it kills the
  ship but it is NOT ship+0x2C4.
- ship+0x2C4 write is gated on `property+0x26 (IsPrimary) == 1` in Ship_SetupProperties case 0x8138.
- "Hull kills the ship" is purely IsCritical (prop+0x24) in ShipClass::DamageSystem 0x005af4a0 —
  any subsystem with IsCritical=1 does the same.
- There is **no HP mirror** between ship+0x14C (LifeTime) and hull+0x30. SetCondition (0x0056c470)
  only *reads* ship+0x14C as a gate for emitting event 0x0080006B.
