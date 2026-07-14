---
name: tractor-beam-audit-20260713
description: Full re-audit of the tractor half of docs/gameplay/repair-tractor-analysis.md — class IDs, force formula, 5 mode handlers, offset collisions, Appendix D deletions
metadata:
  type: project
---

# Tractor beam audit (2026-07-13) — corrections to `docs/gameplay/repair-tractor-analysis.md` Part 2

**Why:** the v5 pass marked the tractor RE "clean"; a byte-level re-read against
`reference/decompiled/05_game_mission.c` found ~12 material errors.
**How to apply:** treat the doc's Part 2 as unreliable until patched. Use the facts below.

## Class facts (all confirmed)
- TractorBeamSystem: vtable `0x00893794`, size **0x100** (deleting dtor `0x00582170` frees 0x100),
  RTTI IsA id **0x8021** (Cast helper `0x00582050`). Ctor `0x00582080`.
- TractorBeamProjector: vtable `0x008936f0`, size **0x100** (dtor `0x0057ed80`),
  RTTI IsA id **0x802E** (Cast helper `0x0057ea60`). Ctor `0x0057ec70`.
- WeaponSystem vtable `0x008938c4`, ctor `0x005840a0`; own fields start **+0xA8**.
- PoweredSubsystem vtable `0x00892d98`, size **0xA8**, ctor `0x00562240`.

## THE BIG ONE: +0xF0..+0xFC collide across the two classes
| off | TractorBeamSystem | TractorBeamProjector |
|-----|-------------------|----------------------|
| +0xF0 | targeted **ShipSubsystem\*** (force multiplier) | beam **length** (float), rewritten each tick with hit distance |
| +0xF4 | **mode** (TBS enum) | beam **visual effect object\*** (refcounted, alloc'd in 0x00580d70) |
| +0xF8 | totalMaxDamage (float) | current **target object ID** |
| +0xFC | forceUsed (float) | saved **CanCollide** flag of dock target (byte) |
Projector reaches the system via **projector+0x24** (deref, then add).

## Corrections
- `0x00582460` **is not in the corpus** (hole between 0x00582430 and 0x00582490). Same class of
  Ghidra hole as `0x005652A0`. Its existence is *corroborated* — `FUN_00582280`
  (SumProjectorMaxDamage) has **zero callers** and system+0xF8 is written nowhere else.
- Appendix D: `DAT_0088B9C0`, `_DAT_00888860`, `_DAT_00888B54`, `_DAT_00888B58`, `DAT_008936E8`
  ALL have **zero occurrences** → delete. The clamps/constants are folded literals
  (1.0 clamp real; TOW cap is a folded **3.0**; DOCK_2 cap is a folded **1.0**).
- Projector Update `0x00581020` caches **GetMaxCharge** (prop+0x68) into projector+0xA0 — i.e. the
  charge is forced to max every tick, so **MinFiringCharge never gates a tractor**. Doc says
  "caches maxDamage" — wrong.
- `+0xA0` is a **PoweredSubsystem** field = power-draw mode selector (0/1/2 → FUN_00563A70 /
  FUN_00563BB0 / FUN_00563CB0, chosen in PoweredSubsystem::Update 0x00562470). NOT "AI tractor mode".
- `+0xA4` is not "firing state" — StopFiringHandler (0x005826A0) zeroes it *around* the vtable+0x90
  CeaseFire call then restores it, and 0x00582490/0x005825A0 gate event **broadcast** on it. It is an
  event/network-emit enable.
- Friendly-tractor penalty is **100% Python** (MissionLib.py). UtopiaModule+0x4C/+0x50/+0x54 are inert
  float slots exposed via SWIG. Expiry fires `ET_FRIENDLY_FIRE_GAME_OVER` — single-player only, and
  only when the target is in the mission's FriendlyGroup and not the TractorGroup.
- PULL (0x00580590) / PUSH (0x00580740) are exact mirrors: normalized dir × (force × **0.7**) applied
  as an impulse, and they **always return force × 0.3** — constant 70% consumption, mass-independent.
- TOW/DOCK_1 (0x0057FF60) **translates the target directly** (vtable+0x78), it does not apply an
  impulse. Destination = point 10 units along the projector's forward axis (FUN_0057F7E0).
- DOCK_1 → DOCK_2 when gap < 0.5 units **or** alignment angle < DAT_009A28D4/9. DOCK_2 completion
  posts **0x00800085 (ET_TRACTOR_TARGET_DOCKED)**, calls system vtable+0x98, resets mode to 1 (TOW).
- Projector Fire (`0x0057F580`, virtual) **disables ship↔target collision** during DOCK stages
  (DamageableObject::EnableCollisionsWith 0x005946F0, prior value cached at projector+0xFC).

## Standing
"No direct damage" CONFIRMED by full callee enumeration of all 5 handlers — none reach DoDamage,
FUN_00593E50, or 0x005AF4A0. No shield reads either.
