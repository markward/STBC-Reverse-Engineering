# STBC Reverse Engineering - Development Context

Reverse engineering Star Trek: Bridge Commander to produce behavioral specifications for [OpenBC](https://github.com/SandboxServers/OpenBC), a clean-room reimplementation. Includes a DDraw proxy DLL for runtime instrumentation, Ghidra annotation scripts, and extensive RE documentation. Cross-compiled from WSL2.

## Repo Layout
- `src/proxy/ddraw_main.c` - Entry point, includes 7 split files (~6260 lines total)
- `src/proxy/ddraw_main/` - Split implementation files:
  - `binary_patches_and_python_bridge.inc.c` - All binary patches, Python bridge (RunPyCode)
  - `game_loop_and_bootstrap.inc.c` - GameLoopTimerProc, bootstrap phases, DeferredInitObject
  - `core_runtime_and_exports.inc.c` - DllMain, COM proxy setup, exports
  - `packet_trace_and_decode.inc.c` - Packet tracing, AlbyRules cipher, opcode decoding
  - `socket_and_input_hooks.inc.c` - sendto/recvfrom hooks, input handling
  - `runtime_hooks_and_iat.inc.c` - IAT hooking, runtime patches
  - `message_factory_hooks.inc.c` - TGMessage factory interception
- `src/proxy/` - Other proxy DLL sources (ddraw7, surface7, d3d7, header, def)
- `src/scripts/Custom/DedicatedServer.py` - Python server config (checksum exempt)
- `src/scripts/Custom/ClientLogger.py` - Client-side diagnostic hooks (checksum exempt)
- `src/scripts/Local.py` - Server custom hook (checksum exempt)
- `src/scripts/ClientLocal.py` - Client custom hook (deployed as Local.py on client)
- `config/dedicated.cfg` - Empty trigger file (presence enables dedicated mode)
- `game/server/` - Live server game install (gitignored except readme.md)
- `game/client/` - Live client game install (gitignored except readme.md)
- `tools/` - Ghidra annotation scripts and analysis utilities
- `engine/` — **⚠️ CURRENTLY EMPTY except `readme.md`.** The three reference corpora below are
  advertised throughout this file and in `docs/`, but **are NOT present in this checkout** (verified
  2026-07-14, after four RE agents went looking for them and came back empty-handed). Either restore
  them or stop citing them. A copy of `nif.xml` exists outside the repo at
  `/Users/mward/Documents/Projects/nifxml/nif.xml`.
  - `engine/gamebyro-1.2-source/` - *(missing)* Gamebryo 1.2 full source (reference for NI class implementations)
  - `engine/mwse/` - *(missing)* MWSE reverse-engineered NI 4.0.0.2 headers. **⚠️ The long-standing claim
    that these have "identical struct sizes to NI 3.1" is FALSE (corrected 2026-07-14).** NI 4.0 deleted
    three V3.1-only fields (`Velocity`, `Has Bounding Volume`, `Bounding Volume`), so MWSE matches only
    at the two classes that lost nothing: NiObject (0x08) and NiObjectNET (0x14). It diverges by **+0x38**
    at NiAVObject (real 0xC8 vs MWSE 0x90) and NiNode (real 0xE8 vs MWSE 0xB0) — and therefore at every
    descendant. **MWSE field offsets do not translate below NiObjectNET.** See
    [docs/engine/gamebryo-cross-reference.md](docs/engine/gamebryo-cross-reference.md).
  - `engine/nif.xml` - *(missing)* NIF format spec from niftools (V3.1 field definitions for 21 of 42 NI 3.1-only classes)
- `docs/` - Reverse engineering notes, protocol docs, API reference
- `reference/decompiled/` - Ghidra C output (19 files, ~15MB total)
- `reference/scripts/` - Decompiled game Python (~1228 .py files)

## Build & Deploy
```bash
make build          # Cross-compile ddraw.dll
make deploy         # Deploy to BOTH server and client game dirs
make deploy-server  # Deploy proxy DLL + server scripts to game/server/
make deploy-client  # Deploy client logger scripts to game/client/
make run-server     # Deploy + launch server
make run-client     # Deploy client + launch client
make logs-server    # View server logs (proxy, packet trace, dedicated init)
make logs-client    # View client debug log
make clean          # Remove build artifacts
```

## Current Status: FUNCTIONAL MULTIPLAYER (COLLISION + SUBSYSTEM DAMAGE WORKING)
Client connects, checksums pass, reaches ship selection, picks ship, and plays with working
collision damage and subsystem damage. The main multiplayer loop is functional.

### What Works
- Headless boot (all 4 bootstrap phases), Python DedicatedServer.TopWindowInitialized() runs
- MultiplayerGame: ReadyForNewPlayers=1, MaxPlayers=8, ProcessingPackets=1
- GameSpy LAN discovery, checksum exchange (4 rounds), keepalive
- Import hook patches mission handlers for headless mode (func_code replacement)
- Client reaches ship selection screen, player appears on scoreboard
- **DeferredInitObject**: Python-driven ship creation with real NIF models and subsystems
- **InitNetwork timing**: Peer-array detection fires within ~1.4s (matches stock ~2s timing)
- **Collision damage**: Ships take hull and subsystem damage from collisions
- **Subsystem damage**: Individual subsystems (shields, weapons, engines) take and report damage
- **StateUpdate flags=0x20**: Server sends real subsystem health data (was 0x00/empty)
- Packet trace system: full hex dumps to `game/server/packet_trace.log`
- Client-side logging: `game/client/client_debug.log`
- CrashDumpHandler (SetUnhandledExceptionFilter) logs full diagnostics on any crash

### Known Issues
- `scoring dict fix rc=-1` - Python code for SCORE_MESSAGE send has an error
- Server's own ship object (player 0) still sends flags=0x00 (harmless — host's dummy ship)
- Double NewPlayerInGame: engine handler + our GameLoopTimerProc both fire
- SCORE_CHANGE (0x36) not sent for weapon kills on stock dedi — may be a stock BC bug (collision kills work)
- Collision event storm in headless mode (~43/sec vs stock ~0.04/sec) — **root cause UNKNOWN. Four hypotheses have now been RAISED AND REFUTED (2026-07-14). Read this before proposing a fifth.**
  - **Established fact (the one thing that is solid):** our ships have `ship+0xEC == 0`, and the rate limiter (`FUN_005A22A0`) returns **false** on its very first statement when that field is zero — and false **REJECTS** the collision. So if the server's own physics path ever ran the limiter, it would emit **zero** collisions. **Therefore 100% of the storm is inbound client-reported CollisionEffect(0x15).** The bug is in what makes *clients* send that fast, not in what the server generates.
  - ❌ **REFUTED — "rate limiting is disabled, hence 269× excess events."** Inverted with respect to the code: a zero `ship+0xEC` *suppresses* collisions, it cannot multiply them (corrected 2026-07-13).
  - ❌ **REFUTED — "the server never runs the rate-limiter gate and relays 0x15 unvalidated."** Half true but **not a deviation from stock**: the rate limiter lives on the **sender**, not the receiver, in stock too. `Handler_CollisionEffect_0x15` (`0x006A2470`) validates sender-is-a-participant, dedups (slot-A owner is authoritative), and enforces a bounding-sphere gap < 26.0 — then posts `0x008000FC`. It never calls the limiter, and stock doesn't either. Cannot explain a 1000× delta.
  - ❌ **REFUTED — "a ship's target is never populated (no opcode 0x0D), so the cooldown gate is always false."** **This was BACKWARDS and is retracted.** The target check at `05_game_mission.c:52329` is a **BONUS, not a penalty**: `if (otherShip->GetTarget() == this || ...) goto LAB_005A2666` **jumps past** the distance ladder *and* past the 1.333× multiplier. The ladder can only ever **lengthen** the cooldown (×2, ×5, or clamp to 1.0). A permanently-NULL target means the ladder **always runs**, making the server **stricter** — it predicts *fewer* collision events, not more.
  - ❌ **REFUTED — "we ship Settings byte 2 (`DAT_0097FAA2`) as 0 while stock ships 1, so clients run the loose distance ladder."** Mechanism is real (`:52342`: `W8==0 && (IsHost==0 || FAA2==0)` selects the **loose** 170/228/343 ladder over the **tight** 114/170 one, and `FAA2` → Settings byte 2 → client's `MainWindow(8)+0xB4` = `W8`). But the **packet trace kills it**: stock and our server both send settings bit byte **`0x61`** — byte-identical. See [docs/analysis/collision-trace-comparison.md](docs/analysis/collision-trace-comparison.md) § Settings. Clients configure `W8` identically against both servers.
  - **Where to look next:** `ShipClass::CollisionEffectHandler` @ **`0x005AF9C0`** is the missing caller of the rate limiter and has **no Ghidra function body** (emitted as a bare `LAB_`). Recovering it by raw PE disassembly would expose the client-side local-collision → limiter → emit-0x15 chain, which is where the storm must originate. That is the highest-value next step.
  - See [docs/gameplay/collision-rate-limiting.md](docs/gameplay/collision-rate-limiting.md) § C2/C9.
- Collision damage authority inverted — our server accepts client CollisionEffect(0x15) without server-side recomputation
- No server-side distance validation on CollisionEffect — stock validates bounding sphere gap < 26 units

### Key Fixes Applied (in ddraw_main.c split files)
1. **TGL FindEntry NULL fix** - code cave at 0x006D1E10, returns NULL when ECX is NULL
2. **Network NULL list guard** - code cave at 0x005B1D57, clears SUB/WPN flags when ship+0x284 NULL
3. **Subsystem hash check fix** - code cave at 0x005B22B5, prevents false anti-cheat kicks. **LOAD-BEARING, not a no-op** (corrected 2026-07-14): the subsystem integrity hash is **LIVE in stock MP** — every *client* emits it on each absolute-position update and the *host* validates it (>=1/sec per ship), kicking on mismatch. The old "dead code in MP" reading came from mislabeling `DAT_0097FA8A` as `IsMultiplayer` (it is **IsHost**). Our server false-kicks because it recomputes the hash from its own ship copy, whose cached subsystem pointers (`ship+0x2B0..+0x2DC`) do not match the client's. ⚠️ **Latent hole:** the cave tests `ship+0x284` (the subsystem *list*), but the hash actually reads the *cached pointer array* rooted at `ship+0x27C` — they correlate today, but a populated list with unpopulated cached slots would still false-kick. See [docs/protocol/subsystem-integrity-hash.md](docs/protocol/subsystem-integrity-hash.md).
4. **Compressed vector read guard** - validates vtable at 0x006D2EB0/0x006D2FD0
5. **CWD fix** - SetCurrentDirectoryA(g_szBasePath) in DllMain
6. **NewPlayerInGame handshake** - GameLoopTimerProc calls FUN_006a1e70 when player count increases
7. **Scoring dict registration** - adds player to scoring dictionaries after NewPlayerInGame
8. **Renderer pipeline proxy** - D3D7/DDraw7/Surface7 COM proxies provide valid objects to engine
9. **DeferredInitObject** - Python-driven ship creation: loads NIF, creates subsystems, populates ship+0x284
10. **InitNetwork peer-array detection** - detects new peers from WSN peer array (replaces broken bc-flag)

### Diagnostic Logs
- `game/server/ddraw_proxy.log` - Main proxy log (boot, game loop, patches)
- `game/server/packet_trace.log` - Full packet hex dumps with opcode decoding
- `game/server/tick_trace.log` - Per-tick CSV: timing, queues, player counts (15 columns)
- `game/server/crash_dump.log` - Full crash diagnostics (registers, stack, code bytes)
- `game/server/dedicated_init.log` - Python-side boot/runtime log
- `game/client/client_debug.log` - Client-side handler tracing

## Key Architecture

### Engine
- **NetImmerse 3.1** (predecessor to Gamebryo), DirectDraw 7 / Direct3D 7
- **Networking**: Winsock UDP (TGWinsockNetwork), NOT DirectPlay
- **Scripting**: Embedded Python 1.5, SWIG 1.x bindings (App/Appc modules)
- **Executable**: 32-bit Windows (stbc.exe, ~5.9MB, base 0x400000)

### Three Message Dispatchers
1. **NetFile dispatcher (FUN_006a3cd0)**: Checksums/file opcodes 0x20-0x27
2. **MultiplayerGame dispatcher (MpgameHandleMessage at 0x0069f2a0)**: Game opcodes 0x02-0x2A (jump table at 0x0069F534, 41 entries indexed by opcode-2). v5-validated 2026-05-28.
3. **MultiplayerWindow dispatcher (FUN_00504c10)**: Opcodes 0x00, 0x01, 0x16 (UI-level settings)
4. **Python SendTGMessage**: Opcodes 0x2C-0x39 (chat, scoring, game flow) bypass C++ dispatcher

### Game Opcode Table (v5-validated 2026-05-28 from MpgameHandleMessage jump table + packet traces)
| Opcode | Name | Handler | Type |
|--------|------|---------|------|
| 0x00 | Settings | FUN_00504d30 | Game config (gameTime, map, collision) — MultiplayerWindow dispatcher |
| 0x01 | GameInit | FUN_00504f10 | Game start trigger — MultiplayerWindow dispatcher |
| 0x02 | ObjCreate | FUN_0069f620 | Non-team object creation |
| 0x03 | ObjCreateTeam | FUN_0069f620 | Ship creation with team |
| 0x04 | (dead) | DEFAULT | Jump table default; boot sent via TGBootPlayerMessage |
| 0x05 | (dead) | DEFAULT | Jump table default |
| 0x06 | PythonEvent | FUN_0069f880 | **Primary event forwarding** (3432/session) |
| 0x07 | StartFiring | FUN_0069fda0 | Weapon fire begin (2282/session) |
| 0x08 | StopFiring | FUN_0069fda0 | Weapon fire end |
| 0x09 | StopFiringAtTarget | FUN_0069fda0 | Stop firing at specific target |
| 0x0A | SubsysStatus | FUN_0069fda0 | Subsystem toggle (shields, etc.) |
| 0x0B | AddToRepairList | FUN_0069fda0 | Crew repair assignment |
| 0x0C | ClientEvent | FUN_0069fda0 | Generic event forward (preserve=0) |
| 0x0D | PythonEvent2 | FUN_0069f880 | Alternate Python event path |
| 0x0E | StartCloak | FUN_0069fda0 | Cloak engage (event 0x008000E3) |
| 0x0F | StopCloak | FUN_0069fda0 | Cloak disengage (event 0x008000E5) |
| 0x10 | StartWarp | FUN_0069fda0 | Warp drive engage |
| 0x11 | RepairListPriority | FUN_0069fda0 | Repair priority ordering |
| 0x12 | SetPhaserLevel | FUN_0069fda0 | Phaser power/intensity (event 0x008000E0) |
| 0x13 | HostMsg | FUN_006A01B0 | Self-destruct request (client→host, 1-byte, no payload) |
| 0x14 | DestroyObject | FUN_006a01e0 | Object destruction |
| 0x15 | CollisionEffect | FUN_006a2470 | **Collision damage relay** (84/session) |
| 0x16 | UICollisionSetting | FUN_00504c70 | Collision toggle (MultiplayerWindow dispatcher) |
| 0x17 | DeletePlayerUI | FUN_006a1360 | Remove player from scoreboard |
| 0x18 | DeletePlayerAnim | FUN_006a1420 | "Player joined/left" floating text (TGL lookup, crash risk) |
| 0x19 | TorpedoFire | FUN_0069f930 | Torpedo launch (897/session) |
| 0x1A | BeamFire | FUN_0069fbb0 | Beam weapon hit |
| 0x1B | TorpTypeChange | FUN_0069fda0 | Torpedo type switch (event 0x008000FD) |
| 0x1C | StateUpdate | FUN_0069ff50 | **Per-tick object state replication** — see `docs/protocol/stateupdate.md` (v5-validated 2026-05-28) |
| 0x1D | ObjNotFound | FUN_006a0490 | Object lookup failure |
| 0x1E | RequestObj | FUN_006a02a0 | Request object data |
| 0x1F | EnterSet | FUN_006a05e0 | Enter game set |
| 0x29 | VisibleDamage ("Explosion") | FUN_006a0080 | **Cosmetic hull-breach geometry, NOT HP damage.** Wire: `[0x29][id:i32][pos:cv4][radius:cf16][strength:cf16]` — radius FIRST. See `docs/gameplay/combat-mechanics-re.md` §7 (corrected 2026-07-13) |
| 0x2A | NewPlayerInGame | FUN_006a1e70 | Player join handshake |

### Python-Level Messages (via SendTGMessage, bypass C++ dispatcher)
| Byte | Name | Notes |
|------|------|-------|
| 0x2C | CHAT_MESSAGE | We forward this |
| 0x2D | TEAM_CHAT_MESSAGE | We forward this |
| 0x35 | MISSION_INIT_MESSAGE | Game config |
| 0x36 | SCORE_CHANGE_MESSAGE | Score deltas |
| 0x37 | SCORE_MESSAGE | Full score sync |
| 0x38 | END_GAME_MESSAGE | Game over |
| 0x39 | RESTART_GAME_MESSAGE | Game restart |

### Settings Packet (opcode 0x00) - sent after checksums pass
`[0x00] [float:gameTime] [byte:0x008e5f59] [byte:0x0097faa2] [byte:playerSlot] [short:mapLen] [data:mapName] [byte:checksumFlag] [if 1: checksum data]`
Then opcode 0x01 (single byte).

### Key Globals

> **CRITICAL READING NOTE (2026-05-28)**: If you see docs in `docs/` or `engine/` referencing `0x0097FA88` as "IsClient", `0x0097FA89` as "IsHost", or `0x0097FA8A` as "IsMultiplayer", treat the FLAG NAMES with skepticism — the addresses are correct but the labels were inverted before today's cascade verification. Cross-check against this table.

| Address | What |
|---------|------|
| 0x0097FA00 | UtopiaModule base |
| 0x0097FA78 | TGWinsockNetwork* (UtopiaModule+0x78) |
| 0x0097FA7C | GameSpy ptr (+0xDC=qr_t) |
| 0x0097FA80 | NetFile/ChecksumMgr |
| 0x0097FA88 | **HasLocalPlayer** (BYTE) - 1=has local player ship; 0=dedicated server. *Shipped SWIG name: `UtopiaModule::IsClient`* — a misnomer (it is 1 on a listen host and in SP too), so we keep the behavioural label. |
| 0x0097FA89 | **GameLive** (BYTE) - 1=live MP game running; 0=SP or pre-game. *Shipped SWIG name: `UtopiaModule::IsMultiplayer`* — **this name is CORRECT for this byte**; the Python `App.g_kUtopiaModule.IsMultiplayer()` calls it. |
| 0x0097FA8A | **IsHost** (BYTE) - 1=host **or SP**; 0=client. *Shipped SWIG name: `UtopiaModule::IsHost`.* |
| 0x008e5f59 | Settings byte 1 (sent in opcode 0x00, currently 0x01) |
| 0x0097faa2 | Settings byte 2 (sent in opcode 0x00, currently 0x00) |
| 0x0097e238 | PlayWindow / Game state ptr (NOT TopWindow — corrected 2026-05-28 per docs/engine/ui-class-hierarchy.md) |
| 0x009878cc | TopWindow (root scene/window container — owns 5 MainWindow children) |
| 0x00991438 | **NOT a singleton — this is the SWIG `_TGEventManager_p` type-descriptor table entry** (3rd arg to SWIG_GetPointerObj in every `swig_TGEventManager_*` wrapper). [corrected 2026-07-14] |
| 0x0097f838 | **TGEventManager singleton** (a static object, not a pointer — `ECX` is loaded with this immediate at every AddEvent call site). Its event-type→handler map is the embedded member at **+0x2C = 0x0097f864**, which is the `this` for handler registration. |
| 0x009a09d0 | **UtopiaApp singleton** (sizeof 0xBC) — NOT a separate "Clock object". Derives from NiApplication; the base ctor 0x007b7180 publishes `this` here. The app IS the clock. `+0x90`=gameTime, `+0x94`=game frame delta, `+0x9c`=max delta, `+0x8c`=pause state, `+0x54`=**realTime** (NOT frameTime), `+0x5c`=real frame delta, `+0x74`=min frame interval. Identity proof: `swig_UtopiaApp_GetApp` @0x005eb6b0. Distinct from UtopiaModule @0x0097fa00 — whose *time* accessors ignore `self` and forward here. [corrected 2026-07-14] |

> **Flag-label cascade — status 2026-07-14 (sweep IN PROGRESS, see [docs/guides/flag-label-cascade-sweep.md](docs/guides/flag-label-cascade-sweep.md))**
>
> **The names are settled and PROVEN — by the SWIG export table, which names all three bytes exactly:**
> `swig_UtopiaModule_IsClient` @0x005E98B0 reads `+0x88`; `swig_UtopiaModule_IsMultiplayer` @0x005E99B0
> reads `+0x89`; `swig_UtopiaModule_IsHost` @0x005E9AB0 reads `+0x8A`. This is ground truth and does not
> depend on any doc.
>
> **⚠️ Two earlier claims in this very note were themselves WRONG and are retracted:**
>
> 1. **"They form a cyclic permutation."** No — it was a **straight swap of `0x89` and `0x8A`**.
>    `0x0097FA88 = IsClient` was **already the shipped name** and was never wrong. All three old labels
>    were *real* names, merely misassigned.
> 2. **"MultiplayerGame_Start (0x00438C70) is decisive."** That function is **absent from
>    `reference/decompiled/`** and cannot be cited. (`MultiplayerGame_Ctor` @0x0069E590 writes **only**
>    `FA89`.) Use instead: the SWIG table; the PlayWindow ctor @0x00405C10, which sets `FA8A = 1` when
>    there is **no network object at all** (single-player — so the byte cannot mean "IsMultiplayer"); and
>    the branch at 0x0069CA60 where `IsHost && !HasLocalPlayer` loads the TGL string **"Dedicated Server"**.
>
> **🚨 DO NOT grep for the label string `IsMultiplayer` to find affected docs.** `IsMultiplayer` is the
> **correct** name for `0x0097FA89`, and the Python `App.g_kUtopiaModule.IsMultiplayer()` calls straight
> into it — most bare occurrences are legitimate. **Grep the three ADDRESSES.** Some affected docs carry
> the mislabel in prose with no label string at all.
>
> ### ⚠️ The "names-only, behavior-is-fine" assumption is FALSE — a mislabel already inverted a real conclusion (2026-07-14)
>
> The note above reassures readers that only the *names* are wrong and the documented *behavior* still holds. **That is not safe.** A mislabeled flag name does not stay contained in a name column — downstream authors reason *from* the name and reach wrong conclusions about behavior.
>
> **Proven case:** `docs/protocol/subsystem-integrity-hash.md` concluded the anti-cheat hash was **"dead code in multiplayer"** and built a whole "Dead Code Proof" section around it. That conclusion existed **only** because `DAT_0097FA8A` was labeled `IsMultiplayer`. Under the correct label (**IsHost**), the sender gate (`!IsHost` = *I am a client*) and the receiver gate (`IsHost`) are **exact complements** — so **every client emits the hash and the host validates it, at least once per second per ship. The anti-cheat is LIVE.** The doc was not merely misnamed; it reached the opposite of the truth, and it certified our own binary patch as an unnecessary safety no-op when in fact **that patch is the only thing preventing our dedicated server from booting every player who joins.**
>
> **Docs whose flag labels have now been corrected**: `docs/protocol/subsystem-integrity-hash.md`, `docs/protocol/stateupdate.md`. The rest of the ~28 are still unswept. **When you hit one, re-derive the conclusion — do not assume the behavior section survived the rename.**

## Python 1.5 Quirks (CRITICAL)
- `print "string"` (no parens), `except Exception, e:` (not `as e`)
- No list comprehensions, no ternary, no `os`/`string` module imports
- **`x in dict` FAILS** - use `dict.has_key(x)`
- **`'sub' in 'string'` FAILS** - use `strop.find(string, sub) >= 0`
- **`__import__('A.B.C')`** returns package A; actual module in `sys.modules['A.B.C']`
- **Always delete .pyc** after editing .py files

## Multiplayer Checksum System
- `scripts/Custom/` directory is EXEMPT from checksums
- `scripts/Local.py` is also exempt - vanilla clients can connect to modded servers

## Decompiled Source Reference
19 organized files in `reference/decompiled/`:
- `01_core_engine.c` - Core engine, memory, containers
- `02_utopia_app.c` - UtopiaApp, game init, Python bridge
- `03_game_objects.c` - Ships, weapons, systems, AI
- `04_ui_windows.c` - UI panes, windows, menus
- `05_game_mission.c` - Mission logic, scenarios
- `09_multiplayer_game.c` - MP game logic, handlers
- `10_netfile_checksums.c` - Checksums, file transfer
- `11_tgnetwork.c` - TGWinsockNetwork, packet I/O

## Documentation Index

> **v5 evidence-standard re-validation campaign COMPLETE (2026-05-28)**: 59/59 docs validated across 4 families — engine (10/10 verified), protocol (22/22), networking (11/11), gameplay (16/16). See each family's `v5-validation-status.md` tracker.

### Architecture
- [docs/architecture/architecture-overview.md](docs/architecture/architecture-overview.md) - How the proxy DLL works, COM chain, bootstrap phases
- [docs/architecture/dedicated-server.md](docs/architecture/dedicated-server.md) - Bootstrap sequence, patches, crash handling
- [docs/architecture/multiplayer-mission-infrastructure.md](docs/architecture/multiplayer-mission-infrastructure.md) - Mission scripting infrastructure
- [docs/architecture/main-loop-timing.md](docs/architecture/main-loop-timing.md) - Game loop timing analysis

### Protocol
- [docs/protocol/wire-format-spec.md](docs/protocol/wire-format-spec.md) - Hub: summary opcode tables, subsystem catalog, anti-cheat hash
- [docs/protocol/transport-layer.md](docs/protocol/transport-layer.md) - Raw UDP packet, 7 transport types, TGMessage layout, fragment reassembly
- [docs/protocol/stream-primitives.md](docs/protocol/stream-primitives.md) - TGBufferStream read/write, bit packing, CF16, CompressedVector3/4
- [docs/protocol/checksum-opcodes.md](docs/protocol/checksum-opcodes.md) - Opcodes 0x20-0x28: checksum request/response, file transfer, 5 rounds
- [docs/protocol/game-opcodes.md](docs/protocol/game-opcodes.md) - Opcodes 0x00-0x2A: Settings, GameInit, ObjCreate, PythonEvent, weapons, etc.
- [docs/protocol/stateupdate.md](docs/protocol/stateupdate.md) - Opcode 0x1C: dirty flags, 8 field formats, round-robin subsystem/weapon serialization
- [docs/protocol/object-replication.md](docs/protocol/object-replication.md) - FUN_0069f620 object create/update, serialization chain
- [docs/protocol/python-messages.md](docs/protocol/python-messages.md) - Opcodes 0x2C+: TGMessage script messages, SendTGMessage API, wire examples
- [docs/protocol/pythonevent-wire-format.md](docs/protocol/pythonevent-wire-format.md) - PythonEvent (opcode 0x06) RE: polymorphic TGStreamedObject transport, 4 event classes, collision→repair chain
- [docs/protocol/tgobjptrevent-class.md](docs/protocol/tgobjptrevent-class.md) - TGObjPtrEvent (factory 0x010C): class layout, wire format, 5 C++ producers, 45% of combat PythonEvents
- [docs/protocol/set-phaser-level-protocol.md](docs/protocol/set-phaser-level-protocol.md) - SetPhaserLevel (opcode 0x12) RE: TGCharEvent wire format, generic event forward group
- [docs/protocol/collision-effect-protocol.md](docs/protocol/collision-effect-protocol.md) - CollisionEffect (opcode 0x15) RE: wire format, CompressedVec4_Byte contacts, handler validation
- [docs/protocol/delete-player-ui-wire-format.md](docs/protocol/delete-player-ui-wire-format.md) - DeletePlayerUI (opcode 0x17) RE: TGEvent transport, join/disconnect player list, scoreboard dependency
- [docs/protocol/stateupdate-subsystem-wire-format.md](docs/protocol/stateupdate-subsystem-wire-format.md) - Subsystem health wire format: linked list order, WriteState formats, round-robin
- [docs/protocol/subsystem-integrity-hash.md](docs/protocol/subsystem-integrity-hash.md) - Subsystem integrity hash: **LIVE in MP** (client emits, host validates + kicks). ⚠️ The old "dead code in MP" summary was the OPPOSITE of the truth — an artifact of the DAT_0097FA8A mislabel. Our PatchSubsystemHashCheck is load-bearing, not a no-op.
- [docs/protocol/cf16-precision-analysis.md](docs/protocol/cf16-precision-analysis.md) - CF16 precision tables and mod compatibility
- [docs/protocol/cf16-explosion-encoding.md](docs/protocol/cf16-explosion-encoding.md) - CF16 explosion encoding, mod weapon-type ID compatibility
- [docs/protocol/objcreate-serialization.md](docs/protocol/objcreate-serialization.md) - Full object serialization chain
- [docs/protocol/message-trace-vs-packet-trace.md](docs/protocol/message-trace-vs-packet-trace.md) - Stock-dedi opcode cross-reference
- [docs/protocol/tgmessage-routing.md](docs/protocol/tgmessage-routing.md) - TGMessage routing RE: relay-all, star topology, mod compatibility

### Networking
> **v5 validation status (2026-05-28)**: Networking family campaign closed at 11/11 docs validated (2 verified + 9 partial). See [docs/networking/v5-validation-status.md](docs/networking/v5-validation-status.md) for the per-doc tracker.

- [docs/networking/network-protocol.md](docs/networking/network-protocol.md) - Protocol architecture, event system, handler tables
- [docs/networking/multiplayer-flow.md](docs/networking/multiplayer-flow.md) - Complete client/server join flow (connect → play)
- [docs/networking/gamespy-discovery.md](docs/networking/gamespy-discovery.md) - GameSpy LAN/internet discovery, master server, QR1 crypto
- [docs/networking/gamespy-crypto-analysis.md](docs/networking/gamespy-crypto-analysis.md) - GameSpy challenge-response cryptography
- [docs/networking/alby-rules-cipher-analysis.md](docs/networking/alby-rules-cipher-analysis.md) - AlbyRules! packet encryption cipher
- [docs/networking/tgmessage-routing-cleanroom.md](docs/networking/tgmessage-routing-cleanroom.md) - Clean-room TGMessage routing spec
- [docs/networking/netimmerse-transport-deep-dive.md](docs/networking/netimmerse-transport-deep-dive.md) - NetImmerse transport layer internals
- [docs/networking/fragmented-ack-bug.md](docs/networking/fragmented-ack-bug.md) - Fragmented reliable message ACK bug
- [docs/networking/ack-outbox-deadlock.md](docs/networking/ack-outbox-deadlock.md) - ACK-outbox deadlock: two-pass processing, memory leak, data starvation
- [docs/networking/disconnect-flow.md](docs/networking/disconnect-flow.md) - Player disconnect: 3 detection paths, cleanup cascade
- [docs/networking/ship-death-lifecycle.md](docs/networking/ship-death-lifecycle.md) - Ship death in MP: Explosion + respawn, DestroyObject NOT used

### Gameplay
> **v5 validation status (2026-05-28)**: Gameplay family campaign closed at 16/16 docs validated (6 verified + 10 partial). See [docs/gameplay/v5-validation-status.md](docs/gameplay/v5-validation-status.md) for the per-doc tracker.

- [docs/gameplay/combat-mechanics-re.md](docs/gameplay/combat-mechanics-re.md) - Consolidated combat RE: shields, cloak, weapons, repair, tractor
- [docs/gameplay/damage-system.md](docs/gameplay/damage-system.md) - Damage: HP pipeline (converges on ApplyDamageAtPoint 0x005AFD70 -> DamageSystem 0x005AF4A0 -> SetCondition 0x0056C470) vs the separate damage-geometry system. **Rewritten 2026-07-13; corrected again 2026-07-14** — OQ2 and OQ3 both CLOSED, and the boxed "everything is in bounding-radius units / a 1.5 radiusBonus swallows every subsystem" claim is **RETRACTED** (`NiAVObject+0x94` is world *scale*; the world bound is at `+0x1C`). Collisions hurt every subsystem because **the hull is unconditionally appended to the damage list**, not because of a radius bonus.
- [docs/gameplay/damage-vfx-rendering.md](docs/gameplay/damage-vfx-rendering.md) - **Ship damage VFX + destructible geometry (2026-07-14, 6 agents + adjudication).** The cosmetic half of damage, and it is far more than "scorch decals": damage volumes carve a **voxel occupancy grid**, triangles are **degenerated out of the hull mesh**, the mesh is **re-partitioned into connected components**, and severed components **spawn as physics debris** with proportional mass — all as a deadline-budgeted background job. **Closes damage-system.md OQ2**: the weapon-vs-shield absorb routine is `ShipClass::ApplyWeaponHit` (**0x005AED90**) and the `bHitHull` resolver is `ShipClass::TestHit` (**0x005AE730**) — both `.rdata`-vtable-only bodies with no Ghidra function object, which is why six weeks of corpus greps found nothing. Shipped shield model: **≥60% absorbs 100%; 10–60% leaks up to 60% pass-through; <10% is not even ray-tested** (the shot goes straight to hull). **Retracts "splash is the only shield drain"** — weapons drain via `SetCurShields`. Shield bubble = a tessellated spherical cap with **per-vertex alpha re-randomized every frame** over a hardcoded 3.0s fade. **The 5–15s death lifetime is rolled inside the *cosmetics* script** (`Effects.ObjectExploding`) and read back by `Ship::Destroyed` — a headless server that stubs it out leaves ships that never expire. Whole carve chain is **off in live MP**, which causes a bounded per-life **volume leak**.
- [docs/gameplay/hull-subsystem.md](docs/gameplay/hull-subsystem.md) - HullClass (0x8027 at ship+0x2C4): generic damageable-section type, condition at instance+0x30, 1-byte wire format. **Rewritten 2026-07-13.**
- [docs/gameplay/shield-system.md](docs/gameplay/shield-system.md) - Shield system: 6 facings, splash-damage absorption, power gating. **Re-audited 2026-07-13 — 12 corrections to the 2026-05-28 v5 pass.** Shield facing HP is decremented by ONE path in the corpus (ship-death splash, even 1/6 split, no facing geometry); the "directed damage → shield zone → SetCurShields" chain does not exist; the old `ShieldProperty` table was actually `ShipSubsystem`.
- [docs/gameplay/cloaking-state-machine.md](docs/gameplay/cloaking-state-machine.md) - Cloak device: 4 states, shield disable, energy failure auto-decloak
- [docs/gameplay/weapon-firing-mechanics.md](docs/gameplay/weapon-firing-mechanics.md) - Weapons: phaser charge/discharge, torpedo reload, CanFire gates. **Rendering pass added 2026-07-14 (Part 5)**: phaser beam pipeline + the 0.35s "buildup" (two converging emitter sparks, `0x004E7200`), torpedo visuals (**built by Python per shot — no NIF model**; the photon/quantum glow rides a custom `NiTimeController` at `0x004F5780` that spins it, scale-pulses it, and twinkles its flare star — while the **disruptor has no controller** and is rebuilt imperatively from `Torpedo::Update`), pulse/tractor, weapon audio, headless-server stub list. Closed OQ1/OQ2/OQ3; retracted the "0.9/0.6 draw depth" (it is **sound gain**) and the `0x00575270` "beam scale" (it is `PulseWeapon::GetDamageScale`).
- [docs/gameplay/sensor-subsystem.md](docs/gameplay/sensor-subsystem.md) - SensorSubsystem (ship+0x2C8, class 0x8023). **Rewritten 2026-07-14 after a 4-agent adversarial re-audit; the 2026-05-28 v5 "verified" pass was wrong in every section.** Range = `BaseSensorRange(prop+0x4C) × NormalPowerPercentage(+0x98) × ConditionPercentage(+0x34)`. Visibility gates on cloak, **Set membership** (not faction), **nebula interference** (`0x800E` = CT_NEBULA — the old doc misread this as a "retry budget"), and a shipped **>120% power-boost reveal** that makes the whole Set visible. The `+0xB0` list is a **probe list** (recursive vision extension), not a visible-object cache. `0x005671C0` is **GetIdentificationTime (4.0s)**, not GetBaseSensorRange. **Sensor event IDs were shifted by three** in all prior docs — correct: 0x800087 RANGE_CHANGED / 0x800088 SHIP_IDENTIFIED / 0x800089 NEAR / 0x80008A FAR / 0x80008B PERIODIC_SCAN (0x800085/86 belong to tractor/torpedo). The whole contact layer is player-centric and **does not run on a dedicated server**.
- [docs/gameplay/power-system.md](docs/gameplay/power-system.md) - Power/reactor system RE: 3-class architecture, battery/conduit model, per-ship tables
- [docs/gameplay/repair-system.md](docs/gameplay/repair-system.md) - Complete repair system RE: queue, rate formula, priority toggle, 7 event handlers
- [docs/gameplay/repair-tractor-analysis.md](docs/gameplay/repair-tractor-analysis.md) - Repair teams + tractor: 6 modes, multiplicative drag, no direct damage
- [docs/gameplay/repair-event-object-ids.md](docs/gameplay/repair-event-object-ids.md) - Repair event object ID analysis
- [docs/gameplay/collision-detection-system.md](docs/gameplay/collision-detection-system.md) - Collision: TWO independent pipelines (ProximityManager sweep-and-prune + a separate bounding-sphere proximity query). Re-audited 2026-07-13 — the old "3-tier funnel" narrative described a call edge that does not exist
- [docs/gameplay/collision-rate-limiting.md](docs/gameplay/collision-rate-limiting.md) - Per-pair collision cooldown: hash table, cooldown decision tree, distance ladder. Re-audited 2026-07-13 (ship+0xEC polarity inverted; OQ1 closed)
- [docs/gameplay/collision-shield-interaction.md](docs/gameplay/collision-shield-interaction.md) - Collision/weapon/AoE damage distribution. **Re-audited 2026-07-13: shield facings are NOT subsystems and are NOT drained by collision or weapon damage — the weapon shield-absorption path is ABSENT from the decompiled corpus (open question)**
- [docs/gameplay/self-destruct-pipeline.md](docs/gameplay/self-destruct-pipeline.md) - Self-destruct: opcode 0x13 (1-byte, **unreliable**), 3 execution paths. **Re-audited 2026-07-14 — 12 corrections; the 2026-05-28 v5 pass was substantially wrong.** Self-destruct is just `ShipClass::DamageSystem(hull, maxCondition, attacker=NULL, forceKill=1)`. **`ship+0x2C4` is the HULL, not the PowerSubsystem** (SWIG-verified; agrees with hull-subsystem.md) — the "one-shot the reactor → cascade" thesis is retracted. `ShipSubsystem::IsCritical` is the sole gate converting subsystem destruction into ship death. **`ship+0x14C` is LifeTime, not hull HP, and FLT_MAX means ALIVE** (polarity was inverted). The **9.5s explosion is not a constant** — Python rolls it randomly in [5.0, 15.0) per death. Death event is forwarded by `ObjectExplodingHandler` (0x006A1240), not HostEventHandler. OQ1/OQ2/OQ3 closed.
- [docs/gameplay/objcreate-unknown-species-analysis.md](docs/gameplay/objcreate-unknown-species-analysis.md) - ObjCreate with unknown species: failure modes, crash risks
- [docs/gameplay/ai-architecture.md](docs/gameplay/ai-architecture.md) - AI behavior tree: 13 C++ classes (incl. 5 CodeAI accelerators), vtable layouts, global AI-manager tick scheduler, Python bridge, FuzzyLogic, shipped behavior catalog. **Re-audited 2026-07-13 against reference/decompiled — 9 material corrections to the 2026-05-28 v5 pass.**
- [docs/gameplay/ship-navigation.md](docs/gameplay/ship-navigation.md) - Ship movement: turn computation, impulse model, in-system warp, network authority. **Re-audited 2026-07-14 — every section had material errors and 2 of the prior pass's own corrections were regressions.** Root cause: function names were *invented* and then reasoned from, while the shipped names sat in the SWIG export table all along. Key reversals: the per-tick movement model (`0x005adbd0`, a **velocity P-controller**) was never identified; in-system warp's engage distance is a **parameter** (C++ default 575, AI override 295 — the old "295" was right and the "50.0f correction" was wrong); **`ship+0x84` does not exist** (Ghidra `int*` artifact double-counting `+0x210`); `0x00561230`/`0x00561330` were **swapped**; the engine formulas' `(1−x)` term is **tractor drag**, not power efficiency; impulse clamps to **[−1,+1]** (reverse impulse); `ship+0x29C` is an **exclusion** list, not a weapon sub-list; and the host **does not relay opcode 0x1C** — it re-authors StateUpdate per peer and omits kinematic bits toward each ship's owner. **Targeting now defers to [targeting-system.md](docs/gameplay/targeting-system.md)** — but note that doc was itself rewritten 2026-07-14 and its old headline was inverted (see below).
- [docs/gameplay/targeting-system.md](docs/gameplay/targeting-system.md) - Ship targeting state machine (ShipClass +0x21C..+0x230). **Rewritten 2026-07-14 after a 4-agent adversarial re-audit; the 2026-05-28 v5 "verified" pass was INVERTED on its headline.** Target state **IS** replicated — **client→host on every change, opcode 0x0D** (`MultiplayerGame::ChangedTargetHandler` @0x006A1A70 is registered **only when `IsHost==0`, i.e. on CLIENTS**; the old doc read `DAT_0097FA8A` under its pre-cascade inverted name and concluded "SP-only"). Host does **not** relay to peers, and target is **not** in StateUpdate — those two negative results stand. Also: **changing target STOPS ALL FIRE** (`0x005B0BB0` is `StopFiringAllWeapons`; WeaponSystem vt+0x90 is `StopFiring`, not "OnTargetChanged"); the aim offset lives in the **target's local frame**, not world space; `GetNextTarget` is a **cyclic binary search** over the Set's sorted object array (no `set+0x68` linked list); the AI "shared-target weight" `_DAT_00888860` **does not exist** (nine per-AI weights at cfg+0xA0..+0xC0, plus a Python `"Priority"` dict hook). 18 corrections + 3 shipped defects. **OQ1: nothing in the binary or the shipped scripts posts `ET_SET_TARGET` (0x8000E1) — the event the remote-apply handler listens on — so the client's SEND is proven but the host's APPLY is not.**
- [docs/gameplay/bridge-character-system.md](docs/gameplay/bridge-character-system.md) - Bridge crew RE: CharacterClass (**0x8016**, NOT 0x8009 — that is Torpedo), the TG animation layer (TGAnimationManagerClass / TGAnimNode / TGAnimAction / TGSequence), name→Python-callback animation dispatch, chair + turbolift-door set animations, mission walk-on/walk-off choreography, 7 shipped defects. **Client-side only — never replicated; out of scope for the dedicated server.**
- [docs/gameplay/bridge-rendering.md](docs/gameplay/bridge-rendering.md) - Bridge rendering + VFX RE: the **viewscreen is NOT a render-to-texture** (no `NiRendered*` exists in the binary) — it is a second full render pass of the space set through a cloned NiCamera into a screen-space sub-rect, drawn before the bridge (`BridgeSet::Render` 0x00665F20, `ViewScreenObject::RenderViewscreen` 0x00678A80). The bridge has **no NiLight** (lighting is a 256-entry vertex-colour LUT remap) and **no particle code** (it reuses the general `EffectAction` system). Console explosions pick a hardpoint uniformly at random (`GetHardpointProperty` 0x00663DB0). Documents a shipped defect: `OnHullDamageEvent` Branch A upcalls `DoHullDamage(1.0)` hardcoded on the critical-hull path, so a nearly-destroyed ship plays *light*-damage bridge effects. **RETRACTS** the "crew reactions gated off at low graphics detail" claim in bridge-character-system.md. **Client-side only — out of scope for the dedicated server.**
- [docs/gamemode-system.md](docs/gamemode-system.md) - Gamemode/mission system RE: two-layer architecture, scoring, wire formats, team system, end/restart flow

### Decompilation (Project Utopia — recompile stbc.exe from RE'd source)
- [docs/superpowers/specs/2026-07-14-utopia-matching-decomp-design.md](docs/superpowers/specs/2026-07-14-utopia-matching-decomp-design.md) - **Design**: matching decomp of stbc.exe (MSVC 6, reccmp-scored). Scope corrected to **22,351 functions** (~14,800 hand-decompile) after Phase 0 recovered 3,857 vtable-only virtuals.
- [docs/superpowers/plans/2026-07-14-utopia-phase0.md](docs/superpowers/plans/2026-07-14-utopia-phase0.md) - **Phase 0 plan** (executed 2026-07-14): harness, inventory, link-order, SWIG signatures, vtables, class skeletons, foundation headers. 67 tests, all offline.
- [decomp/](decomp/) - The workspace: `tools/` (analysis toolkit), `inventory.db` (22,351-function source of truth), `include/Ni/` (foundation inline headers), `reccmp-project.yml` + `CMakeLists.txt` (day-1-ready for the Windows/MSVC6 box).
- [decomp/LINK-ORDER-FINDINGS.md](decomp/LINK-ORDER-FINDINGS.md) - Why per-`.obj` game reconstruction needs the PDB (string staircase too sparse; demo link-diff shares link order).
- [docs/engine/original-build-archaeology.md](docs/engine/original-build-archaeology.md) - Original build: PDB path (codename **Utopia**), `/MT /O2 /GR-` flags, ~526 game objs, 4 MI classes / zero virtual inheritance, source-tree unrecoverability.
- [docs/engine/pdb-hunt.md](docs/engine/pdb-hunt.md) - Hunt for a surviving `stbc.pdb` (would obsolete most reconstruction work).

### Engine
- [docs/engine/renderer-function-map.md](docs/engine/renderer-function-map.md) - **Renderer census (2026-07-14)**: the ~1,900-function render surface in 3 tiers (DX7/DDraw backend → NetImmerse scene graph → TG draw layer). Full per-frame pipeline, the 55-slot NiRender vtable, the vertex-buffer draw path, ~55 class inventory, NiCamera/NiD3DRender/NiNode struct layouts, the 2D/HUD+font path, the particle tick. **Also documents the merged-symbols contamination (§11) and the .rdata vtable blind spot (§12) — read those before trusting any `Ni*` name.**
- [docs/engine/binary-variants.md](docs/engine/binary-variants.md) - **The 5 stbc.exe builds** (demo 1.0, retail CD 1.0, retail CD 1.1, retail CD 1.1 cracked, GOG digital). **This project targets Retail CD v1.1.** Explains why the `size:` fields in doc frontmatter (6182400 vs 6394712) are unreliable — neither was measured, at most one is right, and the only exe on disk is the demo. **Cite the build by name, not by size.**
- [docs/engine/rtti-class-catalog.md](docs/engine/rtti-class-catalog.md) - 670 classes: 129 NI, 124 TG, ~420 game (RTTI extraction)
- [docs/engine/gamebryo-cross-reference.md](docs/engine/gamebryo-cross-reference.md) - 129 NI classes cross-referenced: Gb 1.2, MWSE, nif.xml
- [docs/engine/nirtti-factory-catalog.md](docs/engine/nirtti-factory-catalog.md) - 117 NiRTTI factory registrations with addresses
- [docs/engine/netimmerse-vtables.md](docs/engine/netimmerse-vtables.md) - Vtable maps for 6 core NI classes
- [docs/engine/event-system-architecture.md](docs/engine/event-system-architecture.md) - TGEventManager dispatch, handler tables, TGCallback/TGConditionHandler internals
- [docs/engine/ui-class-hierarchy.md](docs/engine/ui-class-hierarchy.md) - UI inheritance tree, MainWindow type IDs, event constants, TGDialogWindow buttons
- [docs/engine/function-map.md](docs/engine/function-map.md) - 18K-function organized map
- [docs/engine/function-mapping-report.md](docs/engine/function-mapping-report.md) - Annotation script reference (currently unapplied); current Ghidra naming = 25.8% (4,797/18,581, auto-analysis only)
- [docs/engine/decompiled-functions.md](docs/engine/decompiled-functions.md) - Key function analysis

### Guides
- [docs/guides/developer-workflow.md](docs/guides/developer-workflow.md) - Build, deploy, test workflow
- [docs/guides/reading-decompiled-code.md](docs/guides/reading-decompiled-code.md) - Tips for reading Ghidra output
- [docs/guides/binary-patching-primer.md](docs/guides/binary-patching-primer.md) - Code caves, JMP hooks, calling conventions
- [docs/guides/python-152-guide.md](docs/guides/python-152-guide.md) - Python 1.5.2 compatibility guide
- [docs/guides/swig-api.md](docs/guides/swig-api.md) - SWIG function reference
- [docs/guides/flag-label-cascade-sweep.md](docs/guides/flag-label-cascade-sweep.md) - **OPEN WORK (4/33 done)**: the `DAT_0097FA8A` mislabel ("IsMultiplayer" → actually **IsHost**) propagated wrong *conclusions*, not just wrong names, into ~33 docs. Work-list, correct semantics, triage method, and the proof that "names-only, behavior is fine" is false.
- [docs/guides/lessons-learned.md](docs/guides/lessons-learned.md) - Debugging techniques, pitfalls, protocol discoveries
- [docs/troubleshooting.md](docs/troubleshooting.md) - Symptom-to-cause quick reference


### Analysis
- [docs/analysis/collision-trace-comparison.md](docs/analysis/collision-trace-comparison.md) - Stock dedi vs OpenBC: byte-level wire format comparison, 6 behavioral gaps
- [docs/analysis/stock-trace-analysis.md](docs/analysis/stock-trace-analysis.md) - Ground truth from stock dedi traces: 10 findings, opcode frequencies
- [docs/analysis/valentines-day-battle-analysis.md](docs/analysis/valentines-day-battle-analysis.md) - Comprehensive 33.5min 3-player stock trace: 59 deaths, full opcode table, parity checklist, authority summary
- [docs/analysis/openbc-collision-test-feb22.md](docs/analysis/openbc-collision-test-feb22.md) - Per-species power failures (species 10-13) + collision rate limiting absent (28,504 packets/11min)
- [docs/analysis/subsystem-trace-analysis.md](docs/analysis/subsystem-trace-analysis.md) - Ship subsystem creation pipeline (from stock trace)
- [docs/analysis/cut-content-analysis.md](docs/analysis/cut-content-analysis.md) - Cut/hidden features: ghost missions, fleet command AI, tractor docking
- [docs/analysis/empty-stateupdate-root-cause.md](docs/analysis/empty-stateupdate-root-cause.md) - Why flags=0x00 happened (RESOLVED)
- [docs/analysis/black-screen-investigation.md](docs/analysis/black-screen-investigation.md) - Client disconnect investigation (RESOLVED)
- [docs/analysis/tgl-lookup-crash-analysis.md](docs/analysis/tgl-lookup-crash-analysis.md) - Client AV at FUN_006f56f0: TGL resource lookup returns near-NULL on player join (0x18/NewPlayerInGameHandler)
- [docs/analysis/veh-cascade-triage.md](docs/analysis/veh-cascade-triage.md) - Why VEH was removed (historical)

### OpenBC Clean-Room Specs
- **OpenBC**: `../OpenBC/docs/collision-shield-interaction.md` - Clean-room collision-shield spec
- **OpenBC**: `../OpenBC/docs/repair-system.md` - Clean-room repair system spec
- **OpenBC**: `../OpenBC/docs/power-system.md` - Clean-room power system spec
- **OpenBC**: `../OpenBC/docs/set-phaser-level-wire-format.md` - Clean-room SetPhaserLevel spec
- **OpenBC**: `../OpenBC/docs/ack-outbox-deadlock.md` - Clean-room ACK-outbox deadlock spec
- **OpenBC**: `../OpenBC/docs/self-destruct-system.md` - Clean-room self-destruct spec
- **OpenBC**: `../OpenBC/docs/pythonevent-wire-format.md` - Clean-room PythonEvent spec
- **OpenBC**: `../OpenBC/docs/ship-death-lifecycle.md` - Clean-room ship death/respawn spec
- **OpenBC**: `../OpenBC/docs/wire-formats/delete-player-ui-wire-format.md` - Clean-room DeletePlayerUI (0x17) wire format
- **OpenBC**: `../OpenBC/docs/wire-formats/delete-player-anim-wire-format.md` - Clean-room DeletePlayerAnim (0x18) wire format + TGL crash risk
- **OpenBC**: `../OpenBC/docs/wire-formats/event-forward-wire-format.md` - Clean-room GenericEventForward (0x07-0x12, 0x1B) group spec
- **OpenBC**: `../OpenBC/docs/gamemode-system.md` - Clean-room gamemode spec: scoring rules, wire formats, team system, end/restart flow, server implementation requirements, state tracking
- **OpenBC**: `../OpenBC/docs/game-systems/ai-system.md` - Clean-room AI behavior tree spec: node types, conditions, compound behaviors, difficulty, fleet commands
- **OpenBC**: `../OpenBC/docs/game-systems/ship-movement.md` - Clean-room ship movement spec: targeting, impulse model, turn computation, in-system warp, network authority

## Ghidra Annotation Scripts (REFERENCE ONLY — NOT CURRENTLY APPLIED)

> **v5 policy**: The 8 annotation scripts in `tools/` are NOT run against the current Ghidra import (created 2026-05-28). Prior runs produced known-wrong function names that caused downstream RE churn. Under v5, naming happens function-by-function via `FUNCTION_DOC_WORKFLOW_V5` with `analyze_function_completeness` scoring. See [docs/guides/v5-doc-validation-workflow.md § "Why no annotation scripts"](docs/guides/v5-doc-validation-workflow.md) for the policy.

The scripts below describe what each WOULD produce if run (script intent verified during v5 doc #6 validation; counts not currently applied):
- `tools/ghidra_annotate_globals.py` - Would label 19 globals, ~2,355 key RE'd functions, 22 Python module tables (~2,396 total)
- `tools/ghidra_annotate_nirtti.py` - Would label 117 NiRTTI factory + 117 registration functions (234 total)
- `tools/ghidra_annotate_swig.py` - Would name 3,990 SWIG wrapper functions from PyMethodDef table
- `tools/ghidra_annotate_python_capi.py` - Would name 113 Python C API functions, 10 module inits, type objects, globals (137 total)
- `tools/ghidra_annotate_pymodules.py` - Would walk 21 Python module method tables, name 266 C implementations
- `tools/ghidra_annotate_vtables.py` - Would auto-discover ~97 vtables from NiRTTI factories: 1,090 virtuals + 96 ctors + 84 dtors (1,270 total)
- `tools/ghidra_annotate_swig_targets.py` - Would trace SWIG wrappers to C++ targets (4 named; 3,986 are inline field accessors)
- `tools/ghidra_discover_strings.py` - Would name 33 functions from debug strings + add 515 comments

**Current Ghidra state** (2026-07-14, measured against the live `~/stbc` database after the merged-symbols commit):

| Category | Count | % of 23,188 |
|---|---|---|
| `FUN_*` / `thunk_FUN_*` (unnamed) | 13,512 | 58.3% |
| Ghidra auto artifacts (`Unwind@`, `Catch@`, `switchD`, `j_`) | 4,695 | 20.2% |
| `swig_*` (from SWIG ABI export) | 3,976 | 17.1% |
| Real symbols (hand-named + address-symbol blend) | 1,005 | 4.3% |

Meaningful names = 4,981 (`swig_*` + real), consistent with the "+4,942 functions" of commit `00cbfaa`. The dispatcher at `0x0069f2a0` is now named `MultiplayerGame_ReceiveMessage` in the database (docs elsewhere still call it `MpgameHandleMessage` — same function). See [docs/engine/function-mapping-report.md](docs/engine/function-mapping-report.md) for coverage details.

> ### ⚠️ The merged symbols are CONTAMINATED — do not trust `Ni*` class-method names (2026-07-14)
>
> The symbol merge of commit `00cbfaa` introduced **two systematic naming errors**, each independently
> found by multiple RE agents and then confirmed by an adversarial verification pass. Full detail and
> the remediation oracles are in [docs/engine/renderer-function-map.md § 11](docs/engine/renderer-function-map.md).
>
> **Error A — class blocks named after a DERIVED class instead of the base they implement. ❌ STILL
> UNREPAIRED.** (The 2026-07-14 repair pass fixed only Error B's role suffixes. `0x007e5630` is genuinely
> `NiNode::LoadBinary` but still carries the prefix `NiBezierMesh_`.)
> `NiColorData_ctor` @0x007d87a0 is really `NiObject::NiObject`. `NiBezierMesh_ctor` @0x007e37c0 is
> really `NiNode::NiNode`. `NiDirectionalLight_ctor` @0x007f37a0 is really `NiLight_ctor`. The error
> **concentrates on abstract base classes** (4/4 tested were wrong) — a base's `.text` block inherits
> the name of its first derived child. Population at risk: **315** `Ni*` class-method names;
> **129 already proven wrong**; full-sweep estimate **~150–230 of 315 (≈50–70%)**.
>
> **Error B — the streaming quartet is rotated. ✅ REPAIRED in the live DB 2026-07-14.** The importer
> emitted names in *declaration* order against a vtable in *memory* order. True order: **slot 4 =
> `LoadBinary`, 5 = `LinkObject`, 6 = `RegisterStreamables`, 7 = `SaveBinary`**. Confirmed three ways:
> byte probe on `NiObject`; parent-call-chain propagation (**441 functions, zero contradictions**); and
> a full `.rdata` vtable harvest (**72/72 vtables**, no class deviates — the rule is rigid).
> **81 renames applied**; readback of all 128 streaming functions shows zero mismatches.
> ⚠️ Do **not** reuse the naive "+0x40 read vs +0x44 write" probe to re-derive this — it false-positives
> on ordinary object fields at those offsets (it returns AMBIGUOUS on `NiNode`). The **parent-call chain**
> is the sound discriminator.
>
> **Scope is bounded — this is the good news.** Only the **1,005 non-swig rows** are at risk. The
> **3,976 `swig_*` rows are ground truth** (derived from the PyMethodDef table), as are the 236 `py_*`
> and 234 `NiRegister_*`/`NiFactory_*` rows.
>
> **`tools/merged/stbc_merged_symbols.csv` STILL CONTAINS THE BAD MAPPINGS.** Re-applying it will
> re-break the database and undo the repairs. **Regenerate it from the oracles below; do not re-run it.**
>
> Two exact detection oracles (no heuristics needed):
> 1. **Class identity** — `NiRegister_X` passes the *literal class-name string* to the factory registry
>    (93/96 catalog strings byte-verified in the PE). The class's ctor is the first function after its
>    registration fn; the ctor's `mov dword ptr [reg], <imm>` yields the vtable; vtable slot 0 is
>    `B8 <&ms_RTTI> C3`. That gives a stable **vtable ↔ ms_RTTI ↔ class-name** join. Name every block
>    from the *string*, never from a sibling.
> 2. **Method role** — from the ctor-derived vtable, name by slot: 4→`LoadBinary`, 5→`LinkObject`,
>    6→`RegisterStreamables`, 7→`SaveBinary`.
>
> **Rule of thumb:** if an address appears at the same slot in more than one class's vtable, its name
> must be the **base** class. And when auditing names, never let your evidence be downstream of the
> names you are auditing — that is exactly how one agent re-derived the very error it was checking.

> ### ⚠️ Ghidra's `.rdata` vtable blind spot
> Ghidra auto-analysis does **not** follow `.rdata` vtable pointers, so hundreds of real function bodies
> reachable only through a vtable (most of the NiD3DRender vtable, most of the particle system, and the
> `LoadBinary`/`SaveBinary`/`GetRTTI`/`GetType` bodies across the NI tree) have **no Ghidra function
> object at all**. `rename_function_by_address` and `decompile_function_by_address` both fail on them,
> and GhidraMCP 1.4 has no `create_function` endpoint. **An MCP miss is NOT evidence the code is absent**
> — recover it by raw disassembly of the PE. ≥135 such bodies were counted during the renderer census
> alone; the true figure is plausibly 200–300 there and far higher DB-wide. A Ghidra script that
> force-disassembles every `.text` target found inside a `.rdata` vtable would likely recover **several
> thousand functions project-wide** — the single highest-leverage tooling fix available.

## Knowledge Preservation

After completing long-form reverse engineering analysis where findings are high-confidence (verified against live game traces or decompiled code), **always**:
1. Write or update a `docs/` markdown file with the findings (function addresses, call graphs, data layouts, gate conditions)
2. Update agent memory files with key discoveries for cross-session continuity
3. Add new docs to the Documentation Index above

This ensures hard-won RE knowledge is never lost between sessions.

## Agent Team

This project uses specialized agents for ALL analysis, research, and investigation work. The orchestrator (main conversation) does NOT perform these tasks directly — it delegates to agents, synthesizes their findings, and writes the actual code.

### Hard Rules
1. **Agents do research and analysis ONLY.** They must NEVER write or modify project source code. Code changes are exclusively the orchestrator's job.
2. **All Ghidra MCP tool usage** (`mcp__ghidra__*`) MUST go through the `game-reverse-engineer` agent. Never call Ghidra tools directly.
3. **Launch agents in parallel** when their tasks are independent. A crash investigation might need `win32-crash-analyst` + `game-reverse-engineer` + `x86-patch-engineer` simultaneously.
4. **Use 1 to all 7 agents** as the situation demands. Simple tasks need one agent; complex issues may need findings from multiple agents combined before writing code.
5. **Agents report findings back.** The orchestrator reads their reports, synthesizes a fix, writes the code, and tests it.

### Agent Roster

| Agent | Domain | Use For |
|-------|--------|---------|
| `game-reverse-engineer` | Binary RE, Ghidra decompilation, code archaeology | Decompiling functions, tracing xrefs, identifying vtable layouts, understanding what code does. **Only agent with Ghidra MCP access.** |
| `netimmerse-engine-dev` | NetImmerse 3.1.1 / Gamebryo engine internals | Scene graph questions, NIF format, renderer pipeline, NiNode hierarchy, engine object lifecycle, headless server architecture |
| `stbc-original-dev` | Design intent, original developer perspective | Ambiguous decompiled code, "was this a bug or intentional?", how features were meant to work, cut content reasoning |
| `python-152-reviewer` | Python 1.5.2 compatibility | Reviewing/writing Python code for BC's embedded interpreter, catching version-incompatible constructs |
| `x86-patch-engineer` | x86-32 instruction encoding, code caves, binary patches | Code cave construction, JMP/CALL displacement calculation, calling convention analysis, VEH handler logic, stack frame layout |
| `win32-crash-analyst` | Crash triage, VEH/SEH, register dumps | Analyzing crash logs, access violations, NULL dereference chains, bad vtable calls, determining root cause from register snapshots |
| `network-protocol-analyst` | UDP protocol, packet traces, handshake flows | Decoding packet_trace.log hex dumps, tracing opcode sequences, identifying where client/server conversations break down |

### Typical Workflows

**Crash investigation:**
1. `win32-crash-analyst` triages the crash log (registers, stack, access pattern)
2. `game-reverse-engineer` decompiles the crashing function and its callers
3. `x86-patch-engineer` designs the binary fix (code cave, EIP skip, or instruction patch)
4. Orchestrator writes the C code in ddraw_main.c

**Client disconnect debugging:**
1. `network-protocol-analyst` decodes the packet trace around the disconnect
2. `game-reverse-engineer` traces the message handler chain
3. `stbc-original-dev` explains expected handshake behavior
4. Orchestrator implements the fix

**New proxy method needed:**
1. `game-reverse-engineer` decompiles the caller to understand expected behavior
2. `netimmerse-engine-dev` explains what the engine expects from the COM interface
3. Orchestrator implements the proxy method

## Ghidra MCP Setup

Live decompilation runs through a local Ghidra + GhidraMCP bridge. Current working setup (macOS, 2026-07-14):

| Piece | Location / value |
|---|---|
| Ghidra | `/Applications/ghidra_11.3.2_PUBLIC` — launch with `ghidraRun` |
| Extension | `Ghidra/Extensions/GhidraMCP` (GhidraMCP 1.4) |
| Bridge + venv | `~/.ghidramcp/` (`bridge_mcp_ghidra.py`, `mcp`, `requests`) |
| Ghidra project | `~/stbc` (has merged symbols applied) |
| HTTP port | **8080** |

```bash
claude mcp add ghidra -- \
  ~/.ghidramcp/venv/bin/python ~/.ghidramcp/bridge_mcp_ghidra.py \
  --ghidra-server http://localhost:8080/
```

**Ghidra must be running with `stbc.exe` open** — the bridge is a proxy, so the MCP tools go dead the moment Ghidra closes.

Version and setup gotchas (all hit during the 2026-07-14 install):
- **Use Ghidra 11.3.2, not 12.x.** GhidraMCP 1.4 pins `ghidraVersion=11.3.2` and 12.x refuses to load it.
- **Ghidra is not in Homebrew.** Download the zip from the NSA GitHub releases page.
- **Extensions go in `Ghidra/Extensions/<name>/`**, which is scanned at startup. `Extensions/Ghidra/` is a *different* directory that holds distributable zips and is NOT auto-loaded.
- **Never install the extension in two places** (install dir + `~/Library/ghidra/.../Extensions`). Ghidra hard-fails at startup: `AssertException: Multiple modules collided with same name`.
- **Enable the plugin under File → Configure → _Developer_**, not Miscellaneous. GhidraMCPPlugin declares `packageName = "Developer"`.
- The `Module manifest file error ... GHIDRA_MODULE_NAME=GhidraMCP` lines on startup are cosmetic and can be ignored.
