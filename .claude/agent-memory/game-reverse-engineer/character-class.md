---
name: character-class
description: CharacterClass (bridge crew) RE — class ID is 0x8016 NOT 0x8009 (0x8009=Torpedo); vtable 0x008948AC, sizeof 0x1B4, animation name->Python-module map, CS_/CAT_ enums
metadata:
  type: reference
---

# CharacterClass (bridge crew object) — 2026-07-13

> **2026-07-14 UPDATE:** the whole cluster is now RENAMED in the live Ghidra DB (91 functions) and
> the vtable is fully enumerated. See [[bridge-crew-game-layer]] — it supersedes this file where they
> differ, and adds three struct fields this file is missing: **+0x68 head-NIF path**, **+0xB0
> lip-sync/facial-morph controller (0x4C bytes)**, and **+0x98 = head-look BLEND RATE** (decays each
> frame, floored at 0.15f — not a static 0.5).

## THE BIG CORRECTION: class ID is 0x8016, not 0x8009
`docs/gameplay/tgset-system.md` claims **0x8009 = Character**. That is **FALSE**.

- `swig_CharacterClass_Cast` (0x005FE4B0) -> `FUN_00666EB0` -> `IsA(0x8016)`  → **CharacterClass = 0x8016**
- `swig_Torpedo_Cast`        (0x00611610) -> `FUN_00578110` -> `IsA(0x8009)`  → **0x8009 = Torpedo**
- `CharacterClass_GetObject`/`GetNumClassObjects` both query class **0x8016**.
- Debug string at 02_utopia_app.c:10560 ("Character's name is %s…") sits behind `IsA(0x8016)`.

So `SetClass::EnterSet` posting event 0x0080005C on `IsA(0x8009)` is about **torpedoes entering a
set** (0x0080005C is the RadarScope object-update event), **not** bridge characters. Any doc built
on "0x8009 = Character" needs re-checking.

Related IDs: 0x8018 = CharacterAction, 0x8019 = BridgeObjectClass, 0x80D2 = BridgeSet.
Full 150-entry class-ID table recoverable by mining every `swig_<Class>_Cast` wrapper -> impl ->
`(**(code**)(*obj + 8))(<ID>)`. `vtable+0x08 = IsA(classID)` for the whole game-object hierarchy.

## Identity
- Inheritance: `CharacterClass -> ObjectClass -> BaseObjectClass -> TGEventHandlerObject ->
  TGTemplatedAttrObject -> TGAttrObject -> TGObject` (from SWIG `ancestors:` pre-comments)
- **vtable = 0x008948AC** (stored by ctor 0x00666F10 and dtor 0x00667420)
- **sizeof = 0x1B4** (Create does `NiAlloc(0x1B4)`; deleting dtor 0x006673F0 does `NiFree(0x1B4)`)
- ctor `0x00666F10`, dtor `0x00667420`, scalar-deleting dtor `0x006673F0`
- static factory `CharacterClass::Create` = **0x00667D10** (bodyNIF, headNIF[, int])
- init/NIF load `0x00667ED0` -> `FUN_006C3F20`(body NIF), `FUN_006C3F00`(head NIF),
  `FUN_00667D60`(attach head to body). Body NIF path strdup'd to **+0x6C**.
- Event-handler table (TGEventHandlerObject static map) = **DAT_00991BA0**

## Struct layout (all cross-validated: SWIG accessor offset == ctor default write)
| Off | Field | Evidence |
|-----|-------|----------|
| +0x18 | NiAVObject* model root (inherited) | SetFlags calls `(*+0x18)->vt+0x50(bool)` = SetAppCulled |
| +0x6C | body NIF path (char*) | 0x00667ED0 strdup |
| +0x74 | YesSir string | GetYesSir |
| +0x78 | Size (SMALL/MEDIUM/LARGE) | Get/SetSize; ctor=0 |
| +0x7C | Gender | Get/SetGender; ctor=1 |
| +0x80 | **Flags (CS_ bitfield, uint)** | IsStateSet=`flags & mask`; ctor=0 |
| +0x84 | AudioMode (CAM_) | Get/SetAudioMode; ctor=2 |
| +0x88 | CharacterName | GetCharacterName; ctor=0 |
| +0x8C | CharacterSpeakingQueue* (0x60 B, vtable 0x0088B1B8) | ctor allocs when param_1==0 (INFERRED) |
| +0x90 | **animation name->module map** (0x18 B helper) | ctor `NiAlloc(0x18)`+`FUN_0045F640` |
| +0x98 | float 0.5 | ctor |
| +0x9C | Location name | GetLocation |
| +0xA0 | TurnTowardsLocation | GetTurnTowardsLocation |
| +0xB8 | BlinkChance (float) | Get/SetBlinkChance; ctor=0x3DCCCCCD (0.1f) |
| +0xC4 | IsAnExtra (byte) | Set/IsAnExtra; ctor=0 |
| +0xC8 | random-anim timer | ctor = -(float)rand(30) |
| +0xCC | IsActive (byte) | IsActive; ctor=0 |
| +0xD4 | StatusBox | GetStatusBox; ctor=0 |
| +0xD8..+0xE4 | TGL hash map (37 buckets, NiAlloc 0x94) | ctor |
| +0x13C | RandomAnimationEnabled (byte) | ctor=1 (ON by default) |
| +0x140 | RandomAnimationChance (float) | Get/SetRandomAnimationChance |
| +0x148 | Database (TGL) | Get/SetDatabase |
| +0x14C | Menu | Get/SetMenu |
| +0x150/154/158 | LookAtAdj vec3 | SetLookAtAdj; ctor = DAT_009A2878..2880 |
| +0x15C | **current animation record*** | dtor stops it; IsAnimating reads it |
| +0x160 | anim queue count | IsGoingToAnimate = (count != 0) |
| +0x164 | anim queue head | list node {+0 rec, +4 next, +8 prev} |
| +0x168 | anim queue tail | SetCurrentAnimation append |
| +0x16C / +0x170 / +0x174 | pooled-node freelist / chunk list / chunk size(=2) | ctor |
| +0x178 | BlinkStages | SetBlinkStages; ctor=-1 |
| +0x17C | AnimatedSpeaking (byte) | Set/UsesAnimatedSpeaking; ctor=0 |
| +0x1A8 | PhonemeGroup | UsePhonemeGroup |
| +0x1AC | LastTalkTime (float) | GetLastTalkTime; ctor=0 |
| +0x1B0 | byte, ctor=1 | ctor |

## Animation record (0x10 bytes, built by SetCurrentAnimation 0x0066AEF0)
- +0x00 TGAnimation **object ID** (resolved via `FUN_006F0EE0` = GetObjectFromID)
- +0x04 CS_ flags to APPLY WHILE PLAYING (e.g. 8 = CS_UI_DISABLED)
- +0x08 **CAT_ animation type** (see enum)
- +0x0C strdup'd name

Anim object vtable: **+0x4C = Stop** (used by dtor), **+0x50 = Play/Activate**.

## Animation name resolution (the Python bridge)
`AddAnimation(name, "Bridge.Characters.CommonAnimations.Standing")` inserts into the +0x90
sorted string->string map (`FUN_0045F670`, binary-search lookup `FUN_0045F810`).
`PlayAnimation(name, …)` (impl **0x0066BE00**):
1. `FUN_0045F810(name)` -> the dotted Python path
2. `FUN_0066B290(path)` — **splits at the LAST '.'**, then
   `TG_CallPythonFunction(module, func, …, self)` where `self` comes from **vtable+0x20**
   (GetPyObject); SWIG-unwraps the returned TGAnimation via `FUN_006F8F70`.
3. `SetAnimationDoneEvent(anim, doneFlags)` + `SetCurrentAnimation(anim, CAT, playFlags, NULL)`

PlayAnimation's 2nd Python arg (int) selects the mode:
- `> 0` -> doneFlags=0,     CAT=1 (INTERRUPTABLE),     playFlags=0
- `== 0` -> doneFlags=0x800 (CS_UI_ENABLED), CAT=2 (NON_INTERRUPTABLE), playFlags=8 (CS_UI_DISABLED)
- `< 0` -> no done event,   CAT=2,                     playFlags=0

`PlayAnimationFile` (0x0066BEB0) skips the name map and builds the animation from a file directly.

## CS_ state flags (+0x80) — bit values PROVEN from Is* wrappers
1=CS_STANDING, 2=CS_GLANCING, 4=CS_TURNED, 8=CS_UI_DISABLED, 0x20=CS_INITIATIVE (each wrapper
passes the literal to IsStateSet 0x0066C0C0). 0x10=CS_HIDDEN and 0x100=CS_VISIBLE proven from
SetFlags/ClearFlags (0x0066C0E0 / 0x0066C160), which do NOT store those bits — they call
`model->SetAppCulled()` directly (SetFlags(0x10)=cull on, SetFlags(0x100)=cull off, ClearFlags
inverted). Remaining, by App.py declaration order (INFERRED, but 0x800 corroborated by
PlayAnimation): CS_IDLE=0, 0x40=CS_MIDDLE, 0x80=CS_SEATED, 0x200=CS_CLEAR_GLANCE,
0x400=CS_CLEAR_TURNED, 0x800=CS_UI_ENABLED, 0x1000=CS_STOP_INITIATIVE.

## CAT_ animation types (rec+0x08)
0=CAT_BREATHE, 1=CAT_INTERRUPTABLE, 2=CAT_NON_INTERRUPTABLE, 3=CAT_TURN, 4=CAT_TURN_BACK,
5=CAT_GLANCE, 6=CAT_GLANCE_BACK. `IsAnimatingInterruptable` (0x0066A5D0) accepts {0,1,5,6};
`IsAnimatingNonInterruptable` (0x0066A630) tests ==2. Confirms the App.py declaration order.

## Events
- **0x0080004A = ET_CHARACTER_ANIMATION_DONE** — handler `CharacterClass::AnimationDoneHandler`
  @ 0x0066D350, registered on DAT_00991BA0 by 0x0066D220. Posted by `SetAnimationDoneEvent`
  (0x0066AE90), which allocs a 0x2C-byte event, sets type at +0x10 and a **flags payload at +0x28**
  (the CS_ flags to apply on completion). This is what mission scripts chain animations on.
- 0x0080004B = ET_CHARACTER_SOUND_DONE — `CharacterSpeakingQueue::SoundDoneHandler` (DAT_00991E48)
- 0x0080004C = ET_CHARACTER_MENU — `CharacterClass::MenuEventHandler` @ 0x0066D450
  (also consumed by ViewScreenObject)
- 0x0080004D = ET_CAMERA_ANIMATION_DONE (CameraObjectClass, not Character)

## Creation / set attachment
Python-driven, not C++: `Bridge/Characters/<Name>.py` does
`App.CharacterClass_Create(bodyNIF, headNIF)` -> `pSet.AddObjectToSet(pChar, "Picard")`.
`LoadBridge.Load()` -> `<Bridge>.ConfigureCharacters(pBridgeSet)` -> looks crew up by *station*
name: `pBridgeSet.GetObject("Tactical"|"Helm"|"XO"|"Science"|"Engineer")`, then registers each
character's animation table via AddAnimation(). So the station binding is the **set object name**,
not a Character field.
