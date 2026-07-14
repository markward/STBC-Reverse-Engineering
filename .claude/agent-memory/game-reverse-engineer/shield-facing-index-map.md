---
name: shield-facing-index-map
description: DEFINITIVE ShieldClass facing index 0-5 -> axis -> shipped name map, from 0x0056A8D0; kills the "+X->0" reading; BC model axes are +Y fore / +Z dorsal / +X starboard
metadata:
  type: project
---

# Shield facings: index -> axis -> shipped name (SETTLED 2026-07-14)

`ShieldClass::GetFacingFromPoint` @ **0x0056A8D0** — `__stdcall`-ish, 1 arg = `float*` (3 floats,
**SHIP-LOCAL space**), `RET 4`. Dominant-axis (signed max) pick over 6 candidates.

**The trap:** the temp array is built as **{y, z, x}**, NOT {x,y,z}:
`FLD [EAX+4]` -> `FST [ESP+4]` (y) · `[EAX+8]` -> `[ESP+8]` (z) · `[EAX]` -> `[ESP+0xC]` (x).
Scan slots: 0=+y 1=+z 2=+x 3=-y 4=-z 5=-x. Switch @0x0056a941 (jt 0x0056a99c) maps
scan->return: 0->0, 1->2, 2->5, 3->1, 4->3, 5->4.

| idx | axis | shipped name (App.py / Appc) |
|---|---|---|
| 0 | +Y | FRONT_SHIELDS |
| 1 | -Y | REAR_SHIELDS |
| 2 | +Z | TOP_SHIELDS |
| 3 | -Z | BOTTOM_SHIELDS |
| 4 | -X | LEFT_SHIELDS (port) |
| 5 | +X | RIGHT_SHIELDS (starboard) |

Also `NO_SHIELD` = -1, `NUM_SHIELDS` = 6. Anyone who reads the array as {x,y,z} gets a **cyclic
relabel** (+X->0, +Y->2, +Z->5) — right return values, wrong axes. Reject that.

## BC model-space axes (shipped-data proof, hardpoint scripts)
**+Y = fore, +Z = dorsal/up, +X = starboard/right** (right-handed).
sovereign.py: Forward Torpedo y=**+0.70**, Aft Torpedo y=**-0.65**; Dorsal Phaser z=+0.14 vs
Ventral z=-0.075 (galaxy: +0.50 vs +0.16); **Port** Impulse/Warp x=**-0.60/-0.88** (galaxy -1.22/-1.30).

## ShieldProperty offsets (SWIG-confirmed)
- `maxShields[i]`   = `prop + 0x60 + i*4`  (swig_ShieldProperty_Get/SetMaxShields @0x00642E70/0x006430D0)
- `chargePerSec[i]` = `prop + 0x78 + i*4`  (@0x00642EF0/0x00643150)
Exactly 6 floats each (0x60..0x77, 0x78..0x8F) — structurally proves indices are 0..5, so NO_SHIELD
cannot be 0.

## Caller: 0x0056A690 = ShieldClass::GetFacingFromRay (world-space)
Takes two **world** points, subtracts obj world pos, inverse-rotates by the NiAVObject matrix
(`piVar1[6]+100`), divides by per-axis scale (`piVar1[0x93..0x95]`), intersects a **unit sphere**
(1.0f, `FUN_004570D0`), then hands the local hit vector to 0x0056A8D0. **Returns -1 (0xFFFFFFFF) on
ray miss.** Two more call sites at 0x005AE932 / 0x005AEA8E sit in a region with **no Ghidra function
object** (the .rdata blind spot).

## SHIPPED DEFECT: GetOppositeShield is broken
`ShieldClass::GetOppositeShield` @ **0x0056AAD0** is literally `MOV EAX,[ESP+4]; DEC EAX; RET 4`
-> **returns `i - 1`**, not `i ^ 1`. Correct only for odd indices (REAR->FRONT, BOTTOM->TOP,
RIGHT->LEFT); for even ones it returns the wrong facing (FRONT->-1/NO_SHIELD, TOP->REAR, LEFT->BOTTOM).
No C++ caller (only the SWIG wrapper @0x006175E0) and **no shipped script uses it** — so it is inert
in stock BC, but any mod calling it is bitten. Do not use it as an oracle for the pairing.

## Careful: a SECOND shipped facing enum exists, with a DIFFERENT order
`CharacterClass.EST_TRANSFER_POWER_SHIELDS_{FORE,AFT,PORT,STARBOARD,DORSAL,VENTRAL}` (App.py
4672-4677) — bridge-crew power-transfer commands. Declaration order is
FORE, AFT, **PORT, STARBOARD, DORSAL, VENTRAL** — port/starboard BEFORE dorsal/ventral, i.e. the
opposite grouping to the shield enum. **Do not equate these ordinals with shield indices.**
