# Game Archaeology Specialist — Memory

Field journal for binary archaeology on stbc.exe. The binary is finite; every dig builds the shared map.

**Index discipline:** one line per entry, hook only. Detail lives in the linked file — never inline it here. This index is loaded into context every session and is dropped past ~24KB, so a bloated index silently loses its own tail.

## ⚠️ Read first — known-wrong or superseded

- [Cascade Verification Flags 2026-05-28](cascade-verification-flags-20260528.md) — **The flag cascade.** `0x0097FA88`=HasLocalPlayer, `0x0097FA89`=GameLive, `0x0097FA8A`=IsHost. Pre-cascade docs invert these; ~28 docs still carry the wrong names.
- [Gameplay Foundation #5 Weapon-Firing Validation 2026-05-28](gameplay-foundation-weapon-firing-validation-20260528.md) — ⚠️ **SUPERSEDED 2026-07-13, DO NOT TRUST.** Its "ZERO formula/wire/constant errors" verdict was false on all three counts and several of its own corrections were the errors. Current truth: `docs/gameplay/weapon-firing-mechanics.md`.
- **v5 blind spot (general):** a v5 "verified" stamp attests that *addresses* were checked — **not** that the semantics attached to them are right, and not completeness. Two docs (ai-architecture, weapon-firing) have now failed re-audit despite clean v5 passes. Treat confident prose in pre-2026-07-13 docs as hypothesis.
- **Folded literals:** Ghidra folds `.rdata` float loads into literals. Named float `DAT_` symbols are usually NOT recoverable from the decompile — prior passes *invented* them and stamped them "byte-confirmed". Grep before citing.
- **Merged symbols:** grepping `FUN_<addr>` silently misses functions that exist under real names. Grep the header form `====== 0x00572b80`.
- **Best oracle:** the SWIG wrapper table (`07_audio_input.c`) gives method name → exact vtable slot with zero inference, plus exact field offsets. `App.py` gives the class tree.

## Build archaeology / matching decomp

- [Original Source Tree Recovery 2026-07-14](original-source-tree-recovery-20260714.md) — **Project codename = "Utopia"; source root `C:\Utopia\current\code\`.** Full Rich-header parse (1348 recs, ~996 objs), `.text` library banding, EXACTLY 4 MI classes, no `__FILE__` leakage. Also: docs' `size:` fields are wrong for the on-disk exe.

## Engine

- [Engine Snapshot 2026-05-28](engine-snapshot-20260528.md) — v5 ground truth: binary fingerprint, naming coverage 25.7% (not 83%), annotation scripts unapplied.
- [Dispatcher Recovery 2026-05-28](dispatcher-recovery-20260528.md) — MpgameHandleMessage @ 0x0069F2A0 recovered (DATA-only xref); jump table decoded.
- [Struct Skeletons 2026-05-28](struct-skeletons-20260528.md) — MultiplayerGame (0x200), TGMessage (0x2C), TGBufferStream (0x2C), PlayerSlot (0x18).
- [TGBufferStream Vtable 2026-05-28](tgbufferstream-vtable-20260528.md) — ⚠️ its 0x40 class was later re-IDed as the wire-container, NOT TGBufferStream. See stream-primitives.
- [NiRTTI Factory Validation 2026-05-28](nirtti-factory-validation-20260528.md) — 117 registrations; NiAlloc=0x00718CB0; NiNode vtable=0x00898F2C.
- [NetImmerse Vtables Validation 2026-05-28](netimmerse-vtables-validation-20260528.md) — 6 anchors; canonical NiTriShape vtable=0x00899374; `__purecall`=0x00859A0B.
- [TG Hierarchy Vtables Validation 2026-05-28](tg-hierarchy-vtables-validation-20260528.md) — 9-vtable Ship chain; TGObject vtable 0x00896278; universal slot-1 GetTypeID.
- [Gamebryo Cross-Reference Validation 2026-05-28](gamebryo-cross-reference-validation-20260528.md) — MWSE-equivalence DEBUNKED: NI 3.1 NiAVObject=0xC8 (not 0x90), NiNode=0xE8.
- [Event System Validation 2026-05-28](event-system-validation-20260528.md) — TGCallback/TGConditionHandler/TGEvent anchored; EventManager singleton 0x00991438.
- [UI Class Hierarchy Validation 2026-05-28](ui-class-hierarchy-validation-20260528.md) — TopWindow=0x009878CC (NOT 0x0097E238, which is PlayWindow); MainWindow type-IDs 3/4/6.
- [Decompiled Functions Validation 2026-05-28](decompiled-functions-validation-20260528.md) — 34 addrs exist; 5/5 spot-checks pass. Cleanest engine doc.
- [TGSet Lifecycle 2026-05-28](tgset-lifecycle-validation-20260528.md) — SetClass/BridgeSet/WarpSet (0x80D1-3); base vtable 0x00888A7C size 0x13C; no Multi1/2/3 sets in binary.
- [Tick-Rate Inventory 2026-05-28](tick-rate-inventory-validation-20260528.md) — **Stock tick is a PeekMessage spin (~60-200Hz), NOT WM_TIMER.** StateUpdate is UNGATED. Also: two Ghidra ctor symbols are historical misnames.

## Protocol

- [Protocol Snapshot 2026-05-28](protocol-snapshot-20260528.md) — Phase 1 recon: 3 dispatchers + 16 handlers + 6 NetFile sub-handlers + 16 stream primitives.
- [Wire-Format-Spec Validation 2026-05-28](wire-format-spec-validation-20260528.md) — Hub. 41 opcodes + 3 dispatchers confirmed; anti-cheat hash is dead in MP.
- [Stream-Primitives Validation 2026-05-28](stream-primitives-validation-20260528.md) — **CV3 = 3 bytes (NOT 5).** 0x30-byte SWIG TGBufferStream @ 0x006CEFE0.
- [Transport-Layer Validation 2026-05-28](transport-layer-validation-20260528.md) — AlbyRules re-keys per packet; MTU=1024; SendPacket 0x006B9870.
- [Game-Opcodes Validation 2026-05-28](game-opcodes-validation-20260528.md) — 41-entry jump table re-decoded. ZERO corrections.
- [Checksum-Opcodes Validation 2026-05-28](checksum-opcodes-validation-20260528.md) — 2 C: 0x22/0x23 dialog swap; "5th round 0xFF" was fabricated.
- [Python-Messages Validation 2026-05-28](python-messages-validation-20260528.md) — cleanest pre-v5 protocol doc.
- [TGMessage-Routing Validation 2026-05-28](tgmessage-routing-validation-20260528.md) — 3 routing mechanisms (C++ "Forward", Python "NoMe", connect broadcast). Peer has TWO IDs (+0x18 network, +0x1C session).
- [StateUpdate Validation 2026-05-28](stateupdate-validation-20260528.md) — Sender 0x005B17F0, Receiver 0x005B21C0. 8 dirty-bit payload sizes byte-confirmed.
- [Object-Replication Validation 2026-05-28](object-replication-validation-20260528.md) — 6/6 claims confirmed. Active-slot SWAP via DAT_0097FA84/8C.
- [ObjCreate-Serialization Validation 2026-05-28](objcreate-serialization-validation-20260528.md) — 3 C: velocity is CV4; playerSlots base +0x74; vtable[+0x118] reads species only.
- [StateUpdate-Subsystem Wire-Format 2026-05-28](stateupdate-subsystem-wire-format-validation-20260528.md) — WriteState 100% byte-confirmed. 2 C on ship slot table.
- [Per-Ship Subsystem Wire-Format 2026-05-28](per-ship-subsystem-validation-20260528.md) — 4 ships sampled byte-by-byte; cycle-byte math matches exactly. ZERO wire corrections.
- [TGObjPtrEvent Validation 2026-05-28](tgobjptrevent-validation-20260528.md) — layout 0x2C + wire 21B + 11 event types. **"TGSubsystemEvent (0x101)" is a fabrication — it IS TGEvent.**
- [PythonEvent Wire Format 2026-05-28](pythonevent-wire-format-validation-20260528.md) — MpgameHandlePythonEvent @ 0x0069F880 handles BOTH 0x06 and 0x0D.
- [Set-Phaser-Level Validation 2026-05-28](set-phaser-level-validation-20260528.md) — TGCharEvent (0x105) wire 18B; sender 0x006A1970; applier 0x00574180.
- [Delete-Player-UI Validation 2026-05-28](delete-player-ui-validation-20260528.md) — TWO REGISTRIES (NiRTTI vs TGFactory). Class 0x866 vtable 0x00895848.
- [CF16 Batch Validation 2026-05-28](cf16-batch-validation-20260528.md) — 5 .rdata constants byte-confirmed; CV4=5 bytes for explosion.
- [Subsystem-Integrity-Hash 2026-05-28](subsystem-integrity-hash-validation-20260528.md) — hash + kick path confirmed; 6 of 12 slot labels stale.
- [Collision-Effect-Protocol 2026-05-28](collision-effect-protocol-validation-20260528.md) — ROCK-SOLID, zero wire corrections. Distance gap 26.0f @ 0x008955C8.
- [ObjNotFound Triad 2026-05-28](objnotfound-triad-validation-20260528.md) — 0x1D/0x1E/0x1F. 3 C; bypasses TGFactory.
- [Message-Trace vs Packet-Trace 2026-05-28](message-trace-vs-packet-trace-validation-20260528.md) — closes protocol family 22/22. Paired-trace differential catches direction asymmetry + decoder bugs.
- [Packet Bundling Validation 2026-05-28](packet-bundling-validation-20260528.md) — **510B usable datagram; 4-pass drain; fragmentation chunk = 412B (HARD requirement for OpenBC).**

## Networking

- [Network-Protocol Validation 2026-05-28](networking-foundation-network-protocol-validation-20260528.md) — "Two Dispatchers" should be THREE; EventManager (0x0097F838) vs TGEventManager (0x00991438) conflation.
- [AlbyRules Cipher 2026-05-28](networking-foundation-alby-cipher-validation-20260528.md) — ZERO algorithm corrections. Per-packet re-key + byte-0-skip + GameSpy bypass confirmed.
- [GameSpy Discovery 2026-05-28](networking-foundation-gamespy-discovery-validation-20260528.md) — RC4 PRGA + heartbeat 30s + 11-slot vtable byte-confirmed. 4 C on the qr_t table.
- [GameSpy Crypto 2026-05-28](networking-foundation-gamespy-crypto-validation-20260528.md) — ZERO algorithm C. Wire is `\gamever\1.6\` not 1.1.
- [NetImmerse Transport 2026-05-28](networking-foundation-netimmerse-transport-validation-20260528.md) — peer seq offsets +0x24/+0x26/+0x28/+0x2A correct. Its "retransmit exhaustion" hypothesis was superseded by leaf #9.
- [TGMessage Routing Cleanroom 2026-05-28](networking-mid-tgmessage-cleanroom-validation-20260528.md) — **"Automatic Relay (C++ layer)" is FACTUALLY WRONG** — relay is per-handler, gated on IsHost. Causes an OpenBC over-relay bug.
- [Multiplayer-Flow 2026-05-28](networking-mid-multiplayer-flow-validation-20260528.md) — 3 C: slot offset +0x78; 0x0097E238 = PlayWindow; "silent failure when no files" is wrong (6-byte placeholder).
- [ACK-Outbox Deadlock 2026-05-28](networking-leaf-ack-outbox-deadlock-validation-20260528.md) — canonical ACK root cause. Gate flow-control, NOT counter logic. Supersedes the transport memo's hypothesis.
- [Fragmented ACK Bug 2026-05-28](networking-leaf-fragmented-ack-bug-validation-20260528.md) — first half rock solid; "Root Cause: Missing Cleanup" is BINARY-WRONG (it's the deadlock, not a leak). OQ: Bug 1 unresolved.
- [Disconnect-Flow 2026-05-28](networking-leaf-disconnect-flow-validation-20260528.md) — 5 C: two handler fns SWAPPED; two peer offsets SWAPPED; a 4th detection path was missed.
- [Ship-Death-Lifecycle 2026-05-28](networking-leaf-ship-death-lifecycle-validation-20260528.md) — ObjectExplodingHandler @ 0x006A1240. SP writes lifetime; MP serializes 0x06 to "NoMe".

## Gameplay

- [Damage-System 2026-05-28](gameplay-foundation-damage-system-validation-20260528.md) — CENTRAL damage hub. 5 C; **ProcessDamage has 3 callers, not 1** (refutes the doc's own "ALL DAMAGE FLOWS THROUGH DoDamage").
- [Shield-System 2026-05-28](gameplay-foundation-shield-system-validation-20260528.md) — 4 C: property+0x48 is NormalPowerWanted at runtime; **per-ship recharge table was FABRICATED** (real stock hardpoint values recorded); IsShieldBreached threshold is 1.0 not 0.
- [Power-System 2026-05-28](gameplay-foundation-power-system-validation-20260528.md) — C1 HIGH: vtable-to-class map circular-shifted across 8 of 11 classes. Reactor does NOT inherit PoweredSubsystem.
- [Collision-Detection 2026-05-28](gameplay-foundation-collision-detection-validation-20260528.md) — ZERO wire/formula errors; collision-event is TGObjPtrEvent.
- [AI-Architecture 2026-05-28](gameplay-foundation-ai-architecture-validation-20260528.md) — ⚠️ passed v5 clean, then failed a 2026-07-13 re-audit with 9 omission/mislabel errors. See [[v5-validation-blind-spot]].
- [Combat-Mechanics 2026-05-28](gameplay-mid-combat-mechanics-validation-20260528.md) — was rated cleanest gameplay doc; its §4 class tree was nonetheless corrected twice (2026-07-13). Tractor force formula + AABB subsystem damage are solid.
- [Cloaking-State-Machine 2026-05-28](gameplay-mid-cloaking-validation-20260528.md) — 4 C: StopCloaking gate reads isFullyCloaked not tryingToCloak; event 0x00800078 is CLOAK_COMPLETED not BEGINNING; CloakTime is **5.0f** (not OpenBC's 3.0).
- [Ship-Navigation 2026-05-28](gameplay-mid-ship-navigation-validation-20260528.md) — 5 C: +0x1F8/+0x1FC swapped; convergence sink reversed; +0x87 cycle FABRICATED; InSystemWarp=50.0f; ET_EXITED_WARP FABRICATED.
- [Repair Batch 2026-05-28](gameplay-mid-repair-batch-validation-20260528.md) — C1 HIGH: Path 1 wire factory ID wrong. Tractor side rock solid. `0x008E5528` = "NoMe".
- [Repair Memo Contradiction 2026-05-28](repair-memo-contradiction-resolution-20260528.md) — ADD_TO_REPAIR_LIST: factory **0x0101**, payload **16 bytes**. Both prior memos were wrong in different ways.
- [Repair-Event-Object-IDs 2026-05-28](gameplay-leaf-repair-event-ids-validation-20260528.md) — 7-step ctor chain byte-confirmed. Assembly was decisive where decomp obscured the thiscall.
- [Collision Leaves Batch 2026-05-28](gameplay-leaves-collision-batch-validation-20260528.md) — rate-limiter @ Ship-vtable+0x13C = 0x005A22A0; all distance/cooldown constants confirmed; ship+0xEC enable flag confirmed.
- [Self-Destruct Pipeline 2026-05-28](gameplay-leaf-self-destruct-validation-20260528.md) — opcode 0x13. DestroyObject handler exists but is NEVER invoked in MP ship-death (0/59 in battle trace).
- [ObjCreate-Unknown-Species 2026-05-28](gameplay-leaf-objcreate-species-validation-20260528.md) — 3 failure scenarios reproduce binary control flow exactly. MAX_SHIPS=46.
- [Targeting State Machine 2026-05-28](targeting-system-validation-20260528.md) — **target state is NOT replicated.** ship+0x21C is a cycle cursor (resolves ship-nav's "+0x87 fabricated"). Found cut savegame code.
- [Sensor & Hull Subsystem 2026-05-28](sensor-hull-subsystem-validation-20260528.md) — DEFINITIVE: ship+0x2C4=HullSubsystem (reactor is +0x2B0); ship+0x2C8=SensorSubsystem.
- [Gamemode System 2026-05-29](gamemode-system-validation-20260529.md) — **DOC-WRONG:** ship+0x2E4 is NetPlayerID, not team_id. Mission2 teams are pure Python. Weapon-kill SCORE_CHANGE stock bug explained architecturally.

## Cross-cutting / authority

- [Authority + Ordering 2026-05-29](authority-ordering-validation-20260529.md) — **DEFINITIVE MP authority + order-of-ops.** StateUpdate 0x20 start_idx is a top-level ser_list node index (NOT flat); children absorbed inline by recursion. Full originator/authority matrices.
- [Host Event Emission Catalog 2026-05-29](host-event-emission-catalog-20260529.md) — which events the host originates vs relays. 0x1A BeamFire is client-input-only; 0x29 Explosion only in catch-up replay. OpenBC parity checklist.
- [Crash-Patch Lineage 2026-05-29](crash-patch-lineage-20260529.md) — 10 binary patches × OpenBC applicability. **All 10 SKIP for OpenBC.** Pattern: TG coded for the invariant case; headless + modern Windows breaks it.
