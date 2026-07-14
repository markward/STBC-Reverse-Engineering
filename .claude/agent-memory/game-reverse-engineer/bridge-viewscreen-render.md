# Bridge / Set rendering + the Viewscreen (2026-07-14 Ghidra pass)

**Headline: the viewscreen is NOT render-to-texture.** It is a **second full scene render of the
space set, through a throwaway cloned NiCamera, into a screen-space sub-rectangle of the back
buffer**, drawn BEFORE the bridge geometry. No NiRenderedTexture / NiRenderedCubeMap anywhere —
`list_strings` for `NiRendered*` returns **zero hits**.

---

## 1. SetManager is a STATIC GLOBAL OBJECT at `0x0097E9C0`

This reconciles what look like two different data sources. `MakeRenderedSet` uses `this+0x4/+0x8/+0xC`;
`CalcIsRendered` uses `DAT_0097e9c4/c8/cc`. Same memory.

| Addr | Field |
|---|---|
| `0x0097E9C0` | SetManager singleton base (`this`) |
| `0x0097E9C4` | `m_pRenderedSet` (THE one rendered set) |
| `0x0097E9C8` | `m_apSets[]` (sorted by name; binary-searched) |
| `0x0097E9CC` | `m_iSetCount` |

| Addr | Name | Note |
|---|---|---|
| `0x004182F0` | `SetManager::MakeRenderedSet(const char* szName)` | sets `+0x4`; also calls Python `Camera.PlayerCameraAsViewscreen` when entering `"bridge"`, `Camera.PlayerCameraAsSpace` when leaving |
| `0x00418660` | `SetManager::Render()` | one line: `m_pRenderedSet->vtable[+0x68]()` |
| `0x00408930` | `SetManager::DeleteAllSets()` | zeroes `DAT_0097e9c4` |

## 2. SetClass — the per-set render/update surface

Vtable base **`0x00888A7C`**. BridgeSet vtable base **`0x00894830`** (ctor `BridgeSet_Create` 0x00665CC0).

| Vtbl off | SetClass | BridgeSet | Meaning |
|---|---|---|---|
| `+0x60` | `0x0040FFB0` | inherited (`0x00894890`) | `Update(float t)` |
| `+0x64` | `0x004107D0` | inherited | **`RenderWithCamera(NiCamera*, char bLockSurface, char bPresent, char bDrawOverlay)`** |
| `+0x68` | `0x00410730` | **`0x00665F20`** | `Render()` — **BridgeSet OVERRIDES** |

SetClass instance fields (all confirmed):
- `+0x48` camera array, `+0x4C` camera count
- `+0x90`/`+0x94` update-interval / last-update-time (per-set update throttle), `+0xF1` update-enable
- `+0x104`, `+0x108` floats (used by the split-Z gap sweep)
- `+0x10C` byte — per-set enable for split-Z
- **`+0x10D` = `bIsRendered`** (written by `CalcIsRendered`)
- `+0x110`/`+0x114`/`+0x118…` the 3D sound-emitter slot table

Helpers: `0x00412FD0` = `SetClass::GetActiveCamera()` (scans `+0x48` for `+0xE1`);
`0x004128B0` = `AddCamera`; `0x00412EC0` = `SetActiveCamera`; `0x00413CB0` = `UpdateSounds`.

## 3. `SetClass::CalcIsRendered` (`0x00416230`) — the viewscreen's whole trick

```c
if (DAT_0097e9c4 == this) { this->bIsRendered = 1; return; }        // I am the rendered set
// else binary-search m_apSets for "bridge"
if (bridgeSet && DAT_0097e9c4 == bridgeSet && bridgeSet->+0x13C /*viewscreen*/) {
    cam = ViewScreenObject::GetActiveCamera(bridgeSet->viewscreen);  // 0x00678990
    if (cam && cam->+0x20 /*containing set*/ == this) { this->bIsRendered = 1; return; }
}
this->bIsRendered = 0;
```
**A set is "rendered" if it is the current set OR the bridge is current and the viewscreen's camera
lives in it.** That is how the space set stays alive behind the bridge.

## 4. ViewScreenObject — class ID `CT_VIEWSCREEN`, string @ `0x00911FD8`

Ancestors (from SWIG header): `ObjectClass -> BaseObjectClass -> TGEventHandlerObject ->
TGTemplatedAttrObject -> TGAttrObject -> TGObject`. Also `CT_VIEWSCREEN_CAMERA` @ `0x00911CA8`.

| Off | Field |
|---|---|
| `+0x68` | `CameraObjectClass* m_pRemoteCam` |
| `+0x6C` | `bool m_bRenderingRemoteCam` |
| `+0x70` | `char* m_szModelName` (set by `SetModel`, `0x00678850`) |
| `+0x104..+0x118` | viewscreen model bounding box: center (3f) + half-extents (3f) |
| `+0x11C..+0x128` | screen-rect clip overflow L/R/T/B |
| `+0x12C`/`+0x130` | unclipped rect width / height |
| `+0x134..+0x140` | **clipped screen rect** (minX, maxX, maxY, minY), normalized 0..1 |

> CAVEAT: `FUN_00678900` returns `*(this+0x18)`, and the `+0x104..+0x140` block may live on THAT
> object rather than on ViewScreenObject itself. Ghidra loses `this` (ECX) across these __thiscall
> calls. **Field semantics are certain; the owning object is an open question.**

| Addr | Name |
|---|---|
| `0x00678990` | `GetActiveCamera()` — `m_bRenderingRemoteCam ? m_pRemoteCam : GetPlayerCamera()` (`0x004069D0`) |
| `0x006789B0` | `ToggleRemoteCam(bool)` — just writes `+0x6C` |
| `0x00678850` | `SetModel(const char*)` |
| `0x00678900` | returns `*(this+0x18)` |
| **`0x00678A80`** | **`RenderViewscreen(CameraObjectClass* pBridgeCam)`** — the money function |
| `0x00678C30` | `BuildViewscreenCamera()` — allocs a temp NiCamera |
| `0x006771A0` | `ComputeScreenRect()` — projects the 8 box corners, min/max, clip-reject |
| `0x00677540` | `BuildShearedFrustum()` — offset sub-frustum + viewport |
| `0x00677680` | project world point -> screen X/Y |

## 5. The actual frame path

`UtopiaModule::RenderFrame` **`0x0043B4F0`** (UtopiaModule vtable slot @ `0x00889B8C`):
```c
if (DAT_0097e9c4 == 0 || DAT_00995a3c > 0) {   // no rendered set, or a Bink movie is playing
    DAT_0099d240 = this->+0x28;                 // module's fallback NiCamera
    UtopiaModule::RenderDefaultCamera();        // 0x004433E0
} else {
    SetManager::Render();                       // 0x00418660 -> renderedSet->vtable[+0x68]()
}
```

`BridgeSet::Render` **`0x00665F20`**:
```c
cam = this->GetActiveCamera();                     // the "maincamera" ZoomCameraObjectClass
if (!cam) return;
bVS = (this->+0x13C != 0) && ViewScreenObject::RenderViewscreen(this->+0x13C, cam);  // SPACE PASS
saved = cam->+0xE4;
if (bVS) cam->+0xE4 = 4;
SetClass::RenderWithCamera(this, cam->+0xE8 /*NiCamera*/, 0, 1, 1);                  // BRIDGE PASS
cam->+0xE4 = saved;
```

`ViewScreenObject::RenderViewscreen` **`0x00678A80`**:
1. `pTmpCam = BuildViewscreenCamera(pBridgeCam)` (`0x00678C30`) — `NiAlloc(0x224)` + `NiCamera_ctor`.
   Clones the **space** camera's rotation (`+0x30`), translation (`+0x54..+0x5C`) and frustum
   (`+0x144..+0x158`), but takes the **bridge** NiCamera's renderer (`+0x188`). Returns NULL (=> no
   viewscreen pass) if the viewscreen is off or the model's screen rect is fully off-screen.
2. `PushViewport` (`0x005140E0`) — saves `DAT_0099d240` into `+0x14`, installs `pTmpCam` as the
   global active NiCamera, installs the screen rect, scales `_DAT_0099D248/_DAT_0099D24C`.
3. `BuildShearedFrustum` (`0x00677540`) — rewrites `pTmpCam`'s frustum `+0x144..+0x158` and viewport
   `+0x15C..+0x168` so the space view is correctly perspective-projected into the viewscreen's
   sub-rect. **Aspect comes from the physical viewscreen model's half-extents** (`+0x110 / +0x118`).
4. `spaceCam->+0x20 /*its set*/ ->vtable[+0x64](pTmpCam, 1, 0, 0)` — **the space set renders itself
   into the sub-rect.** `bDrawOverlay=0`, `bPresent=0`.
5. renderer `+0x98/+0xAC` … `DAT_00987CAC->+0xFC` … `+0xB0/+0x9C` — flush/blit.
6. `PopViewport` (`0x00514260`) — restores `DAT_0099d240` and the screen scale.

`DAT_0099D240` = **the global active NiCamera** (refcounted). `_DAT_0099D248`/`_DAT_0099D24C` =
global screen scale factors.

## 6. `SetClass::RenderWithCamera` (`0x004107D0`) — the core, ~7.4 KB

`__thiscall(SetClass* this, NiCamera* pCam, char bLockSurface, char bPresent, char bDrawOverlay)`

- **First statement: `if (DAT_00995a48 != 0) return;`** — ~~a global "rendering suppressed" flag,
  directly relevant to the headless server~~ **WRONG — CORRECTED 2026-07-14.** `DAT_00995A48` is
  `TGMovieManager+0x48` = **the live Bink `HBINK` handle of a fullscreen movie**. The TGMovieManager
  singleton is the static global at `0x00995A00`; `+0x48` is written only by `0x006AFEF0` (BinkOpen)
  and `0x006B0360` (BinkClose). The bail means "a cutscene owns the framebuffer", NOT a headless
  switch. `DAT_00995A3C` = `TGMovieManager+0x3C` = the overlay-movie list. See
  [tg-ui-2d-draw-path.md](tg-ui-2d-draw-path.md). This closes OQ#3 in §11.
- **Two-pass split-Z render.** Builds per-object depth intervals into `DAT_0097E99C`, `qsort`s them
  (cmp `LAB_00410780`, width 8), sweeps for an empty depth gap, and if found sets a split flag and
  runs **two** `FUN_007E7F70` (BeginFrame) passes with different near/far. Gated globally by
  **`DAT_008D8B30`** and per-set by `this+0x10C`.
  Near is always `far / _DAT_00978568`, clamped to `[_DAT_00888860, _DAT_00978564]`.
  Non-split far is clamped to `10000.0f` when it exceeds `_DAT_00888B50`.
- Culling: `FUN_008124F0` against the camera's plane array (`pCam[0x64]`); result `2` = reject.
- **No alpha/transparency sort pass** in this function (negative result).
- `bLockSurface == 1` (note: compared against **1**, not nonzero) runs a DDraw7 surface Lock/Unlock
  retry loop (`0x8876xxxx` HRESULTs, `0x7C`-byte DDSURFACEDESC2).
- `bDrawOverlay` gates the 2D pass: `FUN_0072A690` -> `FUN_00728420` -> children `vtable[+0xFC]`.
- `bPresent` gates the final `FUN_007E81B0`.

So the two passes differ exactly as you'd want:
| Pass | Call | Lock | Present | Overlay |
|---|---|---|---|---|
| Viewscreen (space set) | `vtable[+0x64](pTmpCam, 1, 0, 0)` | yes | no | **no** |
| Bridge (bridge set) | `FUN_004107D0(pBridgeNiCam, 0, 1, 1)` | no | **yes** | **yes** |

## 7. `SetSplitLargeZRenders` is a CLASS STATIC — shipped quirk

`swig_SetClass_SetSplitLargeZRenders` (`0x005F0BC0`) takes a `pSet` but **writes the global
`DAT_008D8B30`** (`0x005F0BEB`). Setting it on any one set changes split-Z for **every** set.
Ghidra confirms the getter reads the same global.

## 8. LCARS = 3D material color, not a 2D overlay

`BridgeObjectClass_TurnLCARsOn` (`0x00663620`) / `TurnLCARsOff` (`0x006635E0`) /
`FlickerLCARs` (`0x00663580`). `TurnLCARsOn` writes an RGB triple
(`DAT_009A2820/24/28`) into `obj->+0xA0 ->+0x40/+0x44/+0x48` and sets bit 0 of the byte at `+0x14`
— an NiProperty (material/vertex-color) node with a dirty bit. The LCARS panels are ordinary bridge
geometry. The clickable UI is a separate TGWindow tree drawn in the `bDrawOverlay` pass.

LCARS **icon art is resolution-indexed**: `FUN_004624A0()` returns an index into the string table at
`PTR_s_Icons_LCARS_640_008DB07C` (640/800/1024…), consumed in `UtopiaModule::Initialize`
(`0x0043B2F0`).

## 9. Space keeps simulating; its 3D SOUND does not

`SetClass::UpdateSounds` (`0x00413CB0`) starts with:
```c
if (DAT_0097e9c4 != this) { /* flush all sound handles in +0x110 */ return; }
```
It keys on the **SetManager's** rendered set, **not** on `bIsRendered`. So while the bridge is up,
the space set — even though it is being rendered into the viewscreen — has all its positional sound
emitters torn down. Emitter budget is **4** (nearest-first, class-`0x8008` objects, sorted by
distance from the active camera).

`SetClass::Update` (`0x0040FFB0`) calls `CalcIsRendered` at the top and throttles on `+0x90`/`+0x94`,
so non-current sets still tick.

## 10. "maincamera" is a ZoomCameraObjectClass, created in PYTHON

String `"maincamera"` @ `0x00957138`. Nothing in C++ creates it. `Bridge/GalaxyBridge.py:59`:
```python
pCamera = App.ZoomCameraObjectClass_Create(lPos[0], lPos[1], lPos[2], 1.570796, -0.000665, -0.087559, 0.996159, "maincamera")
pCamera.SetMinZoom(0.64); pCamera.SetMaxZoom(1.0); pCamera.SetZoomTime(0.375)
pBridgeSet.AddCameraToSet(pCamera, "maincamera")
pCamera.PushCameraMode(pCamera.GetNamedCameraMode("GalaxyBridgeCaptain"))
```
`LoadBridge.py`'s header comment is the authoritative naming contract:
`"bridge"` = the set (SetManager namespace) AND the bridge model (BridgeSet namespace);
`"viewscreen"` = the ViewScreenObject; `"maincamera"` = the captain's-view camera.

**Graphics detail on the bridge is a Python-side env-map path swap**
(`GalaxyBridge.py:32-38`): `App.g_kImageManager.GetImageDetail()` -> `["Low/","Medium/","High/"]` ->
`pcEnvPath` passed to `g_kModelManager.LoadModel`. There is no C++ detail gate on the bridge render.

## 11. OPEN QUESTIONS (do not invent answers)

1. **`CameraObjectClass+0xE4` — who reads it?** `BridgeSet::Render` saves it, sets it to `4` iff the
   viewscreen pass ran, and restores it. **`FUN_004107D0` provably never reads `+0xE4`** (grep of the
   full decompile: zero hits, and there is no switch in the function). No reader found anywhere in
   `reference/decompiled/` — but per the standing corpus-hole lesson, "no caller found" proves
   nothing. *Speculative* (LOW confidence, flagged as such): the reader is reached from inside the
   bridge pass and lets the viewscreen's own screen polygon skip drawing so the already-rendered
   space pixels show through. Unverified.
2. Whether the `+0x104..+0x140` box/rect block lives on `ViewScreenObject` or on the object at
   `ViewScreenObject+0x18` (see §4 caveat).
3. `DAT_00995A48` (render-suppress) — who sets it? Not chased.

## 12. Technique notes

- **`get_xrefs_from` on a vtable slot address resolves the override.** SetClass vtable base 0x00888A7C
  + 0x68 = 0x00888AE4 -> `FUN_00410730`; BridgeSet 0x00894830 + 0x68 = 0x00894898 -> `FUN_00665F20`.
  Two calls, and the override was found. Ghidra has NOT defined these vtables as data.
- **SWIG wrappers are still the fastest name oracle** — `swig_SetClass_CalcIsRendered` etc. gave the
  whole set/render API in one `search_functions_by_name("Render")`.
- Decompiles > ~60 KB blow the MCP token cap. `decompile_function_by_address` writes them to a
  tool-results JSON file; hand that path to a subagent with explicit questions rather than trying to
  read it inline.
