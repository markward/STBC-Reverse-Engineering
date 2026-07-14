# D3D7 geometry submission / vertex buffers (renderer slice 0x007CB000–0x007D8000)

Recon pass 2026-07-14. Oracle: Gamebryo 1.2 `CoreLibs/NiDX8Renderer/*`.

## Extraction gotcha
`/Users/mward/Downloads/Gamebryo 1.2 Source.rar` is **RAR5 with a method 7z cannot decode**
("Unsupported Method" — it silently writes 0-byte files). Use **`bsdtar -xf`**, which works.

## Corrected IDirect3DVertexBuffer7 vtable (a prior recon table was wrong)
`+0x08 Release, +0x0C Lock, +0x10 Unlock, +0x14 ProcessVertices, +0x18 GetVertexBufferDesc,
+0x1C Optimize, +0x20 ProcessVerticesStrided`. This is the real d3d.h order.
`IDirect3D7::CreateVertexBuffer = +0x14`. `IDirect3DDevice7: +0x1C GetDirect3D, +0x50 SetRenderState,
+0x7C DrawPrimitiveVB, +0x80 DrawIndexedPrimitiveVB, +0x8C SetTexture, +0x94 SetTextureStageState`.
`D3DVERTEXBUFFERDESC { dwSize=0x10, dwCaps, dwFVF, dwNumVertices }`.

## Vtable 0x00898AEC is a NiTPointerMap, NOT "geometry-group hooks"
Its 5 slots = 0x7CBD40 (scalar-deleting dtor), 0x7CBCE0 (KeyToIndex = `key % hashSize`),
0x7CBCF0 (KeyEq), 0x7CBD10 (SetValue), 0x7CBD30 (ClearValue, empty). A recon note claiming these
were NiD3DRender vtable slots +0x168..+0x178 is **wrong**. NiTPointerMap: `+0 vtbl, +4 count,
+8 hashSize, +0xC table`; item `{key, value, next}` (0xC bytes). Other instances: 0x00898B0C, 0x00898B20.

## THE DRAW PATH
`NiD3DRender::DrawPrimitive` **0x007C40D0** (this+0x18 = IDirect3DDevice7*, this+0x2A1 = bSoftwareVP)
 → `NiD3DRender::GetVertexBufferForGeometry` **0x007C3ED0** (NiTPointerMap at this+0xCC keyed by
   `*(u16*)(geom+0x30)`; 12-byte chip `{pVB, u16 stamp, u8 bOptimized}`; repacks when
   `stamp != *(u16*)(geom+0x32)`)
 → `NiD3DGeometryGroupManager::PackVertexBuffer` **0x007CB8E0** (FVF build, CreateVertexBuffer,
   Lock(0x2021)/interleave/Unlock)
 → device `+0x7C DrawPrimitiveVB` / `+0x80 DrawIndexedPrimitiveVB`, wrapped in
   `do { draw } while (NiD3DTexturePipelineManager::SetupNextPass 0x007CE040)` for multipass.
Software-VP leg: `ProcessVerticesSW` **0x007D0170** → shared VB with FVF `0xC4|nTex<<8`
(XYZRHW|DIFFUSE|SPECULAR) via `ProcessVertices(TRANSFORM|LIGHT?|CLIP?)`.
Quad/sprite leg: 0x007C1E10 → `GetQuadIndexBuffer` 0x007CBBE0 → DrawIndexedPrimitiveVB(TRIANGLELIST).

## NiD3DGeometryGroupManager — sizeof 0x2C, NO vtable, ctor 0x007CB2C0
`+0x00 IDirect3D7*` (AddRef), `+0x04 IDirect3DDevice7*` (AddRef),
`+0x08 m_dwVBCaps = D3DVBCAPS_WRITEONLY(0x10000)|D3DVBCAPS_SYSTEMMEMORY(0x800)`,
`+0x0C NiTPointerMap<FVF, VBSet*>` (hashSize 37), `+0x1C/+0x20` scratch u16 index buffer,
`+0x24/+0x28` quad index buffer.
Ctor decompiles with 1 param but really takes **3** (D3D7, Device7, bool) — the two identical
`AddRef` lines are the tell that Ghidra collapsed two COM pointers.
**VBSet (0x2C)**: `pVB[0], pVB[1], desc[0], desc[1], u8 ucCurrent` — a per-FVF **double-buffered**
dynamic VB (ping-pong on every `GetSharedVertexBuffer` 0x007CB570).

## NiGeometryData fields proved here
`+0x0A u16 numTexCoordSets` (clamped 8), `+0x20 verts`, `+0x24 normals`, `+0x28 NiColorA* colors`
(4 floats → D3DCOLOR_ARGB), `+0x30 u16 id` (VB cache key), `+0x32 u16 revision`,
`vtbl+0x34 = GetVertexCount()`.

## The range is NOT all geometry
Only 0x7CB2C0–0x7CBE60 is. The rest (found via `(Creation):` log strings):
- **NiD3DTexturePipelineManager** ctor 0x007CBE60, Create 0x007CCD10, sizeof **0x1D90**,
  vtable 0x00888A08. **It owns the geometry group manager at pipelineMgr+0x1D88.**
- **NiD3DRenderStateManager** ctor 0x007D1FF0, Create 0x007D2230, sizeof **0x1E8**.
- **NiD3DTextureManager** ctor 0x007D4B90, Create 0x007D5080, sizeof **0xF8**, vtable 0x00898B58;
  abstract base vtable 0x00898B34 (9 slots, 7 purecall = 0x859A0B).
