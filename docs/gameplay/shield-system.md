> [docs](../README.md) / [gameplay](README.md) / shield-system.md

---
title: Bridge Commander Shield System — RE Analysis
type: reference + explanation
audience: re-engineer
validated: 2026-07-14
methodology: FUNCTION_DOC_WORKFLOW_V5 (independent re-audit of the 2026-07-13 corrective pass)
binary:
  name: stbc.exe
  size: 6182400
  base: 0x00400000
status: partial
evidence:
  - claim: "ShieldClass vtable 0x00892f34, instance size 0x15C, RTTI type ID 0x8028; ancestor chain ShieldClass -> PoweredSubsystem -> ShipSubsystem -> TGEventHandlerObject -> TGTemplatedAttrObject -> TGAttrObject -> TGObject"
    address: 0x00892f34
    function: null
    confidence: high
    note: "Size 0x15C confirmed twice (scalar-deleting dtor free size; SWIG Create allocation). Type ID 0x8028 confirmed via the class Cast thunk at 0x00569fd0 and the RTTI registration in 02_utopia_app.c. Ancestor chain from the SWIG wrapper comment."
  - claim: "ShieldProperty is a DIFFERENT class from the one the pre-2026-07-13 doc described: instance size 0x90, only four SWIG-exposed data fields (ShieldGlowColor +0x4C, ShieldGlowDecay +0x5C, MaxShields +0x60[6], ShieldChargePerSecond +0x78[6]). Its vtable address is NOT recoverable from the corpus."
    address: null
    function: null
    confidence: high
    note: "C1. Size 0x90 from the SWIG ShieldProperty allocator. 0x90 is REQUIRED: chargePerSecond[5] sits at +0x8C and would overflow the 0x88 the old doc claimed. SWIG table in 08_ai_pathfinding.c."
  - claim: "Vtable 0x00892fc4 / ctor 0x0056b970 / size 0x88 belong to ShipSubsystem, NOT ShieldProperty. The old doc's entire ShieldProperty layout table was read off the ShipSubsystem instance ctor."
    address: 0x0056b970
    function: ShipSubsystem__ctor
    confidence: high
    note: "C1. Sibling methods of that vtable are GetMaxCondition (0x0056c310), IsDisabled (0x0056c350), SetCondition (0x0056c470) — all ShipSubsystem, all SWIG-confirmed."
  - claim: "Shield facing HP (ShieldClass+0xA8, float[6]) is written by exactly four functions corpus-wide: the ctor, BoostShield (0x0056a420), SetCurShields (0x0056a5c0), and RedistributeShields (0x0056a9c0). SetCurShields has exactly two callers: the splash-damage routine 0x00593c10 and its own SWIG wrapper."
    address: 0x0056a5c0
    function: ShieldClass__SetCurShields
    confidence: high
    note: "C2 — the load-bearing finding. Exhaustive enumeration of every +0xA8+i*4 access across all 19 corpus files. No weapon, beam, torpedo, or collision code reaches shield facing HP anywhere in the corpus."
  - claim: "0x00593c10 is DamageableObject::ApplySplashDamage — the ship-death explosion AoE. Sole caller is the death tick at 0x00592c00. It applies a LINEAR distance falloff (1 - dist/splashRadius) before the per-facing split."
    address: 0x00593c10
    function: DamageableObject__ApplySplashDamage
    confidence: high
    note: "C3. Identity settled by the SWIG SetSplashDamage accessor, which writes the same two fields (+0x154 damage, +0x158 radius) this function gates on. The linear falloff is absent from every prior revision."
  - claim: "Splash damage splits evenly across all six facings (x 1/6), clamps each facing independently against its own current HP, and routes the unabsorbed remainder to the subsystem-condition funnel at 0x005afd70. It does NOT compute a facing."
    address: 0x00593c10
    function: DamageableObject__ApplySplashDamage
    confidence: high
    note: "C2/C4. The only damage path in the corpus that touches curShields ignores facing geometry entirely."
  - claim: "GetShieldFacingFromRay (0x0056a690) has exactly ONE caller in the entire corpus: the AI attack-desirability heuristic at 0x00483940. It has no SWIG wrapper. No weapon or damage code calls it."
    address: 0x0056a690
    function: ShieldClass__GetShieldFacingFromRay
    confidence: high
    note: "C4. The heuristic scores 'which facing do I present to this target, and is it soft'. The old doc's framing ('when a weapon fires at a ship, the ray-to-facing calculation is...') is unsourced."
  - claim: "GetShieldFacingFromRay reads ellipsoid semi-axes at ship+0x24C/+0x250/+0x254 and an ellipsoid CENTRE offset at ship+0x258/+0x25C/+0x260 (the latter omitted by all prior revisions). Both live on the ship object, not on its NiNode. Returns -1 on miss."
    address: 0x0056a690
    function: ShieldClass__GetShieldFacingFromRay
    confidence: high
    note: "Producer at 0x005abac0 writes semi-axes as modelHalfExtent * sqrt(3) and centre from the bound centre with no sqrt(3) scaling."
  - claim: "The vector GetShieldFacingFromRay hands to NormalToFacing is a 2:1 blend, 2*hit + normalize(hit .* semiAxes) — NOT the ellipsoid surface normal. The true normal DIVIDES by the semi-axes where this code MULTIPLIES."
    address: 0x0056a690
    function: ShieldClass__GetShieldFacingFromRay
    confidence: high
    note: "C4. It is a cheap sector classifier, not a geometric normal, and it skews the opposite way from a true normal. See the geometry section."
  - claim: "0x004570d0 is a SEGMENT-sphere solver (roots rejected outside t in [0,1]), not an infinite-ray solver. Returns 0 on miss, writes near and far hit points."
    address: 0x004570d0
    function: null
    confidence: high
    note: "Called with the engine zero-vector global as centre and radius 1.0 — i.e. against the unit sphere after semi-axis normalization."
  - claim: "NormalToFacing (0x0056a8d0) — axis-aligned maximum-component test; input reordered {Y,Z,X,-Y,-Z,-X}; switch maps dominant index {0,1,2,3,4,5} to facing {0,2,5,1,3,4}"
    address: 0x0056a8d0
    function: ShieldClass__NormalToFacing
    confidence: high
    note: "Confirmed. Facing enum independently confirmed against the binary via the hardpoint EXPORTER in 09_multiplayer_game.c, which pairs each SetMaxShields facing constant with a fixed property offset."
  - claim: "BoostShield (0x0056a420) returns LEFTOVER POWER BUDGET, not HP overflow. Divisor is property NormalPowerPerSecond (+0x48) divided by 6. Its ONLY caller corpus-wide is its own SWIG wrapper — it is not part of any recharge loop."
    address: 0x0056a420
    function: ShieldClass__BoostShield
    confidence: high
    note: "C5. The return value has units of power: the excess HP is divided by an HP-per-power ratio to convert back. No shipped script calls it either."
  - claim: "ShieldProperty+0x48 is NormalPowerPerSecond (PoweredSubsystemProperty base). A SWIG accessor DOES exist (Get/SetNormalPowerPerSecond); every shipped hardpoint calls the setter."
    address: 0x005623d0
    function: PoweredSubsystem__GetNormalPowerWanted
    confidence: high
    note: "C6. NormalPowerWanted is a VIRTUAL METHOD (vtable +0x78) that returns property+0x48 only when the subsystem is on and not disabled, and 0.0 otherwise. Conflating the method with the field is what erased the real cloak mechanism."
  - claim: "SubsystemProperty+0x40 is DisabledPercentage, NOT 'currentPower'. 0x0056b960 is GetDisabledPercentage, not 'GetCurrentPower'. IsDisabled (0x0056c350) compares the instance's ConditionPercentage (+0x34) against it."
    address: 0x0056c350
    function: ShipSubsystem__IsDisabled
    confidence: high
    note: "C6. SWIG-confirmed on both the property getter and the instance predicate. There is no 'currentPower' field anywhere in the subsystem hierarchy."
  - claim: "PoweredSubsystem+0x9C is IsOn (SWIG: PoweredSubsystem::IsOn), written by TurnOn (0x00562560) / TurnOff (0x00562630) and by a deserialization path — i.e. it is network-replicated. It is a base-class field, not a ShieldClass field."
    address: 0x00562560
    function: PoweredSubsystem__TurnOn
    confidence: high
    note: "C6. The old doc's 'isEnabled' label was invented. The deserialization writer at 0x00562830 establishes replication."
  - claim: "0x0056bde0 registers five CONDITION WATCHERS (threshold + direction), not timers, and is a ShipSubsystem base method, not shield code. Events 0x0080006D-0x00800071 are subsystem-condition notifications consumed by UI (DamageDisplay, WeaponsDisplay, STRepairButton)."
    address: 0x0056bde0
    function: ShipSubsystem__RearmConditionWatchers
    confidence: high
    note: "C7. There is no timer and no periodicity in the function. Its callers re-arm the watchers when the owning ship or property changes. 'ScheduleShieldEvents' does not exist."
  - claim: "ShieldClass registers exactly ONE event handler: 0x0080007B -> HandleSetShieldState, whose body is at 0x0056aae0 and is NOT decompiled in the corpus (bare LAB_ reference)."
    address: 0x0056aae0
    function: ShieldClass__HandleSetShieldState
    confidence: high
    note: "C7. Registration string 'ShieldClass::HandleSetShieldState' at 0x0056a1f0/0x0056a210. Everything about the handler's CONTENTS is unsourced."
  - claim: "Cloak engage schedules event 0x0080007B to the SHIELD object at delay 0 (on/off payload = bit 0 of event+0x19, cleared), and event 0x00800077 to the SHIP after a delay of the ShieldDelay global. Shields drop immediately; ShieldDelay gates the ship-facing cloak event."
    address: 0x0055f110
    function: CloakingSubsystem__SetCloakState
    confidence: medium
    note: "C8 — REVERSES the prior doc's causality. Confidence capped at medium because the 0x0080007B handler body (0x0056aae0) is not in the corpus, so the shield-off write itself is inferred from the event target and payload bit."
  - claim: "Cloak state at CloakingSubsystem+0xB0 takes values 0/1/2/3/4/5 (uncloaked / cloaking / cloaking / cloaked / decloaking / decloaking). +0xAC is IsCloaked, +0xAD is IsTryingToCloak, +0xB4 is a cloak PROGRESS TIMER in seconds."
    address: 0x0055f110
    function: null
    confidence: high
    note: "Predicates IsCloaking/IsDecloaking (SWIG) accept {1,2} and {4,5}. No corpus code writes 1 or 4. +0xB4 is divided by the CloakTime global to yield a 0..1 fraction — proving that global is a TIME, not a rate."
  - claim: "0x008e4e20 (ShieldDelay) and 0x008e4e1c (CloakTime) are true CLASS-LEVEL GLOBALS affecting every ship. Proof: their SWIG setters parse a bare float format string with no instance-pointer argument."
    address: 0x008e4e20
    function: null
    confidence: high
    note: "Contrast with every per-instance setter, which parses an object + value and resolves a pointer. 0x008e4e1c is CloakTime, not 'cloak rate'. No shipped hardpoint calls either setter, so both keep their binary defaults."
  - claim: "The .rdata float constants cited by prior revisions (0x0088bacc, 0x00888b54, 0x00888860, 0x008887a8, 0x00888b58, 0x00892fc0, 0x00888dbc) DO NOT EXIST as symbols anywhere in the corpus — Ghidra folded them to literals. Their VALUES are right where checkable; their ADDRESSES are uncorroborated."
    address: null
    function: null
    confidence: high
    note: "C9. Worse, 0x008887a8 sits 4 bytes ahead of a known vtable pointer, making a lone float there implausible; and 0x00892fc0 is vtable(0x00892fc4)-4, the MSVC RTTI complete-object-locator slot, not a float. Only 0x008e4e20 and 0x008e4e1c survive as real globals."
  - claim: "0x0056ae10 calls the PoweredSubsystem base WriteState, then writes six values via vtable[0x54], then a no-op trailer via vtable[0xd8]. Slot +0x54 is a BYTE write, so the payload is SIX BYTES, not integers. The source array is almost certainly a per-facing RATIO: round(curShields[i] / maxShields[i] * 255)."
    address: 0x0056AE10
    function: ShieldClass__WriteState
    confidence: medium
    note: "Prior revision declared this 'NOT determinable' and called the values 'integers'. Both are corrected. Evidence: docs/protocol/stateupdate-subsystem-wire-format.md byte-read the vtable (0x00892D00 + 0x70 = 0x0056D320, i.e. slot +0x70 IS WriteState) and established that slot +0x54 is a BYTE write. The ShipSubsystem base sibling at 0x0056D320 writes conditionPercentage * 255.0 as a byte (255.0f byte-verified there). The 0x60..0x78 induction range is a PROPERTY MaxShields coordinate; RedistributeShields reaches prop+0x60+i*4 from a pointer running over this+0xA8+i*4 (a -0x48 bias: 0x60 + 0x48 = 0xA8), so both arrays are in play — consistent with a ratio. MEDIUM confidence: the ratio form is inferred from the base-class idiom, not byte-read here."
  - claim: "The claim that shield IsOn state is network-replicated is NOT SUPPORTED by the function previously cited for it. 0x00562830 is the object-graph / TGSet loader (it reads the property pointer via stream vtable[+0x80] and NiAllocs the child array), NOT a per-tick network ReadState. The real ReadState (vtable slot +0x74) lies in an undecompiled gap."
    address: 0x00562830
    function: PoweredSubsystem__LoadFromStream_NOT_ReadState
    confidence: high
    note: "C-B (2026-07-14). The dedicated-server implication 'shield on/off state crosses the wire' may still be true via the base ReadState, but the evidence the doc cited for it is the wrong function. Downgraded to unverified rather than struck."
  - claim: "SHIPPED BUG CONFIRMED. GetOppositeShield (0x0056AAD0, SWIG-exposed via 0x006175E0) is `MOV EAX,[ESP+4]; DEC EAX; RET 4` in its entirety — it returns `facing - 1` where the pairing requires `facing ^ 1`. Correct only for odd indices; FRONT(0) returns -1 (NO_SHIELD), TOP(2) returns REAR, LEFT(4) returns BOTTOM. It is INERT in stock BC: no C++ caller (only the SWIG wrapper) and no shipped script calls it."
    address: 0x0056AAD0
    function: ShieldClass__GetOppositeShield
    confidence: high
    note: "C-D, ESCALATED TO CONFIRMED 2026-07-14 by raw PE disassembly — it is a shipped bug, not a Ghidra mis-render. Cautionary note: collision-shield-interaction.md had been citing this broken function as 'independent corroboration' of its (correct) facing table, i.e. reasoning from a defect. OpenBC must not replicate the bug silently. See OQ4c."
  - claim: "Corpus gaps in the ShieldClass block: 0x0056a220-0x0056a420, 0x0056aae0-0x0056acc0 (HandleSetShieldState), and 0x0056ae60-0x0056b830 (~2.5 KB, the largest). The per-tick recharge driver and the directed-hit shield absorption are not in the corpus and most plausibly live in these holes."
    address: null
    function: null
    confidence: high
    note: "C11. Stated as a gap, not filled with a reconstruction. The prior doc's claimed HandleSetShieldState range (0x0056a230..0x0056aad0) straddles eight functions that ARE in the corpus, and its claimed BoostShield xrefs (0x0056a2e6/0x0056a392) fall in a different hole than the handler it attributes them to — self-contradictory."
companions:
  - docs/gameplay/damage-system.md
  - docs/gameplay/combat-mechanics-re.md
  - docs/gameplay/power-system.md
  - docs/gameplay/cloaking-state-machine.md
  - docs/gameplay/collision-shield-interaction.md
  - docs/protocol/stateupdate-subsystem-wire-format.md
  - docs/engine/rtti-class-catalog.md
supersedes:
  - 2026-07-13
  - 2026-05-28
  - 2026-02-15
---

# Bridge Commander Shield System — Reverse Engineering Analysis

> [!CAUTION]
> **2026-07-14 — the weapon-vs-shield absorption routine has been FOUND, and it invalidates this doc's headline negative result.**
>
> This document (and `damage-system.md`) concluded that **shield facing HP is decremented by exactly one path in the corpus** — ship-death splash damage, with an even 1/6 split and no facing geometry — and that the "directed damage → shield zone" chain "does not exist."
>
> **It exists.** It was invisible because it lives in **`ShipClass::ApplyWeaponHit` (`0x005AED90`)** and **`ShipClass::TestHit` (`0x005AE730`)** — `.rdata`-vtable-only bodies with **no Ghidra function object and zero xrefs**, so they appear in no corpus grep and no xref search. Recovered by raw PE disassembly.
>
> The shipped weapon model, corrected:
> - Facings are **±X/±Y/±Z**, selected by the **dominant axis** of the hit point in ellipsoid-normalized space (`ShieldClass::GetFacingFromPoint`, `0x0056A8D0`). Fixed permutation, **no blending**.
> - **≥60% charge → absorbs 100%.** 10–60% → leaks, ramping linearly to **60% pass-through**. **<10% → the facing is not even ray-tested**, and the shot falls through to hull geometry.
> - The drain is `ShieldClass::SetCurShields` (`0x0056A5C0`), called from `0x005AEF75`.
>
> **Two distinct shield models ship side by side** — this weapon one, and the even 1/6 splash split this doc already describes (which remains correct *for splash*). Sections below that assert weapon damage cannot reach a facing are **superseded**. Full treatment: **[damage-vfx-rendering.md § 1.2](damage-vfx-rendering.md)**.

> [!NOTE]
> **2026-07-14 — the 2026-07-13 corrective pass was independently re-audited and it HELD.** A fresh agent re-derived the class identity, the object layout, both formulas, and the constant-strikes from scratch without reference to the corrections, and reached the same answers. That is the first clean re-derivation in this doc's history, and it is why the shield model below can be trusted in a way the weapon and AI docs' models could not.
>
> Six residual defects were found and are fixed inline: the `WriteState` payload is **six bytes, not integers** (and OQ4 is now largely answered); the "shield `IsOn` is network-replicated" claim rests on the **wrong function**; `ShipClass::GetShields` is a **direct field read**, not a subsystem walk; `GetOppositeShield` was **omitted entirely** and its body contradicts this doc's own facing table; the `NormalToFacing` REAR-unreachable caveat was wrongly downgraded to "probably an artifact"; and the ellipsoid producer applies **two node-scale factors** this doc had omitted.

> [!CAUTION]
> **2026-07-13 re-audit: this doc previously asserted a shield model the binary does not implement.** The 2026-05-28 revision was marked "v5-validated / high confidence / all addresses and constants verified". Five independent passes over `reference/decompiled/` found that claim to be false in its most load-bearing parts. Eleven corrections (C1–C11) are inline below. The prior revision's own "C1 HIGH correction" was itself a new error. Treat any downstream doc that cites the 2026-05-28 shield model with suspicion.
>
> **What survived:** the facing enum, the max-component facing test, `BoostShield`'s formula, `SetCurShields`' clamp, `IsShieldBreached`'s 1.0 threshold, the even 1/6 splash split, and the class-global nature of `ShieldDelay`.
>
> **What did not:** the entire `ShieldProperty` layout table (wrong class), the entire "Directed Damage" absorption path (cosmetic system, invented link), the entire recharge-scheduling section (no such function), the cloak causality (reversed), five function names, and every `.rdata` constant address.

## The one-paragraph summary

Ships carry six shield facings with independent HP, maxima, and recharge rates, and the engine does contain an ellipsoid-to-facing classifier. But **in the entire decompiled corpus, exactly one damage path ever decrements shield facing HP — the ship-death explosion — and it ignores facing geometry entirely, splitting damage evenly six ways.** The ellipsoid classifier's only caller is an AI targeting heuristic. Weapon and collision damage, as far as the corpus shows, bypass shield HP and land directly on subsystem condition. The code that must reconcile this (directed-hit shield absorption, the per-tick recharge driver) is in undecompiled holes. This doc says so rather than inventing a chain.

---

## Class identity and inheritance

`ShieldClass` — vtable `0x00892f34`, instance size **0x15C**, RTTI type ID **0x8028**.

```
ShieldClass -> PoweredSubsystem -> ShipSubsystem -> TGEventHandlerObject
            -> TGTemplatedAttrObject -> TGAttrObject -> TGObject
```

A ship holds its shield pointer at **`ship+0x2C0`**; C++ call sites (the cloak handler, the splash-damage routine, the AI heuristic) all dereference that offset directly.

> [!IMPORTANT]
> **Corrected 2026-07-14.** The prior revision claimed the SWIG-exposed `ShipClass::GetShields` "resolves the shield by walking subsystems and testing `IsA(0x8028)` — so Python does not depend on the fixed offset." **That is refuted.** `swig_ShipClass_GetShields` (`0x00609FE0`) is a **direct field read** of `ship+0x2C0` — no walk, no `IsA` test. **Python depends on the fixed offset exactly as C++ does.** Any OpenBC layout change that moves the shield pointer breaks the script API too.

> [!WARNING]
> **C1 — the prior doc's `ShieldProperty` table describes `ShipSubsystem`.**
> The 2026-05-28 revision gave `ShieldProperty` as vtable `0x00892fc4`, ctor `0x0056b970`, size `0x88`. All three belong to **`ShipSubsystem`** — that vtable's sibling methods are `GetMaxCondition`, `IsDisabled`, and `SetCondition`, all SWIG-confirmed as `ShipSubsystem`.
>
> The real `ShieldProperty` is **size 0x90**, and its vtable address **is not recoverable from the corpus**. The old size is not merely wrong, it is self-refuting: the doc's own `chargePerSecond[6]` row at `+0x78` puts element [5] at `+0x8C`, past the end of an `0x88` object.
>
> Consequently the old rows `+0x14`, `+0x18`, `+0x28`–`+0x2C`, `+0x30`/`+0x34`/`+0x38`, `+0x3C`, `+0x44`/`+0x45`, and `+0x84` are all **struck** — they were read off the `ShipSubsystem` instance constructor. The "shield glow color indices (init 0xFFFF)" row was pure invention; the real glow color is a float RGBA on `ShieldProperty` at `+0x4C`.

---

## Shield facing enum

Confirmed against the binary — not just against Python. The hardpoint *exporter* embedded in the executable pairs each facing constant with a fixed property offset, which pins the integer values:

| Facing | Index | Ship-local axis | `MaxShields` offset |
|---|---|---|---|
| `FRONT_SHIELDS` | 0 | +Y (forward) | `+0x60` |
| `REAR_SHIELDS` | 1 | −Y (aft) | `+0x64` |
| `TOP_SHIELDS` | 2 | +Z (up) | `+0x68` |
| `BOTTOM_SHIELDS` | 3 | −Z (down) | `+0x6C` |
| `LEFT_SHIELDS` | 4 | −X (port) | `+0x70` |
| `RIGHT_SHIELDS` | 5 | +X (starboard) | `+0x74` |

Opposite pairs: FRONT↔REAR, TOP↔BOTTOM, LEFT↔RIGHT. Ship-local axes are **+Y forward, +Z up, +X starboard**.

---

## Object layout

### ShieldClass (vtable `0x00892f34`, size `0x15C`)

Only five field names below are **sourced** (from SWIG accessors); the rest are offsets whose runtime meaning is real but whose names were invented by earlier revisions. Invented names are marked and should not be relied on.

| Offset | Type | Name | Sourced? | Notes |
|---|---|---|---|---|
| +0x00 | vtable* | vtable | — | `0x00892f34` |
| +0x18 | ShieldProperty* | `Property` | **yes** | `ShipSubsystem::GetProperty` |
| +0x1C | int | child count | **yes** | `ShipSubsystem` base |
| +0x20 | void* | child-subsystem array | **yes** | `ShipSubsystem` base. **NOT "shipRef"** — the prior doc's label is struck. |
| +0x30 | float | `Condition` | **yes** | `ShipSubsystem::GetCondition` — the real HP field |
| +0x34 | float | `ConditionPercentage` | **yes** | `ShipSubsystem::GetConditionPercentage` |
| +0x40 | ShipClass* | **parent ship pointer** | **yes** | `ShipSubsystem::GetParentShip`. **NOT "shieldZoneList"** — struck (C2). |
| +0x9C | byte | **`IsOn`** | **yes** | `PoweredSubsystem::IsOn`. Base-class field, network-replicated. Prior doc called it "isEnabled" (invented). |
| +0xA8 | float[6] | **`CurShields`** | **yes** | Current HP per facing. Ctor seeds each to **1000.0**. |
| +0xC0 | float[6] | `SingleShieldPercentage` | **yes** | Cached per-facing fraction; ctor seeds each to 1.0 |
| +0xD8 | float | overall shield percentage | inferred | Ctor seeds 1.0. It is the **7th watcher's target** — mirroring how watchers 0–5 watch the per-facing array. Resolves the prior doc's OQ2 (half of it). |
| +0xDC | struct[7] × 0xC | **`FloatRangeWatcher`** | **yes** | Vector-ctor'd as 7 elements × 12 bytes, spanning `+0xDC..+0x12F` exactly. SWIG-exposed: `GetShieldWatcher(i)` → `this + 0xDC + i*0xC`, typed `FloatRangeWatcherPtr` in `App.py`. **The name "ShieldWatcher" used by prior revisions is invented — there is no such class.** |
| +0x124 | — | *(not a field)* | — | This is **watcher element [6]** (`0xDC + 6*0xC`), not a separate `overallWatcher` pointer. Prior doc row struck. |
| +0x130 | float[6] | *unknown* | no | Ctor seeds each to 1.0. **No reader found anywhere in the corpus.** OQ1. |
| +0x148 | — | *(layout hole)* | — | Never written by the ctor. Unaccounted for. |
| +0x14C | byte[6] | `ShieldDamaged` | **yes** | Per-facing damaged flag; ctor zeroes all six. **Python-writable** via `SetShieldDamaged(i, v)` (`0x00617550`) — and since `IsShieldBreached` gates on it, a script can force a facing to read as breached regardless of its HP. |
| +0x154 | float | *unknown* | no | Ctor zeroes. Prior doc's "envDamageRadius" is **struck** — no reader exists, and the "environmental" naming is unsourced. (Planet environmental shield damage lives on a different object.) |
| +0x158 | float | *unknown* | no | Same. Prior doc's "envDamageRate" struck. |

> [!CAUTION]
> **Offset-collision trap — `+0x154` / `+0x158`.** On **`DamageableObject`**, `+0x154` and `+0x158` are `SplashDamage` and `SplashDamageRadius` (SWIG `SetSplashDamage` @ `0x00609200`). On **`ShieldClass`** they are a completely different, still-unidentified pair (OQ2). **Same offsets, different classes.**
>
> This is precisely the class of coincidence that produced this doc's original `ShieldProperty`-vs-`ShipSubsystem` disaster — an offset was matched against the wrong class and a whole section of prose was built on it. When an offset "obviously" matches something, confirm the *class* first.

> [!NOTE]
> **C2 — three ShieldClass rows in the prior doc belonged to a different class entirely.**
> `+0x38 hasActiveHits`, `+0x40 shieldZoneList`, and the "shield zone list at `shield+0x40`" claim in the damage section were all read off the **damage-mesh part class** used by the cosmetic damage-geometry system. `ShieldClass+0x40` is the parent-ship pointer; `ShieldClass+0x38` is a condition-family float on the `ShipSubsystem` base. Nothing in the corpus ever reads a "shield zone list" off a `ShieldClass`.

### ShieldProperty (size `0x90`, vtable **unknown**)

Read-only template set by hardpoint scripts. Ancestry: `ShieldProperty -> PoweredSubsystemProperty -> SubsystemProperty -> TGModelProperty -> TGObject`. Only four data fields are its own; the rest are inherited.

| Offset | Type | Name | Origin |
|---|---|---|---|
| +0x20 | float | `MaxCondition` | `SubsystemProperty` — the subsystem's own max HP |
| +0x3C | float | `RepairComplexity` | `SubsystemProperty` |
| +0x40 | float | **`DisabledPercentage`** | `SubsystemProperty` — **not "currentPower"** (C6) |
| +0x44 | float | `Radius` | `SubsystemProperty` |
| +0x48 | float | **`NormalPowerPerSecond`** | `PoweredSubsystemProperty` (C6) |
| +0x4C | float[4] | `ShieldGlowColor` (RGBA) | `ShieldProperty` — **missing from all prior revisions** |
| +0x5C | float | `ShieldGlowDecay` | `ShieldProperty` — **missing from all prior revisions** |
| +0x60 | float[6] | `MaxShields` | `ShieldProperty` |
| +0x78 | float[6] | `ShieldChargePerSecond` | `ShieldProperty` |

The prior doc's line "Constructor default for maxShields: 1000.0 per facing" is **struck**: the shield constructor seeds `CurShields` on the *instance* (`+0xA8`) to 1000.0. It never touches the property template.

---

## The power model — and why the prior doc's C1 was itself an error

> [!WARNING]
> **C6 — `NormalPowerWanted` is a METHOD, not a field, and conflating the two erased the real mechanism.**
>
> The 2026-05-28 revision's headline correction claimed that `ShieldProperty+0x48` is seeded by its constructor with a random tick-stagger value and then "overwritten by hardpoint scripts at config time", resolving a supposed ctor-vs-runtime identity conflict.
>
> **There is no conflict, because there are two different objects.** The constructor that writes a `rand()`-derived value to `+0x48` is `ShipSubsystem`'s **instance** constructor, writing to the runtime object. `NormalPowerPerSecond` lives at `+0x48` on the **property template**. They never collide. The prior C1 should be deleted, not amended — and its "tickPhaseOffset was the ctor-time identity" framing is fiction.
>
> Also: the prior audit note claimed no SWIG accessor exists for `+0x48`. One does — `PoweredSubsystemProperty::Get/SetNormalPowerPerSecond` — and **every shipped hardpoint calls the setter**. It was missed by grepping only the `ShieldProperty_*` wrappers instead of the base class.

The three quantities that matter:

- **`property.NormalPowerPerSecond` (`+0x48`)** — the subsystem's power requirement, set per-ship by hardpoint scripts.
- **`PoweredSubsystem::GetNormalPowerWanted()`** — a **virtual method** (vtable slot `+0x78`), implemented at `0x005623d0`. It returns `property.NormalPowerPerSecond` **only when the subsystem is on (`+0x9C`) and not disabled**; otherwise it returns **0.0**.
- **`property.DisabledPercentage` (`+0x40`)** — the condition-fraction threshold below which `IsDisabled()` returns true. The prior doc called this "currentPower". There is no `currentPower` field anywhere in the subsystem hierarchy.

That virtual method is the whole power gate: **a shield subsystem that is turned off requests zero power from the reactor, and therefore cannot recharge.** See [`power-system.md`](power-system.md) for the reactor side.

---

## Shield HP: who actually writes it

> [!IMPORTANT]
> **C3 — the load-bearing finding. Across all 19 corpus files, `CurShields` (`+0xA8`) is written by exactly four functions, and reached by exactly one damage path.**

| Writer | Address | Role |
|---|---|---|
| `ShieldClass::ctor` | `0x0056a000` | Seeds all six facings to 1000.0 |
| `BoostShield` | `0x0056a420` | Recharge — **only caller corpus-wide is its own SWIG wrapper** |
| `SetCurShields` | `0x0056a5c0` | The clamped setter — **only two callers: the splash-damage routine and its SWIG wrapper** |
| `RedistributeShields` | `0x0056a9c0` | Pools and re-spreads HP across facings — Python-callable |

**No weapon, beam, torpedo, or collision code path in the corpus reaches shield facing HP.** Collision damage in particular goes straight to subsystem condition (`SetCondition`), never touching `CurShields` — independently reproducing the finding in the collision-shield damage audit.

### `SetCurShields` (`0x0056a5c0`)

Clamps and stores: cap at `property.MaxShields[facing]`, floor at zero, store to `CurShields[facing]`. Confirmed byte-for-byte.

### The splash-damage path (`0x00593c10`) — the *only* HP-touching damage path

> [!NOTE]
> **C4 — this is `DamageableObject::ApplySplashDamage`, the ship-death explosion specifically, and it applies a linear distance falloff that no prior revision documented.**

Its sole caller is the **death tick** (`0x00592c00`), which fires the destruction event, marks the object destroyed, and invokes splash at scale 1.0. Identity is settled by the SWIG `SetSplashDamage` accessor, which writes the same two fields (`+0x154` damage, `+0x158` radius) that this routine gates on.

```
ApplySplashDamage(scale):
  for each object within splashRadius of self:            # sphere query
      skip if: null, not alive, already destroyed, or self

      # C4 — linear falloff, omitted by every prior revision
      dmg = (1 - distance/splashRadius) * scale * splashDamage
      skip if dmg <= 0

      absorbed = 0
      if target.shields != NULL and shields.IsOn and not shields.IsDisabled():
          share = dmg * (1/6)                             # even split, no facing
          for facing in 0..5:
              take = min(share, CurShields[facing])
              SetCurShields(facing, CurShields[facing] - take)
              absorbed += take

      remainder = dmg - absorbed
      if remainder > 0:
          route to the subsystem-condition funnel (0x005afd70)
```

Two properties worth stating plainly, because they are the *actual* shield behavior of this game as far as the corpus shows:

1. **Absorption is per-facing and independent, not all-or-nothing.** Each facing absorbs up to its own current HP against its own 1/6 share; a ship with five full facings and one empty facing still leaks 1/6 of the damage to hull.
2. **It ignores facing geometry completely.** Direction of the blast has no effect on which facing absorbs. This directly contradicts the "damage is projected onto the shield ellipsoid to determine which facing absorbs it" overview that the prior doc opened with — a contradiction that revision contained internally, two sections apart, without noticing.

### The unabsorbed-damage funnel

Overflow (and, so far as the corpus shows, *all* directed weapon and collision damage) flows: `0x005afd70` → gather subsystems within radius → `0x005af4a0` → **`SetCondition` (`0x0056c470`)**, which writes the subsystem's `Condition` (`+0x30`) and `ConditionPercentage` (`+0x34`) and posts a condition-changed event. This is the real HP system, per [`combat-mechanics-re.md`](combat-mechanics-re.md).

---

## C5 — What the prior doc called "Path 2: Directed Damage" is the cosmetic damage-geometry system

> [!CAUTION]
> **REFUTED in full.** The prior revision described weapon and collision damage as: `ProcessDamage` (`0x00593e50`) → per-handler dispatch (`0x004b1ff0`) → "shield zone intersection" (`0x004b4b40`) → "facing lookup" (`0x004b8e80`) → `SetCurShields`. **No such chain exists.** `SetCurShields` has two callers and neither is in that list.

What that cluster really is — the mesh hull-breach (visible damage) system, consistent with the 2026-07-13 combat-mechanics audit:

| Address | Prior doc name | What it actually does |
|---|---|---|
| `0x00593e50` | "ProcessDamage" | Rescales the damage volume, iterates the per-part handler array, hands off. **Writes zero HP of any kind.** |
| `0x00593ee0` | "residual hull damage" | Bumps a refcount and hands the volume to a deferred list. Not damage. |
| `0x00593f30` | "notification gate" | Queues a **deferred mesh-rebuild task**. Its gate means "damage geometry enabled **AND NOT a live multiplayer game**" — i.e. **mesh-damage recompute is skipped entirely during live MP.** Far more important than the vague "notification gate" label. |
| `0x004b1ff0` | "DamageHandler_Process" | Gates confirmed as stated (shield-geometry branch on one sub-part, hull-geometry branch on the OR of two flag bytes). But it belongs to the **visible-damage part class**, not to any shield or HP system. |
| `0x004b4b40` | "ShieldZone_Intersect" | Builds a sphere from the damage volume, runs a **scene-graph pick**, and appends the volume to each picked geometry node's hit record. This is *which polygon of the shield mesh glows* — a shader/decal attribution, not HP. |
| `0x004b8e80` | "ShieldZone_LookupFacing" | A generic **linked-list find-by-node-pointer**. Returns a hit record. **No facing, no shield, no index math.** |
| `0x004bd9f0` | "HullAABB_Overlap" | AABB overlap **and enqueue** — a mutator, not a predicate. Nothing hull-HP-specific. |

The weapon hit handler (`0x005af010`, name confirmed) does read `hitRecord+0x58` to branch shield-visual vs hull-visual, exactly as the prior doc said — but **both branches are effects-only**. The shield branch spawns a shield-flare object and calls a Python effects hook; the hull branch calls Python effects and then the *cosmetic* `DoDamage`. Neither writes HP.

**Nothing in the corpus writes `hitRecord+0x58`.** Whatever decides hull-vs-shield for a weapon hit — and therefore whatever subtracts absorbed damage from a facing — is not in `reference/decompiled/`. See the corpus-gap section. **This doc will not invent it.**

---

## Shield geometry — real, but not on the damage path

> [!WARNING]
> **C7 — `GetShieldFacingFromRay` (`0x0056a690`) has exactly ONE caller in the entire corpus, and it is an AI heuristic. It has no SWIG wrapper. No weapon code calls it.** The prior doc's lead-in — *"When a weapon fires at a ship, the ray-to-facing calculation is…"* — is unsourced.

### What it computes

The classifier is real and works as follows. The ship object (not its NiNode — C7b) carries an ellipsoid derived from the model bounding box:

- **semi-axes** at `ship+0x24C/+0x250/+0x254`, written as `modelHalfExtent × √3` (the box-circumscribing factor)
- **centre offset** at `ship+0x258/+0x25C/+0x260`, written from the bound centre with no √3 scaling — **omitted by every prior revision**

> [!IMPORTANT]
> **The producer applies two more scale factors (added 2026-07-14).** After the `√3` factor, the producer at `0x005ABAC0` multiplies **both** the semi-axes **and** the centre by **two node-scale factors** — the scale field on each of the ship's two scene-graph nodes (`ship+0x18` and `ship+0x1C`, at `+0x60` on each `NiAVObject`). The prior revision described the `√3` factor and stopped there.
>
> **An OpenBC reimplementation that skips these will compute the wrong ellipsoid on any scaled model** — which is every model a mod rescales.

The routine subtracts the centre, rotates the segment endpoints into ship-local space, divides by the semi-axes (mapping the ellipsoid to a unit sphere), and calls the solver at `0x004570d0` — which is a **segment**-sphere solver (roots outside `t ∈ [0,1]` are rejected), not the "ray-sphere quadratic solver" the prior doc named. A miss returns **−1** (`NO_SHIELD`).

On a hit, with `h` the unit-sphere hit point, it hands `NormalToFacing` the vector:

```
out = 2·h + normalize(h ⊙ semiAxes)
```

> [!IMPORTANT]
> **C7c — this is NOT the ellipsoid surface normal, and it skews the wrong way.**
> For an ellipsoid, the true outward normal is proportional to `h ⊘ semiAxes` — it **divides** by the semi-axes. This code **multiplies**. The correction term is therefore the radial direction from the centre to the hit point in ship-local space, which tilts **toward** the long axis, whereas a true normal tilts **away** from it.
>
> It is a cheap 2:1 blend of two radial directions: the dominant `2·h` term partitions the hull into six roughly equal solid-angle sectors in *normalized* space (a defensible design for six equal facings on an elongated hull), and the `+normalize(h ⊙ semiAxes)` term biases the argmax toward the elongated axis, enlarging the FRONT/REAR sectors. **A sector classifier, not geometry.** The prior doc's steps 4 ("compute the outward normal") and 5 ("un-normalize back to ship-local space") are both refuted — no normal is computed and no un-normalization happens.

**Engine quirk worth recording:** the centre offset is subtracted in **world** space, un-rotated, *before* the world→local rotation is applied. That is geometrically wrong unless the model bbox centre is near zero — which it is for most BC hulls. This is an approximation in the original engine, not a decompilation artifact.

### `NormalToFacing` (`0x0056a8d0`) — CONFIRMED

Unchanged from the prior doc, and correct. The input is reordered to `{Y, Z, X, −Y, −Z, −X}`, the **maximum component** wins (no dot products, no trig — just comparisons), and a switch maps the dominant index `{0,1,2,3,4,5}` to facing `{0,2,5,1,3,4}`:

| Dominant | Axis | Facing |
|---|---|---|
| 0 | +Y | FRONT (0) |
| 1 | +Z | TOP (2) |
| 2 | +X | RIGHT (5) |
| 3 | −Y | REAR (1) |
| 4 | −Z | BOTTOM (3) |
| 5 | −X | LEFT (4) |

> [!WARNING]
> **Open caveat — do NOT downgrade this to "probably an artifact" (revised 2026-07-14).** The six candidates live in a single 6-float stack array; only slots `[3][4][5]` are initialized (to `Y, Z, X`), and the negative pass **re-reads those same three slots**. The local holding `a[3]` (= `+Y`) doubles as the running maximum. Taken literally: once any candidate beats `+Y`, that slot holds the running max, so the `−Y` candidate evaluates as `−max ≤ 0` and **facing 1 (REAR) becomes unreachable**.
>
> The prior revision called this "almost certainly an x87 stack-slot merge artifact". It may be — but it is **equally plausible as a shipped bug**, and unlike most such questions it has a **testable behavioral signature**: the AI attack heuristic (the sole caller) would never score REAR as the presented facing. That is checkable in-game without a disassembler. Flagged as OQ3; treat as genuinely open.

### The sole caller

The AI attack-desirability heuristic at `0x00483940` (reached from a CodeAI condition dispatcher). It scores a target by combining a distance term with a **shield-softness term**: it gets the target's shield, checks it is on and not disabled, calls `GetShieldFacingFromRay` with the attacker→target segment to learn *which facing it would be shooting at*, and scores that facing against the others — i.e. **prefer attacking the weak facing**. The whole classifier exists to answer "if I shoot from here, is the shield I'd hit soft?"

The exact score (the prior revision said only "sums the other five"):

```
score = atan( (Σ_other_five × 0.2) / curShields[hitFacing] ) / (π/2)
```

Two details that matter and were omitted: the numerator's `× 0.2` makes the comparison against the **mean** of the other five, not their sum; and the score **saturates at 1.0** whenever the presented facing is at or below that mean — as it also does when shields are off or disabled. So the heuristic is not a smooth gradient: it pegs to "maximally attractive" across a broad region rather than continuing to discriminate.

---

## Recharge

### `BoostShield` (`0x0056a420`)

> [!NOTE]
> **C8 — `BoostShield` returns LEFTOVER POWER, not HP overflow, and it is not part of any recharge loop.** Its only caller in the entire corpus is its own SWIG wrapper, and no shipped script calls it. It is a Python-facing API.

```
BoostShield(facing, powerAmount) -> leftover power:
    budget = property.NormalPowerPerSecond * (1/6)    # per-facing share
    if budget <= 0:
        return powerAmount                            # no budget: consume nothing

    rate   = property.ShieldChargePerSecond[facing]   # HP per unit power
    newHP  = CurShields[facing] + (rate * powerAmount) / budget
    CurShields[facing] = newHP

    if newHP > property.MaxShields[facing]:
        ratio = rate / budget                         # HP-per-power
        excess = (ratio > 0) ? (newHP - MaxShields[facing]) / ratio : 0
        CurShields[facing] = MaxShields[facing]       # clamp
        return excess                                 # <- POWER, not HP
    return 0
```

The division by `ratio` on the overflow branch is exactly what converts surplus HP back into **power units** for redistribution to other facings. The prior doc's pseudocode had this right; its function-reference table ("returns overflow") contradicted its own body and is corrected.

> [!CAUTION]
> **C9 — the entire "Recharge Scheduling (Event System)" section of the prior doc is refuted. There is no `ScheduleShieldEvents`.**
>
> - `0x0056bde0` is a **`ShipSubsystem` base method** that re-arms **five condition watchers** — threshold + direction, no timer, no periodicity anywhere in it. Its callers re-arm the watchers when the owning ship or property changes; it never runs per tick.
> - The values the prior doc called "intervals" are **thresholds**. Two watchers trip on `DisabledPercentage` (falling/rising: "became disabled" / "became repaired"); three trip on a near-zero crossing.
> - Events `0x0080006D`–`0x00800071` are **subsystem-condition notifications consumed by the UI** (damage display, weapons display, repair button). They are not shield recharge ticks and are not shield-specific.
> - **`ShieldClass` registers exactly one event handler**: `0x0080007B` → `HandleSetShieldState`, whose body is at `0x0056aae0` and **is not decompiled in the corpus**.
> - The prior doc's claimed handler range (`0x0056a230..0x0056aad0`) straddles eight functions that *are* in the corpus, and its claimed `BoostShield` xrefs (`0x0056a2e6`, `0x0056a392`) land in a *different* hole than the handler it attributes them to. Internally contradictory; unsourceable.

**The per-tick shield recharge driver is genuinely unknown from this corpus.** It is not `BoostShield` (SWIG-only caller), it is not `0x0056bde0`, and it is not any of the `0x6d`–`0x71` events. It most plausibly lives in the ~2.5 KB hole at `0x0056ae60`–`0x0056b830`. **Stated as a gap, deliberately not filled.**

### `RedistributeShields` (`0x0056a9c0`) — the prior doc marked this "(unanalyzed)"

Now analyzed. It **equalizes total shield HP across the six facings**: sum all six into a pool, zero them, then iteratively hand each not-yet-full facing an equal share of the pool; any facing whose share exceeds its maximum is clamped, marked full, and its surplus returned to the pool for another pass. Terminates when the pool is exhausted, all facings are full, or a pass allocates nothing. No power is involved and no HP is created or destroyed. It is Python-callable and a real gameplay lever.

---

## Predicates

`IsShieldBreached(facing)` (`0x0056a620`) — the prior doc's C4 (threshold is **1.0**, not 0) is **confirmed**, but its pseudocode **omitted two leading gates**:

```
IsShieldBreached(facing):
    if IsDisabled():        return TRUE     # <- omitted by prior doc
    if not IsOn:            return TRUE     # <- omitted by prior doc
    return not (CurShields[facing] >= 1.0 and ShieldDamaged[facing] == 0)
```

A facing at 0.5 HP reads as **breached**. Practically identical in normal play, but it matters for replication parity. Note the consequence: **while a ship is cloaked (shields off), all six facings read as breached.**

`IsAnyShieldBreached` (`0x0056a670`) — loops the six facings, returns true on the first breach. Confirmed.

`GetShieldPercentage` (`0x0056a540`) — returns the **minimum** of `CurShields[i] / MaxShields[i]` across the six facings (not an average). But it **returns 0.0 outright if the subsystem is disabled or not on** — a gate the prior doc omitted.

---

## Cloak / shield interaction

> [!WARNING]
> **C10 — the prior doc had the causality backwards.**
> It stated: cloak engages → after a 1.0 s `ShieldDelay`, event `0x00800077` fires and shields drop → "a brief window where a ship is cloaking but still has shields."
>
> The binary schedules two things on cloak engage:
> - Event **`0x0080007B`** targeted at the **shield object**, at **delay 0** — with the shields-on/off payload carried as **bit 0 of a byte in the event** (cleared = off). This is the only event `ShieldClass` handles.
> - Event **`0x00800077`** targeted at the **ship**, after a delay of the `ShieldDelay` global.
>
> So **shields drop immediately, and `ShieldDelay` gates the ship-facing cloak event** (the fade/visual), which runs *after* the shields are already down. Events `0x00800077` and `0x00800079` are addressed to the **ship**, not the shield — the prior doc's "shield off event" / "shield on event" labels are refuted.
>
> **Confidence: medium.** The `0x0080007B` handler body (`0x0056aae0`) is not in the corpus, so the shield-off write itself is inferred from the event's target and payload bit rather than observed.

Decloak posts a single event `0x00800079` to the ship immediately, and the decloak-completion path posts a `0x0080007B` to the shield with the on-bit **set**.

`StartCloaking` (`0x0055f360`) does two things, not one: it calls the `PoweredSubsystem::TurnOn` virtual **and** sets the trying-to-cloak flag. It does not itself begin the cloak — the update loop does that.

**Cloak state** (`CloakingSubsystem+0xB0`): `0` uncloaked, `1`/`2` cloaking, `3` cloaked, `4`/`5` decloaking. (No corpus code writes 1 or 4; the predicates accept them. Vestigial, or written in an undecompiled gap.) `+0xAC` is `IsCloaked`, `+0xAD` is `IsTryingToCloak`, and **`+0xB4` is a cloak progress timer in seconds** — not a state field; it is divided by the `CloakTime` global to yield a 0..1 fraction.

### Why recharge stops while cloaked

The prior doc gave four mechanisms; three were wrong or vacuous, and it missed the real one.

**The real mechanism is a single point:** `PoweredSubsystem::GetNormalPowerWanted()` (`0x005623d0`, vtable `+0x78`) returns **0.0** when the subsystem is off or disabled, instead of `property.NormalPowerPerSecond`. **A shield subsystem that is off requests zero power from the reactor.** No power in, no recharge. Byte-confirmed, single-point, and it is the answer the prior doc should have given.

(The prior doc's claim that "`BoostShield` depends on `property+0x48`" is refuted *as a mechanism* — `BoostShield` performs no on/disabled check of its own and is called only from Python. Its claim that `IsDisabled` "is used as a guard in the shield code" is vacuous — that predicate has ~45 call sites binary-wide and says nothing about cloak.)

### `ShieldDelay` and `CloakTime` are true class-level globals

**Confirmed, and this is the one load-bearing claim from the prior doc's cloak section that fully survives.** The SWIG setters for both parse a bare float and take **no instance pointer at all** — in contrast to every per-instance setter, which takes an object plus a value. So `CloakingSubsystem.SetShieldDelay(n)` and `SetCloakTime(n)` change the value **for every cloaking subsystem in the game**.

Corrections: `0x008e4e1c` is **`CloakTime`** (a duration), not a "cloak rate" — it is used as the divisor that turns the `+0xB4` progress timer into a fraction. And **no shipped hardpoint calls either setter**, so both keep their binary defaults in stock content.

---

## Gate conditions summary

| Condition | Where | Effect |
|---|---|---|
| `ship+0x2C0 == NULL` | splash damage | No shield subsystem → all damage to the condition funnel |
| `shield.IsOn == 0` (`+0x9C`) | splash damage, `IsShieldBreached`, `GetShieldPercentage`, `GetNormalPowerWanted` | Shields off (cloak) → no absorption, all facings read breached, zero power requested |
| `IsDisabled()` (`0x0056c350`) | same four | Shield subsystem disabled → same as above |
| `CurShields[f] < 1.0` **OR** `ShieldDamaged[f] != 0` | `IsShieldBreached` | That facing is breached (threshold is **1.0**, not 0) |
| `NormalPowerPerSecond <= 0` | `BoostShield` | No per-facing budget → no HP gain, all power returned |
| damage-geometry enabled **AND NOT** live MP | `0x00593f30` | **Mesh-damage recompute is skipped entirely during live multiplayer** |

---

## Per-ship shield values (hardpoint scripts)

> [!NOTE]
> **C11 — the prior doc's column header was wrong for every ship but one.** It read "Front/Top/Bottom MaxShield", which is true only for Sovereign. Every other ship follows **"FRONT is boosted, the other five share a base value."**

Values are per-ship hardpoint properties, **not engine constants**. Source: `reference/scripts/ships/Hardpoints/`.

| Ship | Front | Rear | Top | Bottom | Left | Right | Charge/s | NormalPowerPerSecond |
|---|---|---|---|---|---|---|---|---|
| Sovereign | 11000 | 5500 | 11000 | 11000 | 5500 | 5500 | 12 (all) | 450 |
| Galaxy | 8000 | 4000 | **4000** | **4000** | 4000 | 4000 | 11 (all) | 400 |
| Akira | 10000 | 5000 | **5000** | **5000** | 5000 | 5000 | 11 (all) | 300 |
| Warbird | 4000 | 4000 | 4000 | 4000 | 4000 | 4000 | 8 (all) | 400 |
| Vor'cha | 24000 | 6000 | 3500 | 3000 | 4500 | 4500 | 28 / 9 / 2 / 2 / 2 / 2 | 250 |

(Prior doc gave Galaxy and Akira Top/Bottom values equal to their Front value. Both are wrong — only FRONT is boosted.)

Hardpoints configure shields via `SetMaxShields(facing, hp)`, `SetShieldChargePerSecond(facing, rate)`, and the inherited `SetMaxCondition` / `SetDisabledPercentage` / `SetNormalPowerPerSecond`.

---

## Constants

> [!CAUTION]
> **C12 — seven of the nine ".rdata constants" the prior doc listed as "byte-confirmed" do not exist as symbols anywhere in the corpus.** Ghidra folded them to inline literals. Their *values* are correct where checkable; their *addresses* are uncorroborated and must not be cited as evidence.
>
> Two are worse than uncorroborated: `0x008887a8` (claimed "0.5 weapon damage radius scale") sits 4 bytes ahead of a known vtable pointer, making a lone float there implausible — and the 0.5 that actually exists in the weapon path scales a *strength* argument to the cosmetic damage call, not a radius. And `0x00892fc0` (claimed "0.33") is `vtable(0x00892fc4) − 4`, which in MSVC is the **RTTI complete-object-locator slot**, not a float.

| Address | Value | Status |
|---|---|---|
| `0x008e4e20` | `ShieldDelay` | **Real global.** Class-level; SWIG-settable. Default value (claimed 1.0) not verifiable from the corpus. |
| `0x008e4e1c` | `CloakTime` | **Real global.** Class-level; SWIG-settable. Default value (claimed 5.0) not verifiable from the corpus. |
| — | `1/6` (0.16666667) | **Value confirmed** (splash split, BoostShield divisor). Address `0x0088bacc` **unsourceable**. |
| — | `1.0` breach threshold | **Value confirmed.** Address `0x00888860` **unsourceable**. |
| — | `0.0` clamp floor | **Value confirmed.** Address `0x00888b54` **unsourceable**. |
| ~~`0x008887a8`~~ | ~~0.5 "weapon damage radius scale"~~ | **REFUTED.** See above. |
| ~~`0x00892fc0`~~ / ~~`0x00888dbc`~~ | ~~0.33 / 3.05e-5 tick stagger~~ | **REFUTED as ShieldProperty constants.** The arithmetic exists, but on the `ShipSubsystem` instance ctor, and neither symbol exists in the corpus. |
| ~~`0x00888b58`~~ | ~~epsilon / "next-tick interval"~~ | **Unsourceable**, and the "interval" role is refuted (it is a watcher *threshold*). |

Two real globals the prior doc **should** have listed and didn't: the alive/lifetime threshold used in the splash target filter, and the **damage-geometry enable flag** that gates mesh-damage recompute.

---

## Key function reference

Names below are taken from the SWIG wrapper table wherever one exists — that is the authoritative naming oracle. **Five names in the prior doc were wrong.**

| Address | Real name | Prior doc name | Notes |
|---|---|---|---|
| `0x0056a000` | `ShieldClass::ctor` | ✓ | Seeds `CurShields` (instance) to 1000.0 — *not* the property |
| `0x0056a190` | `ShieldClass::dtor` | ✓ | |
| `0x0056a1f0` / `0x0056a210` | event-handler registration | "RegisterShieldEvents" | Binds `HandleSetShieldState` to event `0x0080007B` |
| `0x0056a420` | `ShieldClass::BoostShield` | ✓ | Returns **leftover power**. SWIG-only caller. |
| `0x0056a540` | `ShieldClass::GetShieldPercentage` | ✓ | **min** across facings; 0.0 if off/disabled |
| `0x0056a5c0` | `ShieldClass::SetCurShields` | ✓ | The clamped setter. Two callers. |
| `0x0056a620` | `ShieldClass::IsShieldBreached` | ✓ | Threshold 1.0; two omitted leading gates |
| `0x0056a670` | `ShieldClass::IsAnyShieldBreached` | ✓ | |
| `0x0056a690` | `ShieldClass::GetShieldFacingFromRay` | ✓ | **Sole caller is the AI heuristic.** No SWIG wrapper. |
| `0x0056a8d0` | `ShieldClass::NormalToFacing` | ✓ | Max-component test — confirmed |
| `0x0056a9c0` | `ShieldClass::RedistributeShields` | "(unanalyzed)" | Now analyzed — equalizes HP across facings |
| `0x0056aad0` | **`ShieldClass::GetOppositeShield`** | **(omitted entirely)** | ⚠️ **SHIPPED BUG, confirmed by disassembly 2026-07-14.** Body is `MOV EAX,[ESP+4]; DEC EAX; RET 4` — returns `facing − 1`, not `facing ^ 1`. `GetOppositeShield(FRONT)` → **−1**. **Inert** in stock BC (no C++ or script caller). See [OQ4c](#open-questions). |
| `0x0056aae0` | `ShieldClass::HandleSetShieldState` | ✓ (wrong range) | **Body not in corpus.** |
| `0x0056ae10` | `ShieldClass::WriteState` | ✓ | Writes **six BYTES** (slot `+0x54` is a byte write), not integers and not floats. Payload is almost certainly `round(cur/max × 255)` per facing — see OQ4. |
| `0x005623d0` | `PoweredSubsystem::GetNormalPowerWanted` | ✓ | **Virtual.** Returns 0.0 when off/disabled — the real power gate. |
| `0x00562560` / `0x00562630` | `PoweredSubsystem::TurnOn` / `TurnOff` | — | Write `IsOn` (`+0x9C`) |
| `0x0056b960` | **`ShipSubsystem::GetDisabledPercentage`** | ~~"GetCurrentPower"~~ | **REFUTED.** Reads `property+0x40`, a condition *fraction*, not power. |
| `0x0056bc50` | **`ShipSubsystem::SetParentShip`** | ~~"SetPower"~~ | **REFUTED.** Writes the parent-ship pointer at `+0x40`. |
| `0x0056bde0` | `ShipSubsystem` condition-watcher re-arm | ~~"ScheduleShieldEvents"~~ | **REFUTED.** Watchers, not timers. Not shield code. |
| `0x0056c310` | **`ShipSubsystem::GetMaxCondition`** | ~~"GetMaxHP"~~ | Offset right, name wrong |
| `0x0056c350` | **`ShipSubsystem::IsDisabled`** | ~~"IsSubsystemDestroyed"~~ | **REFUTED.** *Disabled*, not destroyed. Compares `ConditionPercentage` to `DisabledPercentage`, then recurses over children. |
| `0x0056c470` | **`ShipSubsystem::SetCondition`** | "SetCurrentHP" | The **real HP setter** — writes `+0x30` and `+0x34` |
| `0x00593c10` | `DamageableObject::ApplySplashDamage` | "AreaEffectDamage" | Ship-death explosion; **linear falloff**; the only HP-touching shield path |
| `0x00592c00` | death tick | — | Sole caller of splash |
| `0x00593e50` | visible-damage volume dispatch | ~~"ProcessDamage" (shield path)~~ | **Cosmetic mesh system. Writes no HP.** |
| `0x005af010` | `ShipClass::WeaponHitHandler` | ✓ | **Effects only** — both branches |
| `0x005afd70` → `0x005af4a0` → `0x0056c470` | the real damage funnel | — | Weapon + collision damage → subsystem **condition**. Never touches `CurShields`. |
| `0x0055f110` | `CloakingSubsystem` cloak-state transition | "CloakShieldHandler" | Causality corrected — see C10 |
| `0x0055f360` | `CloakingSubsystem::StartCloaking` | ✓ | Also calls `TurnOn` — prior doc missed half of it |
| `0x00483940` | AI attack-desirability heuristic | — | **The sole consumer of shield facing geometry** |
| `0x004570d0` | **segment**-sphere solver | ~~"ray-sphere"~~ | Roots rejected outside `t ∈ [0,1]` |
| ~~`0x004b4b40`~~ | damage-mesh volume collection | ~~"ShieldZone_Intersect"~~ | **REFUTED.** Scene-graph pick for mesh decals. |
| ~~`0x004b8e80`~~ | find-damage-record-by-geometry | ~~"ShieldZone_LookupFacing"~~ | **REFUTED.** Generic list search. Returns no facing. |

---

## Corpus gaps — stated, not filled

Three regions of the `ShieldClass` block have **no function bodies in `reference/decompiled/`**:

| Range | Size | What is likely in it |
|---|---|---|
| `0x0056a220` – `0x0056a420` | ~0x200 | Unknown |
| `0x0056aae0` – `0x0056acc0` | ~0x1E0 | **`HandleSetShieldState`** — referenced only as a bare label from the event registration |
| `0x0056ae60` – `0x0056b830` | ~0x9D0 (**largest**) | Most plausible home of the **per-tick recharge driver** and/or a `ReadState` |

The two things this doc cannot source — **the directed-hit shield absorption** (what subtracts weapon damage from a facing, and what writes the hull-vs-shield flag on the weapon hit record) and **the per-tick recharge driver** — almost certainly live here or in vtable-only-reachable code. The prior revision filled this gap with a reconstruction and marked it high-confidence. That is the single most important thing to *not* repeat.

---

## Dedicated server implications

1. **Shield HP is authoritative on the server** — `CurShields` at `shield+0xA8` is ground truth.
2. **`IsOn` (`+0x9C`) is network-replicated** — there is a deserialization writer for it. Shield on/off state crosses the wire.
3. **Mesh damage recompute is skipped during live MP** (gate in `0x00593f30`). A dedicated server does not pay for hull-breach geometry — and any OpenBC server should not either.
4. **`ShieldDelay` / `CloakTime` are class-level globals.** Changing either via SWIG affects every ship. Stock content never calls the setters.
5. **`NormalPowerPerSecond` is hardpoint-configurable**, and the on/disabled gate lives in the *virtual* `GetNormalPowerWanted`, not in the field. An OpenBC implementation that reads the field directly will recharge shields on cloaked ships.
6. **Do not port the prior doc's directed-damage shield chain.** It does not exist. Until the corpus gaps are closed in Ghidra, an OpenBC shield implementation has to either derive absorption from live packet traces or accept that this part of the model is unresolved.

---

## Open questions

- **OQ1** — Purpose of `ShieldClass+0x130` (`float[6]`, ctor-seeded to 1.0). **No reader exists anywhere in the corpus.** (The prior doc's OQ2 also asked about `+0xD8`; that half is now resolved — it is the overall shield percentage, watched by the 7th `ShieldWatcher`.)
- **OQ2** — Purpose of `ShieldClass+0x154` / `+0x158`. Ctor-zeroed, never read. The prior doc's "environmental damage radius/rate" names are unsourced and struck.
- **OQ3** — `NormalToFacing`: settle the apparent local-variable aliasing (which taken literally would make **REAR unreachable**) with a disassembly pass. **Do not assume it is an x87 artifact** — it is equally consistent with a shipped bug, and it has a *testable in-game signature*: the AI heuristic (the sole caller) would never score REAR as the presented facing. Cheapest check available: play it, don't disassemble it.
- **OQ4 (MEDIUM — largely answered 2026-07-14)** — **`WriteState` (`0x0056ae10`) writes six BYTES**, not integers: vtable slot `+0x54` is a byte write, per the vtable byte-read in [stateupdate-subsystem-wire-format.md](../protocol/stateupdate-subsystem-wire-format.md). The base-class sibling (`0x0056D320`) writes `conditionPercentage × 255.0` as a byte, and `RedistributeShields` reaches `prop+0x60+i*4` from a pointer running over `this+0xA8+i*4` (a `−0x48` bias; `0x60 + 0x48 = 0xA8`), so **both** arrays are in play. The payload is therefore almost certainly **`round(curShields[i] / maxShields[i] × 255)` per facing** — a ratio, matching the base-class idiom. *Residual:* the ratio form is inferred from that idiom, not byte-read here. Confirm before OpenBC serialization depends on it — but the prior revision's "NOT determinable" was too pessimistic.
- **OQ4b** — Is shield `IsOn` really network-replicated? The function previously cited as proof (`0x00562830`) is the **object-graph loader**, not a per-tick `ReadState`. The real `ReadState` (vtable `+0x74`) is in the undecompiled gap. The claim may still hold via the base `ReadState`, but it is currently **unevidenced**.
- **OQ4c — ✅ CLOSED 2026-07-14. It is a SHIPPED BUG, not a Ghidra mis-render.** Raw disassembly of `0x0056AAD0` gives the function in its entirety:
  ```
  0056aad0:  MOV EAX, dword ptr [ESP + 0x4]
  0056aad4:  DEC EAX
  0056aad5:  RET 0x4
  ```
  It returns `facing − 1` where the pairing requires `facing ^ 1`. Correct only for **odd** indices (`REAR→FRONT`, `BOTTOM→TOP`, `RIGHT→LEFT`); for even ones it is wrong — **`FRONT (0) → −1` (`NO_SHIELD`)**, `TOP (2) → REAR`, `LEFT (4) → BOTTOM`.
  It is **inert in stock BC**: no C++ caller (only the SWIG wrapper at `0x006175E0`) and no shipped script calls it. So the bug never fires in the shipped game — but **do not use it as a pairing oracle** (this doc's own facing table was, until today, "corroborated" by it in [collision-shield-interaction.md](collision-shield-interaction.md), which was reasoning from a broken function), and **OpenBC should not replicate the bug silently.**
- **OQ4d — the two shield-facing enums disagree. [new 2026-07-14]** `ShieldClass`'s facing indices are `FRONT / REAR / TOP / BOTTOM / LEFT / RIGHT` = `0..5` (pairing `(0,1)=±Y`, `(2,3)=±Z`, `(4,5)=∓X`). But `CharacterClass.EST_TRANSFER_POWER_SHIELDS_{FORE, AFT, PORT, STARBOARD, DORSAL, VENTRAL}` (`App.py` 4672–4677) — the **bridge-crew power-transfer command set** — declares port/starboard *before* dorsal/ventral, the opposite grouping. **Its ordinals are NOT shield facing indices.** Anything that bridges the crew-command layer to the shield array must remap, and a clean-room port that assumes one enum is an easy, silent, off-by-two bug.
- **OQ5 (HIGH)** — Promote and decompile the three corpus gaps above, especially `0x0056ae60`–`0x0056b830`. That is where the per-tick recharge driver lives.
- **OQ6 — ✅ CLOSED 2026-07-14. The prediction was exactly right.** The writer of the weapon hit record's hull-vs-shield flag (`+0x58`) is **`ShipClass::TestHit` (`0x005AE730`)**, and the place where "a facing gets picked and debited" is its sibling **`ShipClass::ApplyWeaponHit` (`0x005AED90`)** — consecutive vtable slots, overridden in place by `ShipClass` (`DamageableObject` base `0x00893EC8/0xECC`; override `0x00894480/0x484`). Nothing in the corpus wrote it because **neither function has a Ghidra function object** — they are `.rdata`-vtable-only bodies with zero xrefs, invisible to every grep. Recovered by raw PE disassembly.
  The shipped model: `TestHit` ray-tests the shield ellipsoid and picks a facing by dominant axis; `ApplyWeaponHit` applies a **leak ramp** — **≥60% charge absorbs 100%**; 10–60% leaks, ramping to **60% pass-through**; **<10% and the facing is not ray-tested at all**, so the shot falls through to hull geometry. Drain is `SetCurShields` (`0x0056A5C0`) at `0x005AEF75`, gated `(IsHost || !GameLive)`. Full treatment: **[damage-vfx-rendering.md § 1.1–1.2](damage-vfx-rendering.md)**.
  *Note this also closes the OQ5 question in part:* the absorption code was **not** in the `0x0056ae60`–`0x0056b830` gap, as this doc and `collision-shield-interaction.md` both predicted. That gap is real but contains something else. **The per-tick recharge driver may well still be in it — OQ5 stands.**
- **OQ7** — Recover the real `ShieldProperty` vtable address (not `0x00892fc4`, which is `ShipSubsystem`).
