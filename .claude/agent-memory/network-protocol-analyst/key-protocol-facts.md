---
name: key-protocol-facts
description: Verified BC wire-protocol facts that had no topic file — transport framing, stream vtable map, TGEvent serialization pattern, opcode 0x35/0x37, StateUpdate flag split, handshake bundling, keepalive/disconnect formats
metadata:
  type: project
---

# Key Protocol Facts (verified)

Consolidated 2026-07-14 out of MEMORY.md (index was over the 200-line load limit).

## Encryption
Custom stream cipher, fixed key `AlbyRules!` (10 bytes @ 0x0095ABB4). **Byte 0 is NOT
encrypted** — it is the direction flag (0x01=server, 0x02=client, 0xFF=init).
Full detail: [[encryption-analysis]], [[cipher-implementation]].

## TGNetwork transport framing (CORRECTED 2026-02-17)
- Datagram: `[direction:1][msg_count:1][messages...]`
- Data message: `[type:1][flags_len:2 LE][seq:2 LE][payload]`
  - flags_len bit15=reliable, bit14=priority, bit13=fragment, bit8=more_frags, bits13-0=totalLen
  - **NOT** a separate u8 totalLen + u8 flags (older docs incl. tgnetwork-message-types.md are wrong)
- ACK (type 0x01) uses a DIFFERENT layout: `[0x01][seq:2 LE][flags:1]` (4-5 bytes)
- ACK flags bit1 = is_below_0x32 (see [[below32-ack-mechanism]])
- Max observed msgCount = 110 (datagram len 491; datagrams are NOT padded to 512)
Full detail: [[transport-header-format]].

## Handshake / join
- Stock ALWAYS bundles `[ACK][0x28 ChecksumComplete][0x00 Settings][0x01 GameInit]` into ONE
  UDP datagram (3/3 joins in the Valentine trace). 0x28 has no payload.
- Settings (0x00) bits: `DAT_008E5F59` = collision-damage toggle, `DAT_0097FAA2` = friendly-fire
  toggle (both WriteBit).
- 0x35 GameState (post-NewPlayerInGame): `[maxPlayers][totalSlots][FF][FF]`. Stock sends
  totalSlots=0x09; the proxy sent 0x01 (bug).
- 0x37 = player-roster update, sent on 2nd+ player join.
- Stock post-join order: `0x2A -> 0x35 -> 0x17 -> idle -> ObjCreateTeam`
- Stock post-spawn order: `ObjCreateTeam -> ObjNotFound -> SUB cycling (~100ms)`
Full detail: [[post-join-opcodes]], [[valentines-wire-gaps]].

## Keepalive / disconnect
- Keepalive full form (22+ B, handshake only): type=0x00, reliable+ordered, slot + IP:4 +
  name UTF-16LE + null. Steady-state form: a single 0x00 byte.
- Graceful disconnect (transport type 0x05): first payload byte always 0x0A + 8 bytes data.
  Server ACKs seq=2 and retransmits 7x at ~0.67s. TGBootMessage (type 0x04) never seen on wire.

## StateUpdate flag split (30K+ packets)
C->S is always 0x80 (WPN) and never 0x20; S->C is always 0x20 (SUB) and never 0x80.
Mutually exclusive by direction in MP (matches the FUN_006A2650 gate).
See also [[ordering-trace-verification-20260529]], [[poweredsubsystem-writestate-semantics]].

## TGEvent serialization pattern
- Base Write (FUN_006D6130, vtable+0x34): `[typeClassId:i32][eventCode:i32][srcObjId:i32v][tgtObjId:i32v]`
- Base Read (FUN_006D61C0, vtable+0x38): reads 3 fields; typeClassId is read separately by the
  factory FUN_006D6200, which then creates the event (FUN_006F13E0) and calls `event->Read`.
- Sender FUN_006A17C0 writes `[opcode][event->Write(stream)]`, reliable to all peers.
- Subclasses override +0x34/+0x38 and append their fields after calling the parent.

## TGBufferStream vtable map (PTR_LAB_00895C58)
| Slot | Method | Slot | Method |
|---|---|---|---|
| +0x50 | ReadByte | +0x54 | WriteByte |
| +0x58 | ReadShort | +0x5C | WriteShort |
| +0x60 | ReadInt32 | +0x64 | WriteInt32 (variant) |
| +0x68 | ReadInt32 | +0x6C | WriteInt32 (FUN_006CF870) |
| +0x70 | ReadFloat | +0x74 | WriteFloat |
| +0x80 | ReadInt32v | +0x84 | WriteInt32v (thunk to +0x6C) |
| +0x9C | ReadCompressedVec4Byte | +0x98 | WriteCompressedVec4Byte (4B: 3 dir + 1 mag) |
| +0xBC | DecompressVec4Byte | +0xA0 | CompressVec3ToDirBytes (normalize + 3 signed bytes) |
| | | +0xA8 | CompressVec3 (3 dir + CF16 magnitude = 5B) |
| | | +0xAC | CompressVec4Byte (calls +0xA0, adds magnitude byte) |
(Note +0x48 = ReadBit, +0x4C = WriteBit; +0xD8 = GetPos, used as a no-op end-of-block trailer.)

## Python-side handler gaps (proxy server)
- `DamageEventHandler` (ET_WEAPON_HIT) not registered => damage scoring always zero.
- `DeletePlayerHandler` / `ProcessNameChangeHandler` not registered => cosmetic only.
- Stock disconnect is handled engine-side (0x17/0x18 emitted automatically); the Python
  DeletePlayerHandler only rebuilds the UI list — scores are preserved for reconnect.
