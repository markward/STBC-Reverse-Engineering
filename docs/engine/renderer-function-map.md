> [docs](../README.md) / [engine](README.md) / renderer-function-map.md

---
title: STBC Renderer Function Map
type: reference
audience: re-engineer, openbc-implementer
validated: 2026-07-14
methodology: FUNCTION_DOC_WORKFLOW_V5
binary:
  name: stbc.exe
  size: 6394712
  base: 0x00400000
status: partial
evidence:
  - claim: "0x007b7000-0x007bfcf0 is NetImmerse's NiApplication sample-app framework, not the DX7 device layer"
    address: 0x007b7180
    function: NiApplication_ctor
    confidence: high
    note: "Ctor writes vtable PTR_FUN_008988d4 and stores this into DAT_009a09d0. Timing fields at +0x54/+0x58/+0x5c/+0x60 are advanced by NiApplication_UpdateFrameTime 0x007b7b90. NOTE: the object published at DAT_009a09d0 is the UtopiaApp singleton, which DERIVES from NiApplication — the base ctor publishes `this`, which is why S1 saw only the base. See the separate UtopiaApp evidence row and section 2.1."
  - claim: "NiD3DRender vtable at 0x00898984 has exactly 55 slots (0x00-0xD8); NiRender abstract vtable at 0x00898e50 mirrors it"
    address: 0x00898984
    function: NiD3DRender_ctor (0x007bfe40)
    confidence: high
    note: "Slot 55 (+0xDC) is the start of the next class's vtable (0x00898a60). __purecall = 0x00859a0b marks the renderer-specific slots."
  - claim: "34 of 55 NiRender vtable slots are identified to Medium confidence or better"
    address: 0x00898984
    function: NiD3DRender_ctor (0x007bfe40)
    confidence: medium
    note: "The remaining 21 are NiObject boilerplate (slots 1-8, 11) plus texture-manager and render-state-manager dependent getters/setters whose semantics need those two classes named first."
  - claim: "NiRender vt+0xA4 is SetCameraData (6 args); vt+0x98 is NOT SetCameraData"
    address: 0x007c16f0
    function: NiD3DRender_SetCameraData
    confidence: high
    note: "Independently derived by two slices. S2: body builds the view matrix at this+0x13C then SetTransform(D3DTRANSFORMSTATE_VIEW=2) and the projection at this+0x17C then SetTransform(PROJECTION=3). S4: NiCamera_RenderScene 0x007e7fa0 pushes exactly six pointers (+0x15C, +0x144, +0x138, +0x12C, +0x120, +0x114) before the vt+0xA4 call. Corrects the recon claim that vt+0x98 was SetCameraData."
  - claim: "NiAVObject::Cull 0x007dcb80 performs hierarchical frustum culling with a 128-bit plane-activity mask stored on the CAMERA at NiCamera+0x208"
    address: 0x007dcb80
    function: NiAVObject_Cull
    confidence: high
    note: "Reads cam+0x1A4 (plane count = 6), cam+0x190 (plane ptr array), cam+0x208 (uint[4] mask). Calls NiBound::WhichSide 0x008124f0 per plane; result 2 = outside (subtree rejected), 1 = fully inside (plane masked off for the whole subtree, restored on the way out)."
  - claim: "NiTriShape::Draw 0x007f2280 -> NiRender::AccumulateObject 0x007e2eb0 is the ONLY cull-to-sort edge in the engine"
    address: 0x007f2280
    function: NiTriShape_Draw
    confidence: high
    note: "NiGeometry and NiTriBasedGeom do NOT override slot 31 (both retain the 0x004341e0 no-op). Only NiTriShape (vtable 0x00899374, +0x7C) overrides it. Therefore all accumulator traffic in the game originates at this one address."
  - claim: "NiRender::AccumulateObject 0x007e2eb0 returns true if the object was queued for sorted draw, false if the caller must draw immediately"
    address: 0x007e2eb0
    function: NiRender_AccumulateObject
    confidence: high
    note: "Body: if (this->m_spAccumulator /*+0x08*/ && accumulator->vt[+0x38](pkGeom)) return true; return false. Slot +0x38 is RegisterObject, pure-virtual in NiAccumulator (0x00859a0b)."
  - claim: "The per-frame terminal draw is FUN_007c40d0, which calls IDirect3DDevice7::DrawIndexedPrimitiveVB (device vtbl+0x80)"
    address: 0x007c40d0
    function: FUN_007c40d0
    confidence: high
    note: "Also calls DrawPrimitiveVB (vtbl+0x7C) when the index pointer is NULL. Wrapped in a do/while driven by NiD3DTexturePipelineManager_SetupNextPass 0x007ce040 (multipass)."
  - claim: "Vertex buffers are cached per-geometry in an NiTPointerMap at NiD3DRender+0xCC, keyed by the 16-bit id at NiGeometryData+0x30, and invalidated by a revision stamp at NiGeometryData+0x32"
    address: 0x007c3ed0
    function: NiD3DRender_GetVertexBufferForGeometry
    confidence: high
    note: "37-bucket hash (m_uiHashSize = 0x25 at +0xD4, m_ppkHashTable = NiAlloc(0x94) at +0xD8). Value is a 12-byte chip {IDirect3DVertexBuffer7* pVB, u16 usStamp, u8 bOptimized}. Eviction path is vtable slot 54 (0x007c44c0)."
  - claim: "NiD3DGeometryGroupManager keeps a double-buffered dynamic vertex buffer per FVF"
    address: 0x007cb570
    function: NiD3DGeometryGroupManager_GetSharedVertexBuffer
    confidence: high
    note: "VBSet is 0x2C bytes: pVB[0]/pVB[1] at +0x00/+0x04, two D3DVERTEXBUFFERDESCs at +0x08/+0x18, ucCurrent at +0x28. Returns pVB[ucCurrent] then flips ucCurrent. Grow-only."
  - claim: "DAT_00995a48 is TGMovieManager+0x48, a live Bink HBINK handle — NOT a headless/render-suppress flag"
    address: 0x006afef0
    function: TGMovieManager_OpenFullscreenMovie
    confidence: high
    note: "0x006afef0 decompiles to BinkSetSoundSystem(BinkOpenMiles, ...); this->+0x48 = BinkOpen(szFile, 0x80000). 0x006b0360 (BinkClose) writes this->+0x48 = 0. The singleton is a static global at 0x00995a00, which is why a .text scan for absolute writes to 0x00995a48 finds none. Corrects the hypothesis in bridge-viewscreen-render.md."
  - claim: "NiImage is never instantiated at runtime; NiD3DRender::Create installs the concrete D3D image factory into DAT_009a1694"
    address: 0x007c0a10
    function: NiD3DRender_Create (0x007c09c0)
    confidence: high
    note: "Writes DAT_009a1694 = 0x007c6490 (the concrete image ctor, sizeof 0x5C, vtable 0x00898a7c). NiFactory_NiImage 0x007e1630 and NiImage_CreateFromFile 0x007e0c50 both dispatch through DAT_009a1694. With no renderer, that hook is NULL and image creation silently returns nothing — a headless-server landmine."
  - claim: "BC has no glyph rasteriser — TGFontGroup derives from TGIconGroup and glyphs are texture-atlas sub-rects"
    address: 0x00744540
    function: TGFontGroup_MapChar
    confidence: high
    note: "Proven by the Ghidra SWIG pre-comment on swig_TGFontGroup_MapChar: 'class=TGFontGroup ... ancestors: TGIconGroup'. MapChar is a hash lookup char -> glyph index. TGParagraph::Layout writes each glyph's quad directly into the paragraph's own batched NiTriShape."
  - claim: "The whole BC UI is drawn from one global TGRootPane at 0x0099d040"
    address: 0x00728420
    function: TGRootPane_Render
    confidence: high
    note: "TGIconManager_Draw 0x0072a690 calls TGRootPane::Render with ECX hard-coded to 0x0099d040."
  - claim: "tools/merged/stbc_merged_symbols.csv still contains the wrong class-prefix mappings; re-applying it will re-break the Ghidra DB"
    address: null
    function: null
    confidence: high
    note: "Verified on disk 2026-07-14: row 4494 = `0x007d87a0,NiColorData_ctor`, row 4577 = `0x007e37c0,NiBezierMesh_ctor`, and exactly 34 rows carry a `_RegisterStreamables` suffix. All three are the errors S4 and S6 corrected in the live DB."
  - claim: "NiObject vtable slots 4/5/6/7 are LoadBinary / LinkObject / RegisterStreamables / SaveBinary"
    address: 0x007d8820
    function: NiObject_LoadBinary
    confidence: high
    note: "ADJUDICATED 2026-07-14 by an independent adversarial verification pass; overturns S4. Byte-level: slot 4 @0x007d8820 does `mov ecx,[esi+0x40]` then `push 4; call [eax+8]` — READS the stream. Slot 5 @0x007d8930 is literally `ret 4` (the empty LinkObject base). Slot 6 @0x007d8940 calls RegisterSaveObject 0x00817170 and returns bool. Slot 7 @0x007d8a40 does `mov ecx,[edi+0x44]` — WRITES. NiStream+0x40 = read stream, +0x44 = write stream. Re-confirmed on NiNode (vtable 0x00898f2c): slot 4 = 0x007e5630 reads [ebp+0x40], slot 7 = 0x007e5940 writes [ebx+0x44]."
  - claim: "The merged-symbols streaming-quartet rotation affects 85 names and is a rigid 3-way rotation over slots 4-6"
    address: null
    function: null
    confidence: high
    note: "Structural confirmation across 35 harvested vtables: the DB name at slot 4 was *_RegisterStreamables 27/27, slot 5 *_LoadBinary 20/20, slot 6 *_LinkObject 20/20, slot 7 *_SaveBinary 21/21 — zero exceptions. The importer wrote names in DECLARATION order (Register, Load, Link, Save) against a vtable in MEMORY order (Load, Link, Register, Save). Blast radius = 34 + 24 + 27 = 85 names. Slot 7 landed correct by accident."
  - claim: "The class-prefix mislabel concentrates on ABSTRACT base classes: a base class's .text block inherits the name of its first derived child"
    address: null
    function: null
    confidence: high
    note: "4 of 4 abstract bases tested were mislabeled (NiObject, NiAccumulator, NiLight, NiTriBasedGeomData). Concrete classes: 8 mislabeled / 28 testable = 28.6%, 95% CI +/-16.7% (n=28, wide). Population at risk = 315 Ni class-method names; 129 already proven wrong across 12 blocks."
  - claim: "DAT_009a09d0 is the UtopiaApp singleton (sizeof 0xBC), which derives from NiApplication"
    address: 0x005eb6b0
    function: swig_UtopiaApp_GetApp
    confidence: high
    note: "swig_UtopiaApp_GetApp does SWIG_NewPointerObj(DAT_009a09d0, <UtopiaApp swig type>). The NiApplication base ctor 0x007b7180 publishes `this` there, which is why S1 saw NiApplication and stopped. There is NO separate clock object — the app IS the clock. Corrects BOTH the CLAUDE.md 'Clock object ptr' label AND S1's 'NiApplication singleton' claim."
  - claim: "Ghidra auto-analysis does not follow .rdata vtable pointers, so hundreds of real function bodies have no Ghidra function object"
    address: null
    function: null
    confidence: high
    note: "Negative claim, established by four independent slices hitting it. Counted blocked renames: S5 54, S7 69, S3 4, S2 'most of the 55-slot vtable', S6 5 particle bodies. rename_function_by_address and decompile_function_by_address both fail; GhidraMCP 1.4 has no create_function endpoint."
companions:
  - docs/engine/netimmerse-vtables.md
  - docs/engine/rtti-class-catalog.md
  - docs/engine/nirtti-factory-catalog.md
  - docs/engine/tg-hierarchy-vtables.md
  - docs/engine/ui-class-hierarchy.md
  - docs/engine/function-mapping-report.md
  - docs/architecture/architecture-overview.md
---

# STBC Renderer Function Map

> [!NOTE]
> This is a **census**, not a complete decompile. Seven agents worked seven address ranges of
> `stbc.exe` in parallel on 2026-07-14, named what they could prove, and wrote down what they
> could not. Roughly **500 of the renderer's ~1,900 functions** now carry a meaningful name.
> Everything below carries an address. Where two slices disagreed, both claims are printed with
> their evidence and the disagreement is marked — see [§15](#15-open-questions-and-live-disagreements).

**If you read one section, read [§3 The per-frame pipeline](#3-the-per-frame-pipeline).** It is the
end-to-end trace from `UtopiaModule::RenderDefaultCamera` down to `DrawIndexedPrimitive`, and it is
the artifact the OpenBC renderer has to reproduce.

**If you touch the Ghidra database, read [§11 The merged-symbols contamination](#11-the-merged-symbols-contamination) first.**
It is the biggest risk finding of the whole pass.

---

## Plain-language layer: what the renderer actually is

Bridge Commander does not have "a renderer" in the sense a modern engine does. It has three stacked
layers, and every frame walks down all three:

1. **A DirectDraw 7 / Direct3D 7 backend.** This is 2001-era DirectX. It owns the window, the
   front/back buffers, the Z-buffer, and one COM object (`IDirect3DDevice7`) that everything
   eventually calls into. There is exactly **one** DirectX import in the whole executable —
   everything else is COM vtable dispatch, which is precisely why the project's `ddraw.dll` proxy
   works at all.
2. **The NetImmerse 3.1 scene graph.** A tree of nodes. Each frame the engine walks the tree from
   the camera, throws away everything outside the view frustum, and hands what survives to a sorter.
   Ships, torpedoes, explosions and stars are all leaves of this tree.
3. **Totally Games' 2D layer.** The HUD, the bridge UI, the menus, the text. It is drawn *after* the
   3D scene, through the same D3D device, as ordinary triangles under an orthographic projection.
   There is no separate 2D blitter and — this surprises everyone — **no font rasteriser**. A letter
   is an icon.

The single most important structural fact for anyone building a headless server: the scene graph and
the game logic are *not* separable by simply removing the renderer. `NiImage` creation, for one,
routes through a function pointer that only the D3D renderer installs ([§10.4](#104-niimage-is-never-instantiated)).

---

## 1. Scope, and how this was produced

**Date:** 2026-07-14.
**Tooling:** Ghidra 11.3.2 + GhidraMCP 1.4 against the live `~/stbc` project (the database that
already had the merged-symbols import applied), plus **raw capstone disassembly of the PE** wherever
Ghidra had no function object (which was often — see [§12](#12-the-rdata-vtable-blind-spot)).

Seven agents ran in parallel, each owning an address range:

| Slice | Domain | Primary range |
|---|---|---|
| **S1** | DX7 device layer + the NiApplication framework | `0x007b7000`–`0x007bfcf0`, `0x007c8000`–`0x007cb000` |
| **S2** | NiD3DRender core, the 55-slot vtable | `0x007bfcf0`–`0x007c8000` |
| **S3** | Geometry submission, vertex buffers, texture/state managers | `0x007cb000`–`0x007d8000` |
| **S4** | Scene graph, culling, accumulators, camera | `0x007d8000`–`0x007e8000` |
| **S5** | Render properties, lights, images | scattered `0x007db000`–`0x00811000` |
| **S6** | Geometry classes, particles, screen elements | scattered `0x0079e000`–`0x00810000` |
| **S7** | TG/game draw layer, UI, HUD, fonts | `0x00720000`–`0x0073a000` + game render entries |

### What "census" means here

- Every claim in this doc is anchored to an address in `stbc.exe`.
- **Not every function in the renderer was read.** ~1,400 remain `FUN_*`.
- Several identifications are explicitly **Low confidence** and are labelled as such. They were kept
  rather than dropped because a labelled guess with its evidence is more useful to the next reader
  than a silent gap. A wrong name is worse than no name; a *flagged* guess is neither.
- Where a slice's finding contradicts an existing project doc, the correction is in
  [§10](#10-corrections-to-existing-project-knowledge) — not silently folded into the body.

### A defect in the project's own instructions

`CLAUDE.md` advertises three reference corpora under `engine/`:
`engine/gamebyro-1.2-source/`, `engine/nif.xml`, `engine/mwse/`.

**None of them exist in this checkout.** `engine/` contains a single `readme.md` (an archive.org
URL). Four slices went looking for them and found nothing; the analysis below was done against the
binary alone except where noted:

- **S6** located a copy of `nif.xml` at `/Users/mward/Documents/Projects/nifxml/nif.xml` (outside the
  repo) and used it heavily — it confirmed the `NiGravity` layout field-for-field and confirmed the
  dual modifier/collider chain on `NiParticleSystemController`.
- **S3** reported extracting a Gamebryo 1.2 source tree from
  `/Users/mward/Downloads/Gamebryo 1.2 Source.rar` using `bsdtar -xf` (noting that `7z` fails on the
  RAR5 archive), and used `CoreLibs/NiDX8Renderer/*` as an oracle. **S6 reported the opposite** — that
  the same archive could not be extracted with the tooling on the machine, `7z` reporting
  `Unsupported Method`. The two reports are not reconcilable from here. Treat S3's Gamebryo-derived
  claims as corroborated-by-a-source-nobody-else-could-open; every one of them also carries
  independent binary evidence, so none of them rest on the oracle alone.

This should be fixed in `CLAUDE.md`: either restore the corpora or stop advertising them.

---

## 2. Architecture in three tiers

```mermaid
flowchart TB
    subgraph TG["Tier 3 — TG game draw layer (S7)"]
        RDC["UtopiaModule::RenderDefaultCamera<br/>0x004433E0"]
        SRC["SetClass::RenderWithCamera<br/>0x004107D0"]
        ICM["TGIconManager::Draw<br/>0x0072A690"]
        RP["TGRootPane::Render<br/>0x00728420"]
        TRM["TGRenderManager::RenderSceneWithOwnAccumulator<br/>0x004E0C50"]
    end

    subgraph NI["Tier 2 — NetImmerse 3.1 scene graph (S4/S5/S6)"]
        CAM["NiCamera<br/>ctor 0x007E7AF0, sizeof 0x224"]
        RS["NiCamera::RenderScene<br/>0x007E7FA0"]
        CULL["NiAVObject::Cull<br/>0x007DCB80"]
        ND["NiNode::Draw<br/>0x007E46F0"]
        TS["NiTriShape::Draw<br/>0x007F2280"]
        ACC["NiRender::AccumulateObject<br/>0x007E2EB0"]
        PROPS["16 NiProperty classes<br/>5 NiLight classes"]
        PART["NiParticleSystemController::Update<br/>0x007B1B90"]
    end

    subgraph D3D["Tier 1 — DX7 / DDraw backend (S1/S2/S3)"]
        REND["NiD3DRender<br/>ctor 0x007BFE40, sizeof 0x2AC<br/>55-slot vtable @ 0x00898984"]
        VB["NiD3DGeometryGroupManager<br/>ctor 0x007CB2C0, sizeof 0x2C"]
        DRAW["FUN_007C40D0<br/>DrawIndexedPrimitiveVB"]
        FB["NiD3DFrameBuffer<br/>ctor 0x007C9CE0, sizeof 0xC8"]
        DEV["IDirect3DDevice7 / IDirectDraw7<br/>COM vtable dispatch"]
    end

    APP["NiApplication framework<br/>0x007B7000-0x007BFCF0<br/>UtopiaApp derives from it"]

    RDC --> CAM
    RDC --> ICM
    SRC --> TRM
    TRM --> RS
    ICM --> RP
    RP --> REND
    CAM --> RS
    RS --> CULL
    CULL --> ND
    ND --> CULL
    CULL --> TS
    TS --> ACC
    ACC --> REND
    TS --> REND
    PROPS --> REND
    PART --> TS
    REND --> VB
    REND --> DRAW
    VB --> DRAW
    DRAW --> DEV
    REND --> FB
    FB --> DEV
    APP -.-> CAM
```

### 2.1 The NiApplication finding (S1)

The recon brief called `0x007b7000`–`0x007bfcf0` the "DX7 device layer". **It is not DirectX at all.**
It is **NetImmerse's `NiApplication` sample-app framework** — the skeleton NDL shipped with NI 3.1:
an app singleton, a command-line parser, a Win32 app window with a status bar, keyboard input, a
frame-rate/statistics overlay, and a "pick a DirectDraw driver" fallback dialog.

**`UtopiaApp` derives from it.** Totally Games shipped the NetImmerse sample app's shell as their
application class.

| Address | Function | Evidence |
|---|---|---|
| `0x007b7180` | `NiApplication_ctor` | Writes vtable `PTR_FUN_008988d4`; sets `DAT_009a09d0 = this`; calls `GetVersionExA` |
| `0x007b7540` | `NiApplication_ProcessRendererCommandLine` | Literal strings `-software` / `-opengl` / `-direct3d` → `app+0x28` = 2 / 1 / 0 |
| `0x007b75d0` | `NiApplication_CreateScene` | `NiAlloc(0xe8)` into `app+0x04` — 0xE8 is `sizeof(NiNode)` |
| `0x007b7660` | `NiApplication_CreateCamera` | `NiAlloc(0x224)` into `app+0x08` — 0x224 is `sizeof(NiCamera)` |
| `0x007b7b90` | `NiApplication_UpdateFrameTime` | Advances `+0x54` cur / `+0x58` prev / `+0x5c` delta / `+0x60` accum |
| `0x007b8840` | `NiApplication_RenderFrame` | Frame limiter (`accum >= last + 0.01s`), then `BeginFrame`/`RenderScene`/`DisplayFrame` |
| `0x007ba2e0` | `GfxSetupDlg_Show` | `DialogBoxIndirectParamA`; strings `"Renderer Creation Failure"`, `"Select New DirectDraw Driver"` |

The actual DirectDraw half of S1's territory is `0x007c8eb0`–`0x007cafd0`: device enumeration,
`NiD3DFrameBuffer`, `NiPixelFormat`, and a local `NiTList`.

> **Correction to `CLAUDE.md` — and to S1.** § Key Globals says `0x009a09d0 = Clock object ptr
> (+0x90=gameTime, +0x54=frameTime)`. The **address is right**; both the label and S1's first-pass
> correction of it are wrong. Adjudicated 2026-07-14:
>
> `0x009a09d0` is the **`UtopiaApp` singleton** (sizeof `0xBC`). `UtopiaApp` *derives from*
> `NiApplication` through a 3-level chain (`NiApplication_ctor` 0x007b7180 → a mid TG app layer
> 0x006cd790 → `UtopiaApp_ctor` 0x00437fb0). The **base** ctor publishes `this` into `0x009a09d0`,
> which is why S1 saw `NiApplication` and stopped there. Identity proof, one line:
> `swig_UtopiaApp_GetApp` @ `0x005eb6b0` does `SWIG_NewPointerObj(DAT_009a09d0, <UtopiaApp swig type>)`.
>
> **There is no separate clock object — the app *is* the clock.** Fields above `+0x78` cannot belong to
> `NiApplication` (its ctor only initializes through `+0x78`); they are `UtopiaApp`'s.
>
> - `+0x90` = **gameTime** — the CLAUDE.md claim is correct and directly proven
>   (`swig_UtopiaModule_GetGameTime` @ `0x005e8c60` returns `*(float*)(DAT_009a09d0 + 0x90)`).
> - `+0x54` = **realTime, NOT frameTime** — the CLAUDE.md claim is **wrong**.
>   `swig_UtopiaModule_GetRealTime` @ `0x005e8d50` reads it; it is an accumulated clock, not a delta.
> - The real frame delta is **`+0x5c`**; the game-time delta is **`+0x94`** (clamped against `+0x9c`).
> - Also: `+0x8c` pause state, `+0xa0` time scale, `+0x74` min frame interval.
>
> **Do not conflate with `UtopiaModule` @ `0x0097fa00` — a different object.** The tell: `UtopiaModule`'s
> *time* accessors ignore `self` entirely and forward to `DAT_009a09d0`, while its other accessors read
> `self+0x78`/`self+0x8a`. That asymmetry is what proves they are two objects.
>
> A second app global, `DAT_009a09dc`, is the `NiCommandLine` object. Confidence: **high**.

---

## 3. The per-frame pipeline

This is the merged trace: S7's entry point and HUD pass, S4's culling and accumulate chain, S2's
frame lifecycle and D3D calls, S3's vertex-buffer production. Read top to bottom.

```
UtopiaModule::RenderDefaultCamera                       0x004433E0   [S7]
 ├─ if (DAT_00995A48 != 0) return;      // a fullscreen Bink movie owns the framebuffer.
 │                                      //   NOT a headless flag — see §10.1
 ├─ pRender->vt[+0x60](&DAT_009A2800)                   // SetBackgroundColor -> 0x007C15D0
 │                                                      //   packs 3 floats x 255.0 into render+0x298
 │
 ├─ NiCamera::BeginFrame                                0x007E7F70   [S4]
 │    r = cam->m_spRenderer (+0x188); if (!r) return;
 │    r->vt[+0x48](&cam->m_kPort /*+0x15C*/, clearFlags)
 │      └─ NiD3DRender::BeginFrame                      0x007C1490   [S2]
 │           IDirect3DDevice7::SetViewport(render+0x27C)         // D3DVIEWPORT7 {0,0,1,1,0,1}
 │           IDirect3DDevice7::Clear (device vtbl+0x28)
 │             bg     = render+0x298   (set by SetBackgroundColor)
 │             z      = 1.0f
 │             stencil= render+0x29C
 │           clear-flag translation (NiRender enum -> D3DCLEAR):
 │             D3DCLEAR_TARGET(1)  = flags & 1
 │             D3DCLEAR_ZBUFFER(2) = (flags >> 1) & 2      // i.e. INPUT bit 2
 │             D3DCLEAR_STENCIL(4) = (flags & 2) && (caps & 0x80)
 │           => the NiRender clear enum is 1 = BACKBUFFER, 2 = STENCIL, 4 = ZBUFFER
 │           (S7 observes call sites passing 4 = clear Z only, 5 = clear Z + colour)
 │
 ├─ if (DAT_00995A3C > 0) FUN_006AF140                  // overlay / in-world movie draw
 │
 ├─ NiCamera::RenderScene                               0x007E7FA0   [S4]  <<<< THE 3D PASS
 │  │
 │  │  r = cam->m_spRenderer (+0x188); if (!r) return;
 │  │
 │  ├[1] r->vt[+0xA4]( &m_kWorldLocation  +0x114
 │  │                , &m_kWorldRight     +0x120
 │  │                , &m_kWorldUp        +0x12C
 │  │                , &m_kWorldDirection +0x138
 │  │                , &m_kViewFrustum    +0x144
 │  │                , &m_kPort           +0x15C )
 │  │     └─ NiD3DRender::SetCameraData                 0x007C16F0   [S2]
 │  │          builds the view matrix at render+0x13C  -> SetTransform(VIEW=2)
 │  │          builds the projection   at render+0x17C -> SetTransform(PROJECTION=3)
 │  │          stores near at +0x134, (far - near) at +0x138
 │  │
 │  ├[2] r->vt[+0x98](cam)                              // 1 argument
 │  │     └─ base  NiRender::BeginUsingCamera           0x007E2ED0   [S4]
 │  │        D3D   0x007C1330  -- calls the base, resets 4 sub-managers,
 │  │                             IDirect3DDevice7::BeginScene (device vtbl+0x14),
 │  │                             sets the in-scene flag at render+0x2A8
 │  │        (S2 named this slot BeginScene; S4 named it BeginUsingCamera. Same
 │  │         address, same body. See §15.1 — they are not in conflict about behaviour.)
 │  │
 │  ├[3] scene = cam->m_spScene (+0x16C)
 │  │    if (scene && scene->vt[+0x68]())               // NiAVObject::IsVisible -> (flags>>3)&1
 │  │    {
 │  │        acc = r->m_spAccumulator (+0x08); acc->AddRef()
 │  │        if (!acc->vt[+0x30](cam))                  // NiAccumulator::StartAccumulating 0x007D8EE0
 │  │              NiSmartPtrAssign(&r->+0x08, NULL)    //   already in progress -> drop the sorter
 │  │
 │  │        NiAVObject::Cull(scene, cam)  ───────────► 0x007DCB80   *** TRAVERSAL, see §3.1 ***
 │  │
 │  │        r->m_spAccumulator->vt[+0x34]()            // NiAccumulator::FinishAccumulating 0x007D8F00
 │  │                                                   //   concrete impl flushes the SORTED queue
 │  │                                                   //   NiClusterAccumulator: 0x007EB630
 │  │        NiSmartPtrAssign(&r->+0x08, acc); acc->Release()
 │  │    }
 │  │
 │  ├[4] r->vt[+0xAC](0)                                // 0x007C1BF0 — screen-space / ortho mode
 │  ├[5] for i in 0 .. cam->+0x17C:                     // the NiScreenPolygon array at cam+0x170
 │  │        p = array.GetAt(i); if (p) NiScreenPolygon::Draw(p, r)   // 0x007E6CF0
 │  ├[6] r->vt[+0xB0]()                                 // 0x007C1C70 — restore camera projection
 │  └[7] r->vt[+0x9C]()                                 // 0x007C13A0 — EndScene / EndUsingCamera
 │                                                      //   IDirect3DDevice7::EndScene (vtbl+0x18),
 │                                                      //   clears +0x2A8, bumps the frame counter
 │
 ├─ TGIconManager::Draw                                 0x0072A690   [S7]  <<<< THE 2D / HUD PASS
 │    pCam = iconMgr->+0x50;  pR = pCam->+0x188;  if (!pCam || !pR) return;
 │    pR->vt[+0x98](pCam)                               // BeginUsingCamera   0x007C1330
 │    pR->vt[+0xAC](1)                                  // screen-space mode  0x007C1BF0:
 │                                                      //   WORLD=identity (render+0x1FC)
 │                                                      //   VIEW =identity (render+0x1FC)
 │                                                      //   PROJ =ortho    (render+0x23C)
 │    TGRootPane::Render(g_kRootPane /*0x0099D040*/, pR)          0x00728420
 │      ├─ TGPane::Render                                         0x0072E0A0
 │      │    if (!vt[+0xAC]())          return;   // IsCompletelyVisible = (flags>>10)&1
 │      │    if (flags(+0x28) & 0x80)   return;   // UseParentBatch: my quads live in my PARENT
 │      │    TGUIObject::Render(this, pR)                         0x00730A90
 │      │      for (slot = this->m_kPolys +0x2C; slot; slot = slot->next +0x00) {
 │      │          if (slot->usQuadCount +0x10 == 0) continue;
 │      │          pShape = slot->pShape +0x08;                   // NiTriShape*
 │      │          pShape->vt[+0x74](&tmpRef);                    // -> property/effect state
 │      │          pR->+0x0C = tmpRef;                            // refcounted swap
 │      │          pR->vt[+0xB4]( pShape->+0xD0,                  // NiTriShapeData*
 │      │                         pShape->vt[+0x34]() );          // world transform
 │      │      }
 │      │    for (node = children.tail +0x38; node; node = node->prev +0x8)
 │      │        if ((child->flags & 0x08) && !(child->flags & 0x80))
 │      │            child->vt[+0xFC](pR);                        // recurse; tail->head = back->front
 │      ├─ if (rootPane->+0x8C) draw the FPS readout   (a TGParagraph)
 │      └─ if (rootPane->+0x5C) draw the MOUSE CURSOR  (a TGIcon) — LAST, therefore topmost
 │    pR->vt[+0xB0]()                                   // 0x007C1C70
 │    pR->vt[+0x9C]()                                   // 0x007C13A0
 │
 └─ NiCamera::DisplayFrame                             0x007E81B0   [S4]
      r->vt[+0x44]()  (tail-jmp)
        └─ NiD3DRender::DisplayFrame                   0x007C1480   [S2]
             mov ecx,[this+0x34]; jmp 0x007CAD30       // tail-call into the framebuffer
             └─ NiD3DFrameBuffer::SwapBuffers          0x007CAD30   [S1]
                  fullscreen: IDirectDrawSurface7::Flip (surf vtbl+0x2C),
                              retry on DDERR_WASSTILLDRAWING (0x8876021C)
                  windowed:   IDirectDrawSurface7::Blt  (surf vtbl+0x14) + ClientToScreen
                  offscreen:  no-op
```

### 3.1 `NiAVObject::Cull` — 0x007DCB80 — the culler

This is textbook NetImmerse hierarchical frustum culling with **plane masking**. The masking state
lives on the **camera** (`NiCamera+0x208`, a `uint[4]` — a 128-bit mask), not on a separate culling
object: NI 3.1 predates `NiCullingProcess` / `NiVisibleArray`, so *the camera is the culling context*.

```c
if (this->vt[+0x54]())            // GetAppCulled -> 0x004341A0 -> (flags @ this+0x14) & 1
    return;                       // app-culled: no draw, no recursion, no restore

uint localMask[4] = {0,0,0,0};    // record of the planes I disabled, so I can undo them

for (i = cam->m_uiPlaneCount(+0x1A4) - 1; i >= 0; --i)
{
    bit = 1 << (i & 31);  w = (i >> 5) * 4;

    if (cam->m_auiPlaneMask[w] (+0x208) & bit)
        continue;                 // AN ANCESTOR already proved this whole subtree is inside
                                  // this plane. Skip the test entirely. <-- the optimization

    r = NiBound::WhichSide( &this->m_kWorldBound (+0x1C),          // 0x008124F0
                            cam->m_apkPlanes[i]  ( *(cam+0x190) + i*4 ) );
        //   d = dot(plane.n, bound.c) - plane.d
        //   d <= -bound.r  -> 2   entirely OUTSIDE
        //   d >=  bound.r  -> 1   entirely INSIDE
        //   else           -> 0   straddles

    if (r == 2) goto RESTORE;     // *** CULLED *** the whole subtree is rejected
    if (r == 1) {                 // fully inside -> children need not re-test this plane
        cam->m_auiPlaneMask[w] |= bit;
        localMask[w]           |= bit;
    }
}

this->vt[+0x8C](cam);             // pre-draw   0x007DCB50  (never overridden in the NI tree)
this->vt[+0x7C](cam);             // *** DRAW / SUBMIT *** slot 31 -- polymorphic
this->vt[+0x90](cam);             // post-draw  0x007DCB70  (base is `ret 4`)

RESTORE:
for (i = 0; i < cam->m_uiPlaneCount; ++i)
    if (localMask[i>>5] & (1 << (i&31)))
        cam->m_auiPlaneMask[(i>>5)*4] &= ~(1 << (i&31));   // undo exactly what THIS call set
```

A deep tree converges toward zero plane tests. The plane count is **6** (`NiCamera+0x1A4`), and the
six `NiPlane`s are inline at `NiCamera+0x1A8` (6 × 16 bytes).

### 3.2 Slot 31 — the two leaves of the traversal

**`NiNode::Draw` — 0x007E46F0** (recursion):

```c
if (!this->vt[+0x68]()) return;                       // IsVisible -> (flags>>3)&1
for (i = 0; i < this->m_kChildren.m_uiSize (+0xD4); ++i) {
    child = m_kChildren.GetAt(i);                     // 0x00416F50, array object @ this+0xC8
    if (child) NiAVObject::Cull(child, cam);          // ---> back to 0x007DCB80
}
```

**`NiTriShape::Draw` — 0x007F2280** (submission):

```c
r = cam->m_spRenderer (+0x188);
if ( NiRender::AccumulateObject(r, this) )            // 0x007E2EB0 --> DEFERRED, done
    return;
// else DRAW IMMEDIATELY:
r->vt[+0xA8]( this+0x88 /*world rot*/, this+0x64, this[0x25] );   // SetWorldTransform
r->vt[+0xB4]( this->m_spModelData (+0xD0), this->vt[+0x34]() );   // draw geometry
DAT_009A1B2C++;                                                    // per-frame object counter
DAT_009A1B30 += triangles;  DAT_009A1B34 += verts;                 // per-frame render stats
```

> **`NiGeometry` and `NiTriBasedGeom` do NOT override slot 31** — both keep the `0x004341E0` no-op.
> **Only `NiTriShape`** (vtable `0x00899374`, slot +0x7C) overrides it. Therefore **every** piece of
> accumulator traffic in the game originates at `0x007F2280`. This is the single cull→sort edge in
> the engine, and it is the one function you must get right in a reimplementation.

### 3.3 `NiRender::AccumulateObject` — 0x007E2EB0 — the cull→sort bridge

```c
bool NiRender::AccumulateObject(NiAVObject* pkGeom) {      // __thiscall, ECX = NiRender*
    if (this->m_spAccumulator /* +0x08 */)
        if (this->m_spAccumulator->vt[+0x38](pkGeom))      // NiAccumulator::RegisterObject [PURE]
            return true;                                   // queued -> sorted draw at Finish
    return false;                                          // caller draws now
}
```

Because *everything* funnels through this one indirection, temporarily swapping `NiRender+0x08`
swaps the sorter for a whole scene render. That is exactly what
`TGRenderManager::RenderSceneWithOwnAccumulator` (`0x004E0C50`) does — see [§8.2](#82-setclassrenderwithcamera--the-three-passes-that-arent).

**Order of operations per frame, end to end:**
`SetCameraData → BeginUsingCamera → StartAccumulating → [cull traversal → RegisterObject × N] →
FinishAccumulating (sorted flush) → BeginScreenPolygons → screen polys → EndScreenPolygons →
EndUsingCamera → [2D/HUD pass] → DisplayFrame`.

---

## 4. The 55-slot NiRender / NiD3DRender vtable

- **`NiD3DRender` vtable @ `0x00898984`** — 55 slots (+0x00 … +0xD8, 0xDC bytes).
- **`NiRender` abstract vtable @ `0x00898E50`** — same 55 slots.
- `__purecall` = `0x00859A0B`. Slot 55 (+0xDC) is not a slot; it is the next class's vtable.

The **Base** column is the `NiRender` entry. `PURE` = pure-virtual in `NiRender` (renderer-specific).
An address means `NiRender` ships a default and — in several cases — `NiD3DRender`'s override calls
it first, which is a strong pairing signal.

**34 of 55 slots are identified at Medium confidence or better.** The rest are honestly marked Low.

| # | +off | NiD3DRender | Base (NiRender) | Method | Evidence | Conf |
|---|---|---|---|---|---|---|
| 0 | 0x00 | `007c0120` | `007e3520` | **GetRTTI()** | `mov eax,0x9A1160; ret` → `&NiRTTI_NiD3DRender` | High |
| 1 | 0x04 | `00458780` | same | NiObject vfn (`mov eax,ecx; ret`) | shared image-wide | — |
| 2 | 0x08 | `00438ff0` | same | NiObject vfn (`ret 4`, no-op) | shared | — |
| 3 | 0x0C | `00439000` | same | NiObject vfn (`ret`, no-op) | shared | — |
| 4 | 0x10 | `007c4800` | `007e31c0` | **LoadBinary(NiStream&)** — stub → base | `mov eax,[esp+4]; push; call base; ret 4`. Slot role fixed by the adjudicated NI streaming order (§11.2) | Med |
| 5 | 0x14 | `007c4810` | `007e31d0` | **LinkObject(NiStream&)** — stub → base | same shape | Med |
| 6 | 0x18 | `007c4820` | `007e31e0` | **RegisterStreamables(NiStream&)** — stub → base | same shape | Med |
| 7 | 0x1C | `007c4830` | `007e31f0` | **SaveBinary(NiStream&)** — stub → base | same shape | Med |
| 8 | 0x20 | `007c4840` | `007e3200` | **IsEqual(NiObject\*)** — stub → base | same shape | Med |
| 9 | 0x24 | `007e3210` | same | **GetViewerStrings(...)** | grows an NiTArray, `strdup`s via `0x00821960`, chains to `0x007D8AE0` | Med-High |
| 10 | 0x28 | `007c0130` | `007e2d80` | **scalar deleting dtor** → `NiD3DRender_dtor 0x007C0EA0` | `call 0x7C0EA0; if(flag&1) free(this)` | High |
| 11 | 0x2C | `0040da50` | same | no-op (`ret`) | shared | — |
| 12 | 0x30 | `007c2d30` | PURE | GetDeviceDesc? → `fb[0]->dd->deviceInfo[0x190]+4` | pointer chase | Low |
| 13 | 0x34 | `007c2b60` | PURE | **GetRendererCaps()** → `*(this+0x2A4)` | the caps bitfield built by `0x007C3480` | High |
| 14 | 0x38 | `007c2b10` | PURE | **IsTextureFormatSupported(uint)** | `texMgr[+8 + i*4] != 0` | Med |
| 15 | 0x3C | `007c29c0` | `007e35e0` | state/shader query (2 args) | `0x7D0A00(shaderMgr) \| 0x7D23C0(stateMgr)` | Low |
| 16 | 0x40 | `007c29f0` | `007e3530` | state query (1 arg) | `0x7D23C0(stateMgr, arg)` | Low |
| 17 | 0x44 | `007c1480` | PURE | **DisplayFrame()** | `mov ecx,[this+0x34]; jmp 0x7CAD30` — tail-call to the framebuffer | High |
| 18 | 0x48 | `007c1490` | PURE | **BeginFrame(NiRect\<float\>* port, uint clearFlags)** | `SetViewport(this+0x27C)` + `IDirect3DDevice7::Clear` (vtbl+0x28) | High |
| 19 | 0x4C | `007c1670` | PURE | **GetHeight()** → `fb+0x4C` | | High |
| 20 | 0x50 | `007c1680` | PURE | **GetWidth()** → `fb+0x48` | | High |
| 21 | 0x54 | `007c1690` | `007e3540` | GetBitDepth() → byte `fb+0x21` | | Med |
| 22 | 0x58 | `007c1630` | PURE | **GetBuffer(uint)** → `fb+0x10` / `fb+0x0C` | returns `IDirectDrawSurface7*` | Med-High |
| 23 | 0x5C | `007c2b70` | PURE | **BlitImageToBackBuffer(NiDDImage*, ...)** | `IsKindOf(NiDDImage @0x9A1218)` → own slot 22 → `IDirectDrawSurface7::Blt` (vtbl+0x14), `DDBLT_WAIT` 0x01000000 | High |
| 24 | 0x60 | `007c15d0` | PURE | **SetBackgroundColor(NiColor&)** | 3 floats × 255.0 → packed D3DCOLOR at `this+0x298` | High |
| 25 | 0x64 | `007c1620` | PURE | **SetStencilClearValue(uint)** → `this+0x29C` | consumed by `Clear()` | Med-High |
| 26 | 0x68 | `007c1420` | `007e3550` | **GetFogDensity()** → `stateMgr+0x17C` | | Med |
| 27 | 0x6C | `007c1430` | `007e3560` | **SetFogDensity(float)** | clamps ≤ 1.0; stores `d` at `stateMgr+0x17C`, `1/d − 1` at `+0x178` | Med |
| 28 | 0x70 | `007c2a70` | `007e3570` | texMgr op on NiDDImage (3 args) | `texMgr->vt[3](img, a3, a2, -1)` | Low-Med |
| 29 | 0x74 | `007c2ad0` | PURE | texMgr op | `texMgr->vt[5](0, arg, -1)` | Low |
| 30 | 0x78 | `007c2af0` | PURE | texMgr op | `texMgr->vt[5](arg, 1, -1)` | Low |
| 31 | 0x7C | `007c2d50` | `007e35f0` | **GetVideoMemStats(uint\* total, uint\* free)** | `IDirectDraw7::GetAvailableVidMem` (vtbl+0x5C), `DDSCAPS_VIDEOMEMORY` 0x1000 | High |
| 32 | 0x80 | `007c2dc0` | `007e3600` | texture-cap query (4 out-params) | ← `texMgr +0x8C/+0x90/+0x98/+0x9C` | Med |
| 33 | 0x84 | `007c2e00` | `007e3610` | getter → `texMgr+0xA0` | | Low |
| 34 | 0x88 | `007c2e10` | PURE | setter → `texMgr+0x88 = arg` | | Low |
| 35 | 0x8C | `007c2ea0` | PURE | getter → `texMgr+0x88` | pairs with slot 34 | Low |
| 36 | 0x90 | `007c2e30` | `007e3580` | **SetMaxTextureSize(uint)** | clamps against caps (`texMgr+0x80/+0x84`), writes `+0x78/+0x7C` | Med-High |
| 37 | 0x94 | `007c2e60` | `007e3590` | **GetMaxTextureSize(uint&, uint&)** | falls back to caps if unset | Med-High |
| **38** | **0x98** | `007c1330` | `007e2ed0` | **BeginUsingCamera(NiCamera\*)** *(S2: "BeginScene")* | Calls base `0x007E2ED0`, resets 4 sub-managers, `IDirect3DDevice7::BeginScene` (vtbl+0x14), sets in-scene flag `+0x2A8`. Called with **1 arg** (the camera) from `RenderScene`. **See §15.1** | High |
| **39** | **0x9C** | `007c13a0` | `007e2ee0` | **EndUsingCamera()** *(S2: "EndScene")* | Calls base `0x007E2EE0`, `IDirect3DDevice7::EndScene` (vtbl+0x18), clears `+0x2A8`, bumps the frame counter. **0 args** | High |
| 40 | 0xA0 | `007c16a0` | `007e35a0` | **AddLight(NiLight\*)** | `IsKindOf(NiLight @0x9A1BF8)` → `0x007D1B00(lightMgr = this+0xC0, light)` | Med-High |
| **41** | **0xA4** | `007c16f0` | PURE | **SetCameraData(loc, right, up, dir, frustum, port)** | Builds VIEW at `+0x13C` → `SetTransform(2)`; PROJECTION at `+0x17C` → `SetTransform(3)`. Called with exactly 6 args from both `0x007C3480` and `NiCamera_RenderScene`. Matches the Gamebryo `NiRenderer::SetCameraData` signature verbatim | **Very High** |
| 42 | 0xA8 | `007c1a80` | PURE | **SetWorldTransform(NiMatrix3&, NiPoint3&, float)** | scales the 3×3, `SetTransform(WORLD=1)`; updates the cached world basis at `+0xDC..+0x108` | High |
| 43 | 0xAC | `007c1bf0` | `007e3310` | **BeginScreenPolygons(int)** / **SetScreenSpaceMode(bool)** | Calls base `0x007E3310`; `SetTransform(VIEW=2, +0x1FC identity)`, `(WORLD=1, same)`, `(PROJECTION=3, +0x23C ortho or +0x1BC)`. S4 named it from the vtable position; S7 from the HUD call site. Same function | Med-High |
| 44 | 0xB0 | `007c1c70` | PURE | **EndScreenPolygons()** / **RestoreCameraData()** | `SetTransform(VIEW=2, +0x13C)`, `(PROJECTION=3, +0x17C)` — undoes slot 43 | Med-High |
| 45 | 0xB4 | `007c1ca0` | PURE | **DrawGeometry(NiGeometryData\*, transform)** — prim **4 = D3DPT_TRIANGLELIST** via `0x007C40D0` | Gated on the in-scene flag; multiplies the world xf into `+0x10C`. **This is the slot `TGUIObject::Render` calls** | High |
| 46 | 0xB8 | `007c1d10` | PURE | DrawGeometry variant — prim **4** | | Med |
| 47 | 0xBC | `007c1d60` | PURE | **RenderTriStrip(...)** — prim **5 = D3DPT_TRIANGLESTRIP** | | Med-High |
| 48 | 0xC0 | `007c1db0` | PURE | RenderTriStrip variant — prim **5** via `0x007C42C0` | | Med |
| 49 | 0xC4 | `007c1e10` | PURE | **RenderParticles(...)** | ~2.6 KB. Reads count `+0x3C`, size `+0x38`, colours `+0x28`; allocates from the geom-group mgr (`+0xC8`); expands to camera-facing quads using the cached basis at `+0xF4`/`+0x100` | Med |
| 50 | 0xC8 | `007c28a0` | PURE | **RenderLines(...)** — prim **2 = D3DPT_LINELIST** | builds `(i, i+1)` index pairs from a per-vertex "connected" byte array (`+0x34`); handles the closed loop | High |
| 51 | 0xCC | `007c2960` | PURE | Render — prim **6 = D3DPT_TRIANGLEFAN** via `0x007C40D0` | uses `0x007CB770` on the geom-group mgr | Med |
| 52 | 0xD0 | `007c1a60` | PURE | setter → `this+0x294 = (arg2 != 0)` | | Low |
| 53 | 0xD4 | `007c2a10` | `007e35b0` | texMgr op on NiDDImage | `texMgr->vt[2](img)` | Low-Med |
| 54 | 0xD8 | `007c44c0` | `007e35c0` | **PurgeGeometry(NiObject\*)** | Hashes `*(u16*)(obj+0x30)`, unlinks the node in the cached-geometry map at `this+0xCC`, `DecRefCount`s the cached VB, frees the node | High |

### 4.1 Caps bitfield at `NiD3DRender+0x2A4`

Built in `NiD3DRender_CreateD3DDevice` (`0x007C3480`); each bit is accompanied by a log line.

| Bit | Meaning |
|---|---|
| `0x001` | renderer valid / initialised |
| `0x002` | "D3D device requires s[quare textures]" |
| `0x004` | managers created |
| `0x008` | set when the DD device flag byte `dd->[0x190]+0x0A` is nonzero |
| `0x040` | "D3D device supports a[nisotropic…]" |
| **`0x080`** | **Z-buffer format includes stencil** (`DDPF_STENCILBUFFER`) — read by `BeginFrame` to allow `D3DCLEAR_STENCIL` |
| `0x100` | "D3D device is true c[olour]" |
| `0x200` | "D3D device supp[orts W-fog]" (`D3DPRASTERCAPS` bit `0x40000`) |

---

## 5. The draw path and the vertex-buffer pipeline

The terminal draw is **`FUN_007C40D0`**. Its full argument list, recovered by S3 from the call sites:

```c
NiD3DRender::DrawPrimitive(
    D3DPRIMITIVETYPE  ePrim,        // 2=LINELIST, 4=TRIANGLELIST, 5=TRIANGLESTRIP, 6=TRIANGLEFAN
    DWORD             dwNumVerts,
    WORD*             pIndices,     // may be NULL -> DrawPrimitiveVB
    DWORD             dwIndexCount,
    NiGeometryData*   pkData,
    IDirect3DVertexBuffer7* pkVB,   // may be NULL
    DWORD             dwNumTexSets,
    void*             pvNormals )
```

```
FUN_007C40D0                                                       [S2/S3]
  this = NiD3DRender;  this+0x18 = IDirect3DDevice7*

  (a) 0x007D26F0                     flush pending SetRenderState (device vtbl+0x50)
  (b) 0x007CD640(rs, ts, pkData->m_pkNormal != 0, dwNumTexSets)
                                     -> bool "needs software vertex processing"
  (c) 0x007D1950                     bind transforms / material

  ── HARDWARE-VP LEG   (!bSW || !render->m_bSoftwareVP @ +0x2A1) ──
     (d) pkVB = NiD3DRender::GetVertexBufferForGeometry  0x007C3ED0(pkData, bOptimize=1)
     (e) do {
            if (pIndices == NULL)
                device->vtbl[0x7C]  DrawPrimitiveVB(ePrim, pkVB, 0, dwNumVerts, 0)
            else
                device->vtbl[0x80]  DrawIndexedPrimitiveVB(ePrim, pkVB, 0, dwNumVerts,
                                                           pIndices, dwIndexCount, flags)
         } while (NiD3DTexturePipelineManager::SetupNextPass 0x007CE040);   <- MULTIPASS

  ── SOFTWARE-VP LEG   (bSW && render->m_bSoftwareVP) ──
     (d') srcVB  = 0x007C3ED0(pkData, bOptimize=0)    // must stay lockable
     (e') destVB = NiD3DTexturePipelineManager::ProcessVerticesSW  0x007D0170
     (f') same do/while draw loop, but with destVB (XYZRHW)
     (g') 0x007CFD30                  reset the per-draw stage cache
```

### 5.1 `NiD3DRender::GetVertexBufferForGeometry` — 0x007C3ED0 — the geometry VB cache

`NiD3DRender+0xCC` is an embedded `NiTPointerMap` (vtable `+0xCC`, count `+0xD0`, hashsize `+0xD4`
= **0x25 = 37**, table `+0xD8` = `NiAlloc(0x94)` = 37 bucket heads). It is **keyed by the 16-bit id at
`NiGeometryData+0x30`**. The value is a **12-byte VB chip**:

```c
chip +0x00  IDirect3DVertexBuffer7*  pVB
     +0x04  u16                      usStamp      // last-seen pkData revision
     +0x08  u8                       bOptimized
```

Decision logic:

- `usStamp != *(u16*)(pkData+0x32)` — the geometry's revision counter moved →
  **repack**: `pVB = PackVertexBuffer(pkData, oldVB)`, release the old one if a different VB comes
  back, update the stamp.
- fresh + `bOptimize` + revision == 0 → `pVB->vtbl[0x1C] Optimize(device, 0)`, set `bOptimized`.
- `!bOptimize` but the chip **is** optimized → discard and repack unoptimized. (An optimized D3D7 VB
  cannot be used as a `ProcessVertices` source — this is why the software-VP leg passes
  `bOptimize=0`.)
- miss → pack + `NiAlloc(0xC)` a new chip, link it into the map.

> **The revision stamp is the entire cache-invalidation mechanism.** Anything that mutates a
> `NiGeometryData`'s vertices without bumping `+0x32` will render stale geometry forever.

### 5.2 `NiD3DGeometryGroupManager::PackVertexBuffer` — 0x007CB8E0

```
FVF  = D3DFVF_XYZ     (0x002)                                        stride 12
     | D3DFVF_NORMAL  (0x010)  if pkData->m_pkNormal (+0x24)         stride 24, normal @ +0x0C
     | D3DFVF_DIFFUSE (0x040)  if pkData->m_pkColor  (+0x28)         stride += 4
     | (nTex << 8)             nTex = *(u16*)(pkData+0x0A), clamp 8  stride += nTex * 8
```

1. If a `pkExisting` VB was handed in → `GetVertexBufferDesc` (VB vtbl `+0x18`) and reuse it **iff**
   `!(dwCaps & D3DVBCAPS_OPTIMIZED)` **&&** `dwFVF == FVF` **&&** `dwNumVertices == count`.
2. Otherwise `IDirect3D7::CreateVertexBuffer` (D3D7 vtbl `+0x14`) with `desc.dwCaps = mgr->m_dwVBCaps`.
3. `pVB->Lock(0x2021, &pData, NULL)` (VB vtbl `+0x0C`) — `0x2021` = `DDLOCK_WAIT | WRITEONLY | DISCARDCONTENTS`.
4. Interleave, stride-walking: position (3 floats) at 0; normal (3 floats) at 0x0C; diffuse packed
   as `D3DCOLOR_ARGB` from a 4-float `NiColorA` (**`(int)(f * 255.0f)` — round, not truncate**);
   then `nTex` UV pairs, 8 bytes each, source fetched per-set via `0x007ECF00`.
5. `pVB->Unlock()` (VB vtbl `+0x10`). Return NULL + Release on failure — but **never** release the
   caller's `pkExisting`.

### 5.3 `GetSharedVertexBuffer` — 0x007CB570 — the per-FVF double-buffered dynamic pool

`m_kVBCache` (manager `+0x0C`) maps **FVF → VBSet**. `VBSet` is 0x2C bytes:

```c
VBSet +0x00  IDirect3DVertexBuffer7*  pVB[0]
      +0x04  IDirect3DVertexBuffer7*  pVB[1]
      +0x08  D3DVERTEXBUFFERDESC      desc[0]     // dwSize, dwCaps, dwFVF, dwNumVertices
      +0x18  D3DVERTEXBUFFERDESC      desc[1]
      +0x28  BYTE                     ucCurrent   // 0/1
```

Returns `pVB[ucCurrent]`, then flips `ucCurrent`. This is the standard trick to avoid `Lock`ing a
buffer the GPU is still reading. **Grow-only**: if `desc[i].dwNumVertices < requested`, the VB is
Released and `dwNumVertices` raised so the next call re-creates it.

### 5.4 The software-T&L leg — `ProcessVerticesSW` 0x007D0170

```c
destVB = GetSharedVertexBuffer( ((nTex & 0xF) << 8) | 0xC4, dwNumVerts );
       // 0xC4 = D3DFVF_XYZRHW(0x04) | D3DFVF_DIFFUSE(0x40) | D3DFVF_SPECULAR(0x80)
destVB->vtbl[0x14] ProcessVertices(
    dwVertexOp  = D3DVOP_TRANSFORM(0x1)
                | (bLighting ? D3DVOP_LIGHT(0x400) : 0)
                | (bClip     ? D3DVOP_CLIP (0x4)   : 0),
    dwDestIndex = 0, dwCount = dwNumVerts,
    lpSrcBuffer = srcVB, dwSrcIndex = 0, lpD3DDevice = *this, dwFlags = 0);
```

`XYZRHW|DIFFUSE|SPECULAR` is exactly what D3D7 `ProcessVertices` emits — that is *why* the shared
pool exists. It also rewrites `D3DTSS_TEXCOORDINDEX` per stage so the emitted texcoord sets line up.

### 5.5 The quad / sprite / particle route

`NiD3DRender::RenderParticles` (`0x007C1E10`) calls **both** `GetSharedVertexBuffer` (`0x007CB570`)
and **`GetQuadIndexBuffer`** (`0x007CBBE0`), then issues
`DrawIndexedPrimitiveVB(D3DPT_TRIANGLELIST /*4*/, vb, 0, nVerts, indices, nQuads*6, 0)`.
`GetQuadIndexBuffer` emits `{4i+0, 4i+1, 4i+2, 4i+0, 4i+2, 4i+3}` per quad — an independent
confirmation of the quad reading.

### 5.6 The corrected `IDirect3DVertexBuffer7` vtable

The recon brief had this wrong and it is a live trap: mislabelling `+0x14` as `Optimize` turns
`ProcessVertices` into a no-op in your head.

| Offset | Method | Proof |
|---|---|---|
| `+0x08` | `Release` | |
| `+0x0C` | **`Lock`** | called with `(0x2021, &pData, NULL)` |
| `+0x10` | **`Unlock`** | 1 arg, paired with the Lock |
| `+0x14` | **`ProcessVertices`** | `0x007D0170` calls it with **7 args** |
| `+0x18` | **`GetVertexBufferDesc`** | `0x007CB8E0` passes a struct whose first dword is `0x10` = `sizeof(D3DVERTEXBUFFERDESC)` |
| `+0x1C` | **`Optimize`** | `0x007C3ED0` calls it with `(pDevice, 0)` |
| `+0x20` | `ProcessVerticesStrided` | unused in this binary |

`IDirect3D7::CreateVertexBuffer` at `+0x14` is confirmed correct.

---

## 6. Class inventory

Consolidated across S2–S6. `sizeof` is the `NiAlloc` argument in the factory. Slot counts are bounded
by the next known vtable start (NI vtables are contiguous in `.rdata` with **no padding**, so you
cannot find boundaries by scanning for gaps).

### 6.1 Core object / scene graph (S4)

| Class | Vtable VA | Slots | ms_RTTI | Ctor | sizeof |
|---|---|---|---|---|---|
| NiObject | `0x00898B94` | 12 | `0x009A1468` | `0x007D87A0` | 0x08 |
| NiExtraData | `0x00898BC4` | 13 | `0x009A14A8` | `0x007D91C0` | — |
| NiTimeController | `0x00898BF8` | 20 | `0x009A14E0` | `0x007D9B60` | — |
| NiObjectNET | `0x00898C48` | 12 | `0x009A1500` | `0x007DAC80` | 0x14 |
| **NiAVObject** | `0x00898CA8` *(S4)* / `0x008984E8` *(S6)* — **see §15.2** | 39 | `0x009A1578` | `0x007DC0C0` | — |
| NiRawImageData | `0x00898D44` | 12–13 | `0x009A15D0` | inlined | 0x24 |
| NiImage | `0x00898D78` | 14 | `0x009A1648` | `0x007E12F0` | ~0x30 |
| NiDynamicEffect | `0x00898DB0` | 40 | `0x009A16C8` | `0x007E2200` | ~0x120 |
| **NiRender** | `0x00898E50` | **55** | `0x009A1720` | `0x007E2C40` | — |
| **NiNode** | `0x00898F2C` (+6-slot secondary `0x00898FDC`) | **44** | `0x009A1870` | `0x007E37C0` | **0xE8** |
| NiScreenPolygon | `0x00898FF4` | 13 | `0x009A18D0` | `0x007E6A40` | 0x1C |
| **NiCamera** | `0x0089902C` | 41 | `0x009A1908` | `0x007E7AF0` | **0x224** |
| **NiAccumulator** *(abstract)* | `0x0088D2A0` | 15 | `0x009A1490` | `0x007D8EC0` | 0x0C |
| NiClusterAccumulator | `0x008990DC` | 15 | `0x009A1960` | — | — |

> `NiObjectNET` adds **zero** virtuals over `NiObject`. `NiScreenPolygon` derives from **`NiObject`**,
> not `NiAVObject` (its ctor calls `NiObject_ctor` directly).

### 6.2 D3D backend (S1/S2/S3)

| Class | Vtable VA | Slots | Ctor | Factory | sizeof |
|---|---|---|---|---|---|
| **NiD3DRender** | `0x00898984` | **55** | `0x007BFE40` | `0x007C09C0` | **0x2AC** |
| `NiTPointerMap<u16, NiD3DGeomData*>` (embedded @ render+0xCC) | `0x00898A60` | 5 | — | — | 0x10 |
| `NiTPrimitiveArray<NiD3DFrameBuffer*>` (embedded @ render+0x1C) | `0x00898A74` | 1 | — | — | 0x18 |
| **NiDDImage** *(a.k.a. "NiD3DImage")* | `0x00898A7C` | 12 | `0x007C6490` | via `DAT_009A1694` | **0x5C** |
| **NiDDBufferImage** | `0x00898AB4` | 12 | — | — | — |
| **NiD3DFrameBuffer** | *(non-polymorphic)* | — | `0x007C9CE0` | `0x007C9E50` | **0xC8** |
| **NiD3DGeometryGroupManager** | *(non-polymorphic)* | — | `0x007CB2C0` | built inline by the pipeline mgr | **0x2C** |
| **NiD3DTexturePipelineManager** | `0x00888A08` | — | `0x007CBE60` | `0x007CCD10` | **0x1D90** |
| **NiD3DRenderStateManager** | *(none seen)* | — | `0x007D1FF0` | `0x007D2230` | **0x1E8** |
| NiTextureManager *(abstract)* | `0x00898B34` | 9 (7 purecall) | `0x007D45E0` | — | — |
| **NiD3DTextureManager** | `0x00898B58` | 9 | `0x007D4B90` | `0x007D5080` | **0xF8** |
| NiPixelFormat | *(non-polymorphic)* | — | `0x007CAF40` | — | 0x28 |

> **Chain of custody for a vertex buffer:**
> `NiD3DRender → NiD3DTexturePipelineManager → NiD3DGeometryGroupManager → VBSet → IDirect3DVertexBuffer7`.
> The pipeline manager *owns* the geometry-group manager at `pipelineMgr+0x1D88`. A headless build
> must either construct both or stub the whole chain.

### 6.3 Properties (S5) — 16 classes, all 14 slots, `GetType` = slot 12

| Class | Vtable VA | sizeof | Factory | GetType |
|---|---|---|---|---|
| **NiProperty** *(abstract)* | `0x00888B0C` *(S5)* — **see §15.3** | 0x18 | `0x007DBCC0` | purecall |
| NiAlphaProperty | `0x00888A08` | 0x1C | `0x007EC3C0` | 0 |
| NiCorrectionProperty | `0x008999D4` | 0x18 | `0x007F97D0` | 1 |
| NiFogProperty | `0x00888998` | 0x28 | `0x007FDC70` | 2 |
| NiMaterialProperty | `0x00899EF8` | 0x58 | `0x00800AE0` | 3 *(forced by elimination)* |
| NiShadeProperty | `0x00899F80` | 0x18 | `0x00804400` | 4 |
| NiTextureModeProperty | `0x008896CC` | 0x1C | `0x00801490` | 5 |
| NiTextureProperty | `0x0089A288` | 0x1C | `0x0080A390` | 6 |
| NiTransparentProperty | `0x0089A2C4` | 0x1C | `0x0080AC60` | 7 |
| NiWireframeProperty | `0x00888960` | 0x18 | `0x00810A80` | 8 |
| NiZBufferProperty | `0x00888A40` | 0x18 | `0x008111A0` | 9 |
| NiDitherProperty | `0x008889D0` | 0x18 | `0x007FA760` | 10 |
| NiVertexColorProperty | `0x00889694` | 0x20 | `0x0080FA30` | 11 |
| NiSpecularProperty | `0x008949E4` | 0x18 | `0x00806720` | 12 |
| NiMultiTextureProperty | `0x00899F38` | 0x34 | `0x00802630` | 13 |
| NiStencilProperty | `0x0089A178` | 0x34 | `0x00807930` | 14 |

The `PropertyType` enum is 0..9 **alphabetical** (ALPHA, CORRECTION, FOG, MATERIAL, SHADE,
TEXTUREMODE, TEXTURE, TRANSPARENT, WIREFRAME, ZBUFFER) with 10..14 appended by a later NI revision
(DITHER, VERTEXCOLOR, SPECULAR, MULTITEXTURE, STENCIL).

**Where properties are applied — an honest negative result.** S5 scanned every
`call dword ptr [reg+0x50]` (= `IDirect3DDevice7::SetRenderState`) in the whole `.text`. **There is
not a single call site inside the NI D3D renderer block with a constant state ID.** All 32
constant-ID sites are in *game* code (`0x0040xxxx`–`0x0049xxxx`). The renderer maintains a
**cached/deferred render-state table** and flushes it with dynamic `(state, value)` pairs — the flush
lives in `NiD3DRenderStateManager` (`0x007D1950` / `0x007D26F0` / `0x007D2460` / `0x007D2B50`,
none of which are individually pinned yet). Correspondingly, the alpha bitfield masks
(`and reg, 0x1E0` / `0x1C00`) appear **nowhere** in the binary.

### 6.4 Lights and effects (S5) — 40 slots, `GetEffectType` = slot 39

| Class | Vtable VA | sizeof | Ctor / Factory | GetEffectType |
|---|---|---|---|---|
| **NiDynamicEffect** *(abstract)* | `0x00898DB0` | ~0x120 | `0x007E2200` | purecall |
| **NiLight** *(abstract)* | `0x00899448` | 0x148 | `0x007F37A0` | purecall |
| NiAmbientLight | `0x008994E8` | 0x148 | `0x007F4130` | 0 |
| NiDirectionalLight | `0x00899A10` | 0x154 | `0x007F9FB0` | 1 |
| NiPointLight | `0x008898B0` | 0x154 | `0x00803AD0` | 2 |
| NiSpotLight *(: NiPointLight)* | `0x0089A0D4` | 0x168 | `0x00806F10` | 3 |
| NiTextureEffect | `0x0089A1E4` | 0x1C0 | `0x00808BB0` / `0x00809120` | 4 *(inferred)* |

Lights feed `IDirect3DDevice7::SetLight` (D3DLIGHT7) — **118 call sites**.
`NiMaterialProperty` feeds `SetMaterial` (D3DMATERIAL7) — **24 call sites**.
`NiTextureModeProperty` / `NiMultiTextureProperty` feed `SetTextureStageState` — **105 call sites**.

### 6.5 Geometry, nodes, particles (S6)

| Class | Vtable VA | Factory | Base ctor | sizeof | Slots |
|---|---|---|---|---|---|
| NiGeometry *(abstract)* | `0x00899164` | `0x007EE6B0` | — | — | 46 |
| NiGeometryData *(abstract)* | `0x00899124` | `0x007ED190` | — | — | 16 |
| NiTriBasedGeom *(abstract)* | `0x00899264` | `0x007F0D50` | — | — | 49 |
| **NiTriShape** | `0x00899374` | `0x007F31F0` | `0x007EF260` | **0xE4** | 51 |
| NiTriShapeData | `0x00899328` | `0x007F1860` | `0x007EECB0` | 0x48 | 19 |
| NiTriStrips | `0x0089A624` | `0x0080F220` | `0x007EF260` | 0xE4 | 51 |
| NiTriStrip | `0x0089A510` | `0x0080DF90` | `0x007EF260` | 0xE4 | 50 |
| NiTriangles | `0x0089A34C` | `0x0080BDE0` | `0x007EF260` | 0xE4 | 50 |
| NiLines | `0x00899D84` | `0x007FEC90` | `0x007EDD10` | 0xE0 | 47 |
| NiEnvMappedTriShape | `0x00899B04` | `0x007FB610` | `0x007F20F0` | 0xE4 | 52 |
| NiScreenPolygon | `0x00898FF4` | `0x007E6ED0` | `0x007D87A0` | 0x1C | 13 |
| **NiBillboardNode** | **`0x0088CD48`** | `0x007F6CF0` | `0x007E37C0` | 0xEC | 44 |
| NiSortAdjustNode | `0x0089A01C` | `0x00805E40` | `0x007E37C0` | 0xF0 | 46 |
| NiLODNode | `0x00899E40` | `0x007FFD00` | `0x007FBC30` | 0x138 | 46 |
| NiSwitchNode | `0x00899BD4` | `0x007FC850` | `0x007E37C0` | 0x120 | 45 |
| NiBSPNode | `0x0089986C` | `0x007F8590` | `0x007E37C0` | 0x108 | 45 |
| **NiParticles** | `0x008995D8` | `0x007F52D0` | `0x007EF260` | 0xE4 | 50 |
| NiParticlesData | `0x0089958C` | `0x007F4830` | `0x007EECB0` | 0x44 | 19 |
| NiAutoNormalParticles | `0x008996EC` | `0x007F60F0` | `0x007F4FF0` | 0xE4 | 51 |
| **NiParticleSystemController** | `0x00898790` | `0x007B2320` | `0x007AEB70` | **0x150** | 21 |
| NiGravity | `0x00898348` | `0x0079ECD0` | `0x0079E810` | 0x48 | 15 |
| NiParticleBomb | `0x008983C8` | `0x0079F760` | `0x0079F260` | 0x54 | 16 |
| NiPlanarCollider | `0x00898448` | `0x007A0FC0` | `0x007A0820` | 0x80 | 15 |
| NiSphericalCollider | `0x00898408` | `0x007A02E0` | `0x0079FD50` | 0x38 | 16 |

> **`NiBillboardNode`'s vtable is at `0x0088CD48`** — outside the `0x898xxx` band, interleaved with
> game-class vtables. **NI vtables are not confined to `0x00898000+`.** Any address-window filter
> silently loses classes. S6 built a class→vtable oracle instead (see [§11.3](#113-the-detection-oracle))
> and located **101 NI vtables** and **119 `ms_RTTI` objects** binary-wide — a reusable artifact.

### 6.6 TG UI classes (S7)

| Class | Vtable | Slots | sizeof |
|---|---|---|---|
| `TGUIObject` | `0x00897D5C` | 64 (ends at +0xFC) | — |
| `TGPane` | `0x00897C14` | 82 (ends at +0x144) | 0x4C |
| `TGIcon` | `0x00897530` | 64 (adds **no** virtuals over TGUIObject) | 0x50 |
| `TGFrame` | `0x00896C10` | 64 (+ a 2nd vtable at object `+0x30`) | — |
| `TGRootPane` | `0x00897A8C` | 82 | — |
| `TGParagraph` | `0x00896E60` | 94 (ends at +0x174) | 0x94 |
| `TGPrompt` | `0x008973B8` | 94 | — |
| `TGConsole` | `0x00897270` | 82 | — |
| `TGWindow` | `0x00892AA4` | 83 | — |
| `TGFrameWindow` | `0x00896D14` | 83 | — |
| `TGDialogWindow` | `0x00896FD8` | 83 | — |
| `TGStringDialog` | `0x00897124` | 83 | — |
| `TGButtonBase` | `0x00897630` | 90 | — |
| `TGButton` | `0x00897798` | 93 | — |
| `TGTextButton` | `0x0089790C` | 96 | — |

Key `TGUIObject` slots (all SWIG-proven):
`+0xAC` `IsCompletelyVisible` = `(flags>>10)&1` · `+0xD0` `SetUseParentBatch` · `+0xD8`
`SetBatchChildPolys` · `+0xE8` `Layout` · `+0xEC` `UpdateCompletelyVisible` · `+0xF0`
`PurgeRenderData` · **`+0xFC` `Render(NiRender*)`**.

---

## 7. Key struct layouts

### 7.1 `NiD3DRender` — sizeof 0x2AC (ctor `0x007BFE40`, dtor `0x007C0EA0`, setup `0x007C3480`)

| Offset | Size | Field |
|---|---|---|
| `0x000` | 4 | vtable = `0x00898984` |
| `0x004`–`0x013` | 16 | NiObject/NiRender base — **`+0x08` = `NiAccumulator*`** |
| `0x014` | 4 | **`IDirect3D7*`** — `QueryInterface(GUID @0x0089DCC0)` in `0x007C09C0` |
| `0x018` | 4 | **`IDirect3DDevice7*`** — every `SetTransform`/`Clear`/`BeginScene` uses it |
| `0x01C` | 0x18 | `NiTPrimitiveArray<NiD3DFrameBuffer*>` (vtable `0x00898A74`) |
| `0x034` | 4 | **`NiD3DFrameBuffer*`** (current) |
| `0x038` | 0x20 | DDPIXELFORMAT — Z-buffer candidate 0 |
| `0x058` | 0x20 | DDPIXELFORMAT — Z-buffer candidate 1 |
| `0x078` | 0x20 | DDPIXELFORMAT — Z-buffer candidate 2 |
| `0x098` | 0x20 | DDPIXELFORMAT — **chosen** Z format (`+0x09C & 0x4000` = `DDPF_STENCILBUFFER` → caps bit `0x80`) |
| `0x0B8` | 4 | **render-state manager\*** (`0x007D2230`) |
| `0x0BC` | 4 | **shader / lighting manager\*** (`0x007CCD10`) |
| `0x0C0` | 4 | **light manager\*** (`0x007D11A0`, `NiAlloc(0x44)`) |
| `0x0C4` | 4 | **texture manager\*** (`0x007D4950`) |
| `0x0C8` | 4 | **`NiD3DGeometryGroupManager*`** (`NiAlloc(0x2C)`) |
| `0x0CC` | 0x10 | **`NiTPointerMap<u16, NiD3DGeomData*>`** — the cached-geometry map (vtable `0x00898A60`) |
| ↳ `0x0D0` | 4 | `m_uiCount` |
| ↳ `0x0D4` | 4 | **`m_uiHashSize` = 0x25 (37)** |
| ↳ `0x0D8` | 4 | **`m_ppkHashTable` = `NiAlloc(0x94)`** — 37 bucket heads |
| `0x0DC` | 0xC | cached world Right (`NiPoint3`) |
| `0x0E8` | 0xC | cached world Up |
| `0x0F4` | 0xC | cached **scaled** Right — particle billboarding |
| `0x100` | 0xC | cached **scaled** Up |
| `0x10C` | 0x30 | current **world transform** (NiMatrix3 0x24 + NiPoint3 0xC) |
| `0x134` | 4 | frustum **near** (default `0.1f`) |
| `0x138` | 4 | **far − near** (default `100.0f`) |
| `0x13C` | 0x40 | **D3DMATRIX — VIEW** |
| `0x17C` | 0x40 | **D3DMATRIX — PROJECTION** |
| `0x1BC` | 0x40 | D3DMATRIX — screen-space ortho **A** |
| `0x1FC` | 0x40 | D3DMATRIX — **identity** (screen-space VIEW/WORLD) |
| `0x23C` | 0x40 | D3DMATRIX — screen-space ortho **B** |
| `0x27C` | 0x18 | **D3DVIEWPORT7** `{0, 0, 1, 1, 0, 1}` |
| `0x294` | 1 | bool, set by slot 52 |
| `0x298` | 4 | **background D3DCOLOR** |
| `0x29C` | 4 | **stencil clear value** |
| `0x2A0` | 1 | bool |
| `0x2A1` | 1 | **`m_bSoftwareVertexProcessing`** — selects the SW-VP leg in the draw terminal |
| `0x2A4` | 4 | **renderer caps bitfield** (§4.1) |
| `0x2A8` | 1 | **in-scene flag** — set by `BeginScene`, cleared by `EndScene`; gates every `Render*` slot |

> `>97%` of the 0x2AC bytes are attributed (every field the ctor / dtor / device-setup touches).

**The "render-state cache at +0xD8" from the recon brief does not exist.** `0x25` is not a count, it
is a **prime hash-table size (37)**; the `0x94` bytes are 37 bucket heads. The dtor's own log strings
name the map: `"(Shutdown): Destroying cached geometry"` → `"(Shutdown): Finished destroying cached
geometry"`, and if a value's COM release returns a nonzero refcount it logs
`"(Shutdown): Vertex buffer has ex[isting references]"`. The **actual** render-state cache is a
separate object at `this+0xB8`.

### 7.2 `NiCamera` — sizeof 0x224 (ctor `0x007E7AF0`)

| Offset | Type | Field |
|---|---|---|
| `0x000`–`0x0C7` | | **NiAVObject base** |
| `0x014` | byte | flags — **bit0 = AppCulled, bit3 = Visible** |
| `0x01C` | NiBound | `m_kWorldBound` `{cx,cy,cz,r}` — read by `Cull` via slot 13 (`lea eax,[ecx+0x1C]`) |
| `0x088` | NiPoint3 | world translate |
| `0x114` | NiPoint3 | `m_kWorldLocation` — **`SetCameraData` arg 1** |
| `0x120` | NiPoint3 | `m_kWorldRight` — arg 2 |
| `0x12C` | NiPoint3 | `m_kWorldUp` — arg 3 |
| `0x138` | NiPoint3 | `m_kWorldDirection` — arg 4 |
| `0x144` | NiFrustum | `m_kViewFrustum` `{l,r,t,b,n,f}` — ctor `-0.5, +0.5, +0.5, -0.5, 1.0, 2.0` (the NI default) |
| `0x15C` | NiRect\<float\> | `m_kPort` `{l,r,t,b}` — ctor `0.0, 1.0, 1.0, 0.0`; also `BeginFrame`'s arg |
| `0x16C` | `NiNode*` | **`m_spScene`** — refcounted; `RenderScene` traverses it |
| `0x170` | | `NiTObjectArray<NiScreenPolygon*> m_kScreenPolygons` (vtable `0x008990CC`) |
| `0x17C` | uint | ↳ `m_uiSize` — the screen-polygon loop bound |
| **`0x188`** | **`NiRender*`** | **`m_spRenderer`** — written by `UtopiaModule::CreateRenderer 0x00438290`; Released in the dtor |
| `0x18C` | | `NiTObjectArray<NiPlane*> m_kFrustumPlanePtrs` (vtable `0x008990C8`) |
| `0x190` | `NiPlane**` | ↳ `m_pBase` — indexed by `Cull` as `planes[i]` |
| **`0x1A4`** | uint | **`m_uiPlaneCount` = 6** — the plane loop bound in `Cull` |
| **`0x1A8`** | NiPlane[6] | **`m_akFrustumPlanes`** — 6 × 16 bytes |
| **`0x208`** | uint[4] | **`m_auiPlaneMask`** — the 128-bit hierarchical-culling mask |
| `0x218` | ptr | `NiAlloc(0x18)` — **unresolved** |
| `0x21C` | uint | 6 — **unresolved** (a second plane count?) |
| `0x220` | float | `1.0f` — **unresolved** (LOD adjust / aspect?) |
| **`0x224`** | | **`sizeof`** — confirmed three ways: last ctor write is `+0x220`; `NiAlloc(0x224)` in `UtopiaModule::CreateRenderer`; `NiAlloc(0x224)` in `NiApplication_CreateCamera` |

`NiCamera::SetViewFrustum` = `0x007DC5C0` (called immediately before every `RenderScene` in the
split-Z paths).

### 7.3 `NiNode` — sizeof 0xE8 (ctor `0x007E37C0`)

```
0x000..0x0C7   NiAVObject base
0x0C8          vptr -> 0x00898FDC       (the embedded m_kChildren array)
0x0CC          NiAVObject** m_pBase
0x0D0          uint m_uiMaxSize   (ctor: 1)
0x0D4          uint m_uiSize      <-- the loop bound in NiNode::Draw
0x0D8          uint m_uiCount
0x0DC          uint m_uiGrowBy    (ctor: 1)
0x0E0, 0x0E4   0
```

The ctor also does `flags(+0x14) |= 8` — that is the bit slot 26 (`IsVisible`) reads.

**`NiNode` vtable slots 39–43** (new over `NiAVObject`):
`+0x9C AttachChild` `0x007E39B0` · `+0xA0 DetachChild` `0x007E3B30` · `+0xA4 DetachChildAt`
`0x007E3A30` · `+0xA8 SetAt` `0x007E3C50` · `+0xAC` `0x007E4150`.

### 7.4 `NiD3DGeometryGroupManager` — sizeof 0x2C (ctor `0x007CB2C0`)

```c
+0x00  IDirect3D7*        m_pkD3D          // AddRef'd; via device->GetDirect3D (vtbl+0x1C)
+0x04  IDirect3DDevice7*  m_pkD3DDevice    // AddRef'd
+0x08  DWORD              m_dwVBCaps       // D3DVBCAPS_WRITEONLY (0x10000)
                                           // | D3DVBCAPS_SYSTEMMEMORY (0x800)
+0x0C  NiTPointerMap<DWORD /*FVF*/, VBSet*> m_kVBCache   // vtable 0x00898AEC, 37 buckets
+0x1C  uint     m_uiScratchIndexCapacity
+0x20  ushort*  m_pusScratchIndices
+0x24  uint     m_uiQuadIndexCapacity      // counted in INDICES (= numQuads * 6)
+0x28  ushort*  m_pusQuadIndices
```

> The ctor decompiles as taking one argument; it actually takes **three**
> (`IDirect3D7*, IDirect3DDevice7*, bool`). The tell is the two identical `AddRef` lines on
> `param_1` — Ghidra collapsed two distinct COM pointers into one variable. This is a known
> failure mode in this codebase; see the project's standing lesson about duplicated virtual-call
> lines in `docs/guides/reading-decompiled-code.md`.

### 7.5 `NiD3DFrameBuffer` — sizeof 0xC8 (ctor `0x007C9CE0`)

| Off | Type | Meaning |
|---|---|---|
| `+0x00` | `DDrawDevice*` | owning device |
| `+0x04` | uint | flags; **bit `0x20` = the Z-buffer came attached to the flip chain (do not delete)** |
| `+0x08` | int | **mode: 0 = windowed, 1 = fullscreen, 2 = offscreen** |
| `+0x0C` | `NiRefObject*` | engine wrapper for the front buffer |
| `+0x10` | `NiRefObject*` | engine wrapper for the back buffer |
| `+0x14` | `IDirectDrawSurface7*` | front / primary surface |
| `+0x18` | `IDirectDrawSurface7*` | back buffer |
| `+0x1C` | `IDirectDrawSurface7*` | Z buffer |
| `+0x20` | `NiPixelFormat` | embedded, 0x24 bytes (`+0x38..+0x3b` = R/G/B/A bit depths, default 8,8,8,8) |
| `+0x44` | int | pixel-format ID from the global registry |
| `+0x48` | int | **height** *(S1)* — see the note below |
| `+0x4C` | int | **width** *(S1)* |
| `+0x50` | ptr | COM object, Released in `_ReleaseSurfaces` (palette?) |
| `+0x54` | `IDirectDrawClipper*` | clipper |
| `+0x58` | HWND | target window (windowed mode) |
| `+0x5C` | BYTE | flipped-at-least-once |
| `+0x60` | DDBLTFX | 100 bytes; the `Blt` FX used by the windowed present |
| `+0xC4` | int | 1 |

> **Field-name collision, flagged not resolved.** S1's framebuffer ctor analysis labels `+0x48` =
> height and `+0x4C` = width. S2's renderer vtable analysis has slot 19 `GetHeight()` → `fb+0x4C` and
> slot 20 `GetWidth()` → `fb+0x48` — i.e. the **opposite** assignment. One of the two is transposed.
> The consequence is cosmetic for most readers but **not** for anyone computing an aspect ratio.
> Confidence on both: the addresses are certain, the names are swapped in one of them.

### 7.6 `NiGeometryData` — the fields the draw path uses

```c
+0x0A  u16        m_usNumTexCoordSets   // clamped to 8 everywhere
+0x20  NiPoint3*  m_pkVertex
+0x24  NiPoint3*  m_pkNormal
+0x28  NiColorA*  m_pkColor             // 4 floats, packed to D3DCOLOR_ARGB
+0x30  u16        id                    // <- the VB-cache key
+0x32  u16        revision              // <- the VB-cache invalidation stamp
vtbl+0x34         GetVertexCount()      // only the low 16 bits are used
```

Also: **`NiGeometry+0xE0` = a cached renderer-side data object.** `NiTriBasedGeom::PurgeRendererData`
(`0x007F0090`, vtable slot 24) releases it via `obj->vtable[0](1)` — **a deleting destructor at slot
0**, which means the object is a **plain MSVC class, not an NiObject** (NiObject's dtor is slot 10).
It is therefore backend-owned. **Nobody found its writer** — see [§13.1](#131-the-nigeometry0xe0-writer--the-s3s6-seam).

---

## 8. The 2D / HUD / font path

### 8.1 A font is an icon group

**There is no glyph rasteriser in Bridge Commander.** Text is rendered exactly the way HUD icons are.

1. **`TGFontGroup` derives from `TGIconGroup`.** Proof: the Ghidra SWIG pre-comment on
   `swig_TGFontGroup_MapChar` reads `class=TGFontGroup … ancestors: TGIconGroup`. A font is a
   **texture atlas plus a table of sub-rects**, one sub-rect per glyph.
2. `TGFontManager` (`0x00734810`–`0x00735400`) owns the named font groups: `RegisterFont`
   (`0x00734A30`), `CreateFontGroup` (`0x00734DB0`), `AddFontGroup` (`0x00734E20`),
   `GetFontGroup`/`GetDefaultFont` (`0x00734F70`), `SetDefaultFont` (`0x00734F10`), `Purge`
   (`0x00735150`), `RemoveGroup` (`0x00735280`).
3. `TGIconGroup::LoadIconTexture` (`0x0072BFE0`) loads the atlas; `GetIconPixelWidth/Height`
   (`0x0072C7E0`/`0x0072C840`) and `GetIconScreenWidth/Height` (`0x0072C8A0`/`0x0072C910`) give the
   sub-rect metrics. `TGFontGroup` adds spacing metrics on top.
4. **`TGFontGroup::MapChar` (`0x00744540`)** is a hash-map lookup: `char → glyph index`.
   (`bucket = this->+0x0C->vt[4](ch); walk chain; compare via ->vt[8]`.)
5. `TGParagraph` (a `TGPane`) holds `TGFontGroup*` at **`+0x4C`**, the char count at **`+0x64`**, the
   cursor at **`+0x68`**, and **an array of one poly-slot handle per character at `+0x7C`**
   (`NiRealloc`'d in `InsertChar`).
6. **`TGParagraph::Layout` (`0x007321A0`, undefined in Ghidra)** walks the string and writes each
   glyph's quad **directly into the paragraph's own batched `NiTriShape`**, recording the slot in
   `+0x7C[i]`. **Glyphs are not child panes**; they are quads in one batched shape.
7. Draw: `TGPane::Render` → `TGUIObject::Render` → **one `DrawIndexedPrimitive` for the whole
   paragraph**. That is *why* the batching flags exist.
8. Teardown: `TGParagraph::PurgeRenderData` (`+0xF0`, `0x00731ED0`) frees every glyph slot via
   `TGUIPolySlot_Release` (`0x00748950`).

### 8.1.1 The batching system

`SetBatchChildPolys` (vt `+0xD8`) and `SetUseParentBatch` (vt `+0xD0`) let many UI objects share
**one** `NiTriShape`. Each object owns a `[usFirstIndex, usFirstIndex + usQuadCount)` sub-range of the
shared vertex/index buffers.

Poly-slot node (`TGUIObject+0x2C`, a singly-linked list):

| Off | Field |
|---|---|
| `+0x00` | `Node* next` |
| `+0x08` | `NiTriShape* pShape` |
| `+0x10` | `short usQuadCount` |
| `+0x14` | `short usFirstIndex` |

A child carrying flag `0x80` (`UseParentBatch`) is **skipped** by `TGPane::Render` because its quads
are already inside the parent's shape and were drawn by the parent's `TGUIObject::Render`. The slot
release/compaction helper is `TGUIPolySlot_Release` (`0x00748950`), which walks the shared
`NiTriShapeData` (`+0x20`/`+0x28`/`+0x2C` = the vertex/UV/colour arrays) and compacts.

`TGPane::Render` iterates children **tail → head**, so the *first* child (the front of the Z order) is
drawn **last**, i.e. on top. Consistent with `MoveToFront` / `MoveTowardsFront` / `MoveToBack`.

### 8.2 `SetClass::RenderWithCamera` — the "three passes" that aren't

`0x004107D0`, `__thiscall(SetClass* this, NiCamera* pCam, char bLockSurface, char bPresent, char bDrawOverlay)`.

The recon brief saw three `BeginFrame`/`RenderScene` pairs and read it as three passes. It is not.
There are **TWO parallel implementations of the SAME split-Z logic**, and each has three call sites
of which **at most two execute per frame**:

| Path | Non-split (1 pass) | Split FAR pass | Split NEAR pass |
|---|---|---|---|
| **(A) via `TGRenderManager`** (`this = DAT_0097E91C`) | `FUN_004E0C50` @ `0x00411ACA` | @ `0x00411B72` | @ `0x00411C53` |
| **(B) direct `NiCamera`** | `BeginFrame 0x00411E1F` + `RenderScene 0x00411E55` | `RenderScene 0x00411F66` | `BeginFrame 0x004120D3` + `RenderScene 0x0041212D` |

**`FUN_004E0C50` = `TGRenderManager::RenderSceneWithOwnAccumulator(NiCamera*, bool bClearColor)`** —
**not** a picture-in-picture and **not** a targeting viewscreen:

```c
NiRender*      pR    = this->+0x08;
NiAccumulator* saved = pR->+0x08;                    // addref
pR->+0x08 = this->+0x50;                             // install TGRenderManager's OWN sorter
if (bClearColor) pR->vt[+0x60](&DAT_009A2800);       // SetBackgroundColor
NiCamera::BeginFrame (pCam, bClearColor ? 5 : 4);    // 4 = clear Z, 5 = clear Z + colour
NiCamera::RenderScene(pCam);
pR->+0x08 = saved;                                   // restore
```

`this` is **always** the singleton `DAT_0097E91C` (`MOV ECX,[0x97E91C]` at all three call sites) —
Ghidra collapsed two object pointers, which is why the decompiler output looked confused.

**Split-Z mechanics** (identical in both paths): `near = far / DAT_00978568`, clamped to
`[DAT_00888860, DAT_00978564]`; the camera frustum at `pCam+0x144..+0x158` is rewritten between the
FAR and NEAR passes via `NiCamera::SetViewFrustum` (`0x007DC5C0`), and saved/restored from
`DAT_0097E758..0x0097E764`. Gated globally by `DAT_008D8B30` and per-set by `this+0x10C`.

---

## 9. The particle tick

Every phaser trail, torpedo trail, explosion, warp flash, nacelle glow and damage spark in the game
runs this loop.

**Entry: `NiParticleSystemController::Update(float fTime)` @ `0x007B1B90`** — vtable `0x00898790`
slot 14 (+0x38). It is **pure-virtual in `NiTimeController`** (base slot is `__purecall` `0x00859A0B`),
which is how S6 identified it without a symbol. **Ghidra has no function object at this address.**

```
Update(float fTime):                                     ; 0x007B1B90
  if !(flags[+0x08] & 0x08)            return            ; controller not animating
  if (m_fLastTime[+0x20] == fTime)     return            ; same frame, no-op
  fScaled = this->vtable[+0x48](fTime)                   ; slot 18 = ComputeScaledTime
  if (m_fLastUpdateTime[+0x98] <= 0)   goto INIT
  if (fTime == 0.0)                    goto INIT
  dt = fScaled - m_fLastUpdateTime
  if (|dt| < 1e-4)                     return            ; [0x0089878C] = 0.0001
  if (fScaled < m_fLastUpdateTime):                      ; TIME WENT BACKWARD -> hard restart
      while (n = count[+0x64]) RemoveParticle(n-1)       ; 0x007AFC30 — kills EVERY particle
      m_fLastUpdateTime = m_fLoKeyTime[+0x14]
      ComputeEmitterWorldTransform(...)                  ; 0x007B1AB0
      <reinit>                                           ; 0x007B19A0
  UpdateParticles(fScaled)                               ; 0x007B0330  <-- the real work
  m_fLastUpdateTime[+0x98] = fScaled
  return

INIT:                                                    ; 0x007B1C9D — first frame / t == 0
  m_fLastUpdateTime = fScaled
  ComputeEmitterWorldTransform(...)
  <reinit>
  return                                                 ; NOTE: no stepping on the init frame
```

### 9.1 `UpdateParticles` — 0x007B0330 — five phases, 1,288 instructions

**Phase 1 — emitter transform + emitter velocity** (`0x007B0330`–`0x007B04EB`).
Gated on `flags[+0x08] & 0x20`. Recomputes the emitter's world transform, then derives the emitter's
**linear velocity** by differencing this frame's world translation against the cached one at `+0xEC`,
divided by `dt`. If `dt < 1e-4` (`[0x0088DA20]`) the velocity is **forced to zero** rather than
dividing. Caches new rot/trans/scale into `+0xC8` / `+0xEC` / `+0xF8`.

**Phase 2 — modifier world-space pre-pass** (`0x007B052C`–`0x007B0576`).
Walks **both** chains, calling `NiParticleModifier` vtable **slot 13 (+0x34)** on each:

```c
for (m = colliders[+0xB0]; m; m = m->next[+8])  m->vtable[+0x34](worldXform, emitterVel, dt);
for (m = modifiers[+0xAC]; m; m = m->next[+8])  m->vtable[+0x34](worldXform, emitterVel, dt);
```

**Colliders are transformed before modifiers.** For `NiGravity` this is `0x0079E8B0`, which transforms
`m_kPosition` (`+0x18`) → `m_kXFormPos` (`+0x30`) and `m_kDirection` (`+0x24`) → `m_kXFormDir` (`+0x3C`).

**Phase 3 — age + expire** (`0x007B0578`–`0x007B06D0`):

```c
dt = fScaledTime - m_fLastUpdateTime[+0x98];
for (i = 0; i < count[+0x64]; i++) {
    if (dt + arrB[+0xA4][i] < lifetime[+0x3C])   continue;   // survives
    // dying: gather pos/vel/age/size into a stack NiParticleInfo
    RemoveParticle(i);                                       // 0x007AFC30 — swap-with-last
    i--;                                                     // re-test the swapped-in particle
    if ((flags[+0x08] & 0x700) == 0x300)
        SpawnParticlesOnDeath(&info);                        // 0x007AFE10
}
```

The `i--` is the classic swap-with-last compaction: `RemoveParticle` moves the last particle into
slot `i`, so the loop must re-examine `i`.

**Phase 4 — modifier apply** (`0x007B0826`, `0x007B0A22`). Calls `NiParticleModifier` vtable
**slot 12 (+0x30)** — `Update` — over the chains. This is where gravity, bombs and colliders actually
mutate velocities and positions. `NiGravity::Update` (`0x0079E970`) branches on `m_uType[+0x14]`:
`== 1` → **point** gravity (`dir = particlePos − m_kXFormPos`, normalized with `fsqrt`, guarded
against zero length); otherwise → **planar** gravity along `m_kXFormDir`.

**Phase 5 — birth / spawn** (`0x007B0D28` onward). `__ftol` converts an accumulated birth-rate float
into an integer spawn count, then a long `rand()` sequence randomizes direction, speed and lifespan.
The magic constants are RNG normalizers (`RAND_MAX` = 32767), **read out of the PE, not inferred**:

| Constant VA | Value | Meaning |
|---|---|---|
| `0x00888DBC` | 3.05185e-05 | `1/32768` → `rand()*k` ∈ [0,1) |
| `0x00888DB4` | 6.10370e-05 | `2/32768` → `rand()*k − 1` ∈ [-1,1) |
| `0x008987E4` | 3.05185e-06 | `1/327680` → fine-grained spread |
| `0x008887A8` | 0.5 | centering offset |
| `0x00888DB8` | 0.05 | spread base |
| `0x0089878C` | 0.0001 | `dt` epsilon (`Update`) |
| `0x0088DA20` | 0.0001 | `dt` epsilon (emitter-velocity divide guard) |
| `0x00888860` | 1.0 | reciprocal numerator |
| `0x00888B54` | 0.0 | zero compare |

### 9.2 `NiGravity` — sizeof 0x48, byte-exact

Cross-checked field-for-field against `nif.xml`'s `<niobject name="NiGravity">`.
`0x3C + 0xC = 0x48` closes the struct exactly.

| Offset | Type | Field |
|---|---|---|
| `0x00` | ptr | vtable |
| `0x04` | int | refcount |
| `0x08` | ptr | `m_pkNextModifier` — the chain link (`mod = *(mod+8)`) |
| `0x0C` | float | `m_fDecay` (nif "Unknown Float 1") |
| `0x10` | float | `m_fForce` |
| `0x14` | uint | `m_uType` — **1 = point, else planar** |
| `0x18` | NiPoint3 | `m_kPosition` (local) |
| `0x24` | NiPoint3 | `m_kDirection` (local) |
| `0x30` | NiPoint3 | `m_kXFormPos` (world, cached) |
| `0x3C` | NiPoint3 | `m_kXFormDir` (world, cached) |

### 9.3 `NiParticleSystemController` — sizeof 0x150, tick-critical fields

| Offset | Field |
|---|---|
| `0x08` | u16 flags — bit3 = animating gate; bit5 = recompute-emitter-xform; bits 8-10 (`&0x700`) = spawn-on-death mode (`== 0x300`) |
| `0x14` | `m_fLoKeyTime` (restart target) |
| `0x20` | `m_fLastTime` (raw-time early-out) |
| `0x28` | `m_pkTarget` (`NiObjectNET*`) |
| `0x64` | **active particle count** |
| `0x98` | **`m_fLastUpdateTime`** (scaled) |
| `0xA0` | float\* per-particle array A (age / last-update) |
| `0xA4` | float\* **per-particle array B — drives the expire test** |
| `0xA8` | float\* per-particle array C (size) |
| `0xAC` | **particle-MODIFIER chain head** |
| `0xB0` | **particle-COLLIDER chain head** |
| `0xB8` | `NiPoint3*` particle positions |
| `0xBC` | `NiPoint3*` particle velocities |
| `0xC8` | NiMatrix3 cached emitter world rotation |
| `0xEC` | NiPoint3 cached emitter world translation |
| `0xF8` | float cached emitter world scale |
| `0x148` | **`m_pkEmitter`** (explicit emitter `NiAVObject`) |
| `0x14C` | fallback emitter (= the target) when `+0x148` is NULL |

`nif.xml` confirms the two-chain design: the class carries **both** a `Particle Modifier` ref and a
separate `Particle Collider` ref — matching `+0xAC` and `+0xB0`.

> **Do not rely on the `+0x3C` lifetime label.** The expire test compares `dt + arrB[+0xA4][i]` against
> a **scalar** at `[ctrl + 0x3C]`, but `nif.xml` defines both `Lifetime` *and* `Lifetime Variation`.
> Either per-particle variation is baked into the age array as a negative start offset, or `+0x3C` is
> not what it looks like. **Unresolved.**

---

## 10. Corrections to existing project knowledge

Five findings contradict documents or claims currently in the repo. They are collected here rather
than folded silently into the body.

### 10.1 `DAT_00995A48` is a Bink movie handle, not a headless flag

**Corrects:** `.claude/agent-memory/game-reverse-engineer/bridge-viewscreen-render.md`, which
hypothesised it was "likely THE headless-server flag".

`DAT_00995A48` is **`TGMovieManager+0x48`** — the live **Bink `HBINK` handle** of a fullscreen movie.
The `TGMovieManager` singleton is a **static global at `0x00995A00`**; every caller does
`MOV ECX, 0x995A00`, which is why a raw `.text` scan for absolute writes to `0x00995A48` finds
**zero** (Ghidra's xref list shows READ-only — a red herring).

| Address | Field | Meaning | Written by |
|---|---|---|---|
| `0x00995A00` | — | `TGMovieManager` singleton base | its ctor |
| `0x00995A3C` | `+0x3C` | active **overlay / in-world** movie list | zeroed by `0x006AFDD0` |
| `0x00995A48` | `+0x48` | **the live Bink `HBINK` of a FULLSCREEN movie** | `0x006AFEF0` (`BinkOpen`), `0x006B0360` (`BinkClose` → writes 0) |

`0x006AFEF0` decompiles to
`BinkSetSoundSystem(BinkOpenMiles, …); this->+0x48 = BinkOpen(szFile, 0x80000); BinkSetVolume(…)`.
Unambiguous.

**Consequence for the readers** (`RenderDefaultCamera` `0x004433E0`, `SetClass::RenderWithCamera`
`0x004107D0`, `0x0050D151`, `0x0050D440`): they bail because *a fullscreen Bink cutscene currently
owns the framebuffer*.

**Implication for the dedicated server:** forcing `DAT_00995A48` non-zero **would** suppress the 3D+2D
render — but it is a *movie handle*, not a designed no-render switch. It would also make every
movie-manager path believe a cutscene is playing (`Update`/`Close`/`Advance` would run against a bogus
`HBINK`). **It is not the clean headless flag we hoped for.**

### 10.2 `NiRender` vt+0x98 is not `SetCameraData`

**Corrects:** the recon brief's claim "renderer `vt[+0x98]` = `SetCameraData` `0x007c1330`".

Derived **independently by two slices**:

- **S2** (from the body): `0x007C16F0` (vt `+0xA4`) builds the view matrix at `render+0x13C` →
  `SetTransform(D3DTRANSFORMSTATE_VIEW=2)` and the projection at `render+0x17C` →
  `SetTransform(PROJECTION=3)`. It is called with exactly **six** arguments from `0x007C3480`. The
  signature matches Gamebryo's `NiRenderer::SetCameraData(loc, right, up, dir, frustum, port)`
  verbatim.
- **S4** (from the call site): `NiCamera::RenderScene` (`0x007E7FA0`) pushes six pointers —
  `+0x15C`, `+0x144`, `+0x138`, `+0x12C`, `+0x120`, `+0x114` — immediately before the `vt[+0xA4]`
  call. `vt[+0x98]` is called with **exactly one** argument (the camera).

**`vt[+0xA4]` = `SetCameraData`. `vt[+0x98]` takes one argument and is `BeginUsingCamera`** (S2 named
the same slot `BeginScene` from the D3D side — see [§15.1](#151-vt0x98--beginusingcamera-or-beginscene);
they do not disagree about behaviour).

### 10.3 Three wrong claims in `docs/engine/netimmerse-vtables.md`

That doc is `status: verified` (validated 2026-05-28). S4 found three claims in it that do not hold:

| The doc says | Actually | Evidence |
|---|---|---|
| The vtable boundary after `NiAVObject` at `0x00898D44` "is an additional vtable, **possibly NiCamera**" | It is **`NiRawImageData`**. `NiCamera`'s vtable is at **`0x0089902C`** | `NiRawImageData` GetRTTI stub `0x007E08F0` → `0x009A15D0`. `NiCamera` RTTI = `0x009A1908` |
| "NiNode … **43 slots** … adds 4 new virtuals" | **44 slots** (0–43), adding **5** over `NiAVObject`'s 39 — plus a **6-slot secondary vtable at `0x00898FDC`** for the embedded child array | Raw `.rdata` dump; slot boundary is exact (NI vtables are contiguous) |
| "NiNode factory `FUN_007e5450` writes this vtable" | The vtable is written by the **ctor `0x007E37C0`**, not the factory | `0x007E37C0` writes `0x00898F2C` and calls `NiAVObject_ctor` |

The `netimmerse-vtables.md` header should move to `disputed` (or be re-validated) with these three
rows corrected. Its remaining claims — `NiObject` @ `0x00898B94`, `NiObjectNET` @ `0x00898C48` adding
zero virtuals, the two-stage `NiTriShape` construction, `__purecall` @ `0x00859A0B` — are all
**confirmed** by this pass.

### 10.4 `NiImage` is never instantiated

`NiD3DRender::Create` (`0x007C09C0`) installs the **concrete D3D image constructor** into a global
function pointer at `0x007C0A10`:

```
DAT_009A1694 = 0x007C6490          // NiDDImage/NiD3DImage ctor, sizeof 0x5C, vtable 0x00898A7C
```

Both **`NiFactory_NiImage` (`0x007E1630`)** and **`NiImage_CreateFromFile` (`0x007E0C50`)** dispatch
through `DAT_009A1694`. Therefore:

- **Every runtime image object in the game is the D3D subclass.** `NiImage` itself is a base that is
  never directly constructed.
- **With no renderer, `DAT_009A1694` is NULL and image creation silently returns nothing.** No
  exception, no log line. **This is a headless-server landmine** and it is the mechanism by which a
  no-renderer boot fails in a way that looks like a content-loading bug.

The concrete class also links itself into a renderer-global image list
(`DAT_009A11E8`/`11EC`/`11F0`/`11F4`, count at `DAT_009A123C`) — that list is what a texture-purge or
device-lost path would walk.

### 10.5 The "geometry-group hooks" and the "render-state cache" from the recon brief

Both were vtable-boundary misreads, both are now resolved:

- The five addresses at "`NiD3DRender` vt `+0x168..+0x178`" (`0x007cbd40`, `0x007cbce0`, `0x007cbcf0`,
  `0x007cbd10`, `0x007cbd30`) are the **five slots of an `NiTPointerMap` vtable at `0x00898AEC`** —
  `{scalar-deleting dtor, KeyToIndex, KeyEq, SetValue, ClearValue}`. Disassembled:
  `0x007cbce0` is literally `mov eax,[esp+4]; xor edx,edx; div [ecx+8]; mov eax,edx; ret 4`
  (`k % m_uiHashSize`). They are **not renderer methods**. `NiD3DRender`'s vtable is only 55 slots
  (0x00–0xD8); there **is no** `+0x168`.
- "NiAlloc(0x94) = 37 dwords at `this+0xD8` — a render-state cache" is the **37-bucket hash table** of
  the cached-geometry map. See [§7.1](#71-nid3drender--sizeof-0x2ac-ctor-0x007bfe40-dtor-0x007c0ea0-setup-0x007c3480).

---

## 11. The merged-symbols contamination

> [!WARNING]
> **`tools/merged/stbc_merged_symbols.csv` still contains the bad mappings. Re-applying it will
> re-break the Ghidra database.** Verified on disk 2026-07-14: row 4494 is
> `0x007d87a0,NiColorData_ctor` and row 4577 is `0x007e37c0,NiBezierMesh_ctor` — both wrong, both
> already fixed in the live DB by this pass. The CSV also carries exactly **34** `_RegisterStreamables`
> rows, which is the rotation described in §11.2.

This is the largest risk finding of the whole census. **Three slices found it independently**
(S4: ~35 wrong names in its range; S5: 10; S6: two systematic error classes), and an **independent
adversarial verification pass on 2026-07-14 adjudicated both, quantified the blast radius, and
overturned S4 on the streaming-slot order.** The numbers below are that pass's.

### 11.0 Blast radius, and why the scope is bounded

**Scope is bounded, and that is the reassuring part.** Only the **1,005 non-`swig` rows** in the CSV
are at risk:

| Row class | Count | Status |
|---|---|---|
| `swig_*` | **3,976** | **Ground truth** — derived from the PyMethodDef table |
| `py_*` | 236 | Safe |
| `NiRegister_*` / `NiFactory_*` | 234 | **Provably correct** — they pass the literal class-name string to the factory registry |
| TG-prefixed non-swig | 14 | — |
| **`Ni*` class-method names** | **315** | **The population at risk** (553 `Ni*` rows − 234 correct registration rows) |

Of those 315:

- **129 names are already PROVEN wrong** across **12 identified blocks**.
- Point estimate for a full sweep: **~150–230 of 315 (≈50–70%)**.
- Concrete classes: **8 mislabeled / 28 testable = 28.6%** — but with a **95% CI of ±16.7% (n=28)**.
  That interval is wide; treat the concrete-class rate as indicative, not settled.
- **Abstract base classes: 4 of 4 tested were mislabeled.**

> **The error CONCENTRATES on abstract base classes.** A base class's `.text` block inherits the name
> of its **first derived child**. That is exactly why `NiObject`, `NiAccumulator`, `NiLight` and
> `NiTriBasedGeomData` all got hit — and it means the damage lands hardest precisely on the classes
> whose slot maps everything else is anchored to.

**The 12 proven-wrong blocks** (labelled → actually):
`NiColorData` → **NiObject** · `NiBezierMesh` → **NiNode** · `NiDirectionalLight` → **NiLight** ·
`NiTrianglesData` → **NiTriBasedGeomData** · `NiStringExtraData` → **NiExtraData** ·
`NiClusterAccumulator` → **NiAccumulator** · `NiAlphaAccumulator` → **NiClusterAccumulator** ·
`NiEnvMappedTriShape` → **NiTriShape** · `NiEnvMappedTriShapeData` → **NiTriShapeData** ·
`NiAutoNormalParticles` → **NiParticles** · `NiAutoNormalParticlesData` → **NiParticlesData** ·
`NiFltAnimationNode` → **NiSwitchNode**.

### 11.1 Error class A — the block was named after a DERIVED class

The merged-symbols import named each NI class **block** in `.text` after a **derived** class rather
than the base class the block actually implements. The *slot semantics* encoded in the names were
usually right; only the *class prefix* was wrong.

| `.text` block | `NiRegister_*` at the block start (**correct**) | Methods were labelled (**wrong**) |
|---|---|---|
| `0x007D8650`–`0x007D8D70` | `NiRegister_NiObject` | `NiColorData_*`, `NiBinaryVoxelData_*` |
| `0x007D8D70`–`0x007D9070` | `NiRegister_NiAccumulator` | `NiClusterAccumulator_*` |
| `0x007D9070`–`0x007D9A10` | `NiRegister_NiExtraData` | `NiStringExtraData_*` |
| `0x007D9A10`–`0x007DAB30` | `NiRegister_NiTimeController` | `NiAlphaController_*`, `NiVisController_*` |
| `0x007DAB30`–`0x007DBB00` | `NiRegister_NiObjectNET` | `NiShadeProperty_*` |
| `0x007DBF70`–`0x007DE090` | `NiRegister_NiAVObject` | `NiTriStrips_*`, `NiBezierTriangle4_*`, `NiFltAnimationNode_*`, `NiBillboardNode_*` |
| `0x007E3670`–`0x007E68F0` | `NiRegister_NiNode` | `NiBezierMesh_*`, `NiBillboardNode_*`, `NiFltAnimationNode_*` |

Representative proofs:

- **`NiColorData_ctor` @ `0x007D87A0` is really `NiObject::NiObject`.** It writes `*this = 0x00898B94`,
  whose slot 0 is `mov eax, 0x009A1468 ; ret` — and `0x009A1468` is **`NiObject`**'s RTTI pointer
  (independently established in `docs/engine/netimmerse-vtables.md`). It cannot be `NiColorData`.
- **`NiBezierMesh_ctor` @ `0x007E37C0` is really `NiNode::NiNode`.** It writes `0x00898F2C` → RTTI
  `0x009A1870` = `NiNode`, and it calls **`NiAVObject_ctor`**. `NiBezierMesh` would have had to call
  `NiNode`'s ctor, not `NiAVObject`'s.
- **`NiShadeProperty_ctor` @ `0x007DAC80` is really `NiObjectNET::NiObjectNET`.** It is called by
  `NiAVObject_ctor`, by `NiMaterialProperty_ctor`, by `NiD3DTexturePipelineManager_ctor` and by
  **every property factory**. A leaf class cannot be the base of all of those.
- **`NiDirectionalLight_ctor` @ `0x007F37A0` is really `NiLight::NiLight`.** It is called by the
  `NiAmbientLight`, `NiDirectionalLight`, `NiPointLight` **and** `NiSpotLight` factories.

**Also affected but NOT yet arbitrated:** `0x008201A0` (currently `NiFltAnimationNode_vfn37`) appears
in **28 distinct vtables**, including all four lights. It is an `NiAVObject`-level world-transform
update — but slot 22 (`0x007DD230`) already wears an `UpdateWorldData` label. **One of the two names
is wrong and nobody arbitrated it.** Left as-is; see [§13](#13-open-questions--whats-left).

### 11.2 Error class B — the streaming quartet is rotated (ADJUDICATED — confirmed)

**Every** NI class in the DB has vtable slot 4 named `<Class>_RegisterStreamables`.
**Slot 4 is `LoadBinary`.** This was contested during the census — S6 and S5 against S4 — and an
independent adversarial verification pass settled it on 2026-07-14. **S6 and S5 were right; S4 was
wrong.** Do not reproduce S4's ordering.

`NiStream` holds the **read** stream at `+0x40` and the **write** stream at `+0x44`;
`NiBinaryStream::Read` is vtable `+0x08` and `Write` is `+0x0C`.

- `NiGravity` slot 4 (`0x0079ED90`, currently `NiGravity_RegisterStreamables`) does
  `stream[+0x40]->vtable[+0x08](dst, 4)` three times, then `NiPoint3::LoadBinary` twice. **It reads.**
- `NiGravity` slot 7 (`0x0079EE30`) does `stream[+0x44]->vtable[+0x0C](src, 4)` three times, then
  `NiPoint3::SaveBinary` twice. **It writes.**

A read/write-direction probe across 11 classes held in **10 of 11** (the eleventh, `NiBillboardNode`,
was inconclusive because the probe followed a thunk).

**Correct mapping:**

| Slot | +off | Method |
|---|---|---|
| 4 | 0x10 | **`LoadBinary`** ← currently named `*_RegisterStreamables` DB-wide |
| 5 | 0x14 | `LinkObject` |
| 6 | 0x18 | `RegisterStreamables` |
| 7 | 0x1C | `SaveBinary` — **correct in the DB** |
| 8 | 0x20 | `IsEqual` — **correct** |
| 9 | 0x24 | `AddViewerStrings` / `GetViewerStrings` — **correct** |

Slots 4/5/6 in the DB are a **3-way rotation** of the truth. Affected name counts DB-wide:
`_RegisterStreamables` **34**, `_LoadBinary` **24**, `_LinkObject` **27**. **Blast radius: 85 names.**

**Confidence: HIGH on all three slots — ADJUDICATED 2026-07-14** by an independent adversarial
verification pass that read all four bodies directly (this supersedes the earlier "MEDIUM-HIGH on the
5-vs-6 split" hedge, which rested on canonical NI ordering rather than a direct read):

| Slot | Addr (`NiObject`) | Byte evidence | Method |
|---|---|---|---|
| 4 | `0x007D8820` | `mov ecx,[esi+0x40]` → `push 4; call [eax+8]` — **reads** the input stream | **`LoadBinary`** |
| 5 | `0x007D8930` | literally `ret 4` — the empty base | **`LinkObject`** |
| 6 | `0x007D8940` | `call 0x817170` (`RegisterSaveObject`), returns bool | **`RegisterStreamables`** |
| 7 | `0x007D8A40` | `mov ecx,[edi+0x44]` — **writes** the output stream | `SaveBinary` |

Re-confirmed independently on `NiNode` (vtable `0x00898F2C`): slot 4 = `0x007E5630` reads `[ebp+0x40]`
(the child link IDs); slot 7 = `0x007E5940` writes `[ebx+0x44]`.

**Structural confirmation across 35 harvested vtables — zero exceptions:** the DB name at slot 4 was
`*_RegisterStreamables` **27/27**, slot 5 `*_LoadBinary` **20/20**, slot 6 `*_LinkObject` **20/20**,
slot 7 `*_SaveBinary` **21/21**.

**Root cause identified.** The importer emitted names in *declaration* order
(`RegisterStreamables`, `LoadBinary`, `LinkObject`, `SaveBinary`) against a vtable laid out in *memory*
order (`LoadBinary`, `LinkObject`, `RegisterStreamables`, `SaveBinary`). That is a rigid 3-way rotation
over slots 4–6, with slot 7 accidentally landing correct. A mechanical error admits a mechanical fix.

> [!WARNING]
> **S4's renames are still in the live Ghidra DB and they are WRONG.** S4 renamed `0x007D8820` →
> `NiObject_RegisterStreamables` (slot 4) and `0x007D8930` → `NiObject_LoadBinary` (slot 5) — the
> opposite of the adjudicated order above. Those two names, and any others S4 applied on the same
> assumption, **must be re-run**. S4's slot 4/5 assignment appears to have been inherited from the
> merged-symbols naming rather than derived from a body — which is precisely the error this section
> describes. See [§15.4](#154-niobject-slot-4--resolved-was-loadbinary-or-registerstreamables).

### 11.3 The detection oracle

Both error classes are **mechanically detectable**. Two independent oracles were built during this
pass; either would flag every mislabel in one sweep.

**Oracle A — vtable slot 0 (S6).** NetImmerse emits `GetRTTI()` as a 6-byte stub
`B8 <&ms_RTTI> C3` (`mov eax, imm32 ; ret`) in **vtable slot 0 of every NI class**. Match that ctor
pattern in `.text` → **119 `ms_RTTI` objects** → **123 GetRTTI stubs** → find each stub as a dword in
`.rdata` → **101 NI vtables**, located without trusting a single existing symbol.

Two traps this oracle sidesteps:
- NI vtables are **contiguous in `.rdata` with no padding**. You cannot find boundaries by scanning
  for gaps; you bound each vtable by the next known class's start.
- NI vtables are **not confined to `0x00898000+`**. `NiBillboardNode`'s is at `0x0088CD48`,
  interleaved with game-class vtables. An address-window filter silently loses classes.

**Oracle B — block delimiters (S4).** Every NI class block in `.text` is delimited by a
`NiRegister_X` function, which is provably correct because it passes the **literal class-name string**
to the factory registry. The block between two `NiRegister_*` functions contains the methods of
exactly class `X`.

### 11.4 The fix rule, and two EXACT remediation oracles

> **If a function address appears in more than one class's vtable at the same slot index, its name
> must be the BASE class, not whichever derived class the namer stumbled on first.**

A `<Class>_` prefix in this database is **not** evidence that the body belongs to that class. Treat it
as: *"appears in at least one vtable of a class with that name."*

Both error classes are repairable **exactly — no heuristics required**. The adjudication pass
specified two oracles:

**Oracle 1 — class identity (fixes Error class A).**
`NiRegister_X` passes the **literal class-name string** to the factory registry (**93 of 96** catalog
strings byte-verified in the PE). From there:

```
NiRegister_X  ──(literal string)──►  class name "X"
     │
     └─ the class ctor is the FIRST function after its registration fn
            │
            └─ the ctor's `mov dword ptr [reg], <imm32>`  ──►  the vtable VA
                     │
                     └─ vtable slot 0 is `B8 <&ms_RTTI> C3`  ──►  ms_RTTI
```

That yields a stable **vtable ↔ ms_RTTI ↔ class-name** join. **Rename every block from the STRING,
never from a sibling.**

**Oracle 2 — method role (fixes Error class B).**
From the ctor-derived vtable, rename **by slot**, unconditionally:

| Slot | Name |
|---|---|
| 4 | `LoadBinary` |
| 5 | `LinkObject` |
| 6 | `RegisterStreamables` |
| 7 | `SaveBinary` |

**Neither oracle has been run as a sweep.** The ~50 corrections in this doc are what three slices
happened to trip over by hand. A single scripted pass applying Oracle 1 + Oracle 2 would repair the
**85** rotated streaming names outright and flag the **~150–230** class-prefix mislabels for review —
and it is the same `.rdata` walk the blind-spot fix in [§12.1](#121-the-fix) needs, so both should be
done in one pass.

---

## 12. The `.rdata` vtable blind spot

> **Ghidra auto-analysis does not follow `.rdata` vtable pointers.** A function body that is reachable
> *only* as a vtable entry — never via a direct `CALL` — never gets a Ghidra function object. Both
> `rename_function_by_address` and `decompile_function_by_address` fail on it, and **GhidraMCP 1.4 has
> no `create_function` endpoint**, so it cannot be fixed through the bridge.

**Four of the seven slices hit this**, and it is the single biggest reason the census could not name
more.

| Slice | Blocked | What was lost |
|---|---|---|
| **S2** | "~90% of the vtable bodies in this slice" | Most of the 55-slot `NiD3DRender` vtable: `BeginFrame`, `DisplayFrame`, `SetCameraData`, `SetWorldTransform`, `BlitImageToBackBuffer`, `GetVideoMemStats`, `RenderLines`, `PurgeGeometry`, … |
| **S3** | 4 | `NiTPointerMap::{KeyToIndex, KeyEq, SetValue, ~NiTPointerMap}` (plus more in the texture vtables) |
| **S5** | **54** | `LinkObject` / `RegisterStreamables` / `SaveBinary` / `IsEqual` / `GetRTTI` / `GetType` for most of the 25 property/light/image classes |
| **S6** | 5 (documented) | `NiParticleSystemController::Update`, `NiGravity::Update`, `NiGravity::ComputeXFormedVectors`, `NiGravity::SaveBinary`, `TargetIsRequiredType` — **the entire particle simulation entry point** |
| **S7** | **69** | Every per-class `GetClassName` / SWIG-type / Python-class triple, plus `TGParagraph::Layout` (the glyph builder) and ~25 vtable-slot-identified TG methods |
| **S1** | 3 | `LAB_007c8c70` / `LAB_007c8d90` (the two `DirectDrawEnumerate` callbacks), `LAB_007b9b20` (the setup DlgProc) |

**Counted floor: ≈ 135 addresses across the slices that reported a number**, plus "most of the
`NiD3DRender` vtable" (S2) and the untouched texture-manager vtables. The true figure for the renderer
alone is **plausibly 200–300**; S5's estimate for the whole image is *"probably several thousand
functions project-wide."*

Everything in this document that touches one of those bodies was recovered by **raw capstone
disassembly of the PE** (`.text` at `file_offset = VA − 0x400000`, adjusted per section header). The
identifications are not weaker for it — they are byte-level — but they are **not in the Ghidra
database**, which means the next reader will not find them by browsing.

### 12.1 The fix

**Write a Ghidra script that force-disassembles every `.text` target found inside a `.rdata` vtable
and creates a function at each.** One pass. It requires the Ghidra GUI (or a headless
`analyzeHeadless` run) because the MCP bridge cannot do it.

Two slices independently recommended this. S7 left a ready-to-run rename list at
`scratchpad/renames.txt` (198 `address name` pairs) that can be replayed the moment the functions
exist. S5's estimate of the payoff — "several thousand functions project-wide" — makes this the
highest-leverage single piece of tooling work available to the project right now.

---

## 13. Open questions / what's left

### 13.1 The `NiGeometry+0xE0` writer — the S3/S6 seam

**The highest-value open item in the census.**

What is proven: `NiGeometry` carries a **cached renderer-side data object at `+0xE0`**.
`NiTriBasedGeom::PurgeRendererData` (`0x007F0090`, vtable slot 24) does exactly:

```c
if (this->m_pkRendererData[+0xE0]) {
    m_pkRendererData->vtable[0](1);      // DELETING DTOR AT SLOT 0 -> NOT an NiObject
}
this->m_pkRendererData[+0xE0] = 0;
```

The slot-0 deleting destructor proves the object is a **plain MSVC class**, not an `NiObject`
(NiObject's dtor is slot 10). It is therefore **backend-owned** — an S3 object.

What is **not** proven: **nobody found the code that creates it.** A full-`.text` scan for
`mov dword ptr [reg+0xE0], reg` returns only 5 sites, **none** of them in geometry or renderer code.
S6's "does this slot call into the D3D backend range?" test came back empty for all 51 `NiTriShape`
slots — **but that test is invalid**, because `0x007CB000`–`0x007D8000` is *not* purely backend:
`NiTriShape`'s own base-class slots 3, 22 and 25 (`0x007DD3F0`, `0x007DD230`, `0x007DC5F0`) live
inside it. **The S6/S3 boundary is not a clean address split.**

Find the writer of `+0xE0` and you close the last gap between the scene graph and the vertex-buffer
cache.

### 13.2 The ~150 DirectInput functions in S7's range

`0x00720000`–`0x007256xx` is **not** the draw layer. It is the **DirectInput / TG input-device layer**
plus string hashing. `FUN_00721D50` is a DirectInput device axis/POV capability probe (`GetProperty` /
`SetProperty` at device vt `+0x14`/`+0x18`, `DIPROPRANGE` size `0x18`, ranges `-0x7FFF..0x8000`, POV
`35999`). **~150 functions.** The slice boundary put them in S7 **by accident**; they belong to an
input-layer slice that does not exist yet. **Not renamed, not analysed.** They are the single largest
block of unnamed functions counted in S7's coverage and they distort its percentage.

### 13.3 Everything else, by slice

| Item | Slice | Notes |
|---|---|---|
| `NiD3DRender` slots 12, 15, 16, 28–30, 33–35, 52 | S2 | Mechanically understood (exact field offsets known); the *semantic* names depend on naming the texture manager (`+0xC4`) and render-state manager (`+0xB8`) first |
| The `SetRenderState` flush site | S3/S5 | Predicted (S5) to be a **table-driven loop** in the render-state manager, not a switch on property type. `0x007D1950` / `0x007D26F0` / `0x007D2460` / `0x007D2B50` are the candidates. **Concrete, checkable prediction — nobody confirmed it.** |
| `0x007CD640` (373 lines) | S3 | Called immediately before the VP-leg decision; its `char` return gates the software-VP branch. Almost certainly "does this geometry need software lighting" — return semantics not pinned |
| `0x007CB770` | S3 | Packs `XYZ\|DIFFUSE\|TEX1` with a `z*scale+bias` projection. FVF construction unambiguous; **purpose unknown, and no caller exists anywhere in the decompiled corpus** — possibly dead code, possibly reached only from a Ghidra-missing function |
| `NiCamera+0x218` / `+0x21C` (= 6) / `+0x220` (= 1.0f) | S4 | A second 6-element `NiAlloc(0x18)` buffer plus a count and a float. Not touched by `RenderScene` or `Cull`. A second (clipping vs. culling) plane set? An LOD factor? |
| `NiAVObject` slot 36 (`0x007DCB70`) | S4 | Base is `ret 4`; **never overridden in any NI vtable in the image** — the override must live in a game class |
| `NiTextureModeProperty` `m_flags` bit ranges | S5 | Three field names and all 15 enum value names recovered; the shift/mask per field is not. `NiTextureModeProperty_IsEqual` (`0x008016D0`) has no Ghidra function; raw-disassembling it settles it in one pass |
| `NiCorrectionProperty` → D3D state | S5 | **Speculative.** A single-boolean, NI-3.1-only class that Gamebryo deleted; most plausibly perspective-correct texturing (`D3DRS_TEXTUREPERSPECTIVE`, retired in DX7). No surviving analogue |
| `NiMaterialProperty::GetType` | S5 | **Forced by elimination** to 3 — it is the only free slot. Not read out of a slot-12 body |
| `NiTextureEffect::GetEffectType` | S5 | **Forced by elimination** to 4. Not measured |
| Byte-level layouts for `NiGeometryData` / `NiTriShapeData` / `NiParticlesData` | S6 | `LoadBinary` entry points known (`0x007ED1A0` / `0x007F1930` / `0x007F4900`), sizeofs known (—/0x48/0x44), `nif.xml` field order known. Destination offsets **not** resolved. S6 deliberately did not publish a guessed table |
| `NiParticleSystemController` full field map | S6 | ~40% complete. Tick-critical fields solid; the ~44 serialized NIF fields are not all mapped |
| `TGUIObject` vt `+0xF4` / `+0xF8` | S7 | `+0xF8` (TGPane `0x0072ECE0`) descends the tree translating a `TGRect` by each object's screen offset — almost certainly clip-rect propagation, but no caller was found. `+0xF4` is a pure recursion with no payload |
| `TGFrame`'s second vtable at object `+0x30` | S7 | `0x00896D10`, assigned by `FUN_00725C00`. Multiple inheritance or an embedded polymorphic member. Unresolved |
| `0x00898A78` (1-slot vtable, 8-byte object) | S2/S5 | Allocated in `NiFactory_NiD3DRender`; dtor `0x007C47D0`. Shape says `NiRefObject`; purpose unknown |
| `0x007C9230` | S1 | Adopts an `IDirectDrawSurface7*` and binds an engine wrapper. Semantics clear ("attach surface + wrapper"), but Ghidra's inferred `this` is inconsistent with the callers, so it was **not named** |

---

## 14. Coverage

### 14.1 Per slice

| Slice | Range | Functions | Named this pass | Named after | Blocked (no Ghidra fn) |
|---|---|---|---|---|---|
| **S1** DX7 + NiApplication | `0x007b7000`–`0x007bfcf0`, `0x007c8000`–`0x007cb000` | **114** | 61 | **62 / 114 = 54%** | 3 |
| **S2** NiD3DRender core | `0x007bfcf0`–`0x007c8000` | *(not counted)* | 10 | 14 Ghidra fns; **34 / 55 vtable slots** identified; **>97%** of the 0x2AC struct attributed | "~90% of the vtable bodies" |
| **S3** Geometry submission / VBs | `0x007cb000`–`0x007d8000` | **101** | 21 | 22 / 101; geometry sub-range `0x007cb2c0`–`0x007cbe60` **100% identified**; the draw path **fully traced end to end** | 4 |
| **S4** Scene graph / culling / camera | `0x007d8000`–`0x007e8000` | **307** | ~22 new + **~35 corrections** | **~172 / 307 = 56%** | — |
| **S5** Properties / lights / images | scattered | *(25 classes)* | **74** | **25 / 25** classes with vtable VA + sizeof + slot count; **24 / 25** with a struct layout | **54** |
| **S6** Geometry classes / particles | scattered | *(24 classes)* | 7 | **24 / 24** classes inventoried (vtable, factory, base ctor, sizeof, slots); the particle tick **fully traced, 5 phases** | 5 documented |
| **S7** TG / game draw layer | `0x00720000`–`0x0073a000` | **475** *(≈150 of which are DirectInput, §13.2)* | **130** | **131 / 475 = 27.6%**; effective identification **200 / ~544 = 36.8%** | **69** |

### 14.2 Consolidated

| Metric | Value |
|---|---|
| Functions in the renderer surface (all seven ranges) | **~1,900** |
| Functions counted exactly (S1 + S3 + S4 + S7) | **997** |
| **Renames applied to the live Ghidra DB this pass** | **~370** |
| …of which are **corrections** of wrong pre-existing names | **~50** |
| **Functions carrying a meaningful name after this pass** | **~500** |
| Still `FUN_*` | **~1,400** |
| Identified by address + evidence but **not renameable** (no Ghidra function) | **≥135 counted**, plausibly **200–300** |
| Classes fully inventoried (vtable VA + sizeof + slot count) | **~55** |
| Structs laid out byte-level | `NiD3DRender` (0x2AC), `NiCamera` (0x224), `NiNode` (0xE8), `NiD3DFrameBuffer` (0xC8), `NiD3DGeometryGroupManager` (0x2C), `NiGravity` (0x48), + 24 property/light classes |
| Call chains traced end to end | **3** — the per-frame pipeline, the vertex-buffer draw path, the particle tick |
| NI vtables located binary-wide by the GetRTTI oracle | **101** (from **119** `ms_RTTI` objects) |
| Decompiler / disassembly evidence comments set | **~40** |

> **Do not read "~500 named" as "~500 understood."** A large share of those names are `GetClassName`
> triples, streaming stubs and vtable-slot labels. The functions that were *read* — where a human
> could reconstruct the behaviour from this doc — number closer to **150**, and they are the ones
> that appear in §3, §5, §8 and §9.

---

## 15. Open questions and live disagreements

Where two slices disagree, both claims are here with their evidence. **Nothing was silently picked.**

### 15.1 vt+0x98 — `BeginUsingCamera` or `BeginScene`?

Not a behavioural conflict; a naming one. Both slices read the same address, `0x007C1330`.

- **S2** named it **`BeginScene`**, from the body: it calls `IDirect3DDevice7::BeginScene`
  (device vtbl+0x14) and sets the in-scene flag at `render+0x2A8`.
- **S4** named it **`BeginUsingCamera`**, from the `NiRender` base (`0x007E2ED0`) and the call site:
  `NiCamera::RenderScene` calls it with exactly one argument (the camera).

**Reconciliation (confidence: medium).** They are the same function and both observations are correct.
`NiRender::BeginUsingCamera` is the interface-level name; `NiD3DRender`'s override calls the base and
*then* does the D3D `BeginScene`. The D3D slot body **calls `0x007E2ED0` first**, which is exactly the
pairing signal S2 documented for other slots. **`BeginUsingCamera` is the better name for the slot;
`BeginScene` is the better description of what the D3D override adds.** Same for `+0x9C`
(`EndUsingCamera` / `EndScene`). The vtable in §4 lists both.

The same applies to slots 43/44: S4 called them `BeginScreenPolygons` / `EndScreenPolygons` (from the
vtable position and the `NiScreenPolygon` loop in `RenderScene`); S2 called them
`SetScreenSpaceCameraData` / `RestoreCameraData` (from the body's `SetTransform` calls); S7 called
them `SetScreenSpaceMode` / `EndScreenSpaceMode` (from the HUD call site). **All three describe the
same two functions**, `0x007C1BF0` and `0x007C1C70`. No behavioural disagreement.

### 15.2 `NiAVObject`'s vtable — `0x00898CA8` or `0x008984E8`?

**Direct conflict. Unresolved.**

- **S4** says **`0x00898CA8`**, 39 slots, RTTI `0x009A1578`, ctor `0x007DC0C0`. It reconstructed the
  full 39-slot map from that vtable and derived `Cull`'s slot dispatch (31 = Draw, 20/21 = App-culled,
  26 = IsVisible) from it. This is corroborated by `docs/engine/netimmerse-vtables.md`, which also
  gives `0x00898ca8` (39 slots, ctor `FUN_007dc0c0`).
- **S6** lists **`0x008984E8`** in its base-vtable alignment table, with no supporting evidence given.

**Provisional call: S4 is right.** It carries ctor + RTTI + a full slot map + independent
corroboration from a `verified` doc; S6's figure appears only in a one-line alignment table used for
slot arithmetic. But S6's own vtable oracle is the strongest tool anyone built this pass, so the
discrepancy is worth one `.rdata` dump to settle rather than an assumption. **Do not build on
`0x008984E8` until someone checks.**

### 15.3 `NiProperty`'s vtable — `0x00898C78`/12 slots or `0x00888B0C`/14 slots?

**Direct conflict. Unresolved.**

- **S4** lists `NiProperty` at **`0x00898C78`**, 12 slots, RTTI `0x009A2CC8` — in the block-boundary
  table it built while correcting the class-prefix mislabels.
- **S5** lists `NiProperty` at **`0x00888B0C`**, **14 slots**, sizeof 0x18, factory `0x007DBCC0`, and
  it read out the full 14-slot map (slot 12 = `GetType`, slot 13 = `Update(float)`) and named
  `NiProperty_IsEqual` (`0x007DBD50`) and `NiProperty_AddViewerStrings` (`0x007DBD60`) from it.
  S5 also enumerated all 16 concrete property classes as 14-slot.

**Provisional call: S5 is right about the slot count** — 14 slots (12 NiObject + `GetType` + `Update`)
is internally consistent with all 16 concrete property vtables it read. The two vtable addresses may
both be real: `0x00898C78` sits exactly where a vtable would in S4's `NiRegister_NiObjectNET` block,
so it may be a *different* class S4 misattributed. **Needs one `.rdata` dump to settle.**

### 15.4 `NiObject` slot 4 — RESOLVED (was: `LoadBinary` or `RegisterStreamables`?)

**ADJUDICATED 2026-07-14. S6 and S5 were right; S4 was wrong. No longer an open question** — kept here
because the DB was briefly corrupted by it and the reasoning is worth preserving.

The conflict: **S6** and **S5** said slot 4 = `LoadBinary`, 5 = `LinkObject`, 6 = `RegisterStreamables`.
**S4** said slot 4 = `RegisterStreamables`, 5 = `LoadBinary`, and *renamed `0x007D8820` and `0x007D8930`
in the DB accordingly* — the opposite direction from S6's renames. For a period the Ghidra database
held both.

An independent adversarial pass read all four bodies directly and settled it. The true order is
**4 = `LoadBinary`, 5 = `LinkObject`, 6 = `RegisterStreamables`, 7 = `SaveBinary`** — see
[§11.2](#112-error-class-b--the-streaming-quartet-is-rotated-adjudicated--confirmed) for the byte
evidence, the `NiNode` re-confirmation, and the 35-vtable structural check (zero exceptions).

**Why S4 got it wrong, and the lesson.** S4 reconstructed the slot *order* correctly but took the slot
*names* from the existing DB labels — which were themselves the merged-symbols rotation. It inherited
the very error it was auditing. S6's evidence was byte-level read/write direction against `NiStream`,
which is independent of any name in the DB, and that is why it won. **When auditing names, the evidence
must not be downstream of the names.**

**Cleanup DONE — the live Ghidra DB is repaired and verified (2026-07-14).** A dedicated repair pass
re-derived the rule from scratch (it did not take the adjudication on faith) and confirmed it three
independent ways:

1. **Byte probe on `NiObject`** — reproduced the four-body evidence above exactly.
2. **Parent-call chain** — every derived `LoadBinary` calls its base's `LoadBinary`. Seeding
   propagation with *only* the byte-proven `NiObject` quartet resolved **441 functions with zero
   contradictions**.
3. **Vtable harvest from the PE** — **72 / 72** vtables in `.rdata` hold the quartet in memory order
   Load → Link → Register → Save at slots 4..7. **No class deviates.** The rule is rigid.

**81 renames applied.** The DB had been a *mix*, not a uniform rotation — S6 had already correctly
fixed some blocks (`NiProperty`, `NiPointLight`, `NiGravity`, all 13 leaf property classes) while
S4-touched and untouched blocks were still rotated — so the repair diffed every function against
ground truth rather than blindly rotating. 47 already-correct names were left alone. Readback of all
**128** streaming-named functions against ground truth: **zero mismatches, zero duplicate names**
(including the pre-existing duplicate `NiObjectNET_LoadBinary` at both `0x007DB5F0` and `0x007DB630`,
a fingerprint of the half-finished S6 pass). Evidence comments are set on `0x007D8820` and
`0x007D8940` so a future session does not re-invert this.

> [!CAUTION]
> **The naive read/write direction probe is NOT safe to reuse.** "Does it touch `NiStream+0x40` vs
> `+0x44`" **false-positives on ordinary object fields at those offsets** — `NiNode`'s slot 4 came back
> `AMBIGUOUS (reads40=4, writes44=6)` and would have been mislabeled had the probe been trusted. The
> **parent-call chain is the sound discriminator**; the direction probe is only reliable on `NiObject`
> itself, where the stream is the sole pointer in play.
>
> **`LinkObject` (slot 5) cannot be resolved by call-chain at all** — `NiObject::LinkObject` is an empty
> `ret 4`, so derived `LinkObject`s generally don't call up. Four (`0x007D9580`, `0x007DA4E0`,
> `0x007AB880`, `0x007AE270`) are pinned **positionally**, sandwiched between chain-proven slots 4 and 6
> in vtables whose 4/6/7 are independently confirmed. Conclusive, but on the record as *positional*, not
> call-graph, evidence.

**Error class A (the class-name prefixes) remains UNREPAIRED.** The repair fixed only the *role suffix*,
which was its mandate. `0x007E5630` is genuinely `NiNode`'s `LoadBinary` but still carries the prefix
`NiBezierMesh_`. See [§11.1](#111-error-class-a--class-blocks-named-after-a-derived-class).

### 15.5 `NiD3DFrameBuffer` width/height at `+0x48`/`+0x4C`

S1 (from the ctor) says `+0x48` = height, `+0x4C` = width.
S2 (from vtable slots 19/20) says `GetHeight()` → `fb+0x4C`, `GetWidth()` → `fb+0x48`.
**Transposed. One of them is wrong.** The addresses are certain; the labels are swapped in one report.

### 15.6 Can the Gamebryo 1.2 source archive be extracted?

**S3** says yes — `bsdtar -xf` works on `/Users/mward/Downloads/Gamebryo 1.2 Source.rar` where `7z`
fails, and it used `CoreLibs/NiDX8Renderer/*` as a cross-check oracle.
**S6** says no — `7z` reports `Unsupported Method`, partial extractions yield 0-byte headers, and a
real `unrar` is needed.

Not reconcilable from here. **Nothing in this doc rests on the Gamebryo oracle alone** — every S3
claim that cites it also carries independent binary evidence. If the archive *is* extractable, note
that the relevant particle classes live in **`CoreLibs/NiOldParticle/`** (`NiParticleSystemController`,
`NiGravity`, `NiParticleBomb`, `NiPlanarCollider`, `NiSphericalCollider`) — the "old" particle system
is exactly the one BC ships.

### 15.7 `0x008201A0` vs `0x007DD230` — which one is `UpdateWorldData`?

`0x008201A0` (currently `NiFltAnimationNode_vfn37`) appears in **28 distinct vtables**, including all
four lights — it is unmistakably an `NiAVObject`-level shared body. But `0x007DD230` (slot 22) already
wears an `UpdateWorldData` label from S4. **One of the two names is wrong.** S5 declined to rename
`0x008201A0` for exactly this reason and asked for arbitration. Nobody arbitrated.

---

## 16. What this means for OpenBC

Four load-bearing consequences, each with its address:

1. **The cull→sort edge is one function.** `NiTriShape::Draw` (`0x007F2280`) → `NiRender::AccumulateObject`
   (`0x007E2EB0`). Get the accumulate/sort semantics right there and the frame ordering falls out;
   get it wrong and translucent geometry sorts wrong everywhere.
2. **The VB cache is invalidated by a 16-bit revision stamp** at `NiGeometryData+0x32`
   (`GetVertexBufferForGeometry` `0x007C3ED0`). Any geometry mutation that does not bump it renders
   stale forever. This is a behavioural contract, not an implementation detail.
3. **`NiImage` creation routes through a renderer-installed function pointer** (`DAT_009A1694`, set at
   `0x007C0A10`). **With no renderer it is NULL and image creation silently returns nothing** — no
   error, no log. Any headless design must either install a stub there or account for the silent
   failure. See [§10.4](#104-niimage-is-never-instantiated).
4. **There is no headless render kill-switch in the binary.** `DAT_00995A48` looked like one and is
   not ([§10.1](#101-dat_00995a48-is-a-bink-movie-handle-not-a-headless-flag)); it is a Bink `HBINK`.
   The four entry points that must survive a NULL device are `BeginFrame` (vt+0x48), `BeginScene`
   (vt+0x98), `EndScene` (vt+0x9C) and `DisplayFrame` (vt+0x44) — all four are gated on
   `NiD3DRender_IsDeviceLostOrPaused` (`0x007C45B0`) and/or the in-scene flag at `+0x2A8`. That gate,
   not a global flag, is the intended survival path.

---

## See also

- [netimmerse-vtables.md](netimmerse-vtables.md) — vtable maps for 6 core NI classes. **Three claims
  in it are corrected by §10.3.**
- [rtti-class-catalog.md](rtti-class-catalog.md) — 670 classes from RTTI extraction. The 101 NI
  vtables located by S6's oracle (§11.3) are a cross-check.
- [nirtti-factory-catalog.md](nirtti-factory-catalog.md) — 117 NiRTTI factory registrations. The
  `NiRegister_*` functions are the block delimiters that Oracle B (§11.3) depends on.
- [tg-hierarchy-vtables.md](tg-hierarchy-vtables.md) — TG class vtables; §6.6 extends it with the
  UI-draw slots.
- [ui-class-hierarchy.md](ui-class-hierarchy.md) — the UI inheritance tree behind §8.
- [function-mapping-report.md](function-mapping-report.md) — Ghidra naming coverage. §12 explains a
  structural reason its denominator is wrong.
- [../architecture/architecture-overview.md](../architecture/architecture-overview.md) — the COM proxy
  chain that sits under Tier 1.
- [../guides/reading-decompiled-code.md](../guides/reading-decompiled-code.md) — the collapsed-COM-pointer
  failure mode called out in §7.4.
- [../guides/v5-evidence-header.md](../guides/v5-evidence-header.md) — the evidence standard this
  doc's header follows.
