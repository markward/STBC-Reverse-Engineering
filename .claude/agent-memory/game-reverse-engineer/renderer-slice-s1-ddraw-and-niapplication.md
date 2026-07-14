# Renderer slice S1 — DirectDraw7 device layer + NiApplication (2026-07-14)

Ghidra pass over `0x007b7000-0x007bfcf0` and `0x007c8000-0x007cb000`. 62/114 functions named.
Full report: was written to scratchpad `renderer-S1.md` (session-local).

## The big correction

The two ranges are **different subsystems**:

- **`0x007b7000-0x007bfcf0` is NOT DirectX.** It is NetImmerse's **`NiApplication` sample-app
  framework** (app singleton, `NiCommandLine`, Win32 window + status bar, keyboard input, an FPS/
  statistics overlay, and the "pick a DirectDraw driver" fallback dialog). `UtopiaApp` derives from it.
- **`0x007c8eb0-0x007cafd0` is the DirectDraw7 half** — device enumeration, the framebuffer/surface-set
  class, a local `NiTList` instantiation, and the global `NiPixelFormat` registry.
- `IDirect3D7` / `IDirect3DDevice7` calls are **not** in this range — they are in `0x007bfcf0-0x007c7fff`.

## `DAT_009a09d0` is the NiApplication singleton, not a "Clock object"

`CLAUDE.md` § Key Globals labels it "Clock object ptr (+0x90=gameTime, +0x54=frameTime)". The address
is right, the label is misleading: `NiApplication_ctor` (0x007b7180) ends with `DAT_009a09d0 = this`.
Verified fields: `+0x54` curTime, `+0x58` lastTime (init `-1.0f`), `+0x5c` frameDelta, `+0x60`
accumTime, `+0x64` frameCount, `+0x74` min frame interval (`0.01f`), `+0x78` accumTime-at-last-render.
`DAT_009a09dc` = the `NiCommandLine` object.

## Key addresses

| Addr | Name |
|---|---|
| 0x007c8eb0 | `DDrawDevice_GetDeviceList` — DDRAW.DLL/`DirectDrawEnumerateExA`, falls back to IAT `DirectDrawEnumerateA`. Builds `NiTList` at `DAT_009a1294`; defaults → `DAT_009a1298/129c/12a0` |
| 0x007c9020 | `DDrawDevice_SetDisplayMode` — coop flags 0x408 windowed / 0x413 fullscreen / 0x693 multimon |
| 0x007c9e50 | `NiD3DFrameBuffer_Create` (alloc 200) |
| 0x007ca1d0 | `NiD3DFrameBuffer_SetupSurfaces` — mode 0=windowed 1=fullscreen 2=offscreen |
| 0x007cad30 | `NiD3DFrameBuffer_SwapBuffers` — Flip in fullscreen, Blt+ClientToScreen in windowed |
| 0x007cafd0 | `NiPixelFormat_GetOrRegisterFormatID` — registry `DAT_009a1434/1438/143c/1440/1444`, **1-based IDs** |
| 0x007b7180 | `NiApplication_ctor` (vtable `PTR_FUN_008988d4`) |
| 0x007b8840 | `NiApplication_RenderFrame` — 0.01s frame limiter, then NiCamera BeginFrame/RenderScene/DisplayFrame |
| 0x007ba2e0 | `GfxSetupDlg_Show` — `DialogBoxIndirectParamA`, DlgProc `LAB_007b9b20` |

## `NiD3DFrameBuffer` (0xC8 bytes), ctor 0x007c9ce0

`+0x00` DDrawDevice*, `+0x04` flags (**bit 0x20 = Z came with the flip chain, don't delete**),
`+0x08` mode, `+0x0c/+0x10` NiRefObject wrappers for front/back, `+0x14` front surface,
`+0x18` back buffer, `+0x1c` Z buffer, `+0x20` embedded `NiPixelFormat` (0x24 B), `+0x44` format ID,
`+0x48` height, `+0x4c` width, `+0x54` clipper, `+0x58` HWND, `+0x60` DDBLTFX (100 B).

`DDrawDevice` wrapper (built in the 0x007c0000-0x007c7fff block): `+0x08` bFullscreen,
**`+0x0c` = `IDirectDraw7*`**, `+0x190` device desc, `+0x194` bpp, `+0x198` bDisplayModeSet,
`+0x19c` saved HWND, **`+0x1a0` refcount**.

## Dead ends worth remembering

- `LAB_007c8c70` / `LAB_007c8d90` (the two DD enum callbacks) and `LAB_007b9b20` (the setup DlgProc)
  have **no Ghidra function** — reached only via callback/data pointers. GhidraMCP 1.4 cannot create
  functions. Raw-disassemble with capstone if their bodies are ever needed.
- The recon claim that `0x007c9df0` is the "DirectDraw object create, wrapper with COM iface at +0xc,
  refcount at +0x1a0" is **wrong** — 0x007c9df0 is a 14-line 2-way dispatcher into `FUN_007c7f60` /
  `FUN_007c7f80` with no allocation. The wrapper it describes is real but is constructed elsewhere.
