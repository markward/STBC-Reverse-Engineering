# Torpedo visual animation controller (FUN_004F5520) — SOLVED 2026-07-14

Closes **OQ-A of docs/gameplay/weapon-firing-mechanics.md**. Client-side visual only; no
network/authority relevance (dedicated server never builds these).

## The class
`FUN_004F5520` (0x004F5520) = ctor of a **0x64-byte custom NiTimeController subclass**.
- vtable **0x0088DD20** (20 slots; 0x0088DD70 is a float 3.3333, not slot 20)
- base ctor `0x007D9B60` (Ghidra merged symbol says `NiAlphaController_ctor`; it lives in the same
  0x7D9xxx/0x7DAxxx block as `NiTimeController::SetTarget` @ **0x007DA2C0** = vtable slot 16 (+0x40),
  which writes `this[10]` (+0x28 = m_pkTarget) and links into the target's controller list via
  `this[0xB]` (+0x2C = m_spNext)). Base-class NAME is medium confidence; base FAMILY (NiTimeController)
  is certain.
- Only ONE caller: `FUN_004F4630` (the photon/quantum torpedo billboard builder), at 0x004F527F.
- Ghidra has **no function** at 0x004F5780 / 0x004F5BA0 / 0x004E3530 — raw-disassemble.

**Overridden vtable slots**: 0 = 0x004E3530, 10 (+0x28) = 0x004F5BB0 (scalar dtor -> 0x004F5BD0),
**14 (+0x38) = 0x004F5780 = Update(float t)** [`ret 4`, uses m_fLastTime], 19 (+0x4C) = 0x004F5BA0.
Slot 16 (+0x40) = inherited `NiTimeController::SetTarget`.

## Field map (0x64 bytes)
| off | type | meaning | ctor arg |
|---|---|---|---|
| +0x20 | float | `m_fLastTime`, init **-FLT_MAX** (`-DAT_0089A730`) — the "first update" sentinel | — |
| +0x28 | ptr | m_pkTarget (NiTimeController) — set to the billboard ROOT by SetTarget | — |
| +0x30 | float | **spin rate** (rad/s) | arg2 |
| +0x34 | float | spin angle accumulator (init 0) | — |
| +0x38 | NiAVObject* | **spin target = the billboard ROOT** (0xE8 NiBillboardNode) | arg3 |
| +0x3C | float | scale LO | arg4 |
| +0x40 | float | scale HI | arg5 |
| +0x44 | float | pulse phase accumulator (init 0) | — |
| +0x48 | float | **pulse rate** (rad/s) | arg6 |
| +0x4C | NiAVObject* | **scale target = the glow-quad NiTriShape** | arg7 |
| +0x50 | float | flare **period** P | arg8 |
| +0x54 | float | flare respawn window = **2P** | arg9 |
| +0x58 | int | **flareCount** (8 photon / 12 quantum) | arg10 |
| +0x5C | float* | `NiAlloc(flareCount*4)` — per-flare START TIMES | — |
| +0x60 | NiTriShape* | **the flare-star mesh** (AddRef'd) | arg11 |

## Update (0x004F5780) — YES, the torpedo animates, 3 ways
1. **First frame** (`m_fLastTime < 0`): seed every `startTimes[i] = t - rand01()*P` (de-phases flares).
2. **SPIN**: `angle += dt*rate`; wrap at `DAT_009A28D0` (=2π); if overshoot > 4π re-randomise into
   [0,2π). Then `NiMatrix3::MakeYRotation(angle)` (**0x00813540**) copied (**0x008136C0**) into
   `spinTarget+0x30` → **sets the billboard root's local rotation matrix to a pure Y spin.**
3. **SCALE PULSE**: `phase += dt*pulseRate`; wrap at `DAT_009A28D4` (=**π**, so `sin` never goes
   negative); `scaleTarget->+0x60 = fabs(lo + sin(phase)*(hi-lo))` → **the glow quad's local scale**
   (NiAVObject m_kLocal: rot @+0x30..0x53, translate @+0x54..0x5F, **scale @+0x60**).
4. Calls **0x004F5600** = the flare-alpha animator, then `m_fLastTime = t`.

## 0x004F5600 — per-flare-quad vertex-alpha trapezoid
Colors = `ctrl[+0x60]->+0xD0 (modelData) ->+0x28 (m_pkColor, NiColorA stride 16)`.
Per flare i: `u = (t - start[i]) / P`; if `u > 1` the flare RESPAWNS with a randomized new start.
Then alpha, with hard-coded constants (all byte-verified in .rdata):
```
u <  0.30 (DAT_0088CB58) : a = u * 3.3333333 (DAT_0088DD70)        // fade in
u <  0.70 (DAT_0088CB5C) : a = 1.0                                  // hold
u <  1.00 (DAT_00888860) : a = 1.0 - (u - 0.70) * 3.3333333         // fade out
else                     : a = 0
```
written into all 4 verts (`DAT_008E1060` = **int 4**) of that quad, at color offset +0xC.
This is why the class descends from the alpha-controller family.

## Constants (byte-verified)
`0x00888B54`=0.0 · `0x00888DBC`=3.0518509e-05 (1/32767, the rand() scale) · `0x00888860`=1.0 ·
`0x0088CB58`=0.3 · `0x0088CB5C`=0.7 · `0x0088DD70`=3.3333333 · `0x0088C5AC`=0.4 (flare quad half-size)
· `0x0089A730`=FLT_MAX · `0x0088CE78`=100.0 · `0x008887A8`=0.5 · `0x008E1060`= int 4.
BSS math globals (uninit in file, set by 0x00812D50/0x00812D70): **`0x009A28D4` = π**,
**`0x009A28D0` = 2π** (`= 2 * [0x9A28D4]`), `0x009A28CC` = π/2.

## FUN_004F58D0 / torp+0x168 — it is a LIGHT, not a camera
`FUN_004F58D0(this = the model ROOT)` = a **dynamic-cast**: fetch child[0] (`FUN_004321A0(this,0)`,
container at root+0xD4), call `GetRTTI()` (vtable slot 0), walk the NiRTTI parent chain (`+4`) looking
for **`DAT_009A22A0`** — the NiRTTI of the class whose vtable is **0x008898B0**, i.e. the
**NiDirectionalLight-family node (0x154 bytes)** that `FUN_004F4630` attaches as the root's FIRST child.
Returns it or NULL. Cached at **torp+0x168** by `FUN_00578730`.

`Torpedo::Update` (0x00578A30) uses it for **dynamic lighting of nearby ships**, not flare modulation:
for the target (`torp+0x128`) and the firing ship (`torp+0x118`), look the object up
(`FUN_00434E00(torp+0x20, id)`), and if `|shipPos - torpPos|² <= (light[+0x14C] * 100.0)²` then
`ship->vtable[0xD8](light)` (attach effect) unless `ship->vtable[0xE0]()` says it's already attached;
otherwise `ship->vtable[0xDC]()` (detach). **The "flare modulation off the torpedo→camera/parent
vector" speculation is REFUTED.**

Other Torpedo::Update fields: +0x14 lastTime (dt clamped to 0.001 max, `DAT_00888B4C`), +0x138 lifetime
(hits 0 → +0x24 = dead, calls 0x005A05C0), +0x140 guidance time left (→ `Torpedo::Guide` 0x00578CB0),
+0xF0/+0x16C guidance enables, +0x150..0x158 cached world pos, **+0x130 = the DISRUPTOR flag**.

## Disruptor
`FUN_004DD250` (via 0x005786A0) **does NOT create this controller** — `FUN_004F5520` has exactly one
xref. The disruptor builds a procedural ring/helix NiTriShape subclass (vtable 0x0088D138) with a
4-entry taper table (`DAT_0088D11C..0088D134`) and a `2π/N` angular step, then is animated **from
`Torpedo::Update` directly**: `if (torp+0x130) call FUN_00578800`, which reads the torpedo velocity
(`0x005A05A0`) and rebuilds/orients the bolt. No NiTimeController.
`FUN_00578730` explicitly sets `torp+0x130 = 0` for the photon/quantum path.
