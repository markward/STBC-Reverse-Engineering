# Weapon & Projectile Class Hierarchy

> **2026-07-13 REVISION — DEFINITIVE.** Settled against the SWIG oracle: shadow classes in
> `reference/scripts/App.py` (~L5578-6790) + `ancestors:` comments on `swig_*_Cast` in
> `reference/decompiled/07_audio_input.c` + ctor chains in `05_game_mission.c`. All three agree.
> Sizes from `FUN_00717b70(size)` inside `swig_new_<Class>`; vtables from the ctor's
> `*this = &PTR_FUN_<vt>`; IsA IDs from the `swig_<Class>_Cast` type check.

## Inheritance Tree (authoritative)

```
ShipSubsystem            vt 0x00892FC4  size 0x88   ctor 0x0056B970  IsA 0x8028
├─ PoweredSubsystem      vt 0x00892D98  size 0xA8   ctor 0x00562240
│   └─ WeaponSystem      vt 0x008938C4  size 0xF0   ctor 0x005840A0  IsA 0x801D
│       ├─ TorpedoSystem      vt 0x00893598 size 0x11C ctor 0x0057B020 IsA 0x801E
│       ├─ PhaserSystem       vt 0x00893240 size 0xF4  ctor 0x00573C90 IsA 0x801F
│       ├─ PulseWeaponSystem  vt 0x008933B0 size 0xF0  ctor 0x005773B0 IsA 0x8020
│       └─ TractorBeamSystem  ctor 0x00582080
└─ Weapon                vt 0x00893834  size 0xA0   ctor 0x00583280  IsA 0x802A
    ├─ TorpedoTube       vt 0x00893630  size 0xB0   ctor 0x0057C4B0  IsA 0x802F  dtor 0x0057C5C0
    └─ EnergyWeapon      vt 0x008930D8  size 0xC8   ctor 0x0056F950  IsA 0x802B
        ├─ PhaserBank            vt 0x00893194 size 0x128 ctor 0x00570D70 IsA 0x802C dtor 0x00570EB0
        ├─ PulseWeapon           vt 0x00893318 size 0xD4  ctor 0x00574FD0 IsA 0x802D
        └─ TractorBeamProjector  ctor 0x00581350

PhysicsObjectClass -> Torpedo (ctor 0x5783d0, size 0x170, vt 0x00893458)
```

- **Weapon derives ShipSubsystem DIRECTLY**, not PoweredSubsystem. Only the *System* containers are
  powered.
- **TorpedoTube derives Weapon DIRECTLY**, not EnergyWeapon. (This corrects
  `weapon-repair-audit-20260713.md`, which asserted the EnergyWeapon parent — it is wrong.)
- **WeaponSystem is a real class**, not just "a container": full vtable, ctor, dtor, SWIG binding.

## Weapon vtable slot map — real names, from SWIG virtual-call offsets

| Off | Slot | Method |
|-----|------|--------|
| +0x60 | 24 | SetProperty (ShipSubsystem level) |
| +0x78 | 30 | **Weapon::StopFiring** — base impl 0x005833F0 writes `this+0x8C = 0` (clears target). It is NOT an "abstract return-0 stub". |
| +0x7C | 31 | **Weapon::Fire(dt, flag)** |
| +0x80 | 32 | **Weapon::FireDumb(dt, flag)** — *unguided* fire, gated on `IsDumbFire` (property+0x48, accessor 0x00583270). NOT "supplementary fire when target list empty". |
| +0x84 | 33 | **Weapon::CanFire()** |
| +0x88 | 34 | **Weapon::CalculateRoughDirection()** — returns a DIRECTION for phaser AND torpedo. NOT IsFiring, NOT GetFirePosition. |
| +0x8C | 35 | **Weapon::CalculateWeaponAppeal()** (AI target scoring) |
| +0x90 | 36 | **EnergyWeapon::SetPowerSetting(int)** (SWIG binds it on EnergyWeapon, not PhaserBank) |

WeaponSystem's own vtable (different class): +0x8C StartFiring, +0x90 StopFiring,
+0x94 SetGroupFireMode.

**`IsFiring` / `SetFiring` / `GetTargetID` are inline FIELD accessors, not vtable slots**:
is_firing = object **+0x88** (byte), target_id = object **+0x8C**. Any claim that "vtable+0x88 =
IsFiring" is conflating the field offset with the slot offset — they coincide numerically by
coincidence.

## Fire dispatch truth
- `TryFireWeapon` (0x00584E40) calls **only** +0x84 CanFire, +0x7C Fire, +0x78 StopFiring.
  It **never** calls +0x80.
- `UpdateWeapons` (0x00584930) calls FireDumb (+0x80) itself, only when TryFireWeapon returned 0
  AND `WeaponSystem+0xC0 == 0` AND `Weapon::IsDumbFire()` is true. `WeaponSystem+0xC4` is the
  *target* list, iterated inside TryFireWeapon with each entry retried through +0x7C.
- `WeaponSystem::Fire` (0x00584600, SWIG-exposed) is the only fn touching all of
  +0x78/+0x7C/+0x80/+0x84.

## Serialization Methods Summary
| Class | WriteToStream | ReadFromStream | WriteState | ReadState |
|-------|--------------|----------------|------------|-----------|
| Weapon | 0x583400 | 0x583440 | - | - |
| EnergyWeapon | 0x56fe30 | 0x56feb0 | - | - |
| PhaserBank | 0x573040 | 0x5730a0 | - | - |
| PulseWeapon | 0x5769a0 | 0x5769f0 | - | - |
| TractorBeamProjector | 0x5814f0 | 0x581550 | - | - |
| TorpedoTube | 0x57df40 | 0x57dfd0 | - | - |
| WeaponSystem | 0x585a70 | 0x585b80 | 0x585a10 | 0x585a40 |
| PhaserSystem | - | - | 0x5741a0 | 0x5741d0 |
| TorpedoSystem | 0x57b780 | 0x57b7b0 | - | - |
| Torpedo | 0x57a280 | 0x57a400 | (net: 0x579cc0) | - |

## Key Weapon Mechanics
- **Phaser charge**: EnergyWeapon +0xA0=charge, +0xBC=ratio. Discharge scales by power level.
  Non-owner ships recharge with a 1.25x BOOST (DAT_00890550).
- **Torpedo homing**: predicts target position, clamps turn rate. Dumb-fire torpedoes skip guidance.
- **FiringChain**: 32-bit bitmask parsed from a string; groups weapons into fire sequences.
- **Tractor modes**: 0-5, energy at +0xFC (see tractor-and-explosion-audit.md).
- **WeaponHitEvent**: 0x60 bytes. +0x2C=weaponType (0=phaser, 1=torpedo), +0x44=firingPlayerID.

## Technique
`swig_<Class>_<Method>` bodies compile virtual calls as `(**(code **)(*obj + 0xNN))(...)`, giving
**method name -> exact vtable offset** with zero Ghidra byte reads. Non-virtual methods show a direct
`FUN_xxxxxxxx` call; pure field accessors show neither. Use this before guessing slot names.
