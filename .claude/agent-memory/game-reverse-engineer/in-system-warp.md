# In-System Warp (ShipClass) — settled 2026-07-14

Audit of `docs/gameplay/ship-navigation.md` §4. **That section is substantially wrong.** Corpus-only
(reference/decompiled/, no Ghidra).

## Real signature (SWIG-confirmed, `07_audio_input.c` 0x0060adf0)
`char ShipClass::InSystemWarp(ObjectClass* pTarget, float fStandoffDist = 575.0f)` @ **0x005ac6e0**
- default arg literal `0x440FC000` = **575.0f** (Python `Intercept.py` overrides to **295.0**;
  its own comment says "Default InSystemWarpDistance value used to be 575")
- `void ShipClass::StopInSystemWarp()` @ **0x005acdb0**
- `char ShipClass::IsDoingInSystemWarp()` = `*(byte*)(ship+0x210)` (swig 0x0060aeb0)

## The three "constants" — all misdescribed in the doc
- **50.0f** — NOT "the engage distance". It is (a) a hard minimum-distance floor and (b) the
  **radius passed to ProximityManager::GetLineIntersectObjects** (raw imm `0x42480000`).
  The real engage gate is `dist > target->GetRadius() + fStandoffDist`.
- **75.0f** — NOT a "velocity multiplier". It is the **absolute warp speed**: `SetVelocity(unit(dest-pos) * 75.0)`.
- **0.9659258** = cos(15°) — NOT an "arrival" threshold. It is a **facing/alignment gate**:
  if `dot(fwd, unit(dest-pos)) < cos15` the call *aborts* the warp and turns instead.
  (Corroborated: `Intercept.py` `fTowardAngle = 15.0*PI/180`.)
- The `_DAT_008944b0/b4/2e0` **addresses are not verifiable from the corpus** — Ghidra inlines them
  as literals. Only the values are.

## Field map (corrected)
| off | type | what |
|---|---|---|
| +0x210 | byte | **warp-active** (`IsDoingInSystemWarp`) |
| +0x214 | int | **warp target's TGObject ObjID** (`TGObject::GetObjID` = `*(int*)(this+4)`) |
| +0x218 | float | **standoff distance** arg |
| +0x2CC | ptr | **ImpulseEngineSubsystem** (swig 0x0060a130) |
| +0x2D0 | ptr | WarpEngineSubsystem (swig 0x0060a1a0) — *unused by in-system warp* |
- **There is NO ship+0x84 warp flag.** The doc misread Ghidra's `in_ECX[0x84]` (int* indexing) —
  that IS +0x210. Same for `in_ECX[0x85]/[0x86]` = +0x214/+0x218.
- Reset/init that zeroes 0x210/0x214/0x218: **0x005ab970**.

## Gate is the IMPULSE engine, not the warp engine
`ship+0x2CC != 0 && ImpulseEngineSubsystem::GetMaxAccel() > 0`.
- **0x00561230 = ImpulseEngineSubsystem::GetMaxAccel** (swig 0x0061b4f0) — *not* GetMaxSpeed.
  ⚠ corrects `impulse-engine-subsystem.md`, which called 0x00561230 GetMaxSpeed.
  **0x00561230 = GetMaxSpeed** is what `StopInSystemWarp` uses to clamp velocity back down.
  → 0x00561230 = **GetMaxSpeed** (swig 0x0061b480); **0x00561330 = GetMaxAccel** (swig 0x0061b4f0).
- No cloak gate anywhere in either function.

## Obstacle-avoidance ignore-list — the 4 class IDs (SWIG-resolved)
`0x800E = Nebula` · `0x80DE = PlacementObject` · `0x80E2 = GridClass` · `0x8125 = ProximityCheck`
(doc guessed "fighter, projectile, dynamic-effect, AI-flag" — all wrong). All four are
non-solid marker/volume classes. Resolved via `swig_Nebula_Cast` 0x006139b0 /
`swig_PlacementObject_Cast` 0x00637860 / `swig_GridClass_GetNumClassObjects` 0x006391f0 /
`swig_ProximityCheck_Cast` 0x00615090.

## The event: ET_IN_SYSTEM_WARP = 0x008000EF — carries a BOOL
Both engage and stop post 0x8000EF, but it's a **TGBoolEvent** (0x28 bytes, vtable `PTR_FUN_00889a5c`):
engage sets `event+0x19 bit0 = 1`, stop leaves it 0. `Bridge/ScienceMenuHandlers.InSystemWarp()`
reads `pEvent.GetBool()`. Doc's C5 ("listeners must consult ship state") is wrong.
`ET_EXITED_WARP` is a **real shipped constant** (App.py) — for the *warp engine*, not this. Doc calls
it "fabricated"; it isn't, it's just a different feature.

### ET_ enum run (byte-anchored, contiguous — verified against 0x8000E1/E3/E5/E9/D7/D9/DF)
`ET_SET_PHASER_LEVEL=0x8000E0 … ET_START_WARP_NOTIFY=0x8000EC, ET_START_WARP=0x8000ED,
ET_SET_WARP_SEQUENCE=0x8000EE, ET_IN_SYSTEM_WARP=0x8000EF`
(mine App.py's declaration order, anchor on any known ID — the SWIG const table is emitted in order.)

## Not replicated
- No 0x210/0x214/0x218 anywhere in `09_multiplayer_game.c`. In-system warp is **purely local**;
  remotes only see the resulting position/velocity via StateUpdate (0x1C).
- Opcode **0x10 → `Handler_PythonEvent_0x06(msg, &DAT_008000ed)` = ET_START_WARP** — that's the
  **WarpEngineSubsystem** (out-of-system) warp, handled by `ShipClass::StartWarpHandler`
  @ **0x005b2810** (a Ghidra `LAB_` — **no body in the corpus**). Unrelated to in-system warp.

## Per-tick driver = PYTHON, not C++
No C++ Update reads +0x210 to move the ship. `AI/PlainAI/Intercept.py::Update()` calls
`pShip.InSystemWarp(pObject, self.fInSystemWarpDistance)` **every AI tick (0.4s ±0.2s)**, gated on
`self.fMaximumSpeed == 1.0e20`. Each call re-plans and re-issues `SetVelocity`. Physics integrates.

## Side effects the doc omits
- Weapons are **hard-disabled while warping**: `FUN_00584600` and `FUN_00584930` (WeaponSystem)
  both bail on `owner->+0x210 == 1`.
- Looping sound `"InSystemWarp"` (`sfx/Bridge/bridge_loop_warp.wav`, LoadBridge.py:374) plays only
  when the warping ship == the local player's ship (`FUN_004069b0` = `PlayWindow+0x54`).

## Helper names recovered (SWIG)
- 0x005a04c0 `PhysicsObjectClass::SetVelocity` (writes `ship->+0x18` body +0x98/9C/A0)
- 0x005a05a0 `PhysicsObjectClass::GetVelocity`
- 0x005ac470 `ShipClass::SetImpulse(float throttle, TGPoint3* loc, int)` → +0x1F8/+0x1FC../+0x208, +0x1E4=1
- 0x005ad3a0 `ShipClass::TurnTowardLocation(TGPoint3*)`
- 0x005a7cf0 `ProximityManager::GetLineIntersectObjects(start, end, radius, flag)`
- 0x005a8320 `ProximityManager::GetNextObject` · 0x005a8350 `EndObjectIteration`
- 0x0056c350 `ShipSubsystem::IsDisabled` (cond +0x34 < GetDisabledPercentage 0x0056b960)
- vtable: **+0x94 = GetWorldLocation** (float*), **+0xAC = GetWorldForward**, **+0xE4 = GetBound**
  (bound+0xC = radius; proven by `swig_ObjectClass_GetRadius`), **+0x08 = IsA(id)**
- ProximityManager lives at `Set + 0xF4`; Set is at `ship + 0x20`.
