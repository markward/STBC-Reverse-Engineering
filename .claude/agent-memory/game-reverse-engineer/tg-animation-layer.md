# TG Animation Layer (TGAnimNode / TGAnimBlender / TGAnimationManagerClass)

Resolved 2026-07-14 via live Ghidra MCP. 58 functions renamed. Client-side only (bridge crew,
chairs, turbolift doors) — never replicated, out of scope for the dedicated server, but it is the
**only** consumer of `TGAnimNode` and the `NiTimeController` phase/frequency conventions.

## The three classes

| Class | RTTI obj | vtable | sizeof | ctor | parent |
|---|---|---|---|---|---|
| TGAnimNode | 0x009977B8 | 0x00895A54 | 0x150 | 0x006C4A70 | NiNode (0x009A1870) |
| **TGAnimBlender** | 0x00997970 | 0x00895B04 | 0x60 | 0x006C6400 | NiTimeController (0x009A14E0) |
| TGAnimationManagerClass | none (not NiObject) | n/a | — | 0x006C7E40 | — |

**The animation controller class is named `TGAnimBlender`** (string `s_TGAnimBlender_0095abcc`,
registered at 0x006C6330). Prior docs called it "the animation controller (RTTI DAT_00997970)".

**TGAnimationManagerClass is a SINGLETON at `0x00997988`** — `TGAnimBlender` hard-codes
`MOV ECX, 0x997988` before calling `UseAnimation` / `BlendAnimation`.

Address ranges: TGAnimNode 0x006C4900-0x006C5A60; TGAnimBlender 0x006C6330-0x006C74FF;
Manager 0x006C7DA0-0x006C8B90. (0x006C4440-0x006C48FF is an unrelated container/pool template
instantiation — do not attribute it to TGAnimNode.)

## TGAnimBlender field map (0x60 bytes)

| Off | Field |
|---|---|
| +0x00..+0x2F | NiTimeController base |
| +0x30/+0x34/+0x38 | channel array ptr / count / capacity (one 0x30-byte entry per animated NiNode) |
| +0x3C | cached root NiNode* (from TGAnimNode+0xE8) |
| +0x40 | blend time, default **0.34f** (0x3EAE147B) |
| +0x44 | last state-change time (game clock DAT_009A09D0+0x90) |
| +0x48 | "length" — **written only by InitDefaults (=0.0) and Copy. Dead field.** |
| +0x4C | **bActive** (playing) |
| +0x50 | strdup'd animation name |
| +0x54..+0x57 | the four mode bytes (below) |
| +0x58/+0x5C | completion callback (fn ptr, arg) — fired once, then nulled |

## THE FOUR MODE BYTES — SOLVED (was the top open question)

Defaults from `TGAnimBlender_InitDefaults` (0x006C6460); consumed by `Start` (0x006C6750).

| Byte | Name | Default | Written by | What it gates |
|---|---|---|---|---|
| +0x54 | **bUseBlendPath** | 1 | `TGAnimNode::UseAnimation` sets **0** | 1 → Manager::BlendAnimation (blended); 0 → Manager::UseAnimation (snap, no blend) |
| +0x55 | **bLoop** | 0 | all three `Set*Animation` (Python arg) | forwarded → channel entry +0x2C **bit0**. On completion: bit0 set ⇒ re-phase and loop; clear ⇒ set DONE bit1 |
| +0x56 | **bExclusive** | 1 | `SetNonExclusiveAnimation` sets 0; `UseAnimation` sets it from its arg | (a) AcquireBlender Stop()s **all other blenders** on the node; (b) in the record apply, nodes with no channel in this animation are **reset to default**; (c) → entry +0x2C bit2 |
| +0x57 | **bUseDefault** | 0 | `SetExclusiveAnimationUseDefault` sets 1 | record apply seeds interpolation from the animation's **stored default transform** instead of 0 |

`Start` dispatch:
```
NiTimeController::Start(t)
if (+0x54)  { if (+0x56) { if (+0x57) StartExclusiveBlendUseDefault else StartExclusiveBlend }
              else StartNonExclusiveBlend }
else        StartUseAnimation(name=+0x50, exclusive=+0x56, t, 0)
```

Channel entry (0x30 bytes, class at ~0x006C9BE0/0x006CA0B0): +0x00/+0x04 two sub-NiTimeControllers,
+0x1C start time, +0x20 duration, +0x24 node name, **+0x2C flags: bit0=loop, bit1=done, bit2=exclusive**.

## NO REVERSE PLAYBACK — CONFIRMED (hard evidence, not inference)

`TGAnimBlender_AddChannelsForNode_Recursive` (0x006C6980) hard-codes on every sub-controller:
- `*(float*)(ctrl+0x0C) = 1.0f` — **NiTimeController::m_fFrequency is literally always 1.0**
- `*(u16*)(ctrl+0x08) = (flags & 0xFFFC) | 4` — cycle-type bits (1,2) = **0b10 = CYCLE_CLAMP**.
  `CYCLE_REVERSE` (=1) is never written.

Playback time is driven purely by `m_fPhase` (+0x10) = `-startTime`, and looping is done by
TGAnimBlender re-phasing (`entry[7] += entry[8]`), not by the NI cycle type. There is no negative
rate anywhere in the subsystem. The hand-authored `_reverse` clips are the only way to play
backwards.

Also: sub-controllers are started with `Start(-FLT_MAX)` (DAT_0089A730 = 0x7F7FFFFF) so they never
auto-expire; TGAnimBlender owns all timing.

## Name-miss behaviour — SILENT, confirmed at both levels

1. **Animation name → registry**: `Manager::UseAnimation` (0x006C8730) / `BlendAnimation`
   (0x006C87E0) binary-search a sorted array (this+0x00 ptr / +0x04 count, record name at
   record+0x0C). Miss ⇒ `return 0` ⇒ caller sets `blender+0x4C = 0`. No log, no exception, no
   Python error. The blender just sits inert.
2. **Node name → subtree**: `TGAnimNode::Copy` (0x006C4BB0) and `swig_TGAnimNode_FindNode`
   re-resolve by name via `NiAVObject::GetObjectByName` = **vtable slot +0x58** (function
   0x007E4EE0 — Ghidra's merged symbol calls it `NiFltAnimationNode_UpdateWorldData`, which is a
   MISATTRIBUTION; the body is a recursive name search over children). Miss ⇒ `+0xE8 = NULL`
   silently, and the node still accepts animation calls afterwards.
3. Per-node channel miss inside the record: index < 0 ⇒ if exclusive, reset the node; else nothing.

## Animation record (registry entry, 0x18 bytes, ctor 0x006CA880)

+0x0C name, +0x10 length (float), +0x14 / +0x15 two type flags.
`Manager::GetAnimationType` (0x006C8B20) → 0 (neither) / 1 (+0x14==1) / 2 (+0x15==1). TGAnimNode's
Set*Animation methods branch on this to decide the root-motion translation fix-up. **The meaning of
the two flags is still UNRESOLVED.**

## Exclusive vs non-exclusive, precisely

- **Exclusive**: AcquireBlender may steal an *active* blender, and Stop()s every other blender on the
  node. In the record apply, any node not covered by the animation is reset to default pose.
- **Non-exclusive**: AcquireBlender only reuses *idle* blenders (+0x4C == 0). Preemption is
  per-node: `MarkChannelDoneOnOtherBlenders` (0x006C71B0) marks the same channel index done on all
  other active blenders. Uncovered nodes are left alone.

## Traps / contradictions found

- **Merged symbols lie about NI base classes.** `TGAnimBlender_Ctor` "calls NiAlphaController_ctor"
  (really NiTimeController), `TGAnimNode_Ctor` "calls NiBezierMesh_ctor" (really NiNode),
  `swig_..._LoadAnimation` "calls TGMatrix3_ToEulerAnglesXYZ" (really PyInt_FromLong). These NI
  helpers are shared across many classes and the symbol merge picked one owner arbitrarily.
- **Ghidra has UNDEFINED CODE at four TGAnimBlender vtable targets**: 0x006C66D0 (Update),
  0x006C6750 (Start), 0x006C67D0 (StartNow), 0x006C67F0 (Stop), plus 0x006C73D0 (GetRTTI) and
  0x006C5A40 (TGAnimNode::GetRTTI). They are reachable only through the vtable so auto-analysis
  never created functions. **decompile_function_by_address returns "No function found" and
  reference/decompiled/ has no body either.** Workaround that worked: disassemble the raw bytes out
  of stbc.exe with pefile+capstone (see below) — the on-disk exe matches the Ghidra image byte for
  byte even though its size (6,164,543) differs from the 6,394,712 quoted in the doc frontmatter.
- Ghidra's decompiled arg ORDER for `TGAnimBlender_CallManagerBlendAnimation` (0x006C6FE0) and the
  Manager methods is wrong — the forwarders shuffle args on the stack. Read the disassembly.

## Raw-disassembly escape hatch (reusable)

```python
import pefile; from capstone import Cs, CS_ARCH_X86, CS_MODE_32
pe = pefile.PE("<stbc.exe>", fast_load=True)
base = pe.OPTIONAL_HEADER.ImageBase; data = pe.get_memory_mapped_image()
for i in Cs(CS_ARCH_X86, CS_MODE_32).disasm(data[start-base:end-base], start): ...
```
Same trick reads float DAT_ constants directly (`_DAT_00888B54 = 0.0f`, `DAT_0089A730 = FLT_MAX`),
which normally show up as "unverifiable" in the decompile.

## Vtables

TGAnimBlender @ 0x00895B04: 0=GetRTTI 0x006C73D0 | 1=CreateClone 0x006C6590 | 2..9 inherited
NiTimeController streaming | 0x28=ScalarDeletingDtor... see report; the ones that matter:
**+0x30 Start 0x006C6750, +0x34 Stop 0x006C67F0, +0x38 Update 0x006C66D0, +0x40 SetTarget
0x006C6900, +0x50 StartNow 0x006C67D0**.

TGAnimNode @ 0x00895A54: 0=GetRTTI 0x006C5A40 | +0x04 CreateClone 0x006C4B40 | +0x28
ScalarDeletingDtor 0x006C5A50 | **+0x58 GetObjectByName (inherited NiNode, 0x007E4EE0)**. Everything
else is inherited NiNode.
