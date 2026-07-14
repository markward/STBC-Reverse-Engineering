---
name: target-replication-0x0d
description: Ship target state IS replicated client->host via opcode 0x0D + event 0x8000E1 (refutes docs/gameplay/targeting-system.md "never replicated"); two-event model 0x800058 local vs 0x8000E1 wire
metadata:
  type: project
---

# Target replication: opcode 0x0D / event 0x8000E1 (audited 2026-07-14)

**Ship target IS replicated CLIENT -> HOST.** It is NOT in StateUpdate and NOT relayed
host -> other clients. `docs/gameplay/targeting-system.md` (v5 2026-05-28) claims "never
replicated / zero work needed for OpenBC" — that headline is REFUTED.

## Two-event model (the thing everyone gets wrong)
- **0x800058** = LOCAL "target was changed" event. Posted by `Ship_SetTarget` (0x005AE210,
  05_game_mission.c:58652). Consumers: HUD panes (STTargetMenu, ShipDisplay, TacWeaponsCtrl,
  WeaponsDisplay) + `MultiplayerGame::ChangedTargetHandler` (0x006A1A70).
- **0x8000E1** = WIRE "apply remote target" event. Bound to `ShipClass::SetTargetHandler`
  (0x005B0E00) by the ShipClass static table at 05_game_mission.c:56945 (`FUN_006d92b0`),
  ALWAYS registered on host and client. **Zero local post sites in the whole corpus** — it can
  only arrive off the wire. Sits in the network-event band (0x8000D7 StartFiring ...
  0x8000E0 SetPhaserLevel, 0x8000E3 StartCloak).

## Flow
1. Client: `Ship_SetTarget` writes ship+0x21C, posts local 0x800058.
2. `MultiplayerGame::ChangedTargetHandler` is registered **only when `DAT_0097fa8a == 0`**
   (09_multiplayer_game.c:6290-6292, inside MultiplayerGame_Ctor FUN_0069E590).
   `DAT_0097fa8a` = **IsHost** -> `== 0` means **CLIENT**. So: client-only send hook.
   It cannot be "SP-only" — MultiplayerGame doesn't exist in single-player.
3. Client sends **opcode 0x0D** (wire-confirmed: 31 C->S, 0 S->C in the 2026-02-24 stock audit).
4. Host: dispatcher case 0x0D -> `FUN_0069F880` — deserializes the event and posts it locally.
   **No relay branch** (unlike `FUN_0069FDA0`, which forwards when `DAT_0097fa8a != 0`).
5. Posted 0x8000E1 -> `ShipClass::SetTargetHandler` writes ship+0x21C/+0x220 on the HOST.

=> Host knows every client's target. Other clients do not.

## OpenBC impact
A server that ignores 0x0D has stale ship+0x21C for every remote ship. That breaks anything
server-side that reads the target — notably `CollisionRateLimit` (FUN_005A22A0, Ship vtable+0x13C)
whose cooldown decision asks "am I targeting the colliding ship?". Possible contributor to the
collision-storm delta.

## Corroborating flag semantics (independent proof DAT_0097fa8a == 0 means CLIENT)
In `Ship_WriteStateUpdate` (0x005B17F0): `bVar18 = (DAT_0097fa8a == 0)` forces flag **0x80 (WPN)**
and skips **0x20 (SUB)**; it is also the branch that writes the 16-bit anti-cheat subsystem hash.
Matches the wire law "C->S is always 0x80, S->C always 0x20" and "host verifies the hash".
