> [docs](../README.md) / [gameplay](README.md) / bridge-rendering.md

---
title: Bridge Rendering & VFX (viewscreen compositing, BridgeEffectAction particles, LCARS/light LUT remap, alert states)
type: reference
audience: re-engineer
validated: 2026-07-14
methodology: FUNCTION_DOC_WORKFLOW_V5
binary:
  name: stbc.exe
  base: 0x00400000
status: partial
status_note: >
  Every load-bearing claim below is anchored in the live Ghidra DB (project ~/stbc) or in
  reference/scripts/. The doc is `partial` rather than `verified` for four reasons, all recorded
  as Open Questions in §10: (a) the discriminator `event+0x58` that selects OnHullDamageEvent's
  two branches is not semantically identified; (b) the particle key-array layout behind
  AddColorKey/AddAlphaKey/AddSizeKey (vtable +0x6C et al.) was not decompiled; (c) the reader of
  CameraObjectClass+0xE4 — the last gap in the viewscreen compositing story — was not found;
  (d) the LCARS ON/OFF colour constants live in .bss and are not statically recoverable.
  This doc also RETRACTS a claim carried by bridge-character-system.md (§9).
evidence:
  - claim: "The viewscreen is NOT a render-to-texture. It is a second full render pass of the space set, through a cloned throwaway NiCamera, into a screen-space sub-rect of the back buffer, drawn BEFORE the bridge geometry."
    address: 0x00678A80
    function: ViewScreenObject_RenderViewscreen
    completeness: high
    confidence: high
    note: "list_strings filtered on `NiRendered` returns ZERO hits — there is no NiRenderedTexture / NiRenderedCubeMap in the binary at all. RenderViewscreen builds a temp NiCamera (NiAlloc(0x224), 0x00678C30) cloning the space camera's rotation/translation/frustum but taking the BRIDGE camera's renderer (+0x188); projects the viewscreen model's 8 bbox corners through the bridge camera (0x006771A0) to get a normalized screen rect; pushes viewport (0x005140E0); shears the frustum into the sub-rect (0x00677540); then calls the SPACE set's own RenderWithCamera via vtable+0x64 with (bLock=1, bPresent=0, bOverlay=0); then pops (0x00514260)."
  - claim: "BridgeSet::Render (0x00665F20) is the ONLY vtable override distinguishing bridge render from space render; it runs the viewscreen pass first, then the bridge pass"
    address: 0x00665F20
    function: BridgeSet_Render
    completeness: high
    confidence: high
    note: "SetClass vtable base 0x00888A7C, BridgeSet vtable base 0x00894830. Slot +0x68 Render(): SetClass 0x00410730, BridgeSet 0x00665F20 (OVERRIDE). Slots +0x60 Update and +0x64 RenderWithCamera are inherited unchanged. BridgeSet::Render gets the active camera (0x00412FD0 -> 'maincamera'), calls ViewScreenObject::RenderViewscreen (0x00678A80) if BridgeSet+0x13C != 0, then renders the bridge with (bLock=0, bPresent=1, bOverlay=1). BridgeSet+0x13C = ViewScreenObject*, proven by BridgeSet_Create (0x00665CC0) zeroing param_1[0x4f] and BridgeSet_SetViewScreen (0x00665F00) writing it."
  - claim: "A set is 'rendered' if it is the current set OR the bridge is current and the viewscreen's camera lives in that set — so the space scene IS traversed while the bridge is up"
    address: 0x00416230
    function: SetClass_CalcIsRendered
    completeness: high
    confidence: high
    note: "CalcIsRendered writes bIsRendered to SetClass+0x10D. It returns true immediately if DAT_0097E9C4 (m_pRenderedSet) == this; otherwise it binary-searches m_apSets for the set named 'bridge' (s_bridge_008d866c) and, if the bridge is the rendered set and bridge+0x13C (viewscreen) is non-NULL, fetches the viewscreen's active camera (0x00678990) and returns true iff that camera's containing set (+0x20) == this. Zero Python callers of IsRendered/CalcIsRendered — it is an internal render-graph query."
  - claim: "SetManager is a static global at 0x0097E9C0; exactly one set is the rendered set at a time"
    address: 0x004182F0
    function: SetManager_MakeRenderedSet
    completeness: high
    confidence: high
    note: "Fields: 0x0097E9C4 m_pRenderedSet, 0x0097E9C8 m_apSets[] (name-sorted, binary-searched), 0x0097E9CC m_iSetCount. This reconciles MakeRenderedSet's this+0x4/+0x8/+0xC with CalcIsRendered's DAT_0097e9c4/c8/cc — same memory. MakeRenderedSet upcalls Python Camera.PlayerCameraAsViewscreen on entering the set named 'bridge', and Camera.PlayerCameraAsSpace on leaving. SetManager::Render (0x00418660) is one line: m_pRenderedSet->vtable[+0x68]()."
  - claim: "UtopiaModule::RenderFrame (0x0043B4F0) falls back to RenderDefaultCamera when there is no rendered set or a Bink movie is playing"
    address: 0x0043B4F0
    function: UtopiaModule_RenderFrame
    completeness: high
    confidence: high
    note: "`if ((DAT_0097e9c4 == 0) || (0 < DAT_00995a3c)) { DAT_0099d240 = *(module + 0x28); FUN_004433e0(); } else { FUN_007ef300(); FUN_00418660(); FUN_007ef320(...); }`. UtopiaModule vtable slot at 0x00889B8C."
  - claim: "SetClass::RenderWithCamera opens with a global render-suppress flag DAT_00995A48 and performs a two-pass split-Z render; there is NO alpha/transparency sort pass"
    address: 0x004107D0
    function: SetClass_RenderWithCamera
    completeness: high
    confidence: high
    note: "First statement is `if (DAT_00995a48 != 0) return;` — RenderDefaultCamera gates on the same global. Split-Z: builds per-object depth intervals into DAT_0097E99C, qsorts them (comparator LAB_00410780, element width 8), sweeps for an empty depth gap, and if found runs TWO FUN_007E7F70 (BeginFrame) passes with different near/far. Split-Z master gate is DAT_008D8B30. Culling via FUN_008124F0 against the camera's plane array (pCam[0x64]); result 2 = reject. The 2D overlay pass (bOverlay-gated) is FUN_0072A690 -> FUN_00728420 -> children's vtable[+0xFC] (the TGWindow tree). Present is bPresent-gated (FUN_007E81B0). Only 2 readers of DAT_00995A48 exist in reference/decompiled/ (01_core_engine.c:9477, 02_utopia_app.c:9766) and NO writer — see Open Question OQ4."
  - claim: "swig_SetClass_SetSplitLargeZRenders takes a pSet but writes a CLASS-STATIC global — setting it on one set changes split-Z for every set"
    address: 0x005F0BC0
    function: swig_SetClass_SetSplitLargeZRenders
    completeness: high
    confidence: high
    note: "The wrapper accepts a pSet argument but writes global DAT_008D8B30 at 0x005F0BEB and never touches the unpacked `this`. The getter reads the same global. Shipped quirk."
  - claim: "BridgeObjectClass (RTTI 0x8019) contains ZERO particle code and ZERO NiLight/NiDynamicEffect code"
    address: 0x00661460
    function: BridgeObjectClass_Ctor
    completeness: high
    confidence: high
    note: "sizeof 0x144 (FUN_00717b70(0x144) in BridgeObjectClass_Create 0x00661360). vtable PTR_FUN_008946f0. The class never references NiLight, NiAmbientLight or any NiDynamicEffect; and it constructs no particles — particles come from the game's GENERAL EffectAction system (see BridgeEffectAction). All bridge 'lighting' is faked via a per-vertex-colour LUT remap plus NiMaterialProperty greyscale scaling."
  - claim: "Bridge lighting is a per-vertex-colour LUT remap + NiMaterialProperty greyscale scaling — ApplyLightLevel (0x00663910) and ApplyLUTToVertexColors (0x00663A40)"
    address: 0x00663910
    function: BridgeObjectClass_ApplyLightLevel
    completeness: high
    confidence: high
    note: "ApplyLightLevel writes min(level,1.0) into the 'Dim_Material' NiMaterialProperty at +0xA4 as an RGB triple (+0x40/+0x44/+0x48) and sets the dirty bit (mat+0x14 |= 1). It then builds TWO 256-byte LUTs (FUN_00459130, FUN_00459160) — one from `level`, one from the steeper clamp((level-0.4)/0.6, 0, 1) (DAT_0088C5AC=0.4, DAT_00894814=1/0.6) — and hands them to ApplyLUTToVertexColors (0x00663A40), which recurses the scene graph and, on NiGeometry (RTTI DAT_009A1BB8), rewrites geomData(+0xD0)->colors(+0x28) as lut[originalRGB] * (1/255) (DAT_00894818 = 0.00392157), bumping the dirty revision at geomData+0x32. Original RGB is cached as a packed byte-triple tail appended by FUN_00662640, which reallocs the colour array to count*0x13 bytes (0x10 NiColorA + 3 bytes quantised original). SetLightLevel (0x006638C0) arms a lerp; no-op if |target-current| <= 0.01 (DAT_00956FA4)."
  - claim: "FlickerLCARs modulates a NiMaterialProperty with RANDOM GREYSCALE noise every frame — not a light, not a texture swap, not an alpha animation"
    address: 0x00663580
    function: BridgeObjectClass_FlickerLCARs
    completeness: high
    confidence: high
    note: "FlickerLCARs (0x00663580) only arms a state machine: if (+0x90 != 1) { +0x94 = +0x90; +0x90 = 1; } +0x98 = fDuration. The work is in Update (0x006631D0): while +0x90 == 1, each frame it writes `r = rand() * _DAT_00888dbc` (i.e. [0,1]) into ALL THREE channels (+0x40=+0x44=+0x48=r) of the 'LCARs' NiMaterialProperty at +0xA0, then marks dirty. On expiry it restores the ON (DAT_009a2820) or OFF (DAT_009a2800) colour constant per the saved state at +0x94. LCARS state at +0x90: 0=ON, 1=FLICKER, 2=OFF (ctor sets 2)."
  - claim: "TurnLCARsOn (0x00663620) and TurnLCARsOff (0x006635E0) are EXPOSED-BUT-DEAD — zero C++ callers and zero Python callers"
    address: 0x00663620
    function: BridgeObjectClass_TurnLCARsOn
    completeness: high
    confidence: high
    note: "get_xrefs_to on both returns ONLY their SWIG wrappers (0x00603980 / 0x00603910) — no C++ caller. Exhaustive grep of reference/scripts/ returns no Python caller. FlickerLCARs likewise has only its SWIG wrapper as a caller, so it is driven exclusively from Python (bridgeeffects.py:26/57/102)."
  - claim: "Yellow alert and green alert are BYTE-FOR-BYTE IDENTICAL — yellow alert has no distinct bridge visual in the shipped binary"
    address: 0x00664860
    function: BridgeObjectClass_GoToYellowAllert
    completeness: high
    confidence: high
    note: "GoToGreenAllert (0x00664840): +0x70 = 0; FUN_00663790(); SetLightLevel(0.5f, 1.0f). GoToYellowAllert (0x00664860): +0x70 = 0; FUN_00663790(); SetLightLevel(0.5f, 1.0f) — IDENTICAL. GoToRedAllert (0x00664880): +0x70 = 1; FUN_00663660(); SetLightLevel(0.5f, 0.4f). Note the shipped SWIG misspelling 'Allert' — useful as a symbol search key. FUN_00663660/FUN_00663790 flip a flag at +0xA8, set a byte on every item of the +0xB4 list, and call vtable +0x30 (with -FLT_MAX) / +0x34 on every item of the +0xCC list — the classic NiTimeController::Start(-inf)/Stop() pair, i.e. starting/stopping the blinking alpha controllers."
  - claim: "Alert level is driven from C++ only (zero Python callers) via OnAlertLevelChangedEvent (0x006647D0), a TGEvent sourced from the Game object"
    address: 0x006647D0
    function: BridgeObjectClass_OnAlertLevelChangedEvent
    completeness: medium
    confidence: high
    note: "UNDEFINED in Ghidra — Ghidra folds these bytes into DoCrewReactionsAll; recovered by raw capstone disassembly of the PE. Body: if (!PlayWindow) passthru; if (PlayWindow->+0x54 (the Game object) != event->+0x0C) passthru; switch (event->+0x28) { 0: GoToGreenAllert, 1: GoToYellowAllert, 2: GoToRedAllert }. Also identifies FUN_004069B0 as `return *(PlayWindow + 0x54)` — the Game object. Savegame load (FUN_00444840) restores alert state from Game+0x238 at 0x00445888/0x004458A5/0x004458B3. Exhaustive grep of reference/scripts/ confirms ZERO Python callers of GoToRedAllert/GoToYellowAllert/GoToGreenAllert."
  - claim: "BridgeEffectAction is a TGAction subclass (EffectAction -> TGTimedAction -> TGAction -> TGObject), sizeof 0x34; all five factories funnel into one ctor FUN_004DC660"
    address: 0x004DC660
    function: BridgeEffectAction_Ctor
    completeness: high
    confidence: high
    note: "SWIG ancestry metadata in the DB states it outright. sizeof 0x34 (FUN_00717B70(0x34) in all five factories). Fields: +0x2C = the controller, +0x30 = strdup'd hardpoint name (swig_BridgeEffectAction_GetHardpointName 0x0061EBA0 reads +0x30, returns None if NULL). Play() comes from TGAction vtable +0x40. The `fffOOO` PyArg format resolves the signature to (f1, f2, f3, BridgeObjectClass*, None-or-str hardpointName, None-or-str texturePath)."
  - claim: "The exploding console is chosen UNIFORMLY AT RANDOM by GetHardpointProperty when the hardpoint name is NULL"
    address: 0x00663DB0
    function: BridgeObjectClass_GetHardpointProperty
    completeness: high
    confidence: high
    note: "`if (name != NULL) classID = 0x8141;` — a by-NAME search forces the BASE class. Then FUN_006EB590(classID) gets the objects of that class in the set; if name == NULL it picks n = FUN_0071AEC0(list->count) (RNG @ 0x0099C6B0 -> [0,count)) and advances the iterator n times. Otherwise it linear-scans comparing the name (FUN_006F43E0). CreateEffect (0x006641C0) RETURNS the chosen hardpoint's name, which is what Python reads back via GetHardpointName() to co-locate the explosion's sparks/flames/debris."
  - claim: "Emitter class IDs are 0x8141 base / 0x8142 smoke / 0x8143 spark / 0x8144 explode+debris, and DoCrewReactions switches the crew verb on the SAME property's virtual class ID"
    address: 0x006642B0
    function: BridgeObjectClass_DoCrewReactions
    completeness: high
    confidence: high
    note: "Factory type -> controller ctor -> class ID: 0 flames FUN_004D0EA0 PointParticle 0x8141; 1 smoke FUN_004D0EA0 PointParticle 0x8142; 2 sparks FUN_004D2430 SparkParticle 0x8143 (+35.0, 90.0); 3 explosion FUN_004CDCB0 ExplodeParticle 0x8144 (+55.0, 150.0); 4 debris FUN_004C8900 DebrisParticle 0x8144 (+55.0, 20.0). DoCrewReactions re-looks-up the property under 0x8141 and switches on its virtual class ID at vt+0x04: 0x8142 (smoke) -> NO reaction (early return); 0x8143 -> 'React', maxDist 36.0, directional Left/Right; 0x8144 -> 'HitHard', maxDist infinite, 60.0 blast radius -> '<Loc>Fly'. Characters enumerated by CharacterClass_GetObjectsInSet (0x00666D90, class 0x8016)."
  - claim: "There is ONE controller object per action; GetController/GetSparkController/GetExplosionController are RTTI-checked downcasts of the SAME +0x2C field"
    address: 0x004DC9F0
    function: BridgeEffectAction_GetController
    completeness: high
    confidence: high
    note: "GetController (0x004DC9F0) checks RTTI DAT_00984CE8 and returns SWIG type DAT_009912E0 = EmitterController (the common base). GetSparkController (0x004DCA30) checks DAT_00985450 -> DAT_009912DC = SparkParticleController. GetExplosionController (0x004DCA70) checks DAT_00984DB0 -> DAT_009912D8 = ExplodeParticleController. This explains the 5-factories/3-accessors asymmetry: flames, smoke AND debris all legitimately use GetController because it downcasts to the EmitterController base that Point/Spark/Explode/Debris all derive from. Byte-confirmed offsets: EmitterController+0xCC EmitVelocity (swig 0x0061D860), +0xD4 AngleVariance (0x0061D7E0), +0xF0/+0xF4/+0xF8 Gravity xyz (0x0061DB60); SparkParticleController+0x104 TailLength (0x0061DDB0). EffectController::AddColorKey is vtable +0x6C (swig 0x0061D0F0)."
  - claim: "OnHullDamageEvent has TWO MUTUALLY EXCLUSIVE branches keyed on event+0x58; the 0.5s rate limit covers ONLY branch B"
    address: 0x006648A0
    function: BridgeObjectClass_OnHullDamageEvent
    completeness: high
    confidence: high
    note: "Byte-exact. Top-level guard: FUN_004069B0() (the Game object) must be non-NULL — it gates the ENTIRE handler. Branch A requires event+0x2C == 1 && event+0x58 == 0; Branch B requires event+0x58 == 1. Exactly one runs per event. Branch A: hull > 0.25 -> SetShake(2.0,1.0) + DoCrewReactionsAll(soft) + `jmp` past the Python call (NO upcall at all); hull <= 0.25 -> SetShake(4.0,2.0) + DoCrewReactionsAll(hard) + upcall ONLY if hull < 0.25 strictly. Branch B: NO shake, NO crew reactions — only the rate-limited Python upcall carrying the REAL hull%. bridge+0x78 is read/written EXCLUSIVELY inside Branch B (0x00664986 / 0x00664996), so Branch A is entirely unrate-limited. DAT_00889190 = 0.25f and DAT_008887A8 = 0.5f, both verified in .rdata with real initializers (section-aware pefile read)."
  - claim: "SHIPPED DEFECT: OnHullDamageEvent Branch A upcalls DoHullDamage(1.0) — a hardcoded constant — on the CRITICAL hull path, so Python plays its mildest effects when the ship is nearly destroyed"
    address: 0x00664946
    function: BridgeObjectClass_OnHullDamageEvent
    completeness: high
    confidence: high
    note: "The double argument is built by `push 0x3FF00000 / push 0` = 0x3FF0000000000000 = exactly 1.0, NOT fCurHullPercent. This is on the hull < 0.25 path. Feeding 1.0 into bridgeeffects.DoHullDamage takes the >0.85 rung (light damage: 20% smoke else sparks, SetShake(4.0,2.0)) instead of the <=0.50 catastrophic rung (smoke+sparks+explosion, SetShake(5.0,3.0)). The (5.0,3.0) shake and the console explosion are therefore reachable ONLY via Branch B. Confidence HIGH on the mechanism (byte-verified); MEDIUM on it being unintentional. Contrast Branch B (0x00664999), which correctly pushes the real hull% as a double."
  - claim: "ZoomCameraObjectClass::SetShake magnitude does NOT decay; direction re-randomises at exactly 10 Hz"
    address: 0x0067A8D0
    function: ZoomCameraObjectClass_SetShake
    completeness: high
    confidence: high
    note: "SetShake(float fMagnitude, float fDuration) — magnitude FIRST. Purely overwriting: `+0x154 = mag; +0x158 = dur; +0x15C = 0`. get_xrefs_to returns exactly 4 callers (the two in OnHullDamageEvent, the self-cancel at 0x0067A650, and the SWIG wrapper) — NO additive path exists. The apply/decay is in ZoomCameraObjectClass::Update (0x0067A490), which is UNDEFINED in Ghidra (the span 0x0067A000-0x0067A7B0 is empty in the DB AND in reference/decompiled/) and was recovered by capstone. Shake block at 0x0067A5E5: the sample countdown +0x15C is reset to 0.1f (DAT_0088bf28) each time it expires, and ONLY then is a new direction drawn: v = normalize(uniform random vec3 in [-1,1]^3) * mag, written to the camera node's +0x54/+0x58/+0x5C. Magnitude is CONSTANT for the whole shake; only the duration (+0x158) decays. Shake ends by a self-call to SetShake(0,0)."
  - claim: "'maincamera' is created entirely in Python — nothing in C++ constructs it"
    address: null
    function: (Python layer)
    completeness: high
    confidence: high
    note: "Bridge/GalaxyBridge.py:59 — ZoomCameraObjectClass_Create(..., 'maincamera'); SetMinZoom(0.64); SetMaxZoom(1.0); SetZoomTime(0.375); pBridgeSet.AddCameraToSet(pCamera, 'maincamera'); PushCameraMode(GetNamedCameraMode('GalaxyBridgeCaptain')). SovereignBridge.py:57-63 does the same but pushes NO named camera mode. The string 'maincamera' is at 0x00957138. ZoomCameraObjectClass is ID 0x80C0; its 'zoom' is a frustum SCALE, not a camera move (see bridge-character-system.md)."
  - claim: "Bridge VFX is entirely client-side; nothing in it touches the network, and multiplayer has no bridge at all"
    address: null
    function: (Python layer)
    completeness: high
    confidence: high
    note: "bridgeeffects.py imports only App and (lazily) LoadTacticalSounds; it calls no event/broadcast/replication API. Multiplayer/MultiplayerGame.py:161-163 calls DeleteAllSets() with the comment 'Unload our bridge set'; :56 calls ClearRenderedSet() rather than making the bridge rendered. Multiplayer/MissionMenusShared.py:1998: '# be on the bridge.. oops, we don't have a bridge in Multiplayer.' WarpSequence.py:111-115 branches on IsMultiplayer() to avoid the bridge. MP reuses only the menu half (MissionShared.py:145-148 calls LoadBridge.CreateCharacterMenus() but never LoadBridge.Load()). Only the hull damage VALUE crosses the wire, as normal ship-state replication; each client turns it into a local OnHullDamageEvent."
  - claim: "RETRACTION: 'bridge crew reactions are gated off at low graphics detail' is UNVERIFIED and probably WRONG — DAT_008E5C18 is a shared FLT_MAX sentinel, not a detail level"
    address: 0x008E5C18
    function: (global)
    completeness: medium
    confidence: high
    note: "bridge-character-system.md (evidence block, claim 'Crew hit-reactions ... are gated OFF at low graphics detail') asserts DAT_008E5C18 is a graphics-detail threshold. Evidence AGAINST: (a) DAT_008E5C18 sits in .data and its IMAGE INITIALIZER is 0x7F7FFFFF = FLT_MAX (verified section-aware via pefile; .data VA 0x008BB000); (b) it has a trivial setter at 0x0065C3F4 and getter at 0x0065C410; (c) it has ~20 readers across unrelated systems — FUN_0056C470 (SetCondition), FUN_00593C10 (ApplySplashDamage), swig_DamageableObject_IsDying, Handler_NewPlayerInGame_0x2A, UI code. That is the profile of a shared FLT_MAX sentinel. The gate in DoCrewReactions (0x006642EB) is `Game+0x150 == 0 && Game+0x14C >= DAT_008E5C18`; the semantics of Game+0x14C/+0x150 and what writes DAT_008E5C18 at runtime are UNRESOLVED. Taken literally with the image initializer the gate would never pass and crew reactions would be permanently off, which contradicts observed gameplay — so something must write one of these at boot. Do not cite the detail-level claim as fact."
  - claim: "The bridge particle path never consults the effect-quality gate EffectController::GetEffectLevel; bridge graphics detail is instead a Python-side env-map path swap"
    address: 0x004DC660
    function: BridgeEffectAction_Ctor
    completeness: medium
    confidence: medium
    note: "Negative result: neither FUN_004DC660 nor BridgeObjectClass::CreateEffect (0x006641C0) reads any effect-level global. Python confirms the same asymmetry: EffectController_GetEffectLevel() (LOW/MEDIUM/HIGH) is consulted ONLY in ship-side Effects.py (:284, :302, :614, :663, :672, :795) and NEVER in Bridge/bridgeeffects.py. The only bridge detail gate found is Python-side: GalaxyBridge.py:32-38 maps g_kImageManager.GetImageDetail() -> ['Low/','Medium/','High/'] -> an env-map path handed to g_kModelManager.LoadModel. CAVEAT: whether PointParticleController::Update consults the effect level internally was NOT tested."
---

# Bridge Rendering & VFX

> [!NOTE]
> **Three things about the bridge are not what they look like.**
>
> 1. **The viewscreen is not a texture.** There is no render-to-texture anywhere in stbc.exe — the
>    string `NiRendered` does not appear in the binary. The viewscreen is a *second full render pass
>    of the space set*, drawn through a cloned camera into a sub-rectangle of the back buffer,
>    *before* the bridge is drawn on top.
> 2. **The bridge has no lights.** `BridgeObjectClass` never touches `NiLight`. Red alert, dimming
>    and damage darkening are a **256-entry LUT remap applied to the scene's vertex colours**, plus
>    greyscale scaling of two named materials.
> 3. **The bridge has no particle code.** Its smoke, sparks, flames, debris and console explosions
>    are the game's *general-purpose* `EffectAction` system, merely parameterised. The only thing
>    `BridgeEffectAction` adds is *"pick a console at random and tell me which one you picked."*

Reference for the bridge's render path and visual-effects system: how the viewscreen composites the
space scene into the bridge, what actually fires when the hull is hit, and where the shipped code
does something surprising.

**Scope.** Client-side presentation only. Nothing in this document crosses the wire, and
**multiplayer has no bridge at all** — see §8. For the crew, animation and set-choreography layer,
see [bridge-character-system.md](bridge-character-system.md); this doc deliberately does not repeat
it. For sets in general, see [tgset-system.md](tgset-system.md).

---

## 1. The render path

### 1.1 One rendered set at a time

`SetManager` is a static global at **`0x0097E9C0`**:

| Address | Field |
|---|---|
| `0x0097E9C0` | SetManager singleton base |
| `0x0097E9C4` | `m_pRenderedSet` |
| `0x0097E9C8` | `m_apSets[]` (name-sorted, binary-searched) |
| `0x0097E9CC` | `m_iSetCount` |

`SetManager::Render` (**`0x00418660`**) is a single line — it forwards to the rendered set's vtable
slot `+0x68`:

```c
m_pRenderedSet->vtable[+0x68]();   // SetClass::Render, or BridgeSet::Render
```

The frame entry point is `UtopiaModule::RenderFrame` (**`0x0043B4F0`**), which falls back to a
default camera when there is no rendered set or a Bink movie is playing:

```c
if ((DAT_0097e9c4 == 0) || (0 < DAT_00995a3c)) {   // no rendered set, or movie
    DAT_0099d240 = *(module + 0x28);              // fallback camera
    FUN_004433e0();                               // RenderDefaultCamera
} else {
    FUN_007ef300();
    FUN_00418660();                               // SetManager::Render
    FUN_007ef320(...);
}
```

`SetManager::MakeRenderedSet` (**`0x004182F0`**) is the switch. It upcalls Python
`Camera.PlayerCameraAsViewscreen` when *entering* the set named `"bridge"`, and
`Camera.PlayerCameraAsSpace` when *leaving* it.

> There is **no set named `"space"`.** The space scene is always a *named system set* — `Tevron2`,
> `Belaruz3`, `Starbase12`, `DryDock`, and so on. The single `GetSet("space")` in the corpus
> (`BridgeHandlers.py:1232`, under a debug keypress) is dead code that returns `None`.

### 1.2 `BridgeSet::Render` — the only override

`BridgeSet` overrides exactly one vtable slot. Everything else it inherits from `SetClass`:

| Vtable offset | `SetClass` (base `0x00888A7C`) | `BridgeSet` (base `0x00894830`) |
|---|---|---|
| `+0x60` | `0x0040FFB0` `Update(float)` | inherited |
| `+0x64` | `0x004107D0` `RenderWithCamera(NiCamera*, bLock, bPresent, bOverlay)` | inherited |
| `+0x68` | `0x00410730` `Render()` | **`0x00665F20` — OVERRIDE** |

That one override *is* the bridge render, and it is short (**`0x00665F20`**):

```c
pCam = SetClass::GetActiveCamera();               // FUN_00412fd0 -> "maincamera"
if (pCam != 0) {
    // Pass 1: the SPACE set, into the viewscreen rect
    if ((BridgeSet+0x13C == 0) ||                 // +0x13C = ViewScreenObject*
        (FUN_00678a80(pCam) == 0))                // RenderViewscreen -> did it draw?
         bDrew = false; else bDrew = true;

    saved = pCam->+0xE4;
    if (bDrew) pCam->+0xE4 = 4;                   // see OQ3

    // Pass 2: the BRIDGE itself, on top
    FUN_004107d0(pCam->+0xE8, 0, 1, 1);           // bLock=0, bPresent=1, bOverlay=1
    pCam->+0xE4 = saved;
}
```

`BridgeSet+0x13C` is the `ViewScreenObject*` — proven by `BridgeSet_Create` (`0x00665CC0`) zeroing
`param_1[0x4f]` and `BridgeSet_SetViewScreen` (`0x00665F00`) writing it.

The two passes differ exactly as the design demands:

| Pass | Call | `bLock` | `bPresent` | `bOverlay` |
|---|---|---|---|---|
| Viewscreen (**space** set) | `set->vtable[+0x64](pTmpCam, 1, 0, 0)` | yes | **no** | **no** |
| Bridge (**bridge** set) | `FUN_004107D0(pBridgeNiCam, 0, 1, 1)` | no | **yes** | **yes** |

The space pass does not present and draws no 2D overlay; the bridge pass does both. The frame is
presented once, after the bridge.

### 1.3 The viewscreen pass

`ViewScreenObject::RenderViewscreen` (**`0x00678A80`**) is the compositing trick, and it is worth
reading in full because it is *not* the technique a modern engine would use:

1. **Clone a throwaway camera** (`0x00678C30`): `NiAlloc(0x224)` + `NiCamera_ctor`. It copies the
   *space* camera's rotation (`+0x30`), translation (`+0x54..+0x5C`) and frustum
   (`+0x144..+0x158`), but takes the *bridge* camera's renderer (`+0x188`). It returns NULL — and
   so no viewscreen pass happens at all — if the screen is off or the model projects entirely
   off-screen.
2. **Find the screen rectangle** (`0x006771A0`): project the **8 corners of the viewscreen model's
   bounding box** through the *bridge* camera (`FUN_00677680` per corner), take min/max, and
   clip-reject against `0.0` / `1.0`. The result is a normalized screen rect at `+0x134..+0x140`.
3. **Push the viewport** (`0x005140E0`): save the global active camera `DAT_0099D240`, install the
   temp camera and the rect.
4. **Shear the frustum** (`0x00677540`): rewrite the temp camera's frustum (`+0x144..+0x158`) and
   viewport (`+0x15C..+0x168`) so the space view projects correctly into the sub-rect. The aspect
   ratio is derived from the **physical viewscreen model's half-extents** (`+0x110` / `+0x118`) — a
   nice authenticity detail: the picture is shaped by the geometry of the prop.
5. **Render the space set through it**: `space_set->vtable[+0x64](pTmpCam, 1, 0, 0)`.
6. **Pop the viewport** (`0x00514260`).

So the bridge's viewscreen is, literally, the space scene rendered a second time that frame with a
sheared frustum. The pixels are composited by *draw order*, not by a texture.

### 1.4 `CalcIsRendered` — why the space set stays alive

Because the viewscreen renders the space set directly, "is this set being rendered?" cannot simply
mean "is this the rendered set?". `SetClass::CalcIsRendered` (**`0x00416230`**) encodes the real
rule, writing `bIsRendered` to `SetClass+0x10D`:

> A set is rendered if **it is the current set**, *or* **the bridge is the current set and the
> viewscreen's active camera lives in that set.**

```c
if (m_pRenderedSet == this) { this->+0x10D = 1; return; }
// else: binary-search m_apSets for "bridge"
if (m_pRenderedSet == bridgeSet && bridgeSet->+0x13C != 0) {   // bridge has a viewscreen
    pCam = viewscreen->GetActiveCamera();                      // 0x00678990
    if (pCam && pCam->+0x20 == this) { this->+0x10D = 1; return; }   // cam's set == me
}
this->+0x10D = 0;
```

This is an internal render-graph query — it has **zero Python callers**.

### 1.5 Culling, split-Z, and the render-suppress flag

`SetClass::RenderWithCamera` (**`0x004107D0`**) is shared by both passes. Three things in it matter:

- **It opens with a global render-suppress flag**: `if (DAT_00995a48 != 0) return;`
  `RenderDefaultCamera` gates on the same global. This is the single most interesting global in
  this document for the headless-server work — see **OQ4**.
- **Two-pass split-Z**, not alpha sorting. It builds per-object depth intervals into `DAT_0097E99C`,
  `qsort`s them (comparator `LAB_00410780`, element width 8), sweeps for an empty depth gap, and if
  it finds one, runs **two** `BeginFrame` passes (`FUN_007E7F70`) with different near/far planes.
  Master gate: `DAT_008D8B30`.
  **Negative result: there is no alpha/transparency sort pass in this function.** (Which is exactly
  why `bridgeeffects.py:154` has a commented-out `DontAlphaSort()` with the note *"Since the fire is
  inside the smoke, it gets obscured"* — a bug the developers saw and never fixed.)
- Culling is `FUN_008124F0` against the camera's plane array (`pCam[0x64]`); result `2` = reject.
- The **2D overlay** pass is `bOverlay`-gated: `FUN_0072A690` → `FUN_00728420` → children's
  `vtable[+0xFC]` — the TGWindow tree. Present is `bPresent`-gated (`FUN_007E81B0`).

> **Shipped quirk.** `swig_SetClass_SetSplitLargeZRenders` (`0x005F0BC0`) accepts a `pSet` argument
> but writes the **global** `DAT_008D8B30` and never touches the unpacked `this`. Setting split-Z on
> any one set silently changes it for **every** set. The getter reads the same global.

### 1.6 What the bridge costs

While the bridge is up, the renderer traverses **two scene graphs per frame** (space, then bridge).
The space set also continues to *simulate*: `SetClass::Update` (`0x0040FFB0`) ticks non-current sets,
throttled by `+0x90`/`+0x94`.

Its **3D sound**, however, is torn down. `SetClass::UpdateSounds` (`0x00413CB0`) opens with:

```c
if (m_pRenderedSet != this) { /* flush all sound handles */ return; }
```

That keys on the **SetManager's rendered set**, *not* on `bIsRendered`. So while the bridge is up,
the space set — even though it is visibly being rendered into the viewscreen — has all its
positional emitters flushed. The emitter budget is **4**, nearest-first.

---

## 2. The bridge object

`BridgeObjectClass`, RTTI **`0x8019`**. `sizeof = 0x144`, ctor `0x00661460`, vtable
`PTR_FUN_008946f0`, created via `BridgeObjectClass_Create` (`0x00661360`). The singleton is fetched
by name — `FUN_0040FD30("bridge")` then `BridgeObjectClass_Cast`.

Scene binding happens in **`InitFromSet` (`0x00661E40`)**, called at the tail of the ctor. It
resolves names out of the bridge NIF via `FUN_0045D6C0` (recursive `GetObjectByName`) and
`FUN_0045D790` (recursive `GetPropertyByName`, **type 3 = MATERIAL**).

### Field map

| Offset | Meaning |
|---|---|
| `+0x14` | last-update gameTime |
| `+0x18` | bridge scene root node (effect attach parent) |
| `+0x1C` | NIF root `NiAVObject` (name lookups) |
| `+0x20` | the Set (character enumeration) |
| `+0x70` | **alert byte**: 0 = green/yellow, 1 = red |
| `+0x74` | red-alert pulse LUT cache |
| `+0x78` | **last hull-effect timestamp** (rate limit — but see §5) |
| `+0x7C` | light-lerp remaining (−1 = idle) |
| `+0x80` | light-lerp duration |
| `+0x84` | **current light level, 0..1** (ctor: 1.0) |
| `+0x88` / `+0x8C` | lerp `from` / `to` |
| `+0x90` | **LCARS state: 0 = ON, 1 = FLICKER, 2 = OFF** (ctor: 2) |
| `+0x94` | state to restore after flicker |
| `+0x98` | flicker seconds remaining |
| `+0x9C` | `"Gamma"` node — vertex-colour LUT root |
| `+0xA0` | **`"LCARs"` `NiMaterialProperty`** |
| `+0xA4` | **`"Dim_Material"` `NiMaterialProperty`** |
| `+0xE0` / `+0xF8` / `+0x110` / `+0x128` | four embedded 0x18-byte TG containers, populated from the NIF: `"Normal"`, `"Dim_Maps"`, `"Red_Off_GlowAlpha"`, `"Blinking_GlowAlpha"` |

(`"Red_On_GlowAlpha"` is found by `InitFromSet` and immediately hidden.)

**Every material write in this class has the same shape**: `NiMaterialProperty` colour triple at
`+0x40`/`+0x44`/`+0x48`, dirty bit `mat->+0x14 |= 1`.

### The Python-facing API

| SWIG wrapper | C++ impl | Status |
|---|---|---|
| `Create` `0x00603440` | `0x00661360` | live |
| `Cast` `0x006034C0` | `0x00661220` | live |
| `GetHardpointProperty` `0x006035A0` | `0x00663DB0` | live (C++ callers) |
| `CreateEffect` `0x00603670` | `0x006641C0` | live (called by `FUN_004DC660`) |
| `DoCrewReactions` `0x006037D0` | `0x006642B0` | live |
| `FlickerLCARs` `0x00603890` | `0x00663580` | **Python-only** (3 call sites) |
| `TurnLCARsOff` `0x00603910` | `0x006635E0` | **DEAD** |
| `TurnLCARsOn` `0x00603980` | `0x00663620` | **DEAD** |
| `GoToGreenAllert` `0x006039F0` | `0x00664840` | live (C++ only) |
| `GoToYellowAllert` `0x00603A60` | `0x00664860` | live (C++ only) |
| `GoToRedAllert` `0x00603AD0` | `0x00664880` | live (C++ only) |

`TurnLCARsOn` / `TurnLCARsOff` have **zero callers of any kind** — `get_xrefs_to` returns only their
SWIG wrappers, and no Python calls them. They are exposed-but-dead.

---

## 3. Lighting is a lie: the vertex-colour LUT

**`BridgeObjectClass` never references `NiLight`, `NiAmbientLight`, or any `NiDynamicEffect`.**
Every "lighting" change on the bridge — red alert, damage dimming, the flicker — is faked two ways.

**(a) Material greyscale scaling.** `ApplyLightLevel` (**`0x00663910`**):

```c
if ((mat = this->+0xA4) != 0) {                 // the "Dim_Material" NiMaterialProperty
    float v = min(this->+0x84, 1.0f);           // current light level
    mat->+0x40 = mat->+0x44 = mat->+0x48 = v;   // grey
    mat->+0x14 |= 1;                            // dirty
}
```

**(b) A 256-entry LUT remap of the scene's vertex colours.** The same function builds *two* LUTs
(`FUN_00459130`, `FUN_00459160`) — one from `level`, and one from the steeper
`clamp((level − 0.4) / 0.6, 0, 1)` — and hands them to
**`ApplyLUTToVertexColors` (`0x00663A40`)**, which recurses the scene graph and, on every
`NiGeometry`, rewrites `geomData(+0xD0)->colors(+0x28)` as `lut[originalRGB] * (1/255)`, bumping the
dirty revision at `geomData+0x32`.

For that to be reversible, the *original* colours must be preserved. They are:
**`FUN_00662640`** reallocs the colour array to `count * 0x13` bytes — `0x10` for the `NiColorA`
plus **3 extra bytes holding the quantised original RGB** — and the LUT is always applied to that
cached original, never to the current value. That is why the light level can lerp up and down
indefinitely without drifting.

| Target container | NIF node name | Driven by |
|---|---|---|
| `+0xE0` | `"Normal"` | LUT from `level` |
| `+0xF8` | `"Dim_Maps"` | steep LUT |
| `+0x110` | `"Red_Off_GlowAlpha"` | steep LUT |
| `+0x128` | `"Blinking_GlowAlpha"` | animated red-alert pulse value read in `Update` |

`SetLightLevel(fDuration, fTarget)` (**`0x006638C0`**) arms the lerp (`+0x7C`/`+0x80`/`+0x88`/`+0x8C`);
it is a no-op if the target is within `0.01` of the current level. `Update` (`0x006631D0`)
interpolates and calls `ApplyLightLevel` each frame.

---

## 4. LCARS

> [!WARNING]
> **"LCARS" names two entirely unrelated subsystems in this codebase, and they never touch.**
>
> - **LCARS-the-2D-UI** — `GraphicsModeInfo.GetLcarsString()` / `GetLcarsModule()`,
>   `Icons/LCARS_640|800|1024|1280|1600.py`, `StylizedWindow.py`, `UIHelpers.py`. This is the flat
>   window chrome of the tactical/menu UI: an icon-atlas name plus a resolution-indexed module of
>   layout constants. **It has nothing to do with the bridge.**
> - **LCARS-the-bridge-geometry** — `BridgeObjectClass::FlickerLCARs`. This is *textured 3D geometry
>   on the bridge model* — the glowing console panels — driven through a single named
>   `NiMaterialProperty`. **This section is about that one.**

`FlickerLCARs(fDuration)` (**`0x00663580`**) does almost nothing itself — it just arms a state
machine:

```c
if (this->+0x90 != 1) { this->+0x94 = this->+0x90; this->+0x90 = 1; }  // save state, enter FLICKER
this->+0x98 = fDuration;
```

The actual effect is in **`Update` (`0x006631D0`)**, and it is cruder than you would guess:

```c
if (this->+0x90 == 1 && (mat = this->+0xA0) != 0) {       // the "LCARs" material
    if ((this->+0x98 -= dt) <= 0.0f) {                    // expired -> restore
        this->+0x90 = this->+0x94;
        if (this->+0x94 == 0) { mat->+0x40 = DAT_009a2820; ... }   // ON  colour
        else                  { mat->+0x40 = DAT_009a2800; ... }   // OFF colour
    } else {
        float r = (float)rand() * _DAT_00888dbc;          // [0, 1]
        mat->+0x40 = mat->+0x44 = mat->+0x48 = r;         // *** RANDOM GREYSCALE, every frame ***
    }
    FUN_0040da90(1, 0);                                   // mark dirty
}
```

**The flicker is uniform random grey, re-drawn every single frame, applied to one material.** It is
not a light, not a texture swap, not an alpha animation, and it is not correlated with anything else
on screen. When the duration expires it snaps back to the ON or OFF colour constant.

The three flicker durations in the game escalate with damage severity — smoke `2.0`s, sparks `3.0`s,
explosion `4.0`s (`bridgeeffects.py:26`, `:57`, `:102`). Those three calls are the *only* callers of
`FlickerLCARs` anywhere.

---

## 5. Hull damage: the event, and a shipped bug

Everything visible on a damaged bridge originates in **one** C++ handler:
`BridgeObjectClass::OnHullDamageEvent` (**`0x006648A0`**). It is guarded in its entirety by
`FUN_004069B0() != 0` (the Game object).

It has **two mutually exclusive branches**, selected by `event+0x58`. Exactly one runs per event.
This structure is the key to the whole system, and it is easy to miss.

### Branch A — `event+0x2C == 1 && event+0x58 == 0`

The "impact" path. Shakes the camera and jolts the crew:

| Hull | Camera | Crew | Python upcall |
|---|---|---|---|
| **> 0.25** | `SetShake(2.0, 1.0)` | `DoCrewReactionsAll(soft)` | **none — jumps past the call entirely** |
| **≤ 0.25** | `SetShake(4.0, 2.0)` | `DoCrewReactionsAll(hard)` | only if hull **< 0.25** strictly |

Branch A is **not rate-limited at all**.

### Branch B — `event+0x58 == 1`

The "hull percentage changed" path. **No shake, no crew reactions** — only a Python upcall carrying
the **real** hull percentage, rate-limited to **0.5 s** (`bridge+0x78` vs `DAT_008887A8 = 0.5f`).
`+0x78` is read and written *exclusively* inside this branch.

### The bug

> [!CAUTION]
> **Branch A upcalls `DoHullDamage(1.0)` — a hardcoded constant — on the critical-hull path.**
>
> At `0x00664946` the double argument is assembled by `push 0x3FF00000 / push 0` =
> `0x3FF0000000000000` = **exactly 1.0**, *not* `fCurHullPercent`. This is the `hull < 0.25` path —
> the moment the ship is nearly destroyed.
>
> `bridgeeffects.DoHullDamage(1.0)` takes its **mildest** rung (`> 0.85`: 20% chance of smoke,
> otherwise sparks). So on a critical hit, the bridge plays *light-damage* effects. The catastrophic
> rung — smoke **and** sparks **and** a console explosion, with `SetShake(5.0, 3.0)` — is reachable
> **only** via Branch B, which is also the only branch that passes the real hull value
> (`0x00664999` correctly pushes it as a double).
>
> Confidence: **high** on the mechanism (byte-verified); **medium** on it being unintentional.

Note this also means the two shake ladders never fight: Branch A's `(2.0, 1.0)` rung jumps past
Python entirely, and its `(4.0, 2.0)` rung is followed by a Python call that — fed `1.0` — sets
`(4.0, 2.0)` again. The overwrite is a value no-op. `SetShake` is purely overwriting; there is no
additive path.

### Camera shake

`ZoomCameraObjectClass::SetShake(float fMagnitude, float fDuration)` (**`0x0067A8D0`**) —
**magnitude first**. It is a plain field write (`+0x154 = mag`, `+0x158 = dur`, `+0x15C = 0`) with
exactly four callers in the binary.

The apply/decay lives in `ZoomCameraObjectClass::Update` (**`0x0067A490`**), which is **undefined in
Ghidra** — the span `0x0067A000–0x0067A7B0` is empty in the DB *and* absent from
`reference/decompiled/`; it was recovered by raw capstone disassembly.

```
mag = [esi+0x154]; if (mag == 0.0) skip
[esi+0x15C] -= dt                      ; sample countdown
if ([esi+0x15C] > 0) skip              ; <-- only re-sample when it hits zero
[esi+0x15C] = 0.1f                     ; DAT_0088bf28
[esi+0x158] -= elapsed                 ; duration decay
if ([esi+0x158] < 0) { SetShake(0,0); done }
v = normalize(uniform random vec3 in [-1,1]^3)
[edi+0x54..0x5C] = v * mag             ; camera node translation
```

> **The magnitude does not decay.** It is constant for the whole shake; only the *duration* counts
> down. And the direction is re-randomised at exactly **10 Hz** (0.1 s), not per frame — so the
> shake has a distinctly steppy, low-frequency character rather than a smooth falloff. It ends
> abruptly via a self-call to `SetShake(0, 0)`.

---

## 6. The effect system

### 6.1 It is not bridge-specific

`BridgeEffectAction` derives from the game's **general-purpose** effect system:

```
BridgeEffectAction -> EffectAction -> TGTimedAction -> TGAction -> TGObject
```

`Play()` comes from `TGAction` vtable `+0x40`. Ship-side [Effects.py](../../reference/scripts/Effects.py)
builds the *same* controllers and wraps them in the same `EffectAction_Create`. The controller tree
is likewise shared:

```
EffectController
└── EmitterController
    ├── PointParticleController ── SparkParticleController
    │                           ├── ExplodeParticleController
    │                           └── DebrisParticleController
    ├── TexturedSparksController
    └── AnimTSParticleController ── ExplosionPlumeController
```

**All `BridgeEffectAction` adds is the console picker.** `sizeof = 0x34`; the only fields are
`+0x2C` (the controller) and `+0x30` (the strdup'd hardpoint name).

### 6.2 Five factories, one ctor

All five Python factories funnel into `FUN_004DC660(this, type, f1, f2, f3, pBridgeObject, pcHardpointName, pcTexture)`.
The `fffOOO` PyArg format fixes the signature, so the Python call
`CreateSmoke(10, 1.5, 0.01, pBridgeObject, None, "data/sphere.tga")` reads as
`(f1=duration, f2, f3, bridge, hardpoint=NULL→random, texture)`.

| type | Python factory | Controller ctor | Extra args | **Emitter class ID** |
|---|---|---|---|---|
| 0 | `Create` (flames) | `FUN_004D0EA0` PointParticle | — | **0x8141** |
| 1 | `CreateSmoke` | `FUN_004D0EA0` PointParticle | — | **0x8142** |
| 2 | `CreateSparks` | `FUN_004D2430` SparkParticle | 35.0, 90.0 | **0x8143** |
| 3 | `CreateExplosion` | `FUN_004CDCB0` ExplodeParticle | 55.0, 150.0 | **0x8144** |
| 4 | `CreateDebris` | `FUN_004C8900` DebrisParticle | 55.0, 20.0 | **0x8144** |

Then:

```c
this->+0x30 = BridgeObjectClass_CreateEffect(pController, classID, pcTexture, pcHardpointName);
                                          // ^^^ RETURNS the chosen hardpoint's name
```

`CreateEffect` (**`0x006641C0`**) resolves the hardpoint, builds a placed node from it
(`FUN_00663F30` — positioned from the hardpoint's fwd/up/right basis), stores it on the controller
(`+0x38`), sets the texture (`vt[0x5C]`), and attaches it under the bridge scene root
(`vt[0x64]`, using `bridge+0x18`).

### 6.3 Three accessors, one object

`GetController` / `GetSparkController` / `GetExplosionController` (`0x004DC9F0` / `0x004DCA30` /
`0x004DCA70`) all read the **same `+0x2C` field** and perform an RTTI-checked downcast:

| Accessor | Returns |
|---|---|
| `GetController` | `EmitterController` — the **common base** |
| `GetSparkController` | `SparkParticleController` (adds `SetTailLength`, `SetTailFade`) |
| `GetExplosionController` | `ExplodeParticleController` (adds `AddIntensityKey`) |

That resolves the puzzling 5-factories/3-accessors asymmetry: **flames, smoke *and* debris all
legitimately use `GetController`**, because it hands back the `EmitterController` base that every
one of them derives from.

Byte-confirmed field offsets: `EmitterController+0xCC` EmitVelocity, `+0xD4` AngleVariance,
`+0xF0/+0xF4/+0xF8` Gravity xyz; `SparkParticleController+0x104` TailLength.
`EffectController::AddColorKey` is vtable `+0x6C`.

### 6.4 Which console blows up: a uniform random draw

`GetHardpointProperty` (**`0x00663DB0`**) is the mechanism:

```c
if (name != NULL) classID = 0x8141;         // a by-NAME lookup forces the BASE class
list = FUN_006EB590(classID);               // all emitters of that class in the set
if (list && list->count != 0) {
    if (name == NULL) {                     // *** UNIFORM RANDOM PICK ***
        n = FUN_0071AEC0(list->count);      // RNG -> [0, count)
        advance the iterator n times;
    } else {
        linear-scan comparing the name;
    }
}
```

Pass `None`, and the game picks a console **uniformly at random** from the emitters of that class.
Pass a name, and it finds that exact one. This is the entire "which console explodes" logic.

That round-trip is what makes a console explosion *coherent*. `CreateExplosion` passes `None`, reads
the chosen name back with `GetHardpointName()`, and then hands that **same name** to the sparks,
flames and debris — so all four effects erupt from one console — and to `DoCrewReactions`, so the
crewman standing at *that* console is the one thrown across the room:

```python
pcHardpointName = pAction.GetHardpointName ()   # bridgeeffects.py:99
pBridgeObject.DoCrewReactions (pcHardpointName)
```

`DoCrewReactions` (`0x006642B0`) re-looks-up the property under `0x8141` and switches on its
**virtual class ID** (`vt+0x04`) to pick the crew's verb:

| Class ID | Python property class | Crew reaction |
|---|---|---|
| `0x8141` | `EffectEmitterProperty` (base) | — (by-name lookups land here) |
| `0x8142` | `SmokeEmitterProperty` | **none** — smoke deliberately never disturbs the crew |
| `0x8143` | `SparkEmitterProperty` | `"React"`, max distance 36.0, directional (Left/Right) |
| `0x8144` | `ExplodeEmitterProperty` | `"HitHard"`, unlimited distance, 60.0 blast radius → `"<Loc>Fly"` |

### 6.5 Where the emitters come from

The emitter hardpoints are declared in **generated** Python, one file per bridge *model* (not per
ship):

| File | Bridge | Smoke | Spark | Explode | Total |
|---|---|---|---|---|---|
| `Bridge/dbridgeproperties.py` | DBridge (Galaxy) | 10 | 19 | 5 | **34** |
| `Bridge/EBridgeProperties.py` | EBridge (Sovereign) | 19 | 29 | 6 | **54** |

Each declares **only a position and an orientation basis** — no intensity, no colour, no rate, no
radius. All tuning is hardcoded in `bridgeeffects.py` and is **identical for both bridges**.

```python
ExplodeEmitter1 = App.ExplodeEmitterProperty_Create("Explode Emitter 1")
ExplodeEmitter1Forward.SetXYZ(0.471201, 0.054467, 0.880343)
ExplodeEmitter1Up.SetXYZ(0.483090, -0.851012, -0.205919)
ExplodeEmitter1Right.SetXYZ(0.737967, 0.522313, -0.427311)
ExplodeEmitter1.SetOrientation(Forward, Up, Right)
ExplodeEmitter1Position.SetXYZ(-153.817001, 21.539700, 12.759000)
ExplodeEmitter1.SetPosition(Position)
App.g_kModelPropertyManager.RegisterLocalTemplate(ExplodeEmitter1)
...
pObj.AddToSet("Scene Root", ExplodeEmitter1)
```
(`dbridgeproperties.py:9-20`, `:825-828`)

One specific blowable console on the Galaxy bridge, port side, ~13 units above deck. The names
`"Smoke Emitter N"` / `"Spark Emitter N"` / `"Explode Emitter N"` **are** the `pcHardpointName`
strings that round-trip through `GetHardpointName()` into `DoCrewReactions()`.

---

## 7. The severity ladder (`Bridge/bridgeeffects.py`)

`DoHullDamage(fCurHullPercent)` is a **C++ upcall entry point** — nothing in Python calls it (a
repo-wide grep finds only the definition). It bails silently if there is no bridge set or no
`"maincamera"`. Note it uses `GetSet("bridge")`, **not** `GetRenderedSet()`, so the *visuals* are
built even when the player is in tactical view; only the *sound* checks the rendered set.

| Tier | Condition | Smoke | Sparks | Explosion | Shake |
|---|---|---|---|---|---|
| **Light** | `> 0.85` | 20% chance | 80% chance | — | `(4.0, 2.0)` |
| **Moderate** | `> 0.50` | 50% chance | **always** | — | `(4.0, 2.0)` |
| **Heavy** | `≤ 0.50` | **always** | **always** | **always** | `(5.0, 3.0)` |

**There are only three tiers.** There is no critical/`<25%` rung — a ship at 5% hull looks exactly
like one at 50%.

A **console explosion is a `TGSequence` of four actions** on one shared hardpoint
(`bridgeeffects.py:63-188`): the explosion itself (with `AddIntensityKey` — a 0.15 s light flash, the
"room lights up" pop), then sparks, flames, and debris.

Per-effect parameters:

| Effect | Duration | Emit dur. | Interval | Texture |
|---|---|---|---|---|
| Smoke | 10 | 1.5 | 0.01 | `data/sphere.tga` |
| Spark | 1.55 | 1.35 | 0.005 | `data/spark.tga` |
| Explosion | 15 | 2.0 | 0.03 | `data/sphere.tga` |
| ↳ its sparks | 1.55 | 1.45 | 0.005 | `data/spark.tga` |
| ↳ its flames | 16 | 1.0 | 0.1 | `data/spark.tga` |
| ↳ its debris | 1.0 | 2.0 | 0.01 | `data/square.tga` |

Two quirks worth knowing:

- **Debris size keys are an inverse-CDF, not a curve.** `bridgeeffects.py:171-176` says so outright:
  *"Size keys for debris controllers … are used to randomly generate a size rather than
  interpolation of sizes … `AddSizeKey(0.8, 1.0)` # This says 80% of the particles will be < 1.0 in
  size."* (Not independently confirmed in the binary — see **OQ2**.)
- **Sound is rendered-set-gated and rate-limited.** `SparkSound()` returns immediately unless
  `GetRenderedSet().GetName() == "bridge"`, then throttles itself with a random 0–2 s cooldown on
  **real** time (`GetRealTime()`, so it keeps throttling correctly when the game is paused or
  time-scaled). It plays one of eight `ConsoleExplosion1-8` sounds.

> Stale comment in shipped code: `CreateSmoke(10)  # 5 seconds of smoke`. The argument is 10.

---

## 8. Alert states, and multiplayer

**Alert level is driven entirely from C++.** `GoToRedAllert` / `GoToYellowAllert` /
`GoToGreenAllert` (note the shipped misspelling — a useful symbol search key) have **zero Python
callers**. The driver is `OnAlertLevelChangedEvent` (**`0x006647D0`** — undefined in Ghidra,
recovered by capstone), a `TGEvent` whose source must be the Game object, switching on the int at
`event+0x28`.

```c
GoToGreenAllert  (0x00664840): +0x70 = 0; LeaveRed();  SetLightLevel(0.5f, 1.0f);
GoToYellowAllert (0x00664860): +0x70 = 0; LeaveRed();  SetLightLevel(0.5f, 1.0f);   // IDENTICAL
GoToRedAllert    (0x00664880): +0x70 = 1; EnterRed();  SetLightLevel(0.5f, 0.4f);
```

> **Yellow alert and green alert are byte-for-byte identical.** Yellow alert has **no distinct
> bridge visual** in the shipped game — an unimplemented state, not a decompiler artifact. (The
> *audio* and *dialogue* halves of yellow alert do exist, in `Bridge/XOCharacterHandlers.py` and the
> `YellowAlertSound` klaxon.)

`EnterRed` (`0x00663660`) / `LeaveRed` (`0x00663790`) start and stop the **blinking alpha
controllers** — `NiTimeController::Start(-FLT_MAX)` / `Stop()` on every item of the `+0xCC` list —
which is what drives the `"Blinking_GlowAlpha"` LUT target from §3.

### Multiplayer has no bridge

Everything in this document is **client-side presentation**. Nothing in it touches the network; only
the hull-damage *value* crosses the wire, as ordinary ship-state replication, and each client turns
it into a local `OnHullDamageEvent`.

`Multiplayer/MultiplayerGame.py:161-163` deletes the bridge set outright:

```python
# Unload our bridge set, which is specifically ignored from
# mission to mission, and generally ignored by the Episodes
App.g_kSetManager.DeleteAllSets()
```

and MP init calls `ClearRenderedSet()` rather than making the bridge rendered. `WarpSequence.py:111-115`
branches on `IsMultiplayer()` specifically to *avoid* the bridge — in single-player you watch the
warp from the bridge; in multiplayer you watch it from the warp set, because there is no bridge.
MP reuses only the *menu* half (`MissionShared.py:145-148` calls `LoadBridge.CreateCharacterMenus()`
but never `LoadBridge.Load()`). Or, as the developers put it
(`Multiplayer/MissionMenusShared.py:1998`):

```python
#	be on the bridge.. oops, we don't have a bridge in Multiplayer.
```

**For OpenBC's dedicated server, this entire subsystem is out of scope.**

---

## 9. Correction to `bridge-character-system.md`

> [!WARNING]
> **RETRACTED: "crew hit-reactions are gated OFF at low graphics detail."**
>
> [bridge-character-system.md](bridge-character-system.md) carries this claim, sourced to the gate in
> `DoCrewReactions` at `0x006642EB`: `Game+0x150 == 0 && Game+0x14C >= DAT_008E5C18`. The gate is
> real; the *interpretation* of `DAT_008E5C18` as a graphics-detail threshold is **unverified and
> probably wrong**:
>
> - `DAT_008E5C18` sits in `.data` and its **image initializer is `0x7F7FFFFF` = FLT_MAX**
>   (verified with a section-aware read; `.data` VA `0x008BB000`).
> - It has a trivial setter (`0x0065C3F4`) and getter (`0x0065C410`).
> - It has **~20 readers across completely unrelated systems** — `SetCondition` (`FUN_0056C470`),
>   `ApplySplashDamage` (`FUN_00593C10`), `swig_DamageableObject_IsDying`, the
>   `NewPlayerInGame` handler, UI code. That is the profile of a **shared FLT_MAX sentinel**, not a
>   bridge detail level.
>
> Taken literally with the image initializer, `+0x14C >= FLT_MAX` would never pass and crew reactions
> would be permanently off — which contradicts observed gameplay. So something must write one of
> these at boot; we have not found it. **Do not cite the detail-level claim as fact.** See **OQ1**.
>
> Separately, the **actual** bridge detail gate that *does* exist is Python-side and unrelated:
> `GalaxyBridge.py:32-38` maps `g_kImageManager.GetImageDetail()` → `["Low/", "Medium/", "High/"]`
> → an environment-map path handed to `LoadModel`.

The bridge particle path also **never consults `EffectController::GetEffectLevel`** (the
LOW/MEDIUM/HIGH effect-quality gate). Ship-side `Effects.py` checks it in six places;
`bridgeeffects.py` checks it in none, and neither `FUN_004DC660` nor `CreateEffect` reads any
effect-level global.

---

## 10. Open questions

**OQ1 — `Game+0x14C` / `Game+0x150` and `DAT_008E5C18`.** The semantics of the two Game fields, and
what writes `DAT_008E5C18` at runtime, are unresolved. This gates *all* crew hit-reactions, so it
matters. See §9.

**OQ2 — Particle key-array layout.** `AddColorKey` (vtable `+0x6C`), `AddAlphaKey` and `AddSizeKey`
were **not** decompiled. We therefore cannot state the key-array layout, cannot confirm whether the
`t` parameter is normalised 0..1 over particle lifetime (the Python usage implies it is), and cannot
independently confirm the Python comment that debris reinterprets size keys as a random
*distribution* rather than an interpolation. Also unresolved: the individual meaning of the `f2`/`f3`
floats passed into each controller ctor.

**OQ3 — Who reads `CameraObjectClass+0xE4`?** `BridgeSet::Render` saves it, sets it to `4` **iff the
viewscreen pass actually drew**, and restores it. `SetClass::RenderWithCamera` provably never reads
it (zero hits across the full 62 KB decompile; the function contains no `switch` at all). No reader
was found anywhere. *Speculative, LOW confidence:* it lets the viewscreen's own screen polygon skip
drawing so the already-rendered space pixels show through. **This is the one gap in an otherwise
complete compositing story.**

**OQ4 — Who writes `DAT_00995A48` (render-suppress)?** `SetClass::RenderWithCamera` and
`RenderDefaultCamera` both early-out on it. The decompiled corpus contains exactly two *readers*
(`01_core_engine.c:9477`, `02_utopia_app.c:9766`) and **no writer**. This looks like the single
highest-value global for the headless-server work and deserves a dedicated pass.

**OQ5 — What is `event+0x58`?** It selects between the two branches of `OnHullDamageEvent` (§5), and
therefore decides which shake ladder and which rate-limit regime applies — but neither the event
class nor the field's meaning has been identified. Plausibly "impact one-shot" vs "hull-percentage
changed", but that is **inference, not evidence**.

**OQ6 — LCARS ON/OFF colour constants.** `DAT_009A2800..08` (OFF) and `DAT_009A2820..28` (ON) live in
`.bss` — uninitialised in the image — so their runtime values are **not statically recoverable**. Do
not trust any flat-mapped value for these.

**OQ7 — `FUN_00663F30`'s node class.** It builds a 0xE8-byte `NiAVObject`-derived node from a
hardpoint property. Ghidra labels its ctor `NiBezierMesh_ctor`, which is almost certainly a
**mis-attributed merged symbol** (a known corpus-wide hazard — see `bridge-character-system.md`).
What matters is confirmed: `node+0x54..+0x5C` is its position.

---

## 11. Functions of record

Two functions documented here are **undefined in the Ghidra DB** and were recovered by raw capstone
disassembly of the PE. They are worth adding to the database:

| Address | Function | Why Ghidra missed it |
|---|---|---|
| `0x0067A490` | `ZoomCameraObjectClass::Update` | The span `0x0067A000–0x0067A7B0` is empty in the DB *and* in `reference/decompiled/` |
| `0x006647D0` | `BridgeObjectClass::OnAlertLevelChangedEvent` | Ghidra folds these bytes into `DoCrewReactionsAll` |

### Address index

| Address | Function |
|---|---|
| `0x004182F0` | `SetManager::MakeRenderedSet` |
| `0x00418660` | `SetManager::Render` |
| `0x0043B4F0` | `UtopiaModule::RenderFrame` |
| `0x004107D0` | `SetClass::RenderWithCamera` |
| `0x00410730` | `SetClass::Render` |
| `0x0040FFB0` | `SetClass::Update` |
| `0x00413CB0` | `SetClass::UpdateSounds` |
| `0x00416230` | `SetClass::CalcIsRendered` |
| `0x00665F20` | **`BridgeSet::Render`** (the only override) |
| `0x00665CC0` / `0x00665F00` | `BridgeSet::Create` / `SetViewScreen` |
| `0x00678A80` | **`ViewScreenObject::RenderViewscreen`** |
| `0x00678C30` | (clone temp NiCamera) |
| `0x006771A0` | (project bbox → screen rect) |
| `0x00677540` | (build sheared frustum) |
| `0x005140E0` / `0x00514260` | PushViewport / PopViewport |
| `0x00661360` / `0x00661460` | `BridgeObjectClass::Create` / ctor |
| `0x00661E40` | `BridgeObjectClass::InitFromSet` |
| `0x006631D0` | `BridgeObjectClass::Update` (flicker + light lerp) |
| `0x00663580` | `BridgeObjectClass::FlickerLCARs` |
| `0x006635E0` / `0x00663620` | `TurnLCARsOff` / `TurnLCARsOn` (**dead**) |
| `0x006638C0` / `0x00663910` | `SetLightLevel` / `ApplyLightLevel` |
| `0x00663A40` | `ApplyLUTToVertexColors` |
| `0x00663DB0` | **`GetHardpointProperty`** (the random console picker) |
| `0x006641C0` | `BridgeObjectClass::CreateEffect` |
| `0x006642B0` / `0x00664660` | `DoCrewReactions` / `DoCrewReactionsAll` |
| `0x006647D0` | `OnAlertLevelChangedEvent` |
| `0x00664840` / `0x00664860` / `0x00664880` | `GoToGreen` / `GoToYellow` / `GoToRedAllert` |
| `0x006648A0` | **`OnHullDamageEvent`** (the two branches) |
| `0x004DC660` | `BridgeEffectAction` ctor (all five factories) |
| `0x004DC9F0` / `0x004DCA30` / `0x004DCA70` | the three controller accessors |
| `0x0067A8D0` / `0x0067A490` | `ZoomCameraObjectClass::SetShake` / `Update` |

### Constants of record

| Symbol | Value | Section |
|---|---|---|
| `DAT_00889190` | `0.25f` (critical-hull threshold) | `.rdata` ✅ |
| `DAT_008887A8` | `0.5f` (Branch-B rate limit) | `.rdata` ✅ |
| `DAT_0088bf28` | `0.1f` (shake re-sample interval) | `.rdata` |
| `DAT_00956FA4` | `0.01` (light-lerp epsilon) | — |
| `DAT_008E5C18` | `0x7F7FFFFF` = FLT_MAX **in the image** | `.data` ⚠️ **not a detail level — see §9** |
| `DAT_009A2800` / `DAT_009A2820` | LCARS OFF / ON colour | `.bss` ⚠️ **not statically recoverable** |
| `DAT_00995A48` | render-suppress flag | ⚠️ **no writer found — OQ4** |
| `DAT_008D8B30` | split-Z master (class-static) | — |
