# TG Action Layer — sequencing/completion engine (RE'd 2026-07-14)

The layer chairs, doors, crew walk-ons and cutscenes are built from. Closes **Open Item #2** of
`docs/gameplay/bridge-character-system.md` (TGAnimAction::Play body).

## THE METHOD THAT UNBLOCKED IT (reusable!)

The "address gap 0x007040A0->0x00704420 missing from all 19 decompiled files" is **not a dump
artifact — Ghidra has NO FUNCTION at those addresses.** Auto-analysis never created them because
they are reachable *only* through vtable DATA pointers, never via a direct CALL. `decompile_function_by_address`
returns `No function found`. GhidraMCP 1.4 has **no create_function endpoint**, so the MCP bridge
cannot fix this.

**Workaround that works:** disassemble the raw bytes from the PE yourself.
- `stbc.exe` lives at `/Users/mward/Downloads/Bridge Commander/stbc.exe` (also `~/Documents/stbc_disc/Setup/`).
- For **every** section, `file_offset = VA - 0x400000` (.text VA 0x401000/raw 0x1000; .rdata 0x888000/0x488000;
  .data 0x8bb000/0x4bb000 — the delta is uniform).
- pip capstone into a venv (PEP 668 blocks a bare `pip install`), `Cs(CS_ARCH_X86, CS_MODE_32)`.
- Read vtables straight out of .rdata with struct.unpack. This is how the whole layer got read.

**Other undefined-byte functions found by the same trick** (still `FUN_*`-less in Ghidra — cannot be
renamed via MCP): 0x007040A0, 0x00704120, 0x00704140, 0x007042D0, 0x00704400, 0x00704410 (all of
TGAnimAction's overrides), 0x00703140 (TGSoundAction::Play), 0x006FF840 (TGScriptAction::Play),
0x006FE950, 0x006FE960. **If you need these in the DB, create the functions in the Ghidra GUI first.**

## Class hierarchy (settled via SWIG `ancestors:` metadata comments)

```
TGObject
 +- TGAction            vtable 0x008966B8  ctor 0x006FE5A0
     +- TGTimedAction   vtable 0x008967E0  ctor 0x00702220   <-- NOT in the doc; new class
     |   +- TGAnimAction    vtable 0x00896474  sizeof 0x38
     +- TGAnimPosition  vtable 0x008964D4  sizeof 0x2C
     +- TGSequence      vtable 0x00896718  sizeof 0x34   <-- TGSequence IS-A TGAction => nests!
     +- TGSoundAction   vtable 0x00896534  sizeof 0x44
     +- TGScriptAction  vtable 0x0088863C  sizeof 0x2C
     (also present per strings: TGMovieAction, TGCreditAction, TGConditionAction)
```
`TGAnimAction` is the ONLY member reached through `TGTimedAction`. The doc implies a flat
TGAction hierarchy — correct for everything except TGAnimAction.

**Universal TG class-name oracle:** vtable **slot 9 (+0x24) = GetClassName()**, and it returns a
literal string. `get_xrefs_from(<slot9 addr>)` names any TG class instantly. That is how
TGTimedAction was identified (0x004DD1C0 -> "TGTimedAction").

## The vtable shape — doc's central claim CONFIRMED

| slot | TGAction | TGTimedAction | TGAnimAction | TGAnimPosition | TGSoundAction | TGScriptAction | TGSequence |
|---|---|---|---|---|---|---|---|
| +0x40 **Play** | 6FE800 | 7022F0 | **704140** | 704870 | 703140 | 6FF840 | 7008E0 |
| +0x44 **Restart(float)** | 6FE830 | 7023E0 | 7042D0 | *inh* | 703270 | *inh* | *inh* |
| +0x48 **Skip** | 6FE8A0 | 702500 | 704410 | *inh* | 703440 | *inh* | 700B40 |
| +0x4C **Abort** | 6FE860 | *inh* | *inh* | *inh* | *inh* | *inh* | *inh* |
| +0x50 **Completed** | 6FE7C0 | 7024C0 | 704400 | *inh* | 7033B0 | *inh* | 700A70 |
| +0x58 SetSequence | 6FE950 | *inh* | *inh* | *inh* | *inh* | *inh* | *inh* |
| +0x5C DiscardCompletedEvents | 6FE980 | *inh* | *inh* | *inh* | *inh* | 6FE980 | *inh* |

Slots are FIXED across the family (proved independently by the SWIG wrappers: `swig_TGAction_Play`
calls `+0x40`, `_Restart` `+0x44`, `_Skip` `+0x48`, `_Abort` `+0x4C`, `_Completed` `+0x50`).
**A cutscene really can interleave anim/sound/script in one TGSequence — and nest sequences,
because TGSequence is itself a TGAction.**

## DOC CORRECTIONS (bridge-character-system.md §6)

1. **`TGAction::Completed` is 0x006FE7C0, NOT 0x006FE8A0.** `TGAction::Skip` is 0x006FE8A0, NOT
   0x006FE860. `0x006FE860` is **Abort** (+0x4C), a slot the doc never mentions.
   The doc's *slot numbers* were right; its *addresses* were shuffled. Easy mistake: **Skip and
   Completed have byte-identical bodies.**
2. **`+0x14` is a real TGSequence\* pointer** (set by SetSequence 0x006FE950 -> this+0x14), but it is
   never trusted raw — every use is guarded by `TGActionManager_FindActionIndex` because actions
   **delete themselves** in Completed().
3. **TGTimedAction exists** and sits between TGAnimAction and TGAction.
4. **TGAnimAction::Play ignores the `+0x1C` useRealTime flag** — it stamps `+0x18` from clock+0x90
   (game time) unconditionally, while TGAction::Play / TGTimedAction::Play / TGAction::Restart all
   honor +0x1C. Shipped inconsistency.

## TGAnimAction::Play (0x00704140) — the headline

```c
void __thiscall TGAnimAction::Play(TGAnimAction *this)   // vtable +0x40
{
    // 1. clip must be loaded, else complete instantly
    if (!TGAnimationManager::IsLoaded(g_AnimMgr /*0x00997988*/, this->name /*+0x30*/))
        { this->vtable[0x50](); return; }                 // Completed()

    float origDuration = this->duration;                  // +0x20, cached BEFORE refresh
    if (this->duration <= 0.0f)
        this->duration = TGAnimationManager::GetAnimationLength(g_AnimMgr, this->name);
    if (this->duration <= 0.0f) return;                   // <-- BUG: never completes. Stuck action.

    this->startTime = g_Clock->gameTime;                  // +0x18 <- clock+0x90 (IGNORES +0x1C!)

    if (this->bBlend /*+0x37*/) {
        // set the anim node's blend time (+0x14C): 0.34s default,
        // or duration*0.75 for clips shorter than 0.34s
        this->animNode->blendTime = (origDuration > 0 && origDuration < 0.34f)
                                  ? origDuration * 0.75f : 0.34f;

        if (!this->bExclusive /*+0x34*/)
            TGAnimNode_SetNonExclusiveAnimation(this->animNode, name, startTime,
                                                this->bLoop /*+0x36*/, OnAnimDone, this->objectID);
        else if (this->bUseDefault /*+0x35*/)
            TGAnimNode_SetExclusiveAnimationUseDefault(this->animNode, name, startTime,
                                                this->bLoop, OnAnimDone, this->objectID);
        else
            TGAnimNode_SetExclusiveAnimation(this->animNode, name, startTime,
                                                this->bLoop, OnAnimDone, this->objectID);

        this->duration = GetAnimationLength(name);        // refresh
    } else {
        // no-blend path: snap straight in (blendTime arg = 0.0)
        TGAnimNode_UseAnimation(this->animNode, name, this->bExclusive /*+0x34*/,
                                startTime, 0.0f, OnAnimDone, this->objectID);
    }

    // looping clips never fire the node's completion callback -> arm an explicit timer
    if (origDuration > 0.0f && this->bLoop /*+0x36*/ == 1) {
        this->duration = origDuration;
        TGTimedAction::Play(this);                        // 0x007022F0 -> event 0x50001 @ now+duration
    }
}
```

`OnAnimDone` = **0x00704120**, a 29-byte free-function thunk (NOT a method):
```c
void OnAnimDone(TGObjectID cookie) {
    TGObject *o = TGObject_FindByID(cookie);   // 0x006F0EE0
    if (o) o->vtable[0x50]();                  // Completed()
}
```
It resolves **by object ID, not by pointer** — the anim node can safely fire it after the action
was destroyed. This thunk is also the proof that vtable+0x50 == Completed.

`TGAnimAction::Restart(float elapsed)` (0x007042D0) is Play with `startTime = gameTime - elapsed`
and a tail call to `TGTimedAction::Restart` (0x007023E0).
`TGAnimAction::Skip` (0x00704410) = `jmp [vtable+0x50]` — **skipping an anim action just completes
it; it does NOT snap the clip to its final pose.**
`TGAnimAction::Completed` (0x00704400) = `jmp TGTimedAction::Completed` (cancels the pending timer,
then TGAction::Completed).

## THE FOUR FLAG BYTES — RESOLVED (doc had 3 of 4 as UNRESOLVED)

Ctor tail (0x00704042-0x00704073) stores each as `setne` -> **all four are booleans `(arg != 0)`**.
Ctor is `__thiscall(animNode, name, a3, a4, a5, a6)`, `ret 0x18`.

| field | ctor arg | SWIG default ("OO\|iiii" -> 1,1,0,1) | MEANING (from Play, the consumer) |
|---|---|---|---|
| +0x34 | a3 | 1 | **bExclusive** — 0 -> `TGAnimNode_SetNonExclusiveAnimation`; 1 -> the exclusive pair |
| +0x35 | a5 | 0 | **bUseDefault** — only read when exclusive; 1 -> `..._SetExclusiveAnimationUseDefault` (revert to the node's default clip when done) |
| +0x36 | a4 | 1 | **bLoop** — forwarded to the node, lands in `TGAnimBlender+0x55`, and is passed to `TGAnimationManagerClass::BlendAnimation(..., bLoop, bExclusive, bUseDefault, name)`. ALSO gates the explicit completion timer in Play (a looping clip never self-completes) |
| +0x37 | a6 | 1 | **bBlend** — 1 -> blended path (sets node blend time); 0 -> `TGAnimNode_UseAnimation` with blendTime 0 (instant snap) |

Note the a4/a5 **swap** in memory order (+0x35=a5, +0x36=a4) — the doc spotted this and it is real.
The four dispatch targets are already-named symbols: `TGAnimNode_UseAnimation` 0x006C4D20,
`TGAnimNode_SetExclusiveAnimation` 0x006C4D90, `TGAnimNode_SetNonExclusiveAnimation` 0x006C5070,
`TGAnimNode_SetExclusiveAnimationUseDefault` 0x006C53F0.

Script idiom `TGAnimAction_Create(node, name, 0, 0)` => bExclusive=0, bLoop=0 => a non-exclusive,
non-looping clip that completes off the node's callback. That is every door / chair / walk-on.

## TGSequence — the scheduling mechanism (never RE'd before)

Layout (sizeof 0x34): `+0x20` entryCount, `+0x24` entry array, `+0x28` bCompleting (re-entrancy
guard), `+0x2C` pendingTimerCount, `+0x30` pendingTimer array.
**Entry = 12 bytes: `{ TGAction* action; TGAction* prereq; float delay; }`**

**The dependency graph is NOT stored in the sequence.** It is stored as *completed-events hanging
off each action*:

- `TGSequence::AddAction(action, afterAction, delay)` (0x00700710): if `afterAction != NULL`, build a
  TGEvent (type **0x00050003** if delay<=0, **0x00050005** if delay>0; `objptr` = action's object ID;
  `+0x2C` = delay) and `afterAction->AddCompletedEvent(event)`. Then append entry
  `{action, afterAction, delay}` and `action->SetSequence(this)`.
  **Failure mode:** if `afterAction` is not already in this sequence, the new action is **deleted and
  silently dropped**.
- `TGSequence::AppendAction(action, delay)` (0x007007F0): scans the entry array *backwards* for the
  last live action and uses it as the prereq — serial chaining.
- `TGSequence::Play` (0x007008E0): empty -> Completed() immediately. Else starts only **roots**
  (`prereq == 0`): `delay == 0` -> `action->Play()`; `delay > 0` -> arm a TGConditionHandler at
  now+delay carrying event **0x00050003** addressed to the action's object ID (handler recorded in
  the pending-timer list). Non-roots are started later, when their prereq completes and fires the
  event that was hung on it.
- `TGSequence::ActionCompleted(action)` (0x00700AF0): zero that action's slot; when **all** slots are
  zero and `bCompleting == 0` -> `this->Completed()`.
- `TGSequence::Completed` (0x00700A70): set bCompleting=1, `Skip()` every remaining action, cancel
  pending timers, then `TGAction::Completed` (fire own events -> notify *its* parent sequence -> delete).
- `TGSequence::Skip` (0x00700B40): for each action, `DiscardCompletedEvents()` (**drops the successor-
  start events — the chain is severed**) then `Skip()`.

### Action-layer event IDs (new)
| id | meaning |
|---|---|
| `0x00050001` | TGTimedAction duration elapsed -> Completed() |
| `0x00050003` | Play this action NOW (successor start / zero-delay) |
| `0x00050005` | Play this action after `event+0x2C` seconds |

## TGAction base (0x008966B8)
Fields: `+0x04` objectID (TGObject), `+0x08` packed — **low 15 bits = completed-event count**, high
bits flags; `+0x0C` bit0 flag; `+0x10` completed-event array; `+0x14` parent TGSequence\*;
`+0x18` startTime (ctor = -1.0f); `+0x1C` bUseRealTime; `+0x1D` a second bool (likely
surviveGlobalAbort).
`TGAction::Ctor` **auto-registers every action** into the global TGActionManager sorted registry
(`TGActionManager_RegisterActionInternal` 0x006FF090; records are 8 bytes, first dword = the action;
array mgr+0x14, count +0x18, cap +0x1C). `TGActionManager_FindActionIndex` (0x006FF040) binary-searches
it — **the liveness check**, needed because actions delete themselves on Completed.
`TGAction::Abort` (0x006FE860) discards its own completed events, then **propagates Abort to the parent
sequence**; if there is no live parent it falls back to Completed().

## Renamed in Ghidra (24)
TGAction_{Ctor,Play,Restart,Skip,Abort,Completed,AddCompletedEvent,FireCompletedEvents,DiscardCompletedEvents},
TGActionManager_{FindActionIndex,RegisterAction,RegisterActionInternal,KillActions},
TGSequence_{Ctor,AddEntry,AddAction,AppendAction,Play,Skip,Completed,ActionCompleted,AddPendingTimer,CancelPendingTimers},
TGTimedAction_{Ctor,Dtor,Play,Restart,Skip,Completed}, TGSoundAction_Ctor, TGScriptAction_Ctor,
TGAnimAction_Ctor, TGAnimPosition_{Ctor,Play}, TGActionPlayEvent_Ctor.
