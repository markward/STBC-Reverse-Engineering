---
name: tractor-and-explosion-audit
description: Verified tractor beam mode dispatch, force/drag formulas, DoDamage xref set, and the CORRECTED Explosion (0x29) wire order (radius before damage)
metadata:
  type: project
---

# Tractor Beam + Explosion Wire Audit (2026-07-13)

Audit of `docs/gameplay/combat-mechanics-re.md` §6-8 against `reference/decompiled/`.

**Why:** v5 re-validation; §6 carried an unresolved OQ-2 (tractor mode enum unanchored) and §7 had an unverified Explosion wire order.
**How to apply:** These are corrections to a doc that OpenBC consumes. Treat the Explosion field order as the load-bearing fix.

## Explosion (0x29) wire order is RADIUS-then-DAMAGE (doc had it reversed)

`Handler_Explosion_0x29` (0x006a0080, in `10_netfile_checksums.c`) reads:
`[0x29][objID:i32][pos:cv4][cf16 #1][cf16 #2]` then calls the damage-descriptor ctor
`FUN_004bbde0(&pos, cf16_1, cf16_2)`.

Descriptor (0x38 bytes, vtable `PTR_LAB_0088c6c4`, NiAlloc'd):
- `+0x08..0x10` = position vec3
- `+0x14` = **radius** (ctor's param_2)
- `+0x18` = radius squared (cached)
- `+0x1c` = **damage** (ctor's param_3)

Proof param_2 is radius, not damage:
1. ctor stores `param_2 * param_2` at +0x18 (radius-squared cache for sphere test).
2. `SetRadius` (0x004bbe90) writes +0x14 AND +0x18=v*v; `SetDamage` (0x004bbeb0) writes only +0x1c.
3. `DoDamage` (0x00594020) passes `(1.0/targetScale) * param_2` — a *spatial* normalization — while param_3 passes through unscaled.

So first CF16 on the wire = radius, second = damage. Doc said the opposite.

`ProcessDamage` (0x00593e50) applies two per-ship multipliers before dispatch:
ship+0x1b8 scales descriptor radius, ship+0x1bc scales descriptor damage (both skipped when == 1.0f).

## Tractor mode dispatch (resolves OQ-2)

Dispatch is in the **projector tick** `FUN_0057f8c0` (0x0057f8c0), switching on
`*(int*)(system + 0xf4)` where `system = *(projector + 0x24)`:

| mode | handler |
|---|---|
| 0 HOLD | 0x0057fcd0 |
| 1 TOW **and** 4 DOCK_STAGE_1 | 0x0057ff60 (shared) |
| 2 PULL | 0x00580590 |
| 3 PUSH | 0x00580740 |
| 5 DOCK_STAGE_2 | 0x00580910 |
| default | passthrough, no force consumed |

6 values / 5 handlers — modes 1 and 4 share one. That is exactly why prior docs said "five mode handlers".
Names come from SWIG: `App.py:6774-6779` `TBS_HOLD/TOW/PULL/PUSH/DOCK_STAGE_1/DOCK_STAGE_2` (declaration order ⇒ 0..5).

Force accounting: `system+0xfc += (availableForce - handlerReturn)` i.e. handlers return *unused* force.

## Tractor force + drag

- `FUN_00580f50` (projector, args dt + beamDistance): pulls MaxDamage from
  `EnergyWeaponProperty+0x78` (via 0x0056f930) and MaxDamageDistance from `+0x7c` (via 0x0056f940).
  Health terms are **pointer derefs, not additive offsets**: system cond = `*(*(this+0x24) + 0x34)`,
  projector cond = `*(this+0x34)`, optional target-condition gate on `*(*(this+0x24) + 0xf0) != 0`.
- `FUN_005822d0` (TractorBeamSystem): returns 0 if `+0xf8 <= 0`, else `+0xfc / +0xf8`
  (forceUsed / totalMaxForce). NB: projector `+0xf8` is the *target object id* — same offset, different class.
- Drag is applied by **four** ImpulseEngineSubsystem getters, all gated on `impulse+0xa8 != 0`
  (the TractorBeamSystem ptr), each reading a different `ImpulseEngineProperty` base field:
  - 0x00561230 → +0x4c MaxSpeed
  - 0x00561330 → +0x50 MaxAccel
  - 0x00561430 → +0x54 MaxAngularVelocity
  - 0x00561530 → +0x58 MaxAngularAccel

  Offsets confirmed from the SWIG setters (0x00645590/0x00645610/0x00645690/0x00645710).
  The three angular/accel variants clamp `(1-ratio)` to [0,1]; the MaxSpeed one does not clamp the
  factor (it clamps the *result* to <= base and floors at 0).

## DoDamage (0x00594020) xref set is FOUR, not three

Callers: `DoDamage_FromPosition` (0x00593650), **`FUN_005941b0`** (0x005941b0, thin
by-value-vector forwarder), `DoDamage_CollisionContacts` (0x005952d0), `FUN_005af420` (0x005af420).
Older docs list only three — they miss 0x005941b0. The *negative* claim still holds: no tractor
handler calls DoDamage or ProcessDamage.

## Class sizes

TractorBeamSystem and TractorBeamProjector are **both 0x100 bytes** — confirmed twice: SWIG ctors
(0x0061c3b0 / 0x0061c170) alloc 0x100, and the scalar-deleting dtors (0x00582170 / 0x0057ed80) free 0x100.
Vtables: system 0x00893794, projector 0x008936f0.

## Gotcha: decompiled corpus has no vtable byte dumps

`18_data_tables.c` does **not** contain vtable contents. Any doc claim of the form
"slot N = 0x...." cannot be checked from `reference/decompiled/` — only slot 0 is inferable
(the class's own dtor stores its vtable ptr). Two previously-documented "slot 1" addresses
(0x005820c0, 0x0057ecd0) are not function entry points in the corpus at all.
