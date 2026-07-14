---
name: swig-name-recovery-technique
description: Recover real C++ class/method names and struct offsets for STBC without Ghidra, by mining the SWIG wrappers in reference/decompiled/07_audio_input.c
metadata:
  type: reference
---

# Recovering real names + offsets from SWIG wrappers (no Ghidra needed)

`reference/decompiled/07_audio_input.c` contains ~4,000 `swig_<Class>_<Method>` wrappers,
each with a Ghidra pre-comment giving the **full ancestor chain**, e.g.:

```
/* category=swig  class=PhaserBank  binding=direct  join=c_symbol
     ancestors: EnergyWeapon -> Weapon -> ShipSubsystem -> TGEventHandlerObject -> ... */
```

Each wrapper either (a) tail-calls the real `FUN_<addr>` implementation, or (b) inlines a
direct field read/write. This makes it a **ground-truth name + offset oracle**.

## Method
Split the file on `// ====== 0x<addr>  <name> ======` banners; for each `swig_*` function,
extract the `FUN_[0-9a-f]{8}` it calls and any `+ 0xNN)` offsets in its body.

- Wrapper calls exactly one `FUN_` → that FUN **is** `Class::Method`.
- Wrapper has no call, just `*(x + 0xNN)` → offset **is** the field. Getter+setter agreeing
  on the same offset is near-proof.
- Wrapper does `(**(code **)(*this + 0xNN))()` → the method is **virtual at vtable+0xNN**,
  NOT a field. Watch for this: `Weapon::Fire`=+0x7C, `FireDumb`=+0x80, **`CanFire`=+0x84**,
  `IsFiring`=+0x88. Naively grepping "off=0x84" misreads a vtable slot as a struct field.

## Getting class sizes + vtables
Scalar deleting dtors call `FUN_00717b20(<size>)` (NiFree). Match the dtor to the vtable
its base dtor assigns (`*in_ECX = &PTR_FUN_<vtable>`) to pair size↔vtable.

## Caveats
- Ghidra's dump has **address gaps** — some functions were never created. Verify a cited
  `FUN_<addr>` actually exists (`grep '====== 0x<addr>'`) before trusting a doc that names it.
  Example: docs cited `FUN_005652a0` (repair rate); no such function exists — the region
  0x005651c0..0x00565520 is undisassembled.
- Ghidra folds float DAT_ constants into literals, so a doc citing `DAT_00890550` may have
  come from a disassembly view while the decompiled C shows the raw value (e.g. `1.25`).
</content>
</invoke>
