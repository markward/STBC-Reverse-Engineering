---
name: shield-system-audit-20260713
description: Audit of docs/gameplay/shield-system.md — shield facing HP has exactly ONE damage writer in the whole binary (splash/explosion AoE); the doc's "Path 2 directed damage" is the cosmetic mesh system
metadata:
  type: project
---

# shield-system.md audit (2026-07-13, corpus-only)

**Headline: shield facing HP (`ShieldClass+0xA8`, float[6]) is decremented by damage in EXACTLY ONE
place in the entire decompiled corpus: `FUN_00593c10` (splash/explosion AoE).** No weapon path, no
collision path, no beam/torpedo path touches it.

## Complete writer set for ShieldClass+0xA8 (grep `0xa8 + <i> * 4`)
- `0x0056a000` ShieldClass::ctor — inits each facing to 1000.0f
- `0x0056a420` BoostShield — recharge (only C++ caller is the un-decompiled gap; SWIG otherwise)
- `0x0056a5c0` SetCurShields — **only 2 callers: `FUN_00593c10` and the SWIG wrapper (0x00617150)**
- `0x0056a9c0` RedistributeShields — sums all 6, zeroes, re-spreads with per-facing max clamp
Readers: GetShieldPercentage (0x0056a540), IsShieldBreached (0x0056a620), `FUN_00483940` (AI).

## FUN_00593c10 = DamageableObject::ApplySplashDamage (NOT env/shield damage)
- SWIG oracle: `swig_DamageableObject_SetSplashDamage` (0x00609210) writes **+0x154 = damage,
  +0x158 = radius**. shield-system.md puts these on ShieldClass as
  "envDamageRadius/envDamageRate" — misattributed AND swapped.
- Sole caller: `FUN_00592c00` (death tick) — fires event 0x0080004f, sets +0x150=1, then
  `FUN_00593c10(1.0f)`. param_1 is a scale.
- **Linear falloff `dmg *= (1 - dist/splashRadius)`** — shield-system.md omits it entirely.
- Then: gate target+0x2C0 (ShieldClass) != 0 && shield+0x9C != 0 && !IsSubsystemDestroyed;
  6-iteration loop, share = dmg * 0.16666667, absorbed = min(share, cur), SetCurShields(i, cur-abs)
  — 6 calls, per-facing independent clamp. Overflow -> `FUN_005afd70`.

## The cosmetic cluster (doc calls it "Path 2: Directed Damage" — WRONG)
`ProcessDamage 0x00593e50` -> handler array ship+0x128/+0x130 -> `FUN_004b1ff0` ->
{`FUN_004b4b40` mesh-hit collect | `FUN_004bd9f0` AABB overlap+enqueue} then `FUN_00593ee0`,
`FUN_00593f30`. `FUN_00593f30` gate = `DAT_008e5c1c != 0` (geometry enabled) **&&
`DAT_0097fa89 == 0` (GameLive == 0 -> NOT live MP)**. Zero shield/HP writes anywhere in it.
- `FUN_004b8e80` is NOT "ShieldZone_LookupFacing" — it linear-searches the list at this+0x40 for
  the record whose first dword == a **geometry node ptr**. The "+0x40 shield zone list" on
  ShieldClass does not exist.

## Real weapon hit path — cosmetic only
`FUN_005af010` = `ShipClass::WeaponHitHandler` (registration string, 05_game_mission.c:56910).
hitRec+0x58 == 0 -> `FUN_005af160` = **shield-flare VISUAL** (NiAlloc, attach to ship NiNode via
vtable+0x9c) + Python `Effects.TorpedoShieldHit`. != 0 -> Python `Effects.PhaserHullHit` /
`TorpedoHullHit` + `FUN_005af420` -> `DoDamage(hit+0x3c, 2*(hit+0x4c), (hit+0x54)*0.5)` = visible
geometry. **Neither branch changes any HP.** Whatever computes +0x58 and subtracts shield HP is not
in `reference/decompiled/` (candidate: un-decompiled gap 0x0056a220–0x0056a420).

## Real subsystem-HP path
`FUN_005afd70(pos, &dmg, radius, instigator, flag)` -> `FUN_005aecc0` gathers subsystems in radius
-> per subsystem `FUN_005af4a0` -> `FUN_0056c470` SetCondition. Writes leftover back to *param_2.
Never touches curShields. Collision (`FUN_005afad0`, radius literal 1.5f) feeds this too — so
**collision damage never reaches shield facing HP**.

## Constants: 7 of 9 "byte-confirmed" DAT_ symbols do not exist in the corpus
`DAT_0088bacc`, `DAT_00888b54`, `DAT_00888860`, `DAT_008887a8`, `DAT_00888b58`, `DAT_00892fc0`,
`DAT_00888dbc` — **zero hits**; Ghidra inlined them as literals. Only `DAT_008e4e20` /
`DAT_008e4e1c` exist. The "0.5 = weapon damage radius scale" claim is doubly wrong: the 0.5 in
`FUN_005af420` scales DoDamage's *strength* arg (radius arg is x2), and 0x008887a8 sits 4 bytes
before the vtable `PTR_FUN_008887ac` — almost certainly not a standalone float.

## Ghidra code gaps in ShieldClass (doc's range is wrong)
Real gaps: **0x0056a220–0x0056a420** and **0x0056aae0–0x0056acc0**. Everything from 0x0056a420 to
0x0056aad0 IS decompiled. `FUN_0056a1f0` registers handler `LAB_0056aae0` as
"ShieldClass::HandleSetShieldState"; `FUN_0056a210` binds the same name to **event 0x0080007b**.
