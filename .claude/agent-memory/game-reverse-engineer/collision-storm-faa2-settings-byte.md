# Collision-event storm: the FAA2 / W8 replication loop (2026-07-14)

**Top hypothesis for the ~43 ev/s collision storm on our dedicated server — and it is a ONE-BYTE bug.**

## The loop (all three legs proven in `reference/decompiled/`)

1. **Host publishes** — MultiplayerGame ctor (`09_multiplayer_game.c:6322`):
   `if (IsHost) MainWindow(8)+0xB4 = DAT_0097FAA2;`
2. **Host transmits** — Settings packet (opcode 0x00) builder, `10_netfile_checksums.c:951`
   serializes `DAT_0097FAA2` as **Settings byte 2**.
3. **Client stores** — Settings handler `FUN_00504d30` (opcode 0x00) writes the received byte
   straight into `this+0xB4`, and `this` **is MainWindow(8)** (same window the rate limiter fetches
   with `FUN_0050E1B0(8)`).

So `MainWindow(8)+0xB4` (call it **W8**) is the **network-replicated collision-throttle setting**.
`DAT_0097FAA2` is a **load-shedding master toggle**, not a mystery byte.

## What W8 == 0 does to a CLIENT (rate limiter `FUN_005A22A0`)

- Cooldown tree, client branch (`IsHost==0`): `if (W8==0) { if (FAA2!=0) {...} }` → with W8=0 **and**
  the client's own FAA2=0, **nothing fires** → cooldown stays at the default **0.1 s**, with **zero
  player-count scaling**. With W8=1 stock would use 0.1 / 0.167 / 0.25 by player count.
- Distance-ladder selector (`05_game_mission.c:52342`):
  `if (W8==0 && (IsHost==0 || FAA2==0))` → **LOOSE** ladder (170/228/343) instead of **TIGHT**
  (114/170). Cooldown is not extended until ships are 170 u apart instead of 114 u.
- The 1.333 MP-scaling multiplier is only ever armed in the **IsHost** branches → a client never gets it.
- Bonus: `Ship_WriteStateUpdate` (0x005B17F0) also gates its subsystem-throttle on `FAA2 != 0`
  → with 0, flags |= 0x20 on **every** update.

**CLAUDE.md says our server sends `0x0097faa2 = 0x00`.** Every client we serve therefore runs the
loosest possible collision rate limit.

## OPEN — the one measurement that settles it

**No writer of `DAT_0097FAA2` exists anywhere in the corpus** (only readers + the two copies + the
Settings serializer). Its stock default is therefore *unproven*. **Read byte 2 of the opcode-0x00
Settings packet out of a stock-dedi packet trace.** If stock sends 1 and we send 0 → root cause.

## Refuted along the way

- **Hypothesis (b) "target never populated → cooldown gate always false" is BACKWARDS.**
  `FUN_005AE170` = `Ship::GetTarget`. The check is `if (other->GetTarget() == this) skip the ladder`
  — a **BONUS** (keeps the small base cooldown). A permanently-NULL target makes the ladder **run**,
  and the ladder only ever **increases** cooldown. Missing target ⇒ *stricter*, never a storm.
- **Rate limiter can't be the server-side source at all.** `FUN_005A22A0` opens with
  `if (this+0xEC == 0) return false;` and false = REJECT. Our ships have +0xEC == 0, so if the
  server ran it, it would emit **zero** collisions.
- **Hypothesis (c) "ship+0x2E4 NetPlayerID unset → dedup gate dead" is DEAD.** `GetShipFromPlayerID`
  (0x006A1AA0) matches ships by `+0x2E4 == playerID`; our proxy calls it successfully in
  `game_loop_and_bootstrap.inc.c:801`, so +0x2E4 **is** populated.

## Names recovered (from the handler-name registration table, `05_game_mission.c:56946-56947`)

| Addr | Shipped name | Event |
|---|---|---|
| 0x005AF9C0 | `ShipClass::CollisionEffectHandler` | 0x00800050 (local/physics collision) |
| 0x005AFAB0 | `ShipClass::HostCollisionEffectHandler` | 0x008000FC (host applying a client's 0x15 report) |
| 0x005AE140 | `ShipClass::IsPlayerShip` (SWIG 0x0060B920) | — |
| 0x005AE170 | `ShipClass::GetTarget` | — |

`FUN_005AFAD0` is the body under `HostCollisionEffectHandler`; its gate is
`IsHost || !GameLive` — i.e. **only the host (or SP) applies collision damage**.

## The host applies NO rate limiting to inbound 0x15

`Handler_CollisionEffect_0x15` (0x006A2470) validates only: (1) sender's ship is one of the two
participants; (2) **dedup** — if sender is slot-B and slot-A `IsPlayerShip()`, drop (A's owner is
authoritative); (3) bounding-sphere gap **< 26.0** units. **It never calls the rate limiter.**
The limiter lives on the **SENDER**. So a storm at the host means the *clients* are sending it —
which points straight back at W8/FAA2.
