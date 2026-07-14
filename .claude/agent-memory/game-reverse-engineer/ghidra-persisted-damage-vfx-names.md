---
name: ghidra-persisted-damage-vfx-names
description: What of the damage-VFX RE is now PERSISTED in the live Ghidra DB (25 renames applied), the 4 vtable-only bodies that could not be persisted, and the vtable-slot-pair oracle that proves the TestHit/ApplyWeaponHit override pairing.
metadata:
  type: project
---

# Damage-VFX names persisted into the live Ghidra DB (2026-07-14)

**25 renames APPLIED and read-back-verified** in `~/stbc`. Do not re-apply; they are live.

Shipped (evidence-backed, no suffix):
`0x005AC250 ShipClass_RunDeathScript` · `0x005918F0 DamageableObject_RemoveVisibleDamage` ·
`0x00592680 DamageableObject_DamageRefresh` · `0x005942D0 DamageableObject_DisableGlowAlphaMaps` ·
`0x005AF010 ShipClass_WeaponHitHandler`

Invented (descriptive, **`_INV` suffix** — these are NOT shipped symbols): 20 more, all findable with
`search_functions_by_name("_INV")`. The suffix is the convention: it makes speculative names
self-identifying in the DB so a later reader never mistakes them for recovered symbols.

## The 4 that CANNOT be persisted — no Ghidra function object exists

`0x005AE730` ShipClass::TestHit · `0x005AED90` ShipClass::ApplyWeaponHit ·
`0x00594430` DamageableObject::ApplyWeaponHit · `0x004EA3E0` ShieldGlowPatch::Update
(plus `0x005927E0`, a task-pump callback body).

`rename_function_by_address` returns `"Failed to rename function"` on all of them. This is the
`.rdata` vtable blind spot from CLAUDE.md, hit head-on — **the two most important functions of the
whole shield-absorption RE are exactly the two Ghidra cannot see.**

## The vtable-slot-pair oracle (strong, reusable)

`get_xrefs_to` on a vtable-only body returns its **`.rdata` slot address**. That gives an exact
base/derived join for free:

| | TestHit | ApplyWeaponHit |
|---|---|---|
| DamageableObject vtable | `0x00893EC8` | `0x00893ECC` |
| ShipClass vtable | `0x00894480` | `0x00894484` |

Both pairs are **consecutive 4-byte slots at the same relative index** — the derived class overrides
the base pair in place. This independently confirms the TestHit/ApplyWeaponHit pairing *without
reading a single instruction*. **Use `get_xrefs_to` as a cheap vtable-slot oracle on any body Ghidra
refuses to decompile.**

## The code IS disassembled — only the Function object is missing

`get_xrefs_to 0x00594310` shows `UNCONDITIONAL_CALL` from **`0x005AE78A`, `0x005AE95D`, `0x005AEA26`**
— all three inside the un-objectified body of `0x005AE730`. A CALL xref can only exist off a
*disassembled instruction*. So Ghidra has decoded the bytes and simply never wrapped them in a
function.

**Consequence for tooling: this does NOT need force-disassembly.** It needs `CreateFunctionCmd` at
the entry points. That is a much smaller, safer script than the "force-disassemble every .rdata
vtable target" plan CLAUDE.md proposes. (That plan is still right *in general* — but for this
cluster, disassembly already happened.)

Bonus finding, free from the same xrefs: ShipClass::TestHit calls the base
`DamageableObject::TestHit` **three times** — consistent with a per-facing ellipsoid ray test.

## Tooling gap

GhidraMCP 1.4 has **no `create_function` endpoint**. Nothing reachable over MCP can fix this. See
[[ghidra-create-function-script]] for the script spec and the headless-vs-GUI answer.
