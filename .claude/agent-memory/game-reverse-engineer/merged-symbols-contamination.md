---
name: merged-symbols-contamination
description: tools/merged/stbc_merged_symbols.csv systematically misnames NI symbols two ways (rotated stream-method roles + derived-class-name-on-base-class-block). Proven byte-level. Do not re-apply the CSV.
metadata:
  type: project
---

# The merged-symbols import (commit 00cbfaa) is contaminated — two proven error classes

**`tools/merged/stbc_merged_symbols.csv` STILL contains the bad mappings.** Re-applying it re-breaks
the DB. Verified 2026-07-14: `0x007d87a0,NiColorData_ctor` is still in the file (it is really
`NiObject::NiObject`).

Scope: only the **1,005 non-swig rows** are at risk. The 3,976 `swig_*` rows come from the PyMethodDef
table and are ground truth. The 117 `NiRegister_*` + 117 `NiFactory_*` rows are **provably correct**
(they pass the literal class-name string to the factory registry).

---

## ERROR CLASS B — the stream methods are ROTATED (SOLVED **and REPAIRED in the live DB 2026-07-14**)

> ✅ **REPAIR APPLIED — do not "fix" this again.** 81 functions renamed in `~/stbc` on 2026-07-14.
> All 128 streaming-named NI functions in the DB now match ground truth; verified by readback.
> Anti-reinversion evidence is written as decompiler comments on **0x007D8820** and **0x007D8940**.
> If you find a `*_RegisterStreamables` at vtable slot 4 again, someone re-applied the bad CSV.
>
> **The rule has ZERO exceptions binary-wide.** Confirmed three independent ways:
> 1. Byte probe on NiObject (read `+0x40` / write `+0x44` / `ret 4` / `call 0x817170`).
> 2. **Parent-call chain**: every derived `LoadBinary` calls its base's `LoadBinary`. Seeding the
>    propagation *only* with the byte-proven NiObject quartet resolved **441 functions, no conflicts.**
> 3. **Vtable harvest**: **72/72** vtables in `.rdata` hold the quartet in memory order
>    Load→Link→Register→Save at slots 4..7. No class deviates.
>
> Gotcha for future passes: **`LinkObject` cannot be resolved by call-chain** — `NiObject::LinkObject`
> is an empty `ret 4`, so derived LinkObjects usually do NOT call up. Pin slot 5 **positionally**
> (it is the one between chain-proven slot 4 and slot 6).

The importer assigned names positionally in the order (Register, Load, Link, Save), but the real
`NiObject` vtable order is **(Load, Link, Register, Save)**. Result: a rigid off-by-one over slots 4–6.

| vtable slot | CSV / DB name | **TRUE method** |
|---|---|---|
| 4 (+0x10) | `*_RegisterStreamables` | **`LoadBinary`** |
| 5 (+0x14) | `*_LoadBinary` | **`LinkObject`** |
| 6 (+0x18) | `*_LinkObject` | **`RegisterStreamables`** |
| 7 (+0x1c) | `*_SaveBinary` | `SaveBinary` (role correct) |

**Byte-level proof** (`NiObject`, vtable 0x00898B94, ctor 0x007D87A0 → `mov [eax],0x898b94`):
- slot 4 = `0x007D8820`: `mov ecx,[esi+0x40]` → calls the read-stream's `vtable[+8]` with `push 4`.
  **Reads** 4 bytes. → LoadBinary.
- slot 5 = `0x007D8930`: literally `ret 4`. The empty base `NiObject::LinkObject`.
- slot 6 = `0x007D8940`: pushes `this` twice into helper `0x00817170` (RegisterSaveObject),
  `test al,al` → returns bool. → RegisterStreamables.
- slot 7 = `0x007D8A40`: calls own `GetRTTI` (slot 0), registers the type, then `mov ecx,[edi+0x44]`
  → **writes** via the write-stream. → SaveBinary.

**NiStream: `+0x40` = read stream, `+0x44` = write stream.** Confirmed again on `NiNode`
(vt 0x00898F2C, slot 4 = 0x007E5630 reads `[ebp+0x40]` for child link IDs; slot 7 = 0x007E5940
writes `[ebx+0x44]`).

**Structural confirmation: across 35 vtables harvested from `*_ctor` symbols, the DB name at slot 4 was
`*_RegisterStreamables` 27/27, slot 5 `*_LoadBinary` 20/20, slot 6 `*_LinkObject` 20/20, slot 7
`*_SaveBinary` 21/21. Zero exceptions.** The mapping is mechanical, so the repair is mechanical.

Blast radius class B: **85 names** (34 RegisterStreamables + 24 LoadBinary + 27 LinkObject).

> This settles the S4-vs-S6 conflict: **S6 was right, S4's vtable map was wrong.**
> ⚠ My own older memo `ni-vtable-oracle-and-streaming-misnames.md` says only "`*_RegisterStreamables`
> is actually LoadBinary" — that is right but incomplete; all three of 4/5/6 move.

---

## ERROR CLASS A — a class block is named after a DERIVED class, not the base it implements

Measured with the **registration-anchor oracle**: `docs/engine/nirtti-factory-catalog.md` gives
class-name → registration-fn; each class's ctor is the first `*_ctor` after its registration fn.
(93/96 catalog class-name strings independently verified byte-for-byte in the PE.)

- **Concrete (registered) classes: 8 mislabeled / 28 testable = 28.6%** (95% CI ±16.7%).
- **Abstract base classes (the 17 RET-stub factories): 4/4 tested were mislabeled** — the error
  concentrates here, exactly as expected, since a base's block gets its first derived child's name.

Proven-mislabeled blocks (12 found so far):
`NiColorData`→NiObject · `NiClusterAccumulator`→NiAccumulator · `NiTrianglesData`→NiTriBasedGeomData ·
`NiDirectionalLight`→NiLight · `NiStringExtraData`→NiExtraData · `NiBezierMesh`→NiNode ·
`NiAlphaAccumulator`→NiClusterAccumulator · `NiEnvMappedTriShapeData`→NiTriShapeData ·
`NiEnvMappedTriShape`→NiTriShape · `NiAutoNormalParticlesData`→NiParticlesData ·
`NiAutoNormalParticles`→NiParticles · `NiFltAnimationNode`→NiSwitchNode

Population at risk = **315 Ni class-method names** (553 `Ni*` rows − 234 provably-correct
`NiRegister_*`/`NiFactory_*`). **129 are already proven wrong** across those 12 blocks.
Point estimate for the full sweep: **~150–230 of 315 (roughly 50–70%)**.

---

## Remediation recipe (detection oracles, both mechanical)

1. **Class identity** — `NiRegister_X` passes the literal class-name string; the ctor is the first
   function after it. Slot 0 of the installed vtable is `B8 <&ms_RTTI> C3`, giving a stable
   vtable ↔ ms_RTTI ↔ class-name join. Rename each block from the **string**, never from a sibling.
2. **Method role** — take the ctor's `mov dword ptr [reg], <vtable>`, then rename by slot:
   4→LoadBinary, 5→LinkObject, 6→RegisterStreamables, 7→SaveBinary.

Do NOT re-run `tools/merged/stbc_merged_symbols.csv` until it is regenerated with these oracles.
