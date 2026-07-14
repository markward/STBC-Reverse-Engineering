---
title: ADD_TO_REPAIR_LIST Event Object ID Analysis
type: reference
audience: RE engineers, OpenBC implementers
validated: 2026-07-14
methodology: FUNCTION_DOC_WORKFLOW_V5
binary_fingerprint: stbc.exe (base 0x400000, 32-bit Windows)
status: verified
supersedes: []
revision_note: >
  2026-07-14 re-audit against reference/decompiled + raw PE disassembly. The 2026-05-28 pass
  self-described as "ROCK SOLID on every wire-format claim"; it was not. One whole wire format
  (SUBSYSTEM_HIT, 21 bytes) was fabricated for an event that is never networked, the network
  group string was wrong, the two send-gate globals were mislabeled, the SetCondition gate was
  misread, and the handler-registration table pointed at a registry that contains no event types.
  The ADD_TO_REPAIR_LIST 17-byte wire format and the object-ID answer both survive.
evidence:
  - claim: "TGObject::ctor — vtable PTR_FUN_00896278; +0x04 = network object ID, seeded from the global high-water counter DAT_0095b078, then registered in the global ID->object map"
    address: 0x006f0a70
    confidence: high
  - claim: "DAT_0095b078 is single-writer (4 xrefs, all inside TGObject::ctor) but is NOT the origin of a subsystem's live multiplayer ID — ShipSubsystem::ctor immediately re-keys the object from the per-player network-ID allocator at DAT_0097fa8c. RETRACTS the 2026-05-28 conclusion."
    address: 0x0056b970
    confidence: high
    note: "allocator advance fn FUN_00445f70; block = playerSlot*0x40000 + 0x3FFFFFFF"
  - claim: "DAT_0095b07d = TGObject::ms_bIncrementID — script-settable static (default 1), cleared around ObjCreate deserialization so peer-owned IDs do not drag the local counter forward"
    address: 0x005c1540
    confidence: high
    note: "named by swig_TGObject_SetIncrementID / _IsIncrementID; cleared+restored in Handler_ObjCreate at 0x0069f620"
  - claim: "TGObject::GetTGObjectPtr — global hash lookup, object ID -> TGObject*, NULL on miss; table DAT_0099a67c, 0x7F7 (2039) buckets, lazy-init"
    address: 0x006f0ee0
    confidence: high
    note: "real name from swig_TGObject_GetTGObjectPtr @0x005c15c0; register=FUN_006f0f30, unregister=FUN_006f0fc0, re-key=FUN_006f16a0"
  - claim: "Constructor chain intermediates are TGAttrObject (0x006f31a0), TGTemplatedAttrObject (0x006f2590), TGEventHandlerObject (0x006d8f90) — NOT TGSourceObject/TGDestObject/TGHandler. SWIG-attested ancestor chain."
    address: null
    confidence: high
    note: "320 SWIG binding comments give ancestors: TGEventHandlerObject -> TGTemplatedAttrObject -> TGAttrObject -> TGObject"
  - claim: "ShipSubsystem::SetParentShip (vtable+0x58) writes ship ptr to subsystem+0x40; virtual, overridden by PoweredSubsystem (0x00562390) and RepairSubsystem (0x00565220)"
    address: 0x0056bc50
    confidence: high
    note: "named by swig_ShipSubsystem_SetParentShip/GetParentShip"
  - claim: "RepairSubsystem::SetParentShip override — the real binding site for the four per-instance, ship-filtered repair event handlers (SUBSYSTEM_HIT, REPAIR_COMPLETED, SUBSYSTEM_REBUILT, REPAIR_CANNOT_BE_COMPLETED). Has NO Ghidra function object; recovered by raw disassembly."
    address: 0x00565220
    confidence: high
  - claim: "TGEvent — size 0x28; vtable PTR_FUN_00895ff4; +0x14 = -1.0f; +0x1A is a 16-bit REFCOUNT (not padding); +0x24 is the event-manager queue next-ptr (not padding)"
    address: 0x006d5c00
    confidence: high
  - claim: "DAT_009983a4 = event registry keyed by event ID (used to relink +0x24 on load). DAT_009983a8 = object -> referencing-events back-index. NEITHER is a refcount table. RETRACTS the 2026-05-28 'refcount via DAT_009983a8' claim."
    address: null
    confidence: high
  - claim: "DAT_0095adfc = INVALID_DESTINATION — a SWIG-exposed global sentinel OBJECT POINTER (image value -1), not a magic scalar. SetDest skips back-index registration for it; the -1 wire emission lives in WriteToStream, not SetDest."
    address: 0x0065b3d0
    confidence: high
  - claim: "TGEvent::WriteToStream — exactly 4 fields, in order: factoryType (vtable+0x04), eventType (+0x10), sourceID, destID. Plain ints via stream slot +0x64; object refs via stream slot +0x84. On the concrete stream used for network egress both are raw LE int32 — no bit packing."
    address: 0x006d6130
    confidence: high
  - claim: "ShipSubsystem::SetCondition — posts SUBSYSTEM_HIT (0x0080006B) when condition < max AND the owner ship is NOT dying. ship+0x14C = DamageableObject::LifeTime; DAT_008e5c18 = FLT_MAX (0x7F7FFFFF) = the 'lives forever' sentinel. RETRACTS the 2026-05-28 'timeSinceSpawn >= DAMAGE_REPORT_THRESHOLD' reading. No host/MP gate — fires in single-player too."
    address: 0x0056c470
    confidence: high
    note: "swig_DamageableObject_IsDying @0x00609080 is literally lifeTime < DAT_008e5c18"
  - claim: "SUBSYSTEM_HIT (0x0080006B) IS NOT NETWORKED. It is bound to exactly two handlers: RepairSubsystem::HandleHitEvent (per-instance, ship-filtered) and DamageDisplay::HandleSubsystemEvent (client HUD). It is NOT among HostEventHandler's three registered event types. RETRACTS the 2026-05-28 '21-byte SUBSYSTEM_HIT wire format' in full."
    address: null
    confidence: high
  - claim: "HostEventHandler is registered for exactly THREE event types, all in the MultiplayerGame ctor under an IsHost gate: 0x008000DF, 0x00800074, 0x00800075"
    address: 0x0069e590
    confidence: high
    note: "three FUN_006db380 bindings at 0x0069e7e8 / 0x0069e80d / 0x0069e82c"
  - claim: "HostEventHandler — serializes as opcode 0x06; sends to the 'NoMe' group. DAT_008e5528 is the string \"NoMe\", NOT \"Forward\" (\"Forward\" is at 0x008d94a0 and belongs to the relay handlers). RETRACTS the 2026-05-28 'Forward group' claim."
    address: 0x006a1150
    confidence: high
  - claim: "AddToRepairList send gate is: AddToList_returned_nonzero AND DAT_0097fa89 (GameLive) AND DAT_0097fa8a (IsHost). The 2026-05-28 labels 'IsHost'/'IsMultiplayer' were both wrong; behavior (host-only, live-game-only) is unchanged."
    address: 0x00565900
    confidence: high
  - claim: "ADD_TO_REPAIR_LIST wire format: 17 bytes — [byte 0x06][int32 0x0101][int32 0x008000DF][int32 damaged_sub_id][int32 repair_sub_id]"
    address: null
    confidence: high
  - claim: "FUN_006da130 and FUN_006da160 produce byte-identical entries in the name->fnptr registry; there is no runtime difference. REFUTES the 2026-05-28 'Clar-4' speculation about a different handler-type ADT."
    address: 0x006da3d0
    confidence: high
companions:
  - docs/gameplay/repair-system.md
  - docs/gameplay/damage-system.md
  - docs/protocol/tgobjptrevent-class.md
  - docs/protocol/pythonevent-wire-format.md
---

> [docs](../README.md) / [gameplay](README.md) / repair-event-object-ids.md

# ADD_TO_REPAIR_LIST Event Object ID Analysis

> [!WARNING]
> **This doc was materially wrong between 2026-05-28 and 2026-07-14.** The prior version carried a
> self-congratulatory "ROCK SOLID on every wire-format claim" banner while publishing a byte-exact
> wire format for **SUBSYSTEM_HIT — an event that never goes on the wire at all**. If you built
> against that section, delete it. The retractions are listed in
> [§9 What changed](#9-what-changed-2026-07-14).
>
> Two of the three functions this doc depends on most (`0x00565220`, `0x005658d0`) have **no Ghidra
> function object** and are absent from `reference/decompiled/`. They were recovered by raw PE
> disassembly. An MCP miss on either is not evidence they don't exist — see the `.rdata` vtable
> blind spot in CLAUDE.md.

## 1. Summary

The **ADD_TO_REPAIR_LIST** event (`0x008000DF`), sent as a PythonEvent (opcode `0x06`), carries
**subsystem-level object IDs** in both its source and dest fields — not ship IDs, and not
subsystem indices. Every subsystem is a `TGObject` and owns a globally unique network object ID
at instance `+0x04`.

That headline answer is unchanged and correct. What changed is **where the ID comes from** (§2.2)
and **which events in this chain actually reach the network** (§6).

## 2. Object identity

### 2.1 The TGObject constructor chain

A `RepairSubsystem` is built through seven constructors. The chain is byte-confirmed via the vtable
trail `0x00896278 → 0x008962F4 → 0x008962A8 → 0x00896044 → 0x00892FC4 → 0x00892D98 → 0x00892E24`.

| Ctor | vtable | Adds | Class |
|---|---|---|---|
| `0x006f0a70` | `0x00896278` | `+0x04` object ID | **TGObject** |
| `0x006f31a0` | `0x008962f4` | `+0x08` | **TGAttrObject** |
| `0x006f2590` | `0x008962a8` | `+0x0C` | **TGTemplatedAttrObject** |
| `0x006d8f90` | `0x00896044` | `+0x10` | **TGEventHandlerObject** |
| `0x0056b970` | `0x00892fc4` | ~25 fields incl. `+0x40` parent ship | **ShipSubsystem** (size 0x88) |
| `0x00562240` | `0x00892d98` | `+0x88`..`+0xA0` | **PoweredSubsystem** (size 0xA8) |
| `0x00565090` | `0x00892e24` | `+0xA8`..`+0xBC` | **RepairSubsystem** (size 0xC0) |

> **Correction.** The three intermediate classes were previously called *TGSourceObject*,
> *TGDestObject*, and *TGHandler*. Those names do not exist in the binary. The SWIG export states
> the ancestor chain for all 320 exported ShipSubsystem methods as
> `TGEventHandlerObject → TGTemplatedAttrObject → TGAttrObject → TGObject`, and the corresponding
> `swig_TGAttrObject_*` / `swig_TGTemplatedAttrObject_*` / `swig_TGEventHandlerObject_*` wrappers all
> exist. The old names were invented to match the `+0x08` "source" / `+0x0C` "dest" fields of
> `TGEvent`, which is a coincidence of layout, not a class relationship.

The `ShipSubsystem` constructor does considerably more than zero `+0x40`: it sets three hardpoint
indices to `0xFFFF`, initializes condition/max/ratio to `1.0f`, seeds a randomized per-instance
update phase, and wires five attribute watchers. Treat "`+0x40` zeroed" as shorthand, not a
complete description.

### 2.2 Where a subsystem's network ID actually comes from ⚠️ **CORRECTED**

The base `TGObject` constructor seeds `+0x04` from the global counter `DAT_0095b078` and registers
the object in the global ID→object map. That global is genuinely single-writer — a whole-corpus
xref sweep returns exactly four references, all inside the constructor itself. The 2026-05-28 pass
was right about that, and then drew the wrong conclusion from it.

**In a live multiplayer game the seeded ID is immediately thrown away.** The `ShipSubsystem`
constructor ends with a branch that, when the game is live (`DAT_0097fa89`), the caller requested
auto-assignment, and the local-only-object suppressor `DAT_0097faa1` is clear, **re-keys the object**
through `TGObject::SetObjID` (`0x006f16a0`) using the **per-player network-ID allocator** at
`DAT_0097fa8c`. The allocator (`0x00445f70`) hands out IDs from a block reserved for the local
player slot:

```
block_base = playerSlot * 0x40000 + 0x3FFFFFFF
block_end  = block_base + 0x3FFFF
```

and skips any ID already present in the hash table. The same branch exists in the base game-object
constructor (`0x005a0040`), which is why ship IDs land in the same numeric range.

Consequences for OpenBC:

- **Live subsystem IDs are ≥ `0x3FFFFFFF` and partitioned by player slot** — not small sequential
  integers. This is the mechanism that stops two peers from minting colliding IDs.
- `DAT_0095b078` still matters for single-player and for objects created before the game goes live,
  and it remains the fallback seed. It is a **high-water mark**, not a plain sequence: supplying an
  explicit ID drags the counter up only if that ID is at or above the current value.
- `DAT_0095b07d` — printed but never explained in the old version — is `TGObject::ms_bIncrementID`,
  a script-settable static (default on). The ObjCreate handler (`0x0069f620`) **clears it around
  deserialization and restores it afterward**, precisely so that inbound peer-owned IDs don't
  advance the local counter. That is the flag's entire purpose.

There is still **no fixed offset formula** from a ship's ID to its subsystems' IDs. The only way to
resolve a subsystem ID on the receiving end is the global hash lookup.

### 2.3 The global ID → object map

| Address | Symbol | Notes |
|---|---|---|
| `0x0099a67c` | `g_ObjectHashTable` | Lazy-init, **0x7F7 = 2039 buckets**, chained; nodes are 12 bytes: key `+0x00`, object* `+0x04`, next `+0x08` |
| `0x006f0ee0` | **`TGObject::GetTGObjectPtr`** | ID → object*, NULL on miss. ~250 call sites — *the* global resolver. Named by `swig_TGObject_GetTGObjectPtr` |
| `0x006f0f30` | register | Called by the ctor |
| `0x006f0fc0` | unregister | Destructor path |
| `0x006f16a0` | **`TGObject::SetObjID`** | Unregister → overwrite `+0x04` → re-register. The re-keying primitive used by §2.2 |

### 2.4 Parent ship binding ⚠️ **CORRECTED**

`Ship_SetupProperties` (`0x005b3fb0`) creates every subsystem with an explicit ID of `0`
(auto-assign), sets its property object, links it into the ship's subsystem list, and then calls
**vtable slot `+0x58`** with the ship.

Slot `+0x58` is **`ShipSubsystem::SetParentShip`** (not "SetOwnerShip" — the name comes from
`swig_ShipSubsystem_SetParentShip` / `GetParentShip`, which also independently confirm `+0x40` as
the parent-ship field). The base implementation at `0x0056bc50` stores the ship at `+0x40` and
rebinds the attribute watchers.

**It is virtual and it is overridden**, which the old version missed entirely:

- `PoweredSubsystem` override: `0x00562390`
- `RepairSubsystem` override: `0x00565220` — **this is where the repair event handlers are bound**
  (§5). It tail-chains down to the base, then registers four per-instance handlers.

So a repair subsystem's event wiring happens at *parent-ship binding time*, not at construction
time. That is load-bearing and is the reason the old handler table (§5) was looking in the wrong
place.

## 3. TGEvent layout

### 3.1 TGEvent (factory `0x101`, size 0x28, ctor `0x006d5c00`)

| Offset | Field | Notes |
|---|---|---|
| `+0x00` | vtable | `0x00895ff4` |
| `+0x04` | objectID | The event is itself a TGObject |
| `+0x08` | source | `TGObject*` |
| `+0x0C` | dest | `TGObject*` |
| `+0x10` | eventType | e.g. `0x008000DF` |
| `+0x14` | timestamp | float, initialized to `-1.0f` |
| `+0x18` | short | Live field — persisted by the Save/Load pair. Purpose unidentified |
| `+0x1A` | **refcount (uint16)** ⚠️ | **Not padding.** The event-manager enqueue increments it; the dispatch loop increments it again; `0x006d6300` is `Release()` — decrement, and on ≤ 0 invoke the scalar-deleting destructor. This is the entire event lifetime model |
| `+0x1C`, `+0x20` | — | Zeroed by the ctor; no reader or writer anywhere. Treat as reserved |
| `+0x24` | **next (TGEvent\*)** ⚠️ | **Not padding.** The event manager threads its pending queue through this field |

The old field table listed `+0x1A`, `+0x1C`, `+0x20`, and `+0x24` as "0", which hid both the
refcount and the queue link.

### 3.2 TGObjPtrEvent (factory `0x10C`, size 0x2C, ctor `0x00403290`)

Inherits `TGEvent` and adds a **dword** at `+0x28` holding a `TGObject` **network ID** (not a raw
pointer, despite the class name).

Do not confuse it with **TGCharEvent** (factory `0x105`, ctor `0x00574c20`), which adds a **single
byte** at `+0x28` and serializes it through the stream's 1-byte writer. There is **no class named
`TGSubsystemEvent`** — that string appears zero times in the binary, against 16 occurrences of
`TGObjPtrEvent`. Factory `0x101` is plain `TGEvent`.

All three identities are confirmed by the TG class-name oracle (vtable slot 9 returns the literal
class-name string) and by the factory-type accessor at vtable slot 1.

### 3.3 The two event hash tables ⚠️ **CORRECTED**

The old version said both setters "manage reference counting via the object tracking hash table at
`DAT_009983a8`". **Neither table does refcounting** (that is `+0x1A`, §3.1). They are two different
indexes:

| Global | Buckets | What it is |
|---|---|---|
| `0x009983a4` | 37 | **Event registry keyed by event ID.** Inserted by the ctor, removed by the dtor. Its only consumer is the `+0x24` queue-link fixup on the persistent load path |
| `0x009983a8` | 251 | **Object → referencing-events back-index.** Maintained by `SetSource`/`SetDest`. Used to find and fix up every event that points at an object when that object dies |

### 3.4 SetSource / SetDest and the INVALID_DESTINATION sentinel ⚠️ **CORRECTED**

- `0x006d6270` — `TGEvent::SetSource`, writes `+0x08`.
- `0x006d62b0` — `TGEvent::SetDest`, writes `+0x0C`.

Both maintain the back-index of §3.3. Their guards differ, and the old version got this backwards:

- **SetDest** skips back-index registration when the value is `NULL`, when it equals the current
  source (avoiding a double registration), or when it equals the sentinel.
- **SetSource** has **no sentinel check**. Its only guard is `source != dest`.

`DAT_0095adfc` is **not a magic scalar** — it is a global **sentinel object pointer** named
**`INVALID_DESTINATION`**, exposed to Python (getter `0x0065b410`, setter `0x0065b3d0`) and holding
`0xFFFFFFFF` in the image. The code compares a pointer field against a pointer global.

Critically, **the `-1` wire emission does not live in SetDest** — it lives in `WriteToStream`
(§4.1), and independently in the persistent `Save` path. SetDest only skips the back-index.

## 4. Wire serialization

### 4.1 TGEvent::WriteToStream (`0x006d6130`)

Emits exactly **four** fields, in this order:

| # | Field | Source | Stream slot |
|---|---|---|---|
| 1 | factoryType | `vtable[+0x04]()` — `0x101` / `0x105` / `0x10C` | `+0x64` (plain int) |
| 2 | eventType | `+0x10` | `+0x64` (plain int) |
| 3 | source_obj_id | `NULL → 0`, else the source's `+0x04` | `+0x84` (object ref) |
| 4 | dest_obj_id | `NULL → 0`; `INVALID_DESTINATION → 0xFFFFFFFF`; else the dest's `+0x04` | `+0x84` (object ref) |

The plain-int writer and the object-ref writer are **different vtable slots**, so a stream subclass
could encode object references differently. On the concrete stream class used for network egress
(ctor `0x006cefe0`), both are plain little-endian 4-byte stores — **no bit packing, no CF16, no
varint**. The old doc's "four raw int32s" was right, but by accident rather than by construction;
OpenBC should keep the abstraction boundary.

**Neither the event's own ID (`+0x04`) nor its timestamp (`+0x14`) is serialized on the network
path.** They *are* serialized by the persistent Save/Load pair, along with `+0x18`, `+0x1A`, and the
`+0x24` link. The same class has two serializers of different lengths; only the short one is on the
wire.

> **Shipped defect worth knowing.** `WriteToStream` dereferences the source and dest pointers
> without checking that the objects are still alive. The persistent `Save` path *does* verify that a
> lookup by ID returns the same object and writes `0` otherwise. The network path has no such guard,
> so a stale source/dest is a use-after-free on the egress path.

### 4.2 TGObjPtrEvent::WriteToStream (`0x006d6dc0`)

Calls the base, then appends the dword at `+0x28` — **through the object-ref slot `+0x84`**, not the
plain-int slot. Semantically the engine treats `+0x28` as an object reference.

The matching `ReadFromStream` (`0x006d6df0`) reads it back as a raw dword and stores it straight
into `+0x28`. **It does not resolve the ID through the hash table** — that is the consumer's job
(§5.2 does it explicitly). The same is true of the base `ReadFromStream`: it writes raw IDs into the
*pointer* fields `+0x08`/`+0x0C` without going through the setters, so a freshly deserialized event
holds IDs, not pointers, and has registered nothing in the back-index. ID→pointer conversion is a
separate `LinkObject` step used only on the persistent load path.

Both of these functions are **vtable-only bodies absent from the Ghidra corpus**. The addresses are
correct; the old doc's evidence base for them was not.

## 5. The repair event chain

### 5.1 Damage posts SUBSYSTEM_HIT — `ShipSubsystem::SetCondition` (`0x0056c470`)

On every condition write the subsystem:

1. Stores the new condition at `+0x30` and clamps it down to max.
2. Stores `condition / maxCondition` at `+0x34` — a **ratio in [0,1]**, not a 0–100 percentage.
3. Notifies an embedded **threshold-crossing watcher** at `+0x4C`, which walks a sorted threshold
   list and fires callbacks when the value crosses a node in either direction. This is a second,
   entirely separate damage-notification channel that the old doc never mentioned.
4. If the subsystem is damaged **and the owner ship is not dying**, allocates a `TGObjPtrEvent`
   (0x2C bytes, factory `0x10C`) with source = `NULL`, dest = the owner ship, eventType =
   `0x0080006B` (SUBSYSTEM_HIT), and `+0x28` = **the subsystem's own network ID**, then posts it.

> **The gate is corrected.** The old reading — `ship->timeSinceSpawn >= DAMAGE_REPORT_THRESHOLD` —
> was a guess and it is wrong. `ship+0x14C` is **`DamageableObject::LifeTime`** (named by
> `swig_DamageableObject_SetLifeTime` / `GetLifeTime`), and `DAT_008e5c18` reads out of the PE as
> `0x7F7FFFFF` = **FLT_MAX**, the "lives forever" sentinel. `swig_DamageableObject_IsDying`
> (`0x00609080`) is literally `lifeTime < FLT_MAX`. So the real condition is: **post only if the
> owner ship is not already dying** (or has no owner ship). Giving a ship a finite LifeTime is what
> marks it as dying; `ship+0x150` is the companion `IsDead` byte.

**There is no host or multiplayer gate here.** SetCondition posts SUBSYSTEM_HIT identically in
single-player.

### 5.2 RepairSubsystem::HandleHitEvent (`0x005658d0`)

Body `0x005658d0`–`0x005658fc`. Not in `reference/decompiled/` and not a function in the Ghidra DB;
recovered by raw disassembly.

It reads the damaged subsystem's ID out of the event's `+0x28`, resolves it through
`TGObject::GetTGObjectPtr`, and — **guarded by a NULL check on the lookup result** — calls
`AddSubsystemToRepairList`. It then unconditionally forwards the event to the base handler
(`0x006d90e0`).

**There is no same-ship ownership check in the handler.** The isolation comes from *registration*
instead: the SUBSYSTEM_HIT binding installed in `RepairSubsystem::SetParentShip` (§2.4) passes the
**owning ship as the dispatcher's object filter**, and `SetCondition` posts the event with
dest = owner ship. So a repair subsystem cannot see another ship's SUBSYSTEM_HIT through the normal
path. A forged event with the right dest but a foreign `+0x28` would be enqueued without complaint —
**relevant to OpenBC server-side validation**, though see §6: this event is not networked, so the
forgery would have to originate locally.

### 5.3 RepairSubsystem::AddSubsystemToRepairList (`0x00565900`)

Thiscall; `RepairSubsystem` in ECX, damaged subsystem as the first stack arg. The second stack arg
is a dead `1` passed by the caller and never read (`RET 0x8` pops both) — the old doc's "Clar-3" was
correct.

It calls the list-insert helper (`0x00565520`), and if that returns non-zero **and** the two gate
bytes are set, it allocates a plain `TGEvent` (0x28 bytes, factory `0x101` — **not** a
`TGObjPtrEvent`), writes eventType `0x008000DF` directly, sets **dest = the RepairSubsystem** and
**source = the damaged subsystem**, and posts it to the event manager.

> **The gate labels are corrected.** The bytes read are `0x0097fa89` then `0x0097fa8a`. Per the
> project's post-cascade global table these are **GameLive** and **IsHost** — *not* "IsHost" and
> "IsMultiplayer" as the old doc claimed. The true gate is
> **`addedToList && GameLive && IsHost`**. The *behavior* the old doc described (host-only,
> live-multiplayer-only) is unchanged; only the two names were wrong. This is the same flag
> inversion CLAUDE.md warns about.

> **Shipped quirk.** The list-insert helper returns `0` **only** when the subsystem is already in
> the list. It returns `1` in both remaining cases — *including* the case where the subsystem's
> condition is at or below zero, where it does **not** enqueue anything and merely pokes the local
> repair UI. Net effect: **a host broadcasts ADD_TO_REPAIR_LIST for a destroyed subsystem that was
> never actually queued.** The old doc's "on success" framing concealed this.

### 5.4 ADD_TO_REPAIR_LIST wire format — 17 bytes ✅ **(survives)**

```
[byte]  0x06              — PythonEvent opcode
[int32] 0x00000101        — plain TGEvent factory type
[int32] 0x008000DF        — ADD_TO_REPAIR_LIST event type
[int32] damaged_sub_id    — source: the damaged subsystem's network ID
[int32] repair_sub_id     — dest: the RepairSubsystem's network ID
```

1 + 4 + 4 + 4 + 4 = **17 bytes**. Byte-confirmed end to end.

## 6. ⚠️ SUBSYSTEM_HIT is NOT networked — the 21-byte wire format is RETRACTED

The old version published a 21-byte wire format for SUBSYSTEM_HIT. **No such packet exists.**

`HostEventHandler` — the function that turns a posted event into an opcode-`0x06` PythonEvent — is
registered for **exactly three event types**, in three binding calls inside the MultiplayerGame
constructor (`0x0069e590`), all under an `IsHost` gate:

| Event type | Name |
|---|---|
| `0x008000DF` | ADD_TO_REPAIR_LIST |
| `0x00800074` | REPAIR_COMPLETED |
| `0x00800075` | REPAIR_CANNOT_BE_COMPLETED |

`0x0080006B` (SUBSYSTEM_HIT) is **not among them**. Its only two bindings anywhere are
`RepairSubsystem::HandleHitEvent` (§5.2, per-instance and ship-filtered) and
`DamageDisplay::HandleSubsystemEvent` — a client-side HUD element. **SUBSYSTEM_HIT is a purely local
event.** Each machine's own `SetCondition` raises it locally; it is never serialized.

How the error happened is worth recording, because it is a reusable failure mode: `HostEventHandler`'s
*body* is genuinely type-agnostic (it never reads `+0x10`), and the old pass used that to license a
wire format for an event that simply never arrives at the function. **A type-agnostic serializer does
not imply that every event type is serialized** — you must enumerate the registrations. This also
means the doc's own event chain is coherent without any network hop: damage → local SUBSYSTEM_HIT →
local repair enqueue → *then* a networked ADD_TO_REPAIR_LIST if we're the host.

`docs/protocol/pythonevent-wire-format.md` already had all of this right (same three event types,
SUBSYSTEM_HIT marked internal-only). The two docs list each other as companions, so this was an
unreconciled contradiction sitting in the repo for six weeks.

## 7. Handler registration ⚠️ **the old table was the wrong table**

The old version presented `0x00565d40` as the handler-registration site and gave each of its seven
entries an "Event" column. **`0x00565d40` contains no event types at all.** It is a **name →
function-pointer** registry: seven registrations of handler *names* into a flat global array. The
event-type bindings live in two other places.

| Handler | Address | Event type | Bound where | Scope |
|---|---|---|---|---|
| `HandleHitEvent` | `0x005658d0` | `0x0080006B` | **`0x00565220`** (SetParentShip) | Per-instance, filtered on owner ship |
| `HandleRepairCompleted` | `0x00565980` | `0x00800074` | **`0x00565220`** | Per-instance, ship-filtered |
| `HandleSubsystemRebuilt` | `0x00565a10` | `0x00800070` | **`0x00565220`** | Per-instance, ship-filtered |
| `HandleRepairCannotBeCompleted` | `0x00565a80` | `0x00800075` | **`0x00565220`** | Per-instance, ship-filtered |
| `HandleIncreasePriorityEvent` | `0x00565b50` | `0x00800076` | `0x00565dd0` → class table `0x0098beb0` | Class-wide |
| `HandleAddToRepairList` | `0x00565b30` | `0x008000DF` | `0x00565dd0` → class table `0x0098beb0` | Class-wide |
| `HandleSetPlayer` | `0x00565cd0` | `0x0080000E` | `0x00565dd0` → handler map `0x0097f864` | Global / broadcast sentinel |

Four of the seven handler **names** in the old table were also wrong; the strings above were pulled
from the PE. Note that three of the four ship-filtered event types (`0x008000DF`, `0x00800074`,
`0x00800075`) are exactly the three types `HostEventHandler` networks — the repair system is the
*only* consumer of the host event-forwarding path.

Static initialization therefore runs in three phases: names first (from the class-registration
aggregator `0x005ab6a0`), class-wide event bindings second (`0x005ab7c0` → `0x00565dd0`), and the
per-instance ship-scoped bindings deferred until the subsystem is bound to its ship.

> **"Clar-4" is refuted.** The old doc flagged `FUN_006da160` as "likely a different handler-type
> ADT" because `HandleSetPlayer` registered through it while the other six used `FUN_006da130`. Both
> forward to the same routine (`0x006da3d0`), which stores whichever of its two function-pointer
> arguments is non-zero into **the same slot**. The two produce **byte-identical table entries**.
> It is a source-level overload (two function-pointer types) that the compiler collapsed. There is
> no runtime difference and nothing to follow up.

## 8. The egress path — HostEventHandler (`0x006a1150`)

No Ghidra function body exists here either; the steps below are byte-confirmed by raw disassembly.

1. Writes `0x06` (the PythonEvent opcode) as the first byte of a 1024-byte stack frame.
2. Constructs a flat buffer stream over the region **immediately after** that byte, with capacity
   `0x3FF` = 1023. So the payload area is 1023 bytes and the whole wire frame is capped at 1024.
   (The old doc's "1023-byte buffer" was numerically right but didn't say where it starts.)
3. Calls the event's `WriteToStream` through vtable slot `+0x34`.
4. Allocates a 0x40-byte `TGMessage`.
5. Copies opcode + payload into it via **`TGMessage::SetData`** (`0x006b84d0` — named by
   `swig_TGMessage_SetData`), with length = stream size **+ 1** to cover the opcode byte.
6. Sets `msg+0x3A = 1`. This is the **guaranteed/reliable** flag, independently confirmed by
   `swig_TGMessage_SetGuaranteed` / `IsGuaranteed`.
7. Sends via **`TGNetwork::SendTGMessageToGroup`** (`0x006b4de0`) — which binary-searches the network
   group array by name and walks that group's explicit member list. It is *not* a broadcast-to-all
   primitive, so the old "BroadcastTGMessage" name is a misnomer.

> **Group string corrected — this was a hard byte error.** `0x008e5528` is the string **`"NoMe"`**,
> not `"Forward"`. `"Forward"` lives at `0x008d94a0` and belongs to the *relay* handlers
> (`0x0069fda0`, `0x0069f930`), which is almost certainly where the confusion came from. Those relay
> handlers do per-send originator exclusion (they find and erase the sending peer from the group,
> send, then re-add it). **`HostEventHandler` does none of that** — it sends to the whole `"NoMe"`
> group with no member removal. Whatever exclusion it achieves is baked into `"NoMe"` membership.
> The code that populates `"NoMe"` was not located this pass; treat it as an open question.

Two further facts the old version missed:

- **The only internal early-out is a NULL check on the network object** (`0x0097fa78`). There is no
  host gate inside the function — host gating is entirely at registration time (§6). By contrast the
  very next function, `ObjectExplodingHandler` (`0x006a1240`), *does* test the IsHost byte inline
  before running a byte-identical serialize path.
- **`HostEventHandler` is not the only opcode-`0x06` producer.** `ObjectExplodingHandler`
  (`0x006a1240`, event `0x0080004E`) emits a byte-identical `0x06` frame. The claim "all `0x06`
  traffic comes from HostEventHandler" is incomplete.

## 9. What changed (2026-07-14)

| # | Old claim | Status |
|---|---|---|
| 1 | SUBSYSTEM_HIT has a 21-byte wire format | **RETRACTED** — never networked (§6) |
| 2 | HostEventHandler sends to the `"Forward"` group | **RETRACTED** — it is `"NoMe"` (§8) |
| 3 | Send gate = `IsHost && IsMultiplayer` | **CORRECTED** — `GameLive && IsHost` (§5.3) |
| 4 | SetCondition gate = `timeSinceSpawn >= threshold` | **CORRECTED** — owner ship is not dying; the constant is FLT_MAX (§5.1) |
| 5 | Subsystem IDs come from counter `DAT_0095b078` | **CORRECTED** — re-keyed from the per-player allocator in live MP (§2.2) |
| 6 | `0x00565d40` binds 7 handlers to 7 events | **CORRECTED** — it binds *names*; real bindings are in `0x00565220` and `0x00565dd0` (§7) |
| 7 | "Clar-4": `FUN_006da160` is a different handler ADT | **REFUTED** — byte-identical to `FUN_006da130` (§7) |
| 8 | Classes TGSourceObject / TGDestObject / TGHandler | **CORRECTED** — TGAttrObject / TGTemplatedAttrObject / TGEventHandlerObject (§2.1) |
| 9 | `SetOwnerShip` is a leaf setter | **CORRECTED** — it is `SetParentShip`, virtual, and the RepairSubsystem override is the real event-binding site (§2.4) |
| 10 | `DAT_009983a8` is a refcount table | **CORRECTED** — it is an object→events back-index; the refcount is `TGEvent+0x1A` (§3.3) |
| 11 | `DAT_0095adfc` is a magic value; SetDest emits `-1` | **CORRECTED** — it is the `INVALID_DESTINATION` sentinel *object*; the `-1` is emitted by WriteToStream (§3.4) |
| 12 | TGEvent `+0x1A`/`+0x24` are zero padding | **CORRECTED** — refcount and queue next-ptr (§3.1) |
| 13 | ADD_TO_REPAIR_LIST is 17 bytes; both IDs are subsystem IDs | **CONFIRMED** ✅ |

## 10. Key addresses

| Address | Symbol | Description |
|---|---|---|
| `0x006f0a70` | `TGObject::ctor` | Seeds `+0x04` from the global counter, registers in the ID map |
| `0x006f0ee0` | `TGObject::GetTGObjectPtr` | Global ID → object* lookup, NULL on miss |
| `0x006f16a0` | `TGObject::SetObjID` | Re-key: unregister → overwrite `+0x04` → re-register |
| `0x0095b078` | `g_NextObjectID` | High-water-mark ID counter (single-writer; **not** the live MP ID source) |
| `0x0095b07d` | `TGObject::ms_bIncrementID` | Cleared around ObjCreate deserialization |
| `0x0097fa8c` | `g_NextNetworkID` | Per-player network-ID allocator (advance fn `0x00445f70`) |
| `0x0099a67c` | `g_ObjectHashTable` | ID → object map, 2039 buckets |
| `0x006d5c00` | `TGEvent::ctor` | Size 0x28 |
| `0x00403290` | `TGObjPtrEvent::ctor` | Size 0x2C; int32 object ID at `+0x28` |
| `0x006d6270` | `TGEvent::SetSource` | Writes `+0x08`; guard is `source != dest` |
| `0x006d62b0` | `TGEvent::SetDest` | Writes `+0x0C`; skips back-index for `INVALID_DESTINATION` |
| `0x006d6300` | `TGEvent::Release` | Decrements the `+0x1A` refcount; destroys at ≤ 0 |
| `0x006d6130` | `TGEvent::WriteToStream` | 4 fields; no liveness guard on source/dest |
| `0x006d6dc0` | `TGObjPtrEvent::WriteToStream` | Appends `+0x28` via the object-ref slot |
| `0x0056bc50` | `ShipSubsystem::SetParentShip` | Base impl: writes `+0x40` |
| `0x00565220` | `RepairSubsystem::SetParentShip` | Override; binds the 4 ship-filtered repair handlers |
| `0x0056c470` | `ShipSubsystem::SetCondition` | Posts SUBSYSTEM_HIT when damaged and the ship is not dying |
| `0x005658d0` | `RepairSubsystem::HandleHitEvent` | Resolves `+0x28` → subsystem, enqueues for repair |
| `0x00565900` | `RepairSubsystem::AddSubsystemToRepairList` | Posts ADD_TO_REPAIR_LIST (host + live game) |
| `0x00565dd0` | `RepairSubsystem::BindEventHandlers` | Class-wide event-type bindings |
| `0x0069e590` | `MultiplayerGame::ctor` | Registers HostEventHandler for its 3 event types |
| `0x006a1150` | `HostEventHandler` | Serializes those 3 event types as opcode `0x06` to the `"NoMe"` group |
| `0x006a1240` | `ObjectExplodingHandler` | The *other* opcode-`0x06` producer |
| `0x008e5528` | `"NoMe"` | The group HostEventHandler sends to |
| `0x008d94a0` | `"Forward"` | A *different* group, used by the relay handlers |
| `0x008e5c18` | `FLT_MAX` | The "lives forever" LifeTime sentinel |
| `0x0097f838` | `g_TGEventManager` | The single static event-manager instance; its handler map is the member at `+0x2C` (`0x0097f864`) |
