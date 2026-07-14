---
name: pythonevent-egress-hosteventhandler
description: The opcode-0x06 egress path (HostEventHandler 0x006a1150) — sends to the "NoMe" group, is bound to only 3 event types, and does NOT carry SUBSYSTEM_HIT
metadata:
  type: project
---

# Opcode 0x06 (PythonEvent) egress — audited 2026-07-14

**Fact:** `FUN_006a1150` ("MultiplayerGame :: HostEventHandler") is bound to **exactly three**
event types — `0x008000DF`, `0x00800074`, `0x00800075` — and sends to the TGNetGroup named
**"NoMe"**, not "Forward".

**Why:** `docs/gameplay/repair-event-object-ids.md` claims (a) the group string at `0x008e5528`
is "Forward" and (b) SUBSYSTEM_HIT `0x0080006B` goes on the wire as a 21-byte opcode-0x06
message. Both are false. Byte evidence:
- `0x008e5528` = `"NoMe"`. `"Forward"` is a *different* string at `0x008d94a0`.
- Registrations are at `0x0069e7e8` / `0x0069e80d` / `0x0069e82c` inside MultiplayerGame's ctor
  (`0x0069e590`), all inside the `test al,al` on `0x0097fa8a` (IsHost) that starts at `0x0069e694`.
- The **only** handler bound to `0x0080006B` anywhere in `reference/decompiled/` is
  `DamageDisplay::HandleSubsystemEvent` (registered at `0x005410b0`) — a client-side UI class.

**How to apply:** Two registries, do not confuse them.
- `FUN_006da130(fn, "Name")` = **name → function-pointer** registry. Carries **no event type**.
  Any doc that reads an event type out of a `FUN_006da130` call is fabricating it.
- `FUN_006db380(eventType, obj, "Name", 1, 1, DAT_0095adf8)` (thiscall on the handler-map
  singleton at **`0x0097f864`**) and `FUN_006d92b0(classTable, eventType, "Name")` = the real
  **event-type → handler-name** bindings. Grep the *name string address* to enumerate them.

## The egress function itself (raw disasm; Ghidra has no body — it is `LAB_006a1150`)
1. bail if `DAT_0097fa78` (TGWinsockNetwork) is NULL — **no host check inside**; host gating is
   at registration time. (Contrast `0x006a1240` ObjectExplodingHandler, which *does* test
   `0x0097fa8a` inline.)
2. 1024-byte stack frame at `[esp+0x3c]`; `mov byte [esp+0x3c], 6` = opcode.
3. Stream ctor `0x006cefe0`, then `0x006cf180(&buf[1], 0x3ff)` — the stream gets the **1023 bytes
   after** the opcode byte.
4. `call [edx+0x34]` on the event = `WriteToStream`.
5. `0x006cf9b0` = stream size; `inc edi` (+1 for the opcode byte).
6. `push 0x40` → TGMessage from pool `0x99c478`, ctor `0x006b82a0`.
7. `0x006b84d0` (DB name `BufferCopy`) = **TGMessage::SetData** — proven by
   `swig_TGMessage_SetData` (`0x005e1680`) calling it.
8. `mov byte [esi+0x3a], 1` = **guaranteed/reliable** — proven by `swig_TGMessage_SetGuaranteed`
   (`0x005e19c0`) writing the same offset.
9. `0x006b4de0` = `TGNetwork::SendTGMessageToGroup(name, msg)` — thiscall, binary-searches the
   group array at `WSN+0xF4` by name, then `FUN_006b4ec0` walks the group's member list.
   **Not** a broadcast-to-all primitive.

## Group semantics
`TGNetGroup` (SWIG-confirmed, `swig_new_TGNetGroup` `0x005e65d0`), 0x14 bytes:
vtable / name* / members* / count / cap. MultiplayerGame's ctor creates **two** groups on the
host: `"NoMe"` and `"Forward"`; the dtor (`0x0069ebb0`) removes both.
- **HostEventHandler → "NoMe", with no per-send exclusion of anyone.**
- The *relay* handlers (`0x0069fda0` GenericEventForward, `0x0069f930` TorpedoFire) use
  **"Forward"** and explicitly remove the sending peer (`FUN_006a2f10` find → `FUN_006a2e60`
  erase), send, then re-add (`FUN_006a2d90`). That is where originator-exclusion lives.
- Where "NoMe" membership is *populated* was not found in the corpus (only `TGNetGroup::
  AddPlayerToGroup` via SWIG). Python calls `SendTGMessageToGroup("NoMe", …)`.

## Open question worth a packet trace
Client-originated ADD_TO_REPAIR_LIST arrives as opcode **0x0B** → `FUN_0069fda0` relays the raw
0x0B to Forward-minus-sender **and** locally dispatches the reconstructed event (`FUN_006da300`)
on the host → that should fire HostEventHandler → re-emit the same event as **opcode 0x06** to all
of "NoMe", including the original sender. There is no reentrancy guard in `0x006a1150`
(`DAT_0097fa8b`, the "processing inbound message" flag, has exactly **one** reader, in
`05_game_mission.c:15963`, and it is not this function).

## Bonus correction (poster side, outside the egress cluster)
`DAT_008e5c18` is **`0x7F7FFFFF` = FLT_MAX**, byte-read from the PE — not a "damage report
threshold". The idiom `ship+0x150 == 0 && DAT_008e5c18 <= *(float*)(ship+0x14C)` recurs across
AI/UI/targeting as a **cloak / not-cloaking** test. So `ShipSubsystem::SetCondition`
(`0x0056c470`) posts SUBSYSTEM_HIT only when the owner ship is NULL **or** `ship+0x14C` is the
FLT_MAX sentinel.

Related: [[merged-symbols-contamination]], [[complete-opcode-table]], [[tgmessage-routing]]
