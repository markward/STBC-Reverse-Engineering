> [docs](../README.md) / [guides](README.md) / lessons-learned.md

# Lessons Learned

## Debugging Techniques That Work
- **MSG_PEEK routing**: Perfect for shared socket demuxing. Check first byte without consuming.
- **Ghidra MCP integration**: Decompile functions on demand during development. Invaluable.
- **ProxyLog diagnostics**: Adding detailed logging at each phase of bootstrap catches issues early.
- **Packet tracing**: Full hex dumps to packet_trace.log with opcode decoding. Cross-reference
  with message_trace.log (receive path) for complete picture.
- **Stock-dedi comparison**: Running the stock dedicated server with an OBSERVE_ONLY proxy DLL
  captures the correct packet flow. Compare stock traces against our traces to identify divergence.
- **CrashDumpHandler**: SetUnhandledExceptionFilter with full register/stack dumps to crash_dump.log.
  Process terminates cleanly on any unhandled exception. Each crash site is then fixed with a
  targeted binary patch (code cave or instruction patch).

## Critical Timing Discovery: bc Flag is Unreliable
The `bc` flag at `peer+0xBC` in the TGWinsockNetwork peer structure was used to detect when
a peer's checksum exchange completed. **This flag is unreliable**:
- Takes 200+ ticks (~7 seconds) to transition from 0 to 1
- In some test runs, **never flips at all** (remained 0 after 1000+ ticks)
- Is set deep in the checksum pipeline, NOT at actual completion time
- The actual checksum exchange completes within 1-2 ticks of connection

**Correct approach**: Detect new peers by scanning the WSN peer array directly (`WSN+0x2C` =
array pointer, `WSN+0x30` = count, each peer at `pp+0x18` = peer ID). This fires at connect
time and matches stock server timing.

## DeferredInitObject: How Headless NIF Loading Works
NIF model loading is **not renderer-dependent** — it's file I/O via NiStream::Load. The problem
was that the game only creates ship objects in response to network deserialization (ObjCreateTeam),
and the initial object has no NIF model loaded. The solution:

1. C-side GameLoopTimerProc detects new ship objects (polls after InitNetwork fires)
2. Python `DeferredInitObject(playerID)` determines ship class from species index
3. Calls `ship.LoadModel(nifPath)` on the ship object
4. Engine's AddToSet/SetupProperties pipeline creates 33 subsystem objects
5. ship+0x284 linked list is now populated, StateUpdate sends real health data

This is called "deferred" because it happens after the ship already exists on the network.

## PatchNetworkUpdateNullLists MUST Stay Enabled
Even with DeferredInitObject creating subsystems for client ships, the server's own player-0
ship still has NULL subsystems (it's a dummy ship that never gets a NIF model). The safety cave
at 0x005B1D57 clears SUB/WPN flags for objects with NULL ship+0x284. **Disabling this causes a
fatal crash** at 0x005B1EDB. Tested and confirmed.

## MISSION_INIT_MESSAGE Timing is Critical
Stock server sends MISSION_INIT_MESSAGE ~2 seconds after client connects. If it arrives too
late (our broken path: ~13 seconds), the client has already stopped responding to packets.
The timing fix (peer-array detection instead of bc-flag) brought this down to ~1.4 seconds,
which is within the stock's expected window.

## Common Pitfalls
- **WSN+0x30 is NOT player count**: It's a monotonically increasing counter (packet/connection counter). Don't use it to track active players.
- **connState naming is inverted**: State 2 = HOST (not client), State 3 = CLIENT (not host).
- **SWIG type checking is strict**: Can't recast `_p_TGNetwork` to `_p_TGWinsockNetwork` by string manipulation. SWIG validates the type suffix.
- **procPkts (+0x10D) is NOT "process packets"**: It's a force-disconnect flag. Only matters for client path. Host ignores it.
- **GameSpy recvfrom steals game packets**: Without the peek router, GameSpy's recvfrom loop in qr_process_incoming consumes ALL packets from the shared socket. Set qr_t+0xE4=0 and handle queries ourselves.
- **Don't rely on wsprintfA for long strings**: Truncates at 1024 bytes silently.
- **VEH crash recovery creates zombie objects**: Vectored Exception Handlers that redirect
  registers to dummy buffers create objects that pass NULL checks but contain garbage data.
  These zombies cause worse cascade crashes (100/sec) than the original failures. The correct
  approach is preventing the crash at source with targeted binary patches, not recovering from it.
  See [docs/veh-cascade-triage.md](../analysis/veh-cascade-triage.md) for full analysis.
- **PatchChecksumAlwaysPass was WRONG**: Forcing checksum flag from 0 to 1 at 0x006a1b75
  corrupted the Settings packet. Flag=0 means "no mismatches" which is correct for the first
  player connecting to an empty server (no peers to compare against). Flag=1 triggers
  FUN_006f3f30 which appends bogus mismatch correction data.

## A mislabeled global does not stay contained in a name

**`DAT_0097fa8a` was labeled "IsMultiplayer" for months. It is `IsHost`.** The real names were sitting
in the SWIG export table the entire time — `swig_UtopiaModule_IsClient` reads `+0x88`,
`IsMultiplayer` reads `+0x89`, `IsHost` reads `+0x8A`. `0x89` and `0x8A` had simply been **swapped**.

The tempting reassurance — *"only the name is wrong; the documented behavior still holds"* — is
**false**, and we have the receipts:

- The subsystem anti-cheat hash was certified **"dead code in multiplayer"**, with a whole "Dead Code
  Proof" section built on it. It is **live**: every client emits it, the host validates it and kicks on
  mismatch. We had labeled our own load-bearing patch (`PatchSubsystemHashCheck`) a safety no-op — when
  it is the only thing stopping the server from booting every player who joins. **The false kicks we
  actually observed were never consistent with "dead code." That was the tell, and it was ignored for
  six weeks.**
- The `0x80` StateUpdate flag was written up as an **unexplained client/host desync**. It is just the
  client arm of a host/client branch. **We documented a bug that does not exist.**
- `FUN_00445d90`'s "when IsMultiplayer, zero the server address and force port 0x5655" is *nonsense*
  for a client. As "when **IsHost**", it is obvious: a host has no server to dial and binds the
  well-known port. **The wrong name made an incoherent claim look normal.**
- `objcreate-unknown-species-analysis.md` invented a section titled *"Relay Loop Gating (Not Explicit
  IsHost Check)"* to explain away a gate that is **right there in the code** (`JZ 0x0069F705`). The
  mislabel didn't just cause an error — it caused a *fabricated mechanism* to cover for the error.

**The lessons:**

1. **Downstream authors reason *from* the name, not from the address.** A bad label silently
   manufactures conclusions.
2. **The conclusions that survive, survive by coincidence.** A dedicated server is both "in MP" *and*
   "the host", so the two labels agree on our box and disagree everywhere else. That is why this
   persisted so long: everything looked fine *in the only configuration we test*.
3. **Never grep for the label — grep for the address.** `IsMultiplayer` is the *correct* shipped name
   for `0x0097FA89`, so a string search both misses real bugs and flags correct code. Two affected docs
   carried the mislabel in prose with no label string at all.
4. **When a gate's stated purpose does not make engineering sense, suspect the label before you suspect
   the original developers.**
5. **The rot spreads past the flag.** In `server-side-computation-model.md` the flag mislabel made a
   *field* mislabel plausible (`ship+0x2E4` read as "aiController" when it is **NetPlayerID**) —
   because "host excludes ships with X≠0" reads naturally as "host excludes AI ships" once you think
   the flag says "host". Wherever a doc reasons *flag → therefore this field means F*, the field
   identity is downstream of the flag and must be re-derived too.

Full method and work-list: [flag-label-cascade-sweep.md](flag-label-cascade-sweep.md).

## Architecture Insights
- The game's event system is the backbone: TGNetwork generates events -> EventManager dispatches -> handlers process. Without proper event generation, nothing works.
- Setting flags and pointers manually is not sufficient. The internal state machines have initialization sequences that set up callbacks, queues, and plumbing that raw memory writes don't replicate.
- The normal game flow uses Python scripts to drive the UI, which triggers C++ functions in the right sequence. Our C-level bootstrap skips some of these steps.

## Network Protocol Discoveries
- **StateUpdate flags are direction-dependent — and here is *why***: `FUN_005b17f0` sets `0x80` (WPN)
  when `DAT_0097fa8a` (**IsHost**) is *clear* — i.e. it is serializing on a **client** — and `0x20`
  (SUB) otherwise. They are the two arms of one host/client branch, which is exactly why C->S is always
  `0x80` and S->C is always `0x20`.
  *(This bullet previously reported a "mystery" in which `IsMultiplayer` seemed to hold different values
  on client and host. There was no mystery — the flag was mislabeled. It is the host bit.)*
  See [docs/message-trace-vs-packet-trace.md](../protocol/message-trace-vs-packet-trace.md).
- **Empty StateUpdates caused disconnect (FIXED)**: Server was sending flags=0x00 because
  ship+0x284 was NULL. Fixed by DeferredInitObject (loads NIF model → creates subsystems).
  Combined with InitNetwork timing fix, client now stays connected with working damage.
  See [docs/empty-stateupdate-root-cause.md](../analysis/empty-stateupdate-root-cause.md).
- **message_trace.log captures RECEIVE path only**: It hooks the TGMessage factory at
  deserialization. Every C->S opcode in packet_trace matches message_trace exactly.
  All S->C messages are absent from message_trace.
- **Fragmented reliable messages**: Large packets (>MTU) use type 0x32 (TGMessage base class)
  with flags_len bit 15 (reliable) + bit 13 (fragmented). Fragment 0 carries a total_frags
  byte and the game opcode; subsequent fragments carry continuation data only.
  Type 0x32 uses 13-bit length (max 8191), while type 0x00 (TGDataMessage) uses 14-bit
  length (max 16383) but has NO fragment support.
- **ObjNotFound (0x1D) for 0x3FFFFFFF is normal**: Stock server does this too. It's a
  query for the "all objects" sentinel, not an error.
- **Double FUN_006a1e70 call**: The engine internally handles opcode 0x2A (NewPlayerInGame).
  Our GameLoopTimerProc also calls it, producing a duplicate. The engine handles it gracefully
  but it's unnecessary work.
