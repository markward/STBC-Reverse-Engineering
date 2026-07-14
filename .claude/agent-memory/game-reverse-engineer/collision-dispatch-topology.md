# Collision Detection: Dispatch Topology & Gates (verified 2026-07-13 from reference/decompiled/)

Source of truth: `reference/decompiled/05_game_mission.c` (NOT 06_physics_collision.c — despite the name,
all collision code decompiled into 05). CollisionEffect 0x15 handler is in `10_netfile_checksums.c`.

## TWO INDEPENDENT PIPELINES (the "3-tier" framing in collision-detection-system.md is wrong)

SimulationTick (FUN_0040ffb0) runs both, sequentially, as separate passes:

**Pipeline A — physics/ProximityManager (sweep-and-prune -> narrow phase):**
  0040ffb0 -> 005a83a0 ProximityManager::Update
            -> 005a8470 (refresh endpoints) per object
            -> 005a8500 SweepAxis (axis 0,1,2)
            -> 005a8740 ProcessAllPairs (walks circular list at PM+0x0C)
            -> 005a8810 DispatchCollisionPair(objA, objB)
               -> 005a61c0 (DamageableObject 0x8125)
               -> 00579010 (Torpedo 0x8009)
               -> 005a88e0 (PhysicsObject 0x8007, requires BOTH)
  005a88e0 has exactly ONE caller: 005a8810. **collision-rate-limiting.md's claim that
  005A88E0 is the outer entry calling 005A8810 is BACKWARDS.**

**Pipeline B — bounding-sphere hierarchy (proximity query, NOT part of pipeline A):**
  005856d0 (per Ship) -> 005671d0 CheckCollision -> 00567640 sphere test -> 00567190 radius
  005671d0 has ~11 external callers (UI, AI, mission). ProximityManager NEVER calls it.

## FUN_005856d0 is per-SHIP, not per-SET
Reads param_1+0x2B4/+0x2B8/+0x2BC/+0x2D4 = torpedo/phaser/pulse/tractor system ptrs (see
hardpoint-property-system.md). Gate on ship+0x2C8 (collision-data node).
DAT_0098D328..33C are a **per-call scratch pool**, freed+reset at the top of every 005856d0 call.

## Collision-data node class (ship+0x2C8) — ECX of 005671d0/00567640/00567190
+0x18 NiNode | +0x34 radiusMult | +0x40 owner object | +0x98 float multiplier | +0x9C enabled byte
+0xAC child count | +0xB0/+0xB4/+0xB8 child list head/tail/freelist
GetCombinedRadius = niNode[+0x4C] * this[+0x98] * this[+0x34]; returns 0.0 if dead or !+0x9C.
**this+0x98 is NOT a timer.** Same field used as a multiplier in GetCombinedRadius. CheckCollision's
`if (this[0x98] > 1.2 && !exclusion) return 1` is a multiplier test, not a cooldown.

## 0x008E5F58 / 0x008E5F59 — SOLVED (doc's "client/host" split is WRONG)
- **0x008E5F58 = LOCAL preference.** Written by `swig_ProximityManager_SetPlayerCollisionsEnabled`
  (0x00614990) and by UI.
- **0x008E5F59 = EFFECTIVE/network-synced value.** Host seeds it from 0x8E5F58 in the
  MultiplayerGame ctor gated on `DAT_0097FA8A != 0` (IsHost). Clients receive it in the Settings
  packet (opcode 0x00). Also broadcast by FUN_005a9880 (writes byte + sends a TGMessage).
- Read gate in 005a88e0: `enabled = DAT_0097FA89 /*GameLive*/ ? [0x8E5F59] : [0x8E5F58]`
  => "in a live MP game use the network value, else use the local one". **Not host-vs-client.**
- When enabled == 0 it does NOT disable all collisions — it only skips the pair if either object
  IsShip(0x8008) && FUN_005ae140() (IsPlayerControlled). Hence "PlayerCollisionsEnabled".

## FUN_005ae140 = Ship::IsPlayerControlled()
`GameLive(0x0097FA89) ? (ship+0x2E4 != 0) : (GetLocalPlayerShip() == this)`
GetLocalPlayerShip = FUN_004069b0 = PlayWindow(0x0097e238)+0x54.

## FUN_005ab670 = CastToShip — uses type ID **0x8008**, not 0x8125.

## Sweep-and-prune concrete layout (all confirmed)
- ProximityManager: NiAlloc(100)=0x64 bytes; owner Set at Set+0xF4; PM+0x04 = back-ptr to owner.
  +0x0C pair list (circular, 0x10-byte nodes: next/prev/objA*/objB*), +0x10 pair count,
  +0x14/+0x28/+0x3C = three 0x14-byte axis structs, +0x50 object count, +0x54 object table
  (0x1C stride), +0x58 table capacity.
- Axis struct (0x14): +0x00 axis index, +0x04 endpoint array, +0x08 count, +0x0C capacity,
  +0x10 owner PM.
- Object-table entry (0x1C = 7 dwords): { obj*, xmin_idx, xmax_idx, ymin_idx, ymax_idx,
  zmin_idx, zmax_idx }.
- Endpoint (0x0C): { float value @0, byte is_min @4, int obj_table_index @8 }.
  **is_min = 1 on the MIN endpoint, 0 on the MAX** (doc has this inverted).

## Constants: NOT verifiable from reference/decompiled/
Ghidra inlined every float as a literal. `DAT_00888B54, DAT_008942DC, DAT_0089054C, DAT_00893F28,
DAT_0088BF28, DAT_008887A8, DAT_00888860, DAT_008955C8` appear NOWHERE in the 19 .c files.
Literals confirmed: 0.0, 1e-07, 1.2, 0.1, 0.1, 0.5, 1.0, 26.0, 6000.0 (0x45bb8000 inline).
The *addresses* need Ghidra/binary to confirm. SWIG class-string addresses likewise unverifiable
(no string tables in the decompiled dump).
