---
name: utopiamodule-flag-triplet-swig-oracle
description: The SWIG export table settles 0x0097FA88/89/8A once and for all — shipped names are IsClient/IsMultiplayer/IsHost. FA89 and FA8A were TRANSPOSED in our docs, not cyclically rotated.
metadata:
  type: project
---

# The 0x0097FA88/89/8A flag triplet — settled by the SWIG oracle

**Do not re-derive this from call sites. The shipped accessors name the bytes directly.**

`UtopiaModule` singleton base = `0x0097FA00`. The SWIG wrappers in
`reference/decompiled/06_physics_collision.c` each read/write exactly one byte:

| Address | Offset | Shipped SWIG accessor | Getter addr | Setter addr | Semantic gloss |
|---|---|---|---|---|---|
| 0x0097FA88 | +0x88 | `UtopiaModule::IsClient()` / `SetIsClient()` | 0x005E98B0 | 0x005E9830 | **has a local player ship** (1 on SP *and* on a listen host; **0 only on a dedicated server**) |
| 0x0097FA89 | +0x89 | `UtopiaModule::IsMultiplayer()` / `SetMultiplayer()` | 0x005E99B0 | 0x005E9930 | networked game active ("GameLive") |
| 0x0097FA8A | +0x8A | `UtopiaModule::IsHost()` / `SetIsHost()` | 0x005E9AB0 | 0x005E9A30 | **1 = host OR single-player; 0 = client** |

## The error was a TRANSPOSITION, not a 3-cycle
Old docs said FA88=IsClient / FA89=IsHost / FA8A=IsMultiplayer.
- FA88's **name was right all along** (IsClient) — only its gloss ("0=host, 1=client") was wrong.
  A **listen host has IsClient=1**. `IsClient` in TG's model means "this box also runs a player",
  not "this box is not the host".
- **FA89 and FA8A were swapped.** That is the whole bug.

## Independent confirmations (all from reference/decompiled/)
- `FUN_00405c10` (base Game/PlayWindow ctor, 01_core_engine.c:2019-2024): **only if `DAT_0097fa78 == 0`**
  (no network object at all = single-player) writes `FA88=1; FA8A=1; FA89=0`.
  SP ⇒ IsClient=1, IsHost=1, IsMultiplayer=0. Coherent under the shipped names; nonsense under the old ones.
- `FUN_0069ca60` (player-list name builder, 09_multiplayer_game.c:5341/5386): when the peer *is* the
  local host entry and `FA8A != 0 && FA88 == 0`, it substitutes the TGL string **`"Dedicated Server"`**
  for the player name. That is a byte-level proof that **FA88==0 ⇔ dedicated server** and FA8A==1 ⇔ host.
- `FUN_0069ee50` (StateUpdate broadcaster): `FA8A` set ⇒ walk the 16-entry peer table, serialize per
  peer; clear ⇒ send only the local ship to `network+0x20` (the host). Host vs client.
- Python (`reference/scripts/`) calls `App.g_kUtopiaModule.IsHost()` — that is FA8A and it means
  **host**. Any doc quoting Python `IsHost()` is CORRECT as written; do not "fix" it.

## Practical fallout
- `src/proxy/.../game_loop_and_bootstrap.inc.c` writes `FA88=0, FA89=1, FA8A=1`. **The values are
  correct**; only the C comments carry the swapped names. No behavior change needed.
- `socket_and_input_hooks.inc.c` logs columns `isHost` (reads FA89) and `isMp` (reads FA8A) — those two
  **log column labels are swapped**. Anything debugged off those columns should be re-read.

See also [[merged-symbols-contamination]] for the general "never let evidence be downstream of the
name you are auditing" lesson.
