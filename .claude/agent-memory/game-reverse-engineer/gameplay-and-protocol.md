# Gameplay Systems & Protocol Notes

## Hardpoint / Property System (COMPLETE)
- Properties attached via `AddToSet("Scene Root", prop)` — flat, order-independent
- SetupProperties (0x005b3fb0): switch on CT_ type ID (0x812b-0x813f) creates subsystem objects
- Parent-child is TYPE-BASED, not order-based: LinkAllSubsystemsToParents walks list, checks IsA
- Weapons: IsA 0x802a, then GetType ->
  0x802c phaser -> ship+0x2B8 | 0x802d pulse -> ship+0x2BC
  | 0x802e tractor -> ship+0x2D4 | 0x802f torpedo -> ship+0x2B4
- Ship+0x2C8 = collision-data node; ship+0xD8 = mass
- WST_ enum: 0=UNKNOWN, 1=PHASER, 2=TORPEDO, 3=PULSE, 4=TRACTOR
- IsPrimary (+0x26): whether subsystem gets the ship primary pointer (last-wins if multiple)
- PowerProperty: one per ship in practice; multiple would overwrite ship+0x2C4
- Full detail: `hardpoint-property-system.md`

## Power System
- NO dedicated network message; propagates via StateUpdate 0x1C flag 0x20
- Sign bit encoding: negative byte = subsystem OFF; 1% resolution, 0-125% range
- PoweredSubsystem+0xA0 = powerMode: 0=main-first, 1=backup-first, 2=backup-only
  - CloakingSubsystem = 2; TractorBeamSystem = 1; all others = 0
- See `docs/gameplay/power-system.md`

## 0x1C State Update & Subsystem Wire Format
- See `docs/protocol/stateupdate-subsystem-wire-format.md`
- Flag 0x20 = round-robin subsystem health; linked list order (no fixed index)
- 3 WriteState variants: Base(0x0056d320), PoweredSS(0x00562960), PowerSS(0x005644b0)
- 10-byte budget per tick; Sovereign has 11 top-level (not 33)
- OpenBC parity (2026-02-26): `server_dispatch.c` relays client 0x1C payload bytes unchanged
  (unreliable) except pure `dirty==0x20` is dropped; server-auth health 0x20 is regenerated via
  `bc_ship_build_health_update` from `ser_list`

## Combat Systems (see docs/)
- **Repair**: `docs/gameplay/repair-tractor-analysis.md` — NO queue limit (OpenBC wrong);
  multi-team simultaneous
- **Tractor**: same doc — multiplicative drag (OpenBC additive is WRONG); NO direct damage; 6 modes
- **Weapons**: `docs/gameplay/weapon-firing-mechanics.md` — phaser charge/discharge; torpedo
  reload/type-switch
- **Cloak**: `docs/gameplay/cloaking-state-machine.md` — states 0/2/3/5 (not 0/1/2/3); OpenBC WRONG
- **Shields**: `docs/gameplay/shield-system.md` — 6-facing ellipsoid; area vs directed absorption
- **Collision**: see `collision-dispatch-topology.md` (corrects the published doc)
- **Self-destruct**: Ctrl+D -> opcode 0x13 -> DoDamageToSelf(0x005af5f0) -> PowerSubsystem maxHP

## TGMessage Routing
- See `docs/protocol/tgmessage-routing.md`
- TWO SEPARATE TYPE SYSTEMS: transport types (7 registered, 256 max) vs game opcodes (payload)
- RELAY-ALL: host forwards ALL messages opaquely (no whitelist, no type inspection)
- Star topology; MAX_MESSAGE_TYPES = 0x2B (43); Python types: CHAT=0x2C, SCORE=0x37, END_GAME=0x38
- CF16: `[sign:1][scale:3][mantissa:12]`; BASE=0.001, MULT=10.0

## Multiplayer Mission Infrastructure
- See `docs/architecture/multiplayer-mission-infrastructure.md`
- TWO network groups: "NoMe" (all except self) and "Forward" (all)
- MultiplayerGame ctor (0x0069e590): 16 player slots (0x18 bytes each at +0x74)
- Player slot: +0x04=active, +0x08=connID, +0x10=baseObjID (N*0x40000+0x3FFFFFFF)
- maxPlayers at +0x1FC, readyForNewPlayers at +0x1F8
- Client join sequence: 0x00 (settings) -> 0x01 (GameInit) -> 0x35 (MISSION_INIT) -> 0x37 (SCORE)

## GameSpy & LAN Discovery
- Game "bcommander", key "Nm3aZ9"; LAN: UDP `\status\` to 255.255.255.255:22101-22201
- See `docs/networking/gamespy-discovery.md`, `docs/networking/gamespy-crypto-analysis.md`

## Fragmented Reliable ACK Bug
- See `docs/networking/fragmented-ack-bug.md`
- All static code paths verified correct; bug requires runtime instrumentation
- ACK factory at 0x006bd1f0 (NOT in Ghidra func DB; decompiled via objdump)

## Cut Content
- See `docs/analysis/cut-content-analysis.md`
- TestMenuState=2: debug cheats. Self-destruct (Ctrl+D). Tractor docking (6 modes).
  Opcodes 0x04/0x05 dead.
