---
title: AI Architecture
type: reference
audience: RE engineers, OpenBC implementers
validated: 2026-07-13
methodology: FUNCTION_DOC_WORKFLOW_V5 + corpus audit against reference/decompiled
binary_fingerprint: stbc.exe (base 0x400000, 32-bit Windows)
status: verified
supersedes: []
evidence:
  # --- Class hierarchy: 8 documented classes ---
  - claim: "BaseAI vtable"
    address: 0x0088bb54
    confidence: high
  - claim: "PlainAI vtable"
    address: 0x0088c0d8
    confidence: high
  - claim: "ConditionalAI vtable"
    address: 0x0088bc84
    confidence: high
  - claim: "PriorityListAI vtable"
    address: 0x0088c188
    confidence: high
  - claim: "RandomAI vtable"
    address: 0x0088c1dc
    confidence: high
  - claim: "SequenceAI vtable"
    address: 0x0088c230
    confidence: high
  - claim: "PreprocessingAI vtable"
    address: 0x0088c12c
    confidence: high
  - claim: "BuilderAI vtable"
    address: 0x0088bbe0
    confidence: high
  - claim: "BaseAI ctor (root — no super-ctor call); allocates 37-bucket hash table, self-registers in global AI registry"
    address: 0x00470520
    confidence: high
  - claim: "PlainAI ctor calls BaseAI ctor"
    address: 0x0048cc40
    confidence: high
  - claim: "ConditionalAI ctor calls BaseAI ctor"
    address: 0x00478a50
    confidence: high
  - claim: "PriorityListAI ctor calls BaseAI ctor (corpus-verified 2026-07-13)"
    address: 0x0048fcb0
    confidence: high
  - claim: "RandomAI ctor calls BaseAI ctor (corpus-verified 2026-07-13)"
    address: 0x00491370
    confidence: high
  - claim: "SequenceAI ctor calls BaseAI ctor (corpus-verified 2026-07-13)"
    address: 0x004927d0
    confidence: high
  - claim: "PreprocessingAI ctor calls BaseAI ctor; object size 0x4C (alloc wrapper NiAlloc(0x4C) @ 0x006050c0)"
    address: 0x0048e2b0
    confidence: high
  - claim: "BuilderAI ctor calls PreprocessingAI ctor (proves BuilderAI → PreprocessingAI → BaseAI chain)"
    address: 0x00475fb0
    confidence: high
  # --- CodeAI classes: NEW 2026-07-13, previously undocumented ---
  - claim: "CodeAI: unnamed steering/physics-cache node ctor (direct BaseAI child), vtable 0x0088bd04"
    address: 0x0047dab0
    confidence: medium
  - claim: "CodeAI: AvoidObstacles ctor (PreprocessingAI child), vtable 0x0088bd9c, name string @ 0x008db3e0"
    address: 0x0047f270
    confidence: high
  - claim: "CodeAI: FireScript / OptimizedFireScript ctor (PreprocessingAI child), vtable 0x0088be34, name strings @ 0x008db3f0 / 0x008db3fc"
    address: 0x00481cc0
    confidence: high
    note: "SWIG shadow class OptimizedFireScript declares ancestors PreprocessingAI -> ArtificialIntelligence"
  - claim: "CodeAI: ManagePower ctor (PreprocessingAI child), vtable 0x0088bec4, name string @ 0x008db5cc"
    address: 0x00486fa0
    confidence: high
  - claim: "CodeAI: SelectTarget / OptimizedSelectTarget ctor (PreprocessingAI child), vtable 0x0088bfb0, name strings @ 0x008db5e8 / 0x008db8f0"
    address: 0x004888a0
    confidence: high
    note: "SWIG shadow class OptimizedSelectTarget declares ancestors PreprocessingAI -> ArtificialIntelligence"
  # --- Vtable ---
  - claim: "BaseAI vtable +0x20 SetActive default (no-op stub); this+0x20 is the isActive byte flag"
    address: 0x00470700
    confidence: high
  - claim: "BaseAI vtable +0x24 SetInactive default (no-op stub)"
    address: 0x00470710
    confidence: high
  - claim: "BaseAI vtable +0x28 GotFocus default (no-op stub); this+0x21 is the hasFocus byte flag"
    address: 0x00470720
    confidence: high
  - claim: "BaseAI vtable +0x2C LostFocus default (no-op stub)"
    address: 0x00470730
    confidence: high
  - claim: "BaseAI vtable +0x30 Update default — MOV EAX,3; RET 8 (returns US_INVALID)"
    address: 0x00470740
    confidence: high
    note: "bytes B8 03 00 00 00 / C2 08 00"
  - claim: "BaseAI vtable +0x38 is IsDormant — NOT +0x34 (corrected 2026-07-13)"
    address: null
    confidence: high
    note: "PriorityListAI::IsDormant (0x00490560) and SequenceAI::IsDormant (0x00492ea0), both self-identified by their own debug strings, recurse into children via vtable +0x38 and return a plain 0/1 boolean. PriorityListAI::Update probes the focused child via +0x38."
  - claim: "BaseAI vtable +0x34 is an unidentified default-true predicate (MOV EAX,ECX; RET) — previously mislabeled IsDormant"
    address: 0x00470750
    confidence: medium
  - claim: "BaseAI vtable +0x4C __purecall — proves BaseAI is abstract"
    address: 0x00859a0b
    confidence: high
  - claim: "BaseAI vtable extends to at least +0x5C (23 entries) — +0x58 dispatched on a PreprocessingAI this"
    address: null
    confidence: high
  # --- Accessors (CORRECTED 2026-07-13) ---
  - claim: "ArtificialIntelligence::GetObject — FindByObjectID(0, this+4) gated on class category 0x8006. This is NOT GetShip."
    address: 0x00470a30
    confidence: high
    note: "caller is swig_ArtificialIntelligence_GetObject @ 0x00603cd0; corrects the pre-2026-07-13 GetShip attribution"
  - claim: "ArtificialIntelligence::GetShip — FindByObjectID(0, this+4) gated on class category 0x8008 (ShipClass)"
    address: 0x00470a40
    confidence: high
    note: "caller is swig_ArtificialIntelligence_GetShip @ 0x00603d40"
  # --- AI manager / tick scheduling (RE-FRAMED 2026-07-13) ---
  - claim: "AIManager::Tick — global AI scheduler, NOT a Ship method. Reads real-time clock DAT_0099c6bc, computes per-frame budget, round-robins registered AIs"
    address: 0x004721b0
    confidence: high
  - claim: "AIManager::UpdateAI — calls Update via vtable[+0x30], dispatches return; wraps tick in profiler scope 'Ship(%s)::UpdateAI'"
    address: 0x004722d0
    confidence: high
  - claim: "AIManager::Tick's only caller — the per-frame game update (clock advance, event pump, AI tick, save step)"
    address: 0x0043b4f0
    confidence: high
    note: "sole textual call site in the whole corpus"
  - claim: "AIManager::AddAI — allocates 12-byte registry entry, returns AI ID (not pointer)"
    address: 0x004726e0
    confidence: high
  - claim: "AIManager::RemoveAI — posts event 0x800016, deactivates/unfocuses, frees entry, invokes deleting dtor (deferred if AI is in-flight)"
    address: 0x00472810
    confidence: high
  - claim: "AIManager::EveryFrameUpdatePass — updates AIs answering vtable +0x50 predicate every frame, outside the round-robin budget"
    address: 0x00472660
    confidence: high
  - claim: "AI Update receives a wall-clock deadline (hi-res now + 0.01s); the tree-walk branch aborts after 7 children if exceeded and resumes next tick"
    address: 0x004722d0
    confidence: high
  - claim: "AI lifecycle events (0x2C-byte TGEvent, vtable 0x0088b5c8, type @ +0x10, AI ID @ +0x28, posted via 0x006da2a0)"
    address: null
    confidence: high
    note: "0x800016 = AI removed; 0x800017 = AI reported US_DONE; 0x800024 = tree walk completed"
  - claim: "PlainAI::Update — per-node throttle: re-enters Python only when node+0x3C (nextUpdateTime) <= game clock (DAT_009a09d0+0x90); otherwise returns cached status from node+0x30"
    address: 0x0048d100
    confidence: high
  - claim: "PlainAI::GetNextUpdateTime bridge — returns 0.0 on Python failure (AI then runs every tick). No C++ default interval exists."
    address: 0x0048d320
    confidence: high
  - claim: "'Ship(%s)::UpdateAI' is a PROFILER SCOPE LABEL (pushed via 0x00474540, gated on DAT_00981adc), not an error path"
    address: 0x008db15c
    confidence: high
  # --- Python bridge ---
  - claim: "PreprocessingAI::SetPreprocessingMethod — binds C++ object to an existing Python instance: writes pCodeAI attribute, probes 7 optional methods, calls CodeAISet() hook"
    address: 0x0048e400
    confidence: high
  - claim: "'pCodeAI' string (single occurrence) — written as an attribute ONLY on the PreprocessingAI path"
    address: 0x008dbb74
    confidence: high
  - claim: "'CodeAISet' string — undocumented post-bind hook called on the Python instance if present"
    address: 0x008dbb68
    confidence: high
  - claim: "PlainAI::SetScriptModule — prefixes caller-supplied module name with literal 'AI.PlainAI.' (string @ 0x008dbab8) before import; passes the SWIG pointer as a ctor arg"
    address: 0x0048cd50
    confidence: high
  - claim: "RegisterExternalFunction / UnregisterExternalFunction / CallExternalFunction are HAND-REGISTERED (via 0x006f9bc0), not SWIG bindings"
    address: null
    confidence: high
    note: "targets 0x00470b40 / 0x00470ca0 / 0x00470d40. 'RegisterExternalFunctions' (plural) does not exist in the binary — it is a Python-side convention."
  - claim: "BuilderAI_AddDependencyObject is hand-registered, not SWIG"
    address: 0x00477a30
    confidence: high
  # --- ConditionScript ---
  - claim: "swig_ConditionScript_Create — requires >=2 string args; walks a built-in (module,class) -> C++ factory registry (DAT_00981f94) before falling back to the Python path"
    address: 0x0047c020
    confidence: high
  - claim: "'Bad arguments to ConditionScript...' error string — sole xref from swig_ConditionScript_Create"
    address: 0x008db388
    confidence: high
  # --- FuzzyLogic (ADDRESSES CORRECTED 2026-07-13) ---
  - claim: "FuzzyLogic::GetResultBySet impl — returns unnormalized sum of (confidence x percentage) over rules targeting the set. No defuzzification/normalization/clamping."
    address: 0x0047d0b0
    confidence: high
  - claim: "FuzzyLogic::SetPercentageInSet impl"
    address: 0x0047d070
    confidence: high
  - claim: "FuzzyLogic::SetRuleConfidence impl"
    address: 0x0047ce30
    confidence: high
  - claim: "FuzzyLogic_BreakIntoSets — the fuzzifier: linear/triangular membership from a scalar + ascending boundary list"
    address: 0x0047ce60
    confidence: high
  - claim: "FuzzyLogic object is 12 bytes (maxRules, ruleCount, rule array); rule is 16 bytes (inputSet, outputSet, confidence, percentage)"
    address: null
    confidence: high
  - claim: "FuzzyLogic::RemoveRule is a SWAP-REMOVE — rule indices are not stable across removal"
    address: 0x0047cdf0
    confidence: high
  # --- Preload ---
  - claim: "CreateMultiplayerGame (= GameInit opcode 0x01 handler) — emits 'AI.Setup'+'GameInit' string xrefs; sole xref of 'AI.Setup' in the binary"
    address: 0x00504f10
    confidence: high
    note: "string xrefs at 0x00504f36 and 0x00504f3b (back-to-back instructions). No single-player C++ path invokes AI.Setup.GameInit."
  - claim: "'AI.Setup' string in .rdata"
    address: 0x008e1994
    confidence: high
  - claim: "'GameInit' string in .rdata (adjacent to AI.Setup)"
    address: 0x008e19a0
    confidence: high
  # --- Enum ---
  - claim: "UpdateStatus enum SWIG name strings (5 names: 4 states + 1 count)"
    address: 0x0095088c
    confidence: high
    note: "US_NUM_STATUSES @ 0x0095088c, US_INVALID @ 0x009508c2, US_DORMANT @ 0x009508d0, US_DONE @ 0x009508f4, US_ACTIVE @ 0x00950914. Ghidra-only: no .rdata string tables in reference/decompiled, so the corpus cannot re-check these. Values DORMANT=1 / DONE=2 are independently corroborated by the AIManager::UpdateAI branch structure."
  # --- Script catalog (COUNTS CORRECTED 2026-07-13) ---
  - claim: "AI/Setup.py GameInit() imports exactly 111 modules — not 73"
    address: null
    confidence: high
    note: "1 AI.Preprocessors + 14 Compound + 5 Compound.Parts + 26 PlainAI + 4 Fleet + 28 Player + 33 Conditions. AI.Fleet.DockStarbase is the single on-disk AI module NOT preloaded."
  - claim: "Shipped script counts: 26 PlainAI, 14 Compound, 5 Parts, 5 Fleet, 28 Player, 33 Conditions"
    address: null
    confidence: high
    note: "prior counts (27/15/5/5/26/36) all counted __init__.py or were simply wrong"
  - claim: "BasicAttack g_lAllFlags has 19 flags; g_lFlagThresholds has 12 tiers; difficulty 1.0 enables only 12 of the 19"
    address: null
    confidence: high
  - claim: "No PlainAI/Compound/Fleet/Player script names present as binary strings"
    address: null
    confidence: high
    note: "sampled BasicAttack, FedAttack, InaccurateTorps, SetCircleSpeed, g_lFlagThresholds, FlagThreshold — all absent; confirms the behavior catalog is entirely Python. The CodeAI classes are engine-side accelerators, not members of that catalog."
companions:
  - docs/engine/event-system-architecture.md
  - docs/engine/rtti-class-catalog.md
  - docs/gameplay/ship-navigation.md
  - docs/gameplay/damage-system.md
  - docs/gameplay/weapon-firing-mechanics.md
  - docs/gameplay/cloaking-state-machine.md
  - docs/gameplay/self-destruct-pipeline.md
---

> [docs](../README.md) / [gameplay](README.md) / ai-architecture.md

# AI Architecture

> [!WARNING]
> **2026-07-13 corpus audit — 9 material corrections.** This doc was re-audited against
> `reference/decompiled/` and `reference/scripts/`. The v5 pass of 2026-05-28 claimed "ZERO material
> corrections"; that was wrong. Corrected since:
>
> 1. **The hierarchy is 13 classes, not 8.** Five previously-undocumented C++ "CodeAI" node classes exist (§1).
> 2. **`IsDormant` is at vtable `+0x38`, not `+0x34`.** `+0x34` is a different, unidentified virtual (§2).
> 3. **`0x00470a30` is `GetObject`, not `GetShip`.** `GetShip` is `0x00470a40` (§4).
> 4. **The tick scheduler is a global AI-manager singleton, not a Ship method** (§3).
> 5. **A `US_DORMANT` return destroys the AI**, it does not merely park it (§3).
> 6. **`AI/Setup.py` preloads 111 modules, not 73** — the old breakdown omitted all 28 Player AI scripts (§10).
> 7. **Every shipped-script count was wrong** (§§5–9).
> 8. **The BasicAttack difficulty table was wrong** — 19 flags, 12 tiers, 12 flags at difficulty 1.0 (§6).
> 9. **FuzzyLogic addresses pointed at the string table, not the code**, and the evaluation is far simpler than described (§11).

Reverse-engineered implementation details of Bridge Commander's hierarchical behavior tree AI system.
Covers the C++ runtime classes, Python scripting bridge, tick scheduling, and shipped behavior catalog.

**Evidence sources.** Claims are anchored either in the Ghidra image (byte-level: vtable contents,
string addresses, instruction bytes) or in the decompiled corpus at `reference/decompiled/`
(structural: call graphs, struct offsets, control flow). The corpus is a *filtered* dump — small
vtable stubs and `.rdata` string tables are absent from it — so a handful of byte-level claims below
are marked **Ghidra-only** and cannot be independently re-checked from the corpus. They are retained,
not discarded.

---

## 1. C++ Class Hierarchy

```
BaseAI (0x0088bb54)                       — abstract (vtable +0x4C is __purecall)
├── PlainAI (0x0088c0d8)                  — wraps a Python behavior script
├── ConditionalAI (0x0088bc84)            — gates one child on a condition list
├── PriorityListAI (0x0088c188)           — first child to claim ACTIVE wins
├── RandomAI (0x0088c1dc)                 — picks a child at random
├── SequenceAI (0x0088c230)               — runs children in order
├── (unnamed) (0x0088bd04)                — steering/physics-cache helper [CodeAI]
└── PreprocessingAI (0x0088c12c)          — wraps a child with a pre-step
      ├── BuilderAI (0x0088bbe0)          — declarative tree assembler
      ├── AvoidObstacles (0x0088bd9c)     [CodeAI]
      ├── FireScript (0x0088be34)         [CodeAI]  → SWIG: OptimizedFireScript
      ├── ManagePower (0x0088bec4)        [CodeAI]
      └── SelectTarget (0x0088bfb0)       [CodeAI]  → SWIG: OptimizedSelectTarget
```

All AI classes derive from `BaseAI`. Inheritance was established by decompiling each constructor and
checking for a super-ctor call before the vtable store: **all six** of PlainAI, ConditionalAI,
PriorityListAI, RandomAI, SequenceAI and PreprocessingAI call the BaseAI ctor (`0x00470520`) as their
first statement. BuilderAI calls the PreprocessingAI ctor (`0x0048e2b0`), proving the two-level chain.

### The CodeAI family [new — 2026-07-13]

Four of PreprocessingAI's five subclasses are **native C++ re-implementations of hot Python
preprocessor behaviors**. They were previously undocumented; the old "8 C++ classes" figure came from
enumerating only the classes with obvious Python-facing `Create` bindings.

They are identified by their embedded name strings (`AvoidObstacles` @ `0x008db3e0`, `FireScript` /
`OptimizedFireScript` @ `0x008db3f0` / `0x008db3fc`, `ManagePower` @ `0x008db5cc`, `SelectTarget` /
`OptimizedSelectTarget` @ `0x008db5e8` / `0x008db8f0`), and two of them are confirmed independently
by their SWIG shadow classes, which declare `ancestors: PreprocessingAI -> ArtificialIntelligence`.

Their constructors share a distinctive **converting** shape: each takes an *existing* PreprocessingAI,
copies its name, steals its child AI out of `+0x48` (nulling the source), and re-parents it. The
attach point is `PreprocessingAI::SetPreprocessingMethod` (`0x0048e400`) — the single function that
references both the `pCodeAI` and `CodeAISet` strings. In other words: **a Python preprocessor script
that declares a `pCodeAI` slot gets transparently swapped for its compiled equivalent at bind time.**

Each CodeAI ctor reads a named parameter block off the Python instance, which tells you what each one
does without reading the code: FireScript reads `bDisableFirst`, `bSmartPhasers`, `bChooseTorpsWisely`,
`lWeapons`, `fMaxFiringRange`, `eTractorBeamMode`; ManagePower reads `bConservePower`; SelectTarget
reads a weighted-scoring block (`fPopularityFactor`, `fPriorityFactor`, `fDamageFactor`, `fHullFactor`,
`fShieldFactor`, `fWeaponsFactor`, `fDistanceFactor`) plus `sReplacementSetTargetFunction`.

These are engine-side accelerators, **not** members of the Python behavior catalog in §§5–8. The
finding that no behavior-script names appear as binary strings is unaffected.

### Constructor addresses

| Class | Constructor | Vtable | Notes |
|-------|-----------|--------|-------|
| BaseAI | 0x00470520 | 0x0088bb54 | abstract — no factory |
| PlainAI | 0x0048cc40 | 0x0088c0d8 | |
| ConditionalAI | 0x00478a50 | 0x0088bc84 | multiply inherits a condition-handler base |
| PriorityListAI | 0x0048fcb0 | 0x0088c188 | |
| RandomAI | 0x00491370 | 0x0088c1dc | |
| SequenceAI | 0x004927d0 | 0x0088c230 | |
| PreprocessingAI | 0x0048e2b0 | 0x0088c12c | object size **0x4C** (alloc wrapper `0x006050c0` calls `NiAlloc(0x4C)`) |
| BuilderAI | 0x00475fb0 | 0x0088bbe0 | |
| *(unnamed)* | 0x0047dab0 | 0x0088bd04 | CodeAI |
| AvoidObstacles | 0x0047f270 | 0x0088bd9c | CodeAI |
| FireScript | 0x00481cc0 | 0x0088be34 | CodeAI |
| ManagePower | 0x00486fa0 | 0x0088bec4 | CodeAI |
| SelectTarget | 0x004888a0 | 0x0088bfb0 | CodeAI |

Each class has a `__thiscall` constructor plus a `__cdecl` AllocAndConstruct wrapper that calls
`NiAlloc()` then the ctor. The SWIG API (`App.PlainAI_Create`, etc.) calls the wrappers. The
"3 DATA xrefs per vtable" pattern (ctor + dtor + AllocAndConstruct) reproduces exactly for all
eight primary vtables and is the verification anchor.

### Object layout

`BaseAI` is **0x28 bytes**; derived fields start at `+0x28`.

| Offset | Field |
|--------|-------|
| +0x00 | vtable |
| +0x04 | **owning object ID** (u32, not a pointer) — consumed by `GetObject` / `GetShip` |
| +0x08 | parent AI pointer (zero at construction, set on attach) |
| +0x0C | `char*` name — heap copy of the ctor's name argument. This is the `%s` in every `Class(%s)::Method` debug string. |
| +0x10..+0x1F | embedded **37-bucket hash table** (vtable, count, bucket count = 0x25, bucket array) |
| +0x20 | `bool` isActive — gates the SetActive call |
| +0x21 | `bool` hasFocus — gates the GotFocus call |
| +0x22 | `bool` (unidentified) |
| +0x23 | `bool` enabled (init 1; CodeAI ctors copy it from the source AI) |
| +0x24 | **AI ID** (u32) — drawn from the global counter at `DAT_008db134`; this is the payload of the US_DONE event |

The `0x94`-byte allocation in the BaseAI ctor is not an opaque buffer: `0x94 = 37 × 4`, i.e. the
bucket array of that embedded hash table. The same 37-bucket idiom recurs in ConditionalAI (`+0x48`),
BuilderAI (`+0x68` and `+0x78`), and in the global registry described below.

**Every AI self-registers globally at construction.** The BaseAI ctor takes the next ID from
`DAT_008db134`, hashes it, and inserts a 12-byte node into a global ID→AI hash table
(functor at `DAT_009816a0`, buckets at `DAT_009816ac`, live count at `DAT_009816a4`). This backs
`GetAIByID`, `GetAllAIsInTree`, and the save-game fixup path (the ID counter is explicitly saved and
restored through vtable slots `+0x68` / `+0x6C`).

Derived layouts:

- **PlainAI** — `+0x28` Python script instance, `+0x30` cached last UpdateStatus, `+0x39` status-logging flag, `+0x3C` **nextUpdateTime** (float).
- **ConditionalAI** — writes a **second vtable pointer** (`0x0088bc64`) at `+0x28`: it multiply-inherits a condition-handler base whose list (count `+0x2C`, array `+0x34`) is driven by SetActive/SetInactive. `+0x38` mode (init 3), `+0x44` the single child AI, `+0x48` a second 37-bucket table.
- **PriorityListAI** — `+0x28` focused child, `+0x2C` child count, `+0x34` array of 12-byte entries `{?, bool dormant, AI*}`.
- **RandomAI** — `+0x28` bool, `+0x2C` per-child "already tried" byte array, `+0x30` count, `+0x34` current index (init −1), `+0x38` done-counter, `+0x3C` child pointer array.
- **SequenceAI** — `+0x28` count, `+0x2C` cursor (init −1), `+0x30` child array, `+0x34` remaining loops (init 1; **−1 = infinite**), `+0x3C`/`+0x3D`/`+0x3E` flags.
- **PreprocessingAI** — `+0x28` Python instance, `+0x2C` method-name string, `+0x30..+0x36` method-presence byte table, `+0x48` the wrapped child AI.
- **BuilderAI** — `+0x4C` script/name string, `+0x64` init 2, plus two more 37-bucket hash tables at `+0x68` and `+0x78`.

---

## 2. Virtual Method Table

The BaseAI vtable at `0x0088bb54` defines the behavior-tree dispatch points. The AI-specific methods
begin at **byte offset `+0x20`**; slots `+0x00..+0x1C` come from an internal base class (see OQ1).

| Byte offset | Method | Default impl | Evidence |
|-------------|--------|--------------|----------|
| +0x00 | deleting destructor | — | invoked with the delete flag by the AI manager's self-delete path |
| +0x04 | *(unidentified `char` predicate)* | — | queried on children by PriorityListAI::Update and PreprocessingAI::Update |
| +0x0C | get blocks/children | — | BuilderAI tree-walk path |
| +0x20 | **SetActive** | 0x00470700 (no-op stub) | called only when `this+0x20` is clear |
| +0x24 | **SetInactive** | 0x00470710 (no-op stub) | |
| +0x28 | **GotFocus** | 0x00470720 (no-op stub) | called only when `this+0x21` is clear |
| +0x2C | **LostFocus** | 0x00470730 (no-op stub) | |
| +0x30 | **Update** | 0x00470740 — returns **US_INVALID** (`MOV EAX,3; RET 8`) | dispatched by `AIManager::UpdateAI` |
| +0x34 | *(unidentified — see below)* | 0x00470750 — returns `this` (`MOV EAX,ECX; RET`) | |
| +0x38 | **IsDormant** | — | PriorityListAI (0x00490560) and SequenceAI (0x00492ea0) overrides recurse via this slot |
| +0x4C | *(abstract slot)* | 0x00859a0b (`__purecall`) | proves BaseAI is abstract |
| +0x50 | `IsA`-style type test | — | called with 9 and 0xC by the AI manager |
| +0x58 | preprocess step | — | PreprocessingAI::Update dispatches this on `this` before the child |
| +0x68 / +0x6C | get/set global AI-ID counter | — | save-game fixup |

The vtable extends to **at least `+0x5C` (23 entries)**; the old doc's table stopped at `+0x4C`.

> [!IMPORTANT]
> **Correction: `IsDormant` is `+0x38`, not `+0x34`.** The two functions positively identified as
> IsDormant overrides *by their own debug strings* — `PriorityListAI(%s)::IsDormant` at `0x00490560`
> and `SequenceAI(%s)::IsDormant` at `0x00492ea0` — both recurse into their children through vtable
> `+0x38` and both return a plain 0/1 boolean. `PriorityListAI::Update` likewise probes its focused
> child via `+0x38` to decide whether to keep focus.
>
> This also resolves the old doc's own unease about `IsDormant` "returning `this`". It doesn't. The
> `MOV EAX,ECX; RET` stub at `0x00470750` sits at `+0x34` and belongs to a *different* virtual — most
> plausibly a default-true predicate (non-NULL `this` → truthy). Its identity is an open question;
> **do not label it IsDormant**.

### Method semantics

| Method | Description |
|--------|-------------|
| SetActive | Node became active in the tree. Guarded by the `+0x20` flag, so it fires once per activation. |
| SetInactive | Node was deactivated. |
| GotFocus | Node gained execution focus from its parent. Guarded by the `+0x21` flag. |
| LostFocus | Node lost focus (a higher-priority sibling took over, or the node went dormant). |
| Update | Main tick. Returns an UpdateStatus. Receives a **wall-clock deadline**, not a timestamp (see §3). |
| IsDormant | Whether this node is currently dormant. Containers answer by polling children. |

### UpdateStatus enum

The binary exposes **five** `ArtificialIntelligence_US_*` SWIG names — four states plus a count:

```c
enum UpdateStatus {
    US_ACTIVE       = 0,  // currently executing
    US_DORMANT      = 1,  // nothing to do → the AI manager UNREGISTERS AND DESTROYS this node
    US_DONE         = 2,  // completed or failed → posts event 0x800017
    US_INVALID      = 3,  // default return from the abstract base
    US_NUM_STATUSES = 4   // enum size (a count, not a state)
};
```

Name strings in `.rdata` (**Ghidra-only** — the corpus contains no `.rdata` string tables, so these
five addresses cannot be re-checked against `reference/decompiled/`):

| Value | Name | String address |
|-------|------|----------------|
| 0 | `ArtificialIntelligence_US_ACTIVE` | 0x00950914 |
| 1 | `ArtificialIntelligence_US_DORMANT` | 0x009508d0 |
| 2 | `ArtificialIntelligence_US_DONE` | 0x009508f4 |
| 3 | `ArtificialIntelligence_US_INVALID` | 0x009508c2 |
| 4 | `ArtificialIntelligence_US_NUM_STATUSES` | 0x0095088c |

The values `US_DORMANT = 1` and `US_DONE = 2` are independently corroborated by the branch structure
of `AIManager::UpdateAI` (§3). The BaseAI Update default returns 3, matching "abstract / should never
be called".

Exposed to Python as `App.ArtificialIntelligence.US_ACTIVE`, `US_DORMANT`, `US_DONE`, `US_INVALID`,
`US_NUM_STATUSES`.

### How the container Updates actually work

- **PlainAI::Update** (`0x0048d100`) — **throttled**. It re-enters the Python script only when the
  node's `nextUpdateTime` (`+0x3C`) has been reached on the *game* clock; otherwise it returns the
  status cached at `+0x30` without calling Python. On a real tick it calls the script's `Update`, then
  reschedules from the script's `GetNextUpdateTime`. This per-node throttle is the actual AI tick-rate
  mechanism (see §3) and was absent from the old doc.
- **PriorityListAI::Update** (`0x00490340`) — walks children in array order, skipping entries flagged
  dormant. It force-activates and focuses each candidate, then calls its Update. On **US_ACTIVE** it
  takes focus, **deactivates all remaining lower-priority siblings**, and returns ACTIVE. On
  **US_DORMANT** it marks that entry's dormant byte and moves on. On **US_DONE** it bumps a
  done-counter. Focus-stealing from the incumbent is mediated by the child's IsDormant (`+0x38`).
- **SequenceAI::Update** (`0x00492d00`) — advances a cursor through the child array. A child returning
  US_ACTIVE blocks the sequence (immediate ACTIVE return). US_DORMANT — or US_DONE with the
  double-check flag set — advances the cursor; wrapping decrements the loop counter at `+0x34`
  (**−1 = loop forever**). All children done → US_DONE.
- **RandomAI::Update** (`0x004917f0`) — if the current index is out of range it draws a new child from
  the un-tried byte array, then returns that child's status directly, clearing its try-flag and
  re-drawing on DORMANT/DONE.
- **PreprocessingAI::Update** (`0x0048ea30`) — runs **its own** `+0x58` preprocess step first, and the
  result gates the child: `0` → run the child's Update; `1` → return US_ACTIVE without running it;
  `2` → return US_DONE; anything else → US_DORMANT. A `+0x04` predicate on the child can bypass
  preprocessing entirely.
- **ConditionalAI** — see OQ2. No `Update` override is discoverable in the corpus; only SetActive
  (`0x00479670`), SetInactive (`0x00479710`) and LostFocus (`0x004797d0`), all of which drive a
  *condition-handler list* rather than a child-execution loop. The old doc's sentence "ConditionalAI's
  Update evaluates conditions before calling the contained child" is **unsupported** and has been
  demoted to an open question.

---

## 3. AI Tick Scheduling

> [!IMPORTANT]
> **Correction: these are not Ship methods.** `0x004721b0` and `0x004722d0` belong to a **global AI
> manager singleton**, not to `Ship`. There is no `ship+0xNN → AI*` field anywhere in this pipeline.
> The ship→AI direction is resolved the other way round: the AI node stores its owner's *object ID* at
> `+0x04` and looks the owner up in the global object registry on demand.

### The AI manager

The singleton's fields (base derived at ≈`0x009817A8`; the corpus reaches the same two fields both as
`this+0x18`/`this+0x1C` and as the globals `DAT_009817C0`/`DAT_009817C4`, which pins it):

| Offset | Field |
|--------|-------|
| +0x04 | array of AI-entry pointers |
| +0x08 | capacity |
| +0x0C | array high-water count |
| +0x10 | live entry count |
| +0x18 | the AI currently being ticked (re-entrancy guard) |
| +0x1C | deferred-delete flag |
| +0x20 | last-tick real-time stamp |

Registration entries are **12 bytes**: AI node pointer, an enabled byte (init 1), a mode byte, an
"already ticked this pass" byte, and a float clock stamp (init −1.0).

| Function | Address | Role |
|----------|---------|------|
| `AIManager::Tick` | 0x004721b0 | per-frame entry point: budget + round-robin |
| `AIManager::UpdateAI` | 0x004722d0 | ticks one entry, dispatches the return status |
| `AIManager::EveryFrameUpdatePass` | 0x00472660 | updates the privileged every-frame AIs |
| `AIManager::AddAI` | 0x004726e0 | allocates an entry, returns the AI's **ID** (not a pointer) |
| `AIManager::RemoveAI` | 0x00472810 | posts event `0x800016`, tears down, destroys the node |
| `AIManager::RemoveAllAI` | 0x00472a10 | |
| `AIManager::RemoveAIForObject` | 0x004729c0 | called before assigning a new AI to an object |
| `AIManager::FindAIForObject` | 0x00472a40 | |

### Two-tier scheduling

`AIManager::Tick` runs off the **real-time** clock at `DAT_0099c6bc` (the same global TGWinsockNetwork
uses for peer timeouts) — *not* the game clock. Each frame it:

1. Calls `EveryFrameUpdatePass`, which asks each AI a vtable `+0x50` predicate and updates every AI
   that answers true — **unconditionally, every frame**, marking them as already-ticked.
2. Computes a budget of `N = ftol(elapsed × rate)` entries, floored at 1, clamped by the live count
   minus those already updated in step 1. (The rate constant is lost in the decompiler's `__ftol()`
   with no visible argument; the elapsed-scaled, min-1 *shape* is unambiguous. See OQ3.)
3. Round-robins: picks the first entry not yet ticked this pass, marks it, and ticks it. When a pass
   exhausts eligible entries, the epoch resets.

So privileged AIs run every frame *and consume the budget everyone else shares*.

### Interruptible AI: the 10 ms deadline

`AIManager::UpdateAI` does **not** pass a timestamp to `Update`. It passes
`hi-res now + 0.01` — a **wall-clock deadline**. In the tree-walk branch, after every 7 children
processed, the code re-reads the hi-res timer and **aborts the walk** if the deadline has passed,
leaving a resume flag on the entry so the walk continues on a later tick. A completed walk posts event
`0x800024`. This is the engine's AI time-slicing mechanism and was entirely missing from the old doc.

### Return-status dispatch

`AIManager::UpdateAI` calls the root node's `Update` through vtable `+0x30`, then:

- **`US_DORMANT` (1)** → LostFocus (`+0x2C`), **then** SetInactive (`+0x24`) — note the order, the old
  doc had it backwards — **and then `RemoveAI`**. A dormant return does **not** merely park the node:
  it unregisters it, posts event `0x800016`, and invokes its deleting destructor (deferred if the node
  is the one currently in flight). This is a material behavioral fact for OpenBC.
- **`US_DONE` (2)** → allocates a 0x2C-byte TGEvent (vtable `0x0088b5c8`), sets type **`0x800017`**,
  attaches the owning object as the source, writes the **AI's ID** (node `+0x24`) into the event, and
  posts it via `0x006da2a0`. It also stamps the entry's clock field.
- **Anything else** (incl. US_ACTIVE and US_INVALID) → stamp the clock, exit.

Two gates the old doc omitted: the tick is skipped entirely if the owner-object lookup returns NULL,
and skipped if the entry's mode byte is set while its enabled byte is clear (a one-shot/disabled combination).

**AI lifecycle events** — all three are 0x2C-byte events with the AI's ID as payload:

| Event | Meaning | Posted by |
|-------|---------|-----------|
| `0x800016` | AI removed | `AIManager::RemoveAI` |
| `0x800017` | AI reported US_DONE | `AIManager::UpdateAI` |
| `0x800024` | tree walk completed | `AIManager::UpdateAI` |

### Where the tick rate actually comes from

The old doc was right that scripts control their own rate, but pointed at the wrong mechanism. The
manager's per-entry float is written but **never read** — it is a vestigial/diagnostic stamp.

The real next-update timestamp lives **on the AI node at `+0x3C`**, and the logic is in
`PlainAI::Update` (`0x0048d100`), expressed in **game** time (`DAT_009a09d0+0x90`):

- If `nextUpdateTime <= gameTime`, call the script's `Update`.
- If that call did not return US_DORMANT, set `nextUpdateTime = gameTime + GetNextUpdateTime()`.
- Otherwise, return the cached status from `+0x30` without touching Python.
- `Reset` zeroes `nextUpdateTime`, forcing an update on the next tick.

**There is no default interval in C++.** The bridge (`0x0048d320`) returns `0.0` if the Python call
fails, which sets `nextUpdateTime = now` and makes the AI run every tick. Shipped examples:
`CircleObject` returns 0.5 s; `Intercept` returns 0.4 ± 0.2 s (randomized to desynchronize ships).

Note the **clock asymmetry**: the manager paces itself off *real* time while the per-AI throttle is
expressed in *game* time. Freezing the game clock stops scripted AI from thinking while the scheduler
keeps round-robining. There is no explicit pause flag, no dead-ship check and no cloak check anywhere
in the scheduler — pausing is achieved indirectly, through the clock.

### Call site

`AIManager::Tick` has exactly **one** caller in the entire corpus: the per-frame game update at
`0x0043b4f0`, which in order advances the clock object, pumps the event manager, **ticks AI**, then
runs the save/pickle step and the remaining frame passes. `AIManager::Tick`'s own caller is reached
through a vtable and is not textually present in the corpus.

The debug string `"Ship(%s)::UpdateAI"` (`0x008db15c`) is a **profiler scope label**, not an error
path — it is pushed via `0x00474540`, which early-outs unless the profiler-enabled global
`DAT_00981adc` is set. Its siblings in the same family are `"Building..."` (`0x008db150`, the
tree-build branch) and `"PlainAI(%s)::Update"` (`0x008dbad0`).

---

## 4. Python/C++ Bridge

### The pCodeAI handle

Every Python AI script holds a `pCodeAI` reference to its C++ AI object. **It gets there by two
different routes, and the old doc conflated them:**

- **PlainAI** — `PlainAI::SetScriptModule` (`0x0048cd50`) prefixes the caller-supplied module name with
  the literal `"AI.PlainAI."` (`0x008dbab8`), imports it, and **constructs the Python class passing the
  SWIG pointer as a constructor argument**. That is why every shipped PlainAI script's `__init__` takes
  a `pCodeAI` parameter.
- **PreprocessingAI** — `PreprocessingAI::SetPreprocessingMethod` (`0x0048e400`) binds the C++ object to
  an **already-existing** Python instance by *writing the `pCodeAI` attribute onto it*. This is the
  only place the `pCodeAI` string (`0x008dbb74`) is used, which is why it has a single occurrence.

The PreprocessingAI bind path does three further things the old doc missed. It probes the instance for
**seven optional Python methods** — `Activate`, `Deactivate`, `GetNextUpdateTime`, `Reset`, `GotFocus`,
`LostFocus`, `GetStatusInfo` — caching each presence result as a byte at `+0x30..+0x36` (this is the
"does the script implement it" table that `StopCallingActivate` manually overrides). It stores the
method-name string. And it calls an undocumented post-bind hook, **`CodeAISet()`** (string at
`0x008dbb68`), on the instance if it exists — the trigger for the CodeAI swap described in §1.

### SWIG API surface

The old doc listed roughly a third of the real API and misclassified several entries. The complete
surface, with wrapper addresses:

**ArtificialIntelligence** (abstract base — no `Create`): `GetObject` `0x00603cd0`, `GetShip`
`0x00603d40`, `LogAITree` `0x00603db0`, `IsActive` `0x00603e60`, `HasFocus` `0x00603ee0`, `Pause`
`0x00603f60`, `Unpause` `0x00603fd0`, `IsPaused` `0x00604040`, `SetInterruptable` `0x006040c0`,
`IsInterruptable` `0x00604140`, `Reset` `0x006041c0`, `GetID` `0x00604230`, `GetName` `0x00604290`.

**PlainAI**: `Create` `0x00604300`, `SetScriptModule` `0x00604430`, `StopCallingActivate` `0x006044f0`.

**ConditionalAI**: `Create` `0x00605580`, `SetContainedAI` `0x006056b0`, `GetContainedAI` `0x00605750`.
Its SWIG ancestry is declared as `ArtificialIntelligence -> TGConditionHandler` — it multiply-inherits
the condition-handler interface, matching the second vtable pointer at `+0x28`.

**PriorityListAI**: `Create` `0x00604560`, `AddAI` `0x00604690` (third arg is the priority),
`RemoveAIByPriority` `0x00604740`, `RemoveAI` `0x006047c0`.

**RandomAI**: `Create` `0x00604e30`, `AddAI` `0x00604f60`. (Only two methods — the Random node is
thinner than its prominence suggests.)

**SequenceAI** (the richest node): `Create` `0x00604860`, `SetLoopCount` `0x00604990`, `GetLoopCount`
`0x00604a10`, `SetResetIfInterrupted` `0x00604a70`, `SetDoubleCheckAllDone` `0x00604af0`,
`SetSkipDormant` `0x00604b70`, `AddAI` `0x00604bf0`, `RemoveAI` `0x00604c90`, `RemoveAIByIndex`
`0x00604d30`, `GetAI` `0x00604db0`.

**PreprocessingAI**: `Create` `0x00605000`, `Cast` `0x00605130`, `SetPreprocessingMethod` `0x006051a0`,
`GetPreprocessingInstance` `0x00605290`, `SetContainedAI` `0x00605300`, `GetContainedAI` `0x006053a0`,
`ForceUpdate` `0x00605410`, `ForceDormantStatus` `0x00605480`, `ForceStatusChange` `0x00605500`.

**BuilderAI**: `Create` `0x00606900`, `AddAIBlock` `0x00606a80`, `AddDependency` `0x00606b90`.

**OptimizedFireScript** (CodeAI): `AddWeaponSystem` `0x006064b0`, `RemoveAllWeaponSystems` `0x00606550`,
`SetEnabled` `0x006065c0`, `HasSubsystemTargets` `0x00606640`, `IgnoreSubsystemTargets` `0x006066c0`,
`RestoreSubsystemTargets` `0x00606730`, `SetTarget` `0x006067a0`.
**OptimizedSelectTarget** (CodeAI): `AddSetTargetTree` `0x00606860`.

**ConditionScript**: `Create` `0x0047c020`, `Cast` `0x006057c0`, `SetActive` `0x00605830`,
`SetInactive` `0x006058a0`. Its SWIG ancestry is `TGCondition -> TGObject` — it is **not** an AI class.

### Hand-registered methods (not SWIG)

A block in the app-init function attaches ~35 additional methods to the SWIG shadow classes at runtime
via a bridge helper at `0x006f9bc0`. These are callable from Python exactly like SWIG methods but do
not appear in the SWIG method tables — a distinction that matters if you are enumerating the API by
walking `PyMethodDef` arrays.

| Method | Class | C++ target |
|--------|-------|-----------|
| `RegisterExternalFunction` | ArtificialIntelligence | 0x00470b40 |
| `UnregisterExternalFunction` | ArtificialIntelligence | 0x00470ca0 |
| `CallExternalFunction` | ArtificialIntelligence | 0x00470d40 |
| `GetAllAIsInTree` | ArtificialIntelligence | 0x00470e20 |
| `GetFocusAIs` | ArtificialIntelligence | 0x00470f70 |
| `GetScriptInstance` / `SetScriptInstance` | PlainAI | 0x0048d5e0 / 0x0048cf20 |
| `SetEvaluationFunction` | ConditionalAI | 0x00479c00 |
| `AddDependencyObject` | BuilderAI | 0x00477a30 |
| `GetConditionScript` | ConditionScript | 0x0047c2d0 |

`RegisterExternalFunctions` (**plural**) does not exist in the binary at all. It is a Python-side
convention: condition scripts define a method of that name which the framework calls to register their
individual external functions. Listing it as a binding was an error.

### Object accessors [corrected]

| Accessor | C++ | Lookup | Class-category gate |
|----------|-----|--------|--------------------|
| `GetObject` | **0x00470a30** | FindByObjectID(0, `this+0x04`) via `0x0059fc60` | **0x8006** |
| `GetShip` | **0x00470a40** | FindByObjectID(0, `this+0x04`) via `0x005ab5a0` | **0x8008** (ShipClass) |

The old doc attributed `0x00470a30` to `GetShip`. It is `GetObject`. The two are distinct 16-byte tail
calls into two different per-class `FindByObjectID` templates, distinguished by the class-category they
`IsA`-check the hit against, and each is called by its own SWIG wrapper. Both hash the ID into the
global object registry (`DAT_0099a67c`), walk the bucket chain, and return NULL if the category does
not match. The doc was right that `this+0x04` holds an **object ID, not a pointer**.

### Script lifecycle

1. **Creation** — `App.PlainAI_Create(pShip, "<node name>")` allocates the C++ node, then
   `.SetScriptModule("<module>")` imports the behavior script and constructs it with the `pCodeAI`
   pointer. Note the second `Create` argument is a **node label**, not the script name; they are often
   identical, which hides the distinction.
2. **Configuration** — Python calls the script's own setup methods.
3. **Activation** — `Activate()` on entering the tree (skippable via `StopCallingActivate`).
4. **Update loop** — `Update()` each AI tick, subject to the `GetNextUpdateTime` throttle.
5. **Deactivation** — `LostFocus()` on interruption, `SetInactive()` on removal. Remember that
   returning US_DORMANT from the *root* causes the manager to destroy the node outright.

---

## 5. Save/Load

> [!NOTE]
> **This section was previously filed under the Python bridge and framed as AI-specific. It is not.**
> `0x006f9fb0` and `0x006fa020` are **general save-game machinery**. They are also called from a SWIG
> save entry point with no AI involvement. The association arose because the frame loop invokes the
> save step (`0x00443ac0`) immediately after the AI tick.

AI state rides along in the general save-game pickle rather than having its own serializer:

| Function | Address | Role |
|----------|---------|------|
| `SaveGame::InitPickler` | 0x006f9fb0 | Constructs a `cPickle.Pickler` (idempotent — early-outs if the pickler global is already set) |
| `SaveGame::FlushPickler` | 0x006fa020 | Invokes the pickler, calls `getvalue`, releases it, pushes the resulting string back through the caller's vtable |

Both are called from the frame-loop save step (`0x00443ac0`) and from an unrelated non-AI save path.

On the Python side, AI scripts participate through the standard pickle protocol: `__getstate__` returns
a `__dict__` copy with module references flattened to strings; `__setstate__` restores it and re-imports.
`FixCodeAI(pCodeAI)` re-binds the C++ pointer after load (it is a Python-side method name and does not
appear as a binary string). The C++ side supports this by saving and restoring the **global AI-ID
counter** (`DAT_008db134`) through vtable slots `+0x68`/`+0x6C`, so that IDs remain stable across a
save/load cycle.

---

## 6. AI Node Behaviors

### PlainAI (leaf nodes)

PlainAI wraps a Python behavior script; the C++ runtime calls its `Update()` on the throttled schedule
from §3, and the script drives the ship through SWIG calls.

**26 shipped PlainAI scripts** in `reference/scripts/AI/PlainAI/` (the old doc said 27 — that figure
counted `__init__.py` — and its table omitted `BaseAI`):

| Script | Behavior |
|--------|----------|
| BaseAI | Abstract base every PlainAI script subclasses. Flagged `NOTINLIST` for the AI editor. |
| CircleObject | Orbit a target, using fuzzy logic for distance/facing decisions |
| IntelligentCircleObject | CircleObject with shield-aware facing (turns a damaged shield away) |
| Intercept | Fly to a point ahead of a moving target; returns US_DONE on arrival. **No obstacle avoidance** — that is a separate PreprocessingAI layered on by callers. |
| Flee | Fly away from an object (not combat-scoped) |
| FollowObject | Follow a leader using a fuzzy near/mid/far × facing/leaving model |
| FollowThroughWarp | Follow a target through warp transitions between sets |
| FollowWaypoints | Follow a waypoint sequence with per-waypoint speed |
| GoForward | Fly straight ahead at configured speed |
| Stay | Hold position (zero throttle) |
| TorpedoRun | Single full-speed approach run, aborting when too close to fire usefully. **Does not fire** — its header says so explicitly; a PreprocessingAI must control weapons. |
| PhaserSweep | Turn to bring phasers to bear; falls back to simply facing the target if there is no good solution |
| StationaryAttack | Attack without moving (turret mode) |
| StarbaseAttack | **The AI that starbases themselves use** — attack all available targets with whatever weapons they have. (Not, as previously documented, an anti-starbase approach behavior.) `NOTINLIST`. |
| Ram | Ram the target **repeatedly** until one of the two ships is dead |
| Defensive | Keep the strongest shields toward the target **and stay out of its firing arcs** |
| ManeuverLoop | Execute a pre-defined maneuver pattern |
| MoveToObjectSide | Position on a specific side of the target |
| TurnToOrientation | Rotate to face a specific direction |
| Warp | Engage warp. The destination set is **optional** — with no set the ship warps out and disappears permanently. |
| SelfDestruct | AI-triggered self-destruct — destroys the hull subsystem directly (falls back to a delete flag for non-ships). Returns US_ACTIVE forever; never US_DONE. |
| TriggerEvent | Fire a game event |
| RunAction | Execute a timed action sequence |
| RunScript | Run an arbitrary Python script as an AI behavior |
| EvadeTorps | Evades **every torpedo in the world**, including ones with no chance of hitting. Its header says it should only be used under a ConditionalAI gate. |
| EvilShuttleDocking | Acts like a tractor beam: grabs the shuttle it controls and moves it in to dock with another object. (Not a "hostile approach".) |

None of these names appear as binary strings — the C++ side knows only the class names from §1.

### ConditionalAI

Holds one child AI plus a list of `ConditionScript` objects, and a Python evaluation function
(`SetEvaluationFunction`) that maps the condition results to an UpdateStatus. Its C++ side
multiply-inherits a condition-handler base, and its confirmed overrides are SetActive, SetInactive and
LostFocus — all of which register/unregister against the condition list. **How its Update is dispatched
is an open question (OQ2).**

### PriorityListAI, SequenceAI, RandomAI, PreprocessingAI

See §2 ("How the container Updates actually work") for the verified per-class Update semantics.

### BuilderAI

A meta-node extending PreprocessingAI, used by compound scripts to declaratively assemble large
behavior trees. The API is `BuilderAI_Create(pShip, name, moduleName)` followed by `AddAIBlock(block,
builderFuncName)`, `AddDependency(block, dependsOnBlock)` and `AddDependencyObject(block, varName,
value)`.

Four shipped scripts use it — **FedAttack, NonFedAttack, CloakAttack and CallDamageAI** (the old doc
named only the first two). The builder files are machine-generated by an internal "MakeBuilderAI" tool.
**FedAttack has 56 blocks, not the ~30 previously claimed.**

---

## 7. Compound AI Behaviors

**14 shipped Compound AI scripts** in `reference/scripts/AI/Compound/` (previously "15" — that counted
`__init__.py`; the table itself was complete):

| Script | Purpose |
|--------|---------|
| BasicAttack | Entry point: selects FedAttack / NonFedAttack / CloakAttackWrapper based on species and cloak |
| FedAttack | Federation attack — torpedo runs, phaser sweeps, shield management (**56 BuilderAI blocks**) |
| NonFedAttack | Non-Federation attack — more aggressive maneuvering |
| CloakAttack | Cloak → approach → decloak → alpha strike → recloak cycle |
| CloakAttackWrapper | Wraps CloakAttack with a fallback to a non-cloak attack |
| Defend | Protect a target ship — follow and engage attackers |
| DockWithStarbase | Full docking sequence (approach, dock, repair/rearm, undock) |
| UndockFromStarbase | Undocking sub-behavior |
| StarbaseAttack | Compound tree for starbase combat |
| ChainFollow | Follow a leader ship in formation |
| ChainFollowThroughWarp | Follow a leader through warp transitions |
| FollowThroughWarp | Follow a target through warp (simpler than ChainFollow) |
| TractorDockTargets | Tractor beam docking behavior |
| CallDamageAI | Switch to a damage-appropriate AI when hit |

**5 Compound Parts** (`AI/Compound/Parts/`, reused by multiple compounds): `EvadeTorps`, `ICOMove`,
`SweepPhasers`, `WarpBeforeDeath`, `NoSensorsEvasive`.

> [!NOTE]
> **The duplicate names are real, not a doc error.** `FollowThroughWarp` and `StarbaseAttack` exist as
> both a PlainAI leaf script *and* a Compound tree; `EvadeTorps` exists as both a PlainAI script and a
> Compound Part. Both copies of each are preloaded. They are different implementations under the same
> name in different packages.

### BasicAttack difficulty system [table replaced]

AI difficulty is a float clamped to 0.0–1.0, **defaulting to 0.5**. The `g_lFlagThresholds` table maps
a difficulty floor to a set of behavior flags to enable; lookup is first-match on
`difficulty >= floor`. **Explicitly-passed keywords always win** — the table only fills in flags the
caller left unset.

The old doc's table was wrong in three ways: `g_lAllFlags` has **19** flags (not 18), the threshold
table has **12** tiers (not 3), and difficulty 1.0 enables **12** of the 19 (not "all 18").

**The 19 flags**: `AvoidTorps`, `AggressivePulseWeapons`, `ChooseSubsystemTargets`,
`DisableBeforeDestroy`, `DisableOnly`, `DumbFireTorps`, `FollowTargetThroughWarp`, `FollowToSB12`,
`InaccurateTorps`, `NeverSitStill`, `PowerManagement`, `SmartPhasers`, `SmartShields`,
`SmartTorpSelection`, `SmartWeaponBalance`, `UseCloaking`, `UseRearTorps`, `UseSideArcs`,
`WarpOutBeforeDying`.

**The 12 tiers** (descending floors): 1.0, 0.7, 0.6, 0.5, 0.4, 0.35, 0.3, 0.25, 0.2, 0.1, 0.05, 0.0.

| Difficulty | Enabled flags |
|-----------|---------------|
| 1.0 | **12 flags**: UseRearTorps, UseSideArcs, SmartShields, ChooseSubsystemTargets, AvoidTorps, NeverSitStill, PowerManagement, SmartWeaponBalance, SmartPhasers, SmartTorpSelection, DisableBeforeDestroy, AggressivePulseWeapons |
| 0.5 | **8 flags**: UseRearTorps, UseSideArcs, SmartShields, ChooseSubsystemTargets, AvoidTorps, NeverSitStill, PowerManagement, SmartTorpSelection |
| 0.0 | InaccurateTorps + DumbFireTorps only |

**Seven flags are never auto-enabled by difficulty at any tier** and must be passed explicitly as
keywords: `DisableOnly`, `FollowTargetThroughWarp`, `FollowToSB12`, `UseCloaking`,
`WarpOutBeforeDying`, plus `InaccurateTorps` and `DumbFireTorps` (which appear only at the low tiers).
Two further keywords, `MaxFiringRange` (0.0–1000.0) and `HighPower`, appear in the AI-editor metadata
but are not members of `g_lAllFlags` and are untouched by the threshold table.

**Three difficulty presets** are confirmed — the prefix is chosen by the game's difficulty setting
(`Easy_`, no prefix, `Hard_`). The mechanism is all-or-nothing: if *any* key bearing the active prefix
is present in the keyword dict, every unprefixed flag *and* the `Difficulty` value are discarded and
replaced by the prefixed set; otherwise the unprefixed keys are used as-is.

`BasicAttack`'s dispatch is: cloak requested **and** the ship actually has a cloaking subsystem →
`CloakAttackWrapper`; else species within the Federation range → `FedAttack`; else `NonFedAttack`.

---

## 8. Fleet Commands

**5 shipped Fleet command scripts** (`reference/scripts/AI/Fleet/`):

| Command | Wraps | Notes |
|---------|-------|-------|
| DefendTarget | `Compound.Defend` | |
| DestroyTarget | `Compound.BasicAttack` | |
| DisableTarget | `Compound.BasicAttack` | passes `DisableOnly=1`, **`Difficulty=1.0`**, and a target-subsystem list |
| HelpMe | `Compound.Defend` | same core AI as DefendTarget, aimed at the player |
| DockStarbase | `Compound.DockWithStarbase` | takes an extra action parameter plus keyword args |

**Correction:** the claim that *each* command wraps its core AI in a ConditionalAI checking
`ConditionAllInSameSet` holds for **four of the five**. `DockStarbase` has no ConditionScript or
ConditionalAI at all.

---

## 9. Player AI

**28 Player AI scripts** (`reference/scripts/AI/Player/` — the old doc said 26). These are full
behavior trees that auto-pilot the player's ship when the human issues a high-level order from the
tactical UI.

| Category | Count | Scripts |
|----------|-------|---------|
| Destroy | 10 | DestroyFreely, DestroyFreelyClose, DestroyFreelyMaintain, DestroyFreelySeparate, DestroyFore, DestroyForeClose, DestroyAft, DestroyAftSeparate, DestroyFromSide, DestroyFaceSide |
| Disable | 10 | exact mirror of the Destroy names |
| Movement | 6 | FlyForward, InterceptTarget, OrbitPlanet, PlayerWarp, Stay, StaySelectTarget |
| Defense | 2 | Defense, DefenseNoTarget |

> [!IMPORTANT]
> **Correction: the Disable variants do not use `DisableOnly=1`.** No Player script references that
> flag — it is used only by `AI/Fleet/DisableTarget.py`. Player AI scripts are **hand-built trees of
> PlainAI / ConditionalAI / PriorityListAI nodes**, not BasicAttack wrappers. The Destroy→Disable delta
> is (a) a target-subsystem priority list fed to a Fire preprocessor — impulse engines (priority 2),
> warp engines (2), weapons (1) — and (b) movement tuning, e.g. a lower perpendicular-movement speed
> factor on the torpedo run.

---

## 10. Condition System

**33 shipped condition scripts** (`reference/scripts/Conditions/` — the old doc said 36), used by
ConditionalAI nodes.

Created via `App.ConditionScript_Create(sModule, sClass, ...args)` — argument 1 is the dotted module
path, argument 2 is the class name inside that module (each condition file defines a class of the same
name), followed by variadic condition arguments. The wrapper (`0x0047c020`) enforces this: it requires
at least two arguments and rejects anything where the first two are not strings, raising the error
string at `0x008db388`.

**Undocumented C++ fast path:** before touching Python, `ConditionScript_Create` walks an internal
registry (`DAT_00981f94`) of built-in (module, class) → C++ factory entries. On a hit it constructs the
condition natively and **never instantiates a Python class at all**. On a miss it resolves the Python
class, builds an argument tuple, inserts a SWIG `ConditionScript` pointer at index 0, and forwards the
remaining arguments.

The full set: `ConditionAllInSameSet`, `ConditionAnyInSameSet`, `ConditionAttacked`,
`ConditionAttackedBy`, `ConditionCriticalSystemBelow`, `ConditionDestroyed`, `ConditionDifficultyAt`,
`ConditionExists`, `ConditionFacingToward`, `ConditionFiringTractorBeam`, `ConditionFlagSet`,
`ConditionInLineOfSight`, `ConditionInNebula`, `ConditionInPhaserFiringArc`, `ConditionInRange`,
`ConditionInSet`, `ConditionIncomingTorps`, `ConditionMissionEvent`, `ConditionPlayerOrbitting`,
`ConditionPowerBelow`, `ConditionPulseReady`, `ConditionReachedWaypoint`, `ConditionShipDisabled`,
`ConditionSingleShieldBelow`, `ConditionSystemBelow`, `ConditionSystemDestroyed`,
`ConditionSystemDisabled`, `ConditionTimer`, `ConditionTorpsReady`, `ConditionUsingWeapon`,
`ConditionWarpingToMission`, `ConditionWarpingToSet`, and one member that breaks the naming convention:
**`FriendliesInPlayerSetStronger`**.

---

## 11. AI Preloading

`AI.Setup.GameInit()` is invoked from C++ at `0x00504f10`. The two string literals `"AI.Setup"`
(`0x008e1994`) and `"GameInit"` (`0x008e19a0`) sit adjacent in `.rdata`, with back-to-back DATA xrefs
from `0x00504f36` and `0x00504f3b`.

`GameInit` is the **only** function in `AI/Setup.py`. It imports each module inside a `try`/`except`,
collects the failures, and raises an `ImportError` naming them if any failed.

> [!IMPORTANT]
> **Correction: it preloads 111 modules, not 73.** The old breakdown (27 + 15 + 5 + 5 + 36) summed to
> 88 rather than 73 *and* omitted the entire Player AI group.

| Group | Preloaded | On disk |
|-------|-----------|---------|
| `AI.Preprocessors` | 1 | 1 |
| `AI.Compound` | 14 | 14 |
| `AI.Compound.Parts` | 5 | 5 |
| `AI.PlainAI` | 26 | 26 |
| `AI.Fleet` | **4** | **5** |
| `AI.Player` | 28 | 28 |
| `Conditions` | 33 | 33 |
| **Total** | **111** | 112 |

`AI.Fleet.DockStarbase` is the **single** shipped AI module not preloaded. The old doc's "no
DockStarbase — likely intentional omission" note was attached to the Conditions bullet, where it made
no sense; the observation itself is correct, it just belongs here. Conditions has no omissions.

### The preload/multiplayer anomaly

`0x00504f10` is the **GameInit opcode 0x01 handler** — it is reached only from the MultiplayerWindow
dispatcher (`0x00504c10`) on a game-start message, and its body constructs the MultiplayerGame object.
CLAUDE.md's naming (opcode 0x01 handler) and this doc's naming (CreateMultiplayerGame) describe the
same code from the dispatch side and the body side respectively; there is no conflict.

But that means:

- `"AI.Setup"` has **exactly one string xref in the entire binary**, on the multiplayer game-creation path.
- **No single-player C++ path invokes the preload.** Single-player missions import their AI modules directly.
- Nothing in the shipped Python calls `GameInit` either.
- Yet stock multiplayer ships with **no AI opponents at all** (§12).

So the engine preloads the entire AI catalog exclusively in the one game mode that never uses it. The
most plausible reading is that the preload was a hitch-avoidance measure for a multiplayer AI feature
that did not ship, leaving the call site vestigial. That is a design-intent question rather than a
resolved fact, and it is recorded here as an anomaly rather than smoothed over.

---

## 12. Fuzzy Logic

`CircleObject` and `FollowObject` use `App.FuzzyLogic()` for distance/facing decisions. The old doc's
three addresses (`0x009232c0`, `0x009232dc`, `0x009232fc`) were **string-table addresses, not code**,
and were drawn from a different string region than the SWIG method-name strings actually used by these
wrappers. The real functions:

| Python (`App.*`) | SWIG wrapper | C++ impl | Behavior |
|------------------|--------------|----------|----------|
| `FuzzyLogic()` | 0x00605b40 | 0x0047cd10 | ctor — zeroes three fields |
| `SetMaxRules(n)` | 0x00605c10 | 0x0047cd30 | sets capacity, allocates `n × 16` bytes |
| `GetMaxRules()` | 0x00605c90 | — | |
| `AddRule(inSet, outSet, conf)` | 0x00605cf0 | 0x0047cd50 | appends a 16-byte rule; returns its index, or −1 at capacity |
| `GetRule(&a, &b, &c, idx)` | 0x00605d80 | 0x0047cdb0 | |
| `RemoveRule(idx)` | 0x00605ea0 | 0x0047cdf0 | **swap-remove** — copies the last rule over `idx`. **Rule indices are not stable across removal.** |
| `SetRuleConfidence(idx, f)` | 0x00605f20 | 0x0047ce30 | |
| `SetPercentageInSet(set, f)` | 0x00605fb0 | 0x0047d070 | writes the percentage on every rule whose **input** set matches |
| `GetResultBySet(set)` | 0x00606040 | 0x0047d0b0 | sums over every rule whose **output** set matches |
| `FuzzyLogic_BreakIntoSets(x, bounds)` | — | 0x0047ce60 | module-level fuzzifier (no `self`) |

**Layout:** the FuzzyLogic object is **12 bytes** (maxRules, ruleCount, rule array pointer). A rule is
**16 bytes**: input set ID, output set ID, confidence (float), and current percentage-in-set (float —
runtime scratch, zeroed on `AddRule`).

**What it actually computes.** The "rules" are literally weighted edges `inputSet --confidence-->
outputSet`. A script fuzzifies its inputs and pushes the memberships in with `SetPercentageInSet`;
`GetResultBySet(outSet)` then returns the **unnormalized weighted sum** of `confidence × percentage`
over every edge targeting that output set. There is **no defuzzification, no centroid, no
normalization and no clamping** — the old doc's "the output is a blended speed/turn command" was doing
a lot of unearned work. All blending is done in Python by the calling script, which compares the raw
sums against each other.

**`BreakIntoSets(value, boundaries)`** is the fuzzifier and is the most interesting undocumented piece.
Given a scalar and an ascending list of boundary points, it returns a new list of memberships: below
the first boundary → full membership in set 0; above the last → full membership in the last set;
otherwise it finds the bracketing pair and splits membership linearly between them (`t` and `1−t`),
zeroing everything else. Classic linear/triangular fuzzification.

`CircleObject`'s use of it — 4 input sets (far-facing-away, far-facing-toward, near-facing-good,
near-facing-bad) and 4 output sets (stop-turn-toward, fast-turn-toward, stop-turn-side,
fast-turn-side) — is confirmed. Other AI scripts use simpler threshold logic.

---

## 13. Multiplayer Relevance

**Stock multiplayer has no AI opponents.** AI is single-player/campaign only in the shipped game: no
bot system, no AI-controlled ships in MP matches, no fleet-command network synchronization.

The AI system is entirely client-local — the AI manager's tick runs only on the machine that owns the
ship. In single-player, all ships are local. For future MP AI (OpenBC #158), AI state would need
replication, or AI decisions would need to be server-authoritative.

Confirmed structurally: a sweep of the multiplayer, netfile and TGNetwork sources for **any** of the
eight AI vtable addresses, or for the AI manager's tick functions, returns **zero hits**. The only
references to the BaseAI vtable anywhere in the corpus are the three constructor/destructor stores in
the game-object sources. Nothing in the networking or MP-dispatch layer touches AI. The AI system is
hooked from the per-frame game update, not from any multiplayer dispatcher.

(Caveat: this proves no *direct* coupling. AI could in principle be driven indirectly through Python
event handlers, which the corpus cannot rule out. See also the preload anomaly in §11 — the one place
the engine's AI and multiplayer paths do touch.)

---

## Open Questions

**OQ1 — Identity of the internal base class providing BaseAI vtable slots `+0x00..+0x1C`**

| Byte offset | Target | Note |
|-------------|--------|------|
| +0x00 | 0x004707b0 | deleting destructor |
| +0x04 | 0x004706c0 | `char`-returning predicate, queried on children by container Updates |
| +0x08 | 0x004706d0 | |
| +0x0C | 0x004706e0 | get blocks/children (BuilderAI path) |
| +0x10 | 0x004706f0 | |
| +0x14 | 0x00470aa0 | hashtable-insert (verified via disasm) |
| +0x18 | 0x00470bd0 | |
| +0x1C | 0x00470d30 | |

The embedded 37-bucket hash table at `this+0x10`, plus the global registry at `DAT_009816a0` /
`DAT_009816ac` / `DAT_009816a4` with its ID counter at `DAT_008db134`, suggest a Totally Games
scripted-object base distinct from `NiObject`, with slot `+0x14`'s hashtable-insert serving a
global-registry self-registration pattern. Not load-bearing for AI semantics.

**OQ2 — Does ConditionalAI override `Update` at all?**

No `ConditionalAI(%s)::Update` debug string exists, and no function in ConditionalAI's address range
dispatches a child's `+0x30`. Its only evidenced overrides drive the condition-handler list. Either it
inherits the BaseAI `US_INVALID` default (which would make the node useless as documented), or its
Update lives somewhere the corpus does not attribute to it. **Requires reading the vtable image at
`0x0088bc84` directly in Ghidra.** Until then, treat §6's ConditionalAI description as the *intended*
design rather than a verified one.

**OQ3 — The AI tick rate constant**

`AIManager::Tick`'s per-frame budget is `ftol(elapsed × rate)`, but the multiplier is lost in the
decompiler's `__ftol()` intrinsic. The actual AI-updates-per-second rate, and which field holds it,
need a disassembly read.

**OQ4 — What is vtable `+0x50`, and what do its arguments 9 and 0xC mean?**

This predicate decides which AIs are updated *every frame* rather than round-robined — a meaningful
performance and behavior distinction. It is called with 9 by the scheduler's epoch-reset loop and 0xC
by the tree-walk filter.

**OQ5 — What is vtable `+0x34`?**

Previously mislabeled IsDormant. Its default returns `this` (truthy), which reads like a default-true
predicate, but its identity is unconfirmed.

---

## Related Documents

- [ship-navigation.md](ship-navigation.md) — Ship movement/targeting functions that AI scripts call
- [damage-system.md](damage-system.md) — Damage pipeline that AI combat behaviors interact with
- [weapon-firing-mechanics.md](weapon-firing-mechanics.md) — Weapon systems controlled by the FireScript preprocessor
- [cloaking-state-machine.md](cloaking-state-machine.md) — Cloak states used by the CloakAttack compound AI
- [self-destruct-pipeline.md](self-destruct-pipeline.md) — Self-destruct path (AI uses a different entry point)
- [../engine/event-system-architecture.md](../engine/event-system-architecture.md) — Events `0x800016` / `0x800017` / `0x800024` posted by the AI manager
- [../engine/rtti-class-catalog.md](../engine/rtti-class-catalog.md) — AI classes (no NiRTTI registration; RTTI-like presence via debug strings + AllocAndConstruct + vtables). **Needs updating: the 5 CodeAI classes in §1 are not currently catalogued.**
