# NI 3.1 / BC Animation Architecture

## CRITICAL: `engine/` reference material is NOT on disk
`engine/**` is gitignored (`.gitignore:12`), only `engine/readme.md` survives (an archive.org URL).
So `engine/gamebyro-1.2-source/`, `engine/mwse/`, `engine/nif.xml` **cannot be cited directly** —
they existed on whoever ran the 2026-05-28 cross-source pass, not here. Docs that cite them
(`docs/engine/gamebryo-cross-reference.md`) are second-hand.
**Ground animation claims in `docs/engine/rtti-class-catalog.md`, `docs/engine/nirtti-factory-catalog.md`,
and `reference/scripts/` (decompiled Python) instead** — those are first-party stbc.exe evidence.

## Anachronism guard — classes that DO NOT EXIST in BC's NI 3.1
Zero hits across docs/ + reference/decompiled/:
`NiSkinInstance`, `NiSkinData`, `NiSkinPartition`, `NiControllerSequence`, `NiInterpolator`,
`NiTransformInterpolator`, `NiBSplineData`, `NiActorManager`, `NiDefaultAVObjectPalette`.
`NiSequence` appears to hit but is ONLY a substring of `NiSequenceStreamHelper` — there is no NiSequence.
`NiControllerManager` / `NiTransformController` / `NiBlendInterpolator` hits are forward-mapping
notes in gamebryo-cross-reference.md ("what this became later"), NOT presence.

## The NI 3.1 animation class set (all in stbc.exe RTTI, factories in nirtti-factory-catalog.md)
- Controllers: NiTimeController (abstract, 0x00978118, RET-stub factory), NiKeyframeController (0x00975F64),
  NiVisController, NiMorphController, NiMorpherController, NiAlphaController, NiFloatController,
  NiFlipController, NiLookAtController, NiPathController, NiRollController,
  NiLightColorController, NiMaterialColorController, NiParticleSystemController
- Data: NiKeyframeData (0x00975F20), NiFloatData, NiColorData, NiPosData, NiMorphData, NiVisData
- Sequencing (3.1-era): **NiKeyframeManager (0x009760CC)** + **NiSequenceStreamHelper (0x009762F4)**
  — these are the 3.1 answer to later NiControllerSequence/NiControllerManager.
  Gb 1.2 still ships NiKeyframeManager but marks it DEPRECATED.
- Blending: **NiAnimBlender (0x00976058)** — becomes NiBlendInterpolator later
- Events in-animation: **NiTextKeyExtraData (0x00976044)**
- Skinning (3.1 model): **NiSkinController (0x00978E74, abstract RET-stub)**,
  **NiTriShapeSkinController**, NiBezierSkinController, **NiBone (0x00978908, inherits NiNode)**,
  NiVertWeightsExtraData. Skin weights + bone Ptr refs live IN the controller —
  there is NO NiSkinInstance/NiSkinData split in 3.1.

## Totally Games built their OWN layer on top (this is what BC actually uses)
`reference/scripts/App.py` (SWIG bindings) is the definitive API surface:
- **`TGAnimNode(NiNode)`** @0x0095abc0 — animation node, IS-A NiNode.
  `SetRootNode/GetRootNode/FindNode`, `UseAnimation`, `SetExclusiveAnimation`,
  `SetNonExclusiveAnimation`/`StopNonExclusiveAnimation`, `SetExclusiveAnimationUseDefault`,
  `UseAnimationPosition`, `Stop`, `IsAnimate`, `Copy`, **`SetBlendTime`/`GetBlendTime`** (crossfade!)
- **`TGAnimationManagerClass`** — global singleton `App.g_kAnimationManager`.
  `LoadAnimation(path, name)`, `FreeAnimation(name)`, `MapDefaultAnimation`, `UseAnimation`,
  **`BlendAnimation`**, `UseDefault`, `GetAnimationLength`, `IsLoaded`, `ClearAnimations`,
  `PositionUsingAnimation`. Enum: `SAT_NORMAL / SAT_SPECIAL / SAT_MOVES_PELVIS`
  (SAT_MOVES_PELVIS = root motion; pelvis is the humanoid root bone).
- **`TGAnimBlender`** @0x0095abcc, `TGAnimAction(TGTimedAction)`, `TGAnimPosition(TGAction)`
- Lip-sync: `TGPhoneme`, `TGPhonemeAction`, `TGPhonemeSequence`

## Named animations live in .nif, NOT .kf — BC ships ZERO .kf files
`kAM.LoadAnimation("data/animations/DB_Door_L1.nif", "DB_Door_L1")` — a .nif holds the animation;
the 2nd arg is the **string handle** the rest of the game refers to it by.
Node binding is by NAME against the target scene graph (NiKeyframeManager /
NiSequenceStreamHelper model: controller targets are re-bound by node name at attach time).

## Completion notification = TG action system, NOT an NI callback
`TGAction` (base) exposes: `Play`, `Restart`, `Skip`, `Abort`, `Completed`, `IsPlaying`,
**`AddCompletedEvent`** (callback), `IsPartOfSequence`, `GetSequence`, `SetSkippable`.
`TGSequence(TGAction)`: `AddAction(action[, after][, delay])`, `AppendAction(action)`.
So mission scripts CHAIN animations by building a TGSequence of TGAnimAction/TGSoundAction/
TGScriptAction. NI 3.1 itself gives you no completion callback — you poll controller time.
`TGSequenceEvent` @0x009580E4 exists in RTTI.

Canonical idiom (`reference/scripts/Bridge/Characters/CommonAnimations.py`):
```python
kAM = App.g_kAnimationManager
kAM.LoadAnimation("data/animations/db_stand_h_m.nif", "db_stand_h_m")
pSequence = App.TGSequence_Create()
pAnimNode = pCharacter.GetAnimNode()          # TGAnimNode
pAnimAction = App.TGAnimAction_Create(pAnimNode, "WalkCameraToCaptD", 1, 0, 0, 0)
pSequence.AddAction(pAnimAction)
pSequence.AppendAction(App.TGAnimPosition_Create(pAnimNode, "db_stand_h_m"))
```
`TGAnimPosition` = apply an animation's pose WITHOUT playing it (station placement).

## Props (doors, chairs) use the IDENTICAL machinery
`DB_Door_L1.nif`, `EB_chair_H_face_capt`, `doorl1/l2/l3` — same LoadAnimation/FreeAnimation +
TGAnimAction path as characters. Difference is rigid NiKeyframeController on a node vs.
skinned NiSkinController — the *driving* layer is the same.
Tell: chairs ship explicit **`_reverse` variants** (`EB_chair_H_face_capt_reverse`) — strong evidence
there is no negative-rate / reverse playback on the 3.1 keyframe controller; artists baked a second clip.

## Headless implication (dedicated server)
Bridge characters + set props are pure CLIENT presentation — nothing here is replicated
(no animation opcode in the game opcode table). A dedicated server should never load
`data/animations/*.nif`. Controller evaluation (NiTimeController::Update) and TGActionManager
ticking are renderer-independent in principle, but NI 3.1 skinning is CPU/software
(deforms NiTriShapeData in place) so running it headless burns cycles for nothing.
