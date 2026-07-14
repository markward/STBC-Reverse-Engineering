# Cloaking re-audit vs reference/decompiled — 2026-07-13

Full re-audit of `docs/gameplay/cloaking-state-machine.md` against `reference/decompiled/*.c`
(4 parallel agents: layout/ctor/tick, transitions/events, network/SWIG, visuals/constants).
State machine, field offsets, wire flag, and the 2026-05-28 C1/C2 event corrections all held.
Nine substantive corrections applied. Key facts worth remembering across sessions:

## Class identity (settles the long-running sensor/cloak confusion for good)

Decisive anchors are the SWIG ctor wrappers plus the allocation sizes in the ship subsystem-setup
switch:

| Class | Ship slot | Size | Ctor | Vtable | Property class ID |
|---|---|---|---|---|---|
| ShieldGenerator | +0x2C0 | 0x15C | 0x0056A000 | — | 0x8137 |
| SensorSubsystem | +0x2C8 | 0xCC | 0x00566D10 | 0x00892EAC | 0x8139 |
| CloakingSubsystem | +0x2DC | **0xBC** | 0x0055E2B0 | 0x00892C04 | 0x813A |

**sizeof(CloakingSubsystem) = 0xBC.** Any doc claiming cloak fields at +0xBC/+0xC0/+0xC4/+0xC8 is
reproducing SensorSubsystem's layout. Cloak dtors: 0x0055E430 (base) / 0x0055E400 (scalar deleting).
0x00566E50 is the *sensor* dtor.

## The cascade failure mode to watch for

The 2026-05-28 rev-2 pass corrected the cloak ctor's *address* (0x00566D10 → 0x0055E2B0) but never
re-derived the *body* — so the ctor prose and the object-layout tail stayed SensorSubsystem's for
seven weeks, wearing a `confidence: high` label. **When a doc's function address is corrected,
every claim sourced from the old address is suspect and must be re-derived, not just re-labelled.**

## Fabricated symbols — do not propagate

`DAT_0088D4EC`, `DAT_0088C5AC`, `DAT_00892C94`, `DAT_00892C90`, `DAT_0088CB58`, `DAT_0088BA90`,
`DAT_00888860`, `DAT_00888B54` appear **zero times** in the decompiled corpus. All are inlined
literals. Three of the addresses lie inside vtable regions and cannot be floats — notably
0x00892C90/0x00892C94 sit inside the CloakingSubsystem vtable body (0x00892C04 → next vtable at
0x00892C98). Real values: energy threshold **0.8**, shimmer threshold **0.4**, random scale
**0.4/32767**, decloak coefficients **1.4 / −0.4**, player alpha floor **0.3**, effect-node scale
**1/3**.

## Network facts with OpenBC consequences

- **StateUpdate flag 0x40 replicates `isOn` (+0x9C), the PoweredSubsystem power-enable byte — not a
  cloak field.** The receiver reinterprets it as cloak/decloak. Consequence: disabling the cloak
  subsystem on the host (damage, power-down, death) makes remote clients decloak the ship with no
  cloak command sent. The reader consumes the bit **before** its NULL check on ship+0x2DC, so
  cloakless ships still eat the bit — get this wrong and the whole bitstream desyncs.
- **A second channel exists**: CloakingSubsystem WriteState/ReadState (0x0055F970 / 0x0055F9A0)
  replicate `tryingToCloak` (+0xAD) as a raw byte in the flag-0x20 subsystem round-robin.
- Real inbound handlers are 0x0055F9D0 / 0x0055FA00. `FUN_00549A50` is
  **TacWeaponsCtrl::HandleCloakToggle** (UI, event 0x008000B0) — it was misdocumented as the network
  cloak handler.

## Biggest open gap

**Vtable slots +0x7C / +0x80 at 0x00892C04.** StartCloaking/StopCloaking call them; the network
handlers deliberately bypass them. Nothing in the corpus posts 0x008000E2/0x008000E4, so these are
the only plausible posters — and something must also be flipping `isOn`, or flag 0x40 would never
fire. Needs a Ghidra vtable dump. Closing this closes the local-intent → wire-opcode chain.

## Dataset hygiene

`Handler_PythonEvent_0x06` in `09_multiplayer_game.c` is actually **0x0069FDA0, the generic event
forwarder** (opcodes 0x07–0x12, 0x1B), not the PythonEvent handler (that is FUN_0069F880). The
symbol name actively misleads.
