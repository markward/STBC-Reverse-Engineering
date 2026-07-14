> [docs](../README.md) / [gameplay](README.md) / bridge-character-system.md

---
title: Bridge Character System (CharacterClass, TG animation layer, set animations, mission choreography)
type: reference
audience: re-engineer
validated: 2026-07-14
supersedes: [2026-07-13]
methodology: FUNCTION_DOC_WORKFLOW_V5
binary:
  name: stbc.exe
  size: 6394712    # DISPUTED — the on-disk stbc.exe is 6,164,543 bytes. See §11 "Binary fingerprint".
  base: 0x00400000
status: partial
status_note: >
  Both 2026-07-13 Open Items are CLOSED (CharacterClass vtable enumerated; TGAnimAction::Play
  recovered). Every §5, §6, §7.2 and §8.3 claim below is now anchored in the live Ghidra DB.
  The doc stays `partial` rather than `verified` for two reasons, neither of which is a claim
  defect: (a) the binary fingerprint in this header does not match the stbc.exe on disk and is
  unresolved corpus-wide (§11); (b) ~20 addresses documented here exist only as *undefined code*
  in the Ghidra DB and could not be turned into named functions over MCP (§11).
evidence:
  - claim: "CharacterClass is class ID 0x8016 (NOT 0x8009 — that is Torpedo)"
    address: 0x005FE4B0
    function: swig_CharacterClass_Cast
    completeness: high
    confidence: high
    note: "swig_CharacterClass_Cast (0x005FE4B0) delegates to FUN_00666EB0, whose body is `(**(code **)(*param_1 + 8))(0x8016)` at 08_ai_pathfinding.c:12877. swig_Torpedo_Cast (0x00611610) delegates to FUN_00578110, whose body is the same IsA call with 0x8009 at 05_game_mission.c:28946. Corroborated by CharacterClass_GetObject (FUN_00666E50), which calls FUN_0040FE00(0x8016, name) at 08_ai_pathfinding.c:12860."
  - claim: "CharacterClass vtable 0x008948AC, sizeof 0x1B4, ctor 0x00666F10, dtor 0x00667420"
    address: 0x00666F10
    function: CharacterClass_Ctor
    completeness: high
    confidence: high
    note: "Create (0x00667D10) allocates via NiAlloc(0x1B4); the scalar-deleting dtor (0x006673F0) frees 0x1B4. Highest ctor field write is +0x1B0, so the size is exact, not a lower bound."
  - claim: "An animation NAME resolves to a Python function path, not to an asset path"
    address: 0x0066BE00
    function: CharacterClass_PlayAnimation
    completeness: high
    confidence: high
    note: "PlayAnimation looks the name up in the +0x90 string->string map (FUN_0045F810 binary search), then calls FUN_0066B290, which splits the dotted path at the LAST '.' and invokes TG_CallPythonFunction(module, func, self) — `self` obtained from vtable+0x20 (GetPyObject). The returned TGSequence is SWIG-unwrapped via FUN_006F8F70."
  - claim: "Character animation state is a bitfield at +0x80; CS_HIDDEN and CS_VISIBLE are write-only commands, not stored bits"
    address: 0x0066C0E0
    function: CharacterClass_SetFlags
    completeness: high
    confidence: high
    note: "IsStateSet (0x0066C0C0) is `flags & mask`. SetFlags (0x0066C0E0) / ClearFlags (0x0066C160) special-case 0x10 and 0x100: they never store the bit, and instead call model->vtable[+0x50] (NiAVObject::SetAppCulled) on the node at +0x18. Consequence: IsStateSet(CS_HIDDEN) always returns false."
  - claim: "ET_CHARACTER_ANIMATION_DONE = 0x0080004A, handled by CharacterClass::AnimationDoneHandler"
    address: 0x0066D350
    function: CharacterClass_AnimationDoneHandler
    completeness: high
    confidence: high
    note: "Registered by FUN_0066D220 onto the handler table at DAT_00991BA0. The event carries a CS_ flags payload at +0x28, written by SetAnimationDoneEvent (0x0066AE90); those flags are applied to the character on completion."
  - claim: "TGAnimNode derives from NiNode; resolves target nodes by name via NiAVObject::GetObjectByName (vtable+0x58)"
    address: 0x006C4900
    function: TGAnimNode_NiRTTI_Ctor
    completeness: high
    confidence: high
    note: "NiRTTI ctor at 0x006c4900 registers `NiRTTI(\"TGAnimNode\", &DAT_009a1870)`; DAT_009a1870 is the NiNode RTTI. Name lookup proven at three independent call sites: swig_TGAnimNode_FindNode (0x005c46f0), swig_TGAnimNode_SetRootNode (0x005c44f0), TGAnimNode::Copy (0x006c4bb0)."
  - claim: "Chairs and doors are plain named NiNodes in the bridge NIF — there is no prop/AnimatedObject class"
    address: 0x006C8290
    function: TGAnimationManagerClass_LoadAnimation
    completeness: high
    confidence: high
    note: "Set props are driven through the SAME TGAnimationManagerClass/TGAnimNode/TGAnimAction path as characters, against the bridge object's anim node. Exhaustive string grep of reference/decompiled/ for door|chair|turbolift|swivel returns zero hits: every animation name and asset path lives only in the Python scripts."
  - claim: "Animation completion is a TG-layer mechanism; NetImmerse 3.1 provides no completion callback. But it is NOT purely a TGAction invention — TGAnimBlender carries a C-level completion-callback pair at +0x58/+0x5C that the action layer rides on."
    address: 0x006FE760
    function: TGAction_AddCompletedEvent
    completeness: high
    confidence: high
    note: "TGAction::AddCompletedEvent (0x006FE760) appends to an event array at this+0x10; TGAction::Completed (0x006FE7C0, vtable+0x50 — corrected 2026-07-14, was misattributed to 0x006FE8A0) fires them via FireCompletedEvents (0x006FE8E0) and notifies the parent TGSequence (FUN_00700AF0). Underneath, TGAnimBlender::UpdateChannels fires the {fnptr, arg} pair at blender+0x58/+0x5C exactly once when every channel reports done, then nulls it; TGAnimAction supplies OnAnimDone (0x00704120) there. NetImmerse itself still provides nothing."
  - claim: "The pooled 0x60-byte animation controller is TGAnimBlender (RTTI 0x00997970, parent NiTimeController, vtable 0x00895B04); TGAnimationManagerClass is a singleton at 0x00997988"
    address: 0x006C6330
    function: TGAnimBlender_NiRTTI_Ctor
    completeness: high
    confidence: high
    note: "The RTTI filter constant DAT_00997970 used by the pooling walk in FUN_006C4950 resolves to the TGAnimBlender NiRTTI record; its NiRTTI ctor is 0x006C6330 and its parent record is NiTimeController. TGAnimBlender's own methods hard-code `MOV ECX, 0x997988` to reach the animation manager, which is what proves the manager is a singleton rather than a passed-in pointer."
  - claim: "TGAnimBlender's four mode bytes are +0x54 bUseBlendPath, +0x55 bLoop, +0x56 bExclusive, +0x57 bUseDefault"
    address: 0x006C6750
    function: TGAnimBlender_Start
    completeness: high
    confidence: high
    note: "Start (0x006C6750) is the dispatcher: +0x54 selects Manager::BlendAnimation vs Manager::UseAnimation; +0x55 re-phases (startTime += duration) on completion vs marking DONE; +0x56 drives blender stealing in AcquireBlender plus default-pose reset of unchannelled nodes; +0x57 seeds interpolation from the animation's stored default transform. Only TGAnimNode::UseAnimation clears +0x54."
  - claim: "TGAnimAction's flag bytes are +0x34 bExclusive, +0x35 bUseDefault, +0x36 bLoop, +0x37 bBlend — a DIFFERENT order from TGAnimBlender's, not a 1:1 memcpy"
    address: 0x00704140
    function: TGAnimAction_Play
    completeness: high
    confidence: high
    note: "Play (0x00704140) passes the four bytes individually into distinct TGAnimNode entry points (SetNonExclusiveAnimation / SetExclusiveAnimation / SetExclusiveAnimationUseDefault / UseAnimation); there is no block copy. The ctor (0x00703F90) normalises all four with `setne`. This REFUTES the 2026-07-13 claim that they 'map 1:1 onto the controller's +0x54..+0x57'. The inference that the ctor's 5th arg is the exclusive flag is CONFIRMED (it lands at +0x34 via arg3 ordering and is consumed as bExclusive)."
  - claim: "TGAnimAction::Play is at 0x00704140; a clip whose length resolves to <= 0 returns without playing AND without completing, stalling any waiting TGSequence forever"
    address: 0x00704140
    function: TGAnimAction_Play
    completeness: high
    confidence: high
    note: "Recovered 2026-07-14 by raw capstone disassembly of the PE. Ghidra's auto-analysis never created a function at this address because TGAnimAction's overrides are reachable only through vtable DATA pointers and never through a direct CALL, so there is nothing for the decompiler to follow. Closes the 2026-07-13 Open Item #2."
  - claim: "TGTimedAction (vtable 0x008967E0) sits between TGAnimAction and TGAction; only TGAnimAction routes through it"
    address: 0x007022F0
    function: TGTimedAction_Play
    completeness: high
    confidence: high
    note: "SWIG's ancestry export gives TGTimedAction -> TGAction -> TGObject, and TGAnimAction -> TGTimedAction. TGSoundAction / TGScriptAction / TGSequence derive from TGAction directly. Methods: Play 0x007022F0, Restart 0x007023E0, Skip 0x00702500, Completed 0x007024C0. The class was entirely absent from the 2026-07-13 revision."
  - claim: "TGSequence stores 12-byte entries {action, prereq, delay}; the dependency graph is NOT stored in the sequence — successors are started by TGEvents hung on the predecessor's completed-event list"
    address: 0x006FF040
    function: TGActionManager_FindActionIndex
    completeness: high
    confidence: high
    note: "AddAction(action, afterAction, delay) hangs a TGEvent (type 0x00050003 immediate / 0x00050005 delayed, objptr = successor's object ID) on afterAction's completed-event list. Play starts only roots (prereq == 0). FireCompletedEvents dispatching those events IS the scheduler. Because actions delete themselves in Completed(), every stored pointer is validated against a sorted registry via TGActionManager_FindActionIndex (0x006FF040) before use. New event IDs: 0x00050001 timed-action elapsed, 0x00050003 play-now, 0x00050005 play-after-delay."
  - claim: "There is no reverse playback anywhere in the TG animation layer — CYCLE_REVERSE is never written"
    address: 0x006C6980
    function: TGAnimBlender_AddChannelsForNode_Recursive
    completeness: high
    confidence: high
    note: "AddChannelsForNode_Recursive hard-codes m_fFrequency = 1.0f (0x3F800000) and cycle-type bits = CYCLE_CLAMP on every sub-controller it attaches. CYCLE_REVERSE is written nowhere in the layer. Playback time is driven purely by m_fPhase = -startTime; looping is TGAnimBlender re-phasing, not an NI cycle type. Sub-controllers are started with Start(-FLT_MAX) so they never self-expire. This UPGRADES the 2026-07-13 inference (which rested only on the existence of hand-authored `_reverse` clips) to proof."
  - claim: "Crew hit-reactions are dispatched by BridgeObjectClass::DoCrewReactions (0x006642B0). PARTIALLY RETRACTED 2026-07-14: the gate is real, but 'gated OFF at low graphics detail' is NOT supported — see docs/gameplay/bridge-rendering.md §9."
    address: 0x006642B0
    function: BridgeObjectClass_DoCrewReactions
    completeness: high
    confidence: medium
    note: "RETRACTION (2026-07-14): DAT_008E5C18 is NOT a graphics-detail threshold. It sits in .data with image initializer 0x7F7FFFFF (FLT_MAX), has a trivial setter/getter (0x0065C3F4 / 0x0065C410), and has ~20 readers across unrelated systems (SetCondition, ApplySplashDamage, swig_DamageableObject_IsDying, the NewPlayerInGame handler, UI code) — the profile of a shared FLT_MAX sentinel. FUN_004069B0 is the Game object (= *(PlayWindow+0x54)), not a settings object. The semantics of Game+0x14C / +0x150 remain UNRESOLVED. Do not cite the detail-level claim. Full evidence: docs/gameplay/bridge-rendering.md §9 + OQ1. ORIGINAL (unreliable) NOTE FOLLOWS. Detail gate: the settings object from FUN_004069B0 must have +0x150 == 0 and +0x14C >= DAT_008E5C18, else no reaction fires at all. Hardpoint -> verb via GetHardpointProperty(0x8141, name) (0x00663DB0) then the property's virtual class ID at vt+0x04: 0x8142 -> none; 0x8143 -> \"React\", maxDist 36.0, directional; 0x8144 -> \"HitHard\", maxDist infinite, blast radius 60.0; NULL hardpoint -> \"Hit\", maxDist infinite, non-directional. Characters enumerated by CharacterClass_GetObjectsInSet (0x00666D90, class 0x8016). The 2026-07-13 revision presented hit-reactions as unconditional."
  - claim: "DoHullDamage is a module-level PYTHON function; C++ calls UP into it. There is no swig_BridgeObjectClass_DoHullDamage."
    address: 0x006648A0
    function: BridgeObjectClass_OnHullDamageEvent
    completeness: high
    confidence: high
    note: "OnHullDamageEvent (0x006648A0) finds the \"maincamera\" object, shakes it, calls DoCrewReactionsAll (0x00664660), then calls TG_CallPythonFunction(\"Bridge.bridgeeffects\", \"DoHullDamage\", hullPct). The Python body is Bridge/bridgeeffects.py:191. Rate-limited by bridge+0x78 against cooldown DAT_008887A8. The 2026-07-13 revision had the call direction INVERTED."
  - claim: "Speech priority arbitrates WITHIN one character, not between characters; no cross-character speech arbiter exists in the corpus"
    address: 0x00441A90
    function: CharacterSpeakingQueue_Ctor
    completeness: high
    confidence: high
    note: "One CharacterSpeakingQueue per character, at CharacterClass+0x8C (this CONFIRMS the field previously marked *(inferred)*). Three priority queues at +0x14 / +0x2C / +0x44. CSP_MISSION_CRITICAL = 0, CSP_NORMAL = 1, CSP_SPONTANEOUS = 2 — settled by the `priority == 2` reject-if-busy gate in CharacterClass_AddSoundToQueue, NOT by the .rdata string order, which is reversed and misleading. The only global speech state is a 3-float volume array at DAT_0095716C. Two characters can freely talk over each other."
  - claim: "ZoomCameraObjectClass is class 0x80C0, a CameraObjectClass subclass; the 'zoom' is a view-frustum SCALE, not a camera move"
    address: 0x0067A8D0
    function: ZoomCameraObjectClass_SetShake
    completeness: high
    confidence: high
    note: "vtable 0x00894CC0 (54 slots), sizeof 0x164, code range 0x00679C60-0x0067ABAF. SWIG ancestry: CameraObjectClass -> BaseObjectClass -> TGEventHandlerObject -> TGTemplatedAttrObject -> TGAttrObject -> TGObject. bIsZoomed selects MinZoom (+0x144, 0.7) or MaxZoom (+0x148, 1.0), which multiplies the frustum edges of the owned NiCamera at +0xE8; the node never translates. SetShake(fMagnitude, fDuration) at 0x0067A8D0 takes MAGNITUDE FIRST — confirmed at the call site, which passes (4.0, 2.0) below the hull threshold and (2.0, 1.0) above."
  - claim: "CharacterClass vtable at 0x008948AC is 79 slots / 0x13C bytes"
    address: 0x008948AC
    function: (vtable data)
    completeness: high
    confidence: high
    note: "Enumerated in the live Ghidra DB on 2026-07-14. Closes the 2026-07-13 Open Item #1. Note this is the VTABLE size; the object sizeof remains 0x1B4."
  - claim: "Bridge characters are never replicated — the system is client-side presentation only"
    address: null
    function: (Python layer)
    completeness: high
    confidence: high
    note: "Multiplayer calls only LoadBridge.CreateCharacterMenus() (Multiplayer/MissionShared.py:145-148) and never CreateAndPopulateBridgeSet(). No animation opcode exists in the game opcode table. BridgeHandlers.TalkToGuest carries the developer comment `# Can't have guests in Multiplayer ;)` (BridgeHandlers.py:954)."
  - claim: "The merged-symbol import misattributes shared NetImmerse base-class helpers — a Ni*_* name does NOT identify the class that owns the call"
    address: null
    function: (Ghidra DB artefact)
    completeness: high
    confidence: high
    note: "Observed misattributions: TGAnimBlender_Ctor appears to call NiAlphaController_ctor (really NiTimeController::NiTimeController); TGAnimNode_Ctor 'calls' NiBezierMesh_ctor (really NiNode); swig_..._LoadAnimation 'calls' TGMatrix3_ToEulerAnglesXYZ (really PyInt_FromLong); NiAVObject::GetObjectByName (0x007E4EE0) is labelled NiFltAnimationNode_UpdateWorldData. Shared helpers each got ONE arbitrary owner name at import time."
---

# Bridge Character System

> [!NOTE]
> **The bridge crew are not driven by the engine — they are driven by Python, and the engine calls
> *up* into it.** An animation "name" registered on a character resolves not to an asset but to a
> **Python function path**; C++ composes a lookup key from the character's current location plus the
> requested action, calls the Python function, and plays the `TGSequence` it returns. That single
> indirection is the load-bearing mechanism of this entire system, and it is why walk-on/walk-off
> choreography composes across arbitrary station pairs without any C++ knowing what a bridge is.
>
> Three further facts reframe the subsystem, and each contradicts an intuitive reading:
> - **The captain is not a character.** There is no Captain object. `"maincamera"` is a
>   `ZoomCameraObjectClass`, and the captain standing, sitting, and walking in are *camera* animations.
> - **A door is architecturally a character with one bone.** Chairs, doors, characters, and the
>   captain's camera all run on one animation layer; props differ only in a single boolean argument.
> - **`CharacterClass` is `0x8016`.** It is *not* `0x8009` (that is `Torpedo`), despite what earlier
>   revisions of [tgset-system.md](tgset-system.md) claimed. See §3.1.

> [!IMPORTANT]
> **Scope for OpenBC: this system is client-side presentation and is never replicated.** Multiplayer
> loads the character *menus* but never the characters. A dedicated server has no bridge set, creates
> no `TGAnimNode`, and must never load `data/animations/*.nif`. See §10 for why this matters beyond
> mere absence — the failure mode if a headless path ever did instantiate a character is silent waste,
> not a crash.

Reference for BC's bridge-crew subsystem: how characters are constructed and bound to stations, how
their animations are dispatched, how set geometry (chairs, doors) animates in lock-step with them, and
how mission scripts choreograph walk-on / walk-off sequences.

### What changed on 2026-07-14

A four-agent live-Ghidra pass **renamed 201 functions in the Ghidra DB** (convention:
`ClassName_MethodName`), so everything below is now reachable by name in a live session rather than as
`FUN_xxxxxxxx`. **Both** Open Items from the 2026-07-13 revision are **closed**: the `CharacterClass`
vtable is enumerated (79 slots / `0x13C` bytes at `0x008948AC`), and `TGAnimAction::Play` has been read
for the first time (§6.2a).

Six previously-published claims were **refuted** and are corrected in place, each flagged where it sits:

| # | Was | Is |
|---|-----|----|
| C1 | `DoHullDamage` is a C++ method the script calls | It is a **Python** function and **C++ calls up into it** (§6.4) |
| C2 | `TGAction::Completed` = `0x006FE8A0`, `Skip` = `0x006FE860` | `Completed` = `0x006FE7C0`, `Skip` = `0x006FE8A0`, and `0x006FE860` is **`Abort`** — a slot the doc never had (§6.1) |
| C3 | `TGAnimAction`'s four bytes map 1:1 onto the controller's `+0x54`–`+0x57` | Same four *concepts*, **different order**; `Play` passes them individually (§6.2) |
| C4 | `ctrl+0x48` is an animation length driving TTL eviction | **Dead field.** Only ever written `= 0` (§5.3) |
| C5 | Speech priority arbitrates between characters | It arbitrates **within one character**. No cross-character arbiter exists (§8.3) |
| C6 | The hit-reaction key grammar is `<Location><Verb>[Left\|Right]`, always on | Missing `Standing` and `Fly` forms, and the whole path is **gated** on `Game+0x14C`/`+0x150` (§6.4). ⚠️ That gate was previously called a graphics-detail gate — **retracted 2026-07-14**, see §6.4 and [bridge-rendering.md](bridge-rendering.md) §9 |

> [!CAUTION]
> **Do not trust a merged-symbol `Ni*_*` name to identify the class that owns a call.** The
> merged-symbols import gave each *shared* NetImmerse base-class helper one arbitrary owner name, so
> the DB will tell you that `TGAnimBlender_Ctor` calls `NiAlphaController_ctor` (it calls
> `NiTimeController::NiTimeController`), that `TGAnimNode_Ctor` calls `NiBezierMesh_ctor` (it calls
> `NiNode`), and that `swig_..._LoadAnimation` calls `TGMatrix3_ToEulerAnglesXYZ` (it calls
> `PyInt_FromLong`). `NiAVObject::GetObjectByName` (`0x007E4EE0`) is labelled
> `NiFltAnimationNode_UpdateWorldData`. Read the callee's body, not its name.

---

## 1. The Four Layers

Read bottom-up; each layer knows nothing of the one above it.

| Layer | What it provides | Owns |
|-------|------------------|------|
| **NetImmerse 3.1** | Raw keyframe playback and skinning. No sequencing, **no completion callback.** | `NiKeyframeController`, `NiKeyframeData`, `NiBone`, `NiTriShapeSkinController`, `NiAnimBlender` |
| **TG animation layer** | Named clip registry, per-node controller pooling, blending, **a one-shot C-level done callback.** | `TGAnimationManagerClass`, `TGAnimNode`, **`TGAnimBlender`** |
| **TG action layer** | Scheduling, sequencing, **completion *events*.** | `TGAction`, `TGTimedAction`, `TGSequence`, `TGAnimAction`, `TGSoundAction`, `TGScriptAction` |
| **Game / Python** | Characters, stations, choreography. | `CharacterClass`, `CharacterAction`, `Bridge/*.py` |

The critical structural point: **Totally Games built the middle two layers themselves.** NetImmerse
3.1 offers only the substrate. Attributing sequencing or completion notification to the engine will
mislead a reimplementation — in NI 3.1 you would have to poll a controller's time against its length,
and BC never does that.

Be precise about *where* in TG completion lives, though. It is not, as the 2026-07-13 revision implied,
purely a `TGAction` invention: **`TGAnimBlender` carries a `{fn ptr, arg}` callback pair at
`+0x58`/`+0x5C`**, fired exactly once by `UpdateChannels` when every channel reports done, then nulled.
`TGAnimAction` supplies `OnAnimDone` there and turns that one C callback into a *TGEvent*. So the
animation layer provides the edge; the action layer provides the semantics. **NetImmerse still provides
neither** — the headline claim survives intact, but a clean-room spec should reproduce the two-tier
mechanism rather than collapse it.

The equally critical point is that an animation is **not a special kind of thing**. `TGAnimAction` has
exactly the same `Play` / `Restart` / `Skip` / `Completed` shape as `TGSoundAction` and
`TGScriptAction`. That is why a cutscene can interleave animation, dialogue, camera moves, and script
callbacks in one `TGSequence` — and it is the single most important idea to carry into a clean-room
implementation.

---

## 2. Engine Foundation (NetImmerse 3.1)

Brief, and mainly to establish vocabulary and to rule out anachronisms.

### 2.1 What exists in 3.1

| Class | RTTI | Role |
|-------|------|------|
| `NiTimeController` | `0x00978118` | Abstract base; everything animated hangs a controller off an `NiObjectNET` |
| `NiKeyframeController` / `NiKeyframeData` | `0x00975F64` / `0x00975F20` | TRS keys. The workhorse. |
| `NiKeyframeManager` | `0x009760CC` | 3.1's sequencing primitive |
| `NiSequenceStreamHelper` | `0x009762F4` | Streaming carrier for controllers with no live targets yet |
| `NiAnimBlender` | `0x00976058` | Blending |
| `NiTextKeyExtraData` | `0x00976044` | String markers on the timeline |
| `NiSkinController` (abstract) / `NiTriShapeSkinController` | `0x00978E74` | Skinning |
| `NiBone` | `0x00978908` | **Inherits `NiNode`** — a skeleton is just a named NiNode hierarchy |

### 2.2 What does NOT exist (do not write these into a spec)

`NiSkinInstance`, `NiSkinData`, `NiSkinPartition`, `NiControllerSequence`, `NiControllerManager`,
`NiInterpolator`, `NiTransformInterpolator`, `NiActorManager`. All are NI 4.x / Gamebryo-era. Zero
occurrences across `docs/` and `reference/decompiled/`.

In particular, 3.1 skinning has **no instance/data split** — bone count, vertex weights, and bone refs
all live *inside* the controller. That split is precisely the refactor that later enabled hardware
palette skinning, and it had not happened yet. *(Inference, well-founded:)* 3.1 targets DX7
fixed-function and has no bone-palette concept, so skinning is **software**, deforming vertices on the
CPU every frame.

### 2.3 Bind-by-name, and how it fails

A NIF animation carries **no pointers to its targets** — it carries *names*. At attach time the
manager walks the target scene graph and resolves each controller's target by string-matching against
node names.

**It fails silently.** Rename a bone, or point a clip at a graph that lacks the node, and the
controller simply never drives anything. No exception; the sequence still "plays" and
`GetAnimationLength()` still returns a sane number. You get a limb that doesn't move. This is why the
shipped content is so rigidly named, and it is the first thing to check when porting assets.

*(2026-07-14: this is now **confirmed at both levels**, not inferred. A clip-name miss in the registry
returns `xor eax,eax; ret`, so `blender+0x4C` — the "resolved" flag — stays `0` and the blender sits
inert until it is garbage-collected: no log, no exception, no Python error. A node-name miss inside
`GetObjectByName` (`NiAVObject` vtable+`0x58`, function `0x007E4EE0`) leaves `TGAnimNode+0xE8` `NULL`,
**and the node goes on accepting further animation calls** as if nothing were wrong.)*

---

## 3. CharacterClass (0x8016)

### 3.1 Identity — and a correction

**`CharacterClass` is class ID `0x8016`. `0x8009` is `Torpedo`.**

Earlier revisions of [tgset-system.md](tgset-system.md) read the `IsA(0x8009)` test in
`SetClass::EnterSet` / `ExitSet` as a Character special-case. It is a *torpedo* special-case, which
means **the set-transition events are not a character hook**: bridge crew enter and leave sets through
the generic `0x0080005D` / `0x0080005F` path like any other object. That doc is now corrected.

The class ID oracle is the SWIG cast wrapper, and it is worth internalising as a general technique —
every game class has one:

| Wrapper | Address | Delegates to | Tests |
|---------|---------|--------------|-------|
| `swig_CharacterClass_Cast` | `0x005FE4B0` | `FUN_00666EB0` | `IsA(0x8016)` |
| `swig_Torpedo_Cast` | `0x00611610` | `FUN_00578110` | `IsA(0x8009)` |

Corroborated by `CharacterClass_GetObject` (`FUN_00666E50`) and `GetNumClassObjects`
(`FUN_00666DC0`), both of which query `0x8016`.

| Property | Value |
|----------|-------|
| Class ID | `0x8016` |
| vtable | `0x008948AC` |
| sizeof | `0x1B4` (exact — highest ctor write is `+0x1B0`) |
| ctor / dtor | `0x00666F10` / `0x00667420` |
| Scalar-deleting dtor | `0x006673F0` |
| Static factory `Create` | `0x00667D10` — `(bodyNIF, headNIF [, int female])` |
| NIF init | `0x00667ED0` (loads body + head; `FUN_00667D60` attaches head to body) |
| Event-handler table | `DAT_00991BA0` |
| Inheritance | `CharacterClass → ObjectClass → BaseObjectClass → TGEventHandlerObject → TGTemplatedAttrObject → TGAttrObject → TGObject` |

Related IDs recovered in the same pass: `CharacterAction` `0x8018`, `BridgeObjectClass` `0x8019`,
`BridgeSet` `0x80D2`.

### 3.2 Struct layout

Every row below is double-anchored: the SWIG accessor's offset matches the constructor's default
write.

| Offset | Field | Anchor |
|--------|-------|--------|
| `+0x18` | `NiAVObject*` model root (inherited) | `SetFlags` calls `(*+0x18)->vt+0x50` = `SetAppCulled` |
| `+0x20` | current set (inherited from `ObjectClass`) | — |
| **`+0x68`** | **head NIF path (`char*`)** | strdup'd *beside* the body path in `InitFromNIFs` (`0x00667ED0`) — **added 2026-07-14; the prior revision listed only `+0x6C`** |
| `+0x6C` | body NIF path (`char*`) | strdup in `0x00667ED0` |
| `+0x74` | "Yes sir" override string | `GetYesSir` |
| `+0x78` / `+0x7C` | Size / Gender | ctor = 0 / 1 |
| **`+0x80`** | **`CS_` state bitfield (uint)** | `IsStateSet` = `flags & mask`; ctor = 0 |
| `+0x84` | AudioMode (`CAM_`) | ctor = 2 |
| `+0x88` | CharacterName | ctor = 0 |
| `+0x8C` | `CharacterSpeakingQueue*` — **CONFIRMED** (was *inferred*) | ctor allocates 0x60 bytes, vtable `0x0088B1B8`; queue ctor `0x00441A90` (§8.3) |
| **`+0x90`** | **animation-name → Python-path map** | ctor `NiAlloc(0x18)` + `FUN_0045F640` |
| **`+0x98`** | **head-look blend rate (float)** — **NOT a static 0.5f** | Decayed every frame by `frameTime * DAT_008887A8` and floored at `0.15f` in `UpdateHeadLookAt` (`0x0066A2E0`), which tracks the camera through the `"Bip01 Head"` NiNode |
| `+0x9C` / `+0xA0` | Location / TurnTowardsLocation | getters |
| **`+0xB0`** | **lip-sync / facial-morph controller (0x4C bytes)** | Allocated in `AttachHeadToBody` (`0x00667D60`) — **added 2026-07-14** |
| `+0xB8` | BlinkChance (float) | ctor = `0x3DCCCCCD` (0.1f) |
| `+0xC4` / `+0xCC` | IsAnExtra / IsActive (bytes) | ctor = 0 |
| `+0xC8` | random-animation timer | ctor = `-(float)rand(30)` |
| `+0xD4` | StatusBox | ctor = 0 |
| `+0x13C` | RandomAnimationEnabled (byte) | **ctor = 1 — idle fidgets are on by default** |
| `+0x140` | RandomAnimationChance (float) | getter |
| `+0x148` / `+0x14C` | Database (TGL) / Menu | getters |
| `+0x150`–`+0x158` | LookAtAdj vec3 | `SetLookAtAdj` |
| **`+0x15C`** | **current animation record\*** | dtor stops it |
| `+0x160` | animation queue count | `IsGoingToAnimate` = `count != 0` |
| `+0x164` / `+0x168` | queue head / tail | nodes are `{+0 rec, +4 next, +8 prev}` |
| `+0x16C`–`+0x174` | pooled freelist / chunks / chunk size (= 2) | ctor |
| `+0x178` | BlinkStages | ctor = −1 |
| `+0x17C` | AnimatedSpeaking (byte) | ctor = 0 |
| `+0x1A8` | PhonemeGroup | `UsePhonemeGroup` |
| `+0x1AC` | LastTalkTime (float) | ctor = 0 |

**There is no "is seated" field and no chair or station pointer.** Seatedness is one bit in `+0x80`,
and the station binding lives entirely in the *set*, as the object's name (§7.2).

### 3.3 State flags (`CS_`, at `+0x80`)

Proven from the `Is*` wrappers, each of which passes a literal to `IsStateSet` (`0x0066C0C0`):

| Bit | Name |
|-----|------|
| `0x001` | `CS_STANDING` |
| `0x002` | `CS_GLANCING` |
| `0x004` | `CS_TURNED` |
| `0x008` | `CS_UI_DISABLED` |
| `0x020` | `CS_INITIATIVE` |
| `0x800` | `CS_UI_ENABLED` |

*Inferred by declaration order in `App.py`:* `CS_IDLE` = 0, `0x40` = `CS_MIDDLE`, `0x80` = `CS_SEATED`,
`0x200` = `CS_CLEAR_GLANCE`, `0x400` = `CS_CLEAR_TURNED`, `0x1000` = `CS_STOP_INITIATIVE`.

> [!WARNING]
> **`CS_HIDDEN` (`0x10`) and `CS_VISIBLE` (`0x100`) are write-only commands, not stored bits.**
> `SetFlags` (`0x0066C0E0`) and `ClearFlags` (`0x0066C160`) special-case them: the bit is *never
> stored*, and instead the model node's `SetAppCulled` is called directly
> (`SetFlags(0x10)` = cull on, `SetFlags(0x100)` = cull off; `ClearFlags` inverted).
>
> **Therefore `IsStateSet(CS_HIDDEN)` always returns false.** Visibility must be queried from the
> scene node, not the flag word. A reimplementation that models these as ordinary bits will diverge
> the first time a script asks whether a character is hidden.

`SetFlags` has one further side effect worth reproducing: if `CS_UI_DISABLED` is set and the
character's menu is up, it calls `MenuDown()`.

### 3.4 Animation categories (`CAT_`)

Proven from `IsAnimatingInterruptable` (`0x0066A5D0`, accepts `{0,1,5,6}`) and
`IsAnimatingNonInterruptable` (`0x0066A630`, tests `== 2`):

`0 = BREATHE`, `1 = INTERRUPTABLE`, `2 = NON_INTERRUPTABLE`, `3 = TURN`, `4 = TURN_BACK`,
`5 = GLANCE`, `6 = GLANCE_BACK`.

---

## 4. The Core Mechanism: name → Python function

This is the part that most needs to be understood before anything else makes sense.

### 4.1 Registration

Python registers a **factory function path**, not an asset:

```python
pFelix.AddAnimation("DBTacticalTurnCaptain",
                    "Bridge.Characters.LargeAnimations.TurnAtTTowardsCaptain")
```
(`Bridge/Characters/Felix.py:208`)

`AddAnimation` inserts the pair into the sorted string→string map at `+0x90` (`FUN_0045F670` insert,
`FUN_0045F810` binary-search lookup; two string pools, keys at helper `+0x04`, values at `+0x0C`).

### 4.2 Dispatch

`PlayAnimation` (`0x0066BE00`) then:

1. `FUN_0045F810(name)` → the dotted Python path.
2. **`FUN_0066B290(path)`** — copies to a 256-byte stack buffer, **splits at the last `'.'`**, and
   calls `TG_CallPythonFunction(module, func, …, self)`, where `self` comes from `vtable+0x20`
   (`GetPyObject`). The Python function **returns a `TGSequence`; it does not play it.** The result is
   SWIG-unwrapped via `FUN_006F8F70`.
3. `SetAnimationDoneEvent(anim, doneFlags)` then
   `SetCurrentAnimation(anim, CAT, playFlags, NULL)`.

`SetCurrentAnimation` (`0x0066AEF0`) appends a **0x10-byte record**:
`{+0: TGAnimation object ID, +4: CS_ flags to apply while playing, +8: CAT_ type, +0xC: strdup'd name}`.

`PlayAnimationFile` (`0x0066BEB0`) is the escape hatch — it bypasses the name map and builds the
animation from a file path directly. Mission scripts use it for one-off clips (§8.3).

### 4.3 The interruptability / UI interlock

`PlayAnimation`'s second Python argument selects the mode, and the flag interplay tells a
self-consistent story that independently confirms two bit values:

| 2nd arg | doneFlags | CAT type | playFlags |
|---------|-----------|----------|-----------|
| `> 0` | 0 | 1 (`INTERRUPTABLE`) | 0 |
| `== 0` | **`0x800`** (`CS_UI_ENABLED`) | 2 (`NON_INTERRUPTABLE`) | **`8`** (`CS_UI_DISABLED`) |
| `< 0` | *(no done event)* | 2 | 0 |

Read the middle row: a non-interruptable animation **disables the UI while it plays and re-enables it
on completion**, carried entirely in the done-event's flag payload. That is the mechanism by which a
cutscene locks the player out, and it needs no separate cutscene state.

### 4.4 The key grammar

C++ composes the lookup key from the character's **current location** plus the requested action. This
is what makes choreography compose:

| `CharacterAction` | Key C++ builds | Registration |
|-------------------|----------------|--------------|
| `AT_MOVE, "P1"` while at `"DBL1M"` | `"DBL1MToP1"` | `Picard.py:143` |
| `AT_MOVE, "C2"` while at `"DBL1M"` | `"DBL1MToC2"` | `Saffi.py:133` |
| `AT_TURN` toward Captain at `DBTactical` | `"DBTacticalTurnCaptain"` | `Felix.py:208` |
| `AT_TURN_BACK` | `"DBTacticalBackCaptain"` | `Felix.py:209` |
| `AT_BREATHE` (idle) | `"DBTacticalBreathe"` | `Felix.py:227` |
| `AT_GLANCE_AT` | `"DBTacticalGlanceCaptain"` | `Felix.py:223` |
| `AT_PLAY_ANIMATION, "PushingButtons"` | literal key `"PushingButtons"` | `Felix.py:234` |

Hit reactions (`"DBTacticalHit"`, `"DBTacticalHitHard"`, `"DBTacticalReactLeft"`, …) are driven from
the engine side, not by scripts — see §6.4, which also gives the **full** grammar. The 2026-07-13
revision under-stated it: there is also a **`Standing` suffix** (appended when `CS_STANDING` is set,
e.g. `"XHitHardStanding"`, `"EBG1MHitStanding"`) and a **`<Location>Fly` key** for a character close
enough to a hard hit to be physically thrown (`"EBG2MFly"`). All three are real registered keys in the
shipped scripts.

The location string is rewritten at the *end* of every move sequence (`AT_SET_LOCATION_NAME`), so the
next `AT_MOVE` composes against the new position. That's the whole state machine.

### 4.5 Idle behaviour

`AddRandomAnimation(path [, posture, weight, flag])` builds a weighted idle pool, gated by posture
(`SITTING_ONLY` / `STANDING_ONLY` / `BOTH`):

```python
pFelix.AddRandomAnimation("Bridge.Characters.LargeAnimations.DBTConsoleInteraction",
                          App.CharacterClass.SITTING_ONLY, 25, 1)
```
(`Felix.py:231`)

Firing chance is `0.75` for station officers (`Felix.py:50`) but `.01` for Picard and extras
(`Picard.py:47`, `MissionLib.py:1578`) — **guests deliberately hold still** so they don't upstage a
scripted scene.

---

## 5. The TG Animation Layer

### 5.1 `TGAnimationManagerClass` — the clip registry

A global singleton, exposed to Python as `App.g_kAnimationManager`. It holds a **sorted array of
animation records, binary-searched by name** (`mgr+0x00` array, `+0x04` count, `+0x08` capacity,
doubling growth; each record's name at `record+0x0C`).

| Method | Address | Signature (after `this`) |
|--------|---------|--------------------------|
| `LoadAnimation` | `0x006C8290` | `(const char* nifPath, const char* animName)` |
| `MapDefaultAnimation` | `0x006C80A0` | `(NiNode*, const char* name)` |
| `FreeAnimation` | `0x006C8560` | `(const char* name)` |
| `UseAnimation` | `0x006C8730` | `(TGAnimNode*, const char* name, bool, float, float)` |
| `BlendAnimation` | `0x006C87E0` | `(TGAnimNode*, float, float, bool, bool, bool, const char* name)` |
| `UseDefault` | `0x006C88A0` | `(TGAnimNode*, const char* name)` |
| `GetAnimationLength` | `0x006C8940` | `(const char* name) → float` |
| `IsLoaded` | `0x006C89E0` | `(const char* name) → bool` |
| `ClearAnimations` | `0x006C7DD0` | `()` |
| `PositionUsingAnimation` | `0x006C8A80` | `(TGAnimNode*, const char* name)` |

**BC ships zero `.kf` files — animations are `.nif`.** The second argument to `LoadAnimation` is the
**string handle** everything downstream refers to the clip by:

```python
kAM.LoadAnimation("data/animations/db_stand_h_m.nif", "db_stand_h_m")
```

So there are *two* name-binding layers stacked: TG's clip-name → loaded-animation table, and NI's
controller → node-name resolution underneath it (§2.3). Both fail silently.

### 5.2 `TGAnimNode` — the per-object animation head

An **`NiNode` subclass** (NiRTTI ctor `0x006C4900`, parent RTTI `DAT_009A1870` = `NiNode`). Every
`BaseObjectClass` carries one: `GetAnimNode()` is a virtual at **vtable+0x64**
(`swig_BaseObjectClass_GetAnimNode` at `0x005F3AB0`). Ships, characters, cameras, and the bridge set
object all animate through this one interface.

Layout: `+0xE8` root `NiNode*`; `+0xEC`–`+0xF4` cached root translation; `+0x11C`–`+0x124` cached
parent translation; `+0x14C` blend time (float).

| Method | Address |
|--------|---------|
| `UseAnimation` | `0x006C4D20` |
| `SetExclusiveAnimation` | `0x006C4D90` |
| `SetNonExclusiveAnimation` | `0x006C5070` |
| `SetExclusiveAnimationUseDefault` | `0x006C53F0` |
| `StopNonExclusiveAnimation` | `0x006C5350` |
| `Stop` | `0x006C57B0` |
| `UseAnimationPosition` | `0x006C5460` |
| `IsAnimate` | `0x006C5760` |
| `Copy` | `0x006C4BB0` |

Target nodes are resolved **by name**, via the inherited `NiAVObject::GetObjectByName` at
**vtable+0x58**.

### 5.3 `TGAnimBlender` — the pooled controller

The 2026-07-13 revision described this class without naming it. **It is `TGAnimBlender`**, and it is a
first-class NI citizen:

| Property | Value |
|----------|-------|
| RTTI | `0x00997970` (the filter constant the pooling walk uses) |
| Parent RTTI | **`NiTimeController`** |
| vtable | `0x00895B04` (`+0x30` Start, `+0x34` Stop, `+0x40` SetTarget) |
| NiRTTI ctor | `0x006C6330` |
| sizeof | `0x60` |

And a free bonus that falls out of its body: **`TGAnimationManagerClass` is a singleton at
`0x00997988`** — `TGAnimBlender` reaches it by hard-coding `MOV ECX, 0x997988` rather than taking a
pointer.

All of §5.2 funnels into **`FUN_006C4950`** ("acquire a blender"). It walks the node's NI controller
list, filters by the RTTI above, and **reuses an idle blender or allocates a fresh one**. Start time is
stamped from the game clock (`DAT_009A09D0 + 0x90`).

**This is why several animations can run concurrently on one node** — one blender per concurrent
animation. It is exactly what a bridge needs: a chair swivel and a turbolift door at the same time.

Fields: `+0x3C` target root node, `+0x44` start time, `+0x48` *(dead — see below)*, `+0x4C` resolved
flag, `+0x50` strdup'd name, `+0x54`–`+0x57` four mode bytes, **`+0x58`/`+0x5C` completion-callback
pair**.

> [!WARNING]
> **`+0x48` is a dead field, and the 2026-07-13 revision was wrong about it.** It was described as an
> animation length driving TTL-style eviction of expired controllers. In fact it is written **only** by
> `InitDefaults` (`= 0`) and by `Copy`. Nothing ever stores a duration there. The eviction test
> therefore degenerates to `elapsed > 0.0` — which is to say **any surplus blender past the first
> candidate is destroyed immediately**, on the very tick it is examined. There is no TTL. Reproducing
> the "expiry" semantics literally would be reproducing a field that does nothing.

#### The four mode bytes, solved

`Start` (`0x006C6750`) is the dispatcher, and it reads all four:

| Byte | Default | Meaning |
|------|---------|---------|
| `+0x54` | `1` | **`bUseBlendPath`** — `1` → `Manager::BlendAnimation` (honours blend time); `0` → `Manager::UseAnimation` (snap). **Only `TGAnimNode::UseAnimation` ever clears it.** |
| `+0x55` | `0` | **`bLoop`** — on completion, set ⇒ `startTime += duration` and re-phase; clear ⇒ mark DONE. Ignored on the `UseAnimation` path. |
| `+0x56` | `1` | **`bExclusive`** — two effects: (a) `AcquireBlender` *steals* an active blender and `Stop()`s every other blender on the node; (b) nodes with no channel in this animation are reset to their default pose. |
| `+0x57` | `0` | **`bUseDefault`** — seed interpolation from the animation's stored default transform rather than from zero. |

#### The completion callback

`+0x58`/`+0x5C` hold a `{fn ptr, arg}` pair. `UpdateChannels` fires it **exactly once**, when every
channel reports done, and then nulls it. This is the C-level plumbing that `TGAnimAction`'s completion
rides on (§6.2a) — worth stating plainly, because §6.1 reads as if completion were invented wholesale
in the action layer. It wasn't; the action layer *promotes a callback into an event*.

### 5.4 Exclusive vs. non-exclusive

The design that makes a seated officer able to gesture while talking: an **exclusive** animation owns
the whole skeleton (walk, sit), while **non-exclusive** ones layer on top (talk gestures, blinks).
Without this you would have to author the cross-product of every posture and every gesture.

### 5.5 Blending — and a sharp limit

Blending is real (`TGAnimNode.SetBlendTime`, `TGAnimationManagerClass.BlendAnimation`, over
`NiAnimBlender`).

But **there is no reverse playback.** Chairs ship explicit hand-authored `_reverse` clips —
`EB_chair_H_face_capt` *and* `EB_chair_H_face_capt_reverse`. If the controller supported a negative
time rate, nobody would have baked a second clip. Any reimplementation that "helpfully" adds reverse
playback will silently double-cover these assets.

That was an inference on 2026-07-13. **It is now proof.**
`TGAnimBlender_AddChannelsForNode_Recursive` (`0x006C6980`) hard-codes, on *every* sub-controller it
attaches, `m_fFrequency = 1.0f` (`0x3F800000`) and cycle-type bits = **`CYCLE_CLAMP`**. `CYCLE_REVERSE`
is written **nowhere** in the layer. Three consequences worth carrying into a spec:

- **Playback time is driven purely by `m_fPhase = -startTime`.** The blender does not scrub the NI
  controller; it shifts its phase.
- **Looping is TGAnimBlender re-phasing** (`+0x55`, §5.3), *not* an NI cycle type. If you implement
  looping by setting `CYCLE_LOOP` on the NI side you will have built a different machine that happens
  to look the same until something asks whether the animation is done.
- **Sub-controllers are started with `Start(-FLT_MAX)`** so they never self-expire. The blender owns
  the entire notion of "finished".

---

## 6. The TG Action Layer (and how completion works)

### 6.1 `TGAction`

> [!WARNING]
> **Three addresses in the 2026-07-13 revision were shuffled.** The slot *numbers* were right; the
> addresses behind them were wrong.
>
> | Slot | Was published as | Actually |
> |------|------------------|----------|
> | `+0x48` `Skip` | `0x006FE860` | **`0x006FE8A0`** |
> | `+0x4C` `Abort` | *(not documented at all)* | **`0x006FE860`** |
> | `+0x50` `Completed` | `0x006FE8A0` | **`0x006FE7C0`** |
>
> The error was easy to make and is worth knowing about, because you will make it again: **`Skip` and
> `Completed` have byte-identical bodies.** Matching on body text will happily hand you the wrong slot.
> Match on the vtable.

| Function | Address |
|----------|---------|
| `AddCompletedEvent(TGEvent*)` | `0x006FE760` |
| `FireCompletedEvents()` | `0x006FE8E0` |
| `Play()` (vtable+0x40) | `0x006FE800` |
| `Restart()` (vtable+0x44) | `0x006FE830` |
| `Skip()` (vtable+0x48) | **`0x006FE8A0`** |
| `Abort()` (vtable+0x4C) | **`0x006FE860`** |
| `Completed()` (vtable+0x50) | **`0x006FE7C0`** |

Fields: `+0x08` packed count/flags, `+0x10` completed-event array, `+0x14` parent `TGSequence*`,
`+0x18` start time, `+0x1C` "use real time" bool (selects frame time `clock+0x54` vs. game time
`clock+0x90`).

`Completed()` fires the event array, then — if the action belongs to a sequence — notifies the parent
(`TGSequence::ActionCompleted`, `FUN_00700AF0`), then releases itself.

> [!NOTE]
> **This is the completion *event* mechanism, and NetImmerse has none.** Do not attribute
> animation-completion notification to the engine layer in any clean-room spec. Do, however, be exact
> about the layering: the raw done-edge comes from `TGAnimBlender+0x58`/`+0x5C` (§5.3); `TGAction` is
> what turns it into a schedulable event. See §10.

#### `TGTimedAction` — the class the 2026-07-13 revision missed entirely

There is an intermediate class between `TGAnimAction` and `TGAction`: **`TGTimedAction`**, vtable
`0x008967E0`. SWIG's ancestry export is decisive — `TGTimedAction → TGAction → TGObject`, with
`TGAnimAction` hanging below it.

**Only `TGAnimAction` routes through it.** `TGSoundAction`, `TGScriptAction` and `TGSequence` all derive
from `TGAction` directly. Its job is the *duration* half of an animation action: `TGTimedAction::Play`
arms event `0x00050001` at `now + duration`, which is how a looping anim action gets a deadline.

| Method | Address |
|--------|---------|
| `Play` | `0x007022F0` |
| `Restart` | `0x007023E0` |
| `Skip` | `0x00702500` |
| `Completed` | `0x007024C0` |

#### The action family, side by side

This table is the doc's central architectural claim (§1) rendered as evidence — **every action type has
the same shape**, and `inh` means "inherits, does not override":

| slot | `TGAction` | `TGTimedAction` | `TGAnimAction` | `TGAnimPosition` | `TGSoundAction` | `TGScriptAction` | `TGSequence` |
|------|-----------|-----------------|----------------|------------------|-----------------|------------------|--------------|
| `+0x40` Play | `6FE800` | `7022F0` | **`704140`** | `704870` | `703140` | `6FF840` | `7008E0` |
| `+0x44` Restart | `6FE830` | `7023E0` | `7042D0` | inh | `703270` | inh | inh |
| `+0x48` Skip | `6FE8A0` | `702500` | `704410` | inh | `703440` | inh | `700B40` |
| `+0x4C` Abort | `6FE860` | inh | inh | inh | inh | inh | inh |
| `+0x50` Completed | `6FE7C0` | `7024C0` | `704400` | inh | `7033B0` | inh | `700A70` |

And the sharper point the 2026-07-13 revision missed by not putting the columns next to each other:
**`TGSequence` is itself a `TGAction`.** Sequences nest. A cutscene is a tree, not a list.

### 6.2 `TGAnimAction`

| Property | Value |
|----------|-------|
| ctor | `0x00703F90` — `__thiscall (TGAnimNode*, const char* name, int, int, int, int)` |
| vtable | `PTR_FUN_00896474` |
| sizeof | `0x38` |
| SWIG factory | `0x005E07B0`, format `"OO\|iiii"`, defaults **1, 1, 0, 1** |
| Vtable slots | `+0x40` Play, `+0x44` Restart(float), `+0x48` Skip, `+0x50` Completed |

Fields: `+0x20` duration (initialised from `GetAnimationLength(name)`), `+0x28` `TGAnimNode*`
(ref-counted), `+0x2C` anim-node object ID, `+0x30` strdup'd name, and four flag bytes at
`+0x34`–`+0x37`.

**The four flag bytes are now solved** — and the 2026-07-13 revision got their *meaning* right and
their *mapping* wrong:

| Byte | ctor arg | Default | Meaning |
|------|----------|---------|---------|
| `+0x34` | arg3 | `1` | **`bExclusive`** |
| `+0x35` | arg5 | `0` | **`bUseDefault`** |
| `+0x36` | arg4 | `1` | **`bLoop`** |
| `+0x37` | arg6 | `1` | **`bBlend`** |

All four are booleans — the ctor normalises each with `setne`.

> [!WARNING]
> **REFUTED: "those four bytes map 1:1 onto the controller's `+0x54`–`+0x57`".** They are the same four
> *concepts*, but in a **different order**, and there is no copy of any kind between them. `Play`
> (§6.2a) reads each byte individually and uses it to select a **different `TGAnimNode` entry point**.
> Compare:
>
> | | `TGAnimBlender` (§5.3) | `TGAnimAction` |
> |---|---|---|
> | `+0x34` / `+0x54` | `bUseBlendPath` | `bExclusive` |
> | `+0x35` / `+0x55` | `bLoop` | `bUseDefault` |
> | `+0x36` / `+0x56` | `bExclusive` | `bLoop` |
> | `+0x37` / `+0x57` | `bUseDefault` | `bBlend` |
>
> A reimplementation that models this as one shared four-byte mode word will silently swap `loop` and
> `exclusive` on every animation in the game.

The 2026-07-13 *inference* that the exclusive flag is the one the SWIG factory calls "arg 5" was
otherwise **correct, and is now proven** — two agents derived it independently, one from the producer
side (the ctor's argument ordering) and one from the consumer side (`Play`'s branch on `+0x34`). The
call-site evidence stands: every **character** call passes `…, 0, 0, 1)`; every **set-prop** call
(chairs, doors) passes `…, 0, 0)` and takes the defaults.

**Blend time is `0.34s`** by default — or `duration * 0.75` for clips shorter than `0.34s`, so a very
short clip is not swallowed by its own blend-in.

And note what the universal script idiom actually means, now that the flags are readable:

```python
App.TGAnimAction_Create(node, name, 0, 0)     # bExclusive=0, bLoop=0
```

**Non-exclusive, non-looping. That is every door, every chair, and every walk-on in the game.**

`TGAnimAction` is also **streamable** (Write `0x00704420`, Read `0x00704480`, post-load fixup
`0x007044F0` resolving the anim node by object ID through the global ID→pointer hash at
`DAT_0099A418`). Anim actions can be saved, not merely constructed live.

### 6.2a `TGAnimAction::Play` — read for the first time (`0x00704140`)

This was **Open Item #2** on 2026-07-13, and the reason it stayed open is itself the lesson:

> [!IMPORTANT]
> **Ghidra never created a *function* at `0x00704140`.** `TGAnimAction`'s overrides are reachable only
> through **vtable DATA pointers** — nothing ever `CALL`s them directly — so auto-analysis has no edge
> to follow and never promotes the bytes to a function. The decompiler cannot decompile what is not a
> function, and GhidraMCP 1.4 exposes no `create_function` endpoint, so the gap could not be closed
> over the wire either.
>
> **It was recovered by raw-disassembling the PE with capstone.** Record that technique. It will recur
> — every vtable-only override in this codebase has the same hole (see the list in §11).

```c
void __thiscall TGAnimAction::Play(TGAnimAction *this)          // vtable +0x40
{
    if (!TGAnimationManager::IsLoaded(g_AnimMgr, this->name))   // 0x006C89E0
        { this->vtable[0x50](); return; }                       // Completed()

    float origDuration = this->duration;                        // +0x20, cached BEFORE refresh
    if (this->duration <= 0.0f)
        this->duration = GetAnimationLength(g_AnimMgr, this->name);
    if (this->duration <= 0.0f) return;                         // BUG: no Play, no Completed. Stuck. (§9.8)

    this->startTime = g_Clock->gameTime;                        // +0x18 <- clock+0x90

    if (this->bBlend /*+0x37*/) {
        this->animNode->blendTime /*+0x14C*/ =
            (origDuration > 0 && origDuration < 0.34f) ? origDuration * 0.75f : 0.34f;

        if (!this->bExclusive /*+0x34*/)
            TGAnimNode_SetNonExclusiveAnimation(node, name, startTime, this->bLoop, OnAnimDone, this->objectID);
        else if (this->bUseDefault /*+0x35*/)
            TGAnimNode_SetExclusiveAnimationUseDefault(node, name, startTime, this->bLoop, OnAnimDone, this->objectID);
        else
            TGAnimNode_SetExclusiveAnimation(node, name, startTime, this->bLoop, OnAnimDone, this->objectID);

        this->duration = GetAnimationLength(name);
    } else {
        TGAnimNode_UseAnimation(node, name, this->bExclusive, startTime, 0.0f, OnAnimDone, this->objectID);
    }

    if (origDuration > 0.0f && this->bLoop /*+0x36*/ == 1) {
        this->duration = origDuration;
        TGTimedAction::Play(this);                              // 0x007022F0 -> event 0x50001 @ now+duration
    }
}
```

Three things in there are load-bearing beyond the flag decode:

**1. `OnAnimDone` (`0x00704120`) resolves the action by *object ID*, not by pointer.** It is a 29-byte
free thunk — not a method — that calls `TGObject_FindByID` (`0x006F0EE0`) and then dispatches
`vtable+0x50`. That ID indirection is **what makes it safe for the anim node to fire a callback after
the action has already deleted itself in `Completed()`**. A dangling `this` would crash here; an ID
that no longer resolves simply does nothing. It also independently proves that `+0x50` is `Completed`.

**2. `Skip` (`0x00704410`) is `jmp [vtable+0x50]`.** So **skipping an anim action merely *completes*
it — it does not snap the clip to its end pose.** If a player skips a cutscene, the characters do not
teleport to where the animation would have left them; they stop where they are and the sequence moves
on. That is almost certainly why the shipped choreography ends every move with an explicit
`AT_SET_LOCATION_NAME` (§4.4) rather than trusting the pose.

**3. `Play` ignores `+0x1C` ("use real time").** It stamps game time unconditionally, while
`TGAction::Play`, `TGTimedAction::Play` and `TGAction::Restart` all honour the flag. A shipped
inconsistency — see §9.10.

Siblings: `Restart` (`0x007042D0`) is `Play` with `startTime = gameTime - elapsed`; `Completed`
(`0x00704400`) is `jmp TGTimedAction::Completed`.

### 6.2b How `TGSequence` actually schedules

Never RE'd before this pass, and it is not what the API shape suggests.

Sequence fields: entry array at `+0x24`, entry count at `+0x20`, a `bCompleting` re-entrancy guard at
`+0x28`, and a pending-timer list at `+0x2C`/`+0x30`. **Entries are 12 bytes:**

```c
struct TGSequenceEntry {   // 12 bytes
    TGAction *action;      // +0x00
    TGAction *prereq;      // +0x04  — the "afterAction" argument, or NULL for a root
    float     delay;       // +0x08
};
```

> [!NOTE]
> **The dependency graph is not stored in the sequence.** That entry array is a *registry*, not a
> schedule.
>
> `AddAction(action, afterAction, delay)` hangs a **`TGEvent` on `afterAction`'s completed-event list**
> — type `0x00050003` (play now) or `0x00050005` (play after delay), with the successor's **object ID**
> as the event's objptr. `Play()` starts only the **roots** (`prereq == 0`), arming a condition handler
> for any non-zero delay. When an action completes, `FireCompletedEvents` dispatches those events — **and
> that dispatch is what starts the successors.**
>
> So the sequence does not walk a graph and it does not tick. It seeds the roots and gets out of the
> way; the graph lives distributed across the actions' own event lists. This is why actions can outlive
> their sequence, why nesting works (§6.1), and why every stored action pointer has to be validated
> against a sorted registry (`TGActionManager_FindActionIndex`, `0x006FF040`) before use — **actions
> delete themselves in `Completed()`**, so a raw pointer in the array may already be garbage.

New event IDs recovered in this pass:

| ID | Meaning |
|----|---------|
| `0x00050001` | Timed-action duration elapsed (armed by `TGTimedAction::Play`) |
| `0x00050003` | Play successor now |
| `0x00050005` | Play successor after a delay |

### 6.3 `TGAnimPosition` — pose without playing

ctor `0x00704730`, vtable `PTR_FUN_008964D4`, sizeof `0x2C`, `Play` at `0x00704870`. It applies a
clip's **first frame as a pose** and immediately completes:

```
if (g_kAnimationManager.IsLoaded(m_pcName))
    m_pkAnimNode->UseAnimationPosition(m_pcName);
this->Completed();
```

This is how characters get *snapped* to their stations at bridge load, rather than walking there. It's
also how the guest chair is deployed (§6.5).

### 6.4 Damage reactions — the one engine-driven animation path

Everything else in this system is script-driven. Hit reactions are not. This section was **substantially
wrong** on 2026-07-13 and is rewritten.

> [!WARNING]
> **REFUTED: `DoHullDamage` is not a C++ method, and the call direction was inverted.** There is no
> `swig_BridgeObjectClass_DoHullDamage`. `DoHullDamage` is a **module-level Python function**
> (`Bridge/bridgeeffects.py:191`), and **C++ calls *up* into it**:
> `TG_CallPythonFunction("Bridge.bridgeeffects", "DoHullDamage", hullPct)`, from
> `BridgeObjectClass::OnHullDamageEvent` at **`0x006648A0`**. The severity ladder (smoke / sparks /
> explosion / camera shake by hull band) is Python, not binary. Which is exactly the pattern §4
> describes — it is just running in the *other* direction.

#### The dispatcher: `BridgeObjectClass::DoCrewReactions` (`0x006642B0`)

Scripts call it when a console blows:

```python
pcHardpointName = pAction.GetHardpointName()
pBridgeObject.DoCrewReactions(pcHardpointName)
pBridgeObject.FlickerLCARs(3.0)
pAction.Play()
```
(`bridgeeffects.py:54-59`)

**Step 1 — a gate (NOT a detail gate).** The object returned by `FUN_004069B0` must satisfy **both**
`+0x150 == 0` **and** `+0x14C >= DAT_008E5C18`. Fail either and **no reaction fires at all**. The
gate itself is real and byte-verified.

> [!WARNING]
> **Retracted 2026-07-14: this is not a graphics-detail gate.** Earlier revisions of this doc called
> `DAT_008E5C18` "the graphics-detail global with a threshold" and concluded that crew hit-reactions
> "can be switched off at low detail." That interpretation is **unsupported**. `DAT_008E5C18` sits in
> `.data` with an image initializer of `0x7F7FFFFF` (**FLT_MAX**), has a trivial setter/getter
> (`0x0065C3F4` / `0x0065C410`), and has **~20 readers across unrelated systems** — `SetCondition`,
> `ApplySplashDamage`, `swig_DamageableObject_IsDying`, the `NewPlayerInGame` handler, UI code. That
> is the profile of a **shared FLT_MAX sentinel**. `FUN_004069B0` is also not a "settings object": it
> is `*(PlayWindow + 0x54)`, the **Game** object.
>
> The meaning of `Game+0x14C` / `Game+0x150`, and what writes `DAT_008E5C18` at runtime, are
> **unresolved**. Do not model this as a detail level. Full evidence and the open question:
> [bridge-rendering.md](bridge-rendering.md) §9 and OQ1.

**Step 2 — hardpoint → verb.** `GetHardpointProperty(0x8141, name)` (`0x00663DB0`) fetches the
property; its **virtual class ID** (`vt+0x04`) selects the reaction:

| Property class | Verb | maxDist | Notes |
|----------------|------|---------|-------|
| `0x8142` | — | — | **No reaction at all** |
| `0x8143` | `"React"` | **36.0** | Directional (Left/Right) |
| `0x8144` | `"HitHard"` | ∞ | Plus a **60.0** blast radius |
| *(hardpoint `NULL`)* | `"Hit"` | ∞ | Non-directional |

**Step 3 — per character.** `CharacterClass_GetObjectsInSet` (`0x00666D90`) enumerates class `0x8016`
in the set. For each, `d = |charPos(vt+0x94) − hardpointWorldPos(prop+0x54..0x5C)|`, and then:

- **`HitHard` and `d >= 60.0`** → key `"<Location>Fly"` — **the character is physically thrown.**
- **else if `d < maxDist`** → key `"<Location><Verb>[Left|Right]"`, where side is the **sign of the X
  delta**, **plus the suffix `"Standing"` if `CS_STANDING` is set.**
- then `ClearExtraAnimations()`; and `if (!IsGoingToAnimate()) PlayAnimation(key, -1, 0)` — the `-1`
  selecting `CAT_NON_INTERRUPTABLE` **with no done event** (§4.3, bottom row).

So the full grammar is `<Location>` + (`Hit` | `HitHard` | `React`) + (`Left` | `Right`)? +
(`Standing`)?, **or** `<Location>Fly`. Corroborated in the shipped scripts, which register
`XHitHardStanding`, `EBG1MHitStanding` and `EBG2MFly` as real keys — none of which the previous
grammar could have produced.

Note the ordering consequence of that last line: **a character already mid-animation does not react.**
Reactions lose every race against choreography, which is presumably deliberate — you do not want a
cutscene walk interrupted by a hull hit.

#### The siblings

`DoCrewReactionsAll(bool bHard)` (`0x00664660`) is the blunt version: no hardpoint, therefore **no
distance test, no Left/Right, and no `Fly`.** Everybody reacts, identically.

`OnHullDamageEvent` (`0x006648A0`) is what the hull actually raises. It finds the `"maincamera"` object,
shakes it (§7.2 — the captain's camera *is* the captain), calls `DoCrewReactionsAll`, and then calls up
into Python for the cosmetic ladder. It is **rate-limited** by `bridge+0x78` against the cooldown at
`DAT_008887A8`, so a sustained beating does not turn into a seizure.

Note what those per-ship "bridge properties" files (`dbridgeproperties.py` / `EBridgeProperties.py`)
actually are: **particle-effect hardpoints only** (explode/spark/smoke emitters with positions and
orientations, machine-generated). They contain **no character placement data**. Placement lives in the
animation NIFs, addressed by location name.

### 6.5 Chairs and doors

There is **no prop class**. Chairs and doors are plain **named `NiNode`s inside the bridge NIF**,
animated through the *bridge object's* anim node:

```python
pSet        = App.g_kSetManager.GetSet("bridge")
pBridge     = pSet.GetObject("bridge")      # BridgeObjectClass
pBridgeNode = pBridge.GetAnimNode()
```

An exhaustive string grep of `reference/decompiled/` for `door|chair|turbolift|swivel` returns **zero
hits**. Every animation name and asset path exists only in Python. **The animated-prop system is fully
data-driven** — a mod can add a new animated prop with no binary change, provided the target node name
exists in the set NIF.

**Chairs animate in lock-step with the character.** Sitting at Helm plays `db_sit_h_m` on the
character and `db_chair_H_in` on the bridge, both added to the sequence with the *same predecessor* so
they run in parallel:

```python
pAnimAction_Sit = App.TGAnimAction_Create(pCharacter.GetAnimNode(), "db_sit_h_m", 0, 0)
pSequence.AddAction(pAnimAction_Sit, pAnimAction_WalkFromLift)
pAnimAction = App.TGAnimAction_Create(pBridgeNode, "db_chair_H_in", 0, 0)
pSequence.AddAction(pAnimAction, pAnimAction_WalkFromLift)
```
(`MediumAnimations.py:231-234`)

Turning to face the captain swivels the chair the same way (`db_face_capt_h` on the character,
`db_chair_H_face_capt` on the bridge), with the hand-authored `_reverse` pair for turning back.

**Doors** have two mechanisms. The raw one is a bare `TGAnimAction` on the bridge node with no sound.
The good one is `LiftDoorAction` — and it is worth appreciating that **this one Python function is the
entire "door system"**:

```python
def LiftDoorAction(pAction, pSetObject, pcDoorOpen, pcSoundName,
                   pcDoorClose = None, fTimeOpen = 1.0):
    pSeq = App.TGSequence_Create()
    pOpenAction = App.TGAnimAction_Create(pSetObject.GetAnimNode(), pcDoorOpen, 0, 0)
    pSeq.AddAction(pOpenAction)
    if (pcSoundName != None):
        pSeq.AddAction(App.TGSoundAction_Create(pcSoundName))
    if (pcDoorClose != None):
        pSeq.AddAction(App.TGAnimAction_Create(pSetObject.GetAnimNode(), pcDoorClose, 0, 0),
                       pOpenAction, fTimeOpen)
    pSeq.Play()
    return(0)
```
(`Actions/EffectScriptActions.py:145-164`)

**Door timing is asymmetric, and deliberately so:**

| Direction | When the door opens |
|-----------|---------------------|
| Walk-**on** | `+0.125s` after the sequence starts — the character emerges *through* it |
| Walk-**off** | `GetAnimationLength(walkClip) − ~1.5s` — it opens *ahead* of the character, who walks into it |

The **guest chair** is the only set animation played outside a character sequence:
`PutGuestChairOut()` / `PutGuestChairIn()` use `TGAnimPosition`, so the chair **snaps** rather than
animating. `PutGuestChairOut()` runs unconditionally at the end of every `LoadBridge.Load()`; missions
that seat a guest call `PutGuestChairIn()`. *(The names read backwards — `EB_chair_X_in` means the
chair is stowed* into *the wall, i.e. `PutGuestChairOut`.)*

---

## 7. Bridge Composition

### 7.1 Load sequence

`LoadBridge.Load(sBridgeConfigScript)` takes a **config module name string** — `"GalaxyBridge"` or
`"SovereignBridge"`.

```python
pBridgeSet = App.BridgeSet_Cast(App.g_kSetManager.GetSet("bridge"))
if (pBridgeSet == None):
    pBridgeSet = CreateAndPopulateBridgeSet()      # first time only
else:
    ResetExtraLocations()
    if (pBridgeSet.IsSameConfig(sBridgeConfigScript)):
        return                                      # already loaded — no-op
    else:
        pOldMod = __import__("Bridge." + pBridgeSet.GetConfig())
        pOldMod.UnloadAnimations()
        pOldMod.UnloadSounds()

pMod = __import__("Bridge." + sBridgeConfigScript)
pMod.CreateBridgeModel(pBridgeSet)
pMod.ConfigureCharacters(pBridgeSet)
pMod.PreloadAnimations()
pBridgeSet.SetConfig(sBridgeConfigScript)
Bridge.Characters.CommonAnimations.PutGuestChairOut()
```
(`LoadBridge.py:64-118`)

**The crew are created once, ever** — `CreateAndPopulateBridgeSet()` (`LoadBridge.py:176-234`) runs
only on first load, and the characters **persist across mission teardowns**. Order matters:

1. Create the `BridgeSet`, add it to the `SetManager` as `"bridge"`.
2. Create an ambient light, then `UnilluminateEntireSet()` — lighting is **opt-in**; each character
   re-adds itself.
3. **`CreateCharacterMenus()` — menus before characters**, because each `CreateCharacter()` does
   `pChar.SetMenu(pWindow.FindMenu(...))`.
4. The five station officers, in order: **Felix** (Tactical), **Kiska** (Helm), **Saffi** (XO),
   **Miguel** (Science), **Brex** (Engineer).
5. Three random extras (coin-flip male/female per slot).
6. Sounds, looping bridge ambience, and the `ET_BRIDGE_BEEP` timer.

### 7.2 Station binding is the set-object name

There is no station field on the character. `pSet.AddObjectToSet(pChar, "Tactical")`, and everything
downstream looks the crew up by name via `CharacterClass_GetObject(pSet, "Tactical")`
(`FUN_00666E50` → `FUN_0040FE00(0x8016, name)`).

| Station key | Character | Menu name |
|-------------|-----------|-----------|
| `"Tactical"` | Felix Savali | `Tactical` |
| `"Helm"` | Kiska Tyson | `Helm` |
| `"XO"` | Saffi Larsen | **`Commander`** ← menu and station names differ |
| `"Science"` | Miguel | `Science` |
| `"Engineer"` | Brex | `Engineering` |
| `"Picard"` / `"Data"` / `"Saalek"` | guests | per-character |

> [!NOTE]
> **There is no Captain character.** `"maincamera"` is a `ZoomCameraObjectClass`, and captain
> stand/sit/walk-in are *camera* animations (`DBCaptainStand`, `DBCaptainSit`, `WalkCameraToCaptOnD`),
> which fire `ET_CAMERA_ANIMATION_DONE` rather than `ET_CHARACTER_ANIMATION_DONE`. `"Captain"` appears
> only as a *turn-target string* in `AT_SAY_LINE` actions. Mouse movement rotates the captain's head
> by rotating the camera.

#### `ZoomCameraObjectClass` — effectively the sixth crew member

| Property | Value |
|----------|-------|
| Class ID | **`0x80C0`** |
| vtable | `0x00894CC0` (54 slots) |
| sizeof | `0x164` |
| Code range | `0x00679C60`–`0x0067ABAF` |
| Inheritance | `ZoomCameraObjectClass → CameraObjectClass → BaseObjectClass → TGEventHandlerObject → TGTemplatedAttrObject → TGAttrObject → TGObject` |

So it **is** a proper `CameraObjectClass` subclass (SWIG ancestry export), which means it carries a
`TGAnimNode` at vtable+`0x64` like everything else — which is precisely why the captain can be
choreographed by the same machinery as the crew, with no special case anywhere.

**The "Zoom" is a view-frustum scale, not a camera move.** `bIsZoomed` selects `MinZoom` (`+0x144`,
`0.7`) or `MaxZoom` (`+0x148`, `1.0`), and that scalar multiplies the frustum edges of the owned
`NiCamera` at `+0xE8`. **The node never translates.** If you implement "zoom" as a dolly or an FOV
change you will get a subtly different image and a very different feel.

`SetShake(float fMagnitude, float fDuration)` @ **`0x0067A8D0`** — **magnitude first**, which is not
what the name order tempts you to assume. Confirmed at the call site in `OnHullDamageEvent` (§6.4),
which passes `(4.0, 2.0)` below the hull threshold and `(2.0, 1.0)` above it: **a worse hit shakes
harder and longer**, which only parses correctly with magnitude in the first slot.

### 7.3 Size classes

`CharacterClass` has a 3-value size enum (`SMALL` / `MEDIUM` / `LARGE`), and it exists because
**animations are authored per body mesh** — skeletons differ in limb length, so a "sit at Tactical"
clip for a Large body does not fit a Small one. Hence the `_S` / `_M` / `_L` clip suffixes and the
separate animation modules.

| Size | Body NIF | Who |
|------|----------|-----|
| `LARGE` | `BodyMaleL` | Felix (Tactical) — **only** |
| `SMALL` | `BodyMaleS` | Brex (Engineer), Miguel (Science) |
| `MEDIUM` | `BodyMaleM` / `BodyFemM` / `BodyKlingon` / `BodyCardassian` / `BodyKessok` | everyone else (~38) |

> [!WARNING]
> **`SetSize()` and the animation module are decoupled in practice.** `Korbus.py` declares
> `SetSize(MEDIUM)` but binds `LargeAnimations` — he sits at Tactical in E4M4. What actually selects a
> character's animation set is **which module its `AddAnimation()` strings point at**, not its size
> enum. `SetSize()` is used C++-side for LOD, head height, and tooltip placement.

Characters are always **body NIF + head NIF**, then a texture swap:

```python
App.g_kModelManager.LoadModel(CharacterPaths.g_pcBodyNIFPath + "BodyMaleL/BodyMaleL.nif", "Bip01")
App.g_kModelManager.LoadModel(CharacterPaths.g_pcHeadNIFPath + "HeadFelix/felix_head.nif", None)
pFelix = App.CharacterClass_Create(<bodyNIF>, <headNIF>)
pFelix.ReplaceBodyAndHead(<bodyTGA>, <headTGA>)
```
(`Felix.py:34-37`. `"Bip01"` is the skeleton root-node name. A third `1` argument to `Create` selects
the female skeleton.)

`CharacterPaths.py` resolves asset paths by detail level — and note that **geometry has only one LOD**;
only *textures* have Low/Med/High variants.

### 7.4 The animation modules

| Module | Lines | Covers |
|--------|-------|--------|
| `CommonAnimations.py` | 1098 | Size-agnostic clips, the location→pose dispatcher, captain-camera moves, guest chair |
| `SmallAnimations.py` | 1030 | Engineer (E) + Science (S) stations |
| `MediumAnimations.py` | 1923 | Helm (H), Commander/XO (C), Guest (X) |
| `LargeAnimations.py` | 573 | Tactical (T) only |
| `PicardAnimations.py` | 268 | Picard's guest chair (P) and his unique bridge-crossing walks |
| `SharedAnimations.py` | 80 | **Dead code** — imported by nothing (§9) |

Function names encode `[BridgePrefix][Station]<Verb>[Target]`: no prefix = Galaxy/D-bridge, `EB` =
Sovereign/E-bridge; stations `T`/`H`/`C`/`S`/`E`/`X`/`P`, gallery spots `G1`–`G3`, turbolifts
`L1`–`L3`. So `MoveFromL1ToT` and `EBMoveFromL1ToT` are the two bridges' versions of the same move.

`PicardAnimations` exists as its own module because Picard is the only character who occupies the
guest seat and walks the *interior* of the bridge (P→H→T→C1→P), which no station officer ever does.

`CommonAnimations.SetPosition()` is a 40-branch `if pCharacter.GetLocation() == "..."` dispatcher
covering both bridges plus **19 partial-set locations** (`CardassianSeated`, `FederationOutpostSeated`,
`KlingonSeated`, `ShuttleSeated`, …) — used when a bridge character appears on somebody *else's* set
via the viewscreen. The turbolift (`L1*`) branches also call `SetHidden(1)`: **being in the turbolift
is just being hidden.**

---

## 8. Mission Choreography

### 8.1 The walk-on idiom

Here is Picard's entrance, and it exercises every mechanism in this document at once:

```python
def MoveFromL1ToP1(self):
    kAM.LoadAnimation("data/animations/db_L1toP_P.nif", "db_L1toP_P")
    pBridge = App.g_kSetManager.GetSet("bridge").GetObject("bridge")
    pSequence = App.TGSequence_Create()

    # 1. Reset the face (cancels any mid-speech expression)
    pOpenEyes = Bridge.Characters.CommonAnimations.EyesOpenMouthClosed(self)
    pSequence.AddAction(pOpenEyes)

    # 2. The walk clip itself, on the CHARACTER's anim node
    pAnimAction_WalkFromLift = App.TGAnimAction_Create(pCharacter.GetAnimNode(), "db_L1toP_P", 0, 0)
    pSequence.AddAction(pAnimAction_WalkFromLift, pOpenEyes)

    # 3. The turbolift door + sound, on the BRIDGE's anim node, 0.125s in
    pDoorAction = App.TGScriptAction_Create("Actions.EffectScriptActions", "LiftDoorAction",
                                            pBridge, "doorl1", "LiftDoor")
    pSequence.AddAction(pDoorAction, pOpenEyes, 0.125)

    # 4. On completion, tell the character to become STANDING (this also un-hides him)
    pEvent = App.TGIntEvent_Create()
    pEvent.SetEventType(App.ET_CHARACTER_ANIMATION_DONE)
    pEvent.SetDestination(pCharacter)
    pEvent.SetInt(App.CharacterClass.CS_STANDING)
    pSequence.AddCompletedEvent(pEvent)

    # 5. Rewrite his location, so the NEXT AT_MOVE composes the right key
    pSequence.AppendAction(App.CharacterAction_Create(
        pCharacter, App.CharacterAction.AT_SET_LOCATION_NAME, "DBGuest1"))

    return pSequence            # NOTE: returns. Does not play.
```
(`Bridge/Characters/PicardAnimations.py:86-106`)

Five steps: **face reset → walk clip → door + sound offset into the walk → completion event that flips
the character's state → location rewrite that sets up the next move.** Walk-off is the exact mirror:
stand, walk to the lift, open the door ~1.25s *before* arrival, and fire
`ET_CHARACTER_ANIMATION_DONE(CS_HIDDEN)` — the script's own comment reads *"Add event to hide character
after it gets into the turbolift."*

### 8.2 Sequencing API

```python
pSequence = App.TGSequence_Create()
pSequence.AddAction(pAction)                        # start immediately
pSequence.AddAction(pAction, pAfterAction)          # start when pAfterAction completes
pSequence.AddAction(pAction, pAfterAction, fDelay)  # ...plus an offset in seconds
pSequence.AppendAction(pAction [, fDelay])          # chain onto the tail
pSequence.AddCompletedEvent(pEvent)                 # fire a TGEvent when the whole sequence ends
pSequence.Play()
```

Actions of *any* type mix freely: `App.CharacterAction_Create(...)`,
`App.TGScriptAction_Create(module, func, *args)`, `App.TGSoundAction_Create(name)`,
`App.TGAnimAction_Create(...)`, `App.TGAction_CreateNull()` (a null anchor, useful for building loops).

### 8.3 Dialogue, and how audio syncs to animation

`AT_SAY_LINE` is the workhorse, and it does the syncing itself:

```python
App.CharacterAction_Create(g_pKiska, App.CharacterAction.AT_SAY_LINE,
                           "IncomingMsg6", "Captain", 1, g_pGeneralDatabase)
```

Arguments 4 and 5 are `turnTo` and `turnBack`: `("Captain", 1)` makes the character **turn to the
captain, speak, and turn back** — with the chair swivelling under her. `(None, 0)` speaks without
turning. The C++ action plays the TGL sound, lip-flaps via the registered `SpeakA`/`SpeakE`/`SpeakU`
facial images, and **blocks the sequence until the line ends**. `AT_SPEAK_LINE_NO_FLAP_LIPS` is the
no-lip-sync variant.

#### `CharacterSpeakingQueue` — and a correction

> [!WARNING]
> **REFUTED: speech priority does *not* arbitrate between characters.** The 2026-07-13 revision said
> `CSP_*` "arbitrates when two characters want to talk at once." It does not. There is **one
> `CharacterSpeakingQueue` per character**, hanging off `CharacterClass+0x8C` (a field that was marked
> *(inferred)* and is now **confirmed**), and it arbitrates lines **within that single character**.
>
> **No cross-character speech arbiter exists anywhere in the corpus.** Two bridge officers can, and
> will, talk straight over each other. The only *global* speech state in the whole system is a 3-float
> volume array at `DAT_0095716C`, written by `swig_CharacterClass_SetVolumeForLineType` — **with no
> bounds check on the index.**

Ctor `0x00441A90`. (The class is split across two translation units — ctor/dtor at
`0x00441A90`–`0x00441BFF`, methods at `0x00672180`–`0x00672F9F` — which is why it looks like two
unrelated blobs in the DB.) It holds **three priority queues**, at `+0x14`, `+0x2C` and `+0x44`.

Arbitration is three layered mechanisms, and they are worth reproducing exactly:

1. **Reject-if-busy**, but only for `CSP_SPONTANEOUS`. A spontaneous line offered while the character
   is speaking is simply dropped.
2. **Unconditional preempt-and-drop of the *entire* spontaneous queue on every `AddSound`.** Any new
   line of any priority wipes the idle chatter backlog.
3. **Strict-priority pop** off the three queues.

**The in-flight line is never preempted.** Nothing cuts a character off mid-sentence; priority only
decides what happens *next*.

> [!CAUTION]
> **The enum values are the reverse of what the strings suggest.**
> `CSP_MISSION_CRITICAL = 0`, `CSP_NORMAL = 1`, `CSP_SPONTANEOUS = 2` — i.e. **lower number = higher
> priority**. The `.rdata` string order is `SPONTANEOUS, NORMAL, MISSION_CRITICAL`, which tempts exactly
> the opposite reading, and it is a trap. The `priority == 2` reject-if-busy gate in
> `CharacterClass_AddSoundToQueue` settles it: the value that gets dropped when busy is the *least*
> important one, and that value is `2`.

For one-off clips with no registered key, missions use `AT_PLAY_ANIMATION_FILE` with a raw NIF name
(e.g. `"db_P_Point_C_P"` — Picard pointing at a station).

### 8.4 Re-entering a paused parent sequence

A `TGScriptAction` that starts a *nested* sequence must tell the parent when to resume. The idiom:

```python
def PicardWalkOn(pTGAction):
    pSequence = App.TGSequence_Create()
    ...
    pEvent = App.TGObjPtrEvent_Create()
    pEvent.SetDestination(App.g_kTGActionManager)
    pEvent.SetEventType(App.ET_ACTION_COMPLETED)
    pEvent.SetObjPtr(pTGAction)          # <- the parent's action
    pSequence.AddCompletedEvent(pEvent)
    pSequence.Play()
    return 1                             # 1 = keep the calling sequence PAUSED
```
(`Maelstrom/Episode1/E1M1/E1M1.py:1891-1936`)

Returning `1` parks the parent; the completion event un-parks it. This is how E1M1's opening chains
briefing dialogue → viewscreen → Picard's entrance → crew introductions as one continuous scene.

### 8.5 Guest injection

Missions add guests to the already-built bridge set, creating them only if absent:

```python
LoadBridge.Load("SovereignBridge")
Bridge.Characters.CommonAnimations.PutGuestChairIn()

pData = App.CharacterClass_GetObject(pBridgeSet, "Data")
if not (pData):
    pData = Bridge.Characters.Data.CreateCharacter(pBridgeSet)
    Bridge.Characters.Data.ConfigureForSovereign(pData)
    pData.SetLocation("EBGuest")
```
(`Maelstrom/Episode8/E8M1/E8M1.py:197-206`)

`MissionLib.SetupExtra(...)` is the generic version for ad-hoc walk-ons.

### 8.6 Events

| Event | ID | Notes |
|-------|-----|-------|
| `ET_CHARACTER_ANIMATION_DONE` | `0x0080004A` | Handler `CharacterClass::AnimationDoneHandler` @ `0x0066D350`. Always a `TGIntEvent` whose int is the resulting `CS_` state. Payloads seen: `CS_SEATED` (18×), `CS_STANDING` (17×), `CS_HIDDEN` (15×). |
| `ET_CHARACTER_SOUND_DONE` | `0x0080004B` | `CharacterSpeakingQueue::SoundDoneHandler` |
| `ET_CHARACTER_MENU` | `0x0080004C` | `CharacterClass::MenuEventHandler` @ `0x0066D450` |
| `ET_CAMERA_ANIMATION_DONE` | `0x0080004D` | `CameraObjectClass` — the captain, **not** a character |
| `ET_ACTION_COMPLETED` | — | Script-action → parent-sequence resumption (§8.4) |
| `ET_COMMUNICATE` | — | The "Report" button; default handler is `CommonAnimations.NothingToAdd` |

Registered by `FUN_0066D220` onto `DAT_00991BA0`. `SetAnimationDoneEvent` (`0x0066AE90`) allocates a
0x2C-byte event with the **CS\_ flags payload at `+0x28`** — the flags to apply on completion.

Clicking a character runs through the set's pick pipeline (`StartPick`, then a dot-product contest
among the picked objects — with Science and Engineer deliberately de-prioritised by a 0.94 factor
because they flank the captain's view) and triggers a `"Yes, sir?"` line.

---

## 9. Shipped Defects

Real bugs in the original game. A clean-room implementation must decide, per item, whether to
reproduce or fix — reproducing them is defensible where mods may depend on the behaviour.

1. **`"PushButtons"` vs `"PushingButtons"`** — `MissionLib.PushButtons` (`MissionLib.py:5092`) and
   **eight** mission call sites request animation key `"PushButtons"`. All 14 character registrations
   spell it `"PushingButtons"`. **Those calls are silent no-ops.** The correctly-spelled call sites
   (`MissionLib.py:3543`, `E4M4.py:1243`, `E2M2.py:2950`) do work.
2. **`GalaxyBridge.PreloadAnimations` name swaps** — `H_Talk_fin_E_M` / `H_Talk_fin_S_M` are
   cross-registered (`GalaxyBridge.py:278-279`), likewise `T_Talk_fin_*` (`:321-322`); and
   `DB_C_Talk_E_M` / `DB_C_Talk_S_M` **both** register as `"H_Talk_E_M"` (`:286-287`), orphaning the
   XO's talk-to-Science clip entirely.
3. **`MoveFromCToL1` (a D-bridge function) opens `"EB_Door_L1"`** — an E-bridge door name in a
   Galaxy-bridge sequence (`MediumAnimations.py:262`).
4. **`Felix.CreateCharacterNoSounds` is corrupt** — references `pFelix` before assignment
   (`Felix.py:93`), then configures `pBrex` (`:118-119`). Would raise `NameError`. Never called.
5. **`LoadBridge.UnloadCommonAnimations` is asymmetric** — frees four never-loaded names
   (`:586-589`) and leaks about six that *were* loaded.
6. **`SharedAnimations.py` is dead** — imported by nothing. Its content is the commented-out remains
   of a cut `MetaAnimationClass` system, complete with a tombstone: *"# Ding, dong, the metaanimation
   is dead / # Replace these with Sequences"*.
7. **`Korbus.py` size/animation mismatch** — see §7.3.

The 2026-07-14 pass added three more, and unlike items 1–7 these are **binary** bugs, not content bugs
— a clean-room implementation has to make a deliberate call on each:

8. **A zero-length clip stalls a sequence forever.** `TGAnimAction::Play` (§6.2a): if the clip's length
   resolves to `<= 0`, it returns **without playing and without completing**. The action is now
   permanently stuck — it will never fire its completed events — and **any `TGSequence` waiting on it
   stalls forever** (§6.2b: successors are started *by* the predecessor's completion, so a
   never-completing action silently amputates the rest of the graph). The failure presents as a scene
   that just… stops, with no error. Every other early-out in `Play` calls `Completed()`; this one
   doesn't, which reads like an oversight rather than a decision.
9. **`TGSequence::AddAction` with a prerequisite that is not already in the sequence silently *deletes*
   the new action.** Not "ignores" — deletes. Order your `AddAction` calls wrong and the action you
   just constructed is freed under you.
10. **`TGAnimAction::Play` ignores the `+0x1C` "use real time" flag**, stamping game time
    unconditionally — while `TGAction::Play`, `TGTimedAction::Play` and `TGAction::Restart` all honour
    it. Shipped inconsistency. In practice nothing in the bridge content sets the flag, so it never
    bites; but it means an anim action cannot be made to run on wall-clock time, and any spec that
    promises it can is promising something the original never delivered.

---

## 10. Notes for OpenBC

**This system is out of scope for the dedicated server, and that is a positive statement, not merely
an absence.**

- Multiplayer calls only `LoadBridge.CreateCharacterMenus()` (`Multiplayer/MissionShared.py:145-148`)
  and never `CreateAndPopulateBridgeSet()`. There is **no animation opcode** anywhere in the game
  opcode table. Bridge characters and set props are **never replicated**. The developers were explicit:
  `# Can't have guests in Multiplayer ;)` (`BridgeHandlers.py:954`).
- Controller evaluation and `TGActionManager` ticking are, in principle, renderer-independent — the
  same separation that lets our dedicated server run update and collision without a device.
- **But the trap is worth stating in the spec.** NI 3.1 skinning is *software*. If a headless path
  ever instantiated a skinned character, `NiTriShapeSkinController` would happily deform vertex data on
  the CPU every frame, producing buffers nobody ever draws. That is **pure waste, not a crash** — which
  makes it exactly the kind of defect that hides for months. A server should assert it never touches
  the animation manager.

If OpenBC ever *does* implement bridges (for a single-player or client mode), the load-bearing
decisions are: (a) the name→callback dispatch of §4, which is what makes the content data-driven;
(b) the exclusive/non-exclusive split of §5.4; and (c) the completion-event chaining of §6.1, without
which no mission choreography works at all.

**One correction to how (c) is usually stated**, following the 2026-07-14 pass. It is tempting — and
the 2026-07-13 revision of this doc did it — to say that completion notification is *purely* a
`TGAction`-layer invention. That overstates it. The mechanism is **two-tier**:

1. **`TGAnimBlender`** owns the done-*edge*: a `{fn ptr, arg}` pair at `+0x58`/`+0x5C`, fired once by
   `UpdateChannels` when every channel reports done, then nulled (§5.3).
2. **`TGAnimAction`** owns the done-*semantics*: it plants `OnAnimDone` in that slot, and `OnAnimDone`
   resolves the action **by object ID** and dispatches `Completed()`, which fires TGEvents (§6.2a).

The headline claim survives — **NetImmerse 3.1 still provides neither tier** — but a clean-room spec
should reproduce both, and specifically should reproduce **the ID indirection**, because that is what
makes it safe for the animation layer to call back into an action that has already destroyed itself.
Collapse the two tiers into one direct callback and you have built a use-after-free.

---

## 11. Open Items

**Both 2026-07-13 items are CLOSED.** The `CharacterClass` vtable is enumerated (`0x008948AC`, **79
slots / `0x13C` bytes**), and `TGAnimAction::Play` has been read (§6.2a). The "three unresolved flag
bytes" item is also closed (§6.2). What follows is what replaced them.

### 11.1 ~20 addresses exist only as *undefined code*

Ghidra's auto-analysis never created functions at these addresses, because — as §6.2a explains — they
are reachable **only through vtable DATA pointers**, never through a direct `CALL`. There is no edge
for the analyser to follow. And **GhidraMCP 1.4 exposes no `create_function` endpoint**, so they cannot
be promoted or renamed over the wire: they need a **manual `F` in the Ghidra GUI**.

Every one of them is **fully decompiled** in this document or in the agent memos linked below. Only the
DB rename is blocked — this is a tooling gap, not a knowledge gap.

| Address | What it is |
|---------|-----------|
| `0x0066D350` | `CharacterClass::AnimationDoneHandler` |
| `0x0066D450` | `CharacterClass::MenuEventHandler` |
| `0x00672720` | `CharacterSpeakingQueue::SoundDoneHandler` |
| `0x0067A490` | `ZoomCamera` Update / shake integrator |
| `0x006C66D0`, `0x006C6750`, `0x006C67D0`, `0x006C67F0`, `0x006C73D0`, `0x006C5A40` | `TGAnimBlender` / `TGAnimNode` |
| `0x007040A0`, `0x00704120`, `0x00704140`, `0x007042D0`, `0x00704400`, `0x00704410` | `TGAnimAction` |
| `0x00703140` | `TGSoundAction::Play` |
| `0x006FF840` | `TGScriptAction::Play` |
| `0x006FE950`, `0x006FE960` | `TGAction` (unclassified) |

### 11.2 Genuinely unknown

- **`0x00678F00`–`0x0067913F`** — undefined code calling `ZoomCamera` `GetObject` / `ToggleZoom` /
  `UpdateViewFrustum`. Almost certainly the bridge/viewscreen camera controller. **Unclaimed.**
- **The animation-record class** (0x18 bytes, ctor `0x006CA880`) **has no RTTI**, so there is no
  recoverable name for it. It will stay anonymous.
- **`record+0x14` / `+0x15`** — flags read by `Mgr_GetAnimationType` (`0x006C8B20`) that drive
  root-motion translation fix-up. Semantics need the NIF-load side, which this pass did not reach.

### 11.3 Binary fingerprint — unresolved, corpus-wide

> [!WARNING]
> **This doc's frontmatter claims `size: 6394712`. The `stbc.exe` on disk is `6,164,543` bytes** — and
> an agent verified that the on-disk file matches the Ghidra image **byte for byte**. So every address
> in this document is anchored in the 6,164,543-byte image, whatever the header says.
>
> This is **not** a defect local to this doc. **32 docs in the corpus carry `6394712`; zero carry the
> real value.** CLAUDE.md's own prose says "~5.9 MB", which matches 6,164,543 (5.88 MB) and *not*
> 6,394,712 (6.10 MB) — so the prose and the frontmatter have disagreed for a long time without anyone
> noticing.
>
> **It is recorded here, not fixed here.** Changing the value in one doc would make this doc
> inconsistent with 31 others while proving nothing, and changing it in all 32 would mean asserting
> which build was actually analysed — which nobody currently knows. The most likely explanation is that
> `6394712` came from a **differently-patched retail build** at some point in the project's history. The
> discrepancy needs a corpus-wide decision, with evidence, before anyone touches a `size:` field.
>
> **This is the reason this doc stays `partial` rather than going to `verified`.** Its claims are
> closed; its fingerprint is not.

---

## See Also

Agent memos from the 2026-07-14 pass (raw findings, deeper than this doc renders them):

- [`.claude/agent-memory/game-reverse-engineer/bridge-crew-game-layer.md`](../../.claude/agent-memory/game-reverse-engineer/bridge-crew-game-layer.md) — `CharacterClass`, `BridgeObjectClass`, the reaction dispatcher
- [`.claude/agent-memory/game-reverse-engineer/tg-animation-layer.md`](../../.claude/agent-memory/game-reverse-engineer/tg-animation-layer.md) — `TGAnimationManagerClass`, `TGAnimNode`, `TGAnimBlender`
- [`.claude/agent-memory/game-reverse-engineer/tg-action-layer.md`](../../.claude/agent-memory/game-reverse-engineer/tg-action-layer.md) — `TGAction` / `TGTimedAction` / `TGSequence` scheduling
- [`.claude/agent-memory/game-reverse-engineer/bridge-camera-and-speech.md`](../../.claude/agent-memory/game-reverse-engineer/bridge-camera-and-speech.md) — `ZoomCameraObjectClass`, `CharacterSpeakingQueue`

Companion docs:

- [tgset-system.md](tgset-system.md) — the set container (`SetClass` / `BridgeSet` / `WarpSet`),
  `TGSetManager`, `EnterSet` / `ExitSet`. **Note the class-ID correction at the top of that doc.**
- [../engine/event-system-architecture.md](../engine/event-system-architecture.md) — `TGEventManager`
  dispatch, on which all completion events ride.
- [../engine/rtti-class-catalog.md](../engine/rtti-class-catalog.md) — class → RTTI address.
- [../engine/nirtti-factory-catalog.md](../engine/nirtti-factory-catalog.md) — factory/ctor addresses
  for the NI animation classes.
- [../guides/python-152-guide.md](../guides/python-152-guide.md) — the dialect the whole scripting
  layer is written in.
