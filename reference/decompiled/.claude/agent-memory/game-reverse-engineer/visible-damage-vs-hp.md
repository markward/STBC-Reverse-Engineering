---
name: visible-damage-vs-hp
description: STBC has TWO unrelated damage systems - DoDamage/AddDamage is cosmetic hull-breach geometry, NOT hit points. Critical trap for anyone reading the damage pipeline.
metadata:
  type: project
---

# Two damage systems — do not conflate

STBC has **two completely separate "damage" pipelines**. Confusing them is the single
easiest mistake in this codebase, because the merged Ghidra symbol `DoDamage` sounds
like the HP path but is not.

## 1. Visible/geometry damage (cosmetic) — `DoDamage` chain
`DamageableObject::AddDamage(pos, radius, damage)` → vtable slot **+0x154** →
`DoDamage` (0x00594020) → `ProcessDamage` (0x00593e50).

Builds a **0x38-byte damage-field descriptor** (vtable `PTR_LAB_0088c6c4`,
ctor 0x004bbde0):
- `+0x08..0x10` center (target-model LOCAL space)
- `+0x14` **radius**, `+0x18` radius² (derived cache), `+0x1c` **strength**
- `+0x20..0x34` AABB = center ± radius (broadphase only)

Descriptors are metaball field sources. Per mesh vertex (in FUN_004b4e50, ~0x004b52xx):
`weight[v] = Σ_d  d.strength * (1 - dist²/d.r²)²`  (0 outside r), then thresholded
against `damageModel+0x08` to cut hull-breach geometry + burn a damage-texture voxel grid.

**No HP is ever subtracted on this path.** Naming proof: `+0x1B8` /`+0x1BC` on the ship are
`SetVisibleDamageRadiusModifier` / `SetVisibleDamage**Strength**Modifier` (SWIG), and the
shipped script `Effects.py:698` calls `pObject.AddDamage(pEmitPos, fRadius, fDamage)`.

## 2. Hit points (real) — condition chain
`ShipClass::DamageSystem` (swig 0x0060bde0) → **FUN_005af4a0** →
`newCond = subsys[+0x30] - damage` → **FUN_0056c470 = Subsystem::SetCondition**
(writes `+0x30` condition, `+0x34` = condition/maxCondition — the value StateUpdate
flags=0x20 serializes). Returns leftover damage for cascade.
AoE HP is `SetSplashDamage(damage, radius)` — a *different* pair from VisibleDamage*.

## Gotcha: opcode 0x29 double-scales on the wire
Sender `FUN_00595c60` (0x00595c60) replays the object's **already-ProcessDamage-mutated**
descriptor list (`obj+0x13c`) onto the wire. The receiver's `Handler_Explosion_0x29`
(0x006a0080) calls `ProcessDamage` again, re-applying `+0x1B8`/`+0x1BC`. Ships whose
Python stats set `DamageRadMod`/`DamageStrMod` != 1.0 (loadspacehelper.py) therefore get
the modifier applied **twice** on remote clients. Ships at 1.0 are unaffected
(ProcessDamage compares against 0x3f800000 and skips).

Wire order (confirmed both sides):
`[0x29][objID][CompressedVector4 pos][CF16 radius(+0x14)][CF16 strength(+0x1c)]`
Note `+0x18` (r²) is never transmitted — the receiving ctor recomputes it.
