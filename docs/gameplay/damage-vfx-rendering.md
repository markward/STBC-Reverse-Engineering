> [docs](../README.md) / [gameplay](README.md) / damage-vfx-rendering.md

---
title: Ship Damage VFX and Destructible Geometry
type: reference + explanation
audience: re-engineer
validated: 2026-07-14
methodology: FUNCTION_DOC_WORKFLOW_V5 (live Ghidra MCP, 6 agents, adversarial adjudication pass)
binary:
  name: stbc.exe
  size: 6182400
  base: 0x00400000
status: verified
evidence:
  - claim: "BC's visible ship damage is NOT a decal system. Damage volumes carve a 3-D voxel occupancy grid; triangles whose vertices fall in carved voxels are degenerated out of the hull mesh; the mesh is re-partitioned into connected components; and components that become disconnected are spawned as free-floating physics debris objects."
    address: 0x004BEFA0
    function: DamageGrid_RebuildFromQueue_INV
    confidence: high
    note: "Independently derived by two agents from different evidence bases (live Ghidra disassembly; decompiled corpus + NI 3.1 engine reasoning). The 0x38-byte volume, the per-chunk queue, the voxel rasterizer, the component split, and the debris spawner form one chain."
  - claim: "OQ2 CLOSED. The weapon-vs-shield absorption routine is ShipClass::ApplyWeaponHit (0x005AED90), and the bHitHull resolver is its sibling ShipClass::TestHit (0x005AE730). Both are .rdata-vtable-only bodies with no Ghidra function object and zero xrefs, which is why six weeks of corpus greps found nothing."
    address: 0x005AED90
    function: ShipClass_ApplyWeaponHit_INV
    confidence: high
    note: "damage-system.md OQ2 guessed the routine lived at 0x0056AE30-0x0056B830. That gap is a real Ghidra hole but is unrelated. Recovered by raw capstone disassembly of the PE. The two sit at consecutive vtable slots (base 0x00893EC8/0xECC; ShipClass override 0x00894480/0x484) -- the derived class overrides the base pair in place."
  - claim: "The shipped weapon-vs-shield model: a facing at >=60% absorbs 100%. Below 60% it leaks, ramping linearly to 60% pass-through at 10%. Below 10% the facing is not ray-tested at all -- the shot passes through to hull geometry."
    address: 0x005AED90
    function: ShipClass_ApplyWeaponHit_INV
    confidence: high
    note: "Leak fraction V: P<=0.1 -> V=0.6; P>=0.6 -> V=0.0; else V = 0.6*(1 - 2*(P-0.1)). Constants byte-verified in the PE: 0x0088BF28=0.1, 0x0088CB60=0.6, 0x00888860=1.0. Facing energy at shield+0xA8+i*4, facing percentage at shield+0xC0+i*4."
  - claim: "The weapon path drains shield facings via ShieldClass::SetCurShields (0x0056A5C0). The claim in damage-system.md and shield-system.md that splash damage is 'the only shield drain in the corpus' is RETRACTED."
    address: 0x0056A5C0
    function: ShieldClass::SetCurShields
    confidence: high
    note: "Called from 0x005AEF75 inside ApplyWeaponHit, gated on (IsHost || !GameLive). Two different shield models ship side by side: weapons pick ONE facing by dominant axis with a leak ramp; splash splits evenly across all six with a damage/6 cap per facing."
  - claim: "Six shield facings, selected by the DOMINANT SIGNED AXIS of the hit point in ship-LOCAL space. The shipped map is +Y->0 FRONT, -Y->1 REAR, +Z->2 TOP, -Z->3 BOTTOM, -X->4 LEFT, +X->5 RIGHT. There is no soft blending between facings."
    address: 0x0056A8D0
    function: ShieldClass::GetFacingFromPoint
    confidence: high
    note: "CORRECTED within this same 2026-07-14 audit. An earlier pass of this doc published '+X->0, +Y->2, +Z->5, -X->1, -Y->3, -Z->4' -- the right six return values attached to the WRONG axes. The function's temp array at ESP+4 is built as {y, z, x}, not {x, y, z} (0x0056A8DA-0x0056A8EA), so reading it as {x,y,z} cyclically relabels every facing. Constant names are SHIPPED (App.py 6329-6336: FRONT/REAR/TOP/BOTTOM/LEFT/RIGHT_SHIELDS, NO_SHIELD=-1). Sanity check that kills the bad permutation outright: sovereign.py sets FRONT=11000, REAR/LEFT/RIGHT=5500 -- under the wrong map index 0 would be +X, putting the Sovereign's strongest facing on its starboard flank and 5500 forward."
  - claim: "The shield bubble is a runtime-tessellated spherical-cap mesh on an ellipsoid, textured with data/sphere.tga, with per-vertex alpha RE-RANDOMIZED EVERY FRAME over a hardcoded 3.0s linear fade. That per-frame randomization is the crackling look."
    address: 0x004EA3E0
    function: ShieldGlowPatch_Update_INV
    confidence: high
    note: "alpha_v = rand() * (1/32767) * (1 - age/3.0) * glowColor.a, rewritten for every vertex every frame. Fade constant 3.0 is hardcoded at 0x0088D658; 1/32767 = 0x00888DBC. ShieldClass::GetShieldGlowDecay (shieldProp+0x5C) exists in SWIG but has no recovered C++ reader -- see OQ-A."
  - claim: "OQ3 CLOSED. ship+0x140 is written at 0x00591AEA inside RemoveVisibleDamage (0x005918F0). It is an NiAVObject -- the rebuilt damage-model root -- and it is non-NULL ONLY if the model has a damage template."
    address: 0x00591AEA
    function: DamageableObject::RemoveVisibleDamage
    confidence: high
    note: "Ghidra renders the write as param_1[0x50] (int-array index), which is why offset greps for '+0x140' missed it. SetModelName (0x00591B60) sets it only in the FUN_004526D0(name) != 0 branch."
  - claim: "NiAVObject+0x94 is the world SCALE, not the bounding radius. The world bound is a separate NiBound at +0x1C (centre +0x1C..+0x24, radius +0x28). Subsystem positions at +0x78 and damage-volume centres are plain MODEL-LOCAL units, normalized by nothing."
    address: 0x0056C7B0
    function: ShipSubsystem::GetWorldLocation
    confidence: high
    note: "MAJOR CORRECTION to damage-system.md. world = R*(s*local) + t, with s a single float at +0x94 scaling all three components. Confirmed five ways, incl. NiNode vtable slot +0x34 = GetWorldBound() = 'lea eax,[ecx+0x1C]; ret' (0x004341C0), and swig_GetClonedModelRadius reading +0x0C of that result."
  - claim: "The HP sphere collector never calls GetWorldLocation and performs no normalization. Its test is dist^2(hitPoint, subsys+0x78) < (property+0x44 + damageRadius)^2, and it UNCONDITIONALLY APPENDS THE HULL regardless of distance. That -- not a radius bonus that 'swallows every subsystem' -- is why every collision hurts."
    address: 0x005AEB90
    function: Ship__CollectSubsystemsNearPoint (per-subsystem test)
    confidence: high
    note: "Kills damage-system.md's boxed 'added 2026-07-14' claim. The 1.5 passed by the collision handler is a model-unit bonus added to each subsystem's own hardpoint radius; on a ship hundreds of units long it swallows essentially nothing."
  - claim: "The 5-15s death explosion lifetime is rolled inside the COSMETICS script (Effects.ObjectExploding), and Ship::Destroyed reads it back into the death event. A dedicated server that stubs the script out leaves LifeTime unset, so ships never expire and the transmitted lifetime is garbage."
    address: 0x005AC250
    function: ShipClass::RunDeathScript
    confidence: high
    note: "SHIPPED name (swig_ShipClass_RunDeathScript 0x00609A50). Called at 0x005AFEF6, BEFORE Ship::Destroyed copies ship+0x14C into event+0x2C. Default script is Effects.ObjectExploding; overridable per-ship via SetDeathScript (ship+0x2F4) -- a shipped mod hook."
  - claim: "A wounded-but-alive ship spawns NO persistent fire, smoke, or sparks. No C++ or Python path reads subsystem condition (+0x30 / +0x34) to spawn an effect. What a damaged hull shows is the cumulative carved geometry -- a function of WHERE it was shot, never of how hurt it is."
    address: 0x0056C470
    function: ShipSubsystem::SetCondition
    confidence: high
    note: "SetCondition is the sole condition writer and spawns no effect. All 7 C++ call sites into Effects.py are transient and event-triggered. Longest-lived emitter on a live ship is a ~10.3s smoke jet from a single weapon hit, spawned at 20-30% probability."
  - claim: "The ENTIRE carve/split/debris chain is gated off in a live multiplayer game (GameLive != 0), at three independent sites. Volume creation and enqueue are NOT gated -- so in live MP volumes accumulate with nothing draining them. Bounded per-life; reset by RemoveVisibleDamage on respawn."
    address: 0x00592960
    function: DamageableObject_RefreshIncremental_INV
    confidence: high
    note: "Gates verified at 0x00592580 (debris spawn), 0x00592960 (refresh), 0x00593F30 (job scheduler). Destructible mesh damage and debris are effectively SINGLE-PLAYER-ONLY in stock BC. Rests on CLAUDE.md's cascade-verified 0x0097FA89 == GameLive; if that polarity is wrong this section inverts."
  - claim: "The carver never bumps the NiGeometryData vertex-buffer revision stamp (+0x32) -- and this is NOT a bug. The carve mutates only the INDEX list (degenerating removed triangles to idx[1]=idx[2]=idx[0]); vertices are untouched. BC draws via IDirect3DDevice7::DrawIndexedPrimitiveVB, which takes indices from system memory on every call."
    address: 0x004C2F80
    function: null
    confidence: high
    note: "Zero revision-bumps across 2,352 functions within 3 call hops of the carve module. Draw call is 'call [edx+0x80]' at 0x007C41F6 = DX7 vtable slot 32. Only vertices live in the VB, so index mutation needs no invalidation. Damaged ships render damaged."
  - claim: "Cloning is MANDATORY, not an optimization. NiTriShapeData is shared across ship instances by design, and the D3D7 vertex-buffer cache is keyed on the NiGeometryData -- so carving shared data would carve every ship of that class simultaneously and force a repack of the shared VB on every hit."
    address: 0x004B1550
    function: DamageMesh_CloneGeometryPiece_INV
    confidence: high
    note: "A cloned piece inherits the damage that intersects it: the clone walks the source's DamageVolume array and re-enqueues every volume whose AABB overlaps the piece, so carved holes stay carved. Corollary: a damaged ship no longer shares a vertex buffer with its undamaged siblings."
  - claim: "'Glow alpha maps' are texture stages on an NiMultiTextureProperty (ms_RTTI 0x009A2268) -- the self-illumination pass for windows and nacelle glow. DisableGlowAlphaMaps frees the map buffer recursively down the subtree, and is called on every newly spawned debris chunk."
    address: 0x005942D0
    function: DamageableObject::DisableGlowAlphaMaps
    confidence: high
    note: "SHIPPED name (swig 0x00608A50). RTTI class names recovered from the ctor pattern, NOT from the contaminated merged Ni* symbols -- the ms_RTTI globals live in uninitialized .data and read as zeroes from the file. A torn-off hull fragment must stop rendering lit windows."
  - claim: "DamageableObject's model root (+0x1C) must be an NiLODNode (ms_RTTI 0x009A21B0), and the damage system keeps a SEPARATE damage context per LOD level. +0x18 (scene NiNode parent) and +0x1C (model root child) are distinct fields."
    address: 0x00430B70
    function: ObjectClass::SetModel
    confidence: high
    note: "SetModel reads the old model at +0x1C and calls DetachChild on +0x18. RefreshIncremental reads lodNode+0xE8 as the current LOD index and refreshes that LOD's handler plus its neighbours as budget allows."
  - claim: "Visible damage runs as a DEADLINE-BUDGETED background job. A task pump derives a per-frame deadline from a 16-entry rolling frame-time ring, passes it to each job, and the damage job reschedules ITSELF into a different priority bucket when it runs out of budget."
    address: 0x0046F420
    function: TaskPump_RunBudgeted_INV
    confidence: high
    note: "This is why the creation side looked so indirect. The 'mode tag' that ScheduleRefreshJob compares against is the scheduler bucket ID; the release-then-realloc is the job migrating between buckets."
companions:
  - docs/gameplay/damage-system.md
  - docs/gameplay/shield-system.md
  - docs/gameplay/hull-subsystem.md
  - docs/gameplay/weapon-firing-mechanics.md
  - docs/engine/renderer-function-map.md
  - docs/networking/ship-death-lifecycle.md
  - docs/protocol/cf16-explosion-encoding.md
---

> [!IMPORTANT]
> **This document owns the *rendering and cosmetic* half of ship damage.** Its sibling
> [damage-system.md](damage-system.md) owns the *HP* half — subsystem condition, the damage
> pipeline, and what kills a ship. The two systems share entry points and were fused in pre-2026-07-13
> documentation; they are separate here on purpose.
>
> **Read this first if you are about to trust anything about visible damage**, because the headline
> is that the system does far more than the old docs said, and one of the things it does is
> **delete triangles from the hull mesh and spawn the severed pieces as physics objects.**

# Ship Damage VFX and Destructible Geometry

Reverse-engineered from `stbc.exe` via live Ghidra MCP, raw PE disassembly (for the bodies Ghidra
never objectified), the SWIG binding surface, and the shipped Python scripts. Six agents, plus an
adversarial adjudication pass that overturned findings from two of them. Addresses are absolute
(image base 0x00400000).

> [!CAUTION]
> **Name provenance.** Names marked **SHIPPED** are recovered from the SWIG export table or from
> literal strings in the binary — they are ground truth. Names marked **INVENTED** are descriptive
> labels created by this audit; they are semantically accurate but **are not in the binary**, and
> must never be cited as recovered symbols. Where a name was applied to the live Ghidra database it
> carries an `_INV` suffix precisely so that this distinction survives contact with the DB.
>
> Do **not** trust any `Ni*` class-method name in the merged Ghidra symbols — see
> [renderer-function-map.md § 11](../engine/renderer-function-map.md). Every `Ni*` identification in
> this document was derived from RTTI/vtable bytes, not from a symbol name.

---

## The one-paragraph version

A weapon hit is resolved by a pair of `ShipClass` virtuals — `TestHit` ray-tests a **shield
ellipsoid**, and `ApplyWeaponHit` runs the **shield leak model** and hands the remainder to HP. Both
then post a `WeaponHitEvent`, and everything downstream of that event is cosmetic: a
**shield bubble** (a tessellated spherical cap with per-frame randomized vertex alpha), Python
particle effects, and a **damage volume** — a sphere in model-local space. Damage volumes do not draw
anything. They are queued against a **voxel occupancy grid** attached to the ship's cloned mesh, and
when the grid is later drained the engine **carves triangles out of the hull**, re-partitions the mesh
into connected components, and **spawns every severed component larger than nine elements as a
free-floating debris object with a random ejection impulse and proportional mass**. The whole carve
runs as a deadline-budgeted background job — and it is **switched off entirely in live multiplayer**.

---

# Part 1 — Impact VFX: what happens when a shot lands

## 1.1 The resolver pair (OQ2, closed)

`damage-system.md` carried an open question for six weeks: the weapon-vs-shield absorption routine
was nowhere in `reference/decompiled/`, and neither was whatever set the `bHitHull` byte. It guessed
the code lived in a gap around `0x0056AE30–0x0056B830`.

**The guess was wrong, and the reason the greps failed is structural.** Both functions are
`.rdata`-vtable-only bodies: Ghidra never created a function object for either, so they have **no
name, no decompilation, and zero xrefs**. They are invisible to every text search over the corpus.
They were recovered by raw disassembly of the PE.

| Slot | `DamageableObject` (base) | `ShipClass` (override) | Role |
|---|---|---|---|
| vt `0x00893EC8` / `0x00894480` | `0x00594310` | **`0x005AE730`** | **TestHit** — shield ellipsoid ray test, else hull geometry |
| vt `0x00893ECC` / `0x00894484` | `0x00594430` | **`0x005AED90`** | **ApplyWeaponHit** — shield absorption, HP, fires the event |

They sit at **consecutive vtable slots**, and the derived class overrides the base pair in place —
which independently corroborates the pairing without reading an instruction. The base
`ApplyWeaponHit` (`0x00594430`) is a four-instruction stub: `*pDamage = 0; return TRUE;` — a
non-Ship `DamageableObject` eats all weapon damage and takes none.

## 1.2 The shield model — recovered

`ShipClass::TestHit` transforms the weapon ray into **ellipsoid-normalized space** and ray-tests a
unit sphere. On a hit, `ShieldClass::GetFacingFromPoint` (`0x0056A8D0`) takes the **dominant signed
axis** of the hit point *in ship-local space* and maps it to a facing index.

BC's model convention (proven from shipped hardpoints, not inferred: Sovereign's forward torpedoes
sit at `y = +0.700`, aft at `y = −0.650`; port impulse at `x = −0.600`; dorsal phaser above ventral
in `z`) is **+Y = fore, +Z = dorsal, +X = starboard** — right-handed. Which gives:

| idx | axis | **shipped constant** | plain English |
|---|---|---|---|
| 0 | **+Y** | `FRONT_SHIELDS` | fore |
| 1 | **−Y** | `REAR_SHIELDS` | aft |
| 2 | **+Z** | `TOP_SHIELDS` | dorsal |
| 3 | **−Z** | `BOTTOM_SHIELDS` | ventral |
| 4 | **−X** | `LEFT_SHIELDS` | port |
| 5 | **+X** | `RIGHT_SHIELDS` | starboard |

Plus `NO_SHIELD = −1` and `NUM_SHIELDS = 6`. Names are **SHIPPED** (`App.py` 6329–6336, backed by
literal strings in `.rdata`). The pairing is `(0,1) = ±Y`, `(2,3) = ±Z`, `(4,5) = ∓X` — adjacent
opposites, which `SSDiag.py` mirrors when it prints "front/rear, top/bottom, left/right".

**Six facings, hard axis selection, no blending.** The chosen index is cached at `ship+0x240`
(`-1` means "hull hit").

> [!CAUTION]
> **Do not read the function's temp array as `{x,y,z}`.** It is built as **`{y, z, x}`**
> (`0x0056A8DA–0x0056A8EA`), and the two scan loops walk `+y, +z, +x` then `−y, −z, −x`. An earlier
> pass of *this document* got the right six return values attached to the wrong axes by making
> exactly that mistake — a clean cyclic relabel that survives casual review because the numbers all
> look correct. The shipped data is the cheapest oracle: `sovereign.py` sets `FRONT = 11000` and
> `REAR/LEFT/RIGHT = 5500`, so any permutation that does not put the strongest facing on **+Y** is
> wrong on its face.

> [!NOTE]
> **Shipped defect — `ShieldClass::GetOppositeShield` (`0x0056AAD0`) is broken.** Its entire body is
> `MOV EAX,[ESP+4]; DEC EAX; RET 4` — it returns `i − 1` where it must return `i ^ 1`. Correct only
> for odd indices; `FRONT (0)` returns `−1` (`NO_SHIELD`), `TOP (2)` returns `REAR`, `LEFT (4)`
> returns `BOTTOM`. It has **no C++ caller and no shipped script calls it**, so it is inert in stock
> BC — but do not use it as a pairing oracle, and OpenBC should not replicate the bug silently.

> [!WARNING]
> **Two different facing enums ship, and they disagree.** `CharacterClass.EST_TRANSFER_POWER_SHIELDS_{FORE,
> AFT, PORT, STARBOARD, DORSAL, VENTRAL}` (`App.py` 4672–4677) is the *bridge-crew power-transfer*
> command set. Its declaration order puts port/starboard **before** dorsal/ventral — the opposite
> grouping to the shield enum above. **Its ordinals are not shield facing indices.**

The shield ellipsoid itself is computed once (`0x005ABAC0`, INVENTED name) from the model's AABB
half-extents scaled by **√3** — radii at `ship+0x24C..0x254`, centre at `ship+0x258..0x260`.

`ShipClass::ApplyWeaponHit` then runs the leak model. All four constants byte-verified in the PE:

```
P = shield->pct[i]                        # shield+0xC0 + i*4  (SingleShieldPercentage, SWIG-confirmed)

if   P <= 0.1:  V = 0.6                   # 0x0088BF28 = 0.1,  0x0088CB60 = 0.6
elif P >= 0.6:  V = 0.0
else:           V = 0.6 * (1 - 2*(P - 0.1))

newFacing = cur - (1 - V) * damage        # cur = shield->facing[i]  (shield+0xA8 + i*4)
passthru  =            V  * damage
if newFacing < 0:  passthru += -newFacing;  newFacing = 0

if IsHost or not GameLive:
    ShieldClass::SetCurShields(S, i, newFacing)     # 0x0056A5C0 — SHIPPED
    # ... and the pass-through goes to TakeWeaponDamage (0x005AF630)
```

So the shipped behaviour is:

| Facing charge | Hit test | Absorption | Bubble |
|---|---|---|---|
| **≥ 60%** | shield hit | **absorbs 100%** | bright |
| **10 – 60%** | shield hit | leaks, ramping to 60% pass-through | dim |
| **< 10%** | **not tested at all — ray falls through to hull geometry** | full damage to hull/subsystems | **none**, and existing patches facing that way are culled |

That bottom row is the shipped *"shields are down"* tell. A collapsed facing is not a shield that
absorbs zero — **the ellipsoid is not even ray-tested there**, so the shot goes straight to hull
geometry, `Effects.PhaserHullHit` fires, and scorch geometry starts appearing. The visual progression
(bright bubble → dim bubble → no bubble, hull scorching) is a direct readout of facing charge.

> [!WARNING]
> **This retracts a claim in both [damage-system.md](damage-system.md) and
> [shield-system.md](shield-system.md):** that splash damage is *"the only place in the corpus that
> drains shield facings"*. The weapon path drains them too, via `SetCurShields` at `0x005AEF75`. The
> old claim was true **of the corpus** — because the function that does it has no Ghidra function
> object and therefore does not appear in the corpus at all. It was never true of the game.
>
> **Two completely different shield models ship side by side:**
> - **Weapons** — one facing, chosen by dominant axis, leak ramp.
> - **Splash** — all six facings, each absorbing up to `damage/6`, direction irrelevant.

Both authority gates (`IsHost || !GameLive`) guard **only** `SetCurShields` and `TakeWeaponDamage`.
The `WeaponHitEvent` is posted **unconditionally** — on host, client, *and dedicated server*. That is
the root of the headless waste catalogued in Part 6.

## 1.3 WeaponHitEvent — the real field names

Class name `WeaponHitEvent` is SHIPPED. Its SWIG accessors give the real names, and two of the
labels in `damage-system.md` are wrong:

| Off | **Shipped name** | Note |
|---|---|---|
| `+0x2C` | **`WeaponType`** | 0 = phaser, 1 = torpedo, 2 = other |
| `+0x30` | **`ObjectHitNormal`** | *not* "direction" — a surface normal |
| `+0x3C` | **`ObjectHitPoint`** | object-local |
| `+0x48` | **`WeaponInstanceID`** | |
| `+0x4C` | **`Radius`** | drives every downstream effect's size |
| `+0x50` | **`Condition`** | the **hit facing's** remaining fraction, or the hull's condition % — *not* the ship's condition |
| `+0x54` | **`Damage`** | |
| `+0x58` | **`bHullHit`** | BYTE, set by the resolver |
| `+0x5C` | **`FiringPlayerID`** | written only when `GameLive && IsHost` |

`sizeof = 0x60`, ctor `0x00595500`, called **only** from inside `ApplyWeaponHit`.

## 1.4 WeaponHitHandler (0x005AF010) — SHIPPED name, applies zero HP

Registered by the literal string `"ShipClass::WeaponHitHandler"` at `0x005AB6A0`. It is a pure
visual/audio responder:

```
if not ev->bHullHit:                       # ---- SHIELD ----
    ShowShieldGlow(ev)                     # 0x005AF160  — the bubble
    if ev->WeaponType == 1:                # torpedoes ONLY
        if ev->Damage == torpedo[+0x144]:  # full-strength hit only
            Python: Effects.TorpedoShieldHit
else:                                      # ---- HULL ----
    if ev->WeaponType == 0:  Python: Effects.PhaserHullHit
    if ev->WeaponType == 1:  Python: Effects.TorpedoHullHit
    SpawnHitScorch(ev)                     # 0x005AF420 -> DoDamage
```

Three shipped quirks worth recording:

- **There is no `PhaserShieldHit`.** A phaser on shields produces the bubble and *nothing else* — no
  particle effect, no sound. Only torpedoes get a shield-impact explosion. (Confirmed both ways: the
  C++ branch tests `WeaponType == 1`, and `Effects.py` defines exactly three hit handlers.)
- **`WeaponType == 2` gets nothing at all** on a hull hit — no Python effect, and `SpawnHitScorch`
  also gates on type 0 or 1. **Pulse weapons leave no scorch and no impact effect.**
- The torpedo-shield effect is gated on `ev->Damage == torpedo[+0x144]`, i.e. only the *full-strength*
  hit raises it.

`SpawnHitScorch` (`0x005AF420`) is confirmed exactly as `damage-system.md` describes — phaser/torpedo
only, **2× the event radius**, **0.5× the event damage as strength** (`0x008887A8 = 0.5`) — with one
correction: the vector it passes is `ev+0x3C` (**`ObjectHitPoint`**), not `ev+0x30`.

## 1.5 The shield bubble — how it actually renders

It is **not** a shader, **not** a decal, and **not** an animated texture. It is a runtime-tessellated
**spherical-cap mesh** riding on the shield ellipsoid, textured with **`data/sphere.tga`**.

**`ShieldGlowNode`** (INVENTED name) — `: NiNode`, vtable `0x0088D65C`, `sizeof 0x104`, lazily created
on first hit and cached at `ship+0x244`. It has **no NiRTTI of its own** (slot 0 returns `NiNode`'s
`ms_RTTI`), so it is an unnamed game class, not an NI class.

**`ShieldGlowPatch`** (INVENTED name) — `: NiEnvMappedTriShape` (the env-mapping is the shimmer),
vtable `0x0088D70C`, `NiAlloc(0x108)`. One patch per impact *direction*: `AddImpact` walks the
existing children looking for one whose direction has **`dot > 0.9`** with the new hit and
**re-triggers it** rather than allocating. Patches are pooled and **never destroyed** — a ship
converges on ~30–40 of them.

Tessellation is LOD'd off the global effect-quality level (`0x008E0D14`): **64 / 96 / 128 / 256 / 512**
subdivisions for LOWEST…HIGHEST.

The per-frame update (`0x004EA3E0`) is the interesting part:

```
age = now - patch->hitTime                       # +0xE4
if age >= 3.0:  SetAppCulled(true);  return      # 0x0088D658 = 3.0 — hidden, NOT deleted

alpha = (1 - age/3.0) * glowColor.a
for each vertex v:
    v.color.a = rand() * (1/32767) * alpha       # 0x00888DBC = 1/RAND_MAX
modelData->revisionID++                          # +0x32 — dirties the vertex buffer
```

**Every frame, the alpha of every vertex of every active patch is re-randomized uniformly.** That is
the crackling/boiling look of the BC shield, and it is a CPU vertex-colour rewrite per frame per
patch — which is why this is on the headless kill list.

The glow *colour* comes from `ShieldClass::GetShieldGlowColor` (SHIPPED, `0x005AF3B0`), scaled by
`ev->Condition` — so the bubble literally dims in proportion to the facing's remaining charge. Note
`ShowShieldGlow` returns early with **no bubble at all** when `Condition <= 0.1`.

## 1.6 The particle layer is Python

Everything except the bubble and the scorch volume is `scripts/Effects.py`, reached via
`TG_CallPythonFunction`. The C++ side never builds a particle.

| | Shield hit | Hull hit |
|---|---|---|
| **Phaser** (0) | bubble **only** | `Effects.PhaserHullHit` — **50% chance of nothing at all**; else 50% chance of an explosion at 2× radius; then at MEDIUM+ quality, 50% sparks / 30% smoke |
| **Torpedo** (1) | bubble + `Effects.TorpedoShieldHit` — explosion at **3× radius**, life 1.25 | `Effects.TorpedoHullHit` — same 3× explosion; at MEDIUM+, 50% sparks / 20% smoke |

A phaser impact flare is a **coin flip**; a torpedo detonation is guaranteed and 1.5× the size. Below
MEDIUM effect quality there are **no sparks and no smoke on hull hits at all**.

The particle classes are TG-side, not NI: `AnimTSParticleController`, `SparkParticleController`,
`ExplosionPlumeController`, all wrapped in `EffectAction` (`0x004DE610`) and sequenced by
`TGSequence`. `AnimTSParticleController` = *Animated **TriShape** Particle Controller* — the renderable
is an `NiAVObject`-derived textured billboard built from a `.tga`, **not** an `NiParticleSystem`.

---

# Part 2 — Destructible geometry: the system that actually deletes hull

This is the part every prior doc got wrong by calling it "scorch decals".

## 2.1 Why it cannot be a decal, and cannot be an alpha punch

Worth stating, because the conclusion is surprising and the negative evidence is what makes it solid:

- **A decal cannot make a hole**, and the code plainly makes holes — per-triangle bit arrays,
  connected-component labelling, debris with mass proportional to element count.
- **NI 3.1 has no render-to-texture** (there is no `NiRendered*` class anywhere in the binary), so a
  dynamic decal atlas is not even buildable.
- **An alpha punch would show you the backfaces** — you would see straight through the ship, because
  backface culling removes the far side of the hull. Carving lets the artists author interior
  geometry that gets revealed instead.

## 2.2 The pipeline

```
AddObjectDamageVolume(x,y,z,radius,strength)   [Python]      -> 0x005941B0
  or  DoDamage(dirLocal, radius, strength)                   -> 0x00594020   builds a 0x38-byte volume
  or  opcode 0x29 (Explosion_Net)               -> calls ProcessDamage DIRECTLY

ProcessDamage                                                -> 0x00593E50
  applies VisibleDamageRadiusModifier   (ship+0x1B8)
  applies VisibleDamageStrengthModifier (ship+0x1BC)
  appends the volume to the ship's master volume list        (ship+0x13C)
  dispatches to each per-LOD damage context                  (ship+0x128, count +0x130)
    |
    +-- geometry path -> 0x004B4B40  bounding-sphere query; MARKS VERTICES in the sphere
    +-- chunk path    -> 0x004BD9F0  AABB overlap; ENQUEUES the volume on that chunk's grid queue
  schedules the deferred refresh job                         (ship+0x1C4)     -> 0x00593F30
                                                                                    |
=================== DEFERRED, deadline-budgeted, GameLive == 0 ONLY =================|
                                                                                    v
TaskPump_RunBudgeted (0x0046F420) -- derives a per-frame deadline from a 16-entry
  rolling frame-time ring, passes it to each job as a double
    -> DamageRefreshJob (0x005927E0)  [no Ghidra function object]
        -> RefreshIncremental (0x00592960)   reads the CURRENT LOD index from the NiLODNode (+0xE8)
            -> DamageGrid_RebuildFromQueue (0x004BEFA0)
                 while (PopVolume(0x004BDAB0))        # pop, convert AABB -> voxel index box
                     CarveVoxelBox(0x004BE1B0)        # triple i/j/k loop, set occupancy bits
            -> CullTrianglesAgainstVoxelGrid (0x004BA250)
                 per triangle: test its 3 vertices against the voxel grid
                 removed -> OR into the deleted-triangle mask
            -> connected-component split (0x004C2F80)
                 degenerate removed triangles IN PLACE: idx[1] = idx[2] = idx[0]
                 rebuild edge lists, re-partition into components
            -> RefreshChunk (0x00592580)
                 the LARGEST component stays as the ship
                 every OTHER component with > 9 elements -> SpawnBreakableComponent
```

**`SpawnBreakableComponent` (`0x00591EE0`)** is the payoff. Per severed component it: allocates a new
`NiNode` (`NiAlloc(0xE8)`) and a new game object; positions it at the component centroid; scales the
new object's mass by `component.count / total.count` (**proportional mass**); calls
**`DisableGlowAlphaMaps`** on it; and applies either a **random ejection impulse** (three `rand()`
calls → normalized vector) or the parent's inherited velocity.

Shoot a hole in a Galor and the severed nacelle floats away as its own physics object with its
windows switched off. *That* is what this system is.

Nice shipped detail: after the split, each new component is assigned a **random 1-of-5 "exposed
interior" material** (`DAT_0098454C % 5` indexing a stride-3 table at `DAT_00984478`).

## 2.3 Why the model must be cloned

`HasClonedModel` is literally `ship+0x148 != 0`. The clone (`0x004B1550`) deep-copies the mesh, and —
critically — **walks the source's volume list and re-enqueues every volume whose AABB overlaps the
piece**, so carved holes stay carved in the clone.

Cloning is **mandatory, not an optimization**, for two reasons that a clean-room implementer must
internalize:

1. **`NiTriShapeData` is shared across instances by design.** BC caches a loaded `.nif` and hands the
   same geometry data to every Galor in the set — that is the entire reason NI splits `NiGeometry`
   (the node) from `NiGeometryData` (the vertices). Carving the shared data would carve **every Galor
   in the mission simultaneously**.
2. **The D3D7 vertex-buffer cache is keyed on the `NiGeometryData`**, so those ten ships share **one**
   vertex buffer.

**Corollary, and it is the real cost of visible damage:** a damaged ship no longer shares a vertex
buffer with its undamaged siblings. Every damaged ship becomes its own VB. That is why
`SetDamageGeometryEnabled` exists as a global kill switch.

## 2.4 The vertex buffer is never invalidated — and that is correct

The carve **does not** bump the `NiGeometryData` revision stamp at `+0x32` (the engine's standard
VB-invalidation idiom, 53 inlined sites elsewhere). At first read that looks like a shipped bug:
damaged ships would render their undamaged geometry forever.

It is not a bug. **The carve mutates only the index list** — removed triangles are degenerated in
place (`idx[1] = idx[2] = idx[0]`), and vertices are never touched. And BC draws through
`IDirect3DDevice7::DrawIndexedPrimitiveVB` (`call [edx+0x80]` at `0x007C41F6`, DX7 vtable slot 32),
which takes `lpwIndices` as a **system-memory pointer on every call**. Only *vertices* live in the
vertex buffer. Index mutation therefore needs no invalidation.

Zero revision-bumps across all 2,352 functions within three call hops of the carve module is itself
the corroboration: the authors knew vertices are never touched.

## 2.5 Glow alpha maps

A "glow alpha map" is a texture stage on an **`NiMultiTextureProperty`** (`ms_RTTI 0x009A2268`, name
recovered from the ctor pattern — *not* from the contaminated merged symbols). In a DX7/NI 3.1 ship
that is the **self-illumination pass**: windows, nacelle grilles, deflector dish. With no shaders and
two texture stages, the only way to make texels glow independent of lighting is a second alpha-masked
additive pass, and the mask is the "alpha map".

`DamageableObject::DisableGlowAlphaMaps` (SHIPPED, `0x005942D0`) recursively walks the subtree
(`0x0045C540`), and for every node carrying that property, **frees the map buffer** and NULLs the
texture slot. It is applied to both `ship+0x1C` (the live model) and `ship+0x148` (the clone).

Its one call site inside the engine is **the debris spawner** — and the design intent is plain: a
torn-off chunk of saucer is not a functioning starship, and its windows must not still be lit.

## 2.6 Field map (`DamageableObject`, sizeof 0x1E4, ctor 0x00591410, vtable 0x00893D88)

| Offset | Meaning |
|---|---|
| `+0x18` | **scene NiNode (parent)** |
| `+0x1C` | **model root (child) — must be an `NiLODNode`** |
| `+0x124..+0x138` | NiTArray of **per-LOD damage contexts** (data `+0x128`, count `+0x130`) |
| `+0x13C` | **master `DamageVolume*` list** (array `+0x0C`, count `+0x14`) |
| `+0x140` | **damage-frame model root** — non-NULL *only if the model has a damage template* |
| `+0x148` | **cloned model root** |
| `+0x1B8` / `+0x1BC` | VisibleDamage **Radius** / **Strength** modifier |
| `+0x1C4` | pending deadline-budgeted carve job |
| `+0x1E0` | **cloned model count** |
| `+0x240` | cached hit **shield facing** index (`-1` = hull) |
| `+0x244` | `ShieldGlowNode*` (the bubble) |
| `+0x24C..+0x260` | shield ellipsoid **radii** / **centre** |
| `+0x2F4` | **death-script string** (`"Module.Function"`) |

> [!IMPORTANT]
> **`ship+0x13C` is settled** (it was "unproven container" in `damage-system.md`): it is a refcounted
> dynamic array of `DamageVolume*` — the master list of every volume ever applied. The old guess of
> "element array at `+0x04`" is wrong; the array is at `+0x0C` and the count at `+0x14`.
>
> **`ship+0x140` and `ship+0x148` are different fields** and the old doc conflated them.
> **[OQ3 is closed](damage-system.md#open-questions):** `+0x140` is written at `0x00591AEA` inside
> `RemoveVisibleDamage`. Ghidra renders that write as `param_1[0x50]`, which is exactly why every
> offset-grep for `+0x140` missed it.

---

# Part 3 — Death VFX, and a gameplay dependency hidden in a cosmetics script

`Ship::Destroyed` (`0x005AFEA0`) contains **zero VFX**. It clears the shield bubble, stops all
weapons, calls **`ShipClass::RunDeathScript`** (`0x005AC250` — **SHIPPED**, proven by
`swig_ShipClass_RunDeathScript`), and *then* posts the death event (`0x0080004E`) with
`event+0x2C = ship+0x14C` (LifeTime).

The death script defaults to **`Effects.ObjectExploding`**, and is overridable per-ship via
`SetDeathScript` / `ship+0x2F4` — **a shipped, first-class mod hook**, used by the stock campaign
(`E7M1.py` sets `FreighterExploding`).

> [!WARNING]
> **The 5–15 second explosion lifetime is rolled inside the cosmetics script, and `Ship::Destroyed`
> reads it back.** This is the single most dangerous finding in this document for our dedicated server.
>
> ```python
> # Effects.py:753 — inside Effects.ObjectExploding
> if (pObject.GetLifeTime () > 1000000.0):     # sentinel: "not yet set"
>     fTotalLifeLeft = float (App.g_kSystemWrapper.GetRandomNumber (100))
>     fTotalLifeLeft = fTotalLifeLeft / 10.0 + 5.0
>     pObject.SetLifeTime (fTotalLifeLeft)     # <-- THE ROLL
> ```
>
> `RunDeathScript` is called at `0x005AFEF6`, **before** `Ship::Destroyed` copies `ship+0x14C` into
> the death event. So the freshly-rolled lifetime is what goes into the event and onto the wire.
>
> **A dedicated server that stubs out `Effects.ObjectExploding` as "just cosmetics" leaves `LifeTime`
> unset — so the ship never expires, splash damage never fires, and the transmitted lifetime is
> garbage.** Keep the roll; drop everything after it. Better still, use the shipped `SetDeathScript`
> hook to point at a lightweight server module rather than patching C++.
>
> (Range note: `GetRandomNumber(100)` yields 0–99, so the true range is **[5.0, 14.9]**, not 15.0.)

The rest of `ObjectExploding` is a `TGSequence`: a rolling series of small explosions every
`rand(4) * 0.15s` for the whole lifetime — each with a **30% chance of calling
`Effects.DeathExplosionDamage`, which invokes `AddDamage` and thereby carves the wreck further** — then
a final burst of sparks and debris explosions at `lifetime − 2.5s`.

**There is no chunk/gib spawner in the death path.** "Debris" in `Effects.py` is a *particle style*.
The actual hull-breakup look comes from the carve system in Part 2.

---

# Part 4 — What does NOT exist

Stated plainly, because their absence is a real finding and a clean-room implementer will otherwise
build them:

- **No persistent fire, smoke, or sparks on a wounded-but-alive ship.** No C++ path and no Python path
  reads subsystem condition (`+0x30` / `+0x34`) to spawn an effect. `ShipSubsystem::SetCondition` —
  the sole condition writer — spawns nothing. What a damaged hull *shows* is the cumulative carved
  geometry: a function of **where you were shot**, never of **how hurt you are**. The longest-lived
  emitter on a live ship is a ~10.3 s smoke jet from a single weapon hit, spawned with 20–30%
  probability.
- **No subsystem-destruction VFX.** Event `0x0080006B` fires on *any* damage, and its only consumers
  in shipped scripts are mission objective logic.
- **No separate "damaged" or "wreck" NIF files, and no texture swaps.** Damage is entirely procedural.
  The only damage texture in the game is a single hard-coded decal,
  **`data/Textures/Effects/Damage.tga`** (`0x0088B6B4`).
- **No `PhaserShieldHit`.** (§1.4)
- **No impact effect at all for pulse weapons** (`WeaponType == 2`). (§1.4)

---

# Part 5 — The authoring data

The tuning is **data, not code**, and it lives in two places a clean-room port must replicate.

**Per-ship LOD table** (`scripts/ships/*.py`), whose argument order the shipped `Galaxy.py` documents
outright:

```python
# File Name, PickLeafSize, SwitchOut Distance, Surface Damage Res, Internal Damage Res,
# Burn Value, Hole Value, Search String for Glow, Search string for Specular, Suffix
pLODModel.AddLOD(pStats["FilenameHigh"], 10, 200.0, 15.0, 15.0, 400, 900, "_glow", None, None)
```

**Burn Value = 400, Hole Value = 900** for essentially every ship — these are the strength thresholds
at which a volume scorches versus punches through. Warships use damage resolution 15.0 (the low LOD
coarsens internal res to 30.0 — *that* is the "less damage detail at distance" behaviour, done
per-LOD rather than by a settings flag). Stations use 85.0. Asteroids use burn/hole `499, 500`.

**Pre-damaged mission ships** are authored as literal volume lists — e.g.
`Maelstrom/Episode4/E4M6/DamageGalor.py`:

```python
def AddDamage(pThingToDamage):
	pThingToDamage.AddObjectDamageVolume(0.228382, 0.971922, 0.156499, 1.000000, 600.000000)
	pThingToDamage.AddObjectDamageVolume(-0.058236, -0.938884, 0.081909, 0.400000, 300.000000)
	...
	pThingToDamage.DamageRefresh(1)
```

Across **every** such script in the game, only two `(radius, strength)` pairs are ever used:
**`(1.0, 600.0)`** and **`(0.4, 300.0)`** — i.e. `strength = 500·radius + 100`. A designer painting
*scorch intensity* would not produce a perfectly affine relation to radius across 99 volumes and two
ships. This is a tool emitting a **{small hole, big hole}** preset pair, and it corroborates that
`strength` is a **penetration/energy** term consumed by the carver (against those burn/hole
thresholds), not a shading intensity.

`SetVisibleDamageRadiusModifier` / `StrengthModifier` are set **only on large stationary objects** —
`FedStarbase` uses `15.0 / 0.0666`, most stations `8.0 / 0.125` — so that a single torpedo does not
shred a starbase. **No warship sets them** (defaults 1.0 / 1.0).

---

# Part 6 — Multiplayer gating, and a real leak

> [!IMPORTANT]
> **Destructible mesh damage and debris are effectively SINGLE-PLAYER-ONLY in stock Bridge Commander.**

The entire carve/split/debris chain is gated on **`GameLive == 0`** at **three independent sites**:

| Site | What it gates |
|---|---|
| `0x00593F30` | only allocates and registers the refresh **job** when `GameLive == 0` |
| `0x00592960` | the four drain call sites |
| `0x00592580` | the debris spawn |

And the chain is strictly serial: `RefreshIncremental`'s only caller is the job body; the queue drain
`0x004BEFA0`'s only caller is `0x004B2030`, reached only from the refresh. **No job ⇒ no drain, ever.**

**But `ProcessDamage` (`0x00593E50`) has no `GameLive` gate at all.** In a live MP game every call
still (1) applies the modifiers, (2) enqueues the volume into **every per-LOD chunk queue**, and
(3) refcounts it into the master list at `ship+0x13C` — and then schedules a job that no-ops.

**And opcode `0x29` calls `ProcessDamage` *directly*** (not `DoDamage` — the wire point is already
model-local, which is precisely why the packet carries a model-local `CompressedVector4`).

> [!WARNING]
> **The leak is real.** In a live multiplayer game, every `0x29` packet a client receives allocates a
> 0x38-byte `DamageVolume`, enqueues it into every LOD queue, and appends it to `ship+0x13C` — **with
> nothing, ever, draining any of it.**
>
> It is bounded only by `RemoveVisibleDamage` (`0x005918F0`), so it is a **per-life leak, reset on
> respawn or model change** — not unbounded forever. But it means **if OpenBC ever originates `0x29`
> traffic, it is feeding an undrained queue on every client.**

*Caveat, stated rather than buried:* this section rests on `0x0097FA89 == GameLive` (1 in live MP,
0 in SP), taken from CLAUDE.md's cascade-verified flag table rather than re-derived here. If that
polarity is wrong, Part 6 inverts wholesale. Everything else in this document is independent of it.

---

# Part 7 — Dedicated-server implications

1. **Implement none of the carve system.** It never runs in live MP anyway, on host *or* client, and
   it never touches HP. Return `0 / 0 / 0.0` from `HasClonedModel` / `GetClonedModelCount` /
   `GetClonedModelRadius`.
2. **Do NOT stub `Effects.ObjectExploding` blind.** It contains the ship's death-lifetime roll
   (Part 3). Keep the roll or the server's ships never expire. Prefer the shipped `SetDeathScript`
   hook over a binary patch.
3. **`ShipClass::ApplyWeaponHit` (`0x005AED90`) MUST run on the server** — it is the shield absorption
   *and* the HP entry point. But it posts `WeaponHitEvent` **unconditionally**, so the whole VFX chain
   fires on a headless server and is 100% wasted.
4. **The single cleanest cut is `ShipClass::WeaponHitHandler` (`0x005AF010`) → `ev->Release(); return;`.**
   It applies zero HP, and stubbing it kills the bubble, the scorch, and all three Python effect calls
   in one edit.
5. **`ShowShieldGlow` (`0x005AF160`) unguardedly dereferences `ship+0x18` and its vtable** — a crash
   risk on any ship without a scene node. Relevant to us: our `DeferredInitObject` path is exactly the
   kind of thing that produces partially-built ships.
6. **Keep `ComputeShieldEllipsoid` (`0x005ABAC0`)** — `ship+0x24C..0x260` are read by the *hit test*,
   not just the visual.
7. **Stub the three `Effects.py` hit handlers to `TGObject.CallNextHandler(pEvent)`** — and *keep* that
   call, or the handler chain breaks.
8. **There is no wire opcode for a shield impact.** Every machine derives the bubble locally from its
   own copy of the shield state — which is why a client with stale `StateUpdate` shield values will
   draw a bubble the host already considers collapsed.

---

# Part 8 — Ghidra database state (2026-07-14)

25 names from this audit were applied to the live `~/stbc` database and read-back verified: 5 SHIPPED
(`ShipClass_RunDeathScript`, `DamageableObject_RemoveVisibleDamage`, `DamageableObject_DamageRefresh`,
`DamageableObject_DisableGlowAlphaMaps`, `ShipClass_WeaponHitHandler`) and 20 carrying an **`_INV`
suffix** marking them as invented descriptive labels.

**Five could not be persisted** — they have no Ghidra function object, so
`rename_function_by_address` fails and GhidraMCP 1.4 has no `create_function` endpoint:

| Address | Intended name |
|---|---|
| `0x005AE730` | `ShipClass_TestHit_INV` |
| `0x005AED90` | `ShipClass_ApplyWeaponHit_INV` |
| `0x00594430` | `DamageableObject_ApplyWeaponHit_INV` |
| `0x004EA3E0` | `ShieldGlowPatch_Update_INV` |
| `0x005927E0` | `DamageRefreshJob_Run_INV` |

The two most important functions of the entire shield RE are precisely the two that cannot be
persisted over MCP. **Fix:** [tools/ghidra_create_vtable_functions.py](../../tools/ghidra_create_vtable_functions.py),
run from the Ghidra GUI Script Manager (the GUI edits the same live DB the MCP bridge serves;
`analyzeHeadless` needs an exclusive lock and would kill the bridge).

Useful discovery for future work: **`get_xrefs_to` *does* work on vtable-only bodies** and returns the
`.rdata` slot address — a free base/derived join. That is how the TestHit/ApplyWeaponHit pairing was
confirmed without reading an instruction.

---

# Open questions

- **OQ-A — `ShieldClass::GetShieldGlowDecay` (`shieldProp+0x5C`) has no recovered C++ reader.** The
  patch fade uses a hardcoded 3.0. Possibly script-only or dead. (medium confidence — not an
  exhaustive scan)
- **OQ-B — `torpedo+0x144`**, compared against `ev->Damage` to gate `Effects.TorpedoShieldHit`. Almost
  certainly the torpedo's full damage; no SWIG accessor found.
- **OQ-C — the `ShieldGlowPatch` pool is never trimmed.** Bounded by the `dot > 0.9` reuse radius
  (~26°, so ~30–40 patches max). Likely benign, but it is a shipped unbounded-growth pattern.
- **OQ-D — `EffectController`'s NI ancestry.** SWIG ancestry stops at `EffectController` and the
  `TGAction` layer clearly drives it, but vtable `0x0088C764` slot 0 was not disassembled to rule out
  a hidden `NiTimeController` base. If it *is* NI-registered, the controllers would tick even without
  a playing action.
- **OQ-E — the acceleration structure behind the sphere query (`0x00464770`)** — BSP vs octree vs grid
  — was not determined.

---

# Corrections to other documents

| Doc | Correction |
|---|---|
| [damage-system.md](damage-system.md) | **OQ2 closed** (§1.1). **OQ3 closed** (§2.6). The boxed "normalized by bounding radius / 1.5 swallows every subsystem" claim is **false and has been pulled** — see §Field map and the `+0x94` evidence entry. `ship+0x13C` settled. `+0x140` ≠ `+0x148`. "Purely cosmetic" understates a system that spawns colliding physics objects. |
| [shield-system.md](shield-system.md) | **"Splash is the only shield drain in the corpus" is retracted** — the weapon path drains facings via `SetCurShields`. Two distinct shield models ship side by side. |
| [cf16-explosion-encoding.md](../protocol/cf16-explosion-encoding.md) | Opcode `0x29` calls `ProcessDamage` **directly**, which is why its position is model-local. |
| [renderer-function-map.md](../engine/renderer-function-map.md) | `NiAVObject+0x94` is world **scale**; the world bound is at `+0x1C` with radius at `+0x28`. `NiNode` vtable slot `+0x34` = `GetWorldBound()` (`0x004341C0`). |
