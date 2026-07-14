> [docs](../README.md) / [gameplay](README.md) / collision-rate-limiting.md

---
title: Collision Rate Limiting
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
  Re-audited against reference/decompiled/ (18,494 promoted functions). That corpus omits
  4,170 pointer-referenced code blocks and contains NO vtable byte data, so every vtable-slot
  claim in this doc is unverifiable here and is marked as such. FUN_005A22A0 has ZERO textual
  callers in the corpus (it is a virtual, reached through a vtable) — "no caller found" is
  therefore not evidence of anything. See "Corpus Limits" in collision-detection-system.md.
evidence:
  - claim: "ship+0xEC (the rate-limiter enable flag) is a 4-BYTE INT, not a byte. It is read as an int-index [0x3B] and written as an int."
    address: 0x005A22A0
    function: Ship_CheckCollisionRateLimit
    confidence: high
    note: "C1 [MED] — the prior doc typed it as a byte."
  - claim: "POLARITY: when ship+0xEC is 0 the rate limiter returns FALSE, and false means the collision is REJECTED. A zero flag SUPPRESSES collisions — it cannot produce a collision storm."
    address: 0x005A22A0
    function: Ship_CheckCollisionRateLimit
    confidence: high
    note: "C2 [HIGH] — the prior doc's headline causal story ('ship+0xEC=0 disables rate limiting, therefore uncapped collision events') is INVERTED with respect to the code. Better field name: collisionEnabled, not enableFlag."
  - claim: "OQ1 CLOSED — ship+0xEC is written by FUN_005A2030, the base-class InitObject (vtable slot 70). It captures a char returned by the owning Set's vtable+0x50 and stores it sign-extended as an int. Callers: Ship_InitObject (0x005B0E80) and the projectile InitObject (FUN_00579D90), in both cases as the FIRST statement."
    address: 0x005A2030
    function: BaseObject_InitObject
    confidence: high
    note: "Corroborated: immediately after this call, both InitObjects pass ship+0xEC straight into the Python 'InitObject' hook (Multiplayer.SpeciesToShip / SpeciesToTorp) as an argument. FUN_005A0040 pre-zeroes the field in the ctor."
  - claim: "The hash tables at ship+0x68/+0x6C/+0x70/+0x74 are initialized in the CONSTRUCTOR, not at InitObject time — so a properly constructed ship already has valid tables and does not need them re-initialized."
    address: 0x005A22A0
    function: Ship_CheckCollisionRateLimit
    confidence: high
    note: "Retires the prior doc's speculation that DeferredInitObject must also initialize the hash fields."
  - claim: "Rate-limiter hash table fields: ship+0x68 = hash vtable, ship+0x6C = entry count, ship+0x70 = BUCKET COUNT = 0x25 (37), ship+0x74 = bucket array (NiAlloc(0x94) = 37 x 4)"
    address: 0x005A22A0
    function: Ship_CheckCollisionRateLimit
    confidence: high
    note: "+0x70 (bucket count) was missing from the prior doc's field table."
  - claim: "A SECOND, undocumented embedded hash table exists at ship+0xF4..+0x100 (vtable PTR_LAB_00894268, also 37 buckets)"
    address: 0x005A22A0
    function: shared
    confidence: medium
    note: "New — purpose unidentified."
  - claim: "Per-pair storage is TWO allocations: a 12-byte hash node { key, value_ptr, next } and a separate 0x50-byte value object (ctor FUN_006A8C50). The last-allowed timestamp lives at value_object+0x00."
    address: 0x00718CB0
    function: NiAlloc
    confidence: high
    note: "C3 [MED] — the prior doc placed the timestamp at value+0x04. That offset was a misreading of the hash node's value POINTER (node[1]) as a field offset."
  - claim: "Time source is the game clock: the float at (0x009A09D0) + 0x90 (gameTime), matching CLAUDE.md's clock object entry"
    address: 0x005A22A0
    function: Ship_CheckCollisionRateLimit
    confidence: high
  - claim: "The base-cooldown decision tree branches on: DAT_0097E238 (PlayWindow present), DAT_0097FA8A (IsHost), DAT_0097FA88 (HasLocalPlayer), DAT_0097FAA2 (Settings byte 2), a flag byte at MainWindow(8)+0xB4, the active player count, and a mode byte on the collision record. Full tree in the body."
    address: 0x005A22A0
    function: Ship_CheckCollisionRateLimit
    confidence: high
    note: "C4 [HIGH] — the prior doc's 8-row (mode, players) table was self-inconsistent and mislabeled its modes ('SP camera mode', 'MP + flag'). Rebuilt from the branch structure. Flag identities per CLAUDE.md's corrected table."
  - claim: "The tree's structure independently CORROBORATES CLAUDE.md's corrected flag identities: the HasLocalPlayer==0 leaf is precisely the dedicated-server leaf, which only makes sense if 0x0097FA88 means HasLocalPlayer."
    address: 0x005A22A0
    function: Ship_CheckCollisionRateLimit
    confidence: high
  - claim: "Active player count comes from FUN_006A2650, which walks 16 slots at MultiplayerGame+0x78 (stride 0x18) counting non-zero entries"
    address: 0x006A2650
    function: GetActivePlayerCount
    confidence: high
  - claim: "The MainWindow(8) flag byte at +0xB4 is copied from DAT_0097FAA2 by the MultiplayerGame constructor, and ONLY when DAT_0097FA8A (IsHost) is set"
    address: 0x0050E1B0
    function: TopWindow_FindMainWindowByID
    confidence: high
    note: "FUN_0050E1B0 = TopWindow(DAT_009878CC)::FindMainWindowByID."
  - claim: "HEADLESS NULL-DEREF RISK: the result of FUN_0050E1B0(8) is dereferenced at +0xB4 with NO null check. On a dedicated server with no MainWindow #8, this reads NULL+0xB4 -> access violation."
    address: 0x005A22A0
    function: Ship_CheckCollisionRateLimit
    confidence: high
    note: "New — directly relevant to this project's headless server."
  - claim: "Non-camera distance ladder is 170 / 228 / 343 (NOT 114/228/343). The 114 threshold belongs only to the tight ladder."
    address: 0x005A22A0
    function: Ship_CheckCollisionRateLimit
    confidence: high
    note: "C5 [MED] — the prior doc's BODY table said 114/228/343 while its own EVIDENCE block said 170/228/343. The body was wrong."
  - claim: "Beyond the far threshold the cooldown is CLAMPED TO 1.0 SECOND — it is not set to FLT_MAX and the pair is not blocked. Distant pairs still collide, at most once per second."
    address: 0x005A22A0
    function: Ship_CheckCollisionRateLimit
    confidence: high
    note: "C6 [HIGH] — the prior doc claimed 'BLOCKED (FLT_MAX)' for >=343 units (and >=170 in camera mode) and stated 'ships at >=343 units apart are completely blocked'. That is wrong; 1.0f is a ceiling, not a block. DAT_00888860 = 1.0f is that clamp, not an 'anchor multiplier'."
  - claim: "The 1.333 multiplier is applied ONCE and then clamped to 1.0 — it is not the doubled/conditional double-application the prior doc's pseudocode showed"
    address: 0x005A22A0
    function: Ship_CheckCollisionRateLimit
    confidence: high
    note: "C7 [MED]."
  - claim: "The 1.333 multiplier's guard flag is an MP-SCALING flag set only in the multiplayer-host cooldown branches — it is NOT a 'targeting relationship' flag as the prior doc claimed"
    address: 0x005A22A0
    function: Ship_CheckCollisionRateLimit
    confidence: high
    note: "C8 [MED]."
  - claim: "The REAL targeting check: FUN_005AE170 is Ship::GetTarget (resolves ship+0x21C target ID against ship+0x20 Set via FUN_00434E00). If the OTHER ship is targeting THIS ship, ALL distance and MP scaling is skipped and the raw base cooldown is used. It is a BONUS, not a penalty."
    address: 0x005AE170
    function: Ship_GetTarget
    confidence: high
    note: "C9 [HIGH] — the prior doc had no idea this existed and attributed 'targeting' to the wrong flag entirely."
  - claim: "Undocumented hard rejection: if the two objects are in different game Sets (ship+0x20 mismatch), the rate limiter returns false outright"
    address: 0x005A22A0
    function: Ship_CheckCollisionRateLimit
    confidence: high
    note: "New."
  - claim: "Distances are compared as TRUE distances — an actual square root is taken before comparison, not a squared-distance shortcut"
    address: 0x005A22A0
    function: Ship_CheckCollisionRateLimit
    confidence: high
  - claim: "Object lookup by ID uses FUN_005AB5A0 against the global object hash at DAT_0099A67C"
    address: 0x005AB5A0
    function: GetObjectByID
    confidence: high
  - claim: "Dispatch direction CORRECTED: FUN_005A8810 (DispatchCollisionByType) CALLS FUN_005A88E0; FUN_005A88E0 is a LEAF handler for class 0x8007, not an outer entry point. Ships (0x8125) route to FUN_005A61C0 and never reach FUN_005A88E0."
    address: 0x005A8810
    function: DispatchCollisionByType
    confidence: high
    note: "C10 [HIGH] — the prior doc had this edge backwards and built its 'Corrected Call Chain' section on the inversion. Confirmed by two independent audit passes; matches collision-detection-system.md."
  - claim: "Clar4 RESOLVED: 0x0097FA89 is GameLive (per CLAUDE.md). The body the prior doc attributed to 0x005AF890 is almost certainly FUN_005A88E0's — same CastToShip / IsPlayerControlled call set. 0x005AF890 is not promoted in the corpus."
    address: 0x005A88E0
    function: PhysicsObject_CollisionHandler
    confidence: high
    note: "Corroborated: FUN_005AE140 (IsPlayerControlled) uses the same byte to choose between an MP local-player test and an SP one — coherent only if the flag means GameLive."
  - claim: "0x00894128 is NOT the Ship vtable — it belongs to a base class (size 0x108). The Ship vtable is 0x00894340 (ctor FUN_005ABDC0). Ship INHERITS the rate limiter."
    address: 0x00894340
    function: Ship_vtable
    confidence: medium
    note: "C11 [MED] — matches project memory. Cannot be byte-confirmed from the corpus (no vtable data); the class-size and ctor evidence is indirect."
  - claim: "FUN_005AF7D0 and FUN_005AF830 are NOT collision or damage functions. They wrap FUN_00594440 / FUN_005945B0 and temporarily toggle a bool on this+0x18."
    address: 0x005AF7D0
    function: shared
    confidence: high
    note: "C12 [LOW] — the prior doc listed them as members of a 'Ship damage sub-vtable' alongside the collision gate."
  - claim: "Constant VALUES confirmed (114, 170, 228, 343, 5.0, 1.333, 1.0, 0.1, 0.125, 0.167, 0.25, 0.5). Their DAT_ ADDRESSES are NOT verifiable from the corpus — Ghidra inlines every float literal."
    address: null
    function: shared
    confidence: medium
    note: "C13 [MED] — the prior doc marked all of these 'byte-confirmed'. Values hold; the address-to-value mapping needs a Ghidra re-anchor."
  - claim: "FUN_005A3900 is confirmed a bare no-op (immediate return). Its vtable slot assignment (+0x150) is NOT verifiable from the corpus."
    address: 0x005A3900
    function: FUN_005A3900
    confidence: medium
companions:
  - docs/gameplay/collision-detection-system.md
  - docs/gameplay/collision-shield-interaction.md
supersedes:
  - pre-v5
  - v5-2026-05-28
---

> [!WARNING]
> **Re-audited 2026-07-13. This doc needed a rewrite, not a patch.**
> The algorithm skeleton and the constant *values* survived. Almost nothing else did: the field
> type, the flag polarity, the timestamp location, the cooldown decision tree, the distance
> ladder, the blocking semantics, the penalty formula, the "targeting" mechanic, the dispatcher
> direction, and — most importantly — **the root-cause narrative, which runs backwards to the
> code** (C2). The prior version's confidence markings were badly miscalibrated: roughly half its
> `confidence: high` evidence lines were incorrect, and several of the ones that were right are
> ones this corpus cannot actually check.
>
> On the upside, **OQ1 is closed**: the write site for `ship+0xEC` is identified.

# Collision Rate Limiting

Bridge Commander throttles how often any given *pair* of objects may generate a collision event.
Each object keeps a hash table keyed on the other object's ID, recording when that pair was last
allowed through. A cooldown — derived from game mode, player count, and the distance between the
two objects — must elapse before the same pair can collide again.

This is a genuine per-pair timer. Do not confuse it with the `+0x98` multiplier in the
bounding-sphere proximity query, which the parent doc previously mislabeled as a "cooldown timer"
and which is not a timer at all. See [collision-detection-system.md](collision-detection-system.md).

## The function

`Ship::CheckCollisionRateLimit` (**0x005A22A0**) is a `__thiscall` predicate taking a collision
record:

| Record field | Meaning |
|--------------|---------|
| +0x08 | hash key for the pair |
| +0x0C | the other object's ID |
| +0x14 | a mode byte |

It returns **true = "this pair may generate a collision right now"**, and only in that case does
it update the stored timestamp. **False = the collision is rejected.** Hold onto that polarity;
the next section turns on it.

## C2 — The root-cause narrative was inverted           [HIGH]

The prior version of this doc led with, and CLAUDE.md still records, this claim:

> *Known issue: collision rate limiting disabled (`ship+0xEC=0`) — DeferredInitObject doesn't set
> the enable flag, 269× excess collision events.*

The code says the opposite. `ship+0xEC == 0` causes the rate limiter to **return false
immediately**, and false means **reject the collision**. A zero flag makes this gate reject
*everything*. It cannot produce a storm of 28,504 events; if anything it should produce silence.

The field is better named **`collisionEnabled`** than `enableFlag` — it does not enable *rate
limiting*, it enables *collisions*, and the rate limiter is simply the function that reads it.

So why did the headless server emit ~43 collision events/sec against stock's ~0.04/sec? The
coherent explanation — and the one consistent with CLAUDE.md's *other* known issue — is that
**the headless server never runs this gate at all.** It accepts client-originated
`CollisionEffect` (opcode 0x15) relays and forwards them without server-side recomputation, so
no rate limiter is ever consulted. The storm is a symptom of missing host-side validation, not of
a misconfigured flag.

The prior doc half-noticed this ("the actual mechanism for why headless gets uncapped events
lives elsewhere") while still leading with the inverted claim in its evidence block and its
banner. **CLAUDE.md's "Known Issues" entry should be corrected accordingly.**

## OQ1 CLOSED — what writes `ship+0xEC`

`FUN_005A2030` — the **base-class `InitObject`** (vtable slot 70). It does exactly three things:

1. Calls the owning **Set's** `vtable+0x50`, which returns a char.
2. Stores that char, sign-extended, as an **int** into `this+0xEC`.
3. Calls the Set's `vtable+0xD8`.

Its callers are `Ship_InitObject` (0x005B0E80) and the projectile/torpedo `InitObject`
(`FUN_00579D90`) — and in both it is the **first statement**. The constructor helper
`FUN_005A0040` pre-zeroes the field.

The clinching corroboration: immediately after calling `FUN_005A2030`, both `InitObject`
implementations invoke the Python hook (`Multiplayer.SpeciesToShip.InitObject` /
`SpeciesToTorp.InitObject`) and **pass `ship+0xEC` straight through as an argument**. The engine
hands the flag it just captured to script.

**So `ship+0xEC` is a per-Set boolean, captured at `InitObject` time from `Set::vtable[+0x50]()`.**

### What this means for DeferredInitObject

Two corrections to the prior doc's "Probable Fix":

- The fix is to **drive the real `InitObject` vtable slot with a proper Set** (or, failing that,
  write `+0xEC` directly) — not to hunt through `SetupProperties` or `AddToSet`.
- The prior doc's speculation that "the hash-table fields at ship+0x68 / +0x6C / +0x74 also need
  initialization" is **unnecessary**. Those are built in the **constructor**, not at InitObject
  time. A properly constructed ship already has valid tables.

The one thing this does *not* do is explain the collision storm — see C2 above.

## C1 — `ship+0xEC` is an int, not a byte

Read as an int-index, written as an int. The prior doc typed it as a byte. Harmless in practice
on x86 for a 0/1 value, but wrong for anyone porting the struct layout.

## Ship fields

| Offset | Type | Field | Notes |
|--------|------|-------|-------|
| +0x20 | ptr | owning Set | used for the same-Set rejection below |
| +0x68 | ptr | hash vtable | hash / compare / insert operations |
| +0x6C | int | entry count | tracked pairs |
| +0x70 | int | **bucket count** = 0x25 (37) | **new** — missing from the prior doc |
| +0x74 | ptr | bucket array | `NiAlloc(0x94)` = 37 × 4 |
| +0xEC | **int** | `collisionEnabled` | 0 ⇒ reject all collisions (C1, C2) |
| +0xF4..+0x100 | — | **a second embedded hash table** | 37 buckets, vtable `PTR_LAB_00894268`; purpose unidentified |
| +0x21C | int | current target ID | resolved by `Ship::GetTarget` |

## Per-pair storage                                     [corrected — C3]

Two allocations, linked:

**Hash node** — 12 bytes, `NiAlloc(0xC)`:

```
+0x00   int     key             the other object's ID
+0x04   void*   value_ptr       -> the value object
+0x08   void*   next            next node in this bucket
```

**Value object** — 0x50 bytes, `NiAlloc(0x50)`, constructed by `FUN_006A8C50`:

```
+0x00   float   lastTime        last time this pair was allowed through
...     (remainder; the ctor builds a further hash table at +0x40)
```

The timestamp is at **value+0x00**, not value+0x04. The prior doc's `+0x04` came from misreading
the hash node's `value_ptr` field (`node[1]`) as an offset into the value object.

The time source is the game clock — the float at `(0x009A09D0) + 0x90`, i.e. `gameTime`, matching
CLAUDE.md's clock entry.

## Algorithm

```
CheckCollisionRateLimit(record):

    if ship.collisionEnabled == 0:          # +0xEC
        return REJECT                       # <- suppresses collisions (C2)

    entry   = FindOrCreatePairEntry(record.key)      # via the +0x68 hash vtable
    elapsed = gameTime - entry.lastTime

    cooldown = SelectBaseCooldown()         # decision tree below; default 0.1
    cooldown = ApplyDistanceAndScaling()    # distance ladder below

    if cooldown <= elapsed:
        entry.lastTime = <now>
        return ALLOW
    return REJECT
```

> **Unresolved detail.** What exactly is written back into `lastTime` could not be recovered:
> Ghidra's floating-point rendering of that store is corrupted (it emits an integer-truncation
> helper followed by a division by a phantom FPU register). The prior doc's pseudocode claimed it
> stores the *elapsed delta*, truncated to whole seconds. That is almost certainly wrong — storing
> a delta where a timestamp belongs would break the timer on the very next tick — and it was not
> supported by anything. **Do not propagate it.** Settling this needs raw disassembly. Implement
> the obviously-correct semantics (store the current time) and flag it.

## The base-cooldown decision tree                      [rebuilt — C4]

The prior doc offered an 8-row table keyed on `(mode, player count)` with rows like
"SP, camera mode, 3 players" and "MP + flag, host". Those mode names correspond to nothing in the
code, and the rows contradict each other. Here is the actual branch structure.

**Inputs**

| Input | Source |
|-------|--------|
| `PlayWindow` | `DAT_0097E238` — if null, the entire tree is skipped |
| `IsHost` | `DAT_0097FA8A` (CLAUDE.md corrected identity) |
| `HasLocalPlayer` | `DAT_0097FA88` (CLAUDE.md corrected identity) |
| `FAA2` | `DAT_0097FAA2` — "Settings byte 2" from the opcode 0x00 Settings packet |
| `W8` | the byte at `MainWindow(8) + 0xB4`, found via `TopWindow::FindMainWindowByID(8)` (`FUN_0050E1B0`). The MultiplayerGame constructor copies `FAA2` into it — **but only when `IsHost` is set** |
| `n` | active player count, from `FUN_006A2650`: walks 16 slots at `MultiplayerGame+0x78`, stride 0x18, counting non-zero |
| `mode` | the mode byte at collision-record + 0x14 |

**Tree** (base cooldown starts at 0.1s; an *MP-scaling* flag starts clear)

```
if PlayWindow == 0:
    cooldown = 0.1                              # no game running

elif IsHost == 0:                               # ── CLIENT ──
    if W8 == 0:
        cooldown = (FAA2 != 0 and n > 4) ? 0.125 : 0.1
    else:
        cooldown = (n < 3) ? 0.1 : (n == 3) ? 0.167 : 0.25

else:                                           # ── HOST or SINGLE-PLAYER ──
    if FAA2 == 0:
        cooldown = (mode != 0 and n >= 5) ? 0.125 : 0.1

    elif HasLocalPlayer == 0:                   # ── DEDICATED SERVER ──
        if n < 2:  cooldown = 0.1
        else:      cooldown = (n > 2) ? 0.50 : 0.167;   mpScaling = true

    else:                                       # ── LISTEN HOST / SP ──
        if n <= 2: cooldown = 0.1
        else:      cooldown = (n > 3) ? 0.50 : 0.167;   mpScaling = true
```

Two things worth noticing:

- **The tree corroborates CLAUDE.md's corrected flag identities.** The `HasLocalPlayer == 0` leaf
  is *precisely* the dedicated-server leaf — a host with no local player ship. That is only
  coherent if `0x0097FA88` means `HasLocalPlayer`, exactly as the 2026-05-28 cascade concluded.
  This is an independent structural confirmation from a function that had nothing to do with that
  investigation.
- The prior doc's bottom line — "in a typical dedicated game the base cooldown is 0.50 s per
  pair" — **happens to survive**, but for entirely different reasons than it gave. Dedicated
  server, `FAA2` set, 3+ players ⇒ 0.50 s, with MP scaling armed.

## The distance ladder                                  [corrected — C5, C6]

After the base cooldown is chosen, the limiter looks up the other object (via `FUN_005AB5A0`
against the global object hash at `DAT_0099A67C`) and scales.

```
other = GetObjectByID(record.otherID)

if other == NULL:
    cooldown = 1.0                              # unknown object: once per second

else:
    # ── the REAL targeting check (C9) ──
    if other.GetTarget() == this  or  other == this:
        <skip ALL scaling — use the raw base cooldown>

    # ── undocumented hard rejection ──
    if other.set != this.set:
        return REJECT                           # different game Sets never collide

    distance = |worldPos(other) - worldPos(this)|      # true sqrt, not squared

    if W8 == 0 and (IsHost == 0 or FAA2 == 0):  # ── LOOSE ladder ──
        distance <  170   ->  cooldown unchanged
        170 .. 228        ->  cooldown x 2
        228 .. 343        ->  cooldown x 5
        distance >= 343   ->  cooldown = 1.0            # CLAMP, not a block
    else:                                        # ── TIGHT ladder ──
        distance <  114   ->  cooldown unchanged
        114 .. 170        ->  cooldown x 2
        distance >= 170   ->  cooldown = 1.0            # CLAMP, not a block

    if mpScaling:
        cooldown = min(cooldown x 1.333, 1.0)
```

### C6 — "BLOCKED (FLT_MAX)" is wrong                   [HIGH]

The prior doc's distance table marked the far bands **BLOCKED (FLT_MAX)** and stated flatly:
*"Ships at ≥343 game units apart are completely blocked from generating collision events."*

They are not. The cooldown is set to **1.0 second** — a **ceiling**, not a block. Distant pairs
still collide; they are simply limited to at most one event per second. `1.0` is the clamp value
(the prior doc called it an "anchor / unblocked multiplier", which is not a thing).

This matters for OpenBC: a clean-room implementation that blocks distant pairs outright will drop
collisions the stock game allows — including, notably, high-speed pass-throughs where two ships
close hundreds of units within a single tick.

### C5 — the loose ladder starts at 170, not 114

The prior doc's *body* table used 114/228/343 for the non-camera ladder while its own *evidence*
block said 170/228/343. The body was wrong. **114 belongs only to the tight ladder.**

### C7, C8, C9 — the 1.333 multiplier and the real targeting mechanic

Three separate errors converged here in the prior doc.

- **C7** — The multiplier is applied **once and then clamped to 1.0**. The prior doc's pseudocode
  applied it, then conditionally applied it *again*.
- **C8** — Its guard is an **MP-scaling** flag, set only in the multiplayer-host cooldown branches
  above. The prior doc called it a "targeting relationship" flag. It has nothing to do with
  targeting.
- **C9** — **The real targeting check is something else entirely, and the prior doc missed it.**
  `FUN_005AE170` is `Ship::GetTarget` (it resolves the target ID at `ship+0x21C` against the Set at
  `ship+0x20`). The limiter calls it **on the other ship** and asks: *is the other ship targeting
  me?* If so, **all distance and MP scaling is skipped** and the raw base cooldown applies.

  So targeting is a **bonus, not a penalty**. A ship that has you locked up gets to collide with
  you at the full base rate regardless of range. Read as design intent, that is exactly right:
  the ships that are deliberately engaging each other are the ones whose collisions matter, and
  the ladder exists to suppress incidental grinding between ships that are merely near each other.

### Undocumented: the same-Set rejection

If the two objects belong to different game Sets, the limiter rejects outright. New this pass.

## Distance and cooldown constants                      [downgraded — C13]

All **values** are confirmed as inline literals in the decompiled code. The **`DAT_` addresses are
not verifiable from this corpus** — Ghidra inlined every float and never printed the symbols. The
prior doc marked them "byte-confirmed"; that confidence came from a raw byte-read pass, not from
the decompile, and should be re-anchored in Ghidra before being cited.

| Address (unverified here) | Value | Role |
|---------|-------|------|
| 0x008942A4 | 114.0 | near threshold (tight ladder only) |
| 0x00892004 | 170.0 | loose-ladder near threshold / tight-ladder far threshold |
| 0x008942AC | 228.0 | loose-ladder medium threshold |
| 0x008942A8 | 343.0 | loose-ladder far threshold |
| 0x0088BD58 | 5.0 | multiplier for the 228–343 band |
| 0x008942A0 | 1.333… | MP-scaling multiplier (applied once, then clamped) |
| 0x00888860 | 1.0 | **the cooldown clamp** (not an "anchor multiplier") |
| — | 0.1 | minimum / default cooldown |
| — | 0.125 | 5+ players |
| — | 0.167 | ~1/6 s |
| — | 0.25 | client, 4+ players |
| — | 0.50 | MP host/dedicated, 3+ players |

## Headless NULL-dereference risk                       [new]

The decision tree reads the byte at `MainWindow(8) + 0xB4` **without a null check** on the result
of `TopWindow::FindMainWindowByID(8)`. On a dedicated server with no MainWindow #8 instantiated,
that is a read through a null pointer → access violation.

This project's headless server currently never reaches the rate limiter (see C2), so the bug is
latent. It becomes live the moment server-side collision recomputation is wired up. Any OpenBC
dedicated server, and any attempt here to make the stock limiter run headless, needs either a
real MainWindow #8 or a guard.

## Call chain                                           [corrected — C10]

The prior doc's headline "C1" correction rewrote the call chain — and got the central edge
backwards.

**It claimed** that `FUN_005A88E0` is `PhysicsObjectClass::CheckCollision`, the *outer entry*,
which calls `FUN_005A8810` (the type dispatcher).

**The truth is the reverse.** `FUN_005A8810` **is** the dispatcher, and it **calls**
`FUN_005A88E0` as one of three leaf handlers — the one for class **0x8007** (generic physics
objects). Ships are class **0x8125** and route to `FUN_005A61C0`; they **never reach**
`FUN_005A88E0` at all.

```
ProximityManager::Update            0x005A83A0    (per frame)
  └── ProcessOverlapPairs           0x005A8740    (walks the pair list at PM+0x0C)
        └── DispatchCollisionByType 0x005A8810
              ├── class 0x8125 →    0x005A61C0    ship / damageable narrow phase
              │                       └── event    0x005A63A0
              ├── class 0x8009 →    0x00579010    torpedo
              └── class 0x8007 →    0x005A88E0    generic physics object
```

Confirmed independently by two audit passes and consistent with
[collision-detection-system.md](collision-detection-system.md).

### Where the rate limiter actually sits

Honestly: **not established.** `FUN_005A22A0` is a virtual (reached through a vtable slot), and it
has **zero textual callers anywhere in the corpus** — which, given the corpus's 4,170 unpromoted
code blocks, is exactly what you would expect and tells us nothing.

The prior doc claimed the caller is an unpromoted wrapper at ~`0x005A26D0` that tests the return
value and bails on false. That address is **still unpromoted** in the refreshed dump (the function
list jumps straight from `0x005A22A0` to `0x005A36F0`), so the claim can be neither confirmed nor
refuted here. It came from a raw-disassembly pass; it is plausible and nothing contradicts it.
**Treat it as unverified rather than established**, and do not build an OpenBC call graph on it
without a Ghidra re-check.

### Clar4 resolved — and the function was misidentified

The prior doc described a function at `0x005AF890` that begins by reading `0x0097FA89`, casts to
Ship, and checks `IsLocalPlayerShip`, and debated whether that byte was `IsHost` or `GameLive_MP`.

Two answers:

1. **The byte is `GameLive`** (`0x0097FA89`), per CLAUDE.md's corrected table. Independent
   corroboration: `FUN_005AE140` (`IsPlayerControlled`) uses the *same byte* to choose between an
   MP local-player test and an SP one — coherent only if it means "is a live MP game running".
   **The pending cascade is resolved; the prior doc's conclusion was right.**
2. **But the function was misidentified.** `0x005AF890` is *not promoted* in the corpus, and the
   body described — the `CastToShip` / `IsPlayerControlled` / collision-enabled-byte call set — is
   precisely `FUN_005A88E0`'s. The prior doc's byte-walk almost certainly landed on the wrong
   address and described the physics handler. Its companion claims (`FUN_005AF7D0` /
   `FUN_005AF830` as "damage sub-vtable" siblings) do not hold either — those two are unrelated
   flag-toggling wrappers around `FUN_00594440` / `FUN_005945B0`.

## Vtable anchors — all unverifiable here               [C11]

**The decompiled corpus contains no vtable byte data.** Every slot claim below is carried over
from a prior raw-disassembly pass and **cannot be checked against `reference/decompiled/`**. They
are recorded for continuity, not as evidence.

| Claim | Status |
|-------|--------|
| Rate limiter at Ship vtable **+0x13C** = 0x005A22A0 | unverifiable here; plausible |
| Ship vtable **+0x148** = 0x005A38C0 (identity-compare stub) | unverifiable; `0x005A38C0` is not promoted in the corpus |
| Ship vtable **+0x150** = 0x005A3900 (no-op stub) | `FUN_005A3900` **is** confirmed a bare immediate-return; the *slot* is unverifiable |
| "Ship main vtable = 0x00894128" | **likely WRONG (C11)** — 0x00894128 belongs to a base class (size 0x108, ctor 0x0059FD60). The **Ship** vtable is **0x00894340** (ctor `FUN_005ABDC0`). Ship *inherits* the rate limiter. |
| "Ship damage sub-vtable at 0x00894488" | unverifiable, and two of its four listed entries are misattributed (C12) |

## Corpus Limits

See [collision-detection-system.md § Corpus Limits](collision-detection-system.md). In short:
`reference/decompiled/` omits 4,170 pointer-referenced code blocks and all vtable data. Virtuals
and event handlers show **zero callers** even when they certainly run. In this doc that affects
`FUN_005A22A0` (no callers), `0x005A26D0`, `0x005AF890` and `0x005A38C0` (not promoted), and every
vtable slot claim. **"Not found" is not "does not exist."**

## Open Questions

- **OQ-A** — What is written back into `lastTime` on a successful pass. Ghidra's FPU rendering is
  corrupted at that store. **Promotion path**: raw disassembly of the write.
- **OQ-B** — Confirm the rate limiter's caller (the alleged wrapper at ~`0x005A26D0`) and its
  vtable slot, in Ghidra. Until then the call chain into this function is unestablished.
- **OQ-C** — The purpose of the second embedded hash table at `ship+0xF4..+0x100`.
- **OQ-D** — The name and meaning of `Set::vtable[+0x50]`, the source of `ship+0xEC`. Structurally
  it is a per-Set boolean; "collisions enabled for this Set" is the natural reading but is not
  proven.
- **OQ-E** — What *actually* caused the headless collision storm, now that C2 has ruled out the
  `ship+0xEC` explanation. Leading hypothesis: the server never runs this gate and relays client
  `CollisionEffect` packets unvalidated.

*(The prior doc's OQ1 — the `ship+0xEC` write site — is **closed**.)*

## Related Documents

- [collision-detection-system.md](collision-detection-system.md) — the ProximityManager broad phase that feeds pairs toward this gate; also the corrected dispatch topology
- [collision-shield-interaction.md](collision-shield-interaction.md) — what happens after a collision is accepted: subsystem damage distribution
