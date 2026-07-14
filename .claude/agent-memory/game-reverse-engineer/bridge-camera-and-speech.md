# ZoomCameraObjectClass + CharacterSpeakingQueue (2026-07-14 Ghidra pass)

The last two un-RE'd classes of the bridge-presentation subsystem. 28 functions renamed in the
live Ghidra DB. Method: **the SWIG wrappers named the camera for free**; the speech queue was
named by its `RegisterHandlerDebugNames` string.

---

## 1. ZoomCameraObjectClass — the seventh bridge crew member

| Fact | Value | Evidence |
|---|---|---|
| Class ID | **`0x80C0`** (`CT_ZOOM_CAMERA_OBJECT`, string @ `0x00911CC0`) | literal in Cast/GetObject/GetNumClassObjects |
| Vtable | **`0x00894CC0`**, 54 slots (`+0x00 .. +0xD4`) | ends exactly where `DAT_00894D98` (a float) begins |
| sizeof | **`0x164`** | ctor `FUN_00717B70(0x164)`; dtor frees `0x164` |
| Ancestry | **`CameraObjectClass` -> `BaseObjectClass` -> `TGEventHandlerObject` -> `TGTemplatedAttrObject` -> `TGAttrObject` -> `TGObject`** | SWIG ABI-export comment header on every `swig_ZoomCameraObjectClass_*` |
| Real range | **`0x00679C60` – `0x0067ABAF`** (not `0x00679000`) | block boundaries; `0x00678xxx` is a different TU |

### Field map (all confirmed by SWIG accessors)

| Off | Type | Name | Ctor default |
|---|---|---|---|
| `+0x0E8` | `NiCamera*` | the actual NI camera | set by `Create` |
| `+0x12C..134` | vec3 | **default forward** | `(0, -1, 0)` |
| `+0x138..140` | vec3 | **default up** | `(0, 0, 1)` |
| `+0x144` | float | **MinZoom** (frustum scale when zoomed IN) | `0.7` |
| `+0x148` | float | **MaxZoom** (frustum scale when zoomed OUT) | `1.0` |
| `+0x14C` | float | **ZoomTime** (transition duration, s) | `1.0` |
| `+0x150` | float | zoom transition start time | `-1.0` |
| `+0x154` | float | **shake magnitude** | `0.0` |
| `+0x158` | float | **shake duration** | — |
| `+0x15C` | float | shake elapsed | `0.0` |
| `+0x160` | bool | **bIsZoomed** | `0` |
| `+0x161` | bool | zoom-dirty / transition-active | `0` |

> The `(0,-1,0)` / `(0,0,1)` defaults are **byte-identical** to the basis `BridgeHandlers.RotateHead`
> builds in Python (`vFwd.SetXYZ(0,-1,0)`, `vUp.SetXYZ(0,0,1)`). Independent confirmation of the map.

### What the "Zoom" actually is

**A frustum scale, not a camera move.** `UpdateViewFrustum` (`0x0067A800`) picks
`bIsZoomed ? MinZoom : MaxZoom` and multiplies the four frustum edge constants
(`_DAT_0088DB30`, `_DAT_008887A8`, `_DAT_00894DA0`, `_DAT_00894D9C`) into `NiCamera+0x144..+0x150`,
then writes near = `max(min(DAT_00894D98/DAT_00978568, ...), DAT_00978564)` and far = `600.0`
(`0x44160000`). Default `0.7` = a ~30% narrower FOV. The camera node never translates.

`ToggleZoom(t)` (`0x0067A7B0`) flips `bIsZoomed`, sets dirty, and **rewinds** the start time so a
mid-transition reverse resumes from the current interpolation point:
`rem = max(0, (ZoomTime + start) - t); start = t - rem`. Nice touch, and the only place ZoomTime is
read in C++.

### Vtable `0x00894CC0` (54 slots)

| Slot | Addr | Name |
|---|---|---|
| `+0x00` | `0x00679F80` | `ZoomCameraObjectClass_ScalarDeletingDtor` |
| `+0x04` | `0x00679ED0` | GetClassID (undefined in Ghidra) |
| `+0x08` | `0x00679EE0` | IsA(classID) (undefined) |
| `+0x0C` | `0x006F1650` | inherited (TGObject) |
| `+0x10` | `0x0067A950` | `ZoomCameraObjectClass_WriteState` |
| `+0x14` | `0x0067AA40` | `ZoomCameraObjectClass_ReadState` |
| `+0x18` | `0x0042D0D0` | inherited (CameraObjectClass: validate refs) |
| `+0x1C` | `0x0042D190` | inherited (CameraObjectClass: remap refs) |
| `+0x20` | `0x006F15C0` | inherited |
| `+0x24/28/2C` | `0x00679F40/F50/F60` | RTTI/name trio (undefined) |
| `+0x30..+0x48` | `0x006F2750/2790/3400/3500/26E0/2710/2730` | inherited (TGObject defaults) |
| `+0x4C` | `0x00679F70` | (undefined) |
| `+0x50` | `0x006D9240` | inherited (TGEventHandlerObject) |
| `+0x54` | **`0x0067A490`** | **override — almost certainly `Update(dt)`; UNDEFINED IN GHIDRA** |
| `+0x58..+0xB4` | `0x0042xxxx` / `0x0043xxxx` / `0x0041xxxx` | inherited from CameraObjectClass / BaseObjectClass |
| `+0xB8/+0xBC` | `0x00679CA0/0x00679CD0` | overrides (undefined) |
| `+0xC0..+0xD4` | `0x00430B70/00430D10/0042AE50/0042C330/0042B420/0042B520` | inherited |

### Renames applied

| Address | New name | Evidence | Conf |
|---|---|---|---|
| `0x00679D30` | `ZoomCameraObjectClass_GetNumClassObjects` | `swig_..._GetNumClassObjects` @ `0x005FD9EF` direct-calls | HIGH |
| `0x00679DC0` | `ZoomCameraObjectClass_GetObject` | `swig_..._GetObject` @ `0x005FD95B` | HIGH |
| `0x00679E20` | `ZoomCameraObjectClass_Cast` | `swig_..._Cast` @ `0x005FD37F` | HIGH |
| `0x00679E50` | `ZoomCameraObjectClass_Ctor` | `swig_new_ZoomCameraObjectClass` @ `0x005FD22E` | HIGH |
| `0x00679F80` | `ZoomCameraObjectClass_ScalarDeletingDtor` | vtable slot 0, frees `0x164` | HIGH |
| `0x00679FC0` | `ZoomCameraObjectClass_Create` | `swig_..._Create` @ `0x005FD2F0` | HIGH |
| `0x0067A7B0` | `ZoomCameraObjectClass_ToggleZoom` | `swig_..._ToggleZoom` @ `0x005FD5CD` | HIGH |
| `0x0067A800` | `ZoomCameraObjectClass_UpdateViewFrustum` | `swig_..._UpdateViewFrustum` @ `0x005FD1BE` | HIGH |
| `0x0067A8D0` | `ZoomCameraObjectClass_SetShake` | `swig_..._SetShake` @ `0x005FD7D8` | HIGH |
| `0x0067A930` | `ZoomCameraObjectClass_LookForward` | `swig_..._LookForward` @ `0x005FD8BE` | HIGH |
| `0x0067A950` | `ZoomCameraObjectClass_WriteState` | vtable +0x10, writes 13 floats + 2 bytes | HIGH |
| `0x0067AA40` | `ZoomCameraObjectClass_ReadState` | vtable +0x14, mirror of the above | HIGH |

Full SWIG surface (18 wrappers): `Create Cast GetObject GetNumClassObjects new/delete
UpdateViewFrustum GetMinZoom SetMinZoom GetMaxZoom SetMaxZoom GetZoomTime SetZoomTime IsZoomed
ToggleZoom GetShake SetShake LookForward`. There is **no** `SetZoomed` and **no** `GetShakeDuration`.

### Camera shake

`SetShake(float fMagnitude, float fDuration)` — **magnitude first**. Confirmed at the call site:
`BridgeObjectClass_OnHullDamageEvent` (`0x006648A0`) passes `(0x40800000, 0x40000000)` = `(4.0, 2.0)`
when hull% <= `_DAT_00889190`, and `(0x40000000, 0x3F800000)` = `(2.0, 1.0)` above it. So heavy hull
damage = twice the amplitude for twice as long.

`SetShake(0, *)` or `duration <= 0` **cancels** the shake and zeroes `NiCamera_node+0x54/58/5C`.
The per-frame integrator that decays `+0x15C` and drives the node offset lives in the vtable `+0x54`
override at `0x0067A490` — which contains a `SetShake` call at `0x0067A650` (self-cancel on expiry).
**Ghidra has not created a function there**, so it could not be decompiled or renamed.

### `LookForward` = a timed view sweep, not a snap

`0x0067A930` -> `FUN_0042BCB0(this, this+0x12C /*fwd*/, this+0x138 /*up*/, 1.0f)` ->
`FUN_0042B540(NiCam+0x120, NiCam+0x12C, fwd, up, NiCam+0x30, 0, 1.0f)`. The `1.0f` is the sweep
rate/duration — matching `MissionLib.LookForward(pAction, bWaitForSweep=0)`, whose docstring says
"the sweep continues on its own".

---

## 2. CharacterSpeakingQueue — the dialogue arbiter

| Fact | Value | Evidence |
|---|---|---|
| Vtable | **`0x0088B1B8`**, ~21 slots (`+0x00 .. +0x50`) | |
| sizeof | **`0x60`** | ctor inits `+0x00 .. +0x5C` |
| Allocation | **heap**, pointer stored at `CharacterClass+0x8C` | `CharacterClass_AddSoundToQueue` null-checks `+0x8C` |
| Ancestry | shares every inherited slot with ZoomCamera up to `+0x50` -> derives from **`TGEventHandlerObject`** (or `TGTemplatedAttrObject`) | vtable slot-for-slot identity at `+0x0C/+0x20/+0x30..+0x48/+0x50` |
| Code range | **`0x00441A90`–`0x00441BFF`** (ctor/dtor/RTTI trio) + **`0x00672180`–`0x00672F9F`** (methods) — **split across two TUs** | |

### Layout — THREE priority queues

```
+0x00  vtable (0x0088B1B8)
+0x04..+0x10  TGEventHandlerObject base
+0x14  TGList queue[0]  { count, head, tail, freelist, ?, growBy=2 }   <- priority 0
+0x2C  TGList queue[1]  { ... }                                        <- priority 1
+0x44  TGList queue[2]  { ... }                                        <- priority >= 2
+0x5C  TGAction*  currently-playing line (0 = idle)
```
Queue node = 12 bytes `{ TGAction* pAction, int iPriority, ? }` (`NiAlloc(0xC)`).

### CSP_ -> queue mapping (DERIVED, and it inverts the naive enum order)

`CSP_MISSION_CRITICAL = 0`, `CSP_NORMAL = 1`, `CSP_SPONTANEOUS = 2`.

The .rdata string order is `CSP_SPONTANEOUS`, `CSP_NORMAL`, `CSP_MISSION_CRITICAL` (`0x0090F278`),
which *tempts* you to read SPONTANEOUS = 0. **That is wrong.** `CharacterClass_AddSoundToQueue`
(`0x0066CB90`-ish) special-cases `priority == 2` with a reject-if-busy gate — and only spontaneous
chatter would be dropped when someone is already talking. Priority 0 goes into the queue that
`PopNextSound` serves FIRST and that is never auto-flushed.

### Arbitration — it is all three mechanisms, layered

1. **Reject-if-busy** (in `CharacterClass::AddSoundToQueue`, C++): if `priority == 2` and
   (`IsReadyToSpeak()` or `IsSpeaking()`), the action gets `vtable[+0x50]` called on it and is
   **discarded** — never enqueued. Spontaneous lines only play into total silence.
2. **Preempt-and-drop** (in `CharacterSpeakingQueue::AddSound`, `0x00672530`): the loop at the TOP of
   `AddSound` **unconditionally drains queue[2]**, calling `Stop` (`vtable+0x48`) on every pending
   spontaneous action, *before* inserting the new node — regardless of the new node's priority.
3. **Strict-priority pop** (`PopNextSound`, `0x00672270`): queue[0] -> queue[1] -> queue[2].
4. **No preemption of the line in flight.** `+0x5C` is never interrupted by a higher-priority arrival.
   A MISSION_CRITICAL line waits for the NORMAL line already speaking to finish.

### `ET_CHARACTER_SOUND_DONE` (`0x0080004B`)

- Registered by `CharacterSpeakingQueue_RegisterEventHandlers` (`0x00672700`):
  `FUN_006D92B0(&DAT_00991E48, &DAT_0080004B, "CharacterSpeakingQueue::SoundDoneHandler")`.
- Debug name registered by `CharacterSpeakingQueue_RegisterHandlerDebugNames` (`0x006726E0`):
  `FUN_006DA130(&LAB_00672720, "CharacterSpeakingQueue::SoundDoneHandler")`.
- **The handler body is at `0x00672720` and Ghidra has NOT defined a function there.** It calls
  `StartNextSound` at `0x00672732`. It must also zero `+0x5C` (otherwise `StartNextSound` bails
  immediately) — unverified, 32 bytes of undisassembled prologue.
- The event is *manufactured* by the queue itself: `StartNextSound` calls
  `CreateSoundDoneEvent` (`0x00672210`, allocates a `0x28`-byte TGEvent with type `0x0080004B`
  addressed back at this queue) and attaches it via `TGAction_AddCompletedEvent`.

### Renames applied

| Address | New name | Evidence | Conf |
|---|---|---|---|
| `0x00441A90` | `CharacterSpeakingQueue_Ctor` | stores vtable `0x0088B1B8`, inits 3 TGLists | HIGH |
| `0x00441B80` | `CharacterSpeakingQueue_ScalarDeletingDtor` | vtable slot 0 | HIGH |
| `0x00441BB0` | `CharacterSpeakingQueue_Dtor` | restores vtable, drains 3 lists | HIGH |
| `0x00672210` | `CharacterSpeakingQueue_CreateSoundDoneEvent` | builds TGEvent type `0x0080004B` | HIGH |
| `0x00672270` | `CharacterSpeakingQueue_PopNextSound` | strict-priority pop | HIGH |
| `0x00672330` | `CharacterSpeakingQueue_IsReadyToSpeak` | `CharacterClass_IsReadyToSpeak` is a bare forwarder | HIGH |
| `0x00672360` | `CharacterSpeakingQueue_StartNextSound` | pops, attaches sound-done event, `action->Start()` | HIGH |
| `0x006723B0` | `CharacterSpeakingQueue_AbortCurrentAndStartNext` | literal behaviour; **UNREFERENCED** | MED |
| `0x006723E0` | `CharacterSpeakingQueue_ClearQueues` | called by dtor + `CharacterClass_ClearAnimations` | HIGH |
| `0x00672510` | `CharacterSpeakingQueue_IsSpeaking` | `CharacterClass_IsSpeaking` forwards to it | HIGH |
| `0x00672530` | `CharacterSpeakingQueue_AddSound` | `CharacterClass_AddSoundToQueue` @ `0x0066CBDE` | HIGH |
| `0x006726E0` | `CharacterSpeakingQueue_RegisterHandlerDebugNames` | debug string | HIGH |
| `0x00672700` | `CharacterSpeakingQueue_RegisterEventHandlers` | binds `0x0080004B` | HIGH |
| `0x00672970` | `CharacterSpeakingQueue_ValidateActionRefs` | vtable +0x18, walks all 3 lists + `+0x5C` through `FUN_006F0EE0` | MED |
| `0x00672A10` | `CharacterSpeakingQueue_RemapActionRefs` | vtable +0x1C, same walk but writes back | MED |
| `0x00672F40` | `CharacterSpeakingQueue_AllocQueueNode` | only called from `AddSound` (3 sites) | HIGH |

### Per-line-type volume is a CLASS STATIC, not per-character

`swig_CharacterClass_SetVolumeForLineType` (`0x005FEAC0`) writes `*(float*)(&DAT_0095716C + type*4)`
with **no `this`** — a 3-float global array indexed by CSP_. `MissionLib.SetSpeakingVolume(None,
CSP_SPONTANEOUS, 0)` mutes ALL characters' spontaneous chatter globally during cutscenes.
**No bounds check** — a bad `iType` from Python writes out of bounds. Shipped defect (unreachable
from stock scripts).

---

## 3. CONTRADICTIONS with docs/gameplay/bridge-character-system.md

1. **§8.3 (line 818) is WRONG.** "Speech priority (`CSP_SPONTANEOUS` / `CSP_NORMAL` /
   `CSP_MISSION_CRITICAL`) arbitrates **when two characters want to talk at once**."
   There is **one CharacterSpeakingQueue per character** (`CharacterClass+0x8C`). It arbitrates lines
   *within a single character*. There is **no cross-character speech arbiter anywhere in the corpus**.
   Two characters absolutely can talk over each other; nothing in C++ stops them. The only global
   state is the 3-float volume array.
2. **§7.2 note is CONFIRMED and can drop its hedge** — "maincamera" really is a
   `ZoomCameraObjectClass` (class ID `0x80C0`), and mouse-look really does rotate it.
3. **Line 226 `+0x8C  CharacterSpeakingQueue* (inferred)` — now CONFIRMED**, not inferred.
4. **§8.3 "The C++ action ... lip-flaps"** — the lip-flap/TGL-sound work is in `CharacterAction`
   (`AT_SAY_LINE`), *not* in the queue. The queue only owns ordering + the `Start`/`Stop` calls.
5. **Camera shake severity ladder (line 545)** is right but the *numbers* were never given:
   `(4.0, 2.0)` heavy / `(2.0, 1.0)` light, magnitude then duration.

---

## 4. Answers to the standing questions

- **(a)** `ZoomCameraObjectClass` **is** a subclass of `CameraObjectClass` (SWIG ancestor chain).
  ID `0x80C0`, vtable `0x00894CC0`, sizeof `0x164`, ctor `0x00679E50`. The "Zoom" is a **view-frustum
  scale** (`MinZoom` 0.7 / `MaxZoom` 1.0) applied to the owned `NiCamera` at `+0xE8` — no node motion.
- **(b)** `ET_CAMERA_ANIMATION_DONE` (`0x0080004D`) is handled by **`CameraObjectClass::AnimationDoneHandler`**
  — thunk `LAB_0042C3C0`, registered into handler table `DAT_0097F010` by `FUN_0042C3A0` (string
  `0x008D96CC`). **`ZoomCameraObjectClass` does not override it.** And **NO** — it applies nothing
  analogous to `CharacterClass`'s `CS_` flags; the camera class has no state-flag word at all, only
  `bIsZoomed`/dirty/shake. Note also that the event is **script-authored**: `CommonAnimations.py`
  attaches it as a `TGSequence` completed-event (`pSequence.AddCompletedEvent`), the engine does not
  emit it spontaneously.
- **(c)** Mouse-look is **100% Python**, in `BridgeHandlers.RotateHead` (`BridgeHandlers.py:426`),
  reached from `BridgeHandlers.HandleMouse`. It reads `g_kInputManager.GetMouseDeltaX/Y`, scales by
  `0.005 rad/px`, clamps pitch to **[0.7, 2.15] rad** (yaw unrestricted — the source comment reads
  "Player can do the exorcist thing anytime they want"), and rebuilds a `TGMatrix3` which it pushes
  via `SetWorldRotation`. Gated on `not STTopLevelMenu_GetOpenMenu()` and
  `not g_kVarManager.GetFloatVariable("global","fLockMouse")`. **Nothing in my C++ range participates.**
- **(d)** `SetShake(float fMagnitude, float fDuration)`. `(4.0, 2.0)` below the hull threshold
  `_DAT_00889190`, `(2.0, 1.0)` above. Zero/negative cancels and resets the node.
- **(e)** Arbitration = **all three at once**: reject-if-busy for SPONTANEOUS (C++ `CharacterClass`
  gate), preempt-and-drop of the whole SPONTANEOUS queue on every `AddSound`, and strict-priority pop
  across three separate queues. The in-flight line is never preempted. `SoundDoneHandler` = the
  undefined thunk at **`0x00672720`**, registered for event `0x0080004B`; it calls
  `StartNextSound` (`0x00672360`).

---

## 5. Deliberately unresolved (Ghidra has no function at these addresses)

Ghidra's auto-analysis left several byte-ranges disassembled but **not wrapped in a function**, so
`decompile_function_by_address` / `disassemble_function` / `rename_function_by_address` all fail.
GhidraMCP 1.4 has no create-function tool. These need a manual `F` in the Ghidra UI:

| Address | What it is | Why it matters |
|---|---|---|
| **`0x0067A490`** | `ZoomCameraObjectClass` vtable `+0x54` override — the per-frame `Update` | the shake integrator; calls `SetShake` at `0x0067A650` to self-cancel |
| **`0x00672720`** | `CharacterSpeakingQueue::SoundDoneHandler` (the real one) | must be where `+0x5C` gets zeroed |
| `0x00672740` | `CharacterSpeakingQueue` vtable `+0x10` — WriteState | save/load of the 3 queues |
| `0x00672850` | `CharacterSpeakingQueue` vtable `+0x14` — ReadState | calls `AddSound` 3x to rebuild the queues |
| `0x00679ED0/EE0/F40/F50/F60/F70`, `0x00679CA0/CD0` | ZoomCamera RTTI + small vtable overrides | cosmetic |
| `0x00441AF0/B00/B40/B50/B60/B70` | CharacterSpeakingQueue RTTI trio | cosmetic |
| `0x0042C3C0` | `CameraObjectClass::AnimationDoneHandler` thunk | answers "what does anim-done DO" definitively |
| `0x00678F00`–`0x0067913F` | undefined; calls `ZoomCameraObjectClass_GetObject`/`ToggleZoom`/`UpdateViewFrustum` | probably the viewscreen/bridge camera controller. **Not claimed by anyone — worth a follow-up.** |

Also NOT renamed: `0x00672180` (scalar deleting dtor for a **different**, `0x30`-byte class in the
same TU — base dtor is `thunk_FUN_006D5D70`, not `CharacterSpeakingQueue`'s). Do not attribute it.

## 6. Reusable techniques (both worked, both worth repeating)

- **SWIG names classes for free.** `get_xrefs_to` on any suspect C++ function surfaces
  `swig_<Class>_<Method>` callers *and* the SWIG decompile carries an
  `ancestors: A -> B -> C` comment header that hands you the whole inheritance chain.
- **`RegisterHandlerDebugNames` is the pattern for classes with NO SWIG surface.** Grep
  `list_strings` for `ClassName::`. `FUN_006DA130(&LAB_x, "Class::Handler")` names the thunk;
  `FUN_006D92B0(&table, &DAT_<eventid>, "Class::Handler")` gives you the event ID *and* the table.
- **Walking a vtable:** Ghidra has not defined these as data. `get_xrefs_from` on each 4-byte slot,
  and **the vtable ends at the first slot with no outgoing xref** (that's where the .rdata float
  pool starts).
