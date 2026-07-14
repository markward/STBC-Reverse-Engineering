# ObjectClass<T> template family + the definitive subsystem class-ID table

Derived 2026-07-14 from `reference/decompiled/` only (no Ghidra). Settles several
`docs/gameplay/ship-navigation.md` §6-§8 errors.

## The per-class static template family (emitted at the TOP of each class's .text block)

Every game class C with ID `cid` gets 5 near-identical static helpers, in this order:

| offset in block | shape | meaning |
|---|---|---|
| +0x00 | `if(pSet) FUN_0040afe0(cid,&out)` | begin class iteration |
| +0x30 | `if(pSet) FUN_0040b0f0(cid)`      | GetNumClassObjects |
| +0x50 | `pSet ? FUN_0040fde0(cid,id) : hash(DAT_0099a67c)[id] then IsA(cid)` | **C::GetObjectByID(SetClass*, int id)** |
| +0xC0 | `pSet ? FUN_0040fe00(cid,name) : loop over DAT_0097e9cc sets` | **C::GetObject(SetClass*, const char* name)** — **BY NAME** |
| +0x120 | `p && p->IsA(cid) ? p : NULL` | **C::Cast(TGObject*)** |

`swig_<Class>_Cast` is the exact oracle for the Cast helper -> class-ID join.

Container primitives (owner = **SetClass**, not "TGSceneGraph" — no such name ships):
- `0x0040fcd0` = **SetClass::GetObjectByID** (swig 0x005ef8f0)
- `0x0040fd30` = **SetClass::GetObject** (by name) (swig 0x005ef840)
- `0x0040fe80` = **SetClass::GetNextObject** (swig 0x005efd30) — binary search in the sorted
  array (this+0x30 ptr / +0x34 count), returns element i+1, **wraps to 0**. Target cycling.
- `0x0040fe00` = templated by-name lookup: hash on this+0x80 (vt+4 Hash, vt+8 Equals),
  buckets at this+0x8c; then `FUN_0040fde0` -> `FUN_0040b170` = two-level binary search
  (class bucket, then object ID).
- `DAT_0097e9cc` = SetManager set COUNT (SetManager static @0x0097E9C0); `DAT_0097e9c4` = a
  global SetClass*. `DAT_0099a67c` = **global object-ID -> TGObject hash map** (used when pSet==NULL).

## Class IDs — proven via `swig_<Class>_Cast`

| ID | Class | Cast helper |
|---|---|---|
| 0x8003 | ObjectClass | 0x00434ed0 |
| 0x8004 | Planet | 0x005a3d90 |
| 0x8008 | ShipClass | 0x005ab670 |
| 0x801b | ShipSubsystem | 0x0056b8f0 |
| 0x801c | PoweredSubsystem | 0x00562210 |
| 0x801d | WeaponSystem | 0x00583f60 |
| 0x801e | TorpedoSystem | 0x0057aff0 |
| 0x801f | PhaserSystem | 0x00573c60 |
| 0x8020 | PulseWeaponSystem | 0x00577380 |
| 0x8021 | TractorBeamSystem | 0x00582050 |
| 0x8022 | PowerSubsystem | 0x00563470 |
| 0x8023 | SensorSubsystem | 0x00566c90 |
| 0x8024 | CloakingSubsystem | 0x0055e280 |
| 0x8025 | WarpEngineSubsystem | 0x0056de40 |
| 0x8026 | ImpulseEngineSubsystem | 0x00561020 |
| 0x8027 | HullClass | 0x00560440 |
| 0x8028 | ShieldClass | 0x00569fd0 |
| 0x8029 | RepairSubsystem | 0x00565060 |
| 0x802a | Weapon | 0x00583200 |
| 0x802b | EnergyWeapon | 0x0056f8a0 |
| 0x802c | PhaserBank | 0x00570b20 |
| 0x802d | PulseWeapon | 0x00574f00 |
| 0x802e | TractorBeamProjector | 0x0057ea60 |
| 0x802f | TorpedoTube | 0x0057c480 |
| 0x8125 | ProximityCheck | 0x005a5330 |

## ShipClass cached-subsystem pointers (all written by `Ship_SetupProperties` 0x005b3fb0)

+0x280 count / +0x284 head / +0x288 tail (12-byte nodes: value, next, prev; **append at tail**)
+0x298 count / +0x29C head / +0x2A0 tail = the **THROTTLED-UPDATE list** (see below)

| Off | Class | Off | Class |
|---|---|---|---|
| +0x2B0 | PowerSubsystem | +0x2C8 | SensorSubsystem |
| +0x2B4 | TorpedoSystem  | +0x2CC | ImpulseEngineSubsystem |
| +0x2B8 | PhaserSystem   | +0x2D0 | WarpEngineSubsystem |
| +0x2BC | PulseWeaponSystem | +0x2D4 | TractorBeamSystem |
| +0x2C0 | ShieldClass    | +0x2D8 | RepairSubsystem |
| +0x2C4 | HullClass      | +0x2DC | CloakingSubsystem |

## ShipClass::AddSubsystem (0x005b3e50) — the +0x29C list is an EXCLUSION list

Appends every subsystem to +0x284. Then, **only if the subsystem is NOT** one of
{0x801f PhaserSystem, 0x8021 TractorBeamSystem, 0x802c PhaserBank, 0x802f TorpedoTube,
0x802e TractorBeamProjector, 0x802d PulseWeapon, 0x8025 WarpEngineSubsystem,
0x8024 CloakingSubsystem}, it is ALSO appended to +0x29C/+0x2A0 (count +0x298).

`ShipClass::UpdateSubsystems` (0x005b0900) shows why: the +0x29C list is ticked at a
**0.33 s accumulator** (~3 Hz), while WarpEngine (+0x2D0) and Cloak (+0x2DC) get an
every-frame update. So +0x29C = "slow-tick subsystems"; the excluded 8 are the ones that
must not be coarsely ticked. It is **not** a "weapon sub-list" (ship-navigation.md is wrong).

## Misc real names settled here
- `0x00434cd0` = **TGPoint3::GetModelForward()** (swig 0x005ed610). Returns the compile-time
  constant `(0,1,0)` at DAT_00980df0..df8 (static-init 0x0045e460). Not a scene-graph fn.
  `DAT_00980f20..f28` = `(0,-1,0)` = model backward (swig_TGPoint3_GetModelBackward 0x005ed670).
- `0x005a04c0` = **PhysicsObjectClass::SetVelocity** (swig 0x00607240); `0x005a05a0` = GetVelocity.
  Writes NiAVObject(this+0x18)+0x98/0x9C/0xA0. Returns DAT_009a2878 zero-vector if node NULL.
- `0x006d5e80` = **TGEvent::SetNotSaved(bool)** (swig 0x005c6720) — bit 2 of the ushort flags
  word at TGEvent+0x18. Siblings: 0x006d5e40 = TGEvent::SetPrivate (bit 1), 0x006d5e00 (bit 0).
  It is NOT a ship/NiNode "dirty flag" (ship-navigation.md §6 is wrong).
- `0x0056c340` = **ShipSubsystem::IsTargetable** (swig 0x0060d640) — property+0x25, NOT "IsActive".
- `0x005b3e50` = **ShipClass::AddSubsystem** (swig 0x0060a720).
- `0x005a7cf0` = **ProximityManager::GetLineIntersectObjects** (swig 0x00614bb0);
  `0x005a8320` = GetNextObject; `0x005a8350` = EndObjectIteration.
- `0x004570d0` = **TGGeomUtils::LineSphereIntersection** (swig 0x005e8820).

## Method note
`vtable + 8` (byte offset) = **IsA(classID)** = slot index 2. Docs that write "vtable[8]" mean
byte offset 8, not index 8. `vtable + 0xE4` on ObjectClass = GetBoundingSphere (float[4]).
