# Renderer surface map (recon 2026-07-14)

## The one fact that unlocks the renderer
**`NiCamera` owns the renderer: `NiCamera+0x188 = NiRender*`.** (Byte-proven: `FUN_00438290`
does `NiAlloc(0x224)` -> `NiCamera_ctor` -> `piVar11[0x62] = renderer`; 0x62*4 = 0x188.)
`NiCamera` sizeof = **0x224**. The three functions at `0x007e7f70 / 0x007e7fa0 / 0x007e81b0`
are **NiCamera methods**, not free functions — Ghidra drops their ECX `this`, which makes them
look like globals. Do not be fooled.

- `NiCamera::BeginFrame`   `0x007e7f70` -> renderer vt[+0x48]
- `NiCamera::RenderScene`  `0x007e7fa0` -> renderer vt[+0xa4],[+0x98],[+0xac],[+0xb0],[+0x9c]
- `NiCamera::DisplayFrame` `0x007e81b0` -> renderer vt[+0x44]

**`NiRender+0x08 = NiAccumulator*`** (the sort/accumulate stage). `FUN_004e0c50` temporarily
swaps it => "render with a custom sorter" path.

## Renderer creation
- `FUN_00438290` = UtopiaModule::CreateRenderer. Reads INI `Graphics Options` /
  `Display Device|Width|Height`. Strings `D3D Render Creation Error...`, `Renderer Creation Failure`.
- `FUN_007c09c0` = **NiD3DRender::Create**. `NiAlloc(0x2ac)` => **NiD3DRender sizeof = 0x2AC**.
  QueryInterface with GUID at `0x0089dcc0` -> stores COM iface at `NiD3DRender+0x14`.
  Calls `FUN_007c9df0` (DD object) then `FUN_007c3480` (device/surface/mode setup).
- `FUN_007ba2e0` = graphics setup **dialog** (DialogBoxIndirectParamA, DlgProc `LAB_007b9b20`).
- `FUN_007c8eb0` = device enumeration. `GetModuleHandleA("DDRAW.DLL")` +
  `GetProcAddress("DirectDrawEnumerateExA")`, falls back to the IAT `DirectDrawEnumerateA`
  (`0x0086efe0`) — **the ONLY DirectX IAT import in the whole binary**; everything else is COM
  vtable calls, so `list_imports` tells you almost nothing about the renderer.

## Vtables
| VA | Class | Slots | Size |
|---|---|---|---|
| `0x00898984` | NiD3DRender (primary) | 55 | 0xDC |
| `0x00898a60` | NiD3DRender sub-object @ this+0xCC | 5 | 0x14 |
| `0x00898a74` | NiD3DRender sub-object @ this+0x1C | ~35 | — |
| `0x00898e50` | NiRender (abstract; many `__purecall` 0x00859a0b) | 55 | 0xDC |

NiRender slot map (same indices on NiD3DRender):
+0x44 DisplayFrame(0x007c1480) · +0x48 BeginFrame(0x007c1490) · +0x60 SetBackgroundColor(0x007c15d0)
+0x98 SetCameraData(0x007c1330) · +0x9c(0x007c13a0) · +0xa4(0x007c16f0) · +0xac(0x007c1bf0)
+0xb0(0x007c1c70) · +0x34 GetCaps

## Address blocks (function counts from reference/decompiled headers)
| Range | Content | funcs | named |
|---|---|---|---|
| 0x007b7000-0x007bfcf0 | D3D mode/caps enum + setup dialog | 83 | 0 |
| 0x007bfcf0-0x007c8000 | NiD3DRender impl (vtable bodies, render state) | 93 | 4 |
| 0x007c8000-0x007cb000 | DDraw/D3D device + surface COM glue | ~30 | 1 |
| 0x007cb000-0x007d8000 | NiD3DGeometryGroupManager (0x007cb2c0), vertex buffers | ~100 | 0 |
| 0x007d8000-0x007e8000 | NiObject/NiAVObject/NiNode/NiCamera/accumulators | 307 | 120 |
| 0x007e8000-0x00812000 | NI geometry, properties, lights, particles, screen | 712 | 240 |
| 0x00720000-0x0073a000 | TG UI/icon draw layer | ~568 | 1 |

**The D3D backend (0x007b7000-0x007d8000, ~307 funcs) is 98% unnamed — the biggest unclaimed
renderer block in the binary.**

## Game/TG draw layer
- `SetClass::Render` `0x00410730` (virtual only; vtable refs 0x00888ae4, 0x0088ce60)
- `SetClass::RenderWithCamera` `0x004107d0` — split-Z 2-pass, calls NiCamera::BeginFrame/RenderScene 3x
- `BridgeSet::Render` `0x00665f20` -> calls 0x004107d0
- `TGIconManager::Draw` `0x0072a690` (proven: `swig_TGIconManager_Draw` 0x005d6240 calls it) —
  the 2D/HUD overlay pass. Calls `FUN_00728420` = UI draw root, which dispatches
  **TG UI vtable slot +0xFC = Render(NiRender*)** on children at this+0x8c and this+0x5c.
- `UtopiaModule::RenderDefaultCamera` `0x004433e0`; guard `DAT_00995a48` = render-suppress bail.
  Called from `FUN_0043b4f0` (a virtual — only xref is vtable `0x00889b8c`).

## Per-frame chain
```
FUN_0043b4f0 (virtual, vtable 0x00889b8c)
 -> UtopiaModule::RenderDefaultCamera 0x004433e0     [bail if DAT_00995a48]
      camera = *(UtopiaModule+0x28)
      renderer->vt[+0x60] SetBackgroundColor(&DAT_009a2800)   0x007c15d0
      NiCamera::BeginFrame   0x007e7f70 -> vt[+0x48] 0x007c1490
      [if DAT_00995a3c>0] FUN_006af140                        (Bink/movie overlay)
      NiCamera::RenderScene  0x007e7fa0
      TGIconManager::Draw    0x0072a690 -> FUN_00728420 -> UI vt[+0xFC]
      NiCamera::DisplayFrame 0x007e81b0 -> vt[+0x44] 0x007c1480
```

## Gotchas
- `list_imports` is useless for the renderer: one DX import total. Find the backend via the
  0x007b7000-0x007d8000 address block, not via IAT xrefs.
- `get_xrefs_from(<vtable VA>)` returns only the FIRST slot. To read a vtable, dump it from the
  PE (`/Users/mward/Downloads/Bridge Commander/stbc.exe`, base 0x400000, walk .rdata until the
  pointer leaves .text).
- NI properties and geometry classes are interleaved by ALPHABETICAL link order in
  0x007e8000-0x00812000 — you cannot slice that region by address, only by class.
