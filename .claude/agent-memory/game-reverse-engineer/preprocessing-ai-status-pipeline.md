---
name: preprocessing-ai-status-pipeline
description: PreprocessingAI::Update status mapping, DoPreprocessing time gate + cached-status fallback, and the AIManager tear-down on US_DONE
metadata:
  type: project
---

# PreprocessingAI / AI status pipeline (stbc.exe)

Enums (SWIG, App.py order): `PS_NORMAL=0, PS_SKIP_ACTIVE=1, PS_SKIP_DORMANT=2, PS_DONE=3,
PS_INVALID=4` · `US_ACTIVE=0, US_DONE=1, US_DORMANT=2, US_INVALID=3`.

## Layout (PreprocessingAI, vtable `0x0088C12C`, size 0x4C, ctor `0x0048E2B0`)
`+0x20` bActive · `+0x21` bHasFocus · `+0x23` bInterruptable (base ctor `0x00470520` sets **1**) ·
`+0x24` owner objId · `+0x28` PyObject* preprocessor · `+0x2C` char* methodName ·
`+0x30..+0x36` hasattr cache (Activate/Deactivate/GetNextUpdateTime/Reset/GotFocus/LostFocus/GetStatusInfo)
· `+0x38` nextUpdateTime (**ctor: 0.0**) · `+0x3C` bForceUpdate (**0**) · `+0x40` 0 ·
`+0x44` cachedStatus (**0 = PS_NORMAL**) · `+0x48` **containedAI** (child).
The vtable is exactly 23 slots (0x00–0x58); `0x0088C188` (PriorityListAI) begins immediately after.

## `PreprocessingAI::Update` = `0x0048EA30` (vtable +0x30)
```
r = this->vtbl[+0x58](double endTime)            // DoPreprocessing
child = this[+0x48]
if (child && child->bActive && !child->IsInterruptable())   // vtbl+0x04
      { child->GotFocus() if !hasFocus; return child->Update(endTime); }   // status IGNORED
switch (r) { 0: run child, return its status; 1: return US_ACTIVE(0);
             2: return US_DORMANT(2); default(3,4): return US_DONE(1); }
```
Quirk: at `0x0048EA72` it zeroes the low dword of the incoming double before forwarding it to the
child, so children see `endTime` with its low mantissa bits cleared.

`IsInterruptable` (+0x04): PreprocessingAI `0x0048EA10` = `own && (!active || child->IsInterruptable())`
— **no NULL check on the child**. PriorityListAI `0x00490310` is the same but null-checks `+0x28`.
`SetActive` (`0x0048E710`) cascades to the contained AI.

## `PreprocessingAI::DoPreprocessing` = `0x0048ECE0` (vtable +0x58) — *Ghidra has no function here; disassemble raw*
`edi = cached(+0x44)`. If `!bForceUpdate && gameTime(*0x9A09D0 + 0x90) < nextUpdateTime(+0x38)` → return cached.
Else call `FUN_006F8CF0(pyObj, methodName, retFmt="i" @0x008D8804, &out, argFmt="(f)" @0x008DB130, double endTime)`.
**If that returns -1 (attr missing / exception / bad return type), `edi` is left holding the CACHED
status** — a permanently failing preprocessor therefore reports PS_NORMAL forever. Then optional
`GetNextUpdateTime()` → `+0x38 = gameTime + delta`. Epilogue: `+0x44 = edi; +0x3C = 0; return edi`.
**No filtering, no clamping — the Python int is returned raw.**
`SetPreprocessingMethod` (SWIG `0x0048EE90` → `0x0048E400`) does **not** validate the preprocess
method name; only the 7 auxiliary methods get hasattr-cached.

## Tear-down on US_DONE — `AIManager::UpdateAI` `0x004722D0` (profiler "Ship::%s::UpdateAI")
`g_AIManager = 0x009817A8` (+0x18 = `DAT_009817C0` "AI currently updating", +0x1C = `DAT_009817C4`
"was deleted during its own update").
`status = root->Update()`; `status==1 (US_DONE)` → `root->LostFocus(); root->SetInactive();`
**`AIManager::RemoveAI(0x00472810)(root, bDelete=1)`** → posts **ET_AI_DONE = 0x800016** with the
ship's object id, unlinks the entry, and **deletes the AI**. `status==2` → posts
**ET_AI_DORMANT = 0x800017**, AI kept. There is **no guard** — any root reporting US_DONE dies.

So a Python preprocessor returning `PS_DONE` really does destroy the ship's whole AI tree. The
`AI/Compound` trees survive only because the offending nodes are swapped for native C++ ones — see
[[ai-codeai-optimization-registry]].
