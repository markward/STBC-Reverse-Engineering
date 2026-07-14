---
name: host-authority-idiom
description: The `(GameLive==0) || (IsHost!=0)` gate is STBC's canonical "am I authoritative?" test; plus the byte-level proof that the subsystem anti-cheat hash is LIVE (client emits / host validates + kicks).
metadata:
  type: project
---

# The host-authority idiom (and the anti-cheat complement proof)

**The idiom.** Across stbc.exe, "I am the authoritative simulator for this object" is written as:

```
if ((DAT_0097fa89 == 0) || (DAT_0097fa8a != 0))   // (GameLive == 0) || (IsHost != 0)
```

i.e. **"not in a live MP game (SP / pre-game) OR I am the host."** A client in a live MP game is
the ONLY configuration for which this is false. Confirmed at, verbatim:

| Address | Function | What it gates |
|---|---|---|
| 0x005638d0 | PoweredSubsystem battery recharge | recharge |
| 0x005652a0 | RepairSubsystem::Update | **the entire repair tick** |
| 0x005ae090 | ShipClass::SetInvincible (+0x2e9) | the write |
| 0x005ae0d0 | ShipClass::SetHurtable (+0x2ea) | the write |
| 0x005afad0 | collision HP application | the damage |

**Consequence:** repair and battery recharge are **HOST-ONLY**. Clients do **not** run them.
Any doc claiming "all peers run the repair tick" / "dual authority, both compute" is inverted —
that claim was produced by reading 0x0097fa89 as "IsHost" and 0x0097fa8a as "IsMultiplayer".

0x005652a0 and 0x006a1240 have **no Ghidra function object** and are **absent from
`reference/decompiled/`** — recover them by raw-disassembling the PE (see MEMORY.md standing lesson).

## The anti-cheat hash is LIVE — exact complements, provable from reference/decompiled alone

- **Sender** `Ship_WriteStateUpdate` 0x005b17f0 (05_game_mission.c:60481, 60619):
  `bVar18 = (DAT_0097fa8a == '\0')` → **IsHost==0 → I am a CLIENT**. Inside the absolute-position
  branch (`flags & 1`): `if (bVar18) { WriteBit(1); FUN_005b5eb0(); ... }`. **Clients emit the hash.**
- **Receiver** `Ship_ReadStateUpdate` 0x005b21c0 (05_game_mission.c:60835):
  `if (hashBitSet && DAT_0097fa8a != '\0' && ComputeSubsystemHash()^fold != wireHash)` → **IsHost → I
  am the HOST** → posts event **0x008000F6** carrying the offender's **NetPlayerID (ship+0x2e4)** = the kick.

Sender gate `!IsHost` and receiver gate `IsHost` are **exact complements**. Every client emits;
the host validates and kicks. Not dead code.

## Two field identities that mislabels keep corrupting

- **ship+0x2E4 = NetPlayerID** (0 = AI / no owner). Proven by `swig_ShipClass_SetNetPlayerID`
  @0x0060b840 writing +0x2e4, and `GetShipFromPlayerID` @0x006a1aa0 comparing it.
  It is **NOT** an "aiController" pointer. Docs that read `*(ship+0x2e4) != 0` as "has AI" invert
  every conclusion drawn from it (see [[server-computation-model]] §4 power draw).
- **0x005ae140 = IsPlayerControlledShip** — `if (GameLive) return ship->NetPlayerID != 0; else
  return GetPlayerShip() == this;`. It is **NOT** "has active collisions". Used by the
  RequestObject handler (0x006a02a0) to choose ObjCreate(0x02) vs ObjCreateTeam(0x03), and by the
  CollisionEffect handler (0x006a2470) to drop a report when the *source* ship has its own owner
  who will report it.

## Power draw (0x00563a70, and twins 0x00563bb0 / 0x00563cb0)

```
if (GameLive) {
    if (IsHost == 0)                                   // CLIENT
        canDraw = (parent == myPlayerShip); canCharge = false;
    else if (parent != myPlayerShip && parent->NetPlayerID != 0)
        canDraw = false;                               // HOST skips REMOTE HUMAN-OWNED ships
}
```
So the host draws power for its own ship **and AI ships**, and **excludes remote player ships** —
each owning client draws its own. On a dedicated server `GetPlayerShip()` (0x004069b0) returns NULL,
so **every** human-owned ship is excluded. The host is *not* the power simulator for player ships.
