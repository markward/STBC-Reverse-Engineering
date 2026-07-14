---
name: ai-codeai-optimization-registry
description: PreprocessingAI nodes whose Python preprocessor class is in a global name registry are SWAPPED for native C++ AI nodes at tree-attach time — resolves the "ManagePower returns PS_DONE" paradox
metadata:
  type: project
---

# The CodeAI optimization registry (stbc.exe)

**Fact:** `ArtificialIntelligence::GetOptimizedVersion()` is **vtable slot +0x34**. Base impl
(`0x00470750`) is `mov eax,ecx; ret` — return `this`. **PreprocessingAI overrides it**
(`0x0048EB20`): it reads its Python preprocessor object (`this+0x28`), verifies it is a
`PyInstance` (type ptr == `0x00962610`), pulls the **class name** (`instance->in_class->cl_name`),
and walks a global singly-linked registry at **`DAT_00982A1C`** (nodes: `{char* name; AI*(*factory)(PreprocessingAI*); next}`).
On a name match it calls the factory and **returns a different object** — the caller stores *that*
in the tree.

Every AI-attach site calls slot +0x34, so the swap is unavoidable:
`0x0047271D` (Ship/AIManager SetAI), `0x00472BCF`, `0x00476F11` (BuilderAI::DoPreprocessing →
SetContainedAI of the built root), `0x0048E586` (**PreprocessingAI::SetContainedAI, 0x0048E570**),
`0x0048FE87` / `0x004914D6` (PriorityListAI / SequenceAI add).

## The 4 registered classes (static initializers, table `0x008BF1C8`)

| Python class | registrar | factory | native ctor / vtable |
|---|---|---|---|
| `AvoidObstacles` | `0x0047F1B0` | `0x0047F380` | — |
| `FireScript` | `0x00481B60` | `0x00482510` | "OptimizedFireScript" |
| `ManagePower` | `0x00486EE0` | `0x00487090` | ctor `0x00486FA0`, vtable `0x0088BEC4`, size 0x50 |
| `SelectTarget` | `0x00488320` | `0x00488F60` | — |

The factory **deletes the original PreprocessingAI** after stealing its contained-AI
(`new+0x48 = old+0x48; old+0x48 = 0`), its interruptable flag (+0x23), and any Python attributes it
needs (ManagePower reads `bConservePower` → `new+0x4C`).

**Consequence:** the Python bodies of these 4 classes are *authoring stubs only* — never executed at
runtime. `AI/Preprocessors.py` `FireScript` says so in a comment; `ManagePower.Update()` says
`# Unused. return App.PreprocessingAI.PS_DONE` and would tear the whole AI tree down if it ever ran
(see [[preprocessing-ai-status-pipeline]]). It never runs.

`ManagePowerAI::DoPreprocessing` = `0x00487100`: 3.0 s interval (float literal at `0x0088BEBC` = 3.0,
matching Python `ManagePower.GetNextUpdateTime() -> 3.0`), returns **PS_DONE(3) if the owner ship is
gone**, **PS_NORMAL(0)** otherwise; drives `ship+0x2B0` (PowerSubsystem) via `0x00487180` /
`0x00487220`.

Also: BuilderAI (vtable `0x0088BBE0`, size 0x88) **is a PreprocessingAI subclass** — it inherits
`Update` (+0x30) but overrides `DoPreprocessing` (+0x58 = `0x00476B80`). Once its contained AI is
built it sets `nextUpdateTime` (+0x38) = **FLT_MAX** (`0x0089A730`) and returns PS_NORMAL forever, so
it is a transparent pass-through. `App.py` confirms: `class BuilderAI(PreprocessingAI)`.
