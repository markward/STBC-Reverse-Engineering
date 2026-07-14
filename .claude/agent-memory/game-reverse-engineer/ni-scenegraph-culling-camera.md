# NI Scene Graph: Culling, Camera, Accumulators (slice 0x007d8000-0x007e8000, 2026-07-14)

Full report: renderer-S4 pass. Everything below is byte-verified against the PE + Ghidra.

## ⚠️ STANDING WARNING: the NI class blocks are MISLABELED in the merged symbols
The address-symbol blend named each NI class *block* in `.text` after a **derived** class instead of
the base class the block implements. Confirmed wrong across 7 blocks (~35 functions), now fixed in
Ghidra for 0x007d8000-0x007e8000. **Assume the same error continues past 0x007e8000**
(NiGeometry/NiTriBasedGeom/NiTriShape/NiClusterAccumulator/NiAlphaAccumulator).

Examples of what was wrong: `NiColorData_ctor` @0x007d87a0 = **NiObject::NiObject**;
`NiBezierMesh_ctor` @0x007e37c0 = **NiNode::NiNode**; `NiClusterAccumulator_StartAccumulating`
@0x007d8ee0 = **NiAccumulator::StartAccumulating**; `NiEnvMappedTriShape_vfn31` @0x007f2280 =
**NiTriShape::Draw** (still unfixed — outside my slice).

**Oracle to check any NI name in one step:** each block starts with a `NiRegister_X` function that
passes the literal class-name string. And every NI vtable's slot 0 is `mov eax, <ms_RTTI>; ret` —
dump `.rdata` and detect that shape to find exact vtable starts (they are packed, no padding).

## Vtables (exact, from PE .rdata)
| Class | Vtable | Slots | ms_RTTI | Ctor |
|---|---|---|---|---|
| NiObject | 0x00898B94 | 12 | 0x009A1468 | 0x007D87A0 |
| NiObjectNET | 0x00898C48 | 12 (adds 0) | 0x009A1500 | 0x007DAC80 |
| NiAVObject | 0x00898CA8 | 39 | 0x009A1578 | 0x007DC0C0 |
| NiRender | 0x00898E50 | 55 (abstract) | 0x009A1720 | 0x007E2C40 |
| NiNode | 0x00898F2C | 44 + 6-slot secondary @0x00898FDC | 0x009A1870 | 0x007E37C0 |
| NiCamera | 0x0089902C | 41 | 0x009A1908 | 0x007E7AF0 |
| NiAccumulator | 0x0088D2A0 | 15 (abstract) | 0x009A1490 | 0x007D8EC0 |

Key NiAVObject slots: +0x34 GetWorldBound (`lea eax,[ecx+0x1C]`), +0x50 SetAppCulled, **+0x54
GetAppCulled**, **+0x68 IsVisible**, **+0x7C Draw(NiCamera*) ← the polymorphic submit hook**,
+0x8C/+0x90 pre/post-draw.
NiAccumulator: **+0x30 StartAccumulating(NiCamera*), +0x34 FinishAccumulating(), +0x38
RegisterObject(NiAVObject*) [__purecall]**.

## THE PER-FRAME PIPELINE
```
NiCamera_BeginFrame      0x007E7F70  -> renderer vt[+0x48]
NiCamera_RenderScene     0x007E7FA0  <<< driver
  renderer vt[+0xA4] SetCameraData(loc,right,up,dir,frustum,port)   [6 args]
  renderer vt[+0x98] BeginUsingCamera(camera)                        [1 arg]
  if (scene(+0x16C) && scene->IsVisible())
      acc = renderer->+0x08; acc->StartAccumulating(cam)   [vt+0x30]
      NiAVObject_Cull(scene, cam)   0x007DCB80   *** TRAVERSAL ***
      acc->FinishAccumulating()     [vt+0x34]    (sorted flush)
  renderer vt[+0xAC] BeginScreenPolygons
  for i < cam->+0x17C: NiScreenPolygon_Draw(poly, renderer)  0x007E6CF0
  renderer vt[+0xB0] EndScreenPolygons ; vt[+0x9C] EndUsingCamera
NiCamera_DisplayFrame    0x007E81B0  -> renderer vt[+0x44]
```
`NiAVObject_Cull` 0x007DCB80: GetAppCulled gate → per-plane `NiBound::WhichSide` (**0x008124F0**:
`d=dot(n,c)-pd`; `<=-r`→2 OUTSIDE, `>=r`→1 INSIDE, else 0) → **128-bit plane mask on the CAMERA at
+0x208** (an ancestor fully inside a plane disables that plane for its whole subtree; restored on
exit) → vt[+0x8C]/[+0x7C]/[+0x90].
`NiNode_Draw` 0x007E46F0 (slot 31) recurses into children.
`NiTriShape::Draw` 0x007F2280 → **`NiRender_AccumulateObject` 0x007E2EB0** = the ONLY cull→sort edge:
`if (m_spAccumulator(+0x08) && m_spAccumulator->vt[+0x38](geom)) return true; // deferred`.
NiGeometry/NiTriBasedGeom do NOT override slot 31 — all accumulator traffic starts at 0x007F2280.

**NI 3.1 has no NiCullingProcess / NiVisibleArray — the NiCamera IS the culling context.**

## NiCamera struct (sizeof 0x224, triple-confirmed)
```
0x000-0x0C7 NiAVObject base (flags byte +0x14; NiBound m_kWorldBound +0x1C)
0x114 m_kWorldLocation  0x120 m_kWorldRight  0x12C m_kWorldUp  0x138 m_kWorldDirection (NiPoint3)
0x144 NiFrustum {-.5,+.5,+.5,-.5,1,2}   0x15C NiRect port {0,1,1,0}   (both exact NI defaults)
0x16C NiNode* m_spScene  (refcounted; Released in NiCamera_dtor 0x007E7DB0)
0x170 NiTObjectArray<NiScreenPolygon*>  {vptr,base,max=5,SIZE@0x17C,count,growby}
0x188 NiRender* m_spRenderer            <-- written as [0x62] by UtopiaModule::CreateRenderer
0x18C NiTObjectArray<NiPlane*>          {vptr,BASE@0x190,max=6,size,count,growby}
0x1A4 uint m_uiPlaneCount = 6
0x1A8 NiPlane[6] world frustum planes (16B each; rebuilt by NiCamera vt slot 37 = 0x007E8780)
0x208 uint[4] plane-active bitmask      <-- the hierarchical-cull optimization
0x218 ptr / 0x21C =6 / 0x220 =1.0f      (unresolved)
```
NiTObjectArray layout = `{vptr, m_pBase, m_uiMaxSize, m_uiSize, m_uiCount, m_uiGrowBy}` (24 B).
NiNode sizeof 0xE8; m_kChildren array at +0xC8, **size at +0xD4**; ctor sets flags |= 8 (the bit
IsVisible reads).

## Corrections to published docs
- Recon note "renderer vt[+0x98] = SetCameraData 0x007C1330" is **WRONG**. +0xA4 (0x007C16F0) is
  SetCameraData (6 args); +0x98 is BeginUsingCamera (1 arg).
- `docs/engine/netimmerse-vtables.md`: the vtable at 0x00898D44 is **NiRawImageData** (RTTI
  0x009A15D0), not "possibly NiCamera". NiNode is **44** slots (not 43) + a 6-slot secondary at
  0x00898FDC; its vtable is written by the **ctor 0x007E37C0**, not the factory.
