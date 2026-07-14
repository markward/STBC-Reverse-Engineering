# Collision Rate Limiter (FUN_005A22A0)

> **REWRITTEN 2026-07-13** after audit against the refreshed merged-symbol dump.
> The 2026-02-24 version of this file (and `docs/gameplay/collision-rate-limiting.md`) contained
> several material errors, listed at the bottom. Trust THIS file.

Source of truth: `reference/decompiled/05_game_mission.c` (**NOT** `06_physics_collision.c` —
all collision/ship/physics code actually lives in 05).

## Class ownership (previously WRONG)
- The rate limiter is a method of a **base class**, vtable `PTR_FUN_00894128`, instance size 0x108,
  ctors 0x0059FD60 / 0x0059FF50 (base ctor FUN_00435030), dtors 0x0059FF20 / 0x005A0200.
- **Ship's vtable is 0x00894340** (ctor FUN_005ABDC0, base ctor FUN_00591410). Ship *inherits*
  the rate limiter. `0x00894128` is NOT the Ship vtable.
- Ship field offsets below are still correct — inherited layout.

## Fields (base class, inherited by Ship)
| Off | int-idx | Meaning |
|-----|---------|---------|
| +0x68 | 0x1a | embedded hash table #1 vtable (`PTR_LAB_0089427C`) |
| +0x6C | 0x1b | entry count |
| +0x70 | 0x1c | bucket count = **0x25 (37)** |
| +0x74 | 0x1d | bucket array = NiAlloc(0x94) = 37*4 |
| +0xEC | 0x3b | **collisionEnabled — 4-byte int, NOT a byte** |
| +0xF4..+0x100 | 0x3d..0x40 | a SECOND embedded hash table (`PTR_LAB_00894268`), also 37 buckets |

Hash vtable slots: +4=Hash(key), +8=KeysEqual, +0xC=SetNodeKV, +0x10=FreeValue.
Node = 12B via NiAlloc(0xC): `[0]=key [4]=value* [8]=next`.
Value = 0x50B via NiAlloc(0x50) + ctor FUN_006A8C50 (which builds a *third* hash table at value+0x40).
**lastTime lives at value+0x00, not value+0x04.**

## +0xEC write site (closes the old OQ1)
- Ctor helper `FUN_005A0040` zeroes it (DWORD 0).
- **`FUN_005A2030` = base `InitObject` (vtable slot 70)**: sets
  `this->+0xEC = (int)(char) set->vtable[+0x50]()`, then calls `set->vtable[+0xD8]()`.
  The param is the **Set** the object is being added to.
- Called as the FIRST act of `Ship_InitObject` (0x005B0E80) and torpedo InitObject (0x00579D90).
- Both then pass `this->+0xEC` as an ARGUMENT into Python
  `Multiplayer.SpeciesToShip.InitObject` / `SpeciesToTorp.InitObject` via TG_CallPythonFunction.
- => +0xEC is a **per-Set boolean captured at InitObject time**. DeferredInitObject must invoke the
  real InitObject vtable slot (or write +0xEC directly) or it stays 0.

## POLARITY INVERSION — do not repeat the old story
`+0xEC == 0` → rate limiter returns **false** → collision **REJECTED**. Zero SUPPRESSES collisions;
it cannot *cause* a storm. The 28,504-event headless storm is NOT explained by +0xEC=0. The likely
real cause is that the server accepts client `CollisionEffect (0x15)` relays without ever running
this gate (see CLAUDE.md "collision damage authority inverted").

## Real base-cooldown tree (`bVar14` = mpScaling, NOT "targeting")
`cd = 0.1f; mpScaling = false;` then only if `DAT_0097E238 != 0` (PlayWindow exists):
- `n = FUN_006A2650()` = **active player count** (16 slots at MPGame+0x78, stride 0x18).
- `w8 = FUN_0050E1B0(8)` = `TopWindow(DAT_009878CC)::FindMainWindowByID(8)`; flag byte at `w8+0xB4`.
  `w8+0xB4` is copied from `DAT_0097FAA2` in the MultiplayerGame ctor **only when IsHost**.
- Keyed on **DAT_0097FA8A=IsHost**, **DAT_0097FA88=HasLocalPlayer**, DAT_0097FAA2, `w8+0xB4`:

| IsHost | other | n | cd | mpScaling |
|--------|-------|---|-----|-----------|
| 0 (client) | w8+0xB4==0, faa2!=0 | n>4 / else | .125 / .1 | no |
| 0 (client) | w8+0xB4!=0 | <3 / ==3 / >=4 | .1 / .167 / .25 | no |
| 1 | faa2==0, rec+0x14!=0 | <5 / >=5 | .1 / .125 | no |
| 1 | faa2!=0, HasLocalPlayer==0 (**dedicated**) | <2 / ==2 / >2 | .1 / .167 / **.5** | yes (n>=2) |
| 1 | faa2!=0, HasLocalPlayer!=0 (listen/SP) | <=2 / ==3 / >3 | .1 / .167 / **.5** | yes (n>2) |

## Real distance gate (raw distance, sqrt'd — not squared)
`other = FUN_005AB5A0(0, rec+0xC)` (global objid hash `DAT_0099A67C`).
1. `other == NULL` → `cd = 1.0f`
2. `if (other->GetTarget() == this || other == this) → skip ALL scaling` ← **this is the real
   targeting check** (FUN_005AE170 reads +0x21C targetID + 0x20 set, resolves via FUN_00434E00)
3. `if (other->+0x20 != this->+0x20) return false;` ← different Set → reject (undocumented)
4. `dist = |GetWorldTranslation(other) - GetWorldTranslation(this)|` (vtable+0x94)
5. **loose ladder** iff `w8+0xB4==0 && (!IsHost || !faa2)`:
   `<170` base / `170–228` ×2 / `228–343` ×5 / `>=343` → cd = 1.0
   **tight ladder** otherwise: `<114` base / `114–170` ×2 / `>=170` → cd = 1.0
6. `if (mpScaling) { cd *= 1.333; if (cd > 1.0) cd = 1.0; }` ← **ONE multiply + clamp to 1.0**

`1.0f` is a **CEILING/CLAMP, not an FLT_MAX "blocked" sentinel.** Return `cd <= elapsed`;
timestamp updated only when returning true.

Clock: `*(float*)(DAT_009A09D0 + 0x90)` = gameTime (confirmed).

## Call chain — direction settled
`FUN_005A83A0` (ProximityManager::Update) → `FUN_005A8740` (ProcessOverlapPairs) →
**`FUN_005A8810` (dispatcher; IsA switch) → 0x8125→FUN_005A61C0, 0x8009→FUN_00579010,
0x8007→`FUN_005A88E0`**.
So **FUN_005A8810 CALLS FUN_005A88E0.** `collision-detection-system.md` is right;
`collision-rate-limiting.md`'s "005A88E0 is the outer entry that calls 005A8810" is backwards.

`FUN_005A88E0` reads `DAT_0097FA89` (GameLive) to pick `DAT_008E5F59` (MP collision-damage setting,
set by the MainMenu collision button + opcode 0x16 handler, shipped in the settings packet) vs
`DAT_008E5F58` (SP). When that byte is 0 it exempts the local player's ship
(FUN_005AB670 cast + FUN_005AE140 IsLocalPlayerShip). This is the body previously attributed to
0x005AF890.

`FUN_005AE140` = IsLocalPlayerShip: if GameLive → `this->+0x2E4 != 0`; else compare against
FUN_004069B0(). Independent confirmation that **0x0097FA89 = GameLive**.

## Not verifiable from the decompiled dump
- **FUN_005A22A0 has ZERO callers in the dump.** 0x005A26D0 is still NOT promoted (function list
  jumps 0x005A22A0 → 0x005A36F0). The "vtable slot +0x13C" claim needs raw vtable bytes.
- 0x005AF890 still NOT promoted (list jumps 0x005AF830 → 0x005AFAD0). Vtable 0x00894488 contents
  are absent from the dump.
- The timestamp store is Ghidra FPU-corrupted (`__ftol()` then divide by `extraout_ST0`). The old
  `*lastTime = truncate(elapsed)` claim is unsupported — needs raw disassembly.
- Constant VALUES are all inlined and confirmed (114/170/228/343, 5.0, 1.333, 1.0,
  .1/.125/.167/.25/.5), but Ghidra does not print the `DAT_` addresses, so the address↔value
  mapping is unverified from the decompile alone.
- FUN_005AF7D0 / FUN_005AF830 are NOT collision functions: they are wrappers around FUN_00594440 /
  FUN_005945B0 that temporarily toggle a bool on `this+0x18` (vtable +0x50 set / +0x54 get).

## NEW risk: headless NULL deref
`FUN_0050E1B0(8)` result is dereferenced at `+0xB4` with **no NULL check**. On a dedicated server
with no MainWindow #8, that reads `NULL+0xB4` → access violation. Worth guarding.

## Errors in the 2026-02-24 version of this file
Ship vtable address; +0xEC as a byte; lastTime at entry[1]; single 0x50 entry; FLT_MAX blocking;
"target-aware" naming of bVar14; 114/228/343 non-camera ladder (really 170/228/343);
"camera mode" naming; doubled 1.333 penalty; the 005A88E0/005A8810 call direction.
