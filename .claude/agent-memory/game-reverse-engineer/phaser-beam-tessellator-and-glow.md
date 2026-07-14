# Phaser beam tessellator + glow sprite (closes OQ-B / OQ-C / OQ-F of weapon-firing-mechanics.md)

Date: 2026-07-14. Method: **raw disasm (pefile+capstone)** — 0x004E5040, 0x004E6060, 0x004E6810 are
all **Ghidra corpus holes** (reachable only through vtable DATA pointers).

## Class identities (via GetRTTI stub `B8 <&NiRTTI> C3` in vtable slot 0)
NiRTTI name pointers are 0 in the image — recover the name from the *registration* code shape
`push <&parentRTTI>; push <&"Name">; mov ecx, <&ms_RTTI>; call NiRTTI_ctor(0x00818F20)`.

| vtable | class | note |
|---|---|---|
| 0x0088D5A4 | **PhaserGraphic : NiNode** | own NiRTTI 0x00986368, reg fn 0x004E4050, name str 0x008E0FE0. sizeof 0xF8. ctor 0x004E6AB0 |
| 0x0088D410 | tube mesh, **NiTriShape subclass, NO own NiRTTI** | reports "NiTriShape". sizeof 0x138, ctor 0x004E40A0 |
| 0x0088D4F0 | glow sprite, **NiBillboardNode subclass, NO own NiRTTI** | sizeof 0x144, ctor 0x004E60C0. base vt 0x0088CD48 |
| 0x008898B0 | **NiPointLight** (0x154) | |
| 0x008896CC | **NiTextureModeProperty** | |
| 0x00889694 | **NiVertexColorProperty** | |
| 0x00888A40 | **NiZBufferProperty** | beam: z-test ON, z-write OFF |
| 0x00888A08 | **NiAlphaProperty** | flags 0x0D → blend ON, src=SRCALPHA(6), dst=ONE(0) ⇒ **additive scaled by vertex alpha** |
| 0x00888998 | **NiFogProperty** | |
| 0x0088B730 | **GlowPass : NiExtraData** | attached to beam mesh AND glow sprites — bloom-pass marker |

## NiAVObject layout (recovered as a by-product; high confidence)
+0x14 flags (bit0 = app-culled), +0x18 parent, +0x30 local rot(3x3), +0x54 local translate,
+0x60 local scale, +0x64 world rot, +0x88 world translate, +0x94 world scale.
`SetAppCulled` = vt+0x50 (0x00434180), `GetAppCulled` = vt+0x54 (0x004341A0).
NiGeometryData: +0x08 word vertCount, +0x0C bound center, +0x18 bound radius, +0x20 verts,
+0x28 NiColorA[] (16B, alpha at +0x0C), +0x2C texcoords (8B), +0x32 **word revision counter**
(inc; if it wraps to 0 force 1) — the "geometry changed" stamp.

## Tube mesh (vt 0x0088D410) field map
+0xD0 geomData, +0xE4=0.7, +0xE8=1.0 (view-angle brightness lerp), +0xEC MainRadius,
+0xF0 TaperRadius, +0xF4 CoreScale, +0xF8 TaperMinLength, +0xFC TaperRatio, +0x100 TaperMaxLength,
+0x104 LengthTextureTilePerUnit, +0x108 PerimeterTile, +0x10C TextureSpeed, +0x110 byte flag
("one-ended"), +0x114 NumSides N, +0x118 float[12N] = sin(theta_j) per-vertex alpha weight,
+0x11C float[12N] = j/(N-1)*PerimeterTile per-vertex texture V, +0x120 vec3[N] =
(cos θ, 0, sin θ) with **θ = j·π/(N-1) ⇒ HALF circle**, +0x124 texture scroll accumulator,
+0x128..0x130 beam dir, +0x134 beam length.
Setter `SetDirLen` = 0x004E4EB0. Scroll tick = 0x004E6030 (`+0x124 += dt * TextureSpeed`).

## Tessellator = 0x004E5040 (vtable slot 35 / +0x8C, `__thiscall(NiCamera*)`)
6 rings × N sides × 2 concentric tubes = 12N verts, 20(N-1) tris.
- taper length `t = clamp(0.5*L*TaperRatio, TaperMin, TaperMax)`; if flag==0 and `2t > L` → `t = 0.35L`;
  if flag!=0 and `t > L` → `t = 0.8L`.
- ring axial s (flag==0): `[0, t/2, t, L-t, L-t/2, L]`; (flag!=0): `[0, t/2, t, L, L, L]`.
- **distance width scale** (per end, d = |camera − ring-centre|):
  `d<10 → max(d*0.1, 0.5)` ; `10≤d≤100 → 1.0` ; `d>100 → min(d*0.01, 4.0)`.
  Near ⇒ THINNER (0.5x floor), far ⇒ FATTER (4x cap = anti-sub-pixel).
- `r_start = MainRadius*scale(d@s=t)`, `r_end = MainRadius*scale(d@s=L-t)`,
  ring radii = `[Tr, 0.75r_start+0.25Tr, r_start, r_end, 0.75r_end+0.25Tr, Tr]` (Tr = TaperRadius).
- core tube = shell scaled by **CoreScale in X/Z only** (same s).
- verts: `(R·cosθ, s, R·sinθ)` — axis is **+Y**.
- **U = s*LengthTextureTilePerUnit + scroll**; **V = j/(N-1)*PerimeterTile + rollAngle/π*PerimeterTile**.
- **vertex alpha = (lerp(0.7,1.0,|viewdot|) · sinθ)²** ⇒ soft silhouette edges.
- The camera is also used to compute a **roll quaternion** so the half-tube's open face points at the
  camera, and to frustum-cull (skips only the roll block, not the vertex rebuild).
- Floats byte-verified: 0x8887A8=0.5, 0x88D4EC=0.8, 0x88D4E8=0.35, 0x88BEAC=1.5, 0x888860=1.0,
  0x88C548=10.0, 0x88D0B8=0.1, 0x88CE78=100.0, 0x88D4E4=0.01, 0x888B5C=4.0, 0x889190=0.25.
- 0x004695F0 is just **NiPoint3 operator-** (3-float subtract), NOT a distance/clamp helper.

## PhaserProperty.PhaserWidth (+0xD0) is DEAD for rendering
Only reader in the binary = `PhaserBank::GetPhaserWidth` 0x00570CC0 (`return prop->+0xD0`), reachable
**only** from SWIG (`Appc.PhaserBank_GetPhaserWidth`). No shipped .py calls it. PhaserGraphic's ctor
never passes +0xD0. Every hardpoint SETs it (galaxy.py: 0.3). Beam width comes entirely from
MainRadius/TaperRadius/CoreScale.

## Glow sprite (vt 0x0088D4F0) — impact glow is NOT invisible; earlier "shipped bug" read is WRONG
8 verts / 2 concentric quads (±0.75, ±0.5), texture `Data/Textures/Tactical/PhaserLights.tga`.
+0x12C byte "snap" flag, +0x130 occlusion 0..1, +0x134 lastTime, +0x138 accumulated dt,
+0x13C NiColorA[8], +0x140 child NiTriShape.
- vt slot 25 (+0x64) = **0x004E6060** `Update(float t)`: accumulates dt into +0x138.
- vt slot 35 (+0x8C) = **0x004E6810** `UpdateModelData(NiCamera*)`: throttled at 1/15 s (0x88D5A0),
  raycasts the sprite→camera segment against the set's objects, ramps +0x130 toward 1 (occluded) or
  0 (clear) at **5.0/s** (0x88BD58), then writes **alpha = 1.0 − occlusion into ALL 8 vertex alphas
  every frame** and bumps the geom revision.
⇒ The alpha-zeroing loops in 0x004E6E90 / 0x004E75B0 / 0x004E78B0 are *initialisation* (paired with
+0x12C=1 so the next update SNAPS to the true value). It is an occlusion-fade lens-glow, not a bug.
