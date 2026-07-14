---
name: poweredsubsystem-writestate-semantics
description: PoweredSubsystem WriteState/ReadState (0x00562960 / 0x005629D0) wire semantics — the has_power flag is "recipient owns this ship", NOT "sender's own ship"; byte sizes; +0x34 staleness bug
metadata:
  type: project
---

# PoweredSubsystem WriteState (0x00562960) — corrected semantics

Established 2026-07-14 while auditing `docs/gameplay/sensor-subsystem.md` (Cluster 4).
Sources: `reference/decompiled/05_game_mission.c` (FUN_00562960, FUN_005629D0, FUN_0056D320,
FUN_0056D390, FUN_0056C310, FUN_0056C470, FUN_00562430, Ship_WriteStateUpdate @0x005B17F0).

## The `has_power` flag is per-DESTINATION-PEER, not per-sender

`Ship_WriteStateUpdate` (0x005B17F0) computes the byte it passes as WriteState's 2nd arg:

```
flag = (ship[+0x04] == peerCtx[+0x0C]) && (DAT_0097FA8A != 0 /* IsHost */)
subsystem->vtable[+0x70](stream, flag)     // 0x005b1cd1 region, call site ~0x005b1d??
```

`flag == 1` => **the ship belongs to the peer we are currently serializing FOR** =>
WriteBit(0), no power byte. `flag == 0` => WriteBit(1) + powerPct byte.

Docs call this `isOwnShip`, which is dangerously ambiguous — it does NOT mean "the sender's
own ship". A client never reaches this code at all (clients take the `bVar18` branch and set
only flag 0x80/WPN, never 0x20/SUB), so the "flag==1" case only ever happens **host -> the
ship's owner**. Same predicate also suppresses the position/orientation dirty bits for the
owner's own ship (client-authoritative movement).

## Byte sizes (correcting a common doc error)

The has_power bit is its own count=1 bit-byte (group broken by surrounding WriteByte):
- owner's own ship: **2 bytes** = [condition][0x20]
- any other ship:   **3 bytes** = [condition][0x21][powerPct]
NOT "1 byte" / "2 bytes + a straddled bit".

## Field scales / identities

- condition byte = ftol((inst+0x30 / GetMaxCondition()) * 255.0). GetMaxCondition (0x0056C310)
  = property+0x20, fallback 1.0f. Numerically equal to inst+0x34 * 255 (see below).
- power byte = ftol(inst+0x90 * 100.0); read path calls SetPowerPercentageWanted
  (FUN_00562430) with byte*0.01 -> writes **+0x90 (powerPercentageWanted)** and rescales +0x8C.
- PoweredSubsystem field labels (per docs/gameplay/power-system.md, byte-verified):
  +0x8C powerWanted, +0x90 powerPercentageWanted, +0x94 **efficiency**, +0x98 **conditionRatio**
  (= powerReceived / fullPower), +0x9C isOn. (+0x94 is NOT "isMaster"; +0x98 is NOT "actual power %".)

## ENGINE QUIRK: ReadState does not refresh +0x34

`ShipSubsystem::SetCondition` (0x0056C470) maintains BOTH +0x30 (absolute condition) and
+0x34 (= +0x30 / maxCondition, the HP ratio). But `ShipSubsystem::ReadState` (0x0056D390)
writes **only +0x30** (and the +0x84 timestamp) — it never recomputes +0x34. So on a receiver,
any consumer that reads +0x34 (e.g. SensorSubsystem::GetSensorRange @0x00567190) uses a ratio
maintained only by the *local* damage simulation, not by the wire. Potential OpenBC divergence
source; worth a wire-trace check.

Related: [[ordering-trace-verification-20260529]], [[subsystem-ids]]
