# NiD3DRender core (slice S2: 0x007bfcf0–0x007c8000)

Full report: the 55-slot vtable table + struct map were produced 2026-07-14. Key facts:

## Vtable @ 0x00898984 — 55 slots (0xDC bytes). Abstract NiRender @ 0x00898E50 (purecall = 0x00859A0B).
Slot 55 (+0xDC) is NOT a slot — it is the start of the NiTPointerMap vtable at 0x00898A60.

Highest-value slots (all recovered by RAW CAPSTONE DISASM — **Ghidra has no function at most of them**):
- +0x00 GetRTTI (0x007C0120 → &NiRTTI_NiD3DRender @0x9A1160)
- +0x28 scalar deleting dtor (0x007C0130 → real dtor 0x007C0EA0)
- +0x34 GetRendererCaps → `*(this+0x2A4)`
- +0x44 **DisplayFrame** (0x007C1480, tail-call fb->0x007CAD30)
- +0x48 **BeginFrame(NiRect<float>* port, uint clearFlags)** (0x007C1490) — SetViewport + Clear
- +0x4C GetHeight (fb+0x4C) · +0x50 GetWidth (fb+0x48) · +0x58 GetBuffer(uint)
- +0x5C BlitImageToBackBuffer(NiDDImage*) — IDirectDrawSurface7::Blt
- +0x60 SetBackgroundColor → +0x298 · +0x64 SetStencilClearValue → +0x29C
- +0x98 **BeginScene** (0x007C1330) · +0x9C **EndScene** (0x007C13A0)
- +0xA0 AddLight(NiLight*) → lightMgr +0xC0
- +0xA4 **SetCameraData(loc, right, up, dir, frustum, port)** (0x007C16F0) — 6 args, SetTransform VIEW+PROJ.
  Signature matches Gamebryo NiRenderer::SetCameraData verbatim.
- +0xA8 SetWorldTransform · +0xAC SetScreenSpaceCameraData(bool) · +0xB0 RestoreCameraData
- +0xB4/+0xB8 RenderTriShape (D3DPT 4) · +0xBC/+0xC0 RenderTriStrip (5) · +0xC4 RenderParticles
  · +0xC8 RenderLines (2) · +0xCC TriFan (6)
- +0xD8 **PurgeGeometry(NiObject*)** (0x007C44C0) — evicts from the +0xCC map

## CORRECTIONS to the 2026-07-14 recon brief
1. **+0x98 (0x007C1330) is NOT SetCameraData — it is BeginScene.** SetCameraData is +0xA4 (0x007C16F0).
2. **The "37-dword render-state cache at this+0xD8" does not exist.** `0x25` at +0xD4 is a HASH SIZE
   (37, prime), and the NiAlloc(0x94) at +0xD8 is 37 **bucket heads**. `this+0xCC` is an
   **NiTPointerMap<ushort, NiD3DGeomData*>** — the *cached geometry* (vertex-buffer) map.
   Proof: dtor 0x007C0EA0 logs "(Shutdown): Destroying cached geometry" while walking those buckets,
   and warns "Vertex buffer has ex[isting refs]" on a nonzero release. The real render-state cache is
   a separate object at `this+0xB8`.

## NiTMapBase 5-virtual layout (vtable 0x00898A60) — reusable across the whole binary
0 dtor · 1 KeyToHashIndex (`key % this->m_uiHashSize`) · 2 IsKeysEqual · 3 SetValue(item,k,v) · 4 ClearValue.
Instance: {vtable, m_uiCount, m_uiHashSize, m_ppkHashTable}. Node: {key, value, next} (0xC bytes).
The global NiRTTI factory map (NiRegister_*, vtables 0x0088B7C4/0x0088B7D8) uses the SAME shape,
also 37 buckets.

## NiTArray/NiTPrimitiveArray layout (vtable 0x00898A74 — ONE virtual, the dtor)
{vtable, m_pBase, m_uiMaxSize, m_uiSize, m_uiCount, m_uiGrowBy} = 0x18 bytes.
Confirmed independently from NiObject::GetViewerStrings (0x007E3210).

## The "two mystery sub-object vtables" — SOLVED
The .rdata block after 0x00898984 holds FIVE vtables (MSVC groups per .obj):
| 0x00898A60 | 5  | NiTPointerMap (cached-geometry map @ render+0xCC) |
| 0x00898A74 | 1  | NiTPrimitiveArray<NiD3DFrameBuffer*> (@ render+0x1C) |
| 0x00898A78 | 1  | unknown 8-byte NiRefObject-shaped obj (alloc'd in NiFactory_NiD3DRender) |
| 0x00898A7C | 12 | **NiDDImage**       (NiRTTI 0x9A1218, parent NiImage @0x9A1648) |
| 0x00898AB4 | 12 | **NiDDBufferImage** (NiRTTI 0x9A1230, parent NiDDImage) |
The "slots 63-71 mirror 77-85" artefact = the two NiDDImage vtables sharing inherited NiImage bodies.

## NiD3DRender struct (sizeof 0x2AC) — key offsets
+0x14 IDirect3D7* (QI with GUID @0x0089DCC0) · +0x18 IDirect3DDevice7*
+0x1C NiTPrimitiveArray<NiD3DFrameBuffer*> · +0x34 current NiD3DFrameBuffer*
+0x38/+0x58/+0x78 three candidate Z-buffer DDPIXELFORMATs · +0x98 the chosen one (+0x9C dwFlags,
   &0x4000 = DDPF_STENCILBUFFER)
+0xB8 render-state mgr (0x007D2230) · +0xBC shader/lighting (0x007CCD10) · +0xC0 light mgr (0x007D11A0)
+0xC4 texture mgr (0x007D4950) · +0xC8 NiD3DGeometryGroupManager · +0xCC cached-geometry map
+0x10C world transform (NiMatrix3+NiPoint3) · +0x134 near · +0x138 (far-near)
+0x13C VIEW matrix · +0x17C PROJECTION · +0x1BC/+0x23C ortho · +0x1FC identity
+0x27C D3DVIEWPORT7 · +0x298 bg D3DCOLOR · +0x29C stencil clear · +0x2A4 caps bits · +0x2A8 in-scene flag

Caps bits at +0x2A4: 0x01 valid · 0x02 needs-square-tex · 0x04 mgrs-created · 0x40 aniso/alpha ·
**0x80 stencil** · 0x100 truecolour · 0x200 W-fog.

**NiRender clear-flag enum: 1 = BACKBUFFER, 2 = STENCIL, 4 = ZBUFFER** (BeginFrame remaps them to
D3DCLEAR_TARGET/ZBUFFER/STENCIL; stencil is masked off unless caps & 0x80).

## Headless-server relevance
Only 4 entry points must survive a NULL device: BeginFrame (+0x48), BeginScene (+0x98),
EndScene (+0x9C), DisplayFrame (+0x44). All are gated on NiD3DRender_IsDeviceLostOrPaused
(0x007C45B0) and/or the in-scene flag at +0x2A8.

## Named this session (Ghidra)
0x007C09C0 NiD3DRender_Create · 0x007C0EA0 NiD3DRender_dtor · 0x007C3480 NiD3DRender_CreateD3DDevice ·
0x007C13A0 NiD3DRender_EndScene · 0x007C1E10 NiD3DRender_RenderParticles ·
0x007C45B0 NiD3DRender_IsDeviceLostOrPaused · 0x007C4910 / 0x007C49A0 (array/map dtors) ·
0x007C2F00/2F20/2F40 GetDefault{Software,Hardware,Any}Device.
