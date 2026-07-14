> [docs](../README.md) / [guides](README.md) / flag-label-cascade-sweep.md

---
title: Flag-Label Cascade Sweep — Work Plan
type: how-to (work plan)
audience: re-engineer / orchestrator
created: 2026-07-14
status: SUBSTANTIALLY COMPLETE — 2026-07-14. All 32 affected docs triaged by 8 parallel agents; every Tier-C reversal found has been corrected. Residual: v5 trackers + a re-audit of targeting-system.md's collision claim.
---

# Flag-Label Cascade Sweep

**A single mislabeled global was propagating wrong conclusions through this repo since before
2026-05-28.** This page is the method and the record.

> ## ✅ SWEEP EXECUTED 2026-07-14
>
> Eight `game-reverse-engineer` agents triaged all **32** affected docs in parallel (the 29 from the
> original work-list, **plus 3 the work-list missed**: `architecture/multiplayer-mission-infrastructure.md`,
> `engine/decompiled-functions.md`, `gameplay/bridge-rendering.md`). Every Tier-C reversal they found has
> been corrected by the orchestrator. **Headline results:**
>
> **10 top-level conclusions were REVERSED — not merely misnamed:**
> 1. `protocol/wire-format-spec.md` — anti-cheat hash "dead code in MP" → **LIVE** (client emits, host validates, host kicks).
> 2. `analysis/server-side-computation-model.md` — "ALL PEERS compute repair" → **repair is HOST-ONLY**; clients early-return.
> 3. `analysis/server-side-computation-model.md` — "host draws power for all human ships" → **host EXCLUDES remote human ships**; it draws only for AI ships and its own.
> 4. `gameplay/repair-system.md` — "clients also run RepairSubsystem::Update" → **they skip the entire repair walk**.
> 5. `gameplay/repair-system.md` — opcode 0x0B "may be dead code in MP" → **receive path is provably live**.
> 6. `gameplay/objcreate-unknown-species-analysis.md` — "relay loop has NO explicit IsHost gate; clients are 'naturally filtered'" → **the gate is right there (`JZ 0x0069F705`); clients never enter the loop.** Its three "host/client/SP" paths were really **client / dedicated-server / listen-host**, with *no SP path at all*.
> 7. `networking/ship-death-lifecycle.md` — the "SP branch" of ObjectExplodingHandler → **the CLIENT branch**, and it is the one branch SP can *never* reach.
> 8. `protocol/objnotfound-requestobj-enterset-wire-format.md` — `0x006A07D0` called "the client-side sender" ×4 → **it is the HOST-side sender**; clients never emit 0x1D/0x1F.
> 9. `protocol/tgobjptrevent-class.md` — "this event is only generated on the host" → **generated on every peer in a live game**; the gate is GameLive, not IsHost.
> 10. `architecture/main-loop-timing.md` — "clients run subsystem updates too, read-only" → **clients early-return and never run them**.
>
> **2 bugs were being EXPORTED to OpenBC** by `networking/tgmessage-routing-cleanroom.md`:
> its relay rule said `is_multiplayer && transport_up` (must be **`is_host`** — otherwise every OpenBC
> *client* relays), and it claimed the `Forward` group pre-excludes the sender (it does **not** — the
> handler does a per-message remove → send → re-add, so building to the old spec would **echo every
> message back to its originator**).
>
> **2 PHANTOM BUGS were deleted** — `networking/alby-rules-cipher-analysis.md` and
> `guides/lessons-learned.md` both documented an "unexplained client/host desync" in the `0x80`
> StateUpdate flag. There was never a desync: `0x80` is simply the *client* arm of a host/client
> branch. **We had documented a bug that does not exist.**
>
> **Source code was wrong too** (`src/proxy/ddraw_main/`): the tick-trace log emits a column named
> `isHost` that reads `FA89` (GameLive) and one named `isMp` that reads `FA8A` (IsHost) — **swapped**.
> The *values* the proxy writes were always correct; only comments and column labels were wrong. Any
> past debugging that trusted those two columns was reading the wrong flag.

---

## 1. The correct semantics (settled — do not re-litigate)

| Address | **Use this label** | Meaning | **Shipped SWIG name** | The OLD, WRONG label |
|---|---|---|---|---|
| `0x0097FA88` | **HasLocalPlayer** | 1 = has a local player ship; 0 = dedicated server | `UtopiaModule::IsClient` | ~~IsClient~~ *(see below)* |
| `0x0097FA89` | **GameLive** | 1 = live MP game running; 0 = SP or pre-game | `UtopiaModule::IsMultiplayer` | ~~IsHost~~ |
| `0x0097FA8A` | **IsHost** | **1 = host OR single-player; 0 = client** | `UtopiaModule::IsHost` | ~~IsMultiplayer~~ |

### ⚠️ AMENDED 2026-07-14 — it was a SWAP, not a cyclic permutation

**The original version of this table (and of CLAUDE.md) said the three labels were a cyclic
permutation. That is wrong, and the correction matters for how you run the sweep.**

The shipped names are recoverable exactly from the SWIG export table — they were sitting there the
whole time (`reference/decompiled/06_physics_collision.c`):

| Wrapper | Address | Reads |
|---|---|---|
| `swig_UtopiaModule_IsClient` | `0x005E98B0` | `UtopiaModule + 0x88` |
| `swig_UtopiaModule_IsMultiplayer` | `0x005E99B0` | `UtopiaModule + 0x89` |
| `swig_UtopiaModule_IsHost` | `0x005E9AB0` | `UtopiaModule + 0x8A` |

So: **`0x0097FA88 = IsClient` was ALREADY the shipped name and was never wrong. Only `0x89` and
`0x8A` were swapped.** All three old labels were real names — just misassigned to the wrong bytes.

Two consequences you must internalise before touching a doc:

1. **🚨 NEVER build your find-list by grepping the label string.** `IsMultiplayer` is a **real, correct
   name for `0x0097FA89`**, and the Python API `App.g_kUtopiaModule.IsMultiplayer()` calls straight
   into it. A doc that says `IsMultiplayer` **with no address** is very likely *correct*. Renaming
   those to `GameLive()` invents a function that does not exist. `gameplay/bridge-rendering.md` was
   exactly this false positive — both its hits are legitimate Python calls, and it needs **no change**.
   **Grep the three ADDRESSES.** Conversely, two docs in this sweep (`networking/multiplayer-flow.md`,
   `architecture/main-loop-timing.md`) carry the mislabel **in prose, with no label string at all** —
   no string-grep will ever surface them.

2. **We keep `HasLocalPlayer` over the shipped `IsClient` deliberately.** The shipped name is a
   misnomer in the original source: `0x0097FA88` is **1** in single-player (`PlayWindow` ctor) and
   **1** on a listen host (the self-announce gate at `09_multiplayer_game.c:6294` is `IsHost && FA88`).
   It is 0 **only** on a dedicated server. "HasLocalPlayer" is what the byte actually means; `IsClient`
   is what the original devs called it. Note the equivalence so nobody "re-corrects" it back.

**`IsHost` (`0x0097FA8A`) is now proven four ways** (re-verify if you doubt it, don't assume):

1. **The SWIG export table names it** — `swig_UtopiaModule_IsHost` @ `0x005E9AB0` reads `+0x8A`.
   This is ground truth and is independent of every doc in the repo.
2. The PlayWindow constructor (`0x00405C10`, `01_core_engine.c:2020`) sets it to **1** when there is
   no network object at all (`DAT_0097fa78 == 0`) — i.e. single-player. A flag named "IsMultiplayer"
   cannot be **set** on the one path taken precisely when there is no network. Backwards on its face.
3. The StateUpdate broadcaster (`0x0069EE50`) branches on it: set → walk the 16-entry peer table and
   serialize per peer (host); clear → send only the local ship to the host (client).
4. At `0x0069CA60`, the branch `IsHost && !HasLocalPlayer` is the one that loads the TGL string
   **`"Dedicated Server"`**. The binary names the configuration in its own string table.

> `MultiplayerGame_Start` (`0x00438C70`) is **absent from `reference/decompiled/`**. The 2026-05-28
> cascade cited it as decisive. Do not depend on it; use the four proofs above. Note also that
> `MultiplayerGame_Ctor` (`0x0069E590`) writes **only `FA89`** — `power-system.md` used to cite it as
> writing all three "explicitly per mode". It does not. Do not repeat that citation.

---

## 2. Why this is NOT a find-and-replace

**The existing CLAUDE.md note says "only the human-readable flag NAMES are wrong; the binary BEHAVIOR
in those docs is correct." That assumption is false, and we have a proven counter-example.**

`docs/protocol/subsystem-integrity-hash.md` concluded the anti-cheat hash was **"dead code in
multiplayer"** and built an entire "Dead Code Proof" section on it. That conclusion existed *only*
because the flag was labeled `IsMultiplayer`. Under the correct label, the sender gate (`!IsHost` = *I
am a client*) and the receiver gate (`IsHost`) are **exact complements** — every client emits the hash,
the host validates it, ≥1×/sec/ship. **The anti-cheat is LIVE.**

The damage was not cosmetic:

- The doc reached **the opposite of the truth** about a security feature.
- It **certified our own binary patch** (`PatchSubsystemHashCheck`, `0x005B22B5`) as a safe no-op —
  when that patch is in fact **load-bearing**, and is the only thing stopping our dedicated server from
  booting every player who joins.
- The false kicks we actually observed were never consistent with "dead code." **That was the tell, and
  it was ignored for six weeks.**

**A `sed` across 33 files would produce correct-looking names sitting on top of possibly-inverted
claims — which is worse than leaving them visibly wrong.** Every doc needs its conclusion re-derived.

---

## 3. The triage question (ask this per doc)

For each occurrence, ask **"does the finding survive the rename?"**

- **Tier A — MENTION.** The doc names the address in a globals table or an aside; no reasoning hangs
  off it. → Fix the label. Done.
- **Tier B — GATE.** The doc describes a code path gated on the flag ("in MP the sender does X"). The
  *mechanics* are probably right but the *role attribution* is probably inverted (client↔host, or
  MP↔SP). → Rewrite the role attribution. Re-check any "always/never" claim.
- **Tier C — CONCLUSION.** The doc draws a behavioral, security, or architectural conclusion *from* the
  flag ("this is dead code", "the host validates nothing", "this only runs in single-player"). →
  **Re-derive from `reference/decompiled/` before writing anything.** These are where the real bugs
  live.

Watch for these tells of a Tier-C inversion:

- Any claim that two gates are **"mutually exclusive"** — under the correct labels they are usually
  **complements**. (This is exactly what broke the integrity-hash doc.)
- Any claim that a multiplayer feature is **dead / never runs / unreachable**.
- Any claim of the form **"only in single-player"** — SP sets `IsHost = 1`, so this is often backwards.
- Any **host-vs-client authority** claim.
- Any place a doc reassures you the behavior is fine even though the name is wrong.

---

## 4. Work-list (33 docs)

Four are **DONE** — use them as exemplars, especially the first two.

| Status | Doc | Notes |
|---|---|---|
| ✅ DONE | `protocol/subsystem-integrity-hash.md` | **Tier C — conclusion fully REVERSED.** The reference exemplar |
| ✅ DONE | `protocol/stateupdate.md` | **Tier B/C** — role labels fixed; 0x20/0x80 are role-determined; OQ5 closed |
| ✅ DONE | `gameplay/ship-navigation.md` | Re-audited wholesale for other reasons |
| ✅ DONE | `gameplay/targeting-system.md` | Name-only fix |

> ### ✅ The prioritized list below has been WORKED (2026-07-14). Retained as the audit record.
>
> **Docs found CLEAN, no change needed:** `gameplay/bridge-rendering.md` (false positive — both hits are
> legitimate Python `App.g_kUtopiaModule.IsMultiplayer()` calls, which correctly read `+0x89`);
> `gameplay/repair-event-object-ids.md`; `gameplay/repair-tractor-analysis.md`; and the whole
> **combat/collision family** (`combat-mechanics-re`, `weapon-firing-mechanics`,
> `collision-detection-system`, `collision-rate-limiting`, `collision-shield-interaction`) — those five
> were already correctly swept by the 2026-07-13/14 re-audits and survived a deliberate attempt to
> refute them.
>
> ### Still open
> - **The three `v5-validation-status.md` trackers** — rows not yet updated to reflect the reversals.
> - **`gameplay/targeting-system.md`** — its §6 collision-storm claim ("the rate limiter's target gate is
>   never satisfied, so the cooldown never takes the short path") is **REFUTED**: the target check is a
>   **bonus**, not a penalty — it *skips* the distance ladder, and the ladder can only ever *lengthen*
>   the cooldown. A permanently-NULL target makes the server **stricter**, predicting *fewer* collision
>   events. That section needs a retraction banner. (CLAUDE.md has already been corrected.)
> - **`0x005AF9C0`** (`ShipClass::CollisionEffectHandler`) has **no Ghidra function body** and is the
>   missing caller of the rate limiter. Recovering it by raw PE disassembly is the highest-value next
>   step for the collision-storm investigation.

**Prioritized remainder** — ordered by blast radius, not by hit count. Suspected tier in brackets.

| Priority | Doc | Why it's dangerous |
|---|---|---|
| 1 | `analysis/server-side-computation-model.md` | **[C]** Its entire subject *is* host/client authority. Highest inversion risk in the repo |
| 2 | `protocol/wire-format-spec.md` | **[B/C]** Hub doc — other docs inherit from it. Fix early to stop re-propagation |
| 3 | `gameplay/repair-system.md` | **[C]** The repair-tractor re-audit **already found this doc's host gate inverted** (it is a network-emit gate, not a gameplay gate). Likely more |
| 4 | `gameplay/power-system.md` | **[B/C]** Cross-anchor for many docs |
| 5 | `gameplay/objcreate-unknown-species-analysis.md` | **[B/C]** Very high hit count |
| 6 | `protocol/pythonevent-wire-format.md` | **[B/C]** Wire-format + authority claims |
| 7 | `networking/ship-death-lifecycle.md` | **[B/C]** Authority-sensitive |
| 8 | `gameplay/damage-system.md` | **[B/C]** Authority-sensitive |
| 9 | `gameplay/repair-event-object-ids.md` | [B] |
| 10 | `protocol/set-phaser-level-protocol.md` | [B] |
| 11 | `networking/tgmessage-routing-cleanroom.md` | [B] — clean-room spec, so errors export downstream |
| 12 | `protocol/tgmessage-routing.md` | [B] |
| 13 | `architecture/dedicated-server.md` | [B] — `HasLocalPlayer` matters here specifically |
| 14 | `gameplay/repair-tractor-analysis.md` | [B] — already re-audited once; verify labels only |
| 15 | `gameplay/combat-mechanics-re.md` | [B] |
| 16 | `gameplay/weapon-firing-mechanics.md` | [B] |
| 17 | `gameplay/self-destruct-pipeline.md` | [B] |
| 18 | `gameplay/collision-detection-system.md` | [A/B] |
| 19 | `gameplay/collision-rate-limiting.md` | [A/B] |
| 20 | `protocol/python-messages.md` | [A/B] |
| 21 | `protocol/objnotfound-requestobj-enterset-wire-format.md` | [A] |
| 22 | `gamemode-system.md` | [A/B] |
| 23 | `analysis/empty-stateupdate-root-cause.md` | [A/B] |
| 24 | `networking/alby-rules-cipher-analysis.md` | [A] |
| 25 | `architecture/architecture-overview.md` | [A] |
| 26 | `engine/function-map.md` | [A] — bulk table |
| 27 | `guides/reading-decompiled-code.md` | [A] |
| 28 | `guides/lessons-learned.md` | [A] — **add the cascade itself as a lesson** |
| — | the three `v5-validation-status.md` trackers | Update rows **after** their docs are swept |

Docs that mention an address but showed **no** wrong-label string still deserve a Tier-A glance:
`architecture/main-loop-timing.md`, `protocol/collision-effect-protocol.md`,
`protocol/tgobjptrevent-class.md`, `gameplay/collision-shield-interaction.md`,
`networking/multiplayer-flow.md`, `engine/v5-validation-status.md`.

---

## 5. Suggested execution

Parallelize with `game-reverse-engineer` agents (they may **not** modify docs — orchestrator writes).

1. **Triage pass.** Fan out ~6 agents over the 29 remaining docs. Each returns, per doc: every
   flag occurrence, its tier (A/B/C), and — for B and C — **whether the conclusion survives the
   rename**, verified against `reference/decompiled/`. Instruct them explicitly to hunt the Tier-C
   tells in §3 and to try to *refute* each surviving conclusion.
2. **Fix Tier A in bulk.** Mechanical; safe to batch.
3. **Fix Tier B/C one doc at a time**, highest priority first, re-deriving each conclusion. Add a
   dated correction banner in the house style (see `subsystem-integrity-hash.md`).
4. **Update the three v5 trackers** last.
5. **Retire the stale CLAUDE.md note.** Once the sweep is done, replace the "~28 downstream docs /
   mass-fix deferred / behavior is correct" paragraph — it is now both wrong and obsolete.

**Guard against the classic failure:** never let your evidence be downstream of the names you are
auditing. Verify against `reference/decompiled/` and the SWIG export table, not against another doc.

---

## 6. Related

- [CLAUDE.md § Key Globals](../../CLAUDE.md) — the corrected table and the cascade warning
- [subsystem-integrity-hash.md](../protocol/subsystem-integrity-hash.md) — the worked exemplar
- `.claude/agent-memory/game-archaeology-specialist/cascade-verification-flags-20260528.md` — the
  original (correct) flag verification whose conclusions never got applied downstream
