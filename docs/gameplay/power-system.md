> [docs](../README.md) / [gameplay](README.md) / power-system.md

---
title: Power & Reactor System — Complete Reverse Engineering
type: reference + explanation
audience: re-engineer
validated: 2026-05-28
methodology: FUNCTION_DOC_WORKFLOW_V5
binary:
  name: stbc.exe
  size: 6182400
  base: 0x00400000
status: partial
evidence:
  - claim: "Power system uses TWO sibling classes under ShipSubsystem: PoweredMaster (reactor + batteries + EPS distributor, vtable 0x0088A1F0, ship+0x2B0, size 0xDC) and PoweredSubsystem (consumer base, vtable 0x00892D98, size 0xA8). NEITHER inherits the other. FUN_00560470 / vtable 0x00892C98 / ship+0x2C4 is HullSubsystem (size 0x88), NOT a reactor."
    address: 0x00563530
    function: PoweredMaster_Ctor
    confidence: high
    note: "D3/D4 (2026-07-13) — SUPERSEDES the 2026-05-28 '3-class architecture' claim. All three ctors (FUN_00560470 Hull, FUN_00562240 PoweredSubsystem, FUN_00563530 PoweredMaster) call FUN_0056B970 (ShipSubsystem base). The 0x005634xx accessors (GetPowerOutput, GetMainBatteryLimit, ...) are PoweredMaster methods reading PoweredMaster->property, so the reactor state lives on PoweredMaster."
  - claim: "Ship__SetupProperties at 0x005B3FB0 installs 12 subsystem slots at ship+0x2B0..+0x2DC with type-ID gate + ctor + vtable per-slot; full slot table v5-validated 2026-05-28"
    address: 0x005B3FB0
    function: Ship__SetupProperties
    confidence: high
    note: "Full disasm of switch body 0x005B402C..0x005B445C decoded; ctor + vtable per slot all byte-confirmed. This is the source of truth for the 12 vtable-to-class-name mappings. Foundation cross-anchor: wire-format-spec.md Named Slot Layout."
  - claim: "PoweredMaster::Update at 0x00563780 (vtable 0x0088A1F0 slot 25) runs main power simulation once per INTERVAL (1.0s constant at 0x00892E20); calls ShipSubsystem::Update, computes elapsed time, runs AddPowerToBatteries + ComputeAvailablePower, updates battery percentages"
    address: 0x00563780
    function: PoweredMaster_Update
    confidence: high
    note: "Renamed this pass."
  - claim: "PoweredSubsystem::Update at 0x00562470 runs every frame; per-frame three-way switch at consumer+0xA0 (powerMode) dispatches to DrawFromMainBattery / DrawFromBackupBattery / DrawFromBackupOnly"
    address: 0x00562470
    function: PoweredSubsystem_Update
    confidence: high
    note: "Decompile confirms three-way switch on param_1[0x28] (= +0xA0). Renamed this pass."
  - claim: "PoweredSubsystem base ctor at 0x00562240 writes vtable 0x00892D98 and initializes consumer state defaults: +0x90=1.0f (powerPercentageWanted), +0x94=1.0f (efficiency), +0x98=1.0f (conditionRatio), +0x9C=1 (isOn), +0xA0=0 (powerMode main-first)"
    address: 0x00562240
    function: PoweredSubsystem_Ctor
    confidence: high
    note: "Stage 1 of init chain confirmed via decompile. Renamed this pass."
  - claim: "PoweredMaster::SetupFromProperty at 0x005636D0 (vtable 0x0088A1F0 slot 22) fills mainBatteryPower=MainBatteryLimit and backupBatteryPower=BackupBatteryLimit at spawn (Stage 2 of init chain)"
    address: 0x005636D0
    confidence: high
    note: "Disasm: CALL 0x005634C0 (GetMainBatteryLimit) -> FSTP [ESI+0xAC]; CALL 0x005634D0 (GetBackupBatteryLimit) -> FSTP [ESI+0xB4]. Function exists at this address but is NOT auto-defined in Ghidra DB; reached via vtable slot 22 pointer at 0x0088A248."
  - claim: "PoweredMaster ctor at 0x00563530 (slot ship+0x2B0, property class 0x813E, instance size 0xDC) writes vtable 0x0088A1F0 and derives DIRECTLY from ShipSubsystem — NOT from PoweredSubsystem"
    address: 0x00563530
    function: PoweredMaster_Ctor
    confidence: high
    note: "D3 (2026-07-13) — CORRECTS the 2026-05-28 claim of PoweredSubsystem inheritance. The ctor calls FUN_0056B970 (ShipSubsystem base), not FUN_00562240 (PoweredSubsystem base), and writes none of the PoweredSubsystem consumer defaults. PoweredMaster is a SIBLING of PoweredSubsystem. Also: ctor seeds +0xC0 (lastUpdateTime) = gameTime - 1.0, so the first Update tick fires immediately."
  - claim: "Slot +0x2C4 is HullSubsystem (alloc 0x88 = bare ShipSubsystem size, property class 0x8138) and CANNOT be the reactor; the reactor/EPS is PoweredMaster at +0x2B0 (alloc 0xDC, property class 0x813E). Alloc sizes in Ship_SetupProperties are the decisive evidence."
    address: 0x005B3FB0
    function: Ship_SetupProperties
    confidence: high
    note: "D4 (2026-07-13). Settles the rev-1/rev-2 flip-flop permanently; leaf #19 was right originally."
  - claim: "12-slot ship subsystem layout binary-truth: +0x2B0 PoweredMaster (0x0088A1F0), +0x2B4 TorpedoSystem (0x00893598), +0x2B8 PhaserSystem (0x00893240), +0x2BC PulseWeaponSystem (0x008933B0), +0x2C0 ShieldGenerator (0x00892F34), +0x2C4 PowerSubsystem reactor (0x00892C98), +0x2C8 SensorSubsystem (0x00892EAC), +0x2CC ImpulseEngineSubsystem (0x00892D10), +0x2D0 WarpEngineSubsystem (0x00893040), +0x2D4 TractorBeamSystem (0x00893794), +0x2D8 RepairSubsystem (0x00892E24), +0x2DC CloakingSubsystem (0x00892C04)"
    address: 0x005B3FB0
    function: Ship__SetupProperties
    confidence: high
    note: "C1 — corrects prior doc Class Hierarchy table which had 8 of 11 vtables paired with WRONG class names. See body Class Hierarchy section."
  - claim: "ShieldGenerator ctor at 0x0056A000 writes vtable 0x00892F34; slot ship+0x2C0; type ID 0x8028"
    address: 0x0056A000
    function: ShieldGenerator_Ctor
    confidence: high
    note: "Renamed this pass."
  - claim: "CloakingSubsystem ctor at 0x0055E2B0 writes vtable 0x00892C04 and at 0x0055E32E sets +0xA0 = 2 (powerMode backup-only); slot ship+0x2DC; type ID 0x8024"
    address: 0x0055E2B0
    function: CloakingSubsystem_Ctor
    confidence: high
    note: "Renamed this pass."
  - claim: "ImpulseEngineSubsystem ctor at 0x00561050 writes vtable 0x00892D10; slot ship+0x2CC; type ID 0x8026"
    address: 0x00561050
    function: ImpulseEngineSubsystem_Ctor
    confidence: high
    note: "Renamed this pass."
  - claim: "RepairSubsystem ctor at 0x00565090 writes vtable 0x00892E24; slot ship+0x2D8; type ID 0x8029"
    address: 0x00565090
    function: RepairSubsystem_Ctor
    confidence: high
    note: "Renamed this pass."
  - claim: "WarpEngineSubsystem ctor at 0x0056DE70 writes vtable 0x00893040; slot ship+0x2D0; type ID 0x8025"
    address: 0x0056DE70
    function: WarpEngineSubsystem_Ctor
    confidence: high
    note: "Renamed this pass."
  - claim: "SensorSubsystem ctor at 0x00566D10 writes vtable 0x00892EAC; slot ship+0x2C8; type ID 0x8023"
    address: 0x00566D10
    function: SensorSubsystem_Ctor
    confidence: high
    note: "Renamed this pass."
  - claim: "TractorBeamSystem ctor at 0x00582080 writes vtable 0x00893794 and at 0x005820B2 sets +0xA0 = 1 (powerMode backup-first); slot ship+0x2D4; type ID 0x8021"
    address: 0x00582080
    function: TractorBeamSystem_Ctor
    confidence: high
    note: "Renamed this pass."
  - claim: "FUN_005638D0 PoweredMaster::AddPowerToBatteries gate is (!GameLive OR IsHost) — recharge runs in single-player and on the HOST only; MP CLIENTS NEVER RECHARGE. Battery charge is host-authoritative."
    address: 0x005638D0
    function: PoweredMaster_AddPowerToBatteries
    confidence: high
    note: "D2 (2026-07-13) — RETRACTS the 2026-05-28 C2 claim, which read the same bytes with inverted flag names and wrongly concluded MP clients recharge. Decompile: if ((DAT_0097fa89 == 0) || (DAT_0097fa8a != 0)) { recharge }, where 0x0097FA89=GameLive and 0x0097FA8A=IsHost."
  - claim: "DrawFromMainBattery (0x00563A70), DrawFromBackupBattery (0x00563BB0), DrawFromBackupOnly (0x00563CB0) all implement host-authority gating (bVar3 mutate-allow, bVar5 early-return-allow); clients CALCULATE projected draws but do NOT mutate authoritative battery state"
    address: 0x00563A70
    function: PoweredMaster_DrawFromMainBattery
    confidence: high
    note: "C3. All three Draw functions start with `bool bVar3=true, bVar5=true; if (DAT_0097FA89!=0) { ... }` host-build conditional that controls subsequent +0xAC/+0xB4 writes. Renamed + plate this pass."
  - claim: "FUN_0055F7F0 is the cloak-decloak shield-restore handler — called only from CloakingSubsystem::Update (FUN_0055E500) at state 5->0 transition; reads ship+0x2C0 (ShieldGenerator) and restores shield power to 1.0 if zeroed; posts events 0x0080007A (cloak status changed) and 0x0080007B (shield enable)"
    address: 0x0055F7F0
    function: CloakDisengageRestoreShield
    confidence: high
    note: "C4 — NOT 'reactor enable guard' as prior doc claimed. Renamed + plate this pass."
  - claim: "Consumer list head/tail labels are REVERSED in prior doc — PoweredMaster+0xC8 is the TAIL (first inserted, untouched) and +0xCC is the HEAD (insertion point, LIFO)"
    address: 0x00563D50
    function: PoweredMaster_SetPowerSource
    confidence: high
    note: "C5. FUN_00563D50: on first insert, param_1[0x32]=local_4 (+0xC8 = first node = tail) and param_1[0x33]=local_4 (+0xCC = head); subsequent inserts back-link old head and update +0xCC. Renamed this pass."
  - claim: "PowerProperty field offsets +0x48 MainBatteryLimit, +0x4C BackupBatteryLimit, +0x50 MainConduitCapacity, +0x54 BackupConduitCapacity, +0x58 PowerOutput — all confirmed via helper functions at 0x005634C0/D0/E0/F0/520"
    address: 0x005634C0
    function: PoweredMaster_GetMainBatteryLimit
    confidence: high
  - claim: "PoweredSubsystem::SetPowerPercentageWanted at 0x00562430 writes +0x90 (powerPercentageWanted) and rescales +0x8C (powerWanted = powerWanted * pct / oldPct) when oldPct != 0.0"
    address: 0x00562430
    function: PoweredSubsystem_SetPowerPercentageWanted
    confidence: high
    note: "Pure local setter — no network call, no event posting. Renamed this pass."
  - claim: "PoweredSubsystem::GetNormalPowerWanted at 0x005623D0 returns property+0x48 if (!IsDisabled && isOn && property!=NULL) else 0"
    address: 0x005623D0
    function: PoweredSubsystem_GetNormalPowerWanted
    confidence: high
    note: "Renamed this pass."
  - claim: "PoweredMaster::ComputeAvailablePower at 0x00563700 computes per-pool min(battery, capacity*ticks); mainConduitCurrent uses MainConduitCapacity*conditionPct (health-scaled); backupConduitCurrent uses raw BackupConduitCapacity"
    address: 0x00563700
    function: PoweredMaster_ComputeAvailablePower
    confidence: high
    note: "Renamed this pass."
  - claim: "PoweredMaster::SetPowerSource at 0x00563D50 allocates 12-byte node from FUN_0054F720 pool and inserts at head (+0xCC) of consumer linked list (LIFO order)"
    address: 0x00563D50
    function: PoweredMaster_SetPowerSource
    confidence: high
  - claim: "Power mode assignments: TractorBeamSystem sets +0xA0=1 (backup-first) at 0x005820B2; CloakingSubsystem sets +0xA0=2 (backup-only) at 0x0055E32E; all other subsystem ctors do NOT touch +0xA0 and inherit mode 0 from base"
    address: 0x005820B2
    confidence: high
  - claim: "Constant INTERVAL = 1.0f at 0x00892E20 (bytes 0x3F800000) controls PoweredMaster::Update interval"
    address: 0x00892E20
    confidence: high
  - claim: "Constant 0.0f at 0x00888B54 (bytes 0x00000000) used for float comparisons"
    address: 0x00888B54
    confidence: high
  - claim: "Constant 1.0f at 0x00888860 (bytes 0x3F800000) used in GetCombinedConditionPercentage"
    address: 0x00888860
    confidence: high
  - claim: "Constant 1.25f at 0x0088BEC0 (bytes 0x3FA00000) — maximum powerPercentageWanted overload cap (125%)"
    address: 0x0088BEC0
    confidence: high
  - claim: "Constant 100.0f at 0x0088CE78 (bytes 0x42C80000) — WriteState power-byte encoding multiplier (int(pct * 100.0))"
    address: 0x0088CE78
    confidence: high
  - claim: "Constant 0.01f at 0x0088D4E4 (bytes 0x3C23D70A) — ReadState power-byte decoding multiplier (byte * 0.01f)"
    address: 0x0088D4E4
    confidence: high
  - claim: "Constant 255.0f at 0x0088B9AC (bytes 0x437F0000) — condition byte multiplier"
    address: 0x0088B9AC
    confidence: high
  - claim: "FUN_0054E690 posts event 0x0080008C (ET_SUBSYSTEM_POWER_CHANGED) carrying powerPctWanted; event is NOT in MultiplayerGame's network-forwarded list — power slider changes propagate ONLY via StateUpdate (opcode 0x1C) round-robin"
    address: 0x0054E690
    confidence: high
    note: "Decompile confirms event creation writes &DAT_0080008C to event+0x10, payload at +0x28 = source->[+0x90] (powerPctWanted). Cross-anchored to docs/protocol/wire-format-spec.md MultiplayerGame forwarded event table."
  - claim: "PoweredSubsystem::WriteState at 0x00562960 (vtable+0x70, round-robin path) writes hasData bit + powerPctByte gated on isOwnShip; PoweredSubsystem::ReadState at 0x005629D0 (vtable+0x74) gates apply on timestamp newer than lastNetworkUpdate"
    address: 0x00562960
    function: PoweredSubsystem_WriteState
    confidence: high
    note: "Cross-anchored from protocol mid #11 (stateupdate-subsystem-wire-format.md), v5-validated 2026-05-28."
  - claim: "FUN_0055F7F0 posts event 0x0080007A (cloak status changed) and event 0x0080007B (shield enable) when restoring shield power after decloak"
    address: 0x0055F7F0
    function: CloakDisengageRestoreShield
    confidence: high
    note: "Partial resolution of prior doc Open Question #1."
companions:
  - docs/protocol/subsystem-integrity-hash.md
  - docs/protocol/wire-format-spec.md
  - docs/protocol/stateupdate.md
  - docs/protocol/stateupdate-subsystem-wire-format.md
  - docs/gameplay/cloaking-state-machine.md
  - docs/gameplay/shield-system.md
  - docs/gameplay/repair-system.md
  - docs/gameplay/combat-mechanics-re.md
---

> [!CAUTION]
> **v5.1 re-audit 2026-07-13 — 4 corrections, 2 of them BEHAVIOUR-CHANGING. Re-verified directly against `reference/decompiled/05_game_mission.c` (all power functions live in that file, not `03_game_objects.c`).**
>
> - **D1 (CRITICAL — flag-name cascade):** This doc used the **pre-cascade, inverted** names for the two globals that gate the whole system. Binary truth: **`0x0097FA89` = GameLive**, **`0x0097FA8A` = IsHost**, `0x0097FA88` = HasLocalPlayer. This doc previously called the latter two `g_IsHost` and `g_IsMultiplayer` respectively. Every gate below has been re-derived. See [§ D1](#d1--flag-name-cascade-corrected-2026-07-13).
> - **D2 (CRITICAL — C2 was inverted):** The old "C2" concluded that MP **clients run battery recharge** and that the gate "likely never excludes anything." **Wrong.** With correct flag names the gate is `(!GameLive) || IsHost` — in a live multiplayer game, **clients never recharge batteries.** Battery charge is host-authoritative. See [§ D2](#d2--addpowertobatteries-is-host-authoritative-corrected).
> - **D3 (HIGH — inheritance):** `PoweredMaster` does **NOT** derive from `PoweredSubsystem`. Its ctor (0x00563530) calls `FUN_0056B970` (ShipSubsystem base ctor) and never writes the PoweredSubsystem consumer defaults. `PoweredMaster` is a **sibling** of `PoweredSubsystem`, both children of `ShipSubsystem`. See [§ Class Hierarchy](#class-hierarchy-v51-corrected-2026-07-13).
> - **D4 (HIGH — the reactor is not at +0x2C4):** There is **no separate "PowerSubsystem reactor" class.** Slot **+0x2C4 is HullSubsystem** (allocated **0x88 bytes** = bare ShipSubsystem size — it is *structurally incapable* of holding the battery fields at +0xAC..+0xD8). The reactor **is** `PoweredMaster` at **+0x2B0** (allocated **0xDC** bytes). This finally settles the rev-1/rev-2 flip-flop; the old "PowerSubsystem (Reactor) Runtime Layout" section has been deleted.
>
> Also corrected this pass: the `DrawFromMainBattery` pseudocode (power-dispensed accounting sits *inside* the host-only guard, and the return value is not what the old pseudocode claimed), and the stale "CASCADE PENDING" line in Related Documentation.

---

> [!NOTE]
> **v5 re-validation 2026-05-28 — 5 corrections including 1 HIGH-PRIORITY vtable-to-class table shift across 8 of 11 subsystem classes + cascade to protocol leaf #19 (subsystem-integrity-hash).** Power model substantively correct (battery/conduit math, powerMode pools, network propagation, init chain, all 7 constants byte-confirmed). 26 Ghidra functions renamed. *(Superseded in part by the v5.1 block above — C2 is retracted, and the "3-class architecture" framing is refined by D3/D4.)*
>
> - **C1 (HIGH)**: Class Hierarchy table paired 8 of 11 subsystem vtables with WRONG class names — circular-shifted mapping. Binary truth now rendered from Ship__SetupProperties (FUN_005B3FB0) decompile + 12 individual ctor disassemblies. **Meta-cascade rev 2 (2026-05-28)**: the slot +0x2C4 row was further reverted — vtable 0x00892C98 IS HullSubsystem (class 0x8027 — "HullClass" vtable strings), NOT PowerSubsystem reactor; the actual reactor (PoweredMaster, class 0x813E) is at +0x2B0 with vtable 0x0088A1F0. The 8-of-11 shift framing still stands; only the +0x2C4 row identity was the load-bearing error in rev 1. See the rev 2 IMPORTANT block in the Cross-doc cascade section.
> - ~~**C2**: AddPowerToBatteries gate is `(!IsHost) || IsMultiplayer` — runs everywhere except SP-host.~~ **RETRACTED by D2 (2026-07-13)** — the flag names were inverted; the true gate is `(!GameLive) || IsHost`, i.e. MP clients never recharge.
> - **C3**: Draw functions (FUN_00563A70 / BB0 / CB0) all implement client-side prediction — clients CALCULATE projected draws via bVar3/bVar5 host-auth gating but do NOT mutate authoritative battery state. Prior doc pseudocode entirely omitted this.
> - **C4**: FUN_0055F7F0 is the cloak-decloak shield-restore handler, NOT a reactor enable guard. Called only from CloakingSubsystem::Update at state 5->0 transition.
> - **C5**: Consumer list head/tail labels are REVERSED — +0xC8 is the TAIL (first inserted), +0xCC is the HEAD (LIFO insertion point).

---

# Power & Reactor System — Complete Reverse Engineering

Reverse-engineered from stbc.exe via Ghidra decompilation, SWIG wrapper analysis, and cross-referenced against shipped hardpoint scripts. All addresses verified against the game binary.

For the clean-room behavioral specification (no addresses, suitable for reimplementation), see the OpenBC repository at `../OpenBC/docs/power-system.md`.

---

## Overview [v5.1 corrected 2026-07-13]

Bridge Commander's power system is built from **two** subsystem classes, which are **siblings**, both deriving directly from `ShipSubsystem`:

1. **PoweredMaster** (vtable 0x0088A1F0, ship+0x2B0, instance size **0xDC**) — this single object is **both the reactor and the EPS distributor**. It owns the `PowerProperty` template, the two batteries, the two conduit budgets, and the consumer linked list. It generates power (scaled by its own damage condition), stores it, and hands it out. It runs the main power simulation tick once per second.
2. **PoweredSubsystem** (vtable 0x00892D98, instance size **0xA8**) — base class for every power-*consuming* subsystem (shields, engines, weapons, sensors, cloak, tractor, repair). Each consumer draws power every frame from the PoweredMaster.

**There is no separate "reactor" class.** Earlier revisions of this doc described a third `PowerSubsystem` class at ship+0x2C4 holding the reactor. That was wrong twice over:

- Slot **+0x2C4 is HullSubsystem** (vtable 0x00892C98, ctor FUN_00560470, allocated **0x88 bytes**). 0x88 is exactly the bare `ShipSubsystem` size, so this object *cannot physically hold* the battery/conduit fields at +0xAC..+0xD8. It is the hull hit-point pool, not a reactor.
- Every battery/conduit/power-output accessor (FUN_005634A0..FUN_00563520) is invoked with `ECX = PoweredMaster`, reading `PoweredMaster->property` (+0x18) — i.e. the `PowerProperty`. The reactor state lives on the PoweredMaster.

Anchors: `Ship_SetupProperties` (FUN_005B3FB0) allocates 0x88 + calls FUN_00560470 for property class **0x8138** → writes ship+0x2C4; and allocates 0xDC + calls FUN_00563530 for property class **0x813E** → writes ship+0x2B0. Both ctors call `FUN_0056B970` (ShipSubsystem base) — neither calls `FUN_00562240` (PoweredSubsystem base).

The power flow is: **PoweredMaster generates (output × its own health) → batteries store → conduits cap the per-second throughput → each PoweredSubsystem draws its share**.

---

## Class Hierarchy [v5.1 corrected 2026-07-13]

### D3/D4 — Corrected inheritance tree (binary truth)

Every ctor below was re-read from `reference/decompiled/05_game_mission.c`. The *first call* in each ctor names its immediate base class; the `*this = &PTR_...` write names its own vtable.

```
ShipSubsystem (vtable 0x00892FC4, size 0x88)          <- base for ALL ship subsystems
  Ctor: FUN_0056B970    Update: FUN_0056BC60 (vslot 25)
  │
  ├── HullSubsystem (vtable 0x00892C98, size 0x88)     <- ship+0x2C4, property class 0x8138
  │     Ctor: FUN_00560470  (calls FUN_0056B970 -> ShipSubsystem)
  │     NOT a reactor. Bare ShipSubsystem size: no power fields exist on it.
  │
  ├── PoweredMaster (vtable 0x0088A1F0, size 0xDC)     <- ship+0x2B0, property class 0x813E
  │     Ctor: FUN_00563530  (calls FUN_0056B970 -> ShipSubsystem, NOT PoweredSubsystem)
  │     Update: FUN_00563780 (vslot 25) — MAIN POWER SIMULATION, 1 Hz
  │     SetupFromProperty: FUN_005636D0 (vslot 22)
  │     THIS IS THE REACTOR + BATTERIES + EPS DISTRIBUTOR.
  │
  └── PoweredSubsystem (vtable 0x00892D98, size 0xA8)  <- base for all power CONSUMERS
        Ctor: FUN_00562240  (calls FUN_0056B970 -> ShipSubsystem)
        Update: FUN_00562470 (vslot 25) — per-frame draw
        │
        ├── ShieldGenerator          (0x00892F34)  ship+0x2C0   ctor FUN_0056A000   prop 0x8137
        ├── SensorSubsystem          (0x00892EAC)  ship+0x2C8   ctor FUN_00566D10   prop 0x8139
        ├── ImpulseEngineSubsystem   (0x00892D10)  ship+0x2CC   ctor FUN_00561050   prop 0x813C
        ├── WarpEngineSubsystem      (0x00893040)  ship+0x2D0   ctor FUN_0056DE70   prop 0x813B
        ├── RepairSubsystem          (0x00892E24)  ship+0x2D8   ctor FUN_00565090   prop 0x813F   size 0xC0
        ├── CloakingSubsystem        (0x00892C04)  ship+0x2DC   ctor FUN_0055E2B0   prop 0x813A   powerMode 2
        ├── TractorBeamSystem        (0x00893794)  ship+0x2D4   ctor FUN_00582080   prop 0x812F/4 powerMode 1
        ├── TorpedoSystem            (0x00893598)  ship+0x2B4   ctor FUN_0057B020   prop 0x8133
        ├── PhaserSystem             (0x00893240)  ship+0x2B8   ctor FUN_00573C90   prop 0x812F/1
        └── PulseWeaponSystem        (0x008933B0)  ship+0x2BC   ctor FUN_005773B0   prop 0x812F/3
```

> **Why "PoweredMaster is a PoweredSubsystem" was wrong (D3):** `FUN_00563530` calls `FUN_0056B970`, not `FUN_00562240`. It also never writes the PoweredSubsystem consumer defaults (`+0x90 = 1.0f`, `+0x94 = 1.0f`, `+0x98 = 1.0f`, `+0x9C = 1`, `+0xA0 = 0`). Confirmed by layout collision: on a *consumer*, `+0xA0` is `powerMode`; on the PoweredMaster, `+0xA0` is `availablePower`. The two classes overlay that offset with different meanings, which is only possible because neither inherits the other.

### Slot table — source of truth (`Ship_SetupProperties`, FUN_005B3FB0)

`Ship_SetupProperties` switches on the **property class ID** (0x812F..0x813F), allocates the instance, calls the ctor, and stores the pointer into the named ship slot. The three weapon types share property class 0x812F and are discriminated by `property+0x4C` (1 = phaser, 3 = pulse, 4 = tractor).

| Property class | Alloc size | Ctor | Ship slot | Class |
|---|---|---|---|---|
| 0x812F (`+0x4C`=1) | 0xF4 | FUN_00573C90 | +0x2B8 | PhaserSystem |
| 0x812F (`+0x4C`=3) | 0xF0 | FUN_005773B0 | +0x2BC | PulseWeaponSystem |
| 0x812F (`+0x4C`=4) | 0x100 | FUN_00582080 | +0x2D4 | TractorBeamSystem |
| 0x8133 | — | FUN_0057B020 | +0x2B4 | TorpedoSystem |
| 0x8137 | — | FUN_0056A000 | +0x2C0 | ShieldGenerator |
| **0x8138** | **0x88** | FUN_00560470 | **+0x2C4** | **HullSubsystem** (not a reactor) |
| 0x8139 | 0xCC | FUN_00566D10 | +0x2C8 | SensorSubsystem |
| 0x813A | — | FUN_0055E2B0 | +0x2DC | CloakingSubsystem |
| 0x813B | — | FUN_0056DE70 | +0x2D0 | WarpEngineSubsystem |
| 0x813C | — | FUN_00561050 | +0x2CC | ImpulseEngineSubsystem |
| 0x813D | 0x88 | FUN_0056B970 | *(none)* | generic ShipSubsystem (unnamed slot) |
| **0x813E** | **0xDC** | FUN_00563530 | **+0x2B0** | **PoweredMaster — the reactor/EPS** |
| 0x813F | 0xC0 | FUN_00565090 | +0x2D8 | RepairSubsystem |

The **0x88 vs 0xDC allocation sizes are the decisive evidence** for D4: the object at +0x2C4 is allocated 0x88 bytes and therefore has no storage at +0xAC (mainBatteryPower) or beyond.

### C1 (2026-05-28) — Vtable-to-class map, retained for history

The prior doc paired 8 of 11 subsystem vtables with the WRONG class names — a circular-shifted mapping. The slot offsets (which ship offset maps to which subsystem) were mostly correct (foundation #1 had already been corrected for the Pulse/Tractor swap). The **vtable-to-class-name** column within the hierarchy block was the load-bearing error.

Binary truth, extracted from Ship__SetupProperties (FUN_005B3FB0) disassembly + 12 individual ctor decompiles:

| Slot | Class | Vtable (binary truth) | Vtable (prior doc) | Status |
|---|---|---|---|---|
| +0x2B0 | **PoweredMaster (Power Reactor)** — class 0x813E | 0x0088A1F0 | 0x88A1F0 | OK (slot/vtable correct; this IS the PowerSubsystem reactor — meta-cascade rev 2) |
| +0x2B4 | TorpedoSystem | 0x00893598 | 0x893630 | **CORRECTION** |
| +0x2B8 | PhaserSystem (was "PhaserController") | 0x00893240 | 0x893240 | OK (name aligned) |
| +0x2BC | PulseWeaponSystem | 0x008933B0 | 0x893794 | **CORRECTION** |
| +0x2C0 | ShieldGenerator | 0x00892F34 | 0x893598 | **CORRECTION** |
| +0x2C4 | **HullSubsystem** (class 0x8027, vtable 0x00892C98 — "HullClass" strings) `[meta-cascade 2026-05-28 (rev 2)]` | 0x00892C98 | 0x892C98 | **CORRECTION (rev 2)** — vtable address unchanged; identity was PowerSubsystem reactor in rev 1, now HullSubsystem |
| +0x2C8 | SensorSubsystem (was "SensorArray") | 0x00892EAC | 0x893040 | **CORRECTION** |
| +0x2CC | ImpulseEngineSubsystem | 0x00892D10 | 0x892FC4 (= ShipSubsystem base) | **CORRECTION** |
| +0x2D0 | WarpEngineSubsystem | 0x00893040 | 0x892E24 | **CORRECTION** |
| +0x2D4 | TractorBeamSystem | 0x00893794 | 0x8936F0 | **CORRECTION** |
| +0x2D8 | RepairSubsystem | 0x00892E24 | 0x892F34 | **CORRECTION** |
| +0x2DC | CloakingSubsystem | 0x00892C04 | 0x892EAC | **CORRECTION** |

> [!IMPORTANT]
> **Meta-cascade revision (2026-05-28, rev 2)** — Slot +0x2C4 row corrected. Sensor/hull RE (see `.claude/agent-memory/game-archaeology-specialist/sensor-hull-subsystem-validation-20260528.md`) definitively proved via vtable literal strings that:
>
> - **PowerSubsystem reactor (class 0x813E PoweredMaster) is at slot +0x2B0** with vtable PTR_FUN_0088A1F0 (NOT at +0x2C4)
> - **HullSubsystem (class 0x8027 with "HullClass" / "_p_HullClass" / "HullClassPtr" vtable strings) is at +0x2C4** with vtable 0x00892C98
>
> The 8-of-11 vtable-shift framing of C1 still stands; only the slot +0x2C4 identity row needed reversion. The earlier framing "+0x2C4: vtable 0x00892C98 = PowerSubsystem Reactor" was wrong — vtable 0x00892C98 IS HullSubsystem, and PoweredMaster (the actual reactor) has vtable 0x0088A1F0 at +0x2B0. The slot offsets in the table remain correct; only the human-readable identity at +0x2C4 was the load-bearing error in rev 1.

Anchor: extracted from Ship__SetupProperties (FUN_005B3FB0) disasm at 0x005B402C..0x005B445C + 12 individual ctor decompiles. Each ctor's vtable write (`MOV [EDI], &PTR_FUN_00xxxxxx`) is the class-defining write.

### Superseded blocks (2026-05-28 C1 tree, type-ID note, leaf-#19 cascade)

The 2026-05-28 pass carried a hierarchy tree that placed a `PowerSubsystem` reactor at ship+0x2C4, plus two long "meta-cascade" blocks arguing about whether +0x2C4 was Hull or Power. **All of that is resolved and has been removed.** The corrected tree and slot table above are the source of truth. Summary of the resolution:

- ship+0x2C4 = **HullSubsystem** (0x88 bytes, property class 0x8138). The leaf-#19 `subsystem-integrity-hash.md` attribution of HullSubsystem to this slot was **right all along**; the rev-1 "correction" that flipped it to a reactor was the error, and it has been withdrawn. **No cascade patch is owed to leaf #19.**
- The reactor is `PoweredMaster` at ship+0x2B0 (0xDC bytes, property class 0x813E).

### Two property namespaces (keep these apart)

Two different `+0x48` fields exist and are easy to conflate:

| Property class | Attached to | `+0x48` means |
|---|---|---|
| **PowerProperty** (class 0x813E) | PoweredMaster (ship+0x2B0) | **MainBatteryLimit** |
| **SubsystemProperty** (per-consumer) | any PoweredSubsystem | **NormalPowerWanted** (power/sec at 100% slider) |

`GetNormalPowerWanted` (FUN_005623D0) reads `+0x48` of the *consumer's* SubsystemProperty. `GetMainBatteryLimit` (FUN_005634C0) reads `+0x48` of the *PoweredMaster's* PowerProperty. Same offset, unrelated meanings.

Likewise, the **property class IDs** (0x812F..0x813F, used by `Ship_SetupProperties`) are a different namespace from the **subsystem instance class IDs** (0x8021..0x8029, returned by `GetClassID`, vtable slot 1). Pre-v5 docs conflated the two.

---

## PowerProperty Field Offsets [v5-validated 2026-05-28, re-confirmed 2026-07-13]

PowerProperty is the read-only template created by `App.PowerProperty_Create()` in hardpoint scripts. It is owned by the **PoweredMaster** (ship+0x2B0) at `+0x18`. It stores the 5 core power parameters.

| Offset | Type | Field | Setter Method | Read by |
|--------|------|-------|---------------|---------|
| +0x48 | float | MainBatteryLimit | SetMainBatteryLimit() | FUN_005634C0 |
| +0x4C | float | BackupBatteryLimit | SetBackupBatteryLimit() | FUN_005634D0 |
| +0x50 | float | MainConduitCapacity | SetMainConduitCapacity() | FUN_005634E0 (raw) / FUN_005634F0 (health-scaled) |
| +0x54 | float | BackupConduitCapacity | SetBackupConduitCapacity() | FUN_00563520 (raw, never scaled) |
| +0x58 | float | PowerOutput | SetPowerOutput() | FUN_005634B0 (health-scaled) |

Example (Sovereign): MainBattery=200,000, BackupBattery=100,000, MainConduit=1,450, BackupConduit=250, PowerOutput=1,200.

Accessor chain (all re-read 2026-07-13): `FUN_005634A0` returns `this+0x18` (the property). `FUN_005634B0` (GetPowerOutput) returns `property[+0x58] * this[+0x34]` — i.e. **reactor output is scaled by the PoweredMaster's own damage condition**. `FUN_005634F0` similarly scales MainConduitCapacity by `this[+0x34]`. `FUN_00563520` returns BackupConduitCapacity **unscaled**.

---
## PoweredMaster (EPS Distributor) Runtime Layout

vtable at 0x0088A1F0. Named slot: ship+0x2B0. This is the central power management object.

| Offset | Type | Field | Notes |
|--------|------|-------|-------|
| +0x00 | ptr | vtable | 0x0088A1F0 |
| +0x18 | ptr | property | PowerProperty* |
| +0x30 | float | condition | Current HP |
| +0x34 | float | conditionPct | Health ratio (0.0–1.0) |
| +0x40 | ptr | ownerShip | Ship* that owns this subsystem |
| +0x88 | ptr | mainBatteryWatcher | FPU watcher pointer (4 bytes, not 12) |
| +0x94 | ptr | backupBatteryWatcher | FPU watcher pointer (4 bytes, not 12) |
| +0xA0 | float | availablePower | Total power available for consumption |
| +0xA4 | float | mainConduitCurrent | Main conduit power remaining this interval |
| +0xA8 | float | backupConduitCurrent | Backup conduit power remaining this interval |
| +0xAC | float | mainBatteryPower | Current main battery charge level |
| +0xB0 | float | mainBatteryPct | mainBatteryPower / mainBatteryLimit |
| +0xB4 | float | backupBatteryPower | Current backup battery charge level |
| +0xB8 | float | backupBatteryPct | backupBatteryPower / backupBatteryLimit |
| +0xBC | float | powerDispensed | Total power dispensed this tick |
| +0xC0 | float | lastUpdateTime | For elapsed time calculation |
| +0xC4 | int | consumerCount | Number of registered power consumers |
| +0xC8 | ptr | consumerListTail | **C5 CORRECTION**: This is the TAIL (first inserted, untouched). Pre-v5 doc said "Head". |
| +0xCC | ptr | consumerListHead | **C5 CORRECTION**: This is the HEAD (insertion point, LIFO). Pre-v5 doc said "Tail". |
| +0xD0 | ptr | freeListHead | Pool allocator free list |
| +0xD4 | ptr | blockListHead | Pool allocator block list (bulk dealloc) `[added 2026-07-13]` |
| +0xD8 | int | poolGrowthSize | **= 2**, set in ctor `[added 2026-07-13]` |

**Instance size: 0xDC** (allocation in `Ship_SetupProperties` case 0x813E), which is exactly `+0xD8 + 4` — the last field. `[added 2026-07-13]`

### Constructor-seeded state (FUN_00563530) `[added 2026-07-13]`

The 2026-05-28 pass omitted the ctor's initial values. All power/battery/conduit fields (+0xA0..+0xBC) and the list fields (+0xC4..+0xD4) are zeroed, `+0xD8` (pool growth) is set to 2, and the two watcher pointers are seeded:

- `+0x88` ← `&this[+0xB0]` (address of `mainBatteryPct`)
- `+0x94` ← `&this[+0xB8]` (address of `backupBatteryPct`)

**Critically: `+0xC0` (lastUpdateTime) is seeded to `gameTime - 1.0`, not to `gameTime`.** Because `PoweredMaster::Update` only runs its simulation when `gameTime - lastUpdateTime > 1.0`, seeding one full interval in the past means **the first power tick fires on the very first frame after spawn** rather than one second later. A reimplementation that seeds `lastUpdateTime = now` will leave every ship with an idle reactor for its first second of life.

Note the batteries are zeroed here — they are filled to their limits later, in `SetupFromProperty` (Stage 2 of the init chain).

Consumer list node layout: `[subsystem_ptr (4), prev (4), next (4)]` — 12 bytes each, allocated from pool at FUN_0054F720.

> **Watcher fields clarification (OQ-3)**: prior doc claimed +0x88 / +0x94 are "12 bytes for FPU watcher container". Binary truth: PoweredMaster ctor sets `param_1[0x22] = param_1 + 0x2C` (+0x88 = `&this[+0xB0]`) and `param_1[0x25] = param_1 + 0x2E` (+0x94 = `&this[+0xB8]`). These are 4-byte pointer fields, not 12-byte container regions. The FPU watcher objects ARE associated with the master, but the watcher class itself is not yet identified — see Open Questions.

---

## PoweredSubsystem (Consumer) Field Offsets [v5-validated 2026-05-28]

Base class for all subsystems that consume power. These fields are inherited by shields, engines, weapons, etc.

| Offset | Type | Field | Notes |
|--------|------|-------|-------|
| +0x18 | ptr | property | Subsystem-specific property |
| +0x30 | float | condition | Current HP |
| +0x34 | float | conditionPct | condition / maxCondition |
| +0x40 | ptr | ownerShip | Ship* |
| +0x84 | float | lastNetworkUpdate | Timestamp of last applied StateUpdate (used in ReadState gate) |
| +0x88 | float | powerReceived | Actual power received this tick |
| +0x8C | float | powerWanted | Power demanded this tick |
| +0x90 | float | powerPercentageWanted | User slider (0.0–1.0+) |
| +0x94 | float | efficiency | powerReceived / powerWanted (0.0–1.0) |
| +0x98 | float | conditionRatio | powerReceived / (normalPower * dt) |
| +0x9C | byte | isOn | Enable/disable toggle |
| +0xA0 | int | powerMode | 0=main first, 1=backup first, 2=backup only |
| +0xA4 | byte | isNetworkable | Controls MP event forwarding |

---

## Key Function Table [v5-validated 2026-05-28]

| Address | Name | Signature | Purpose |
|---------|------|-----------|---------|
| 0x00563780 | PoweredMaster_Update | __thiscall(float dt) | **Main power simulation tick** (once per second) |
| 0x00562470 | PoweredSubsystem_Update | __thiscall(float dt) | Per-consumer power draw (every frame) |
| 0x0056BC60 | ShipSubsystem::Update | __thiscall(float dt) | Base: condition tracking |
| 0x00560470 | HullSubsystem_Ctor | __thiscall(int param) | **Hull** ctor (vtable 0x00892C98, ship+0x2C4, size 0x88). **NOT a reactor** — see D4 |
| 0x00563530 | PoweredMaster_Ctor | __thiscall(int param) | EPS distributor constructor |
| 0x00562240 | PoweredSubsystem_Ctor | __thiscall(int param) | Base consumer constructor |
| 0x005634A0 | PoweredMaster_GetProperty | — | Returns this+0x18 (the PowerProperty) |
| 0x005634B0 | PoweredMaster_GetPowerOutput | — | property+0x58 * conditionPct (+0x34) — reactor output scales with PoweredMaster damage |
| 0x005634C0 | PoweredMaster_GetMainBatteryLimit | — | property+0x48 |
| 0x005634D0 | PoweredMaster_GetBackupBatteryLimit | — | property+0x4C |
| 0x005634E0 | PowerSubsystem::GetMaxMainConduitCapacity | — | property+0x50 (raw); function exists but undefined in Ghidra DB |
| 0x005634F0 | PoweredMaster_GetMainConduitCapacity_Scaled | — | property+0x50 * conditionPct |
| 0x00563520 | PoweredMaster_GetBackupConduitCapacity | — | property+0x54 (raw, not scaled) |
| 0x00563700 | PoweredMaster_ComputeAvailablePower | __thiscall(float ticks) | Compute conduit limits and available pool |
| 0x005638D0 | PoweredMaster_AddPowerToBatteries | __thiscall(float amount) | Recharge main → overflow to backup (gate: `(!GameLive) \|\| IsHost` — **SP + host only; MP clients skip**) |
| 0x00563A70 | PoweredMaster_DrawFromMainBattery | __thiscall(float wanted) | Mode 0: main first, then backup (host-auth gated) |
| 0x00563BB0 | PoweredMaster_DrawFromBackupBattery | __thiscall(float wanted) | Mode 1: backup first, then main (host-auth gated) |
| 0x00563CB0 | PoweredMaster_DrawFromBackupOnly | __thiscall(float wanted) | Mode 2: backup only (host-auth gated) |
| 0x005623D0 | PoweredSubsystem_GetNormalPowerWanted | vslot 30 | Returns property+0x48 if (!IsDisabled && isOn && property!=NULL), else 0 |
| 0x00562430 | PoweredSubsystem_SetPowerPercentageWanted | __thiscall(float pct) | Writes +0x90, rescales +0x8C (pure local — no network call) |
| 0x00563ED0 | PoweredMaster::ComputeTotalPowerWanted | — | Sums NormalPowerWanted * dt across all consumers (function exists at this address but undefined in Ghidra DB — see OQ-4) |
| 0x00563D50 | PoweredMaster_SetPowerSource | — | Adds consumer to head (+0xCC) of LIFO list |
| 0x005636D0 | PoweredMaster::SetupFromProperty | __thiscall | Fills batteries to limit (slot 22 of vtable 0x0088A1F0; not auto-defined in Ghidra DB) |
| 0x0055F7F0 | CloakDisengageRestoreShield | __thiscall | **CORRECTION** — cloak-decloak shield-restore handler, not "reactor enable guard" |
| 0x005644B0 | PowerSubsystem::WriteState | — | Network serialization |
| 0x00564530 | PowerSubsystem::ReadState | — | Network deserialization |
| 0x00562960 | PoweredSubsystem_WriteState | — | Round-robin (flag 0x20) power byte serialization (cross-anchored from protocol mid #11) |
| 0x005629D0 | PoweredSubsystem_ReadState | — | Round-robin (flag 0x20) power byte deserialization (cross-anchored from protocol mid #11) |

---

## Decompiled Pseudocode

### PoweredMaster_Update (FUN_00563780) — Main Power Simulation [v5-validated 2026-05-28]

```c
// vtable 0x0088A1F0, slot 25
// this = PoweredMaster at ship+0x2B0
// Runs once per INTERVAL (1.0 second, constant at 0x00892E20)
void PoweredMaster_Update(PoweredMaster* this, float deltaTime) {
    // Step 1: Call base ShipSubsystem::Update (condition tracking)
    ShipSubsystem_Update(this, deltaTime);   // FUN_0056BC60

    // Step 2: Compute elapsed game time since last update
    float gameTime = g_Clock->gameTime;       // [0x009A09D0]+0x90
    if (gameTime < this->lastUpdateTime)      // +0xC0
        this->lastUpdateTime = gameTime;

    float elapsed = gameTime - this->lastUpdateTime;
    if (elapsed > INTERVAL) {                 // INTERVAL = 1.0f at 0x00892E20
        this->powerDispensed = 0.0;           // +0xBC = reset per interval
        int ticks = (int)(elapsed / INTERVAL);

        if (!IsDisabled()) {                  // FUN_0056C350
            // Compute power output (scaled by reactor health)
            float powerOutput = GetPowerOutput();   // prop+0x58 * condPct
            float rechargeAmount = powerOutput * ticks;
            AddPowerToBatteries(rechargeAmount);    // FUN_005638D0
        }

        // Compute available power for this interval
        float availPower = ComputeAvailablePower(ticks);   // FUN_00563700
        this->availablePower = availPower;     // +0xA0

        // Update lastUpdateTime (wraps to prevent drift)
        this->lastUpdateTime = gameTime - fmod(elapsed, INTERVAL);
    }

    // Step 3: Update battery percentages for display/network
    this->mainBatteryPct = this->mainBatteryPower;
    if (GetMainBatteryLimit() > 0)
        this->mainBatteryPct /= GetMainBatteryLimit();

    this->backupBatteryPct = this->backupBatteryPower;
    if (GetBackupBatteryLimit() > 0)
        this->backupBatteryPct /= GetBackupBatteryLimit();

    // Step 4: Update watcher containers
    FPUWatcher_Update(&this->mainWatcher);     // +0x88
    FPUWatcher_Update(&this->backupWatcher);   // +0x94
}
```

**Precision notes [re-read 2026-07-13]:**

1. **The interval test is strict:** `if (1.0 < gameTime - lastUpdateTime)`. A frame landing exactly on the boundary does *not* tick.
2. **`ticks` is an integer count of whole intervals** (`__ftol` of `elapsed / 1.0`), and it multiplies **both** the recharge amount *and* the conduit budgets. If the game hitches for 2.5 s, the next tick generates 2× output and grants 2× conduit throughput — the system catches up rather than losing the power. The leftover 0.5 s is preserved by the `lastUpdateTime = gameTime - fmod(elapsed, 1.0)` write, so no time is lost to rounding.
3. **`powerDispensed` (+0xBC) is zeroed at the top of each interval**, so it measures dispensation *within the current interval only*.
4. **Steps 3 and 4 run every frame, outside the interval block.** Battery percentages (+0xB0 / +0xB8) and the two watchers therefore refresh at frame rate even though the simulation itself is 1 Hz — this is what keeps the Engineering panel's battery bars smooth.
5. **First tick fires immediately after spawn**, because the ctor seeds `lastUpdateTime = gameTime - 1.0` (see § Constructor-seeded state). A reimplementation seeding it to `gameTime` will stall every reactor for its first second.
6. The disable check is `FUN_0056C350` (IsDisabled) returning 0 → generate. A disabled PoweredMaster still runs steps 2–4 (conduits are still recomputed from whatever charge remains) — **it just stops generating.** Batteries drain but do not refill.

### PoweredSubsystem_Update (FUN_00562470) — Per-Consumer Draw [v5-validated 2026-05-28]

```c
// Called by each powered subsystem's Update (shields, engines, weapons, etc.)
// Runs EVERY FRAME
void PoweredSubsystem_Update(PoweredSubsystem* this, float deltaTime) {
    // Step 1: Call base ShipSubsystem::Update
    ShipSubsystem_Update(this, deltaTime);

    // Step 2: Compute power wanted
    float pctWanted = this->powerPercentageWanted;          // +0x90
    float normalPower = vtable->GetNormalPowerWanted(this); // vslot 30
    float powerWanted = normalPower * pctWanted * deltaTime;
    this->powerWanted = powerWanted;                        // +0x8C

    // Step 3: Request power from master via ship+0x2B0
    Ship* ship = this->ownerShip;                           // +0x40
    PoweredMaster* master = ship->poweredMaster;            // ship+0x2B0

    // Three modes for power draw:
    switch (this->powerMode) {                              // +0xA0
        case 0: this->powerReceived = master->DrawFromMainBattery(powerWanted);   break;
        case 1: this->powerReceived = master->DrawFromBackupBattery(powerWanted); break;
        case 2: this->powerReceived = master->DrawFromBackupOnly(powerWanted);    break;
    }

    // Step 4: Compute efficiency ratio
    if (this->powerWanted > 0.0)
        this->efficiency = this->powerReceived / this->powerWanted;  // +0x94
    else
        this->efficiency = 0.0;

    // Step 5: Compute conditionRatio
    float fullPower = this->frameTime * vtable->GetNormalPowerWanted(this);  // NOTE: +0x3C, not the param
    if (fullPower <= 0.0) this->conditionRatio = 1.0;       // +0x98
    else                  this->conditionRatio = this->powerReceived / fullPower;
}
```

**Precision notes [re-read 2026-07-13]:**

1. **`conditionRatio`'s denominator reads `this->frameTime` (+0x3C), not the `deltaTime` parameter.** `ShipSubsystem::Update` stores the frame delta into +0x3C on entry, so the two are numerically equal in normal operation — but they are *different sources*, and a reimplementation that diverges them (e.g. a fixed-step consumer update inside a variable-step frame) will see the two ratios disagree.
2. **`GetNormalPowerWanted` (vtable+0x78, slot 30) is called twice per update** — once for `powerWanted`, once for `fullPower`. It is not cached. It returns 0 when the subsystem is disabled, off (+0x9C), or has no property, which makes `powerWanted` 0 and forces `efficiency` to 0 and `conditionRatio` to 1.0.
3. **The two ratios mean different things.** `efficiency` (+0x94) = *received / asked-for*, so a subsystem throttled to 20% that gets its full 20% reads `efficiency = 1.0`. `conditionRatio` (+0x98) = *received / what full power would have been*, so the same subsystem reads `conditionRatio = 0.2`. Consumers that scale performance by "am I getting what I asked for" use the former; those that scale by "am I at full strength" use the latter. Conflating them is an easy reimplementation bug.
4. **Sign conventions:** `efficiency` falls to **0.0** when `powerWanted <= 0`, but `conditionRatio` rises to **1.0** when `fullPower <= 0`. They fail in opposite directions by design.

### ComputeAvailablePower (FUN_00563700)

```c
// Called once per INTERVAL to compute how much power subsystems can draw
float ComputeAvailablePower(PoweredMaster* this, float ticks) {
    // Main conduit: limited by mainConduitCapacity * conditionPct * ticks
    float mainMax = GetMainConduitCapacity_Scaled() * ticks;  // prop+0x50 * condPct
    float backupMax = GetBackupConduitCapacity_raw() * ticks; // prop+0x54

    // Main conduit current = min(mainBatteryPower, mainMax)
    float mainAvail = min(this->mainBatteryPower, mainMax);   // +0xAC
    this->mainConduitCurrent = mainAvail;                     // +0xA4

    // Backup conduit current = min(backupBatteryPower, backupMax)
    float backupAvail = min(this->backupBatteryPower, backupMax); // +0xB4
    this->backupConduitCurrent = backupAvail;                 // +0xA8

    return mainAvail + backupAvail;
}
```

**Key insight**: Main conduit capacity is health-scaled (`condPct`), backup conduit capacity is NOT. A damaged reactor reduces main power delivery but backup delivery stays constant.

### D1 — Flag-name cascade (CORRECTED 2026-07-13)

Every gate in this system reads two bytes. Until this pass, this doc used the **inverted** pre-cascade names for both.

| Address | Correct name | Meaning | Name this doc used to use (WRONG) |
|---|---|---|---|
| 0x0097FA88 | **HasLocalPlayer** | 1 = a local player ship exists; 0 = dedicated server | *(never used by the power math, but it gates the flag-0x20 throttle — see below)* |
| **0x0097FA89** | **GameLive** | 1 = a multiplayer game is running; 0 = single-player / menu | ~~g_IsHost~~ |
| **0x0097FA8A** | **IsHost** | 1 = host (with-player or dedicated); 0 = client. **SP defaults to 1.** | ~~g_IsMultiplayer~~ |

**Where these names come from.** The anchor is `PlayWindow::PlayWindow` @ 0x00405C10 (`01_core_engine.c:2020`): when there is **no network object at all** (`DAT_0097fa78 == 0`, i.e. single-player) it sets `HasLocalPlayer=1, IsHost=1, GameLive=0`. Single-player therefore **sets** `0x0097FA8A` — which is why that byte cannot mean "IsMultiplayer", and why `!FA8A` cannot mean "single-player". Corroborated twice over in `09_multiplayer_game.c`: the ObjCreate relay loop (0x0069F620) runs **only** under `FA8A`, and at `0x0069CA60` the branch `FA8A && !FA88` is the one that loads the TGL string **`"Dedicated Server"`** — the binary names the configuration itself.

> ⚠️ **Do not cite `MultiplayerGame_Ctor` @ 0x0069E590 as the proof.** Earlier revisions of this doc did, claiming it "writes them explicitly per mode." It does not — it writes **only `FA89`** (`09_multiplayer_game.c:6317/6321`) and merely *reads* the other two. The MP-mode writer of FA88/FA8A is `MultiplayerGame::Start` @ 0x00438C70, which is **absent from `reference/decompiled/`**. The MP-mode assignments are therefore inferred from consumers (consistently, with no contradicting site), not read from the writer.

Every `DAT_0097FA89` / `DAT_0097FA8A` reference in the pseudocode below has been re-derived with these names.

### D2 — AddPowerToBatteries is HOST-AUTHORITATIVE (CORRECTED)

> [!CAUTION]
> **The old "C2" section is RETRACTED.** It concluded that MP clients run battery recharge and that "in practice this gate likely never excludes anything." Both statements are false, and building to them will desync a reimplementation.

**Binary truth** (FUN_005638D0, first line of body — re-read from `05_game_mission.c` on 2026-07-13):

```c
if ((DAT_0097fa89 == '\0') || (DAT_0097fa8a != '\0')) {
    // recharge logic
}
```

With correct names this is **`(!GameLive) || IsHost`**. Truth table:

| GameLive | IsHost | Gate | Scenario | Recharges? |
|---|---|---|---|---|
| 0 | 1 | TRUE | Single-player (SP defaults IsHost=1) | **YES** |
| 1 | 1 | TRUE | MP host / dedicated server | **YES** |
| 1 | 0 | FALSE | **MP client** | **NO — never** |

**Net effect: in a live multiplayer game, clients do not generate or store power at all.** Battery charge is produced solely by the host and reaches clients via StateUpdate replication. This is coherent with the Draw functions (D3/C3 below), where clients are likewise forbidden from mutating battery levels — together the two form a clean host-authority + client-prediction model.

For a clean-room reimplementation: **the server owns the batteries. Clients must not run the recharge step.**

```c
// Recharges batteries from reactor output.
// Gate: (!GameLive) || IsHost  — i.e. SP and host only; MP clients skip entirely.
void AddPowerToBatteries(PoweredMaster* this, float amount) {
    if ((DAT_0097fa89 == 0) || (DAT_0097fa8a != 0)) {
        float mainSpace = GetMainBatteryLimit() - this->mainBatteryPower;

        if (amount <= mainSpace) {
            this->mainBatteryPower += amount;      // +0xAC
            this->availablePower += amount;        // +0xA0
        } else {
            this->mainBatteryPower = GetMainBatteryLimit();
            this->availablePower += mainSpace;
            float remainder = amount - mainSpace;

            float backupSpace = GetBackupBatteryLimit() - this->backupBatteryPower;
            if (remainder <= backupSpace) {
                this->backupBatteryPower += remainder; // +0xB4
                this->availablePower += remainder;
            } else {
                this->backupBatteryPower = GetBackupBatteryLimit();
                this->availablePower += backupSpace;
                // Excess power is wasted
            }
        }
    }
}
```

### C3/D1 — Host authority + client prediction in the Draw functions [labels corrected 2026-07-13]

All three Draw functions (FUN_00563A70 DrawFromMainBattery, FUN_00563BB0 DrawFromBackupBattery, FUN_00563CB0 DrawFromBackupOnly) open with the same authority preamble. The byte comparisons below are verbatim from the binary; only the *labels* have changed from the 2026-05-28 pass.

```c
bool bVar3 = true;       // "may mutate battery levels"
bool bVar5 = true;       // "may early-return the partial amount when starved"

if (DAT_0097fa89 != '\0') {                                  // GameLive — a MP game is running
    iVar4 = FUN_004069b0();                                  // local player's ship
    iVar2 = *(int *)(in_ECX + 0x40);                         // consumer -> ownerShip

    if (DAT_0097fa8a == '\0') {                              // NOT host  => we are an MP CLIENT
        bVar5 = (iVar2 == iVar4);                            // honest partial only for MY OWN ship
        bVar3 = false;                                       // CLIENTS NEVER MUTATE BATTERIES
    }
    else if ((iVar2 != iVar4)                                // we are HOST, and this is
          && (*(int *)(iVar2 + 0x2e4) != 0)) {               // some OTHER player's ship
        bVar5 = false;                                       // (ship+0x2E4 = NetPlayerID; 0 = AI/no owner)
    }
}
```

Reading it with the corrected names, the design is clean:

| Context | GameLive | IsHost | bVar3 (mutate) | bVar5 (honest partial) |
|---|---|---|---|---|
| Single-player | 0 | — | **true** | true |
| MP host, own/AI ship | 1 | 1 | **true** | true |
| MP host, another player's ship | 1 | 1 | **true** | false |
| **MP client, any ship** | 1 | 0 | **false** | true only for own ship |

**Implication for clean-room.** In a live MP game a client never writes `+0xAC` / `+0xB4`. It still *calls* the Draw function so the consumer can derive `efficiency` and `conditionRatio` locally (client prediction), but authoritative battery levels come from the host via StateUpdate. Combined with D2 (clients don't recharge either), **battery state is 100% host-owned.**

`bVar5` is the subtler half: when it is false, a starved Draw **returns the full requested amount anyway** rather than the partial. That means a host simulating *another player's* ship, and a client simulating *someone else's* ship, both optimistically report "you got everything you asked for" — the truth arrives with the next StateUpdate. Only the machine that owns the ship sees an honest brown-out locally.

### DrawFromMainBattery (FUN_00563A70) — Mode 0 [pseudocode corrected 2026-07-13]

> [!WARNING]
> The 2026-05-28 pseudocode for this function was wrong in three ways: it put `powerDispensed` accounting *outside* the host-only guard, it summed `fromMain + fromBackup` as the starved return value, and it ignored `bVar5` entirely. Corrected below against the decompile.

```c
// Returns the power granted to the consumer. NOTE: this is NOT always the amount
// actually removed from the batteries — see bVar3/bVar5 above.
float DrawFromMainBattery(PoweredMaster* this, float wanted) {
    // [preamble sets bVar3 (may mutate) and bVar5 (may report partial)]

    float mainAvail = this->mainConduitCurrent;        // +0xA4

    // ---- Case 1: main conduit alone can cover it ----
    if (mainAvail >= wanted) {
        this->mainConduitCurrent = mainAvail - wanted; // conduit budget ALWAYS decremented
        if (bVar3) {
            this->mainBatteryPower -= wanted;          // +0xAC  (host only)
            this->powerDispensed   += wanted;          // +0xBC  (host only — inside the guard!)
        }
        return wanted;
    }

    // ---- Case 2: drain main conduit dry, ask backup for the remainder ----
    this->mainConduitCurrent = 0;
    float remaining = wanted - mainAvail;
    if (bVar3)
        this->mainBatteryPower -= mainAvail;           // +0xAC (host only)

    if (this->backupConduitCurrent >= remaining) {     // +0xA8 — backup covers the rest
        this->backupConduitCurrent -= remaining;
        if (bVar3) {
            this->backupBatteryPower -= remaining;     // +0xB4 (host only)
            this->powerDispensed     += wanted;        // (host only)
        }
        return wanted;
    }

    // ---- Case 3: BOTH conduits starved ----
    this->backupConduitCurrent = 0;
    if (bVar3)
        this->powerDispensed += mainAvail;             // only what main actually gave

    if (bVar5)
        return mainAvail;        // honest brown-out: consumer sees the shortfall

    return wanted;               // optimistic: non-owning simulators pretend it was satisfied
}
```

Three behaviours a reimplementation must preserve:

1. **Conduit budgets (`+0xA4` / `+0xA8`) are always decremented, on every machine** — they are per-interval throughput counters, not authoritative state, so they are safe to burn down locally. Only the *batteries* are host-gated.
2. **`powerDispensed` (+0xBC) only accumulates on the host.** A client's telemetry for "power dispensed this interval" stays at zero.
3. **The starved return is `mainAvail`, not `mainAvail + fromBackup`.** In case 3 the backup conduit contributes nothing to the returned figure — the binary zeroes it and never adds it in.

> **Decompiler artifact, flagged:** in case 3 the raw output contains a self-assignment `*(+0xb4) = *(+0xb4);` inside the `bVar3` guard. This is almost certainly a dead store left by the optimizer (the backup battery should logically be debited by whatever the backup conduit still held, which is zero at that point in the starved path). It has no observable effect; a reimplementation should simply not debit the backup battery in the starved branch.

### DrawFromBackupBattery (FUN_00563BB0) — Mode 1

Same logic as DrawFromMainBattery but tries backup conduit first, then falls back to main. Same C3 bVar3/bVar5 gating around battery mutations. Used by subsystems that prefer backup power (e.g., tractor beam).

### DrawFromBackupOnly (FUN_00563CB0) — Mode 2

Only draws from backup conduit. If backup is depleted, returns 0 — does NOT fall back to main. Same C3 bVar3/bVar5 gating around `+0xB4` mutations. Used for subsystems that must not touch main power (cloaking device).

---

## Power Flow Diagram

```
Per-second tick (FUN_00563780 PoweredMaster_Update):
  1. GENERATE: powerOutput * condPct  →  add to main battery, overflow to backup
                                         [gated by (!GameLive) || IsHost
                                          => SP and HOST only; MP clients never generate]
  2. COMPUTE:  mainConduit = min(mainBattery, mainCapacity * condPct)
              backupConduit = min(backupBattery, backupCapacity)
              availablePower = mainConduit + backupConduit
  3. (consumers run their own Updates)

Per-frame (FUN_00562470 each PoweredSubsystem_Update):
  1. DEMAND: normalPowerPerSecond * percentageWanted * deltaTime
  2. DRAW:   mode 0 → main first, then backup
            mode 1 → backup first, then main
            mode 2 → backup only
            [bVar3 controls whether battery is mutated — clients calculate, host mutates]
  3. RATIO:  efficiency = received / wanted (0.0–1.0)
  4. EFFECT: subsystem performance scales by efficiency
```

---

## Consumer Registration (SetPowerSource, FUN_00563D50) [v5-validated 2026-05-28]

Each PoweredSubsystem registers itself with the PoweredMaster during `SetupFromProperty` (vtable slot 22). The master maintains a doubly-linked list of all consumers at +0xC4 (count) / +0xC8 (tail) / +0xCC (head). List nodes are 12 bytes: `[subsystem_ptr, prev, next]`, allocated from a pool at FUN_0054F720.

> **C5 — head/tail labels reversed in prior doc.** Per FUN_00563D50:
>
> ```c
> // On first insert (param_1[0x32] == NULL):
> param_1[0x32] = local_4;   // +0xC8 first set = TAIL (first node)
> param_1[0x33] = local_4;   // +0xCC first set = HEAD
>
> // On subsequent inserts (param_1[0x33] != NULL):
> *(undefined4 **)(param_1[0x33] + 4) = local_4;   // old_head->[+4] = new_head — back-link
> param_1[0x33] = local_4;                          // +0xCC = new HEAD (LIFO insertion)
> // node layout: [data:0, prev:4, next:8]
> ```
>
> So inserts grow at +0xCC (the head). +0xC8 remains pointing to the FIRST inserted node = the TAIL. Prior doc's labels were SWAPPED. The data structure is still correctly characterized as a doubly-linked list with pool-allocated nodes; only the head/tail labels needed swapping.

---

## Low-Power Behavior

- **Graceful degradation**: Each PoweredSubsystem gets partial power. The `efficiency` field (+0x94) = `powerReceived / powerWanted`, which scales subsystem performance.
- **No hard cutoff**: Subsystems don't turn off at zero power. They get `efficiency = 0.0` which makes them non-functional through their own logic (shields don't recharge, weapons don't charge, engines provide no thrust).
- **Battery depletion**: When both batteries hit zero, `mainConduitCurrent` and `backupConduitCurrent` both go to zero, so all subsystems receive 0 power.
- **Priority by draw order**: Since consumers draw per-frame and the conduit pools deplete as they draw, the order in which subsystems run their Update determines who gets power first during shortages. This is effectively the linked list insertion order.
- **Health scaling asymmetry**:
  - Reactor `PowerOutput` is scaled by `conditionPct`
  - Main conduit capacity IS scaled by `conditionPct` (via FUN_005634F0)
  - Backup conduit capacity is NOT scaled (via FUN_00563520, returns raw property+0x54)

---

## Power Initialization on Ship Spawn [v5-validated 2026-05-28]

Every ship spawns with all subsystems at 100% power, batteries full, and all consumers enabled. This is established through a four-stage initialization sequence.

### Stage 1: PoweredSubsystem Constructor (FUN_00562240) [v5-validated 2026-05-28]

The constructor chain (FUN_00562240 → FUN_0056B970) initializes every powered subsystem with these defaults:

| Offset | Type | Value | Field | Notes |
|--------|------|-------|-------|-------|
| +0x88 | float | 0.0 | powerReceived | No power received yet |
| +0x8C | float | 0.0 | powerWanted | No demand computed yet |
| +0x90 | float | 1.0 | powerPercentageWanted | 100% slider (IEEE 0x3F800000) |
| +0x94 | float | 1.0 | efficiency | Starts at full efficiency |
| +0x98 | float | 1.0 | conditionRatio | Starts at full condition |
| +0x9C | byte | 1 | isOn | Subsystem enabled |
| +0xA0 | int | 0 | powerMode | Mode 0 (main-first) |

**Key**: `powerPercentageWanted = 1.0f` at construction means every slider defaults to 100% without any explicit setter call.

### Stage 2: SetupFromProperty (FUN_00562390 / FUN_005636D0) [v5-validated 2026-05-28]

When `SetupFromProperty` (vtable slot 22) runs for each PoweredSubsystem, it reads the already-initialized `+0x90` value and computes `powerWanted = normalPower * powerPercentageWanted`. Since `+0x90 = 1.0` from the constructor, this naturally produces `powerWanted = normalPower * 1.0`.

For the PoweredMaster (EPS distributor), `SetupFromProperty` (FUN_005636D0, vtable slot 22 of 0x0088A1F0) fills both batteries to maximum capacity:

- `CALL 0x005634C0` (GetMainBatteryLimit) → `FSTP [ESI+0xAC]` → `mainBatteryPower = MainBatteryLimit`
- `CALL 0x005634D0` (GetBackupBatteryLimit) → `FSTP [ESI+0xB4]` → `backupBatteryPower = BackupBatteryLimit`

Note: FUN_005636D0 is real code at this address but is NOT auto-defined as a function in the current Ghidra DB. It's reached via vtable slot 22 pointer at 0x0088A248. The doc's address is correct; this is a Ghidra-DB artifact, not a doc error.

### Stage 3: Ship::SetupProperties (FUN_005B0110)

After all subsystems are constructed and linked, `SetupProperties` redundantly iterates ALL powered subsystems and calls `SetPowerPercentageWanted(1.0)` on each one. This is a safety net — the constructor already set 1.0, so this is a no-op in normal operation.

### Stage 4: Cloak-Decloak Shield Restore (FUN_0055F7F0) [v5-validated 2026-05-28]

### C4 — FUN_0055F7F0 is the cloak-decloak shield-restore handler, NOT a reactor enable guard

**Prior doc** (line 444): "When the reactor is enabled, a guard check at FUN_0055F7F0 forces `powerPercentageWanted = 1.0` if the current value is `<= 0.0`."

**Binary truth**: FUN_0055F7F0 is called from exactly one place — CloakingSubsystem::Update (FUN_0055E500) at the state-5 → state-0 transition (decloak complete). It is the SHIELDS-COME-BACK-ON-AFTER-DECLOAK mechanism. It is NOT triggered by reactor enable, and it does NOT operate on the reactor.

Body of FUN_0055F7F0:

1. Zeros `consumer->[+0xB0]` (cloak counter)
2. Posts event **0x0080007A** (cloak status changed)
3. Reads `ship+0x2C0` = ShieldGenerator (per binary-truth slot table, C1 above)
4. If `shield->powerPctWanted (+0x90) <= 0`, calls `SetPowerPercentageWanted(1.0)` on the SHIELD (not the reactor)
5. Posts event **0x0080007B** (shield enable)

Renamed in Ghidra to `CloakDisengageRestoreShield` + plate added. See [docs/gameplay/cloaking-state-machine.md](cloaking-state-machine.md) for the cloak state machine itself.

### Initialization Order Summary

```
1. PoweredSubsystem ctor (FUN_00562240)
   └── +0x90=1.0, +0x9C=1, +0xA0=0    ← defaults baked in constructor

2. SetupFromProperty (FUN_00562390 / FUN_005636D0)
   ├── PoweredSubsystem: powerWanted = normalPower * 1.0
   └── PoweredMaster: mainBattery=limit, backupBattery=limit

3. Ship::SetupProperties (FUN_005B0110)
   └── ForEach(subsystem): SetPowerPercentageWanted(1.0)  ← redundant safety

4. CloakDisengageRestoreShield (FUN_0055F7F0)
   └── Called only at cloak state 5→0 transition; restores SHIELD power.
       Not part of normal ship spawn init.
```

**Result**: Ship spawns with 100% power to all subsystems, batteries full, mode 0 (main-first), all enabled. This is what the player sees on the F5 Engineering panel immediately after spawn.

---

## Player Power Adjustment

Players adjust power via the F5 Engineering panel (Power Transmission Grid). Two input paths converge on the same setter function, and the 0%–125% range is enforced client-side.

### Input Paths

#### Path A: C++ Slider (EngPowerCtrl widget)

The mouse-draggable slider bars in the F5 panel are C++ `EngPowerCtrl` widgets. When the player drags a slider:

```
EngPowerCtrl::HandlePowerChange (FUN_0054DDE0)
  → identifies subsystem from slider bar (hash table at +0x58)
  → resolves subsystem group (weapons/engines/single)
  → calls SetPowerPercentageWanted (FUN_00562430) for each subsystem in group
  → posts ET_SUBSYSTEM_POWER_CHANGED (0x0080008C) event
    source = subsystem, destination = ship, float = new percentage
  → calls CallNextHandler (event chain)
```

The C++ slider performs its own range validation in `HandlePowerChange`, preventing values outside the valid range. The maximum of 1.25 comes from a float constant at 0x0088BEC0 (`1.25f`).

#### Path B: Keyboard Hotkeys (Python)

Keyboard shortcuts fire `ET_MANAGE_POWER` events, handled by `EngineerMenuHandlers.ManagePower()`:

```python
# EngineerMenuHandlers.py:376-461
def ManagePower(pObject, pEvent):
    group = int(pEvent.GetInt() / 2)    # 0=weapons, 1=engines, 2=sensors, 3=shields
    direction = pEvent.GetInt() % 2     # 0=decrease, 1=increase

    fPercentWanted += (-0.25 if direction==0 else +0.25)

    # Hard clamp
    if fPercentWanted < 0.0:  fPercentWanted = 0.0
    if fPercentWanted > 1.25: fPercentWanted = 1.25

    SetPowerToSubsystem(pSubsystem, fPercentWanted)
```

### ET_MANAGE_POWER Int Encoding

The `pEvent.GetInt()` value encodes both group and direction:

| Int Value | int/2 → Group | int%2 → Direction | Meaning |
|-----------|---------------|-------------------|---------|
| 0 | 0 → Weapons | 0 → Decrease | Weapons −25% |
| 1 | 0 → Weapons | 1 → Increase | Weapons +25% |
| 2 | 1 → Engines | 0 → Decrease | Engines −25% |
| 3 | 1 → Engines | 1 → Increase | Engines +25% |
| 4 | 2 → Sensors | 0 → Decrease | Sensors −25% |
| 5 | 2 → Sensors | 1 → Increase | Sensors +25% |
| 6 | 3 → Shields | 0 → Decrease | Shields −25% |
| 7 | 3 → Shields | 1 → Increase | Shields +25% |

Values ≥ 8 are ignored (early return at line 377).

### Subsystem Grouping

- **Weapons group** (int/2 == 0): ALL weapon subsystems (phasers, torpedoes, pulse weapons) are set to the same percentage simultaneously
- **Engines group** (int/2 == 1): Impulse AND warp engines are set together
- **Sensors** (int/2 == 2): Standalone
- **Shields** (int/2 == 3): Standalone

### Bounds Enforcement (0.0–1.25)

The valid power range is **0% to 125%** (0.0 to 1.25f). Enforcement occurs at three levels:

| Level | Mechanism | Notes |
|-------|-----------|-------|
| Python keyboard | Explicit `if fPercentWanted < 0.0` / `> 1.25` clamp | EngineerMenuHandlers.py:425-428 |
| C++ slider | HandlePowerChange (FUN_0054DDE0) validates range | Uses constant 1.25f at 0x0088BEC0 |
| Network wire | Power byte encodes `(int)(pct * 100.0)`, range 0-125 | Byte naturally caps at 255, but 125 is practical max |
| Server | **No enforcement** | Host applies whatever the client sends |

The 125% overload mechanic is visible in the F5 panel as an orange/red zone past the 100% mark. Overclocking increases demand above the normal power budget, accelerating battery drain.

### SetPowerToSubsystem Boundary Behavior

The Python `SetPowerToSubsystem()` function (EngineerMenuHandlers.py:442-461) handles the on/off transition at boundaries:

```python
def SetPowerToSubsystem(pSubsystem, fPercentWanted):
    pSubsystem.SetPowerPercentageWanted(fPercentWanted)
    if (not pSubsystem.IsOn() and fPercentWanted > 0.0):
        pSubsystem.TurnOn()       # → fires SubsystemStatus opcode 0x0A
    if (fPercentWanted == 0.0):
        pSubsystem.TurnOff()      # → fires SubsystemStatus opcode 0x0A
```

- Setting to 0% → `TurnOff()` → SubsystemStatus (opcode 0x0A) is network-forwarded immediately
- Setting to >0% on a disabled subsystem → `TurnOn()` → opcode 0x0A forwarded immediately
- The on/off toggle has **instant network propagation** (dedicated opcode), while the power percentage propagates via StateUpdate round-robin (1-2 second delay)

---

## Confirmed Constants [v5-validated 2026-05-28]

All 7 constants byte-confirmed at their cited `.rdata` addresses:

| Address | Bytes | Value | Used As |
|---------|-------|-------|---------|
| 0x00892E20 | 0x3F800000 | 1.0f | INTERVAL — power sim runs once per second |
| 0x00888B54 | 0x00000000 | 0.0f | Zero constant for float comparisons |
| 0x00888860 | 0x3F800000 | 1.0f | Used in GetCombinedConditionPercentage |
| 0x0088BEC0 | 0x3FA00000 | 1.25f | Maximum powerPercentageWanted (125% overload cap) |
| 0x0088CE78 | 0x42C80000 | 100.0f | WriteState: `(int)(pct * 100.0)` encoding multiplier |
| 0x0088D4E4 | 0x3C23D70A | 0.01f | ReadState: `byte * 0.01f` decoding multiplier |
| 0x0088B9AC | 0x437F0000 | 255.0f | Condition byte: `(condition/maxCondition) * 255.0` |

---

## Python API Surface

### PowerSubsystem (SWIG, `reference/scripts/App.py` lines 5710-5760)

**Getters:**
- `GetMainBatteryPower()` — Current main battery charge level
- `GetBackupBatteryPower()` — Current backup battery charge level
- `GetPowerOutput()` — Reactor power generation rate (health-scaled)
- `GetMainBatteryLimit()` — Maximum main battery capacity
- `GetBackupBatteryLimit()` — Maximum backup battery capacity
- `GetMaxMainConduitCapacity()` — Max main conduit (raw, not health-scaled)
- `GetMainConduitCapacity()` — Current main conduit remaining this interval
- `GetBackupConduitCapacity()` — Current backup conduit remaining this interval
- `GetAvailablePower()` — Total available (main + backup conduit)
- `GetPowerWanted()` — Total power requested by all subsystems
- `GetPowerDispensed()` — Total power delivered this interval
- `GetConditionPercentage()` — Reactor health (0.0–1.0)

**Setters:**
- `SetMainBatteryPower(float)` — Set current main battery charge
- `SetBackupBatteryPower(float)` — Set current backup battery charge
- `SetAvailablePower(float)` — Set available power reserve

**Battery manipulation:**
- `AddPower(float)` — Add power to main battery
- `DeductPower(float)` — Remove power from system
- `StealPower(float)` — Drain from main battery
- `StealPowerFromReserve(float)` — Drain from backup battery

**Watchers:**
- `GetMainBatteryWatcher()` — Event trigger on main battery changes
- `GetBackupBatteryWatcher()` — Event trigger on backup battery changes

### PowerProperty (SWIG, lines 9776-9802)

- `Get/SetMainBatteryLimit(float)`
- `Get/SetBackupBatteryLimit(float)`
- `Get/SetMainConduitCapacity(float)`
- `Get/SetBackupConduitCapacity(float)`
- `Get/SetPowerOutput(float)`

### PoweredSubsystem (inherited by all consumers)

- `GetNormalPowerWanted()` — Base power requirement from hardpoint
- `GetPowerPercentageWanted()` — User slider (0.0–1.0+)
- `SetPowerPercentageWanted(float)` — Set user slider
- `GetNormalPowerPerSecond()` — Same as NormalPowerWanted (alias)

---

## Ship Power Parameters (All Hardpoints)

> [!NOTE]
> The tables below (OQ-5) are sourced from shipped hardpoint scripts (`scripts/Custom/Ships/*.py`), NOT stbc.exe. They were NOT re-validated this pass. Values match the pre-v5 doc; format-only changes here.

### Playable Ships

| Ship | Faction | MainBattery | BackupBattery | MainConduit | BackupConduit | PowerOutput |
|------|---------|-------------|---------------|-------------|---------------|-------------|
| Enterprise-E | Fed | 300,000 | 120,000 | 1,900 | 300 | 1,600 |
| Galaxy | Fed | 250,000 | 80,000 | 1,200 | 200 | 1,000 |
| Sovereign | Fed | 200,000 | 100,000 | 1,450 | 250 | 1,200 |
| Geronimo | Fed | 240,000 | 80,000 | 1,200 | 200 | 1,000 |
| Nebula | Fed | 100,000 | 150,000 | 1,000 | 200 | 800 |
| Akira | Fed | 150,000 | 50,000 | 900 | 100 | 800 |
| Ambassador | Fed | 200,000 | 50,000 | 700 | 100 | 600 |
| Peregrine | Fed | 50,000 | 200,000 | 900 | 100 | 800 |
| Shuttle | Fed | 20,000 | 10,000 | 140 | 40 | 100 |
| Warbird | Rom | 100,000 | 200,000 | 1,700 | 300 | 1,500 |
| Vor'cha | Kli | 100,000 | 100,000 | 900 | 200 | 800 |
| Bird of Prey | Kli | 80,000 | 40,000 | 470 | 70 | 400 |
| Keldon | Card | 140,000 | 50,000 | 700 | 100 | 600 |
| Galor | Card | 120,000 | 50,000 | 550 | 150 | 500 |
| Matan Keldon | Card | 160,000 | 50,000 | 1,200 | 600 | 900 |
| Cardassian Hybrid | Card | 160,000 | 50,000 | 1,100 | 100 | 1,000 |
| Kessok Heavy | Kes | 100,000 | 100,000 | 1,500 | 100 | 1,400 |
| Kessok Light | Kes | 120,000 | 80,000 | 1,000 | 50 | 900 |
| Marauder | Fer | 140,000 | 100,000 | 900 | 200 | 700 |
| Sunbuster | — | 200,000 | 50,000 | 1,550 | 100 | 1,500 |
| Transport | — | 120,000 | 50,000 | 800 | 100 | 700 |
| Freighter | — | 70,000 | 40,000 | 650 | 400 | 600 |
| Cardassian Freighter | Card | 50,000 | 10,000 | 400 | 200 | 400 |
| Escape Pod | — | 50,000 | 20,000 | 200 | 100 | 100 |
| Probe | — | 8,000 | 4,000 | 100 | 100 | 15 |
| Probe 2 | — | 8,000 | 4,000 | 100 | 100 | 15 |

### Stations

| Station | MainBattery | BackupBattery | MainConduit | BackupConduit | PowerOutput |
|---------|-------------|---------------|-------------|---------------|-------------|
| Federation Starbase | 800,000 | 200,000 | 5,500 | 500 | 5,000 |
| Federation Outpost | 100,000 | 20,000 | 1,700 | 200 | 1,500 |
| Cardassian Starbase | 200,000 | 200,000 | 2,500 | 500 | 2,000 |
| Cardassian Station | 150,000 | 150,000 | 1,300 | 300 | 1,000 |
| Cardassian Outpost | 50,000 | 100,000 | 1,600 | 200 | 1,500 |
| Cardassian Facility | 400,000 | 50,000 | 1,000 | 600 | 1,500 |
| Space Facility | 400,000 | 200,000 | 3,000 | 1,500 | 2,000 |
| Drydock | 50,000 | 5,000 | 650 | 50 | 600 |
| Comm Array | 10,000 | 5,000 | 700 | 200 | 600 |
| Comm Light | 180,000 | 5,000 | 1,000 | 400 | 600 |
| Kessok Mine | 40,000 | 20,000 | 350 | 50 | 300 |

### Non-Combatants (Generic Template / Asteroids)

All use: MainBattery=70,000, BackupBattery=10,000, MainConduit=400, BackupConduit=200, PowerOutput=100.

---

## Subsystem Power Consumption (NormalPowerPerSecond)

> [!NOTE]
> These tables (OQ-5) are also sourced from hardpoint scripts and were NOT re-validated this pass.

### Federation Ships

| Subsystem | Sovereign | Enterprise-E | Galaxy | Nebula | Akira | Ambassador |
|-----------|-----------|-------------|--------|--------|-------|------------|
| Shields | 450 | 300 | 400 | 250 | 300 | 200 |
| Sensors | 150 | — | 100 | 100 | 150 | 50 |
| Impulse | 200 | — | 150 | 100 | 50 | 100 |
| Phasers | 400 | — | 300 | 200 | 200 | 150 |
| Torpedoes | 150 | — | 100 | 150 | 100 | 100 |
| Tractors | 700 | — | 600 | 400 | 600 | 600 |
| Repair | 1 | 1 | 1 | 1 | 1 | 1 |
| Warp | 0 | — | 0 | 0 | 0 | 0 |
| **Total** | **2,051** | **301+** | **1,651** | **1,201** | **1,301** | **1,101** |

*Enterprise-E inherits most values from Sovereign parent; only overrides shown.*

### Klingon Ships

| Subsystem | Vor'cha | Bird of Prey |
|-----------|---------|-------------|
| Shields | 250 | 180 |
| Sensors | 100 | 50 |
| Impulse | 100 | 50 |
| Disruptor Beams | 50 | — |
| Disruptor Cannons | 150 | 80 |
| Torpedoes | 150 | 50 |
| Tractors | 700 | — |
| Cloak | 700 | 380 |
| Repair | 1 | 1 |
| Warp | 0 | 0 |
| **Total (no cloak)** | **1,301** | **411** |
| **Total (cloaked)** | **2,001** | **791** |

### Romulan

| Subsystem | Warbird |
|-----------|---------|
| Shields | 400 |
| Sensors | 200 |
| Impulse | 300 |
| Disruptor Beams | 100 |
| Disruptor Cannons | 200 |
| Torpedoes | 150 |
| Tractors | 800 |
| Cloak | 1,000 |
| Repair | 1 |
| Warp | 0 |
| **Total (no cloak)** | **2,151** |
| **Total (cloaked)** | **3,151** |

### Cardassian Ships

| Subsystem | Keldon | Galor |
|-----------|--------|-------|
| Shields | 200 | 200 |
| Sensors | 50 | 50 |
| Impulse | 70 | 50 |
| Torpedoes | 70 | 50 |
| Compressors | 200 | 150 |
| Tractors | 400 | — |
| Repair | 1 | 1 |
| Warp | 0 | 0 |
| **Total** | **991** | **501** |

### Ferengi

| Subsystem | Marauder |
|-----------|----------|
| Shields | 200 |
| Sensors | 100 |
| Impulse | 50 |
| Phasers | 100 |
| Plasma Emitters | 200 |
| Tractors | 2,000 |
| Repair | 1 |
| Warp | 0 |
| **Total** | **2,651** |

*Note: Marauder tractors draw 2,000/sec — highest single-subsystem draw in the game.*

### Kessok

| Subsystem | Kessok Heavy |
|-----------|-------------|
| Shields | 500 |
| Sensors | 200 |
| Impulse | 200 |
| Positron Beams | 200 |
| Torpedoes | 200 |
| Cloak | 1,300 |
| Repair | 50 |
| Warp | 0 |
| **Total (no cloak)** | **1,350** |
| **Total (cloaked)** | **2,650** |

---

## Power Budget Analysis

Ships are designed to run at a power deficit under full combat load, slowly draining batteries:

| Ship | Output | Total Draw | Deficit | Main Battery Drain Time |
|------|--------|-----------|---------|------------------------|
| Sovereign | 1,200 | 2,051 | -851 | ~235s (3m 55s) |
| Enterprise-E | 1,600 | ~2,051 | -451 | ~665s (11m 5s) |
| Galaxy | 1,000 | 1,651 | -651 | ~384s (6m 24s) |
| Warbird | 1,500 | 2,151 | -651 | ~154s (2m 34s) |
| Warbird (cloaked) | 1,500 | 3,151 | -1,651 | ~61s (1m 1s) |
| Vor'cha | 800 | 1,301 | -501 | ~200s (3m 20s) |
| Bird of Prey | 400 | 411 | -11 | ~7,273s (~2h) |
| Keldon | 600 | 991 | -391 | ~358s (5m 58s) |
| Marauder | 700 | 2,651 | -1,951 | ~72s (1m 12s) |

*Drain time = MainBatteryLimit / deficit. Real drain is slower because some subsystems are not always active (tractors, torpedoes).*

---

## AdjustPower Algorithm (PowerDisplay.py, Python-Side)

The `AdjustPower` function in `PowerDisplay.py` (lines 876–956) runs on the client to auto-balance power when demand exceeds supply:

```python
def AdjustPower(lSystems):
    # 1. Calculate each subsystem's share of total normal power
    for pSystem in lSystems:
        dPower[pSystem] = pSystem.GetNormalPowerWanted()
        fNormTotalPower += dPower[pSystem]

    # Normalize to percentages
    for pSystem in lSystems:
        dPower[pSystem] = dPower[pSystem] / fNormTotalPower

    # 2. Check for deficit
    fTotalPower = SUM(GetNormalPowerWanted() * GetPowerPercentageWanted())
    fPowerDeficit = fTotalPower - (MainConduit + BackupConduit)

    # 3. If deficit > 1% of total power:
    if fPowerDeficit > fTotalPower * 0.01:
        for pSystem in lSystems:
            fPowerReduction = dPower[pSystem] * fPowerDeficit  # proportional
            fNewPower = max(NormalPower * NormalPercentage - fPowerReduction, 0.0)
            # Never reduce below 20% or user's desired setting
            SetPowerPercentageWanted(max(fNewPower / NormalPower, min(0.2, current)))

        # 4. Sync weapon types to same percentage
        pTorps.SetPowerPercentageWanted(pPhasers.GetPowerPercentageWanted())
        pDisruptors.SetPowerPercentageWanted(pPhasers.GetPowerPercentageWanted())

        # 5. Sync engine types to same percentage
        pWarp.SetPowerPercentageWanted(pImpulse.GetPowerPercentageWanted())
```

---

## Multiplayer Network Propagation of Power Distribution [v5-validated 2026-05-28]

### Summary

Power distribution slider changes have **NO dedicated network message**. There is no event-forwarding opcode, no Python-level TGMessage, and no C++ network send call for power changes. Instead, power percentages propagate **exclusively through the StateUpdate (opcode 0x1C)** subsystem health round-robin (flag 0x20), via the `PoweredSubsystem::WriteState` / `ReadState` virtual functions.

This is a purely state-replication design: each client sets power locally, their StateUpdate includes the current power percentages, and other peers apply them on receipt.

### Complete Code Path

#### 1. Client-side: Slider Interaction

Two input paths converge on the same setter:

**Path A: Mouse slider (C++ EngPowerCtrl widget)**
```
EngPowerCtrl::HandlePowerChange (FUN_0054DDE0)
  → identifies subsystem from slider bar (hash table at +0x58)
  → resolves ship (FUN_00562210) and subsystem group (weapons/engines/single)
  → calls SetPowerPercentageWanted (FUN_00562430) for each subsystem
  → calls FUN_0054E690: posts ET_SUBSYSTEM_POWER_CHANGED (0x0080008C) event
    source = subsystem, destination = ship, float = new percentage
  → calls CallNextHandler (event chain propagation)
```

**Path B: Keyboard hotkeys (Python EngineerMenuHandlers.ManagePower)**
```
ManagePower handler (ET_MANAGE_POWER event)
  → adjusts fPercentWanted by +/- 0.25
  → calls pSubsystem.SetPowerPercentageWanted(fPercentWanted) [SWIG → FUN_00562430]
  → posts TGFloatEvent with ET_SUBSYSTEM_POWER_CHANGED, same as Path A
```

Both paths end with `SetPowerPercentageWanted` (FUN_00562430), which is a **pure local setter** [v5-validated 2026-05-28]:

```c
void PoweredSubsystem_SetPowerPercentageWanted(PoweredSubsystem* this, float pct) {
    float oldPct = this->powerPercentageWanted;  // +0x90
    this->powerPercentageWanted = pct;
    if (oldPct != 0.0)
        this->powerWanted = (this->powerWanted * pct) / oldPct;  // +0x8C rescale
}
```

No network call. No TGEvent posting (the event is posted by the *caller*, not the setter).

#### 2. ET_SUBSYSTEM_POWER_CHANGED (0x0080008C) is LOCAL ONLY [v5-validated 2026-05-28]

The event `0x0080008C` is registered with two handlers:
- `EngPowerCtrl::HandlePowerChange` (0x0054DDE0) — registered at EngPowerCtrl ctor via FUN_006D92B0
- Mission script handlers (E5M4, E7M6, E2M2) — single-player campaign use only

**Critically, `0x0080008C` is NOT registered in the MultiplayerGame constructor (FUN_0069E590).** It does not appear in any network forwarding table. The complete list of forwarded event types is:

| Event Code | Handler Name | Network Opcode |
|------------|--------------|----------------|
| 0x008000D8 | StartFiring | 0x07 |
| 0x008000DA | StopFiring | 0x08 |
| 0x008000DC | StopFiringAtTarget | 0x09 |
| 0x008000DD | SubsystemStatus | 0x0A |
| 0x00800076 | RepairListPriority | 0x11 |
| 0x008000E0 | SetPhaserLevel | 0x12 |
| 0x008000E2 | StartCloaking | 0x0E |
| 0x008000E4 | StopCloaking | 0x0F |
| 0x008000EC | StartWarp | 0x10 |
| 0x008000FE | TorpedoTypeChange | 0x1B |

**0x0080008C is absent.** Power slider changes do NOT generate any network message. Cross-anchored to `docs/protocol/wire-format-spec.md` MultiplayerGame forwarded event table.

#### 3. Network Propagation via StateUpdate (0x1C) [v5-validated 2026-05-28]

Power percentages are serialized in the **StateUpdate flag 0x20 block** by `PoweredSubsystem_WriteState` (FUN_00562960). Cross-anchored from protocol mid #11 (`docs/protocol/stateupdate-subsystem-wire-format.md`):

**WriteState (sender, FUN_00562960):**
```c
void PoweredSubsystem_WriteState(PoweredSubsystem* this, Stream* stream, bool isOwnShip) {
    ShipSubsystem_WriteState(this, stream);  // condition byte + children
    if (!isOwnShip) {
        WriteBit(stream, 1);                                       // hasData = true
        int pctByte = (int)(this->powerPercentageWanted * 100.0);  // +0x90 → 0-100
        WriteByte(stream, pctByte);
    } else {
        WriteBit(stream, 0);                                       // hasData = false (owner has local state)
    }
    EndMarker(stream);
}
```

**ReadState (receiver, FUN_005629D0):**
```c
void PoweredSubsystem_ReadState(PoweredSubsystem* this, Stream* stream, float timestamp) {
    float lastUpdate = this->lastNetworkUpdate;  // +0x84
    ShipSubsystem_ReadState(this, stream, timestamp);   // condition byte + children
    bool hasData = ReadBit(stream);
    if (hasData) {
        int pctByte = ReadByte(stream);
        if (lastUpdate < timestamp) {  // only apply if newer
            SetPowerPercentageWanted(this, (float)pctByte * 0.01f);  // byte/100 → 0.0-1.0
        }
    }
    EndMarker(stream);
}
```

**The `isOwnShip` parameter determines whether power data is included:**
- When sending state about ship X to the player who owns ship X: `isOwnShip = 1`, power data SKIPPED
- When sending state about ship X to any other player: `isOwnShip = 0`, power data INCLUDED

This is determined in `Ship_WriteStateUpdate` (FUN_005B17F0) by comparing `ship->objectID` (ship+0x04) against the target peer's `shipObjectID` (peer+0x0C). See the "isOwnShip Determination" subsection below for details.

#### 4. Data Flow in Star Topology

```
Client A adjusts power sliders
  → SetPowerPercentageWanted() changes local subsystem +0x90
  → Client A's Ship_WriteStateUpdate sends 0x1C to host
    → PoweredSubsystem_WriteState writes powerPctWanted byte (isOwnShip=0)

Host receives 0x1C from Client A
  → Ship_ReadStateUpdate → PoweredSubsystem_ReadState
    → SetPowerPercentageWanted() applies to host's copy of Client A's ship

Host broadcasts 0x1C to Client B
  → Ship_WriteStateUpdate for Client A's ship
    → PoweredSubsystem_WriteState writes powerPctWanted byte (isOwnShip=0)

Client B receives 0x1C
  → Ship_ReadStateUpdate → PoweredSubsystem_ReadState
    → SetPowerPercentageWanted() applies to Client B's copy of Client A's ship

Host sends 0x1C back to Client A (for Client A's own ship)
  → PoweredSubsystem_WriteState writes hasData=0 bit (isOwnShip=1)
  → Client A DOES NOT overwrite its own local power settings
```

#### 5. Wire Format Detail

Within the flag 0x20 (subsystem health) block of a 0x1C StateUpdate packet, each PoweredSubsystem writes:

```
[condition: byte]          // health 0-255
[child_0 condition: byte]  // recursive children (individual weapons/engines)
[child_1 condition: byte]
...
[hasData: 1 bit]           // 1 if remote ship, 0 if own ship
[if hasData=1:]
  [powerPctWanted: byte]   // (int)(powerPercentageWanted * 100.0), range 0-125
```

The powerPctWanted byte uses range 0-100 for normal (0%-100%) and can go up to 125 for 125% overload. Values above 100 indicate the player has overclocked that subsystem.

#### 6. Encoding Precision

- **Write**: `(int)(powerPercentageWanted * 100.0)` — truncation toward zero
- **Read**: `(float)byte * 0.01f` — reconstructs approximate ratio
- **Resolution**: 1% steps (0.01 increments)
- **Range**: 0.00 to 1.25 (0% to 125%)
- **Loss**: Values like 0.33 (33%) encode to byte 33, decode to 0.33 exactly. But 0.256 encodes to 25, decodes to 0.25 — a 0.006 error (max 0.009).
- **Update rate**: Round-robin at ~10Hz per ship, so subsystem power percentages converge within 1-2 seconds for a full cycle of all 11 top-level subsystems.

#### 7. Implications

1. **No instant sync**: Power changes propagate at StateUpdate rate (~10Hz round-robin), not on-demand. A slider change takes up to 1-2 seconds to fully propagate to all peers.
2. **No server authority**: The host does not validate or enforce power percentages. It applies whatever the client sends.
3. **Auto-balance is client-side only**: The `AdjustPower` function in `PowerDisplay.py` runs locally. Other peers see the final result via StateUpdate, not the intermediate balancing.
4. **EngPowerCtrl refresh is local**: The C++ EngPowerCtrl periodic refresh (event 0x0080008D, every ~0.5s) only updates the local UI. It does not trigger any network send.
5. **TurnOn/TurnOff IS forwarded**: While power percentage is StateUpdate-only, toggling a subsystem on/off uses event 0x008000DD (SubsystemStatus, opcode 0x0A), which IS network-forwarded. The on/off state also propagates in the WriteState sign bit.

### Sign Bit Encoding (On/Off State)

In `FUN_00562900` (an alternate ReadState path), the power byte has a sign encoding:

```c
if (pctByte < 1) {
    pctByte = -pctByte;       // negate
    this->isOn = 0;           // +0x9C: subsystem OFF
} else {
    this->isOn = 1;           // +0x9C: subsystem ON
}
this->powerPercentageWanted = (float)pctByte * 0.01f;
```

This allows on/off state to be packed into the same byte as the power percentage: negative = off, positive = on. This is a secondary propagation path for on/off state alongside the dedicated SubsystemStatus opcode (0x0A).

### Two Serialization Interfaces

PoweredSubsystem has two distinct serialization interfaces, each invoked through different vtable slots:

#### Interface A: Round-Robin (flag 0x20, vtable+0x70 / vtable+0x74)

Used in the **StateUpdate flag 0x20 block** (subsystem health round-robin). This is the primary path for ongoing power state replication:

```c
// WriteState (vtable+0x70, FUN_00562960):
ShipSubsystem_WriteState(this, stream);       // condition byte + children (recursive)
if (!isOwnShip) {
    WriteBit(stream, 1);                       // hasData = 1
    int pctByte = (int)(this->powerPercentageWanted * 100.0);  // 0x0088CE78
    WriteByte(stream, pctByte);                // power percentage as 0-125
} else {
    WriteBit(stream, 0);                       // hasData = 0 (owner has local state)
}
EndMarker(stream);

// ReadState (vtable+0x74, FUN_005629D0):
float savedTimestamp = this->lastNetworkUpdate;  // +0x84 — saved BEFORE base ReadState
ShipSubsystem_ReadState(this, stream, timestamp);  // condition byte + children
bool hasData = ReadBit(stream);
if (hasData) {
    int pctByte = ReadByte(stream);
    if (savedTimestamp < timestamp) {           // only apply if packet is newer
        SetPowerPercentageWanted(this, (float)pctByte * 0.01f);  // 0x0088D4E4
    }
}
EndMarker(stream);
```

**Timestamp detail**: ReadState saves `this->lastNetworkUpdate` BEFORE calling the base class ReadState. This is critical because the base class updates `lastNetworkUpdate` from the incoming timestamp. The saved value represents the timestamp of the *previous* update, allowing the receiver to correctly determine whether the incoming data is newer.

#### Interface B: ObjCreate / Full Snapshot (vtable+0x68 / vtable+0x6C)

Used during **ObjCreate (opcode 0x02/0x03)** for initial object state transmission and in weapon round-robin (flag 0x80). This path uses sign-bit encoding:

```c
// WriteState_SignBit (vtable+0x68, FUN_005628A0):
ShipSubsystem_WriteState(this, stream);       // condition byte + children
int pctByte = (int)(this->powerPercentageWanted * 100.0);
if (!this->isOn)                               // +0x9C
    pctByte = -pctByte;                        // negate to encode OFF state
WriteByte(stream, pctByte);                    // signed byte: positive=ON, negative=OFF
EndMarker(stream);

// ReadState_SignBit (vtable+0x6C, FUN_00562900):
ShipSubsystem_ReadState(this, stream, timestamp);
int pctByte = ReadByte(stream);               // signed
if (pctByte < 1) {                            // 0 or negative
    pctByte = -pctByte;                        // absolute value
    this->isOn = 0;                            // subsystem OFF
} else {
    this->isOn = 1;                            // subsystem ON
}
this->powerPercentageWanted = (float)pctByte * 0.01f;
EndMarker(stream);
```

**Key difference from Interface A**: Interface B always includes power data (no `isOwnShip` skip), and packs the on/off state into the sign bit. This is used for initial sync where the receiver needs both the power percentage AND the on/off state in a single byte.

### Round-Robin Algorithm Detail

The round-robin serializer maintains a per-peer write cursor that persists across ticks:

```c
// From Ship_WriteStateUpdate (FUN_005B17F0), flag 0x20 section:
// Per-peer tracking structure (iVar7):
//   +0x30: linked list cursor (SubsystemListNode*)
//   +0x34: subsystem index counter (int)

if (cursor == 0) {                             // First time or reset
    cursor = ship->subsystemListHead;          // ship+0x284
    index = 0;
}

initialCursor = cursor;                        // Remember for wrap detection
WriteByte(stream, index);                      // startIndex byte — tells receiver where we start

bytesWritten = 0;
while (bytesWritten < 10) {                    // 10-byte budget per tick
    node = cursor;
    if (node == NULL) { subsystem = NULL; }
    else { subsystem = node->data; cursor = node->next; }

    subsystem->WriteState(stream, isOwnShip);  // vtable+0x70

    index++;
    if (cursor == 0) {                         // End of list: wrap
        cursor = ship->subsystemListHead;
        index = 0;
    }
    if (cursor == initialCursor) break;        // Full cycle: stop
    bytesWritten = stream.position - startPosition;
}
```

**Budget**: 10 bytes per flag 0x20 block per tick. With a Sovereign's 11 top-level subsystems (some with children), a full cycle takes ~3-5 ticks. At ~10Hz StateUpdate rate, this means ~0.3-0.5 seconds for all subsystem power percentages to be transmitted.

### isOwnShip Determination

The `isOwnShip` flag is determined in `Ship_WriteStateUpdate` (FUN_005B17F0) by comparing object IDs:

```c
// isOwnShip = (ship->objectID == peer->shipObjectID) && IsHost
// ship+0x04  = objectID (assigned at creation)
// peer+0x0C  = shipObjectID (set when player selects ship)
// 0x0097FA8A = IsHost   (1 = host or single-player; 0 = client)
```

This is an **object ID comparison**, not a connection ID comparison. When the host is writing state for ship X and sending it to the player who owns ship X, `isOwnShip = 1` and power data is omitted. This prevents the server from overwriting the owner's local slider settings with potentially stale data.

**Only the host ever computes `isOwnShip`** — and that is not incidental, it is the whole authority model in one branch. A client (`IsHost == 0`) takes a different exit from `Ship_WriteStateUpdate` altogether (`05_game_mission.c:60578`): it sets `flags |= 0x80` and jumps *past* both the kinematic and subsystem blocks, so a client's StateUpdate never carries flag `0x20` at all. Subsystem power state is host-authored, full stop — which is the serialization-side mirror of **D2** (clients never recharge) and **C3** (clients never mutate batteries). Three independent code paths, one consistent rule.

The host's own flag-0x20 emission is then rate-throttled by player count, and the threshold depends on `HasLocalPlayer` (`0x0097FA88`):

| Configuration | Throttle engages when | Why |
|---|---|---|
| Dedicated server (`HasLocalPlayer == 0`) | `playerCount > 1` | every player is remote |
| Listen host (`HasLocalPlayer == 1`) | `playerCount > 2` | the host does not count itself |

Both paths are further gated on `DAT_0097FAA2` (the "Settings byte 2" shipped in the opcode-0x00 Settings packet); with that byte clear, no throttle is applied and flag `0x20` goes out every tick.

---

## Power Mode Assignments (COMPLETE) [v5-validated 2026-05-28]

The `powerMode` field at PoweredSubsystem+0xA0 controls which battery pool a subsystem draws from. There are exactly 3 modes:

| Mode | Name | Draw Function | Behavior |
|------|------|---------------|----------|
| 0 | Main-first | FUN_00563A70 | Draw from main battery (+0xA4); overflow to backup (+0xA8) |
| 1 | Backup-first | FUN_00563BB0 | Draw from backup battery (+0xB4 via +0xAC); overflow to main (+0xA4 via +0xB4) |
| 2 | Backup-only | FUN_00563CB0 | Draw exclusively from backup battery (+0xB4); NO fallback |

### Per-Subsystem Mode Assignments

Verified by exhaustive binary search for `mov DWORD PTR [reg+0xA0], N` in the PoweredSubsystem inheritance chain:

| Subsystem | Constructor | Address | powerMode | Rationale |
|-----------|-------------|---------|-----------|-----------|
| PoweredSubsystem (base) | FUN_00562240 | — | 0 (main-first) | Default for all consumers |
| ImpulseEngineSubsystem | FUN_00561050 | — | 0 (inherited) | Normal power draw |
| SensorSubsystem | FUN_00566D10 | — | 0 (inherited) | Normal power draw |
| PhaserSystem | FUN_00573C90 | — | 0 (inherited) | Normal power draw |
| TorpedoSystem | FUN_0057B020 | — | 0 (inherited) | Normal power draw |
| PulseWeaponSystem | (inherits WeaponSystem) | — | 0 (inherited) | Normal power draw |
| ShieldGenerator | FUN_0056A000 | — | 0 (inherited) | Normal power draw |
| WarpEngineSubsystem | FUN_0056DE70 | — | 0 (inherited) | Normal power draw |
| RepairSubsystem | FUN_00565090 | — | 0 (inherited) | Normal power draw |
| **TractorBeamSystem** | FUN_00582080 | **0x005820B2: `MOV [ESI+0xA0], ECX` where ECX=1** | **1 (backup-first)** | Draws from backup battery first, then main |
| **CloakingSubsystem** | FUN_0055E2B0 | **0x0055E32E: `MOV [ESI+0xA0], 0x2`** | **2 (backup-only)** | Draws exclusively from backup battery |

**Key findings:**
- Only **2 of 11** subsystem types override the default power mode
- The **cloaking device** is the only subsystem that uses mode 2 (backup-only). This means cloaking can ONLY run while the backup battery has charge. Once backup is depleted, cloaking receives zero power and the auto-decloak energy failure triggers.
- The **tractor beam** uses mode 1 (backup-first), preferring backup batteries but falling back to main power if backup is depleted. This preserves main battery charge for combat systems while the tractor is active.
- All combat and essential systems (weapons, shields, engines, sensors) use mode 0 (main-first), drawing from the main battery pool.

### Shield Recharge Special Path

ShieldClass::Update (FUN_0056A230) contains a hardcoded call to `DrawFromBackupBattery` (FUN_00563BB0) outside the normal powerMode switch. This occurs in the **dead-shield recharge path**: when the shield subsystem itself is dead (IsDead returns true) but individual facings need recharge power, the shield draws directly from backup batteries. This is NOT driven by the powerMode field -- it bypasses the switch entirely.

```
ShieldClass::Update:
  if accumulated_time >= INTERVAL (constant at 0x8E529C):
    if NOT dead AND enabled (+0x9C):
      // Normal path: per-facing calculation with 0.85 factor
      // Uses powerMode switch via base PoweredSubsystem::Update
    else:
      // Dead/disabled path: loop 6 facings
      for each facing:
        if facing NOT dead:
          // DIRECT call to DrawFromBackupBattery (bypasses powerMode)
          power = EPS->DrawFromBackupBattery(chargeRate * SHIELD_CONSTANT)
          // Then recharge this facing
          // Then return excess via AddToBackupBattery (FUN_005638D0)
```

This design means damaged shields preferentially consume backup batteries during recovery, preserving main battery charge for active combat systems. The 0.85 constant at `0x892FBC` (`0x3EA8F5C3 = 0.33` is the random phase, `0x3F59999A = 0.85` is the charge factor) scales the normal charge rate.

### Design Philosophy

The three-mode system creates a power priority hierarchy:
1. **Main battery** (mode 0): Reserved for combat-critical systems (weapons, shields, engines, sensors). These get first access to the primary power reservoir.
2. **Backup battery** (mode 1): Tractor beams draw from backup first. This prevents tractor operations from draining combat power unless backup is exhausted.
3. **Backup-only** (mode 2): Cloaking is completely isolated from the main power grid. It can only operate while the backup battery has charge, creating a natural time limit on cloak duration and making it impossible for cloaking to starve combat systems.

This is consistent with Star Trek engineering: backup/auxiliary power for stealth and utility systems, primary power for weapons and shields.

---

## Open Questions

- **OQ-1 — Event ID set** (originally posed in prior Open Question #1): partially resolved.
  - **CONFIRMED this pass**: 0x0080007A (cloak status changed — posted in FUN_0055F7F0 / CloakDisengageRestoreShield) and 0x0080007B (shield enable — posted in FUN_0055F7F0).
  - **ALREADY CONFIRMED**: 0x0080008C (ET_SUBSYSTEM_POWER_CHANGED — posted by FUN_0054E690, local-only event).
  - **STILL UNVERIFIED**: prior doc's speculative 0x80006C ("power state changed"), 0x800072 ("subsystem disabled"), 0x800073 ("subsystem enabled"), 0x8000DD ("powered subsystem state changed"). Need further trace.

- **OQ-2 — Vtable 0x008936F0 identity** (cited as TractorBeamSystem in prior doc): binary shows this vtable is xref'd from FUN_0057EC70, NOT from TractorBeamSystem_Ctor. TractorBeamSystem's actual vtable is 0x00893794. Identity of vtable 0x008936F0 is unknown — likely some weapon sub-class (TorpedoTube? Phaser hardpoint?). Not validated this pass.

- **OQ-3 — FPU watcher class at PoweredMaster +0x88 / +0x94**: confirmed as 4-byte pointer fields (NOT 12-byte containers as prior doc claimed). Pointers are set in PoweredMaster ctor to `&this[+0xB0]` and `&this[+0xB8]` respectively. The watcher OBJECTS associated with the master are real, but the watcher class type is unidentified — likely a callback-trigger class. Not validated this pass.

- **OQ-4 — FUN_00563ED0 ComputeTotalPowerWanted body**: confirmed as code at this address (16 bytes of valid prologue confirmed), but the function is NOT auto-defined in Ghidra DB. Body computation (iterates consumer list at +0xC8, sums NormalPowerWanted * dt) not byte-verified this pass.

- **OQ-5 — Per-ship hardpoint power tables** (lines under "Ship Power Parameters" and "Subsystem Power Consumption"): these are sourced from shipped hardpoint scripts (`scripts/Custom/Ships/*.py`), NOT stbc.exe. Values match the pre-v5 doc but were NOT re-validated this pass. Out of scope for binary RE.

---

## Related Documentation

- [combat-mechanics-re.md](combat-mechanics-re.md) — Damage pipeline (references power efficiency for subsystem performance)
- [cloaking-state-machine.md](cloaking-state-machine.md) — Cloak state machine; calls CloakDisengageRestoreShield (FUN_0055F7F0) at state 5→0 transition
- [shield-system.md](shield-system.md) — Shield recharge is power-budget based (efficiency affects recharge rate); ShieldGenerator vtable 0x00892F34 at ship+0x2C0
- [repair-tractor-analysis.md](repair-tractor-analysis.md) — Repair and tractor power consumption
- [../protocol/stateupdate-subsystem-wire-format.md](../protocol/stateupdate-subsystem-wire-format.md) — PoweredSubsystem::WriteState serialization (cross-anchor for FUN_00562960 / FUN_005629D0)
- [../protocol/subsystem-integrity-hash.md](../protocol/subsystem-integrity-hash.md) — Subsystem integrity hash. **No cascade owed** [resolved 2026-07-13]: leaf #19's original attribution of slot +0x2C4 to HullSubsystem was correct all along. The rev-1 "correction" that flipped it to a PowerSubsystem reactor has been withdrawn — see D4.
- [../protocol/wire-format-spec.md](../protocol/wire-format-spec.md) — Named Slot Layout (source of truth for 12-slot identities); MultiplayerGame forwarded event list
