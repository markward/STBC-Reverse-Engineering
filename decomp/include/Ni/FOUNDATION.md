# Foundation Inlines — byte-level justification

These five headers are inlined at *thousands* of call sites. If any is wrong, a
huge fraction of the binary mismatches at once and you cannot tell which of the
~14,800 functions are "really" wrong. They are therefore the **hard gate**: Phase 1
drives them to 100% reccmp match BEFORE any grinding.

This document records each decision, the evidence, and what breaks if it is wrong.
Evidence tagged **[offline-confirmed]** was verified from the binary/export in
Phase 0; **[canonical — Phase 1 verify]** is the well-established NetImmerse idiom,
to be confirmed against reccmp on the Windows box.

## 1. `operator new` routes to `NiAlloc`, never the CRT — `NiMemManager.h`

- **NiAlloc @ 0x00717840, NiFree @ 0x00717960** [offline-confirmed] (merged symbols).
- **NiAlloc is called 4,135 times** across the corpus, always with a literal size:
  `NiAlloc(0x10)`, `NiAlloc(0x94)`, `NiAlloc(0x28)`, `NiAlloc(0x24)`, `NiAlloc(0xc)`
  are all present in `16_netimmerse.c`. [offline-confirmed] That `push <size>; call
  NiAlloc` shape is exactly what a class-scoped `operator new` compiles to.
- **If wrong** (new routes to `malloc`): every one of ~3,900 construction sites in
  the binary mismatches.

## 2. Ref-count assignment is inc-before-dec, no self guard — `NiSmartPointer.h`

- The NI `NiPointer::operator=` increments the NEW object before decrementing the
  OLD, with no `this != &other` check. [canonical — Phase 1 verify]
- Inlined at thousands of sites (engine and game). The TG framework has a parallel
  `IncRefCount`/`DecRefCount` (e.g. `TGEvent` @ 0x005c6820 / 0x005c6890) with the
  same idiom. [offline-confirmed: the methods exist at those addresses]
- **If wrong** (dec-before-inc, or a self-guard added): thousands of assignment
  sites mismatch, and a self-assignment would prematurely free a live object.

## 3. `NiRefObject` layout: vtable +0x00, refcount +0x04, size 0x08 — `NiRefObject.h`

- `sizeof(NiObject) == 0x08` is verified in the design spec (§3.1 size table).
  [offline-confirmed] NiObject derives from NiRefObject with no added members, so
  NiRefObject is also 0x08: a vtable pointer (+0x00) and one `unsigned int`
  refcount (+0x04).
- DecRefCount deletes via the virtual destructor at the FINAL vtable slot (slot 10
  on NiObject — /GR-, so there is no -4 COL and slot 0 is GetRTTI). [offline-
  confirmed: vtable at 0x0088857C has 24 slots, slot 0 is code].

## 4. `NiPoint3` is 3 floats, returned by value, source-order arithmetic — `NiPoint3.h`

- **Layout = `fff`** [offline-confirmed]: `swig_new_NiPoint3` reads PyArg format
  `"fff:new_NiPoint3"` — three floats, no self. 12 bytes, no vtable.
- **No NRVO**: MSVC 6 returning `NiPoint3` by value emits a hidden return-slot
  pointer + copy that IS in the original. Do not remove it. [canonical — Phase 1 verify]
- **No reassociation**: x87 80-bit intermediates make `a*b+c*d` vs `c*d+a*b` emit
  different instruction order. Transcribe in source order. [canonical — Phase 1 verify]
- **If wrong**: NiPoint3 math is smeared across thousands of sites; any of these
  three errors mismatches all of them.

## 5. `NiTArray` layout + growth — `NiTArray.h`

- Members: `m_pBase`/`m_uiMaxSize`/`m_uiSize`/`m_uiGrowBy` at +0x00/+04/+08/+0C.
  Allocation via NiAlloc, confirmed by **`NiTPointerArray::SetSize` @ 0x00454C90**
  which calls NiAlloc/NiFree. [offline-confirmed: address in merged symbols; the
  reconciliation and vtable passes both touch this region]
- Growth: when full, grow max by `m_uiGrowBy`. [canonical — Phase 1 verify]
- **If wrong**: element access and `Add()` mismatch at hundreds of sites.

## Phase 1 checklist (Windows box)

1. Decompile `NiAlloc` (0x00717840) and confirm it is the sole allocator seam.
2. Decompile one `NiPointer::operator=` inline expansion; confirm inc-before-dec,
   no self guard.
3. Decompile a `NiPoint3::operator+` return site; confirm the hidden copy exists.
4. Build with `/MT /O2 /GR-`; run reccmp against a handful of known call sites for
   each header. All four must match before the grind starts.
