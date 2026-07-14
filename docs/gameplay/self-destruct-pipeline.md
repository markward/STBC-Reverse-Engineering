> [docs](../README.md) / [gameplay](README.md) / self-destruct-pipeline.md

---
title: Self-Destruct Complete Pipeline Analysis
type: reference + explanation
audience: re-engineer
validated: 2026-07-14
methodology: FUNCTION_DOC_WORKFLOW_V5
binary:
  name: stbc.exe
  size: 6182400
  base: 0x00400000
status: verified
evidence:
  - claim: "0x005AF5F0 is ShipClass::DestroySystem(ShipSubsystem*), __thiscall — NOT a self-destruct-specific 'DoDamageToSelf'. Ground truth: the SWIG wrapper swig_ShipClass_DestroySystem @0x0060BEE0 tail-calls it with (ship, subsystem)."
    address: 0x005AF5F0
    function: ShipClass__DestroySystem
    confidence: high
    note: "C1 (2026-07-14). Ghidra types it __cdecl and drops `this`; the 2026-05-28 pass read that artifact as a genuine 1-arg signature and invented a `subsystem+0x40 parent backref` to explain the missing ship. Both are retracted. The ship arrives in ECX from the caller."
  - claim: "ship+0x2C4 is the HULL, not the PowerSubsystem. Ground truth: swig_ShipClass_GetHull @0x00609F70 returns *(ship+0x2C4)."
    address: 0x00609F70
    function: swig_ShipClass_GetHull
    confidence: high
    note: "C2 (2026-07-14). Agrees with docs/gameplay/hull-subsystem.md (HullClass 0x8027 at ship+0x2C4) and docs/gameplay/damage-system.md, both of which already had this right. The prior doc's 'self-destruct one-shots the reactor, which cascades' thesis is FALSE and is deleted — it one-shots the hull. Its supporting cite to 'power-system.md C1' was FABRICATED: power-system.md never mentions ship+0x2C4. See OQ4."
  - claim: "0x005AF4A0 is the general-purpose ShipClass::DamageSystem(subsystem, float damage, attacker, int forceKill). SWIG wrapper swig_ShipClass_DamageSystem @0x0060BDE0 parses format string \"OOf|Oi\"."
    address: 0x005AF4A0
    function: ShipClass__DamageSystem
    confidence: high
    note: "C3 (2026-07-14). Not a self-destruct 'inner'. It is the shared damage primitive reached by weapons, collisions and AoE. Reconciles with docs/gameplay/damage-system.md, which already named it DamageSystem."
  - claim: "DestroySystem(sys) is exactly DamageSystem(sys, sys->GetMaxCondition(), attacker=NULL, forceKill=1). Self-destruct therefore == DamageSystem(hull, hull->GetMaxCondition(), NULL, 1)."
    address: 0x005AF5F0
    confidence: high
    note: "This is byte-for-byte the same operation as the commented-out Python PlayerSelfDestruct prototype and as PlainAI/SelfDestruct.py. The prior doc's claim that the C++ path is 'more thorough' than the Python one is retracted — they are the same call."
  - claim: "ShipClass::Die at 0x005AFEA0 fires only when the damaged subsystem IsCritical(). 0x0056C330 is ShipSubsystem::IsCritical (property+0x24), NOT 'IsDead'."
    address: 0x005AFEA0
    function: ShipClass__Die
    confidence: high
    note: "C5 (2026-07-14). The prior doc omitted the IsCritical gate entirely. It is the sole predicate that converts subsystem destruction into ship death — and it is the reason self-destruct must target the hull rather than any convenient subsystem."
  - claim: "ship+0x14C is DamageableObject::LifeTime (a death countdown in seconds), NOT hull HP. DAT_008E5C18 = FLT_MAX is its 'not dying' sentinel: FLT_MAX means ALIVE, a finite value means DYING."
    address: 0x008E5C18
    confidence: high
    note: "C6 (2026-07-14). Ground truth: swig_DamageableObject_IsDying evaluates exactly `*(float*)(obj+0x14C) < DAT_008E5C18`. The 2026-05-28 'C2' correction had the polarity INVERTED (it claimed hullHP is overwritten TO FLT_MAX once dying). No code writes FLT_MAX to mark a ship dying; the only FLT_MAX writes are the ctor and the post-explosion reset."
  - claim: "ObjectExplodingEvent (0x30 bytes, vtable 0x0088A178) field map: +0x10 = event type 0x0080004E, +0x0C = destination (the dying ship), +0x28 = FiringPlayerID, +0x2C = Lifetime (float)."
    address: 0x005AFEA0
    confidence: high
    note: "C7 (2026-07-14). Field names from SWIG (ObjectExplodingEvent_Set/GetFiringPlayerID, Set/GetLifetime). The prior doc's 'event+0x2C = hullHP' is retracted — it is the explosion Lifetime."
  - claim: "The 9.5s explosion duration is NOT a constant. Python Effects.ObjectExploding rolls GetRandomNumber(100)/10.0 + 5.0 — a uniform random lifetime in [5.0, 15.0) in 0.1s steps — and writes it to ship+0x14C, which ShipClass::Die then copies into event+0x2C."
    address: 0x005AC250
    confidence: high
    note: "C8 (2026-07-14). 9.5f / 0x41180000 appears nowhere in this path in the corpus. '9.5' was one random sample the 2026-02-21 trace happened to capture, which the prior doc then enshrined as stock behavior and as an OpenBC fix target."
  - claim: "ET_OBJECT_EXPLODING (0x0080004E) is handled by MultiplayerGame::ObjectExplodingHandler at 0x006A1240, registered UNCONDITIONALLY on both host and client — not by HostEventHandler at 0x006A1150."
    address: 0x006A1240
    function: MultiplayerGame__ObjectExplodingHandler
    confidence: high
    note: "C9 (2026-07-14). HostEventHandler (0x006A1150) is bound only to event types 0x008000DF / 0x00800074 / 0x00800075, inside the host-only registration block. Both bodies are Ghidra holes and were recovered by raw PE disassembly."
  - claim: "TopWindow::SelfDestructHandler at 0x0050D070 reads exactly TWO globals: 0x0097FA89 (GameLive) and 0x0097FA8A (IsHost). 0x0097FA88 is never touched. Body 0x0050D070-0x0050D14A inclusive (0xDB = 219 bytes), __thiscall, ret 4."
    address: 0x0050D070
    function: TopWindow__SelfDestructHandler
    confidence: high
    note: "C10 (2026-07-14). The prior doc's evidence block asserted a three-global gate. The three-PATH narrative survives; the flag names and the global count did not."
  - claim: "The offline-path guard reads UtopiaApp (0x009A09D0) +0x8C and bails when the value is 2 or 3. This is UtopiaModule::IsGamePaused() inlined — swig_UtopiaModule_IsGamePaused @0x005E8DC0 is literally that predicate. It is a PAUSE guard, not a 'TestMenuState' guard, and it exists only on the offline path."
    address: 0x009A09D0
    confidence: high
    note: "C11 (2026-07-14). Consistent with the CLAUDE.md correction that 0x009A09D0 is the UtopiaApp singleton and +0x8C is pause state."
  - claim: "Opcode 0x13 payload is 1 byte (the opcode). TGMessage alloc 0x40 at 0x0050D0A1; opcode byte written at 0x0050D0CE; host connection ID read from network+0x20 at 0x0050D0D8; directed send via 0x006B4C10."
    address: 0x0050D070
    confidence: high
  - claim: "The 0x13 message is UNRELIABLE — but not because of the trailing 0 argument to SendTGMessage. Reliability lives on the message (TGMessage+0x3A = reliable, +0x3B = ordered); the base TGMessage ctor at 0x006B82A0 leaves both 0 and this handler never overrides them."
    address: 0x006B82A0
    confidence: high
    note: "C12 (2026-07-14). Every derived TGMessage subclass ctor sets reliable=1; self-destruct uses the raw base class. Consequence: a dropped self-destruct request is never retransmitted, never ACKed, and the sender gets no confirmation."
  - claim: "The sender's identity is read from TGMessage+0x0C, not from a TGBufferStream. MultiplayerGame_ReceiveMessage passes *(TGEvent+0x28) — the TGMessage container — to the handler."
    address: 0x006A01B0
    function: HostMsgHandler
    confidence: high
  - claim: "OQ1 CLOSED. FUN_005AF5F0 has SIX call sites, not five. The three previously-unidentified 'bare code' sites are: 0x005AFD56 (a ShipClass destruct executor), 0x005B355B (the DestroyBrokenSystems sweep, gated on ship+0x2EB), and 0x006A0E18 (MultiplayerGame::DeletePlayerHandler, registered at 0x006A0CA0). The sixth is the SWIG wrapper at 0x0060BF64."
    address: 0x005AF5F0
    confidence: high
    note: "None of the three is a 'damage cascade' as the prior doc's inferred labels guessed."
  - claim: "String \"TopWindow::SelfDestructHandler\" at 0x008E2354; \"SELF_DESTRUCT_REQUEST_MESSAGE\" at 0x00952F44; \"ET_INPUT_SELF_DESTRUCT\" at 0x00953920 (event type 0x008001DD)."
    address: 0x008E2354
    confidence: high
  - claim: "DAT_00888B54 = 0.0f (DestroySystem NULL-subsystem return). DAT_00888A78 = 0.01f (used twice in DamageSystem: the 1% Invincible clamp and the additive epsilon on the disabled-percentage floor)."
    address: 0x00888A78
    confidence: high
companions:
  - docs/gameplay/damage-system.md
  - docs/gameplay/hull-subsystem.md
  - docs/gameplay/repair-system.md
  - docs/networking/ship-death-lifecycle.md
  - docs/protocol/game-opcodes.md
---

> [!CAUTION]
> **2026-07-14 re-audit against `reference/decompiled/` — the prior version of this doc was substantially wrong, including two of the three "corrections" it introduced on 2026-05-28.**
>
> Four independent audit passes (client handler, damage primitive, death chain, Python layer), cross-checked against the SWIG export table (project ground truth) and against raw PE disassembly for the Ghidra holes, converged on the same set of errors. The **narrative shape** of the old doc — Ctrl+D, three paths, a 1-byte request to the host, normal death pipeline — survives intact. Almost every **mechanism** underneath it did not.
>
> | # | Retracted claim | Truth |
> |---|---|---|
> | C1 | `0x005AF5F0` = "DoDamageToSelf", 1-arg `(subsystem*)`; ship recovered via a `subsystem+0x40` backref | `ShipClass::DestroySystem`, `__thiscall(ship*, subsystem*)`. Ghidra dropped `this`; the backref story was invented to explain the gap. The 2026-05-28 "Clar1" was a regression — the *original* 2-arg reading was right. |
> | C2 | `ship+0x2C4` = PowerSubsystem; self-destruct "one-shots the reactor, which cascades" | `ship+0x2C4` = **Hull**. Self-destruct one-shots the **hull**. There is no reactor cascade. |
> | C3 | `0x005AF4A0` = "DoDamageToSelf_Inner" | `ShipClass::DamageSystem` — the *general* damage primitive shared with weapons, collisions and AoE. |
> | C4 | `ship+0x2E9` triggers a "cascade auto-self-destruct" | `ship+0x2E9` = **Invincible**. The branch *prevents* death — it parks a critical system at 1% of max instead. Exactly backwards. |
> | C5 | (omitted entirely) | `ShipSubsystem::IsCritical` is the **sole** predicate turning subsystem destruction into ship death. `0x0056C330` is `IsCritical`, not "IsDead". |
> | C6 | `ship+0x14C` = hull HP; FLT_MAX is written to *mark* a ship dying | `ship+0x14C` = **LifeTime** (death countdown). FLT_MAX means **alive**. Polarity inverted. |
> | C7 | `event+0x2C` = hullHP | `event+0x2C` = explosion **Lifetime** (float). |
> | C8 | Explosion lasts a fixed **9.5s** | Lifetime is **rolled at random in [5.0, 15.0)** by Python `Effects.ObjectExploding`. 9.5 was one sampled trace value, mistaken for a constant — and then written into the OpenBC fix list. |
> | C9 | `HostEventHandler` (0x006A1150) forwards the death event | `MultiplayerGame::ObjectExplodingHandler` (**0x006A1240**) does. |
> | C10 | Handler gates on three globals incl. `0x0097FA88` | Two globals only: `GameLive` + `IsHost`. `0x0097FA88` is never read. |
> | C11 | SP path checks a "TestMenuState" | It is `IsGamePaused()` inlined (UtopiaApp+0x8C ∈ {2,3}), offline path only. |
> | C12 | Appendix: repair-list events "NOT involved" | They **are** — via a two-hop chain. The doc contradicted its own trace section. |
>
> **OQ1, OQ2 and OQ3 are all closed** (see [Closed Questions](#closed-questions)).

---

## Executive Summary

Self-destruct is a shipped, working feature: any player can destroy their own ship with a key press (Ctrl+D by default, **rebindable in the options menu**). There is no confirmation dialog, no countdown, and no abort.

Mechanically it is a **single call to the ordinary damage primitive**, aimed at the hull:

```
ShipClass::DamageSystem( hull, hull->GetMaxCondition(), attacker = NULL, forceKill = 1 )
```

That is all it is. Everything else — the explosion, the scoring, the replication — is the *normal* ship-death pipeline, which self-destruct enters through the front door like any other lethal hit. The only things that distinguish it are that the attacker is `NULL` (hence no kill credit) and that the damage is applied to the hull directly rather than arriving through a weapon.

In multiplayer, a **client** cannot apply the damage itself. It sends a **1-byte request** (opcode `0x13`, HostMsg) to the host, and the host performs the call on its behalf. The host and the single-player game skip the network entirely and call it locally.

**Why the hull, specifically?** Because `ShipClass::Die` only fires when the destroyed subsystem is flagged **critical** — and the hull is the critical subsystem. Destroying any non-critical subsystem to zero, however forcefully, does not kill the ship. This gate is the load-bearing mechanism of the whole feature and the prior version of this doc missed it.

---

## Key Functions

| Address | Real name (SWIG-verified where noted) | Signature | Role |
|---|---|---|---|
| 0x0050D070 | `TopWindow::SelfDestructHandler` | `__thiscall(this, pEvent)` | Client-side input handler. Local kill, or network request. 219 bytes. |
| 0x006A01B0 | `MultiplayerGame::HostMsgHandler` (opcode 0x13) | `__thiscall(this, TGMessage*)` | Host-side: resolve sender → ship, destroy its hull. 42 bytes. |
| 0x005AF5F0 | `ShipClass::DestroySystem` ✔SWIG | `float __thiscall(ship*, subsystem*)` | Convenience wrapper: full-max-condition, forced, unattributed damage. |
| 0x005AF4A0 | `ShipClass::DamageSystem` ✔SWIG | `float __thiscall(ship*, subsystem*, float dmg, void* attacker, int forceKill)` | **The** damage primitive. Returns *overkill*. |
| 0x005AFEA0 | `ShipClass::Die` | `__thiscall(ship*, void* attacker)` | Death chain: stop weapons, zero weapon subsystems, run the Python explosion script, post ET_OBJECT_EXPLODING. |
| 0x005AC250 | `ShipClass::TriggerExplosionScript` | `__thiscall(ship*)` | Calls into Python (`Effects.ObjectExploding` by default). **This is where the explosion lifetime is rolled.** |
| 0x006A1240 | `MultiplayerGame::ObjectExplodingHandler` | event handler | Host: serialize death event → opcode 0x06 → "NoMe" group. Client: adopt the wire lifetime, run the explosion script. |
| 0x006A1AA0 | `GetShipFromPlayerID` | `__cdecl(int netPlayerID) -> ship*` | Linear scan of all Sets for an object whose `+0x2E4` matches. |
| 0x0056C310 | `ShipSubsystem::GetMaxCondition` ✔SWIG | `__fastcall(sys*) -> float` | Reads `property(+0x18) + 0x20`. |
| 0x0056C330 | `ShipSubsystem::IsCritical` ✔SWIG | `__fastcall(sys*) -> bool` | Reads `property(+0x18) + 0x24`. **Not "IsDead".** |
| 0x0056C470 | `ShipSubsystem::SetCondition` | `__thiscall(sys*, float)` | Writes condition, clamps to max, fires ET_SUBSYSTEM_HIT. |
| 0x0056B960 | `ShipSubsystem::GetDisabledPercentage` ✔SWIG | `__fastcall(sys*) -> float` | Reads `property + 0x40`. |
| 0x004069B0 | `GetPlayerShip` | `__cdecl() -> ship*` | `PlayWindow(0x0097E238) ? *(PlayWindow+0x54) : NULL`. |

### Ship field map (relevant slice)

| Offset | Field | Notes |
|---|---|---|
| `+0x14C` | **LifeTime** (float) | Death countdown, seconds. `FLT_MAX` = **alive**. Finite = dying. |
| `+0x150` | **HasExploded** (byte) | Set when the countdown expires. Never reset. An object with this set is inert. |
| `+0x244` | (special state) | Cleared on death. |
| `+0x284` | Subsystem list head | Walked by the weapon-shutdown and DestroyBrokenSystems passes. |
| `+0x2C4` | **Hull** | ✔`swig_ShipClass_GetHull`. **Not the PowerSubsystem.** |
| `+0x2E4` | **NetPlayerID** | ✔SWIG. What `GetShipFromPlayerID` matches on. |
| `+0x2E9` | **Invincible** (byte) | ✔`swig_ShipClass_IsInvincible`. Clamps critical systems to 1% instead of killing. |
| `+0x2EA` | **Hurtable** (byte) | ✔`swig_ShipClass_IsHurtable`. If 0, all damage is refused. |
| `+0x2EB` | **DestroyBrokenSystems** (byte) | ✔SWIG. Gates the subsystem-sweep caller at 0x005B355B. |
| `+0x2F4` | Explosion script override | `"Module.Function"` string, split on the last `.`. Mods can replace `Effects.ObjectExploding`. |

### Subsystem field map (relevant slice)

| Offset | Field |
|---|---|
| `+0x04` | TGObject ID (the payload of ET_SUBSYSTEM_HIT) |
| `+0x18` | → property/template object (holds max condition, critical flag, disabled %) |
| `+0x30` | Current condition |
| `+0x34` | Condition ratio (`condition / max`) |
| `+0x40` | **Parent ship backref** ✔`swig_ShipSubsystem_GetParentShip` — real, but *not* how DestroySystem gets the ship |
| `+0x44` | **Invincible** (byte) — floors the condition at the disabled threshold |

### Constants

| Symbol | Value | Use |
|---|---|---|
| `DAT_00888B54` | `0.0f` | `DestroySystem` return when the subsystem is NULL |
| `DAT_00888A78` | `0.01f` | Twice in `DamageSystem`: the 1% Invincible clamp, and the epsilon above the disabled-percentage floor |
| `DAT_008E5C18` | `FLT_MAX` (`0x7F7FFFFF`) | The **alive** sentinel for `ship+0x14C` |
| — | `0x008001DD` | `ET_INPUT_SELF_DESTRUCT` |
| — | `0x0080006B` | `ET_SUBSYSTEM_HIT` |
| — | `0x0080004E` | `ET_OBJECT_EXPLODING` |
| — | `0x008000DF` | `ET_ADD_TO_REPAIR_LIST` |

---

## The three execution paths

The input handler reads exactly two globals and branches on them. (Flag names per the corrected CLAUDE.md table: `0x0097FA89` = **GameLive**, `0x0097FA8A` = **IsHost**. `0x0097FA88` is *not* read by this handler.)

```
Key press (default Ctrl+D, rebindable)
    |
    v
ET_INPUT_SELF_DESTRUCT (0x008001DD)
    |
    v
TopWindow::SelfDestructHandler (0x0050D070)
    |
    +-- GameLive == 0 ...................... OFFLINE (single-player, menus, pre-game)
    |       |
    |       +-- if IsGamePaused() -> bail   (UtopiaApp+0x8C in {2,3})
    |       +-- ship = GetPlayerShip(); if NULL -> bail
    |       +-- ShipClass::DestroySystem(ship, ship->hull)
    |
    +-- GameLive != 0, IsHost != 0 ......... MULTIPLAYER HOST (authoritative)
    |       |
    |       +-- ship = GetPlayerShip(); if NULL -> bail
    |       +-- ShipClass::DestroySystem(ship, ship->hull)      [no pause check]
    |
    +-- GameLive != 0, IsHost == 0 ......... MULTIPLAYER CLIENT
            |
            +-- network = TGWinsockNetwork (0x0097FA78); if NULL -> bail
            +-- build a bare 0x40-byte TGMessage, body = one byte 0x13
            +-- SendTGMessage(network, network->hostConnID (+0x20), msg)
            |
            v
        (host applies the damage — see below)

  ALL paths, including every early bail-out, end in CallNextHandler(pEvent).
```

Three details worth pinning down, because each one has bitten this doc before:

**The pause guard is not a menu guard, and it is offline-only.** The comparison against `UtopiaApp+0x8C ∈ {2, 3}` is `UtopiaModule::IsGamePaused()` inlined — the SWIG accessor `swig_UtopiaModule_IsGamePaused` (0x005E8DC0) is literally that predicate. Neither multiplayer path checks pause at all.

**The MP-host path skips the network deliberately, not incidentally.** The host is authoritative, so it just applies the damage locally; the resulting death replicates to clients through the ordinary event pipeline. There is no host→self message.

**The client's request is unreliable.** The handler constructs a *base* `TGMessage` (ctor 0x006B82A0), which leaves `+0x3A` (reliable) and `+0x3B` (ordered) at zero; every *derived* TGMessage subclass sets reliable=1, but this path uses the raw base class and never overrides it. The trailing `0` argument to `SendTGMessage` is **not** a reliability flag — it is consumed only on the broadcast branch (connection ID `-1`) and is dead on a directed send. So: **a dropped self-destruct request is never retransmitted and never ACKed, and the client gets no confirmation.** For OpenBC, that means a lost 0x13 simply does nothing, and the correct client behavior is to let the player press the key again.

---

## Wire format: opcode 0x13 (HostMsg)

The smallest game message in the protocol.

```
Offset  Size  Type  Field    Notes
------  ----  ----  -----    -----
0       1     u8    opcode   Always 0x13
```

Total: **1 byte**. There is no payload, and none is needed — the sender's identity travels in the **TGMessage envelope** at `+0x0C` (the network-derived player/connection ID), which the host reads directly.

That envelope field is the one thing keeping this handler from being trivially spoofable: the ID is *derived from the connection*, not supplied by the client. A client cannot ask the host to self-destruct someone else's ship.

### Host-side handling (0x006A01B0)

The dispatcher (`MultiplayerGame_ReceiveMessage`, 0x0069F2A0) hands the handler the **TGMessage** object — `*(TGEvent+0x28)`, the 0x40-byte container — **not** a TGBufferStream, as the prior doc claimed. The handler is 42 bytes and does, in order:

1. Bail unless `IsHost` (`0x0097FA8A`) is set. Non-hosts ignore the message entirely.
2. Read the sender's NetPlayerID from `TGMessage+0x0C`.
3. `GetShipFromPlayerID(id)` — a linear scan across every Set for an object whose `+0x2E4` matches.
4. If a ship was found, `ShipClass::DestroySystem(ship, ship->hull)`.
5. Discard the returned float.

**There is no validation of any kind** beyond the ship lookup: no alive check, no rate limit, no game-state check. A client can spam 0x13 as fast as it likes. This is safe in practice only because the operation is idempotent (a dying ship's `Die` re-entrancy guard swallows repeats) and because the sender ID cannot be forged. OpenBC should reproduce the *permissiveness* but is free to add a rate limit; nothing in the protocol depends on the absence of one.

Two soft spots worth knowing: `ship+0x2C4` is **not** NULL-checked at the call site — the guard lives inside `DestroySystem`, which returns `0.0f` for a NULL subsystem. And `GetShipFromPlayerID` performs **no type check** on the objects it scans; it compares `+0x2E4` on *every* object in *every* Set.

---

## The damage primitive: `ShipClass::DamageSystem` (0x005AF4A0)

Everything self-destruct does happens here. This is the same function weapons, collisions and area-of-effect damage call — it is exported to Python as `ShipClass.DamageSystem(subsystem, damage, attacker, forceKill)` and is **not** self-destruct-specific. `DestroySystem` is merely the convenience wrapper that fills in "all of it, forced, by nobody":

```
DestroySystem(sys)  ==  DamageSystem(sys, sys->GetMaxCondition(), attacker = NULL, forceKill = 1)
```

`DamageSystem` returns the **overkill** — how far past zero the damage went. Every C++ caller discards it; only Python reads it.

Behaviorally, in order:

1. **God-mode gate.** If the target is the local player's ship *and* the invulnerability byte at `PlayWindow+0x60` is set, return 0 and do nothing. A player with god mode on **cannot self-destruct, and gets no feedback whatsoever** — the return value that would have told them is thrown away by the caller.
2. **Hurtable gate.** If `ship+0x2EA` is 0, return 0. Damage is refused wholesale.
3. Compute `new = subsystem->condition - damage`. The overkill is `-new` when `new <= 0`, else 0.
4. If `new <= 0` **or** `forceKill` is set, clamp `new` to 0.
5. **Invincible-ship clamp** (`ship+0x2E9`). If the ship is Invincible *and* the subsystem is **critical**, set `new = maxCondition * 0.01f`, zero the overkill, and **clear `forceKill`**. This *prevents* the death — the critical system is parked at 1% and the ship survives, disabled. The prior doc read this branch as a "cascade auto-self-destruct"; it is the exact opposite.
6. **Invincible-subsystem floor** (`subsystem+0x44`). If set and the new ratio would fall below `GetDisabledPercentage()`, floor it at `(disabledPct + 0.01f) * max`.
7. `SetCondition(subsystem, new)` — with the **computed** value. (The prior doc's summary line `SetCondition(powerSS, 0)` was wrong twice over: it is the hull, and the value is computed. It *happens* to be 0 for self-destruct, because damage == max and forceKill is set — but under step 5 or 6 it is explicitly non-zero.)
8. **The death gate.** Call `ShipClass::Die(ship, attacker)` **iff** `(new <= 0 || forceKill) && subsystem->IsCritical()`.

Step 8 is the crux. **`IsCritical` is the sole predicate that turns subsystem destruction into ship death.** Blow a non-critical subsystem to zero with `forceKill` set and the ship shrugs. The hull is the critical subsystem — which is precisely why self-destruct targets `ship->hull` and why the "destroy the reactor and let it cascade" story in the prior doc was not just wrong but unnecessary: no cascade is involved, and none would work.

> [!NOTE]
> **Self-destruct is not unconditionally lethal.** Three separate flags can silently no-op it: player god mode (`PlayWindow+0x60`), ship Hurtable (`+0x2EA`), and ship Invincible (`+0x2E9`, which downgrades death to "disabled at 1%"). None of them produces any feedback to the player, because the caller discards `DamageSystem`'s return value.

---

## The death chain: `ShipClass::Die` (0x005AFEA0)

One caller (`DamageSystem`), and it self-guards on entry.

**Re-entrancy guard.** Bail if `ship->LifeTime (+0x14C) < FLT_MAX` — that is, if the ship is *already dying* — or if `+0x150` (has-already-exploded) is set. This is a genuine re-entrancy guard, and it is why spamming opcode 0x13 is harmless. But note the polarity, which the prior doc had backwards: **`FLT_MAX` means alive.** `LifeTime` is a countdown in seconds; the constructor initializes it to `FLT_MAX` and the post-explosion tick restores it to `FLT_MAX`. Nothing ever writes `FLT_MAX` to *mark* a ship as dying. The SWIG accessor `DamageableObject::IsDying` is literally the comparison `LifeTime < FLT_MAX`.

Then, in order:

1. Clear `ship+0x244` (if non-zero).
2. **Clear the target** (0x005AE1B0) — looks up object ID 0 in the containing Set and posts a target-changed event. *Not* "explosion visuals/sounds", as the prior doc had it.
3. **Stop firing** (0x005B0BB0) — walk the `+0x284` subsystem list and call the stop-firing virtual on each WeaponSystem (`IsA 0x801D`).
4. **Zero the weapons** (0x005AF460) — walk the same list and `SetCondition(0)` on each WeaponSystem. **This is the burst of subsystem events the packet traces show at death.** Weapons only; no other subsystem class is touched.
5. **Run the explosion script** (0x005AC250) — call into Python: `Effects.ObjectExploding(pObject)` by default, or a per-ship override named by a `"Module.Function"` string at `ship+0x2F4`. **This is where the explosion lifetime is decided** (see below).
6. **Post ET_OBJECT_EXPLODING** — a 0x30-byte event, posted to the TGEventManager queue (not broadcast directly; the network send is a *consequence* of a registered handler firing when the queue is pumped).

**Step ordering is load-bearing.** The weapon `SetCondition(0)` calls in step 4 must happen *before* the lifetime is set in step 5, because `SetCondition` suppresses its notification event entirely once the parent ship is dying. Reorder those two and clients lose the entire subsystem-event burst.

### The ObjectExplodingEvent

| Offset | Field | Value on self-destruct |
|---|---|---|
| `+0x0C` | Destination | The dying ship |
| `+0x10` | Event type | `0x0080004E` |
| `+0x28` | **FiringPlayerID** | **0** (attacker was NULL) |
| `+0x2C` | **Lifetime** (float) | Whatever Python just rolled — see below |

Field names are SWIG ground truth (`ObjectExplodingEvent_Get/SetFiringPlayerID`, `Get/SetLifetime`). The prior doc's `+0x2C = hullHP` is retracted.

**Attribution (`+0x28`) is host-only and class-dependent.** It runs only when (offline and a player ship exists) or (GameLive and IsHost) — so **an MP client always computes FiringPlayerID = 0 locally**, and only learns the real value from the replicated event. Given an attacker, the resolution depends on its class: a projectile (`IsA 0x8009`) yields one value; a weapon subsystem (`IsA 0x802A`) resolves up to its parent ship; a ship (`IsA 0x8008`) is itself. A **NULL or unrecognized** attacker yields **0** — which is the self-destruct case, and is why no kill credit is awarded. (This closes OQ2: the deduction chain is real, and the 6/6 `firing_player=0` trace observation is the expected outcome, not a coincidence.)

### The explosion lifetime is random, not 9.5 seconds

This is the correction with the largest practical consequence for OpenBC.

`Effects.ObjectExploding` checks whether the object's LifeTime is still the `FLT_MAX` sentinel. If it is (a fresh death), it rolls a **uniform random duration in `[5.0, 15.0)` seconds, in 0.1s steps** — `GetRandomNumber(100) / 10.0 + 5.0` — and writes it to `ship+0x14C`. If a lifetime is *already* set, it reuses it.

`ShipClass::Die` then copies `ship+0x14C` into `event+0x2C`. So **the event carries whatever Python just rolled**, and the host's roll is what replicates.

The client side of the sync is the other half of `ObjectExplodingHandler` (below): on a non-host, it copies the wire lifetime straight back into the object's `+0x14C` *before* running the explosion script — so the script takes the "already set" branch and reproduces the host's duration exactly.

`9.5f` (`0x41180000`) **appears nowhere in this code path.** It was one sample from the 2026-02-21 trace, mistaken for a constant. **OpenBC should roll a per-death lifetime in [5.0, 15.0) and send that** — the "lifetime = 9.5f" line in the PR#34 fix list below is enshrining a value stock BC never had. Hardcoding it is visually harmless in the common case but diverges from stock, and breaks outright against any mod that presets LifeTime or supplies a custom explosion module via `ship+0x2F4`.

Finally: the countdown itself is ticked elsewhere (0x00592C00), which decrements `+0x14C` each frame and, on expiry, posts event `0x0080004F`, applies the **death splash damage**, restores `+0x14C = FLT_MAX`, and sets `+0x150 = 1`. So the splash fires at the *end* of the countdown, not at the moment of death.

---

## Replication: `MultiplayerGame::ObjectExplodingHandler` (0x006A1240)

> [!IMPORTANT]
> The prior doc attributed this to `HostEventHandler` (0x006A1150). **That is wrong.** `HostEventHandler` is bound only to event types `0x008000DF`, `0x00800074` and `0x00800075`, and those bindings sit inside the *host-only* registration block. `ET_OBJECT_EXPLODING` is bound — **unconditionally, on both host and client** — to `ObjectExplodingHandler` at **0x006A1240**. Both bodies are Ghidra holes and had to be recovered from raw PE disassembly.

The handler is two functions in one, split on `IsHost`:

**Host branch.** Write opcode byte `0x06`, open a buffer stream over the rest, invoke the event's own `Serialize` virtual (`vtable+0x34`) into it, allocate a 0x40-byte TGMessage, copy `len+1` bytes in, **set `+0x3A = 1` (reliable)** — note the contrast with the unreliable 0x13 request — and send to the group string `"NoMe"` (all peers except self).

**Client branch.** Take the event's destination (`+0x0C`, the dying object), copy the wire **Lifetime** (`event+0x2C`) into the object's `+0x14C`, and run the explosion script. This is the mechanism that makes every client's explosion last exactly as long as the host's.

`HostEventHandler` has a byte-identical *send* body (opcode 0x06 → "NoMe", reliable, 0x40-byte message) with no event-type filter — it forwards whatever it is registered for. So the prior doc's described *mechanism* was right; only the function attribution was wrong.

---

## Why subsystem/repair events appear at death

> [!NOTE]
> The prior doc's Appendix asserted "ET_ADD_TO_REPAIR_LIST — **NOT** involved (damage is instant-lethal)", while its own trace section showed 4-25 of them per death. The trace section was right. Here is the chain the Appendix missed.

`ShipSubsystem::SetCondition` (0x0056C470) writes the condition, clamps it to max, recomputes the ratio at `+0x34`, and then posts **ET_SUBSYSTEM_HIT** (`0x0080006B`) whenever:

- the new condition is **below max** — note this includes **repair** increments, not just damage; **and**
- the parent ship is **not already dying** (`ship->LifeTime >= FLT_MAX`).

That second clause is a real throttle the prior doc missed, and it is what makes step ordering in `Die` load-bearing. The event carries the subsystem's TGObject ID (`sys+0x04`) as its payload, with the parent ship (`sys+0x40`) as destination. Structurally it is a 0x2C-byte int-payload event — **not** a `TGCharEvent`, as the prior doc stated.

`RepairSubsystem` subscribes to ET_SUBSYSTEM_HIT. Its handler resolves the subsystem and, if the condition is below max, posts **ET_ADD_TO_REPAIR_LIST** (`0x008000DF`) — gated on `GameLive && IsHost`, and forwarded over the wire as opcode 0x0B.

So a self-destruct drives the hull to zero, `Die` then zeroes every weapon subsystem, each of those `SetCondition(0)` calls emits a SUBSYSTEM_HIT, and each SUBSYSTEM_HIT produces an ADD_TO_REPAIR_LIST. The event burst in the traces is fully explained. See [repair-system.md](repair-system.md).

---

## All callers of `ShipClass::DestroySystem` (0x005AF5F0) — OQ1 closed

A byte-scan of `.text` for call/jump targets finds **six** call sites, not the five the prior doc listed. Three of them sit in Ghidra holes (auto-analysis never created functions there), which is why a corpus grep only ever returned three.

| Call site | Containing function | What it actually does |
|---|---|---|
| 0x0050D132 | `TopWindow::SelfDestructHandler` *(Ghidra hole)* | The local self-destruct paths (SP and MP-host). |
| 0x006A01D3 | `MultiplayerGame::HostMsgHandler` | Host servicing a client's opcode 0x13 request. |
| 0x005AFD56 | *unnamed ShipClass destruct routine (Ghidra hole, ~0x005AFCB0-0x005AFD6B)* | Re-checks the same guards (player+godmode, Hurtable, ship Invincible, hull Invincible), snapshots the ship position into a global vec3, then destroys the hull. Behaviorally a C++ destruct executor; **no SWIG export names it**, so the name is inferred from the body, not confirmed. |
| 0x005B355B | *DestroyBrokenSystems sweep (Ghidra hole)* | Gated on `ship+0x2EB` (`IsDestroyBrokenSystems`); walks the `+0x284` list and destroys **each** subsystem. Not a "cascade damage / shield failure path". |
| 0x006A0E18 | `MultiplayerGame::DeletePlayerHandler` (registered at **0x006A0CA0**) | **Player-leave cleanup**: destroys the departing player's hull, then frees the slot. Not a "player slot reset". |
| 0x0060BF64 | `swig_ShipClass_DestroySystem` | **Missing from the prior doc.** Python can call `DestroySystem` on *any* subsystem of *any* ship — a live scripting entry point into the lethal path. |

None of the three previously-mysterious sites is a damage cascade. The prior doc's inferred labels ("Ship damage handler, suspected cascade damage" / "MultiplayerGame player slot reset" / "Ship linked-list iteration, cascade?") were all wrong. **OQ1 is closed.**

---

## Opcode 0x14 (DestroyObject) — vestigial

The handler at `0x006A01E0` exists but is **never invoked during MP ship death**: 0/59 sends across the 33.5-minute battle trace, for both self-destruct and combat kills (see [ship-death-lifecycle.md](../networking/ship-death-lifecycle.md)). **OpenBC must not send opcode 0x14 on death.**

For reference, what the dead handler *would* do — the prior doc's rendering of it was wrong in three places, so here it is behaviorally:

> It reads a **single object ID** from the message body (via a stack **TGBufferStream** bound past the opcode byte — *not* a "TGObjectList for multi-object cleanup") and resolves it in the global object registry, accepting it only if it is an ObjectClass (`IsA 0x8003`). The two branches that follow are **mutually exclusive**, not a sequence:
>
> - **If the object still belongs to a Set** (the normal case): delegate removal to that **Set's** virtual at `+0x5C`, passing the **object ID** — and stop. Nothing else happens.
> - **Only for a set-less orphan**: run the object's own `+0x138` cleanup virtual, then its scalar-deleting destructor.
>
> There is no "0x138 teardown → 0x5C RemoveFromSet → destructor" chain, and `objectPtr[8]` is the *containing Set*, not a "parent set" of subsystems.

---

## Registration and input binding

| Layer | Where | What |
|---|---|---|
| Name → code | inside `FUN_0050C8B0` | Binds the function pointer at `0x0050D070` to the name string `"TopWindow::SelfDestructHandler"` (0x008E2354). |
| Event type → name | inside `FUN_0050CA50` | Binds event type `0x008001DD` in the TopWindow handler table (`0x00987878`) to that name. |
| Key → event | six keyboard-binding scripts | `WC_CTRL_D` + `KS_KEYDOWN` → `ET_INPUT_SELF_DESTRUCT`, unconditionally, inside `Initialize()`. |

`0x00987878` is confirmed as the TopWindow handler table by exclusivity: every `TopWindow::*` handler registers into it, while every `OptionsWindow::*` handler registers into `0x009877A8`.

**The key binding exists in six layout variants** — `DefaultKeyboardBinding.py` and its UK, French, German, Italian and Spanish siblings (all at line 157 except German at 153) — and it really is **Ctrl+D in all six**: `WC_CTRL_D` maps to `KY_D + KY_CTRL` in every layout config, and AZERTY keeps D on D, so there is no layout drift.

**But the key is not hard-wired.** `MainMenu/KeyboardConfig.py:1250-1251` builds a rebind button for `ET_INPUT_SELF_DESTRUCT` under "Special Controls" — **self-destruct is user-rebindable from the options menu.** The prior doc's flat "Ctrl+D = instant death" framing missed this.

---

## The Python layer

### `AI/PlainAI/SelfDestruct.py` — the AI self-destruct

A `BaseAI` subclass whose `Update()` casts the AI's object to a ship, fetches its hull, and calls `pShip.DestroySystem(pHull)` — falling back to `SetDeleteMe(1)` if there is no ship. It returns `US_ACTIVE`, and `GetNextUpdateTime` is 1.0s. (The prior doc's transcription omitted the `bDead = 0` initializer, which would have made the rendered code raise a `NameError` on the non-ship path, and dropped the `None` guard that returns `US_DONE`.)

Note what this means: **the AI path and the player path are the same call.** `pShip.DestroySystem(pHull)` is the SWIG wrapper for `0x005AF5F0` applied to `ship+0x2C4`. There is no second mechanism.

Four campaign wrappers register it, all of them identical 10-line factories that create a PlainAI and point it at this same module — the only difference is the display name:

| File | AI name | Used? |
|---|---|---|
| `Maelstrom/Episode3/E3M4/E3M4SelfDestructAI.py` | `"SelfDestruct"` | Yes — `E3M4.py`, the ship **T'Awsun** |
| `Maelstrom/Episode3/E3M2/ProbeDestructAI.py` | `"ProbeDestruct"` | Yes — `E3M2.py`, in `SelfDestructProbe()` |
| `Maelstrom/Episode4/E4M5/DestructAI.py` | `"Scripted"` | Yes — `E4M5.py`, on four hybrid ships |
| `Maelstrom/Episode4/E4M6/DestructAI.py` | `"GoBoom"` | **No — dead code.** Zero references anywhere in the corpus. |

(The prior doc's "E4M5/E4M6" attribution should be **E4M5 only**.)

### `TacticalInterfaceHandlers.py` — the commented-out prototype

Two commented-out regions: the handler-map entry for `ET_INPUT_SELF_DESTRUCT` (line 97), and the `PlayerSelfDestruct` body (lines 118-123, under a banner comment at 109). It fetches the player and calls `DamageSystem(hull, hull.GetMaxCondition())`.

**This is not a superseded, inferior prototype — it is the identical operation.** `DamageSystem(hull, hull->GetMaxCondition(), NULL, 1)` *is* what the C++ handler ends up calling. The prior doc's conclusion that "the C++ version is more thorough because destroying the PowerSubsystem triggers cascade failure of all powered subsystems" is retracted in full: there is no PowerSubsystem, no cascade, and no behavioral difference. The Python version was most likely commented out simply because the feature moved into C++ where it could reach the network path.

### Scoring

`ObjectKilledHandler` (defined in `Multiplayer/Episode/Mission1/Mission1.py:534`, `Mission2.py:682`, `Mission3.py:684`, `Mission5.py:734`) is registered as the `ET_OBJECT_EXPLODING` broadcast handler. In all four:

- **Kills** are gated behind `if (iFiringPlayerID != 0)` — so a self-destruct (FiringPlayerID = 0) awards **no kill credit** to anyone.
- **Deaths** are incremented **unconditionally**, outside that gate — so the death **is** charged to the self-destructing player.
- Both are flushed via `UpdateScore(iFiringPlayerID, iKills, iKilledPlayerID, iDeaths)`.

Two nuances the prior doc missed. If the exploding object is not a ship, `iKilledPlayerID` is 0, so the death is charged to player ID 0. And `DoKillSubtitle` has a dedicated arm for `iKilledPlayerID != 0 and iFiringPlayerID == 0` that prints the **"Was Killed"** string — that is the player-visible self-destruct/collision message.

### Team scoring — Mission5 only (OQ3 closed)

**Confirmed, and the prior doc's line numbers (797-809) were exactly right — but its path was wrong.** The file is `reference/scripts/Multiplayer/Episode/Mission5/Mission5.py`; there is no `reference/scripts/Mission/Mission5.py`.

The branch is the `else` of `if (iFiringPlayerID != 0)`, commented "Self destruct? Collision? Still award a team kill to the defenders if appropriate." So it is triggered **precisely** by `iFiringPlayerID == 0`. It awards **+1 to the Defenders (team 1) only if the killed player's team was Attackers (team 0)**. A *Defender* who self-destructs awards nothing to anyone — asymmetric, matching Mission5's asymmetric attack/defend design.

**And it is unique to Mission5.** Mission2 and Mission3 are *also* team modes carrying the same team-kill dictionaries and the same `iFiringPlayerID != 0` gate — but **neither has the `else` branch.** In a Mission2 or Mission3 team game, a self-destruct or collision death yields **no team kill at all**. That is a genuine shipped inconsistency, and OpenBC should reproduce it per-mission rather than generalizing Mission5's rule.

### Opcode 0x13 is invisible to Python

`SELF_DESTRUCT_REQUEST_MESSAGE` appears exactly once in the 1228-file script corpus — as a SWIG constant re-export in `App.py`. **No script sends or handles it.** The constant is exposed and never used, consistent with 0x13 being an entirely C++ path.

---

## Summary pipeline

```
Key press (Ctrl+D by default, rebindable)
  -> ET_INPUT_SELF_DESTRUCT (0x008001DD)
    -> TopWindow::SelfDestructHandler (0x0050D070)
      -> [MP client]  send 1-byte opcode 0x13 to host, UNRELIABLE
      -> [MP host]    ShipClass::DestroySystem(ship, ship->hull)
      -> [offline]    if not paused: same call

  host: opcode 0x13 -> HostMsgHandler (0x006A01B0)
    -> GetShipFromPlayerID(TGMessage+0x0C)
      -> ShipClass::DestroySystem(ship, ship->hull)

  ShipClass::DestroySystem (0x005AF5F0)
    -> ShipClass::DamageSystem(hull, hull->GetMaxCondition(), NULL, forceKill=1)   (0x005AF4A0)
       |  guards: god mode / Hurtable / ship Invincible / subsystem Invincible
       |  can silently no-op or downgrade to "disabled at 1%"
       -> SetCondition(hull, 0)  -> ET_SUBSYSTEM_HIT (0x0080006B)
       |                             -> RepairSubsystem -> ET_ADD_TO_REPAIR_LIST (0x008000DF)
       -> hull->IsCritical()?  YES  -> ShipClass::Die(ship, attacker=NULL)          (0x005AFEA0)
            |  (re-entrancy guard: bail if LifeTime < FLT_MAX)
            -> clear target, stop weapons, SetCondition(0) on every weapon subsystem
            -> Python Effects.ObjectExploding  -> rolls LifeTime in [5.0, 15.0)
            -> post ET_OBJECT_EXPLODING (0x0080004E):
                 dest = ship, FiringPlayerID = 0, Lifetime = <the roll>
                 -> [host] ObjectExplodingHandler (0x006A1240) -> opcode 0x06 -> "NoMe", RELIABLE
                 -> [client] adopt wire Lifetime, run explosion script
                 -> Python ObjectKilledHandler -> death counted, no kill credit -> SCORE_CHANGE (0x36)

  LifeTime counts down (0x00592C00); on expiry: splash damage, +0x150 set, LifeTime restored to FLT_MAX
  Client returns to the spawn menu and initiates respawn itself by sending ObjCreateTeam (0x03).
  NO opcode 0x14. NO server-initiated respawn.
```

---

## Verified stock trace data (2026-02-21)

Still valid as an observation — with one reinterpretation.

| Field | Observed | Reading |
|---|---|---|
| factory_id | 0x8129 | ObjectExplodingEvent |
| event_type | 0x0080004E | ET_OBJECT_EXPLODING |
| source | 0 (NULL) | No attacker |
| dest | ship objID | The dying ship |
| firing_player | 0 | No kill credit — the expected consequence of `attacker == NULL` |
| lifetime | 9.5f | ⚠️ **One random sample from [5.0, 15.0), not a constant.** See C8. |

Sequence:

```
T+0.000  C->S  0x13 HostMsg (1 byte, unreliable)
T+0.004  S->C  0x06 ObjectExplodingEvent (reliable)
T+0.004  S->C  0x36 SCORE_CHANGE (deaths+1, kills=0)
T+0.004  S->C  4x 0x06 TGSubsystemEvent (ET_ADD_TO_REPAIR_LIST)
         --- explosion plays for the rolled lifetime; StateUpdates continue (the ship is wreckage) ---
         --- debris collision events during the explosion ---
         --- client returns to spawn menu, picks a ship, sends ObjCreateTeam (0x03) ---
```

- **4ms** host turnaround from request to response.
- **NOT sent**: opcode `0x29` (VisibleDamage) — present for combat kills, absent for self-destruct.
- **NOT sent**: opcode `0x14` (DestroyObject) — zero for *any* death type.
- **NOT sent**: opcode `0x03` — stock never auto-respawns; all respawns are client-initiated.

---

## Stock vs OpenBC

### Pre-PR#34 (2026-02-21): five anomalies, all since fixed

| # | Anomaly | Status |
|---|---|---|
| 1 | ObjectExplodingEvent fields wrong (source/dest swapped, lifetime=1.0) | FIXED |
| 2 | DestroyObject (0x14) sent on death | FIXED — now zero |
| 3 | Server auto-respawn | FIXED — no server-initiated ObjCreateTeam |
| 4 | Wrong owner_slot/team in respawn | Moot (no auto-respawn) |
| 5 | MissionInit totalSlots=1 | FIXED (now maxplayers+1) |

> [!WARNING]
> **Anomaly #1's fix is itself now suspect.** It was closed by hardcoding `lifetime = 9.5f`. Per C8, stock BC rolls this value randomly in `[5.0, 15.0)` per death; 9.5 was a sampled trace artifact. OpenBC should replace the constant with a roll. This is cosmetic in the common case but diverges from stock and breaks against mods that preset LifeTime or override the explosion script.

### Remaining issues (OpenBC issue #38)

1. **Combat-death auto-respawn** (HIGH): self-destruct was fixed (respawn_timer 0.0f) but all four combat-death paths still set 5.0f. Stock never auto-respawns for any death type. See [ship-death-lifecycle.md](../networking/ship-death-lifecycle.md).
2. **Excess subsystem events** (MEDIUM): OpenBC sends 18-25 repair events per death (one per subsystem); stock sends ~6. This doc now explains why stock's count is small — `ShipClass::Die` zeroes **weapon subsystems only** (`IsA 0x801D`), and `SetCondition` suppresses the event entirely once the ship is dying. OpenBC is almost certainly zeroing *every* subsystem and/or missing the dying-ship suppression clause. **That is the fix.**

---

## Related event types

| Event type | Name | Role |
|---|---|---|
| `0x008001DD` | ET_INPUT_SELF_DESTRUCT | Input trigger (rebindable; Ctrl+D by default) |
| `0x0080006B` | ET_SUBSYSTEM_HIT | Fired on **any** sub-max condition write (damage *or* repair); suppressed once the ship is dying |
| `0x008000DF` | ET_ADD_TO_REPAIR_LIST | **Is** involved — downstream of SUBSYSTEM_HIT via RepairSubsystem (host + GameLive gated) |
| `0x0080004E` | ET_OBJECT_EXPLODING | Ship death — scoring, replication, visuals |
| `0x0080004F` | (countdown expiry) | Posted when LifeTime runs out; triggers the death splash damage |

---

## Closed questions

**OQ1 — the three unidentified callers of 0x005AF5F0. CLOSED (2026-07-14).** All six call sites are now identified; see the [callers table](#all-callers-of-shipclassdestroysystem-0x005af5f0--oq1-closed). None is a damage cascade. All three of the prior doc's inferred labels were wrong.

**OQ2 — is `FiringPlayerID = 0` really enforced for self-destruct? CLOSED (2026-07-14).** Yes. The attribution block in `ShipClass::Die` resolves the attacker by RTTI class; a NULL or unrecognized attacker falls through to `0`. Self-destruct passes NULL. The stale-pointer leak the OQ worried about would require a non-NULL attacker of a *recognized* class, which `DestroySystem` cannot produce — it hardcodes NULL. Separately, MP **clients** always compute 0 locally regardless, and take the authoritative value from the replicated event.

**OQ3 — the Mission5 team-kill branch. CLOSED (2026-07-14).** Verified. The branch exists, fires precisely on `iFiringPlayerID == 0`, and awards to the Defenders only when the dead player was an Attacker. The prior doc's line numbers were right; its file path was wrong. **New finding:** the branch is absent from Mission2 and Mission3, which are also team modes — a shipped inconsistency.

## Open questions

**OQ4 — the fabricated cross-anchor. CLOSED (2026-07-14).** The prior version of this doc twice cited "power-system.md C1" as the authority for "PowerSubsystem at ship+0x2C4". **`power-system.md` makes no such claim — it never mentions `ship+0x2C4` at all.** The citation was invented, and it was the load-bearing support for the entire (false) reactor-cascade thesis. Meanwhile [hull-subsystem.md](hull-subsystem.md) and [damage-system.md](damage-system.md) *already* had this right, and damage-system.md already stated in plain terms that self-destruct calls `DestroySystem` on the hull because the hull's property is flagged critical. **This doc was the outlier, and it was contradicting its own companion docs.** No sweep is needed; nothing else inherited the error.

> **Methodological note.** A fabricated cite is worse than an uncited claim, because it survives review. This one passed a v5 "validation" pass in 2026-05-28 and was promoted into the evidence block with `confidence: high`. When a claim is cross-anchored, the anchor must be *opened*, not trusted.

**OQ5 — the unnamed destruct routine at ~0x005AFCB0.** The caller at `0x005AFD56` re-runs the same guard set and then destroys the hull, but no SWIG export names it, and it sits in a Ghidra hole immediately before `ApplyDamageAtPoint` (0x005AFD70). Its identity is inferred from its body. Promoting it to a function and finding its callers would settle whether it is a second, script-facing destruct entry point or part of the damage-at-point path.

**OQ6 — torpedo attribution reads `attacker+0x14C`.** In `ShipClass::Die`, an attacker of class `0x8009` (torpedo/projectile) yields `FiringPlayerID = attacker+0x14C` **directly, bypassing the host/client selector** that every other attacker class goes through. But `+0x14C` on a `DamageableObject` is **LifeTime**. Either Torpedo is not a DamageableObject and repurposes that slot as a player ID, or this is a shipped aliasing bug. Given the known "SCORE_CHANGE not sent for weapon kills" issue in CLAUDE.md, this branch is worth a focused pass — it is a plausible root cause.
