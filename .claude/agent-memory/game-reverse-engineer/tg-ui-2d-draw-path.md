# TG UI / 2D-HUD draw layer (slice S7, 2026-07-14 Ghidra pass)

Range 0x00720000-0x0073A000. 131/475 Ghidra-defined funcs now named; +69 identified but
**undefined in Ghidra** (vtable-only reachable — GhidraMCP 1.4 cannot create them).

## HEADLINE CORRECTION: DAT_00995A48 is NOT a headless/render-suppress flag

It is **`TGMovieManager+0x48` = the live Bink `HBINK` handle of a FULLSCREEN movie**.
- `TGMovieManager` is a **static global object at 0x00995A00** (every caller does `MOV ECX,0x995A00`).
  That is why a raw `.text` scan finds **zero absolute writes** to 0x00995A48 — writes go through `this`.
- Written ONLY by `0x006AFEF0` (`BinkOpen` -> `this+0x48`) and `0x006B0360` (`BinkClose`; `= 0`).
- `DAT_00995A3C` = `TGMovieManager+0x3C` = active overlay/in-world movie list (zeroed by 0x006AFDD0).
- `UtopiaModule::RenderDefaultCamera` (0x004433E0) and `SetClass::RenderWithCamera` (0x004107D0) bail
  on it because **a cutscene owns the framebuffer** — not because of any dedicated-server switch.
- **This closes OQ#3 of [bridge-viewscreen-render.md](bridge-viewscreen-render.md).** That file's
  §6 call it "a global 'rendering suppressed' flag ... directly relevant to the headless server" —
  WRONG, fix it.

## SetClass::RenderWithCamera's "3x BeginFrame/RenderScene" — solved

TWO parallel implementations of the SAME split-Z logic; each has 3 call sites, **at most 2 execute**:
- (A) `TGRenderManager` path: 3x `FUN_004E0C50` — 0x00411ACA non-split / 0x00411B72 split-FAR /
  0x00411C53 split-NEAR; flush `0x004E0C30`.
- (B) direct-NiCamera path: BeginFrame 0x00411E1F/0x004120D3, RenderScene 0x00411E55 (non-split) /
  0x00411F66 (FAR) / 0x0041212D (NEAR).

**`FUN_004E0C50` = `TGRenderManager::RenderSceneWithOwnAccumulator(NiCamera*, bool bClearColor)`**.
`this` is ALWAYS the singleton **`DAT_0097E91C`** (Ghidra collapsed the 2 object ptrs).
It swaps `NiRender+0x08` (the `NiAccumulator*`) for `TGRenderManager+0x50` — a custom sorter —
renders, restores. Not a PiP / viewscreen.
`NiCamera::BeginFrame`'s int arg is a **clear mask**: 4 = Z only, 5 = Z + colour.
`0x007DC5C0` = `NiCamera::SetViewFrustum` (called before every RenderScene).

## THE 2D/HUD DRAW PATH

```
TGIconManager::Draw          0x0072A690   (proven by swig_TGIconManager_Draw)
  pCam = this+0x50 ; pR = pCam+0x188 (NiRender*)
  pR->vt[0x98](pCam)   BeginUsingCamera        NiD3DRender 0x007C1330
  pR->vt[0xAC](1)      SetScreenSpaceMode(1)   0x007C1BF0  (W/V = identity, PROJ = ortho @ render+0x23C)
  TGRootPane::Render(g_kRootPane @ 0x0099D040, pR)     0x00728420
  pR->vt[0xB0]()       EndScreenSpaceMode      0x007C1C70
  pR->vt[0x9C]()       EndUsingCamera          0x007C13A0

TGRootPane::Render 0x00728420  (this is HARD-CODED to the global 0x0099D040)
  TGPane::Render(this)                    -> 0x0072E0A0
  this+0x8C ->vt[0xFC]   = the FPS TGParagraph  (ShowFPS 0x00727940, NiAlloc 0x94)
  this+0x5C ->vt[0xFC]   = the MOUSE CURSOR TGIcon (SetMouseCursor 0x00727B30, NiAlloc 0x50) -- topmost

TGPane::Render 0x0072E0A0  (vt +0xFC)
  bail if !IsCompletelyVisible() (vt+0xAC) or flags(+0x28) & 0x80 (UseParentBatch)
  TGUIObject::Render(this) -> 0x00730A90
  walk children TAIL(+0x38) -> HEAD via node->prev(+0x8): child #0 drawn LAST = on top

TGUIObject::Render 0x00730A90  (vt +0xFC) -- THE LEAF, where UI becomes triangles
  for slot in this+0x2C list:   slot = {+0 next, +8 NiTriShape*, +0x10 short quadCount, +0x14 short firstIndex}
      pR+0x0C = pShape->vt[0x74]()      // refcounted property/effect-state swap
      pR->vt[0xB4]( pShape+0xD0 /*NiTriShapeData*/, pShape->vt[0x34]() /*world xform*/ )
  NiD3DRender vt[0xB4] = 0x007C1CA0 -> FUN_007C40D0(4=D3DPT_TRIANGLELIST,...) = DrawIndexedPrimitive
```

**Batching**: `SetBatchChildPolys` (vt+0xD8) / `SetUseParentBatch` (vt+0xD0) let many UI objects share
ONE NiTriShape; each owns `[firstIndex, +quadCount)`. A child with flag 0x80 is SKIPPED by
TGPane::Render because its quads already live in the parent's shape.
`FUN_00748950` (`TGUIPolySlot_Release`) frees/compacts a slot.

Sizes: TGPane 0x4C, TGIcon 0x50, TGParagraph 0x94.
TGPane children: +0x34 head, +0x38 tail. TGList node = {data, next, prev}.
Flags at TGUIObject+0x28: bit 0x08 = visible, bit 0x80 = UseParentBatch, bit 0x400 = **cached**
IsCompletelyVisible (recomputed by vt+0xEC 0x00730A50; the getter 0x00730910 is `(flags>>10)&1`).

## FONTS = ICON GROUPS (there is no glyph rasteriser)

`TGFontGroup` **derives from `TGIconGroup`** (SWIG ancestor comment on `swig_TGFontGroup_MapChar`).
A font is a texture atlas + sub-rect table. `TGFontGroup::MapChar` (0x00744540) = hash-map char->index.
`TGParagraph` (a TGPane): `+0x4C` TGFontGroup*, `+0x64` charCount, `+0x68` cursor,
**`+0x7C` = array of ONE POLY SLOT PER CHARACTER**. Glyph quads are written directly into the
paragraph's batched NiTriShape — glyphs are NOT child panes. One DrawIndexedPrimitive per paragraph.
`TGParagraph::Layout` (0x007321A0) is the glyph builder — **undefined in Ghidra**, worth defining.

## Vtable slot map (all SWIG-proven unless noted)

TGUIObject vtable **0x00897D5C** (64 slots, ends +0xFC). TGPane **0x00897C14** (82, ends +0x144).
TGIcon 0x00897530 (64, adds no virtuals). TGFrame 0x00896C10. TGRootPane 0x00897A8C.
TGParagraph 0x00896E60 (94). TGPrompt 0x008973B8. TGConsole 0x00897270. TGWindow 0x00892AA4 (83).
TGFrameWindow 0x00896D14. TGDialogWindow 0x00896FD8. TGStringDialog 0x00897124.
TGButtonBase 0x00897630 (90). TGButton 0x00897798. TGTextButton 0x0089790C (96).

TGUIObject: +0x0C Print, +0x54 SetParent, +0x58 SetPosition, +0x5C Move, +0x60 Resize,
+0x64 GetFocusLeaf, +0x68..+0x7C focus notifications, +0x80 FocusHeight, +0x84 GetDesiredSize,
+0x88/+0x8C MouseEntered/Exited, +0x90 IsCompletelyEnabled, +0x94..+0xE4 the flag setters,
+0xAC **IsCompletelyVisible**, +0xD0 SetUseParentBatch, +0xD8 SetBatchChildPolys, +0xE8 Layout,
+0xEC UpdateCompletelyVisible, +0xF0 PurgeRenderData, +0xF4/+0xF8 unresolved, **+0xFC Render**.
TGPane adds +0x100 AddChild ... +0x144 MoveFocus (see the S7 report for the full 18-slot list).
TGWindow/TGParagraph/TGButtonBase/TGPrompt all start their own slots at **+0x148**.

## TECHNIQUE THAT WORKED (reuse this)

1. Mine `swig_<Class>_<Method>` bodies in `reference/decompiled/` for (a) the single `FUN_` they call
   and (b) `(**(code **)(*x + 0xNN))` vtable slots. **Watch for DECIMAL offsets** — Ghidra prints
   `+ 100)` for slot 0x64; a hex-only regex silently misses GetFocusLeaf / SetAlwaysHandleEvents /
   MoveToFront.
2. Dump vtables from the PE, find starts by scanning `.text` for immediates that point at a run of
   >=10 function pointers. Resolve the class with the **slot-9 (+0x24) GetClassName oracle**
   (`mov eax, <str>; ret`).
3. Cross the two: slot -> name (from SWIG) x slot -> address (from the vtable) = free HIGH-confidence
   names for the whole class family.
4. **Bulk-rename via curl, not MCP**: `curl -X POST http://localhost:8080/rename_function_by_address
   --data "function_address=0x...&new_name=..."`. Data: `renameData` (camelCase!).
   Comments: `set_decompiler_comment` + **`--data-urlencode`** (plain `--data` fails).
   `"Failed to rename function"` from that endpoint means **Ghidra has no function at that address**,
   not a bad name.

## GOTCHA: 0x00720000-0x007256xx is NOT the UI layer

It is the **DirectInput / TG input device layer** + string hashing (`FUN_007202E0` =
`TG_HashString32`, 4 tables at 0x0095C888/988/A88/B88; `FUN_00721D50` = DirectInput axis/POV
capability probe). ~150 functions. The address-range slice split put it here by accident.
