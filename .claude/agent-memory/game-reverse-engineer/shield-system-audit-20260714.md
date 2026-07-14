# shield-system.md re-audit (2026-07-14) — verdict MOSTLY CONFIRMED, 6 corrections

Audited the **already-corrected** (2026-07-13, C1–C12) `docs/gameplay/shield-system.md`.
Its 12 corrections are essentially all sound. Six residual defects found.

## Settled by SWIG + App.py + ctor chain (do not re-litigate)
- `ShieldClass`: vtable **0x00892f34**, size **0x15C** (scalar dtor 0x0056a160 frees 0x15c),
  IsA **0x8028** (Cast 0x00569fd0). Ancestors (SWIG comment + `class ShieldClass(PoweredSubsystem)`
  in App.py): PoweredSubsystem -> ShipSubsystem -> TGEventHandlerObject -> TGTemplatedAttrObject
  -> TGAttrObject -> TGObject.
- `PoweredSubsystem`: vtable **0x00892d98**, size **0xA8**, ctor 0x00562240. **+0x9C = IsOn,
  ctor default = 1 (ON).** ShieldClass's own fields therefore start exactly at +0xA8.
- `ShieldProperty`: size **0x90** (SWIG `new_ShieldProperty` allocs 0x90). Ancestors
  PoweredSubsystemProperty -> SubsystemProperty -> TGModelProperty -> TGObject. Fields:
  +0x4C ShieldGlowColor[4], +0x5C ShieldGlowDecay, +0x60 MaxShields[6], +0x78 ChargePerSecond[6]
  (ends 0x8F — 0x90 fits exactly). Vtable address still unrecoverable.
- Facing ordinals PINNED by the hardpoint **exporter** (09_multiplayer_game.c ~line 217): each
  `SetMaxShields(<NAME>)` string is paired with a fixed property offset →
  FRONT=0(+0x60) REAR=1(+0x64) TOP=2(+0x68) BOTTOM=3(+0x6C) LEFT=4(+0x70) RIGHT=5(+0x74).
- Hardpoint table (Sovereign/Galaxy/Akira/Warbird/Vor'cha) verified line-by-line — doc exact.
- All 7 `.rdata` float DAT_ addresses the doc struck have **zero** corpus occurrences → the
  strike is correct. `_DAT_008e4e20` (ShieldDelay) and `DAT_008e4e1c` (CloakTime) DO exist.

## THE SIX CORRECTIONS (doc still wrong)

1. **`ShipClass::GetShields` is a DIRECT field read of `ship+0x2C0`.** SWIG 0x00609fe0 does
   `SWIG_NewPointerObj(*(ship+0x2C0))` — no subsystem walk, no `IsA(0x8028)` test. The doc's
   line "Python does not depend on the fixed offset" is FALSE.

2. **`0x0056aad0` = `ShieldClass::GetOppositeShield` (SWIG-proven, 0x006175e0 calls it) and the
   doc omits it entirely.** Worse: its body decompiles as `return facing - 1`, which does NOT
   implement the (0,1)(2,3)(4,5) pairing the doc's facing table asserts (and which my own
   earlier memo asserted — that memo was WRONG). Needs a disassembly pass: either Ghidra
   mis-rendered a 0x10-byte function or this is a shipped bug (GetOppositeShield(FRONT) = -1).

3. **The 7 watchers at ShieldClass+0xDC are `FloatRangeWatcher` (App.py: `GetShieldWatcher` →
   `FloatRangeWatcherPtr`), not an invented "ShieldWatcher".** Ctor wires watchers 0-5 to
   `SingleShieldPercentage[i]` (+0xC0+i*4) and watcher[6] to +0xD8. SWIG-exposed.

4. **OQ4 (`WriteState` 0x0056ae10 source array) is answerable and the doc gives up too early.**
   `docs/protocol/stateupdate-subsystem-wire-format.md` byte-read vtable 0x00892D00+0x70 =
   0x0056D320 → slot **+0x70 = WriteState**, stream = TGBufferStream, **slot +0x54 = WRITE BYTE**
   (not int). So ShieldClass::WriteState = base(0x00562960) + **six bytes** + no-op trailer.
   The 0x60..0x78 induction range is *property* MaxShields coordinates, and the same file uses a
   dual-array walk with a **-0x48 bias** (RedistributeShields line 22712: instance+0xA8 reached
   as property+0x60+0x48). Base sibling 0x0056D320 writes `conditionPct * 255.0` as a byte.
   => wire almost certainly **6 bytes of curShields[i]/maxShields[i] * 255**.

5. **"IsOn is network-replicated" is UNSUPPORTED.** The doc cites deserializer 0x00562830 — but
   that fn calls 0x0056d010, which reads the *property pointer* (stream vtable+0x80) and
   NiAllocs the child array. That is the TGSet/object-graph loader, not a per-tick net read.
   The real ReadState (+0x74) is in the undecompiled gap. Dedicated-server implication #2
   ("shield on/off crosses the wire") is not evidenced.

6. **Ellipsoid producer `0x005abac0` — doc omits two scale multiplications.** Semi-axes
   (ship+0x24C/0x250/0x254) = halfExtent * 1.7320508, **then multiplied by `(ship+0x18)+0x60`
   and again by `(ship+0x1C)+0x60`** (NiAVObject scale). The centre (ship+0x258/0x25C/0x260,
   `in_ECX + 600`) gets both scale factors but NOT the sqrt(3).

## Smaller notes
- `GetShieldFacingFromRay` (0x0056a690): centre is applied as `p - (shipWorldPos - c)` — the
  centre is ADDED pre-rotation. Doc's "quirk" note is right but the SIGN is also unexplained.
- `NormalToFacing` (0x0056a8d0): the 6 candidates live in ONE 6-float stack array at -0x18;
  only slots [3][4][5] are initialized (= Y, Z, X) and the negative pass re-reads them. `local_c`
  (= a[3] = +Y) doubles as the running max ⇒ as literally decompiled, **facing 1 (REAR) is
  unreachable**. Doc's OQ3 is real; do not downgrade it to "almost certainly an artifact".
- AI heuristic 0x00483940: score = `atan((sum_of_other_5 * 0.2) / cur[hitFacing]) / (pi/2)`,
  and **saturates at 1.0** whenever the presented facing is at/below the mean of the other five,
  or shields are off/disabled. Doc omits the ×0.2 (mean) and the saturation branch.
- `FUN_00593c10` splash: the call to `FUN_005afd70` passes the **splash radius** as the
  subsystem-gather radius; Ghidra collapsed the target ptr and the exploder ptr into one var.
- OFFSET-COLLISION TRAP: `DamageableObject+0x154/+0x158` = SplashDamage / SplashDamageRadius
  (SWIG 0x00609200). `ShieldClass+0x154/+0x158` are a DIFFERENT pair (ctor-zeroed, no reader).
- ShieldClass layout hole: **+0x148..+0x14B** is never written by the ctor and is unlisted.
- `FUN_0056bde0`: 5 FloatRangeWatchers on ShipSubsystem base fields +0x64/+0x68/+0x6C/+0x70/+0x74,
  events 0x0080006D..71; thresholds = DisabledPercentage (x2, dir 2 and 1) and 0x358637bd (~1e-6,
  x3). Confirms "watchers, not timers".
- No pre-cascade flag inversion: shield-system.md never cites 0x0097FA88/89/8A.
