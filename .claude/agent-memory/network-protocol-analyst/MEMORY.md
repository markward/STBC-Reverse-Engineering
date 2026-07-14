# Network Protocol Analyst - Memory

Index only. One line per topic file; detail lives in the linked file.

## Wire format / transport
- [Key protocol facts](key-protocol-facts.md) — transport framing, stream vtable map, TGEvent serialization, 0x35/0x37, flag split, handshake bundling, keepalive/disconnect.
- [Transport header format](transport-header-format.md) — 16-bit LE flags_len field (older tgnetwork-message-types.md is WRONG).
- [TGNetwork message types](tgnetwork-message-types.md) — SUPERSEDED header format; keep only for the type enum.
- [Encryption analysis](encryption-analysis.md) + [cipher implementation](cipher-implementation.md) — AlbyRules! stream cipher; byte 0 unencrypted.
- [below32 ACK mechanism](below32-ack-mechanism.md) — ACK flags bit1 = is_below_0x32; OpenBC retxQ never drains without it.
- [Subsystem IDs](subsystem-ids.md) — subsystem type-ID table.
- [ObjCreateTeam format](objcreate-team-format.md) — 0x03 serialization layout.

## StateUpdate (0x1C)
- [PoweredSubsystem WriteState semantics](poweredsubsystem-writestate-semantics.md) — has_power flag = "RECIPIENT owns this ship" (not sender's own); own=2B / other=3B; +0x94=efficiency, +0x98=conditionRatio; ReadState never refreshes +0x34.
- [Ordering trace verification (2026-05-29)](ordering-trace-verification-20260529.md) — OpenBC #186 root cause: FLAT top-level list, start_idx = top-level index, has_power = per-subsystem bit-byte (0x20/0x21), SUB window is BYTE-budgeted (~10B, overshoots to 17B), C->S=WPN only / S->C=SUB only. CAVEAT: decoder subsystem NAMES are a guess; start_idx + byte runs are real.

## Relay / authority
- [Target replication via 0x0D](target-replication-0x0d.md) — target IS replicated client->host (opcode 0x0D, wire event 0x8000E1 vs local 0x800058); refutes targeting-system.md "never replicated".
- [Stock dedi relay audit (2026-02-24)](relay-audit-20260224.md) — full per-opcode C->S/S->C relay matrix; CLIENT PROXY DIRECTION BUG (sendto/recvfrom labels inverted on the client); 0x0D/0x13/0x15/0x2A absorbed, not relayed; 0x1D/0x1F are S->C only; 0x14/0x29 never on wire (stock).
- [Trace mining verification (2026-05-29)](trace-mining-verification-20260529.md) — answers 7 OpenBC OQs; repair-event forms; max msgCount=110; StateUpdate ~10.4Hz/ship/peer; chat echoes to sender. Still-needed captures: TEAM_DM (0x3F-41), mid-battle late-joiner, isolated cloak, idle-ship force-resend.
- [Valentine's wire gaps (2026-02-23)](valentines-wire-gaps.md) — TorpedoFire (0x19) arc data still undecoded (needs FUN_0057CB10); PythonEvent2 (0x0D) is client-originated and never relayed (3x verified).
- [Timing constraints](timing-constraints.md) — ~45s peer timeout, ~12s keepalive, 1.0s retransmit, 9.5s explosion; 0x28+0x00+0x01 MUST be one datagram; collision cooldown (DAT_0089054C) still unextracted.

## Collision / damage
- [CollisionEffect analysis](collision-effect-analysis.md) — 0x15 full decode (TGEvent factory 0x8124, event 0x800050, CompressedVec4Byte contacts + force float).
- [Collision damage trace comparison](collision-damage-trace-comparison.md) — stock sends 14 PythonEvents (0x06) post-collision that actually kill the ship; OpenBC sends none. Also: subsystem list ORDER differs -> HUD flicker.

## Bugs / sessions
- [Ship_Deserialize crash](ship-deserialize-crash-analysis.md) — reproducible NULL deref at 0x005A1FE9; ObjCreateTeam missing the 4-byte factory_class_id prefix.
- [Gap analysis (2026-02-15)](gap-analysis-20260215.md) — 5 proxy-vs-stock gaps; DamageEventHandler missing (damage scoring always zero).
- [Post-join opcodes](post-join-opcodes.md) — 0x2A/0x35/0x17/ObjCreateTeam sequence.
- [OpenBC test 2026-02-25](openbc-test-20260225.md), [session comparison 2026-02-10](session-comparison-20260210.md), [packet analysis 2026-02-09](packet-analysis-2026-02-09.md) — historical session captures.
