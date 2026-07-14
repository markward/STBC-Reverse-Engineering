---
name: bridge-crew-game-layer
description: Bridge-crew GAME layer resolved in Ghidra (91 functions renamed) — CharacterClass full vtable (79 slots), BridgeObjectClass crew-reaction dispatch, BridgeSet, CharacterAction. Corrects 5 claims in docs/gameplay/bridge-character-system.md.
metadata:
  type: reference
---

# Bridge-crew GAME layer — Ghidra resolution pass, 2026-07-14

91 functions renamed in the live Ghidra DB (`~/stbc`). Naming oracle: the SWIG wrapper that
direct-calls the impl. See [[swig-name-recovery-technique]] and [[character-class]].

## Address territory (now named)
| Range | Class |
|---|---|
| 0x00660880 – 0x006648C0 | **BridgeObjectClass** (0x8019) |
| 0x00665CC0 – 0x00665F80 | **BridgeSet** (0x80D2) |
| 0x00666CF0 – 0x0066F600 | **CharacterClass** (0x8016) |
| 0x0066F670 – 0x00671100 | **CharacterAction** (0x8018) |

## CharacterClass vtable @ 0x008948AC — CLOSES OPEN ITEM #1
**79 slots, 0x13C bytes** (0x008948AC .. 0x008949E4). Next vtable begins at 0x008949E8.
Recovered by `get_xrefs_from` on each 4-byte slot (Ghidra has NOT defined the vtable as data, so
`list_data_items` and a single `get_xrefs_from` on the base both return only slot 0 — you must walk
address-by-address). **This technique generalizes to every vtable in the binary.**

Overrides living in the CharacterClass compilation unit (the interesting ones):
| Off | Addr | Note |
|---|---|---|
| +0x00 | 0x006673F0 | scalar-deleting dtor |
| +0x04 | 0x00667340 | (thunk, not a defined function) |
| +0x08 | 0x00667350 | **IsA(classID)** |
| +0x10 | 0x0066DC60 | override (undefined func) |
| +0x14 | 0x0066E220 | override (undefined func) |
| +0x18 | 0x0066EBF0 | **post-load object-ID fixup** — resolves Menu(+0x14C), StatusBox(+0xD4) and every TGL-map entry via GetObjectFromID (0x006F0EE0) |
| +0x1C | 0x0066ECB0 | override (undefined func) |
| +0x20 | 0x006F15C0 | GetPyObject (base) |
| +0x64 | 0x00419890 | GetAnimNode (base) |
| +0x94 | **0x0066DAC0** | **CharacterClass override — world position getter** (used by DoCrewReactions) |
| +0xB8 | 0x00666D30 | override |
| +0xBC | 0x00666D60 | override |
| +0xE8 | 0x004360C0 | GetBoundingBox (base) |
| +0x108..+0x138 | 0x0066EE50, 0x0066F5F0, 0x0066F450, 0x0066F460, 0x0066F480, 0x0066F4A0, 0x0066F5C0, 0x0066F540, 0x0066F290, 0x0066F2A0, 0x0066F2C0, 0x0066F2E0, 0x0066EF50 | CharacterClass streaming/serialization block |

Base-class slots (unchanged): +0x0C 0x006F1650 · +0x24..+0x2C 0x006673B0/C0/D0 · +0x30..+0x48
0x006F2750/2790/3400/3500/26E0/2710/2730 · +0x4C 0x006673E0 · +0x50 0x006D9240 · +0x54 0x00669680 ·
+0x58..+0x60 0x00430D30/0x00419880/0x00430E20 · +0x68..+0x90 0x004315C0/0x00430FB0/0x004198D0/
0x00430E50/0x00419900/0x004198E0/0x00430F00/0x00430F50/0x004198F0/0x00430EB0/0x00430EE0 ·
+0x98..+0xB4 0x00430E70/0x00430F70/0x00430F90/0x00431060/0x00431130/0x004319D0/0x00431A30/0x00431A90 ·
+0xC0..+0x104 0x00430B70/0x00430D10/0x00419920/30/40/50/0x00435310/0x00435370/0x004353B0/0x00419960/
0x004360C0/0x00435670/0x004356A0/0x004359D0/0x00435DC0/0x00435E40/0x004366E0/0x004367F0

## THE ENGINE-DRIVEN HIT-REACTION PATH (previously undocumented at C++ level)

`BridgeObjectClass::DoCrewReactions` = **0x006642B0** (oracle: swig 0x006037D0).

1. **A gate exists** (missed by the doc): `DAT_0097E238` (PlayWindow) non-null, and the object from
   `FUN_004069B0` (= `*(PlayWindow+0x54)`, the **Game** object — it also holds the alert level at
   `+0x238`) must have `+0x150 == 0` and `+0x14C >= DAT_008E5C18`.
   **CORRECTION (2026-07-14): calling this "the graphics-detail global" was UNVERIFIED and is
   probably wrong.** `DAT_008E5C18` is a writable .data float whose image initializer is **FLT_MAX**
   (0x7F7FFFFF), with a setter at 0x0065C3F4 / getter at 0x0065C410, and ~20 readers scattered across
   damage, netcode and UI — it behaves like a shared sentinel, not a detail level. The meaning of
   `Game+0x14C` / `+0x150` is an **open question**. Do not cite a "detail level threshold" as fact.
2. **Hardpoint → verb.** `GetHardpointProperty(0x8141, name)` (0x00663DB0), then the property's
   virtual class-ID (`vt+0x04`):
   - `0x8142` → **return, no reaction**
   - `0x8143` → verb `"React"`, maxDist **36.0**, directional
   - `0x8144` → verb `"HitHard"`, maxDist ∞, plus a **60.0** blast radius
   - hardpoint == NULL → verb `"Hit"`, maxDist ∞, non-directional
3. **Per character** (`CharacterClass_GetObjectsInSet` 0x00666D90 enumerates class 0x8016 in the set):
   `d = |charPos(vt+0x94) − hardpointWorldPos(prop+0x54..+0x5C)|`
   - HitHard **and** `d >= 60.0` → key `"<Location>Fly"` — the character is **thrown**
   - else if `d < maxDist` → key `"<Location><Verb>[Left|Right]"` (Left/Right chosen by the **sign of
     the X delta**), **plus the suffix `"Standing"` if `IsStateSet(CS_STANDING)`**
   - `ClearExtraAnimations()`; `if (!IsGoingToAnimate()) PlayAnimation(key, -1, 0)`
     (`-1` ⇒ CAT_NON_INTERRUPTABLE, no done event)

`BridgeObjectClass::DoCrewReactionsAll(bool bHard)` = **0x00664660** — no hardpoint, no distance test,
no Left/Right, no Fly. Every character plays `"<Location>Hit[Hard][Standing]"`. Only caller is
`OnHullDamageEvent`.

`BridgeObjectClass::OnHullDamageEvent` = **0x006648A0**. **`DoHullDamage` is a *Python* function that
C++ calls UP into** — `TG_CallPythonFunction("Bridge.bridgeeffects", "DoHullDamage", hullPct)`
(`Bridge/bridgeeffects.py:191`). It also finds `"maincamera"` in the set and shakes it
(4.0/2.0 below the `DAT_00889190` hull threshold, 2.0/1.0 above). A second, rate-limited path
(`bridge+0x78` = last-effect timestamp, cooldown `DAT_008887A8`) re-fires DoHullDamage.

## Contradictions with docs/gameplay/bridge-character-system.md
1. **§6.4 reads `DoHullDamage()` as a BridgeObjectClass C++ method.** It is not — it is Python, and
   the call direction is C++ → Python. There is no `swig_BridgeObjectClass_DoHullDamage`.
2. **§4.4 / §6.4 hit-reaction key table is incomplete.** Missing the `Standing` suffix and the
   `<Location>Fly` blast key. Both are registered in the shipped scripts (`XHitHardStanding`,
   `EBG1MHitStanding`, `EBG2MFly`).
3. **§6.4 omits the detail-level gate.** Crew reactions can be disabled.
4. **§3.2 struct table is missing three fields:** `+0x68` = **head NIF path** (strdup'd alongside the
   body path in `InitFromNIFs` 0x00667ED0); `+0xB0` = **0x4C-byte lip-sync/facial-morph controller**
   (allocated in `AttachHeadToBody` 0x00667D60); and `+0x98` is not a static "float 0.5" — it is the
   **head-look blend rate**, decayed every frame and floored at 0.15f by `UpdateHeadLookAt`
   (0x0066A2E0).
5. **§11 Open Item #1 (vtable) is CLOSED** — see the table above.

## Gotchas
- **0x0066D350 (AnimationDoneHandler) and 0x0066D450 (MenuEventHandler) are NOT defined functions**
  in the Ghidra DB — only `LAB_` symbols. Their identity is nailed by
  `CharacterClass_RegisterHandlerDebugNames` (**0x0066D1F0**), which passes the literal strings
  `"CharacterClass::AnimationDoneHandler"` / `"CharacterClass::MenuEventHandler"` with those
  addresses. Same for many vtable targets (0x0066DAC0, 0x00666D30, 0x0066DC60, 0x0066E220…).
  **Ghidra's auto-analysis left large chunks of this compilation unit undefined.**
- `CharacterClass::SetDatabase` (0x0066DC10) is *not* a plain setter — it resolves a TGL database by
  name and returns it.
- `CharacterAction::SetSkipAllLines` writes a **global** (`DAT_00991DEC`), not an instance field.
  `SetAllowExtras`/`SetWalkOnChance`/`SetToolTipsEnabled`/`SetCollisionAlertEnabled` are likewise
  class-level globals at `DAT_00957160..0x00957169`; per-line-type volumes are a table at
  `DAT_0095716C`.
