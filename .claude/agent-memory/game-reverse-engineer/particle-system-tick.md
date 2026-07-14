# NiParticleSystemController — the particle tick (2026-07-14, slice S6)

BC is a space-combat game: phaser/torpedo trails, explosions, warp flash, nacelle glow and damage
sparks ALL run this loop. It is one of the most-exercised parts of the renderer.

**Most of this code is a Ghidra corpus hole** — `Update`, `NiGravity::Update`,
`NiGravity::ComputeXFormedVectors`, `NiGravity::SaveBinary` have **no Ghidra function**
(vtable-only reachable; auto-analysis never made functions). GhidraMCP 1.4 has no
`create_function`, so they **cannot be renamed** — I left disassembly comments. Raw-disassemble
the PE with capstone to read them.

## Class facts

| | |
|---|---|
| `NiParticleSystemController` | vtable **0x00898790** (21 slots), factory 0x007B2320, base ctor 0x007AEB70, **sizeof 0x150** |
| `NiGravity` | vtable 0x00898348 (15 slots), factory 0x0079ECD0, sizeof 0x48 |
| `NiParticleBomb` | vtable 0x008983C8, sizeof 0x54 |
| `NiPlanarCollider` | vtable 0x00898448, sizeof 0x80 |
| `NiSphericalCollider` | vtable 0x00898408, sizeof 0x38 |
| `NiParticles` | vtable 0x008995D8, sizeof 0xE4 |
| `NiParticlesData` | vtable 0x0089958C, sizeof 0x44, LoadBinary 0x007F4900 |

## `NiParticleModifier` vtable (base of Gravity/Bomb/PlanarCollider/SphericalCollider)

Slots 0-11 are NiObject's. Then:
- **slot 12 (+0x30) = `Update`** — the per-frame modifier hook (gravity/bomb/collide happen here)
- **slot 13 (+0x34) = `ComputeXFormedVectors`** — local→world pre-pass
- slot 14 (+0x38) = chain/attach helper
- **instance `+0x08` = next-modifier link** (chain walk is literally `m = *(m+8)`)

## Key addresses

| Addr | What | Ghidra fn? |
|---|---|---|
| **0x007B1B90** | `NiParticleSystemController::Update(float)` — vtable slot 14 (+0x38), **pure-virtual in NiTimeController** (base slot = `_purecall` 0x00859A0B) | ❌ hole |
| **0x007B0330** | `UpdateParticles(float)` — the integrator, 1288 instrs | ✅ renamed |
| 0x007AFC30 | `RemoveParticle(i)` — swap-with-last | ✅ renamed |
| 0x007AFE10 | `SpawnParticlesOnDeath(info)` | ✅ renamed |
| 0x007B1AB0 | `ComputeEmitterWorldTransform(emitter,&scale,&trans,&rot)` | ✅ renamed |
| 0x007B3BA0 | `TargetIsRequiredType()` — slot 19, pure-virtual; walks NiRTTI parents vs `NiObjectNET::ms_RTTI` (0x009A1500) | ❌ hole |
| 0x0079E970 | `NiGravity::Update` — modifier slot 12 | ❌ hole |
| 0x0079E8B0 | `NiGravity::ComputeXFormedVectors` — modifier slot 13 | ❌ hole |

## Controller field map (tick-critical; traced to instructions)

| Off | Field |
|---|---|
| 0x08 | flags u16: **bit3** = animating gate; **bit5** = recompute emitter xform; **bits 8-10 (`&0x700`)** = spawn-on-death mode (`== 0x300`) |
| 0x14 | m_fLoKeyTime (restart target) |
| 0x20 | m_fLastTime (raw-time early-out) |
| 0x28 | m_pkTarget (NiObjectNET*) |
| 0x64 | **active particle count** |
| 0x98 | **m_fLastUpdateTime** (scaled) |
| 0xA0 / 0xA4 / 0xA8 | per-particle float arrays (A4 drives the expire test) |
| **0xAC** | **particle-MODIFIER chain head** |
| **0xB0** | **particle-COLLIDER chain head** (two SEPARATE chains — nif.xml confirms) |
| 0xB8 / 0xBC | particle positions / velocities (NiPoint3*) |
| 0xC0 | 16-byte-stride per-particle array |
| 0xC8 / 0xEC / 0xF8 | cached emitter world rot (NiMatrix3) / trans (NiPoint3) / scale (float) |
| 0x148 | **m_pkEmitter**; 0x14C = fallback emitter when 0x148 is NULL |

## The tick

```
Update(fTime):                                     ; 0x007B1B90
  if !(flags[+0x08] & 0x08)        return          ; not animating
  if (m_fLastTime[+0x20] == fTime) return          ; same frame
  fScaled = vtable[+0x48](fTime)                   ; slot 18 = ComputeScaledTime
  if (m_fLastUpdateTime[+0x98] <= 0 || fTime == 0) goto INIT
  dt = fScaled - m_fLastUpdateTime
  if (|dt| < 1e-4) return
  if (fScaled < m_fLastUpdateTime):                ; TIME WENT BACKWARD -> hard restart
      while (n = count[+0x64]) RemoveParticle(n-1) ; kills EVERY particle
      m_fLastUpdateTime = m_fLoKeyTime[+0x14]
      ComputeEmitterWorldTransform(); <reinit 0x007B19A0>
  UpdateParticles(fScaled)                         ; 0x007B0330
  m_fLastUpdateTime = fScaled
INIT:                                              ; first frame / t==0: record time,
  m_fLastUpdateTime = fScaled                      ; recompute emitter xform, DO NOT step
  ComputeEmitterWorldTransform(); <reinit>
```

`UpdateParticles` — 5 phases:
1. **Emitter xform + emitter velocity** (gated on flags bit5). Emitter linear velocity =
   (newWorldTrans - cached[+0xEC]) / dt; if dt < 1e-4 velocity is **forced to 0** (no divide).
2. **Modifier world pre-pass** — walks BOTH chains, calls **slot 13** on each.
   **Colliders (+0xB0) are transformed BEFORE modifiers (+0xAC).**
3. **Age + expire** — `if (dt + arrB[+0xA4][i] < lifetime) continue;` else gather the dying
   particle's info, `RemoveParticle(i)`, **`i--`** (swap-with-last compaction ⇒ must re-test i),
   and if `(flags & 0x700) == 0x300` call `SpawnParticlesOnDeath`.
4. **Modifier apply** — walks the chains calling **slot 12** (`Update`). `NiGravity::Update`
   branches on `m_uType[+0x14]`: **==1 → POINT** gravity (dir = pos − m_kXFormPos, normalized via
   `fsqrt`, zero-length guarded); **else → PLANAR** along m_kXFormDir.
5. **Birth/spawn** — `__ftol` turns an accumulated birth rate into an int count, then a long
   `rand()` sequence randomizes direction/speed/lifespan.

## Float constants (READ OUT OF THE PE, not from decompiler output)

| VA | Value | Meaning |
|---|---|---|
| 0x00888DBC | 3.05185e-05 | `1/32768` → `rand()*k` ∈ [0,1) |
| 0x00888DB4 | 6.10370e-05 | `2/32768` → `rand()*k − 1` ∈ [−1,1) |
| 0x008987E4 | 3.05185e-06 | `1/327680` fine spread |
| 0x008887A8 | 0.5 | centering offset |
| 0x00888DB8 | 0.05 | spread base |
| 0x0089878C | 0.0001 | dt epsilon (Update) |
| 0x0088DA20 | 0.0001 | dt epsilon (emitter-velocity divide guard) |
| 0x00888860 | 1.0 · 0x00888B54 = 0.0 | reciprocal numerator / zero compare |

## NiGravity layout — COMPLETE, byte-exact (sizeof 0x48)

Matches `nif.xml` field-for-field (`Unknown Float 1, Force, Type, Position, Direction`).

| Off | Field |
|---|---|
| 0x00/0x04/0x08 | vtable / refcount / **m_pkNextModifier** |
| 0x0C | m_fDecay | 0x10 | m_fForce |
| 0x14 | **m_uType (1 = point, else planar)** |
| 0x18 | m_kPosition (local) · 0x24 m_kDirection (local) |
| 0x30 | m_kXFormPos (world, cached) · 0x3C m_kXFormDir (world, cached) |

## ⚠ Open / do not trust

The expire test compares `dt + arrB[+0xA4][i]` against a **scalar** `[ctrl+0x3C]`, yet nif.xml
defines both `Lifetime` **and** `Lifetime Variation`. Either variation is baked into the age array
as a negative start offset, or `+0x3C` is not the lifetime. **Do not rely on the `+0x3C` label.**
