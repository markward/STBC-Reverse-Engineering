> [docs](../README.md) / [gameplay](README.md) / collision-detection-system.md

---
title: Bridge Commander Collision Detection System
type: reference + explanation
audience: re-engineer
validated: 2026-07-13
methodology: FUNCTION_DOC_WORKFLOW_V5 + decompile-corpus audit
binary:
  name: stbc.exe
  size: 6182400
  base: 0x00400000
status: partial
corpus_caveat: |
  This doc was re-audited against reference/decompiled/ (19 files, 18,494 promoted
  function bodies). That corpus references 4,170 distinct &LAB_ code blocks that Ghidra
  never promoted to functions — their bodies are ABSENT from the dump. Virtual methods and
  event handlers are reached only through vtables/function pointers, so they show ZERO
  textual callers even when they unquestionably run. Consequently: a grep miss in this
  corpus proves NOTHING. Every negative claim below is phrased as "absent from the dump",
  never "does not exist". See "Corpus Limits" at the end.
evidence:
  - claim: "SimulationTick (FUN_0040FFB0) runs TWO independent, unconnected collision passes — the ProximityManager physics pipeline and a separate per-Ship bounding-sphere proximity-query pipeline. They do not feed each other."
    address: 0x0040FFB0
    function: SimulationTick
    confidence: high
    note: "C1 [HIGH] — replaces the prior doc's '3-tier pipeline' narrative. The ProximityManager never calls FUN_005671D0; there is no sweep-and-prune -> bounding-sphere call edge."
  - claim: "Broad-phase dispatch direction: ProximityManager_Update (0x005A83A0) -> ProcessAllPairs (0x005A8740) -> DispatchCollisionPair (0x005A8810) -> one of three leaf handlers: 0x005A61C0 (class 0x8125), 0x00579010 (class 0x8009), 0x005A88E0 (class 0x8007)"
    address: 0x005A8810
    function: DispatchCollisionPair
    confidence: high
    note: "Confirmed by two independent audit passes. FUN_005A88E0 is a LEAF handler, not an outer entry — this settles the contradiction with the pre-audit collision-rate-limiting.md, which had the edge backwards."
  - claim: "DispatchCollisionPair type-checks are ASYMMETRIC: class 0x8125 is tested on each object independently and the damageable object is normalized into argument 0; class 0x8009 likewise (torpedo-first ordering); class 0x8007 requires BOTH objects to match"
    address: 0x005A8810
    function: DispatchCollisionPair
    confidence: high
    note: "C2 — the prior doc's pseudocode showed only a single 0x8125 test and mis-stated the ordering normalization."
  - claim: "FUN_005A88E0 (physics-object handler) selects its collision-enabled byte using DAT_0097FA89 (GameLive, per CLAUDE.md corrected flag table) — NOT IsHost. It picks DAT_008E5F59 when a live MP game is running, else DAT_008E5F58."
    address: 0x005A88E0
    function: PhysicsObject_CollisionHandler
    confidence: high
    note: "C3 [HIGH] — the prior doc's Clar1 called 0x0097FA89 'IsHost' and framed the two bytes as host-path vs client-path. Both framings are wrong. Corroborated independently by FUN_005AE140, which uses the same byte to choose between an MP local-player test and an SP one."
  - claim: "When the selected collision-enabled byte is 0, FUN_005A88E0 does NOT disable collisions globally — it exempts PLAYER-CONTROLLED SHIPS only. Non-player physics objects continue to collide normally."
    address: 0x005A88E0
    function: PhysicsObject_CollisionHandler
    confidence: high
    note: "C3 — matches the SWIG setter's own name, ProximityManager_SetPlayerCollisionsEnabled. Closes the prior doc's OQ2."
  - claim: "DAT_008E5F58 = local/SP collision-damage preference (written by the SWIG setter at 0x00614990 and by the main-menu UI); DAT_008E5F59 = the effective MP value, seeded by the host from 0x008E5F58 in the MultiplayerGame constructor (gated on DAT_0097FA8A, the real IsHost), written by the opcode 0x16 handler, and shipped to clients in the Settings packet (opcode 0x00)"
    address: 0x008E5F59
    function: shared
    confidence: high
    note: "Closes OQ2. The gate means 'in a live MP game use the network-authoritative value, otherwise the local one' — not 'host path vs client path'."
  - claim: "FUN_005AB670 = CastToShip, using class ID 0x8008 (NOT 0x8125). FUN_005AE140 = Ship::IsPlayerControlled — in a live game it tests ship+0x2E4; in SP it compares against the local player ship."
    address: 0x005AB670
    function: CastToShip
    confidence: high
  - claim: "FUN_00567640 (sphere test) return polarity: the geometric test is 'combined_radius < distance' => sphere does NOT reach => descend into children. Fall-through returns 1 = INTERSECTING."
    address: 0x00567640
    function: CheckSphereIntersection
    confidence: high
    note: "C4 [HIGH] — the prior doc's pseudocode had this inverted (`if (distance < combined_radius) return false`)."
  - claim: "Collision-data node field at +0x98 is a float RADIUS MULTIPLIER (the same value GetCombinedRadius multiplies by) — it is NOT a cooldown timer. The 1.2f constant compared against it is a multiplier threshold, not a time."
    address: 0x005671D0
    function: CheckCollision
    confidence: high
    note: "C5 [HIGH] — the prior doc called +0x98 a 'collision cooldown timer' and built an incoherent pseudocode step around it. Nothing in these functions accumulates a time delta into +0x98."
  - claim: "The ECX class in FUN_005671D0 / FUN_00567640 / FUN_00567190 is a COLLISION-DATA NODE (reached via ship+0x2C8), not ObjectClass. Layout: +0x18 NiNode, +0x34 radiusMult, +0x40 owner object, +0x98 multiplier, +0x9C enabled byte, +0xAC child count, +0xB0/+0xB4/+0xB8 child list head/tail/freelist"
    address: 0x005671D0
    function: CheckCollision
    confidence: high
    note: "C6 — the prior doc attributed these offsets to ObjectClass and mislabeled +0x34 as an 'IsDead' check (the dead test is a call to FUN_0056C350)."
  - claim: "FUN_005856D0 is a PER-SHIP weapon-object proximity sweep, not 'BuildCollisionPairsForSets'. The four offsets it enumerates (+0x2B4/+0x2B8/+0x2BC/+0x2D4) are Ship weapon-system pointers (torpedo/phaser/pulse/tractor), not Set object lists."
    address: 0x005856D0
    function: Ship_WeaponObjectProximitySweep
    confidence: high
    note: "C7 [HIGH] — invalidates the prior doc's '4 set fields' claim and its name for this function."
  - claim: "The .bss block at 0x0098D328-0x0098D33C is a PER-CALL SCRATCH POOL for FUN_005856D0, not a persistent collision-pair set. FUN_005856D0 frees the chunk list and zeroes all six globals at the top of every call. Node size 12 bytes; 0x0098D33C = chunk size (init 2)."
    address: 0x0098D328
    function: shared
    confidence: high
    note: "C8 [MED] — the prior doc presented these as the engine's persistent collision-pair storage."
  - claim: "Sweep-and-prune endpoint entry is 12 bytes { float value @+0, byte is_min @+4, pad, int object_index @+8 } — but the FLAG POLARITY is is_min = 1 on the MIN endpoint and 0 on the MAX endpoint"
    address: 0x005A8500
    function: SweepAxis
    confidence: high
    note: "C9 [MED] — the prior doc's C2 correction got the struct right but stated the polarity backwards ('0 = start/min, nonzero = end/max')."
  - claim: "ProximityManager is 0x64 bytes (NiAlloc(100)). PM+0x04 = back-pointer to the owning Set. PM+0x58 = object-table CAPACITY (grown by +0x20), not an 'overlap tracker'."
    address: 0x005A7420
    function: ProximityManager_Ctor
    confidence: high
    note: "C10 [LOW] — corrects two rows of the prior layout table."
  - claim: "ProximityManager object-table entry (PM+0x54, stride 0x1C, 7 dwords): { object*, xmin_idx, xmax_idx, ymin_idx, ymax_idx, zmin_idx, zmax_idx }"
    address: 0x005A7640
    function: ProximityManager_AddObject
    confidence: high
    note: "New — absent from the prior doc."
  - claim: "Per-axis sort struct is 0x14 bytes at PM+0x14/+0x28/+0x3C: { axis_index, endpoint_array, count, capacity, owner_pm }. The ctor writes axis indices 0/1/2 and back-pointers via an array-construct helper."
    address: 0x005A7420
    function: ProximityManager_Ctor
    confidence: high
    note: "New — the prior doc guessed '5 DWORDs each' without field identities."
  - claim: "Collision-pair node is 16 bytes { next, prev, objA*, objB* } — object POINTERS, not indices into the object table"
    address: 0x005A8740
    function: ProcessAllPairs
    confidence: high
    note: "New."
  - claim: "An object is only admitted to the ProximityManager if BIT 0 of its collision-flags byte (object+0x3C) is set — a 'participates in broad phase' flag"
    address: 0x005A7640
    function: ProximityManager_AddObject
    confidence: high
    note: "New — the prior doc documented the 0x2A 'with' mask (bits 1,3,5) but never mentioned bit 0."
  - claim: "CollisionFlagsCompatible (0x005A7890) bitmask test ((b>>1) & a & 0x2A) | ((a>>1) & b & 0x2A); flag byte at object+0x3C"
    address: 0x005A7890
    function: CollisionFlagsCompatible
    confidence: high
    note: "Re-verified unchanged from the prior doc."
  - claim: "FUN_005946A0 (physics collision eligibility) requires the +0x1A8 flag on both objects AND walks a per-object IGNORE LIST at object+0x194, keyed on the other object's ID at entry+0x04"
    address: 0x005946A0
    function: PhysicsCollisionEligible
    confidence: high
    note: "New — the ignore list is undocumented in the prior doc."
  - claim: "FUN_005A63A0 does not hardcode an event type. It reads the event code from object+0x6C, skips entirely when that is 0, writes evt+0x28 = this / evt+0x2C = other, and posts a SECOND event when object+0x74 is non-zero. A sibling (FUN_005A6340) uses object+0x68 with a 0x28-byte event."
    address: 0x005A63A0
    function: PostCollisionEvent
    confidence: high
    note: "C11 [MED] — object+0x68/+0x6C/+0x70/+0x74 form a per-object event-type configuration block. The prior doc's flat 'posts 0x00800050' is an oversimplification."
  - claim: "FUN_005A61C0 (ship-ship narrow phase) first looks the pair up in a hash table at object+0x9C/+0xA0/+0xA8 and inserts it if absent. The 'separation' branch is real and is gated on that pair-already-registered flag."
    address: 0x005A61C0
    function: HandleShipShipCollision
    confidence: high
    note: "The prior doc guessed at 'was_previously_colliding'; the flag is the hash-table membership test."
  - claim: "Gap math in FUN_005A61C0: gap = |posA - posB| - radiusA, minus radiusB when object+0x7C is 0. Radii read via vtable+0xE4 (GetModelBound), radius at the returned NiBound+0x0C. Overlap (gap < 0) posts the collision event."
    address: 0x005A61C0
    function: HandleShipShipCollision
    confidence: high
  - claim: "FUN_00436130 (GetAABB) UNIONS the geometric AABB with the custom-bounds box at object+0x40..+0x54 when the object+0x3D flag is set — it expands, it does not clamp"
    address: 0x00436130
    function: GetAABB
    confidence: high
    note: "Prior doc's C3 re-verified correct."
  - claim: "FUN_00410570 (ComputeDistance) = Euclidean distance plus a modifier loop over set+0xF8 (count) / set+0xFC (array). The base distance is held FIXED across the loop; the prior doc's pseudocode mutated it in place each iteration."
    address: 0x00410570
    function: ComputeDistance
    confidence: high
    note: "C12 [LOW]."
  - claim: "FUN_00567190 (GetCombinedRadius) = NiNode+0x4C (NiBound radius) x node+0x98 (multiplier) x node+0x34 (radiusMult); returns 0.0f when the object is dead or collision-disabled. Offsets are BYTE offsets; node+0x18 is the NiNode."
    address: 0x00567190
    function: GetCombinedRadius
    confidence: high
  - claim: "Torpedo narrow phase (0x00579010): owner-ID check against torpedo+0x128 prevents self-hits; refinement loop runs up to 2 iterations; uses vtable+0x140 / +0x144. The vtable+0x50 destruction call is invoked on the object at torpedo+0x18, NOT on the torpedo itself."
    address: 0x00579010
    function: Torpedo_DetectCollision
    confidence: medium
    note: "C13 [LOW] — receiver of the +0x50 call re-attributed. The class of the object at torpedo+0x18 was not confirmed; treat the 'TriggerDestruction' name as provisional."
  - claim: "FUN_005952D0 (DoDamage_CollisionContacts) is COSMETIC. Its clamped 0.1-0.5 value is a damage-VOLUME RADIUS, not a damage amount, and the inline 0x45BB8000 (6000.0f) is the volume STRENGTH constant. It feeds the hull-scarring DamageVolume system, not HP."
    address: 0x005952D0
    function: DoDamage_CollisionContacts
    confidence: high
    note: "C14 [HIGH] — the prior doc presented this as THE collision damage formula with the two parameters swapped. Real HP damage runs elsewhere (FUN_005AFAD0). This correction cascades into damage-system.md and collision-shield-interaction.md."
  - claim: "The REAL collision HP path is FUN_005AFAD0, reached via the ShipClass::HostCollisionEffectHandler thunk at 0x005AFAB0. Damage per contact = (force / mass) / numContacts; if that exceeds 0.01 it is rescaled as damage * 900.0 + 500.0. Each contact calls the subsystem distributor FUN_005AFD70 with search radius 1.5 and source = the other colliding object."
    address: 0x005AFAD0
    function: Ship_ApplyCollisionDamage
    confidence: high
    note: "C14 — force at collisionInfo+0x40, contact count at +0x38, ship mass at ship+0xD8. Gate: IsHost (0x0097FA8A) OR NOT GameLive (0x0097FA89)."
  - claim: "Contact points are converted world -> ship-local before damage: subtract the node's world translation (NiAVObject+0x88), inverse-rotate by the world rotation matrix (+0x64), divide by world scale (+0x94). The scale divisor is the NiAVObject world SCALE, not the bounding-sphere radius."
    address: 0x005AFAD0
    function: Ship_ApplyCollisionDamage
    confidence: high
    note: "C15 [MED] — the prior doc's contact-transform pseudocode divided by the bound radius. That is a real numerical error for any scaled ship."
  - claim: "Opcode 0x15 (CollisionEffect) host handler applies THREE validation gates, not one: (1) the sender's ship must be one of the two objects named in the event; (2) if the sender's ship is the event SOURCE and the destination is a player-controlled ship, the event is discarded; (3) gap = |posA-posB| - radiusA - radiusB must be < 26.0f. On acceptance the handler rewrites the event type to 0x008000FC (ET_HOST_OBJECT_COLLISION) and reposts it."
    address: 0x006A2470
    function: Handler_CollisionEffect_0x15
    confidence: high
    note: "Gates (1) and (2) are anti-cheat checks absent from the prior doc. The handler is already symbol-named in the refreshed corpus."
  - claim: "Constant VALUES confirmed as inline literals: 0.0, 1.0e-7, 1.2, 0.1, 0.5, 1.0, 26.0, and 6000.0 (0x45BB8000). Their DAT_ ADDRESSES cannot be confirmed from the decompiled corpus — Ghidra inlined every float literal and none of the DAT_ symbols appear in the 19 files."
    address: null
    function: shared
    confidence: medium
    note: "C16 [MED] — the prior doc marked all of these 'byte-confirmed / confidence: high'. The values are right; the address-to-value mapping needs Ghidra or a raw byte read to re-anchor. Downgraded accordingly."
companions:
  - docs/protocol/collision-effect-protocol.md
  - docs/protocol/tgobjptrevent-class.md
  - docs/gameplay/damage-system.md
  - docs/gameplay/collision-shield-interaction.md
  - docs/gameplay/collision-rate-limiting.md
---

> [!WARNING]
> **Re-audited 2026-07-13 against `reference/decompiled/`. Sixteen corrections, five of them HIGH.**
> The prior version's architecture narrative ("three stacked tiers") described a call edge that
> does not exist; its physics-gate explanation (Clar1) named the wrong global and the wrong
> behavior; its collision damage formula had two parameters swapped and pointed at a cosmetic
> function; and one function (`FUN_005856D0`) was named for something it does not do. The
> low-level facts — struct offsets, bit math, vtable slots — largely survived.
>
> Two open questions from the prior version are now **closed** (OQ1 caller breadth, OQ2 the
> collision-enabled bytes). One new limitation is now documented: see **Corpus Limits**.

# Collision Detection System

How Bridge Commander decides that two objects have touched, and what happens in the moment
after it decides. Damage *application* is the sibling doc
[collision-shield-interaction.md](collision-shield-interaction.md); the *wire* side is
[collision-effect-protocol.md](../protocol/collision-effect-protocol.md).

## Architecture: two pipelines, not three tiers          [corrected 2026-07-13 — C1]

The prior version of this doc described a three-tier funnel: sweep-and-prune produces candidate
pairs, a hierarchical bounding-sphere test filters them, and a per-type narrow phase resolves
the survivors. That is a tidy story and it is how a textbook would build it. **It is not what
the binary does.**

`SimulationTick` (`FUN_0040FFB0`) runs **two independent passes that never talk to each other**:

**Pipeline A — the physics collision pipeline.** The `ProximityManager` maintains 3-axis
sweep-and-prune over object AABBs, produces a live list of overlapping pairs, and dispatches
each pair to a type-specific handler. This is the pipeline that produces collision events and
damage.

**Pipeline B — a bounding-sphere proximity query.** A separate per-ship sweep walks the ship's
weapon-system object lists and runs a recursive bounding-sphere hierarchy test
(`FUN_005671D0`). It is a *spatial query service*, not a stage of Pipeline A.

The critical structural fact: **the ProximityManager never calls `FUN_005671D0`.** There is no
sweep-and-prune → bounding-sphere call edge anywhere in the corpus. The prior doc's "Tier 2"
described a handoff that does not happen.

This also explains the old doc's puzzling "OQ1" (why does `FUN_005671D0` have 12 callers when
the call graph shows one?). It has many callers because it is a general-purpose proximity
query used by UI, AI, and mission code. It was never a stage in the collision funnel. **OQ1 is
closed.**

```
SimulationTick (FUN_0040FFB0)
│
├── Pipeline A ── physics collision ───────────────────────────────
│   ProximityManager::Update            0x005A83A0   (per frame)
│     ├── refresh endpoints per object  0x005A8470
│     ├── SweepAxis x3                  0x005A8500
│     └── ProcessAllPairs               0x005A8740
│           └── DispatchCollisionPair   0x005A8810
│                 ├── class 0x8125 →    0x005A61C0   ship / damageable
│                 │                       └── post event  0x005A63A0
│                 ├── class 0x8009 →    0x00579010   torpedo
│                 └── class 0x8007 →    0x005A88E0   generic physics object
│
└── Pipeline B ── bounding-sphere proximity query ─────────────────
    per-ship weapon-object sweep        0x005856D0
      └── CheckCollision (recursive)    0x005671D0
            ├── sphere test             0x00567640
            │     ├── GetCombinedRadius 0x00567190
            │     └── ComputeDistance   0x00410570
            └── local-player special case  0x00567830
```

## Pipeline A — Broad Phase: ProximityManager

**Class**: ProximityManager (custom, not NetImmerse)
**Size**: 0x64 (100 bytes), allocated via `NiAlloc(100)`
**Vtable**: 0x008942D4
**Constructor**: 0x005A7420
**Ownership**: one per game `Set`, held at `Set+0xF4`, reachable from script via `GetProximityManager()`

Bridge Commander does not use NetImmerse's built-in collision facilities. `NiCollisionSwitch`
exists in the class catalog but is only used for toggling. The entire pipeline is game-layer
code.

### Layout                                              [corrected — C10]

| Offset | Size | Field | Notes |
|--------|------|-------|-------|
| 0x00 | 4 | vtable | 0x008942D4 |
| 0x04 | 4 | owner Set | **back-pointer to the owning Set** (was "unknown") |
| 0x08 | 1 | flag | |
| 0x0C | 4 | pair list | circular doubly-linked list of active pairs |
| 0x10 | 4 | pair count | |
| 0x14 | 0x14 | axis[0] | X-axis sort struct |
| 0x28 | 0x14 | axis[1] | Y-axis sort struct |
| 0x3C | 0x14 | axis[2] | Z-axis sort struct |
| 0x50 | 4 | object count | |
| 0x54 | 4 | object table | array of 0x1C-byte entries |
| 0x58 | 4 | object table **capacity** | grown in steps of 0x20 (was "overlap_tracker") |
| 0x5C | 4 | (reserved) | ctor sub-object hides the offset |
| 0x60 | 4 | (reserved) | ctor sub-object hides the offset |

**Per-axis sort struct** (0x14 bytes): `{ axis_index, endpoint_array, count, capacity, owner_pm }`.
The constructor stamps axis indices 0/1/2 and the back-pointers through an array-construct
helper, which is what confirms the array-of-three layout.

**Object-table entry** (0x1C bytes, 7 dwords) — new this pass:
`{ object*, xmin_idx, xmax_idx, ymin_idx, ymax_idx, zmin_idx, zmax_idx }`.
Each object caches the array slot of each of its six endpoints.

**Collision-pair node** (16 bytes) — new this pass: `{ next, prev, objA*, objB* }`. The pair
holds object **pointers**, not indices into the object table.

### Admission: the participate bit                      [new]

`ProximityManager_AddObject` (0x005A7640) admits an object only if **bit 0** of its
collision-flags byte (`object+0x3C`) is set. The prior doc documented bits 1/3/5 (the `0x2A`
"collides-with" mask) but never mentioned bit 0, which is the gate on whether the object takes
part in the broad phase at all.

On admission the manager computes the object's AABB (`FUN_00436130`), then inserts six
endpoints — min and max on each of three axes — into the sorted per-axis arrays. The insert
helper (`FUN_005A8CC0`) inserts **two endpoints per call** and is called three times; it grows
the array by 0x40 when `count + 2` would exceed capacity.

### Endpoint entry — flag polarity corrected            [C9]

```
+0x00   float   value
+0x04   byte    is_min      1 = MIN endpoint, 0 = MAX endpoint
+0x05   byte[3] padding
+0x08   int     object_index    (into the object table at PM+0x54)
```

12 bytes, contiguous — the next entry is at +0xC in the same array. There is no next-pointer.

The prior doc's C2 correction got the struct right but stated the **polarity backwards**
("0 = start/min endpoint, nonzero = end/max"). It is the other way round. This matters: the
flag is what lets the sweep decide, when two endpoints swap, whether an interval just *started*
overlapping another or just *stopped*.

### The sweep

`SweepAxis` (0x005A8500) is an incremental bubble sort. Because objects move only a little
between frames, the per-axis arrays stay nearly sorted, so each frame costs a handful of swaps
rather than a full re-sort — the standard sweep-and-prune argument, and the reason this scales.

Each swap is classified by the two endpoints' `is_min` flags:

- A **min endpoint moving past a max endpoint** means two intervals began overlapping on this
  axis. The per-pair axis-overlap count is incremented; when it reaches 3 (overlap on all three
  axes) the pair is checked against the collision-flag compatibility test and, if compatible,
  added to the active pair list.
- A **max endpoint moving past a min endpoint** means two intervals separated. The overlap
  count is decremented; when it drops below 3 the pair is removed from the active list.

### AABB computation

`FUN_00436130` fetches the object's bounding box through vtable+0xE8, then — if the flag at
`object+0x3D` is set — **unions** the result with a custom bounds box stored at
`object+0x40..+0x54`. It takes the componentwise min of the mins and max of the maxes, which
*expands* the box to cover both. It does not clip the box to the custom bounds. (The prior
doc's C3 correction was right, and is re-confirmed.)

### Collision flag compatibility (0x005A7890)

Two objects may pair only if their flag bytes at `object+0x3C` are mutually compatible:

```
compatible(a, b)  ⟺  ((b >> 1) & a & 0x2A) ≠ 0   or   ((a >> 1) & b & 0x2A) ≠ 0
```

The byte encodes an interleaved type/mask pair:

- bits 0, 2, 4 — "I am type X"
- bits 1, 3, 5 — "I collide with type X"  (the `0x2A` = `0b00101010` mask)

Shifting one object's "with" bits down by one aligns them against the other's "am" bits, so the
test reads "does either object want to hit what the other one is". Bit 0 additionally doubles
as the broad-phase participate flag described above.

Exposed to script as `ObjectClass_GetCollisionFlags`.

## Pipeline A — Dispatch (0x005A8810)                   [corrected — C2]

`ProcessAllPairs` (0x005A8740) walks the circular pair list at `PM+0x0C` and hands each pair to
the dispatcher. The dispatcher performs RTTI-style type tests through vtable+0x8 and routes to
one of three leaf handlers.

The prior doc showed a symmetric three-way if/else. The real logic is **asymmetric**, and it
normalizes argument order:

| Test | Route | Ordering |
|------|-------|----------|
| Either object is class **0x8125** (damageable) | `0x005A61C0` ship-ship | the damageable object is swapped into argument 0 |
| Either object is class **0x8009** (torpedo) | `0x00579010` torpedo | the torpedo is swapped into argument 0 |
| **Both** objects are class **0x8007** (physics) | `0x005A88E0` physics | as-is |

Only the physics branch requires both objects to match. The first two are tested on each object
independently, with the interesting object normalized into the first argument so the handler
can assume its role. The prior doc's pseudocode tested 0x8125 on object A only and missed the
normalization entirely.

> **Reading note.** The Ghidra decompile of this function shows what looks like six sequential
> virtual calls, because it collapsed the two object pointers into a single displayed variable.
> The real code is three type-IDs tested against two objects. The prior doc flagged this as a
> "twin-call artifact" and that reading is correct — but note that the artifact *hid the
> asymmetry*, which is why the old pseudocode was wrong. When a dispatcher renders as 2N
> identical-looking virtual calls, recover the argument bindings from the call site before
> trusting the branch structure.

## Pipeline A — Ship / Damageable narrow phase (0x005A61C0)

The handler for class 0x8125. It:

1. **Registers the pair.** Looks the pair up in a hash table hanging off the object
   (`+0x9C` / `+0xA0` / `+0xA8`) and inserts it if absent. The insert/found distinction is the
   real meaning of what the prior doc guessed at as `was_previously_colliding`.
2. **Measures the gap.** Reads both world positions (vtable+0x94) and both bounding-sphere radii
   (vtable+0xE4 → `GetModelBound`, radius at the returned NiBound+0x0C), then computes
   `gap = distance − radiusA`, subtracting `radiusB` as well unless the flag at `object+0x7C` is
   set (a one-sided test used for objects that should be treated as points).
3. **Branches on sign.** A negative gap means the spheres overlap → post the collision event. A
   positive gap on a pair that was already registered is the separation case → post the
   corresponding event.

The threshold it compares against is a literal **0.0** — the prior doc's C1 correction (that
`DAT_00888B54` is `0.0f`, not a "large sentinel") is behaviorally right, though see
**Corpus Limits** on why the *address* can no longer be cited as byte-confirmed.

### Ship-ship collision uses bounding spheres only

There is no triangle-mesh test between two ships. The collision volume is the NiBound sphere
radius scaled by the object's multipliers. This is why two long, thin ships can register a
collision while a visual inspection says they missed — the spheres circumscribe the hull.
Torpedoes, by contrast, *do* run a mesh-level test (below).

### Event posting (0x005A63A0)                          [corrected — C11]

The prior doc said this function posts event `0x00800050`. That is what it usually posts, but
the function does not hardcode it:

- It reads the event code from **`object+0x6C`** and **returns immediately if that field is 0**.
- It fills `evt+0x28` = this object, `evt+0x2C` = the other object.
- If **`object+0x74`** is non-zero it posts a **second** event.
- A sibling function (`FUN_005A6340`) does the same using `object+0x68` and a 0x28-byte event.

So `object+0x68` / `+0x6C` / `+0x70` / `+0x74` form a **per-object event-type configuration
block**. Objects configure *which* events their collisions raise. An OpenBC implementation that
hardcodes `0x00800050` will be right for ships and wrong for anything that configures itself
differently — including, notably, objects that set the field to 0 and therefore raise no
collision event at all.

The posted event is wrapped in a `TGObjPtrEvent` (factory 0x010C) and flows through
TGEventManager. See [tgobjptrevent-class.md](../protocol/tgobjptrevent-class.md).

## Pipeline A — Torpedo narrow phase (0x00579010)

The handler for class 0x8009. Unlike ships, torpedoes run detailed geometry tests.

1. Reject if either object is dead, or if the target's ID equals the torpedo's owner ID at
   `torpedo+0x128` — a torpedo cannot hit its launcher.
2. For mesh-capable targets (class 0x8007), begin an intersection test through vtable+0x140 and
   refine it through vtable+0x144.
3. **Time-of-impact refinement** runs up to **2 iterations**, walking the torpedo's position back
   along its path to find the crossing point rather than accepting the first overlapping frame.
4. On impact, a destruction virtual (vtable+0x50) is invoked — **on the object at
   `torpedo+0x18`, not on the torpedo itself** (C13). The class of that object was not
   confirmed, so treat the old "TriggerDestruction" attribution as provisional.
5. Non-mesh targets take a simpler path (`FUN_005791D0`).

## Pipeline A — Physics-object handler (0x005A88E0)     [rewritten — C3]

The handler for class 0x8007 (both objects). **This is the section the prior doc got most
wrong**, and the correction changes the guidance for OpenBC.

### What the prior doc claimed

That `FUN_005A88E0` reads `DAT_0097FA89` as an **IsHost** flag, and uses it to choose between a
"client path" collision-enabled byte (`0x008E5F58`) and a "host path" one (`0x008E5F59`); and
that a zero byte means "collisions globally disabled on this side".

### What the binary does

Every element of that is wrong.

**The flag is GameLive, not IsHost.** Per CLAUDE.md's corrected global table, `0x0097FA89` is
`GameLive` (1 = a live multiplayer game is running), `0x0097FA8A` is `IsHost`, and `0x0097FA88`
is `HasLocalPlayer`. Independent corroboration inside the collision code itself:
`FUN_005AE140` (`Ship::IsPlayerControlled`) uses the *same byte* to choose between testing the
ship's own local-player flag at `ship+0x2E4` (multiplayer) and comparing against the single
local player ship (single-player) — a choice that only makes sense if the flag means
"is a live MP game running", not "am I the host".

**The two bytes are a preference and its network-authoritative override**, not two sides of a
connection:

| Address | Role |
|---------|------|
| `0x008E5F58` | The **local / single-player** collision-damage preference. Written by the SWIG setter `ProximityManager_SetPlayerCollisionsEnabled` (0x00614990) and by the main-menu UI. |
| `0x008E5F59` | The **effective multiplayer value**. The *host* seeds it from `0x008E5F58` in the MultiplayerGame constructor (gated on `0x0097FA8A`, the real IsHost). It is written by the opcode 0x16 handler, and shipped to clients in the Settings packet (opcode 0x00) — this is the byte CLAUDE.md calls "Settings byte 1". |

So the gate reads: *in a live MP game, use the network-authoritative value; otherwise use the
local preference.* **This closes OQ2.**

**And a zero byte does not disable collisions.** It exempts **player-controlled ships only**:

> If the selected byte is 0, the handler tests each object — cast to Ship via `FUN_005AB670`
> (which uses class ID **0x8008**, not 0x8125) — and returns early if *either* object is a
> player-controlled ship (`FUN_005AE140`). Otherwise it falls through and collides normally.

Non-player physics objects keep colliding with each other regardless. Which is exactly what the
SWIG setter's name says on the tin: **`SetPlayerCollisionsEnabled`**. The setting means "can
players' ships collide", the classic multiplayer griefing toggle — not "is collision detection
on".

### The rest of the handler

Once past the gate:

- **Eligibility** (`FUN_005946A0`): both objects need the flag at `+0x1A8`. This function also
  walks a **per-object ignore list** at `object+0x194`, keyed on the other object's ID at
  `entry+0x04` — objects can be told to permanently ignore specific other objects. Undocumented
  before this pass.
- **Rest check**: both objects' squared linear speeds are compared against a `1.0e-7` threshold,
  and angular energy is checked likewise. Two objects that are both essentially at rest and not
  already in contact are skipped, so resting objects do not machine-gun collision events.
- **Intersection**: an 88-byte (0x58) collision-result structure is built on the stack, per-object
  blocks are filled, and the detailed mesh intersection runs through vtable+0x148 (begin) and
  vtable+0x150 (perform).

### Collision-result structure (0x58 bytes)

| Offset | Size | Field |
|--------|------|-------|
| 0x00 | 1 | initialized |
| 0x04 | 0x1C | per-object block A |
| 0x20 | 0x1C | per-object block B |
| 0x3C | 4 | (unknown) |
| 0x40 | 4 | contact count |
| 0x44 | 4 | contact list head |
| 0x48 | 4 | contact list tail |
| 0x4C | 4 | contact free pool |
| 0x50 | 4 | contact chunk list |
| 0x54 | 4 | mode (init 2) |

The two 0x1C per-object blocks are **most likely** `{ mass, linear velocity (3), angular
velocity (3) }`. The prior doc described them as `{ frame_number, position(3), velocity(3) }`,
but no position is ever written into them, and field 0 is `object+0xD8` — which the damage code
independently confirms is **mass**. Treat the field-0 identification as solid and the rest as
probable.

## Pipeline B — the bounding-sphere proximity query

A separate, self-contained facility. It answers "what is near this thing", recursively, over
an object's attached-child hierarchy. It is *not* a stage of the collision pipeline.

### Entry: per-ship weapon sweep (0x005856D0)           [corrected — C7]

The prior doc called this `BuildCollisionPairsForSets` and said it enumerates "4 set fields" of
per-Set object lists. Neither part is true.

It operates on a **Ship**, and the four offsets it reads — `+0x2B4`, `+0x2B8`, `+0x2BC`,
`+0x2D4` — are the ship's **weapon-system pointers** (torpedo, phaser, pulse, tractor). It gates
on the ship's collision-data node at `ship+0x2C8`, enumerates each weapon system's live objects,
and runs the sphere hierarchy against each. It is a *per-ship weapon-object proximity sweep*.

Consequently the `.bss` block at `0x0098D328`–`0x0098D33C` is **not** the engine's persistent
collision-pair storage (C8). `FUN_005856D0` frees the chunk list and zeroes all six globals at
the top of every call — it is a **per-call scratch pool** (12-byte nodes; `0x0098D33C` is the
chunk size, initialized to 2).

### The collision-data node                             [corrected — C6]

`FUN_005671D0`, `FUN_00567640` and `FUN_00567190` do not operate on `ObjectClass`. Their `this`
is a **collision-data node**, reached from a ship via `ship+0x2C8`:

| Offset | Field |
|--------|-------|
| 0x18 | NiNode |
| 0x34 | radius multiplier |
| 0x40 | owner object |
| 0x98 | **multiplier** (see C5) |
| 0x9C | collision-enabled byte |
| 0xAC | child count |
| 0xB0 / 0xB4 / 0xB8 | child list head / tail / freelist |

### CheckCollision (0x005671D0)

In order:

1. Reject if dead (a call to `FUN_0056C350` — **not** a field test at `+0x34`, as the prior doc
   had it; `+0x34` is the radius multiplier).
2. Reject if the enabled byte at `+0x9C` is clear.
3. Reject if the other object is a ship whose collision manager is disabled.
4. Reject if the two objects are in different game Sets.
5. Check the **exclusion list** (event class `0x800E`) — recently-collided objects are temporarily
   excluded from re-detection. A hit here short-circuits to "already known".
6. **The `+0x98` gate.** If the multiplier at `+0x98` exceeds `1.2` and no exclusion matched, the
   function reports a hit **without running the geometric test**.
7. Otherwise run the sphere test (`FUN_00567640`).
8. Recurse into attached children via the `+0xB0` list. The walk also **lazily unlinks stale
   entries** whose IDs no longer resolve — undocumented before this pass.
9. Fall through to `FUN_00567830`, which is a **local-player-ship special case**, not the
   "terrain / static geometry" test the prior doc claimed.

**C5 — the `+0x98` "cooldown timer" is not a timer.** The prior doc described `+0x98` as a
per-object collision cooldown compared against a 1.2-second threshold, and built a step-5
pseudocode around it that reads as nonsense ("still in cooldown, report collision"). It reads as
nonsense because the premise is false. `+0x98` is a **float multiplier** — the *same* value
`GetCombinedRadius` multiplies the NiBound radius by. Nothing in these functions accumulates a
time delta into it. Until a setter cross-reference pins its meaning, describe it factually: *a
float multiplier which, when it exceeds 1.2 and no exclusion matched, causes the query to report
a hit without testing geometry.* Do not call it a cooldown, and do not confuse it with the
genuine per-pair timer in [collision-rate-limiting.md](collision-rate-limiting.md).

### The sphere test (0x00567640)                        [corrected — C4]

The prior doc's pseudocode had the return polarity inverted. The real shape:

1. A special case fires first if the second parameter is 0 and the owner is the local player ship.
2. Reject if the two objects are in different Sets.
3. Compute the distance between world positions (vtable+0x94 on each), and the combined radius.
4. **If the combined radius is LESS than the distance**, the sphere does not reach the target →
   descend into the child list and test each child's own collision node; return 1 if any child
   reports a hit, else 0. Stale child IDs are unlinked on the way through.
5. **Otherwise fall through and return 1 — intersecting.**

So `1` means *intersecting*. The prior doc's `if (distance < combined_radius) return false` was
backwards, and it also dropped the function's second parameter entirely.

### Combined radius (0x00567190)

```
radius = NiBound_radius (NiNode + 0x4C) × node+0x98 × node+0x34
```

Returns **0.0** when the object is dead or collision-disabled. A zero radius makes the test
`radius < distance` unconditionally true for any non-zero separation, so the query descends past
the object and never reports it — the "disabled" behavior falls out of the arithmetic rather
than being an explicit branch.

The NiBound structure lives at `NiNode+0x40` and is four floats — `center.xyz` then `radius` —
which is why the radius reads at `NiNode+0x4C`. Offsets here are **byte** offsets; `node+0x18`
is the NiNode pointer.

### Distance (0x00410570)                               [corrected — C12]

Euclidean distance between the two world positions, followed by a modifier loop over the Set's
modifier array (`set+0xF8` = count, `set+0xFC` = array), each of which may adjust the result.
The prior doc's pseudocode fed the running value back into each iteration; the real code holds
the **base distance fixed** across the loop and lets each modifier adjust from that baseline.

## From detection to damage                             [rewritten — C14, C15]

This is where the prior doc went most seriously wrong, and the correction reaches into two
sibling docs.

The prior doc presented `FUN_005952D0` (`DoDamage_CollisionContacts`) as *the* collision damage
formula:

> `per_contact_damage = clamp((force / mass / num_contacts) × 0.1 + 0.1, 0, 0.5)`, then
> `DoDamage(..., damage, 6000.0f)` with 6000.0 as a "max damage cap".

**The two parameters are swapped, and the function is cosmetic.**

`DoDamage` (`0x00594020`) is the **DamageVolume** system — visible hull scarring. Its signature
is `(local_position, RADIUS, strength)`. The second parameter is divided by the object's scale
before use, which is what proves it is a *size*, not a damage amount. The chain allocates a
0x38-byte volume, scales it, and pushes it into the object's damage-volume array. It never
touches hull or subsystem hit points. It is gated on the ship's damage-mesh node (`ship+0x140`),
so **on a headless server it is a no-op**.

Therefore, in `FUN_005952D0`:

- the clamped **0.1 … 0.5** value is a **volume radius**, not damage;
- the inline **6000.0** (`0x45BB8000`) is the volume **strength** constant, not a damage cap.

**The real collision HP path is `FUN_005AFAD0`**, reached through the
`ShipClass::HostCollisionEffectHandler` thunk at `0x005AFAB0`, gated on
`IsHost (0x0097FA8A) OR NOT GameLive (0x0097FA89)`:

| Quantity | Source |
|----------|--------|
| collision force | collisionInfo + 0x40 |
| contact count | collisionInfo + 0x38 |
| ship mass | ship + 0xD8 |

```
damage = (force / mass) / contact_count
if damage > 0.01:
    damage = damage × 900.0 + 500.0
```

Then, **for each contact point**: convert the world contact position into ship-local space —
subtract the node's world translation (`NiAVObject+0x88`), inverse-rotate by the world rotation
matrix (`+0x64`), and divide by the world **scale** (`+0x94`) — and call the subsystem damage
distributor `FUN_005AFD70` with a search radius of **1.5** and `source` = **the other colliding
object** (which is what attributes the kill).

**C15** — note that scale divisor. The prior doc's contact transform divided by the *bounding
sphere radius*. That is a genuine numerical error for any ship whose model scale is not 1.0.

Both pipelines run: `Ship::AddDamage` (0x005B0060) calls the subsystem distributor for HP and
then the DamageVolume chain for visuals, back to back. They are not alternatives; they are the
HP half and the cosmetic half of the same event. The damage side is documented in
[collision-shield-interaction.md](collision-shield-interaction.md).

## The wire side: host validation of opcode 0x15        [expanded]

Collision *detection* runs on the client. The client reports the collision to the host as opcode
0x15 (`CollisionEffect`), and the host validates it before applying damage — which is why a
headless dedicated server does not need to run collision detection itself.

The prior doc mentioned a single distance gate. The handler (already symbol-named
`Handler_CollisionEffect_0x15` in the refreshed corpus) applies **three**:

1. **Sender identity.** The sender's ship is resolved from the player ID and must be **one of the
   two objects named in the event**. You cannot report a collision you are not part of.
2. **Player-target discard.** If the sender's ship is the event *source* and the *destination* is
   a player-controlled ship, the event is thrown away. A client cannot unilaterally inflict a
   collision on another player.
3. **Distance.** The host recomputes `gap = |posA − posB| − radiusA − radiusB` using the same
   vtable+0x94 / vtable+0xE4 math as the ship-ship narrow phase, and discards the event if the
   gap is **≥ 26.0**.

On acceptance, the handler **rewrites the event type to `0x008000FC`**
(`ET_HOST_OBJECT_COLLISION`) and reposts it locally. Gates 1 and 2 are anti-cheat checks that
were entirely absent from the prior doc.

> This bears directly on CLAUDE.md's known issue *"Collision damage authority inverted — our
> server accepts client `CollisionEffect(0x15)` without server-side recomputation."* The stock
> host performs all three gates. An OpenBC server that skips them accepts forged collisions.

## Constants                                            [downgraded — C16]

Every float below is **confirmed by value** as an inline literal in the decompiled code. None of
the `DAT_` **addresses** can be confirmed from `reference/decompiled/` — Ghidra inlined every
float, and not one of these symbols appears anywhere in the 19 files. The prior doc marked them
all "byte-confirmed / confidence: high"; that confidence came from a raw byte-read pass, not from
this corpus, and should be re-anchored in Ghidra before being cited as evidence.

| Address (unverified here) | Value | Role |
|---------|-------|------|
| 0x00888B54 | 0.0 | gap threshold (ship-ship); zero-radius return for dead objects |
| 0x008942DC | 1.0e-7 | squared-velocity rest threshold (physics handler) |
| 0x0089054C | 1.2 | the `+0x98` multiplier threshold in the proximity query |
| 0x00893F28 | 0.1 | DamageVolume radius scale (cosmetic) |
| 0x0088BF28 | 0.1 | DamageVolume radius offset (cosmetic) |
| 0x008887A8 | 0.5 | DamageVolume radius clamp (cosmetic) |
| 0x00888860 | 1.0 | normalization constant |
| 0x008955C8 | 26.0 | host gap-validation gate for opcode 0x15 |
| (inline 0x45BB8000) | 6000.0 | DamageVolume **strength** (not a damage cap) |
| (inline) | 900.0 / 500.0 / 0.01 | real collision-damage rescale in `FUN_005AFAD0` |

**Note the reclassification**: the 0.1 / 0.1 / 0.5 / 6000.0 group are *cosmetic* volume
parameters, not damage tuning. Any OpenBC damage model built on them is modelling hull paint.

## Class IDs

| ID | Class | Notes |
|----|-------|-------|
| 0x8007 | PhysicsObject | full mesh intersection; both objects must match to route here |
| 0x8008 | Ship | used by `CastToShip` (0x005AB670) |
| 0x8009 | Torpedo / projectile | mesh test + time-of-impact refinement |
| 0x8125 | DamageableObject | routes to ship-ship narrow phase |
| 0x800E | exclusion-list event | temporary re-detection suppression |

## Event codes

| Code | Name | Notes |
|------|------|-------|
| 0x00800050 | ET_OBJECT_COLLISION | the *usual* client-detected collision event — but see C11: the code is read from `object+0x6C`, not hardcoded |
| 0x008000FC | ET_HOST_OBJECT_COLLISION | what the host rewrites an accepted opcode 0x15 into |
| 0x00800053 | ET_COLLISION_BROADCAST | effect broadcast to clients |
| 0x0000800E | (exclusion) | temporary collision suppression |

## Corpus Limits — read this before trusting a negative

`reference/decompiled/` contains **18,494 promoted function bodies**. It also references **4,170
distinct `&LAB_` code blocks that Ghidra never promoted** — their bodies are simply **not in the
dump**. Roughly 253 of those fall inside the ship/weapon/damage range (0x00540000–0x005C0000).
Several are name-provable from adjacent registration strings, including
`ShieldClass::HandleSetShieldStat` (0x0056AAE0), `ShipClass::CollisionEffectHandler` (0x005AF9C0),
`ShipClass::HostCollisionEffectHandler` (0x005AFAB0) and `ShipClass::Destroyed` (0x005B00A0).

The consequence is structural, not incidental: **virtual methods and event handlers are reached
only through vtables and function pointers, so they have zero textual callers even when they
unquestionably run.** Functions with no caller anywhere in the corpus that certainly execute
include `FUN_00595500`, `FUN_005AF630`, `FUN_005AFAD0`, `FUN_005952D0`, and `FUN_00592C00`.

Therefore:

- "I grepped and found no caller" is **worth nothing** in this corpus.
- "No code path does X" is **not a conclusion this corpus can support**. Say *"absent from the
  dump"* and name the address range that is missing.
- Vtable slot claims cannot be checked here at all — the dump contains no vtable byte data.

Closing that gap means a Ghidra pass that force-disassembles the `&LAB_` targets and re-exports.

## Open Questions

- **OQ-A** — The meaning of the collision-node multiplier at `+0x98` and its 1.2 threshold. It is
  definitively not a timer (C5), but what *sets* it, and why exceeding 1.2 short-circuits the
  geometric test, is unresolved. **Promotion path**: cross-reference all writers of `+0x98` on the
  collision-data node.
- **OQ-B** — The class of the object at `torpedo+0x18` that receives the vtable+0x50 destruction
  call (C13).
- **OQ-C** — Re-anchor the constants table addresses in Ghidra (C16), or drop the address column.

*(The prior doc's OQ1 — caller breadth of `FUN_005671D0` — is closed by C1: it has many callers
because it is a general proximity query, not a collision-pipeline stage. Its OQ2 — which byte the
SWIG setter writes — is closed by C3.)*

## Related Documents

- [collision-shield-interaction.md](collision-shield-interaction.md) — what happens after detection: subsystem damage distribution
- [collision-rate-limiting.md](collision-rate-limiting.md) — the per-pair cooldown gate (a genuine timer, unlike the `+0x98` field)
- [collision-effect-protocol.md](../protocol/collision-effect-protocol.md) — opcode 0x15 wire format
- [tgobjptrevent-class.md](../protocol/tgobjptrevent-class.md) — the event class that wraps collision events
- [damage-system.md](damage-system.md) — **needs review**: its collision-damage section inherits the cosmetic/HP confusion corrected here (C14)
