> [docs](../README.md) / [gameplay](README.md) / weapon-firing-mechanics.md

---
title: Bridge Commander Weapon Firing Mechanics
type: reference + explanation
audience: re-engineer
validated: 2026-07-14
methodology: FUNCTION_DOC_WORKFLOW_V5 (2026-07-13 re-audit against reference/decompiled; 2026-07-14 rendering pass against live Ghidra + pefile/capstone raw disassembly)
binary:
  name: stbc.exe
  size: 6182400
  base: 0x00400000
status: partial
evidence:
  - claim: "Class hierarchy: Weapon (vtable 0x00893834, size 0xA0) derives ShipSubsystem (0x00892FC4, size 0x88) DIRECTLY. EnergyWeapon (0x008930D8, size 0xC8) and TorpedoTube (0x00893630, size 0xB0) both derive Weapon. PhaserBank (0x00893194, size 0x128) and PulseWeapon (0x00893318) derive EnergyWeapon."
    address: 0x00893834
    function: Weapon_vtable
    confidence: high
    note: "Settled from three independent oracles in agreement: SWIG shadow classes in reference/scripts/App.py; the `ancestors:` chains on swig_<Class>_Cast in 07_audio_input.c; and the ctor chains + alloc sizes in 05_game_mission.c. TorpedoTube ctor 0x0057C4B0 calls the Weapon ctor 0x00583280, NOT the EnergyWeapon ctor 0x0056F950. Size arithmetic closes exactly: Weapon 0xA0 + TorpedoTube's four own fields = 0xB0."
  - claim: "WeaponSystem (vtable 0x008938C4, size 0xF0, IsA 0x801D) is a real class deriving PoweredSubsystem (0x00892D98), and is the BASE CLASS of PhaserSystem (0x00893240), TorpedoSystem (0x00893598), PulseWeaponSystem (0x008933B0) and TractorBeamSystem."
    address: 0x008938C4
    function: WeaponSystem_vtable
    confidence: high
    note: "Corrects the prior doc, which described WeaponSystem as a loose 'container' and showed PhaserSystem/TorpedoSystem inheriting ShipSubsystem directly. Real chain: PhaserSystem -> WeaponSystem -> PoweredSubsystem -> ShipSubsystem. Note the asymmetry: only the System containers are POWERED; individual Weapons are not."
  - claim: "Weapon vtable slots, named from the SWIG wrappers which dispatch through them directly: +0x78 StopFiring, +0x7C Fire(dt,flag), +0x80 FireDumb(dt,flag), +0x84 CanFire(), +0x88 CalculateRoughDirection(), +0x8C CalculateWeaponAppeal(), +0x90 EnergyWeapon::SetPowerSetting(int)."
    address: 0x0060F910
    function: Weapon_vtable_slot_names
    confidence: high
    note: "swig_Weapon_StopFiring @0x0060F910 -> +0x78; swig_Weapon_Fire @0x0060F980 -> +0x7C; swig_Weapon_FireDumb @0x0060FA20 -> +0x80; swig_Weapon_CanFire @0x0060FAC0 -> +0x84. The SWIG table is authoritative here: it gives method name -> exact vtable offset with no inference."
  - claim: "+0x80 is FireDumb (fire UNGUIDED, no target) — NOT a 'supplementary fire' path. TryFireWeapon (0x00584E40) NEVER calls +0x80; on a failed shot it clears the target and retries +0x7C. The sole +0x80 call site is in UpdateWeapons, gated on (target list empty) AND Weapon::IsDumbFire()."
    address: 0x00584E40
    function: FireDumb_semantics
    confidence: high
    note: "Retracts the prior doc's central Part 6 claim. Corroborated independently on the torpedo side: TorpedoTube::FireDumb (0x0057C9E0) passes a literal 1 as the serializer's noTarget forcer, so every packet it emits has noTarget set and can never carry a target block — a path that cannot fire at a target is not the path normal combat runs through."
  - claim: "ShipSubsystem+0x34 is ConditionPercentage (the subsystem's own health ratio), NOT a power level. It appears in the phaser recharge formula, the phaser damage formula, and IsDisabled."
    address: 0x0060D070
    function: ShipSubsystem_ConditionPercentage
    confidence: high
    note: "swig_ShipSubsystem_GetConditionPercentage @0x0060D070 reads +0x34 directly. The prior doc labelled this 'power_level' in three separate places and built formulas on it."
  - claim: "PhaserBank::UpdateCharge (0x00572B80) recharge: charge(+0xA0) += RechargeRate(property+0x6C) * ConditionPercentage(+0x34) * dt * powerFraction, then *= 1.25 when the weapon is NOT on the local player's ship, then clamped to MaxCharge(property+0x68)."
    address: 0x00572B80
    function: PhaserBank::UpdateCharge
    confidence: high
    note: "The 1.25 is a BOOST for AI/remote ships, not a penalty. The locality test reads DAT_0097FA89 = GameLive (NOT IsHost): outside a live MP game every weapon is treated as local, so the boost is inert in single-player; on a dedicated server (no local player ship) it applies to EVERY ship."
  - claim: "There is no single 'intensity mode' field. Four distinct fields exist: EnergyWeapon+0xAC = PowerSetting (per-bank int, ctor default 1); PhaserSystem+0xF0 = PowerLevel (what opcode 0x12 writes); PhaserBank+0xF4 = beam STATE MACHINE (1=ramp-up, 2=lasing, 3=sustain); PhaserBank+0xF0 = beam LENGTH."
    address: 0x00618550
    function: phaser_intensity_field_disambiguation
    confidence: high
    note: "swig_EnergyWeapon_GetPowerSetting @0x00617E70 reads +0xAC; swig_PhaserSystem_GetPowerLevel @0x00618550 reads +0xF0. The prior doc's 'Clarification 1 — intensity mode lives in TWO fields' was a misreading of two unrelated fields (PhaserBank+0xF4 and PhaserSystem+0xF0) that happen to both be read on the firing path."
  - claim: "Phaser discharge: the BRANCH is gated on PhaserBank+0xF4 (beam state) being 2 or 3; the RATE is selected by PhaserSystem+0xF0 (PowerLevel): 0 -> 0.35, 1 -> 1.0, 2 -> 1.0, otherwise 0.0. Levels 1 and 2 are IDENTICAL."
    address: 0x00572B00
    function: PhaserBank::GetDischargeRate
    confidence: high
    note: "MED == HIGH is a shipped behaviour, documented not fixed. property+0x70 NormalDischargeRate is NEVER read by the firing path — it survives only in the accessor and the state serializer. Third charge state: firing during beam ramp-up (state 1) hits neither branch, so charge is FROZEN."
  - claim: "Phaser damage per tick (0x00572A50) = MaxDamage(prop+0x78) * (this+0x34 * parent+0x34) * min(MaxDamageDistance(prop+0x7C) / distance, 1.0) * scale[PhaserSystem+0xF0] * dt, where scale = {0.25, 0.5, 0.5} for PowerLevel {0,1,2}."
    address: 0x00572A50
    function: PhaserBank::CalcDamagePerTick
    confidence: high
    note: "The middle term is exactly swig_Weapon_GetOverallConditionPercentage (0x0060FCC0) = parent+0x34 * this+0x34. The third term is a DISTANCE FALLOFF, not a charge ratio — the prior doc's 'min(current_charge / max_damage_distance, 1.0)' was wrong in numerator AND denominator. Charge does not enter the damage formula at all."
  - claim: "SHIPPED BUG: in 0x00572A50 the damage-scale local is left UNINITIALIZED when PhaserSystem+0xF0 is outside {0,1,2}, and PhaserSystem::SetPowerLevel (0x00574200) writes that field with no range check."
    address: 0x00574200
    function: SetPowerLevel_range_bug
    confidence: high
    note: "A script calling SetPowerLevel(5) yields garbage phaser damage. The discharge-rate lookup (0x00572B00) is safe by contrast — it returns 0.0 for out-of-range."
  - claim: "TorpedoSystem+0x118 is the count of torpedoes CURRENTLY LOADED IN TUBES (system-wide), not 'total ammo consumed'."
    address: 0x0057B560
    function: TorpedoSystem_loaded_count
    confidence: high
    note: "0x0057B560 increments it and is called ONLY by ReloadTorpedo; 0x0057B570 decrements it (clamped at 0) and is called by Fire AND UnloadTorpedo. A consumed-counter would only ever rise. This makes the reload gate finally read sensibly: reload iff a round of this type exists in stores that is not already sitting in a tube."
  - claim: "TorpedoTubeProperty derives WeaponProperty — a SIBLING of EnergyWeaponProperty, not a descendant. Offsets: +0x6C Direction[3], +0x78 Right[3], +0x84 ImmediateDelay, +0x88 ReloadDelay, +0x8C MaxReady."
    address: 0x0057C400
    function: TorpedoTubeProperty_layout
    confidence: high
    note: "App.py: class TorpedoTubeProperty(WeaponProperty) and class EnergyWeaponProperty(WeaponProperty). The two therefore legitimately reuse the same byte range — the apparent collision with EnergyWeaponProperty's +0x84/+0x88 icon fields is illusory. ImmediateDelay accessor is exactly 0x0057C400 (swig_TorpedoTube_GetImmediateDelay @0x00613590). There is no GetNumTubes in the API — only GetMaxReady (0x0057C420)."
  - claim: "TorpedoTube::Fire posts TWO events: 0x00800066 (ET_TORPEDO_FIRED, via 0x0057DA20) and 0x0080007C (ET_WEAPON_FIRED)."
    address: 0x0057DA20
    function: PostTorpedoFiredEvent
    confidence: high
    note: "0x0057DA20 is NOT 'SetupTorpedo' as the prior doc claimed — it allocates a 0x2C-byte event, sets id 0x00800066, binds (torpedo, tube), and posts. The prior frontmatter note 'Event ID is 0x0080007C NOT 0x00800066' is retracted: both fire."
  - claim: "TorpedoTube ctor (0x0057C4B0) initializes last_fire_time (+0xA4) to -1000.0f, and reload_timers (+0xAC) to NULL — the timer array is a POINTER to a heap allocation, not an inline array."
    address: 0x0057C4B0
    function: TorpedoTube_ctor
    confidence: high
    note: "Closes prior OQ3. Pointer-ness has three proofs: ctor stores 0; dtor frees it; the state deserializer (0x0057DFD0) NiAllocs numTubes*4 bytes and stores the result there."
  - claim: "Weapon base layout: +0x88 is_firing (byte), +0x8C target_id (int), +0x90..+0x98 target aim offset (float[3]), +0x9C fire delay timer (float, randomized at construction)."
    address: 0x00583280
    function: Weapon_ctor_layout
    confidence: high
    note: "The +0x90..+0x98 aim offset is the source of the CompressedVector4 on the TorpedoFire wire — the prior doc described that vec4 as 'target offset/radius' without identifying where it comes from. NOTE: 'vtable+0x88 = IsFiring' (asserted in a prior audit memo) conflates a FIELD offset with an identically-numbered SLOT offset; IsFiring is an inline field read with no vtable call at all."
  - claim: "TorpedoFire (0x19) and BeamFire (0x1A) are BOTH sent by clients as well as the host. Each serializer is gated on a TGWinsockNetwork existing (0x0097FA78 non-NULL), then branches on IsHost (0x0097FA8A): client unicasts to the host connection (network+0x20), host relays to a named group."
    address: 0x0057CB10
    function: weapon_fire_send_authority
    confidence: high
    note: "Retracts the prior doc's 'MP path vs SP path' Clarification 2 — it is a client-vs-host split, and the pointer is the network object's host connection, not this+0x20. The prior doc's 'if (g_IsHost)' gate in Section 2.3 cited DAT_0097FA89, which is GameLive under the 2026-05-28 flag cascade, not IsHost."
  - claim: "The BeamFire (0x1A) serializer is 0x00575480. Wire: [0x1A][weaponObjID:i32][beamTypeIdx:u8][cvec3 direction][flags:u8 (bit0=caller flag, bit1=HAS TARGET)][if hasTarget: targetID:i32]."
    address: 0x00575480
    function: BeamFire_sender
    confidence: high
    note: "A genuine gap in the prior doc, which never identified the 0x1A sender at all. Note the flag polarity is INVERTED relative to TorpedoFire: BeamFire uses bit1 = hasTarget; TorpedoFire uses bit2 = noTarget."
  - claim: "WeaponSystem::UpdateWeapons (0x00584930) resumes on LastGroupFired (+0xBC) as an INPUT, and publishes the working group via the virtual SetGroupFireMode (WeaponSystem vtable+0x94, writes +0xB0)."
    address: 0x00584930
    function: WeaponSystem::UpdateWeapons
    confidence: high
    note: "Both behaviours are absent from the prior doc. A 'group' is a bit in WeaponProperty::Groups (bitmask at property+0x50, 1-based, max 32). A 'firing chain' is a node in a list at WeaponSystem+0xDC whose first dword is itself a group bitmask — i.e. an ordered sequence of groups to try. Chains are authored as strings in the hardpoint file."
  - claim: "0x00583270 is Weapon::IsDumbFire() (reads property+0x48), NOT 'GetCanFireFlag'."
    address: 0x00583270
    function: Weapon::IsDumbFire
    confidence: high
    note: "swig_Weapon_IsDumbFire @0x0060FDA0 calls it; swig_WeaponProperty_IsDumbfire @0x0063BB00 reads property+0x48. The offset in the prior doc was right, the name was a misidentification — and the correct name is what makes the UpdateWeapons fallback legible: 'no targets, and this is a dumbfire weapon -> FireDumb'."
  - claim: "0x0056C350 is ShipSubsystem::IsDisabled: returns true when ConditionPercentage(+0x34) < property+0x40 DisabledPercentage, else recurses — and the recursion is an ALL-children-disabled rule, not any-child."
    address: 0x0056C350
    function: ShipSubsystem::IsDisabled
    confidence: high
    note: "swig_ShipSubsystem_IsDisabled @0x0060D7A0 calls it. 0x0056B960 returns property+0x40 (DisabledPercentage), NOT 'current HP' as the prior doc's pseudocode claimed. Separately, 0x00562210 is PoweredSubsystem::Cast (IsA 0x801C), not 'GetShipFromParent'."
  - claim: "EnergyWeapon::GetChargePercentage (0x0056FDF0) gates on the parent SYSTEM being POWERED ON (PoweredSubsystem::IsOn, +0x9C) and the subsystem not being disabled — not on 'ship is alive'."
    address: 0x0056FDF0
    function: EnergyWeapon::GetChargePercentage
    confidence: medium
    note: "The prior doc's ship->is_alive check at +0x27 is fabricated. Latent crash: there is no NULL check on the Cast result before it is dereferenced. Medium confidence only because Ghidra lost the ECX for the inner IsDisabled call; `this` is the consistent reading."
  - claim: "Every float DAT_ symbol cited in the prior doc's constants table DOES NOT EXIST in the corpus — they are folded literals. The VALUES are correct and recoverable from the call sites; the ADDRESSES are not attested by any artifact in this project."
    address: 0x00000000
    function: constants_table_retraction
    confidence: high
    note: "Zero corpus hits for DAT_00888B54, DAT_00888B58, DAT_00888860, DAT_00890550, DAT_00893170/74/78, DAT_0089317C/80/84, DAT_00893830, DAT_008936C0, DAT_0088B9C0, DAT_0088BEAC, DAT_0088BF24. The prior frontmatter's repeated 'Byte-confirmed' notes are not reproducible from anything in the repo."
  - claim: "0x008E53DC is PhaserBank::g_MaxPhaserRange — a MUTABLE STATIC settable from Python, not a constant."
    address: 0x008E53DC
    function: PhaserBank_MaxPhaserRange
    confidence: high
    note: "swig_PhaserBank_GetMaxPhaserRange @0x00618F30 reads it; swig_PhaserBank_SetMaxPhaserRange @0x00618F60 writes it. This is the ONLY row of the prior constants table whose address the corpus actually attests. Mods can change phaser range at runtime."
  - claim: "0x008E5528 is a group-NAME string (char[]), not an integer group id, and it is a DIFFERENT string from \"Forward\" (0x008D94A0)."
    address: 0x008E5528
    function: weapon_send_group_name
    confidence: medium
    note: "The send helper 0x006B4DE0 takes a name and binary-searches the group array comparing strings. The group-registration function at 0x0069E590 registers TWO groups: one named from 0x008E5528, and a separate one named \"Forward\". The weapon SERIALIZERS send to 0x008E5528; the receive-side RELAY sends to \"Forward\". The string's actual content is unreadable without the binary — see Open Questions."
  - claim: "OQ4 CLOSED: the double GetMaxCharge fetch in UpdateCharge is a real source-level double call, not a Ghidra artifact, and is harmless."
    address: 0x0056F900
    function: GetMaxCharge_double_fetch
    confidence: high
    note: "The identical shape appears in BOTH PhaserBank::UpdateCharge and the base EnergyWeapon::UpdateCharge (0x0056FD70) — a decompiler artifact would not reproduce identically across two independently-compiled functions. GetMaxCharge is a pure accessor, so the two fetches always agree. Clean-room implementations should just cache it."
  - claim: "RETRACTED: the '0.9 local / 0.6 remote draw depth' on the phaser fire path is not a renderer value at all — it is 3D SOUND GAIN. PhaserBank::Fire writes soundInstance+0x68 (gain) = localConst(0x0088BF24) when the firing ship is the local player's ship, else 0.6f."
    address: 0x00571F40
    function: phaser_fire_sound_gain
    confidence: high
    note: "Found independently by two agents on the 2026-07-14 pass. The same shape appears in PulseWeapon::Fire (0x00576080) and TractorBeamProjector::Fire (0x0057F580), where the non-local fallback is 0.5f. There is no z-bias, NiZBufferProperty depth-write change, or sort priority anywhere on the beam path. Note 0x0088BF24 appears in the 2026-07-13 'fabricated constants' retraction list — it IS real, just absent from the promoted decompile."
  - claim: "RETRACTED: 0x00575270 is PulseWeapon::GetDamageScale (keys off EnergyWeapon+0xAC PowerSetting -> {0.2, 0.5, 1.0}), NOT a phaser 'beam scale'. It multiplies the pulse projectile's damage field (projectile+0x144) and is not on the phaser path at all."
    address: 0x00575270
    function: PulseWeapon::GetDamageScale
    confidence: high
    note: "swig_PulseWeapon_GetDamageScale @0x00619400 calls it; its only other xrefs are 0x00576080 and 0x005762B0, both pulse-weapon code. Found independently by two agents."
  - claim: "The phaser beam visual is a 0xF8-byte NiNode subclass (ctor 0x004E6AB0, vtable 0x0088D5A4) held at PhaserBank+0xF8, owning FIVE children: a tapered tube mesh (0x138, ctor 0x004E40A0), two dynamic lights (0x154 each), and two glow sprites (0x144 each, ctor 0x004E60C0)."
    address: 0x004E6AB0
    function: PhaserBeam_ctor
    confidence: high
    note: "Child roles settled by the accessors 0x004E7B00/7AC0/7AB0/7AE0/7AF0, all thunking to NiNode::GetAt (0x004321A0). The lights are real: 0x004E6E90 calls ship->vtable[0xD8] (add light) and 0x004E7540 calls ship->vtable[0xDC] (remove). The IMPACT light is attached to the TARGET ship's light list in 0x00572440 — that is how a phaser illuminates the ship it hits."
  - claim: "The phaser 'buildup' is beam state 1 and lasts a HARDCODED 0.35s (literal 0x3EB33333 passed to 0x004E6E90). During it the tube mesh is CULLED and the two glow sprites slide from the arc extremes to the aim point; the update is 0x004E7200: t = clamp((now - beam+0xF0)/beam+0xF4, 0, 1), spread = (1-t) * (ArcWidthAngleMax - ArcWidthAngleMin) * 0.5."
    address: 0x004E7200
    function: PhaserBeam::UpdateRampUp
    confidence: high
    note: "Duration is NOT a property field and NOT animation-driven — it is a plain delta against the global clock (0x009A09D0+0x90). There is no separate pre-fire charge glow keyed on CanFire or a charge threshold: the buildup IS these two sprites+lights, and it only begins once Fire() succeeds."
  - claim: "In beam state 2 the RENDERED beam length is t x traceLength over 0.25s (beam+0xF4 re-armed) — the beam visibly grows from the emitter to the impact point. State 3 holds it at full length. Update is 0x004E78B0."
    address: 0x004E78B0
    function: PhaserBeam::Update
    confidence: high
    note: "Also: on the state 1->2 transition the beam node is RE-PARENTED from the firing ship's root node (ship+0x18) to the Set's effects root (Set+0xA4) — it leaves ship-local space once it starts lasing."
  - claim: "Beam geometry is TWO concentric tapered half-tubes (shell + core), 12 x NumSides vertices, built by 0x004E40A0 from 15 PhaserProperty fields. Beam texture, four colors, radius, taper shape, side count and texture scroll speed ALL come from PhaserProperty (the hardpoint script). Nothing is hardcoded per species."
    address: 0x004E40A0
    function: PhaserBeamMesh_ctor
    confidence: high
    note: "Field offsets recovered from the SWIG getters 0x0063CF50-0x0063ECA0 and cross-checked against class PhaserProperty(EnergyWeaponProperty) in reference/scripts/App.py. The only hardcoded asset in the whole pipeline is the glow sprite texture Data/Textures/Tactical/PhaserLights.tga (string at 0x008E0FF0)."
  - claim: "OQ1 CLOSED — PhaserBank::CanFire (0x00571E60): (1) false if the parent ship is destroyed (0x005AC450); (2) if already firing, return ChargeLevel > 0, else require ChargeLevel >= MinFiringCharge (property+0x74); (3) return DisabledPercentage(property+0x40) < bank.ConditionPct(+0x34) * system.ConditionPct(+0x34) — the PRODUCT of the two condition percentages."
    address: 0x00571E60
    function: PhaserBank::CanFire
    confidence: high
    note: "Recovered by raw pefile+capstone disassembly — Ghidra has no function at this address (vtable-only-reachable code). The PhaserBank vtable at 0x00893194 was confirmed by scanning .rdata for these four code addresses."
  - claim: "OQ1 CLOSED — TorpedoTube::CanFire (0x0057D780): five gates — NumReady(+0xA0) > 0; subsystem not disabled; a SYSTEM-WIDE stagger (gameTime - TorpedoSystem+0xF0 > 0.5s); a per-tube cooldown (gameTime - LastFireTime(+0xA4) >= property+0x84); and a power check."
    address: 0x0057D780
    function: TorpedoTube::CanFire
    confidence: high
    note: "Confirms the 2026-07-13 doc's ImmediateDelay-cooldown HYPOTHESIS: the gate really is gameTime - LastFireTime >= property+0x84, which is why the ctor seeds LastFireTime to -1000.0f. It also reveals a previously undocumented 0.5s system-wide inter-tube stagger. Recovered via raw disassembly."
  - claim: "OQ2 VOID — there is no torpedo reload cooldown ticker and there was never meant to be one. Reload gating is TIMESTAMP-based (CanFire compares gameTime against LastFireTime), so nothing needs to advance anything. The per-slot timer array at TorpedoTube+0xAC is vestigial."
    address: 0x0057C9E0
    function: torpedo_reload_timer_array_is_dead
    confidence: medium
    note: "In BOTH Fire and FireDumb the array loop scans for the first element <= 0.0f (fcomp against DAT_00888B54 == 0.0f, read from PE bytes) and writes 0.0f to it — a no-op. The only writer of the -1.0f 'loaded' sentinel is ReloadTorpedo, which has no per-frame caller. Medium (not high) because ReloadTorpedo's max-scan still reads the array; the array is inert on the fire path, not provably unused everywhere."
  - claim: "OQ3 CLOSED — TorpedoTube::Fire (0x0057C770) DUPLICATES FireDumb's bookkeeping rather than delegating, but both delegate the actual spawn to a shared routine at 0x0057CD90. Fire uniquely adds a firing-solution solve (0x005852A0), an arc/LOS check (0x0057DA90), a fire-failed TGEvent 0x00800037 on either failure, and passes noTarget = 0 to the serializer where FireDumb passes a literal 1."
    address: 0x0057C770
    function: TorpedoTube::Fire
    confidence: high
    note: "Recovered via raw disassembly. The noTarget difference independently re-confirms the 2026-07-13 FireDumb finding from the other side."
  - claim: "Torpedo visuals are BUILT BY PYTHON, per shot. Torpedo::Create (0x00578180) takes a char* module name, strdups it, and calls TG_CallPythonFunction(moduleName, \"Create\", ..., pTorpSwigObj). The TorpedoSystem desc field previously documented as a numeric 'projectile type id' is a PYTHON MODULE NAME STRING."
    address: 0x00578180
    function: Torpedo::Create
    confidence: high
    note: "Corroborated from the other side by reference/scripts/Tactical/Projectiles/PhotonTorpedo.py, which defines exactly the Create(pTorp) entry point. Same pattern for PulseWeapon: 0x00576080/0x005762B0 -> the same factory -> Python Create(). This is the single biggest headless-server finding in the pass: nothing in C++ gates the Python Create() call, so a dedicated server runs it with no renderer."
  - claim: "The torpedo has NO NIF mesh. CreateTorpedoModel (0x00578730 -> builder 0x004F4630) procedurally builds an additive 4-vertex glow billboard, a procedurally generated 'flare star' (8 quads for photon, 12 for quantum, at rand()-driven rotations), and a directional light colored by the glow color. There is no particle system and no NiTextureEffect."
    address: 0x004F4630
    function: CreateTorpedoModel
    confidence: high
    note: "Structure is trustworthy; the NI class NAMES inside 0x004F4630 come from the merged-symbol pass and look unreliable (NiBezierMesh_ctor on a billboard root is suspicious). CreateDisruptorModel (0x005786A0 -> 0x004DD250) is the parallel variant and sets torp+0x130 = 1."
  - claim: "Torpedo motion is CONSTANT-SPEED, steering-only, with LINEARLY DECAYING turn authority: maxTurnThisFrame = (guidanceRemaining(+0x140) / guidanceInitial(+0x13C)) * MaxAngularAccel(+0x134) * dt. At guidance expiry the torpedo goes ballistic. Lifetime (+0x138, default 60.0) counts down and at <= 0 the torpedo sets its dead flag and simply DISAPPEARS — no expiry explosion, no event."
    address: 0x00578CB0
    function: Torpedo::Guide
    confidence: high
    note: "Torpedo::Update = 0x00578A30 (vtable slot 21, +0x54) — recovered via raw disassembly; Ghidra has no function there. Guide renormalizes velocity to its PRE-EXISTING magnitude, so speed is set once at launch and never changes. It caches the target's last-known position into +0x15C..+0x164 and falls back to it when the target CLOAKS."
  - claim: "OQ-A CLOSED: FUN_004F5520 creates a 0x64-byte CUSTOM NiTimeController SUBCLASS (vtable 0x0088DD20, base ctor 0x007D9B60) whose Update (vtable slot 14, +0x38) is 0x004F5780. It is attached to the torpedo's billboard root via NiTimeController::SetTarget (0x007DA2C0) and is ticked by the ENGINE's controller list — NOT from Torpedo::Update. The photon/quantum torpedo visual therefore animates three ways: a constant Y-axis SPIN of the root, a half-sine SCALE PULSE on the glow quad, and a per-quad TRAPEZOID ALPHA envelope on the flare star."
    address: 0x004F5780
    function: TorpedoVisualController::Update
    confidence: high
    note: "Base family is decisive: vtable slot 16 (+0x40) = 0x007DA2C0 is textbook NiTimeController::SetTarget (writes +0x28 m_pkTarget, splices into the target's controller list via +0x2C m_spNext), and the ctor seeds +0x20 = -FLT_MAX, the classic m_fLastTime sentinel. The base class NAME is medium confidence only — Ghidra's merged symbol calls 0x007D9B60 NiAlphaController_ctor, unverified against any NiRTTI string. This is a game-side (TG) subclass with no NiRTTI of its own. FUN_004F5520 has exactly ONE xref in the binary."
  - claim: "Torpedo spin: angle(+0x34) += dt * spinRate(+0x30); wraps at 2PI; if it overshoots 4PI the angle is RE-RANDOMIZED to rand01()*2PI. The rotation is applied to the billboard ROOT via NiMatrix3::MakeYRotation (0x00813540) memcpy'd into m_kLocal (+0x30, 36 bytes). Scale pulse: phase(+0x44) += dt * pulseRate(+0x48), wrapping at PI (NOT 2PI, so sin >= 0 always); glowQuad->m_kLocal scale (+0x60) = fabs(lo + sin(phase) * (hi - lo)), lo = +0x3C, hi = +0x40."
    address: 0x004F5780
    function: torpedo_spin_and_pulse
    confidence: high
    note: "The PI (not 2PI) wrap is what makes the pulse a 'breathe' — the scale sweeps lo->hi->lo and never inverts. The fabs is a winding-order guard. Only the FIRST of the two glow quads is pulsed; the second is a clone (via 0x007D8540) whose scale is set once at build time."
  - claim: "Torpedo flare-star alpha: 0x004F5600 walks the flare mesh's NiColorA vertex-color array (ctrl+0x60 -> +0xD0 modelData -> +0x28 m_pkColor, stride 16, alpha at +0xC) and per flare quad computes u = (t - startTime[i]) / P, respawning with a fresh randomized start when u > 1. Envelope: u<0.30 -> a = u*3.3333 (fade in); u<0.70 -> a = 1.0 (hold); u<1.00 -> a = 1.0 - (u-0.70)*3.3333 (fade out); else 0. Per-flare start times are DE-PHASED on the first frame: startTimes[i] = t - rand01() * P."
    address: 0x004F5600
    function: torpedo_flare_alpha_envelope
    confidence: high
    note: "All four constants byte-verified in .rdata: 0x0088CB58 = 0.3, 0x0088CB5C = 0.7, 0x00888860 = 1.0, 0x0088DD70 = 3.3333333 (= 1/0.3). DAT_008E1060 = int 4 (verts per quad). The de-phasing is why the flare star twinkles asynchronously rather than strobing as one."
  - claim: "REFUTED: torp+0x168 is NOT a flare-modulation singleton. FUN_004F58D0 is a hand-rolled DYNAMIC CAST that walks the root's first child's RTTI parent chain looking for DAT_009A22A0 — the NiRTTI of the 0x154-byte NiDirectionalLight-family node (vtable 0x008898B0). torp+0x168 caches the torpedo's own DYNAMIC LIGHT."
    address: 0x004F58D0
    function: Torpedo_GetLight
    confidence: high
    note: "Each frame, Torpedo::Update attaches/detaches that light to the TARGET ship (+0x128) and the FIRING ship (+0x118) by RADIUS: r = light[+0x14C] * 100.0 (DAT_0088CE78); if dot(d,d) <= r*r it calls ship->vtable[0xD8] (attach dynamic effect), else ship->vtable[0xDC] (detach). The torpedo LIGHTS THE SHIPS IT FLIES PAST. The prior pass's 'flare modulation off the torpedo->parent vector' speculation is refuted."
  - claim: "The DISRUPTOR gets NO controller — it is animated imperatively from Torpedo::Update. FUN_004F5520 has exactly one xref (inside 0x004F4630, the photon/quantum builder); 0x004DD250 never calls it. Instead Torpedo::Update does `if (torp+0x130) call FUN_00578800`, which reads the torpedo's velocity (0x005A05A0), normalizes it, and re-orients/rebuilds the bolt."
    address: 0x004DD250
    function: disruptor_has_no_controller
    confidence: high
    note: "The two projectile families use two ENTIRELY DIFFERENT animation architectures: photon/quantum = engine NiTimeController on the controller list; disruptor = game-loop imperative rebuild. 0x004DD250 builds a procedural ring/helix NiTriShape subclass (vtable 0x0088D138) with a 4-entry taper table at DAT_0088D11C..0088D134. torp+0x130 IS the disruptor flag, and FUN_00578730 explicitly zeroes it on the photon/quantum path."
  - claim: "OQ-F CLOSED: the beam-assembly class (vtable 0x0088D5A4) is PhaserGraphic : NiNode (own NiRTTI 0x00986368, registered by 0x004E4050, name string byte-verified at 0x008E0FE0). The tube mesh (0x0088D410) and glow sprite (0x0088D4F0) have NO NiRTTI of their own — they are unnamed C++ subclasses that report themselves to the engine as NiTriShape and NiBillboardNode respectively. The two lights are NiPointLight (0x008898B0, NiRTTI 0x009A22A0)."
    address: 0x008E0FE0
    function: PhaserGraphic_class_identity
    confidence: high
    note: "NiRTTI m_pcName is zero in the image (runtime-initialized), so identification went via the registration sites (push &parentRTTI; push &name; mov ecx, &ms_RTTI; call 0x00818F20). Corrects the earlier 'directional light' guess: the beam lights are POINT lights, with attenuation const/linear/quadratic at +0x148/+0x14C/+0x150."
  - claim: "OQ-F CLOSED: the five NiProperty objects on the beam mesh are NiTextureModeProperty (0x008896CC), NiVertexColorProperty (0x00889694), NiZBufferProperty (0x00888A40), NiAlphaProperty (0x00888A08) and NiFogProperty (0x00888998). The NiZBufferProperty ends at z-test ON / z-write OFF; the NiAlphaProperty ends at blend enable, src = SRCALPHA (6), dst = ONE (0) — ADDITIVE BLENDING SCALED BY VERTEX ALPHA, which makes vertex alpha the master visibility knob for both the tube and the glow sprites."
    address: 0x00888A08
    function: beam_niproperty_identities
    confidence: high
    note: "All five resolved via their GetRTTI stubs to parent NiRTTI 0x009A1528 = NiProperty. The prior pass inferred these from behaviour only. Bonus: the ctor also attaches a 'GlowPass : NiExtraData' marker (vtable 0x0088B730, NiRTTI 0x009861B0) to both the tube and the sprites — a bloom/glow render-pass tag."
  - claim: "OQ-B CLOSED: beam ring radii. R[0] = R[5] = TaperRadius (the TIP radius); R[2] = MainRadius * distScale(d_start); R[3] = MainRadius * distScale(d_end); R[1] and R[4] sit 75% of the way from TaperRadius to the body radius (k = 0.25, byte-verified at 0x00889190) — so the taper is CONVEX (an ogive), not a linear cone. CoreScale multiplies the inner tube's X and Z only (same ring positions), confirming it scales the core relative to the shell."
    address: 0x004E5040
    function: PhaserBeamMesh_tessellate
    confidence: high
    note: "Recovered by raw disassembly — Ghidra has no function at 0x004E5040. Ring axial positions: taper t = clamp(0.5*L*TaperRatio, TaperMinLength, TaperMaxLength), then s = [0, t/2, t, L-t, L-t/2, L] when free-flying, or [0, t/2, t, L, L, L] when the beam is touching a target (far end collapses to a blunt tip at the impact point). The tube axis is +Y and the cross-section sweeps theta = 0..PI only — a HALF-tube."
  - claim: "OQ-B CLOSED: the camera-distance logic is a TWO-SIDED width scale, and the prior 'minimum-width clamp at 10.0' hypothesis is HALF-REFUTED. scale = max(d * 0.10, 0.5) when d < 10.0; 1.0 when d <= 100.0; min(d * 0.01, 4.0) beyond. The NEAR branch makes the beam THINNER (0.5x floor) so a beam firing past the bridge camera does not blow up into a wall; the FAR branch widens it (up to 4x at d >= 400) so a distant beam never goes sub-pixel."
    address: 0x004E5272
    function: beam_camera_distance_width_scale
    confidence: high
    note: "All constants byte-verified: 0x0088C548 = 10.0, 0x0088D0B8 = 0.1, 0x008887A8 = 0.5, 0x0088CE78 = 100.0, 0x00888860 = 1.0, 0x0088D4E4 = 0.01, 0x00888B5C = 4.0. ALSO: 0x004695F0 is NOT a distance helper — it is NiPoint3::operator- (a 3-float subtract). The camera additionally drives a ROLL QUATERNION written to the mesh's world rotation, so the open face of the half-tube always points at the viewer — which is WHY only half a cylinder is ever built."
  - claim: "OQ-B CLOSED: PhaserProperty.PhaserWidth (+0xD0) is UNUSED — a script-visible, write-only vestige. The PhaserGraphic ctor passes property +0xD4..+0x13C to the mesh/sprite ctors and SKIPS +0xD0. Its only reader in the binary is PhaserBank::GetPhaserWidth (0x00570CC0), whose only caller is its SWIG wrapper — and no shipped .py calls GetPhaserWidth, though hundreds of hardpoint scripts call SetPhaserWidth."
    address: 0x00570CC0
    function: PhaserWidth_is_dead
    confidence: high
    note: "Beam width comes ENTIRELY from MainRadius / TaperRadius / CoreScale. Most plausibly a pre-PhaserGraphic width parameter that MainRadius superseded. Every hardpoint in the game sets a value that nothing reads (e.g. galaxy.py:229 VentralPhaser3.SetPhaserWidth(0.3))."
  - claim: "Beam texture coords: U runs along the beam LENGTH (U = axial_s * LengthTextureTilePerUnit + scrollOffset, and scrollOffset is what TextureSpeed advances); V runs around the PERIMETER (V = (j/(N-1)) * PerimeterTile + (rollAngle/PI) * PerimeterTile), so the texture stays pinned in world space as the half-tube rolls to face the camera. Per-vertex alpha = (lerp(0.7, 1.0, |viewDot|) * sin(theta_j))^2 — a soft silhouette falloff that goes to zero at the two edges of the half-tube."
    address: 0x004E5F12
    function: beam_texcoords_and_alpha
    confidence: high
    note: "Only the ALPHA channel is touched per frame; RGB is baked once in the ctor as a gradient across the sides (shell +0xD4 -> +0xE4, core +0xF4 -> +0x104)."
  - claim: "OQ-C REFUTED: the beam's impact glow sprite is NOT invisible and there is NO shipped bug. Its per-frame update is 0x004E6810 (vtable slot 35 — a function Ghidra does not have), which REWRITES all 8 vertex alphas to (1.0 - occlusion) every frame. It is an OCCLUSION-FADING LENS GLOW: it ray-tests the owner and the set's object list, ramps occlusion(+0x130) by +/- 5.0 * dt clamped to [0,1] (a 0.2s fade), and is throttled to 15 Hz (0.0666667s, 0x0088D5A0)."
    address: 0x004E6810
    function: glow_sprite_occlusion_fade
    confidence: high
    note: "The alpha-zeroing loops in 0x004E6E90 / 0x004E75B0 / 0x004E78B0 that motivated the bug hypothesis are INITIALIZATION — each is paired with setting the SNAP FLAG (+0x12C), which makes the next update snap occlusion straight to 0 or 1 instead of ramping. 'Un-cull, zero the alphas, set snap' is a coherent reset sequence. The prior pass called this a possible shipped bug only because it could not see 0x004E6810."
  - claim: "OQ-D CLOSED: WeaponProperty+0x54 is DamageRadiusFactor (SWIG: swig_WeaponProperty_GetDamageRadiusFactor @0x0063BE40 / Set @0x0063BEB0; App.py names it). Its live consumer is ShipClass AoE-radius code at 0x005B65A3, which reads the property FRESH each time via Weapon::GetDamageRadiusFactor (0x00583260)."
    address: 0x0063BE40
    function: WeaponProperty_DamageRadiusFactor
    confidence: high
    note: "WeaponProperty layout is settled: +0x48 Dumbfire, +0x4C WeaponID, +0x50 Groups, +0x54 DamageRadiusFactor, +0x58 IconNum, +0x5C/+0x60 Icon X/Y. The +0x50 adjacency was a red herring — it is just field order."
  - claim: "OQ-D CLOSED: PhaserBank+0xD4 is a DEAD FIELD. It caches DamageRadiusFactor * powerScale, is written by exactly two functions (PhaserBank::SetProperty 0x00570F40 unscaled, and PhaserBank::SetPowerSetting 0x00570F60 scaled), and is READ BY NOTHING. Therefore the phaser power setting has NO effect on damage radius: the ship-side consumer calls Weapon::GetDamageRadiusFactor() and gets the raw property value."
    address: 0x00570F60
    function: PhaserBank_0xD4_is_dead
    confidence: high
    note: "Proven by an exhaustive scan: 0xD4 cannot be encoded as a disp8, so every [reg+0xD4] access must carry the literal disp32 bytes D4 00 00 00. All such float sites in the image were back-decoded; the only ones in the weapon translation unit are the two writes. (The trap: PhysicsObjectClass also uses +0xCC/+0xD0/+0xD4, as an angular-velocity direction vec3.) The {0.5, 1.0, 1.0} scale table (byte-verified at 0x00893188/8C/90) is thus a THIRD MED == HIGH quirk — but a moot one, since the product is never consumed."
  - claim: "Weapon::CanFire (0x0056FA10, `xor al,al; ret`) and Weapon::FireDumb (0x0056FA00, `xor al,al; ret 8`) are FAIL-SAFE BASE STUBS returning FALSE. They live in WEAPON's vtable (0x00893834), not EnergyWeapon's — EnergyWeapon overrides neither. So an ENERGY weapon can never dumbfire (PhaserBank and TractorBeamProjector both inherit the FALSE stub at +0x80); only TorpedoTube overrides FireDumb (0x0057C9E0)."
    address: 0x0056FA10
    function: Weapon_CanFire_FireDumb_stubs
    confidence: high
    note: "Confirms the prior doc's structural hypothesis that the base CanFire is an always-FALSE stub so derived weapons that do not override fail safe. It also sharpens the UpdateWeapons dumbfire fallback (section 3.2 step 6): that path can only ever fire a TORPEDO TUBE, because it is the only shipped class with a real FireDumb body. NOTE: a subagent overstated this as 'no weapon ever dumbfires' by omitting TorpedoTube from its vtable table — that is wrong; torpedoes do."
  - claim: "0x005859D0 is IsCachedValidTarget(obj) — a membership test against a per-ship, per-frame valid-target set rebuilt by 0x005856D0, whose only caller is SetClass::Update (0x0040FFB0) immediately before it ticks each ship's PhaserSystem and TractorBeamSystem. The filter (Weapon::IsValidTarget, 0x005671D0) rejects a target when the weapon is disabled, when the target's ship is CLOAKED (ship+0x2DC cloak subsystem, +0xAC == 1), or when the target is in a different Set."
    address: 0x005859D0
    function: IsCachedValidTarget
    confidence: high
    note: "Consumed by exactly two functions — PhaserBank::Fire (0x0057106E) and TractorBeamProjector::Fire (0x0057EE8C) — and in both a false result routes to StopFiring. This is the concrete mechanism by which CLOAKING breaks a phaser lock: the cloaked ship is dropped from the valid-target set at the top of the frame, and Fire bails through StopFiring."
  - claim: "Torpedo impact visuals do NOT go through opcode 0x29. Effect selection is in ShipClass::HandleWeaponHitEvent (0x005AF010): event+0x2C = weapon type (0 phaser, 1 torpedo), event+0x58 = 0 shield / nonzero hull, dispatching to the Python Effects.TorpedoShieldHit / TorpedoHullHit / PhaserHullHit."
    address: 0x005AF010
    function: ShipClass::HandleWeaponHitEvent
    confidence: high
    note: "Effects.TorpedoHullHit builds a TGSequence: CreateWeaponExplosion(radius*3, 1.25) + (LOD >= MEDIUM) 50% sparks + 20% smoke + a random explosion sound. Opcode 0x29 is the separate cosmetic hull-breach GEOMETRY system. Two independent cosmetic systems; neither carries HP."
  - claim: "There is NO shared beam/effect base class. PhaserGraphic (0x008E0FE0) and TractorBeamGraphic (0x008E1074) are parallel SIBLINGS with an identical property schema and an identical Update(start, dir, len, gameTime) signature (0x004E78B0 vs 0x004F8990), but no common ancestor and no shared builder — 0x004E40A0 has exactly one caller."
    address: 0x008E0FE0
    function: no_shared_beam_base_class
    confidence: high
    note: "The 6 tractor modes (TractorBeamSystem+0xF4) are NOT visually distinguished in C++ at all — no per-mode color or texture index. The mode handlers are pure physics."
  - claim: "EnergyWeaponProperty+0x80 FireSound is a BASE NAME from which THREE sounds derive: GetFireStartSound (0x0056FC10) = FireSound + \"Start\" (cached at weapon+0xC0) and GetFireLoopSound (0x0056FCC0) = FireSound + \"Loop\" (cached at weapon+0xC4). Phasers play Start+Loop (handles at +0xA4/+0xA8); the tractor plays the bare FireSound. TorpedoTubeProperty has NO sound field at all."
    address: 0x0056FC10
    function: EnergyWeapon::GetFireStartSound
    confidence: high
    note: "Sound is NOT gated on locality — locality only selects the GAIN. The real guards are ship->Set (+0x20) != NULL and set+0x74 != NULL (the sound scene). Torpedo audio must come from the Python projectile module."
unverified:
  - "Inside the glow sprite's occlusion update (0x004E6810), the branch at 0x004E68C4/0x004E6945 reads [[esi+0x110]+0x14] and compares it to 1.0 before counting a hit as occluding — almost certainly a hit-record with an opacity field ('do not let transparent geometry occlude'), but the type was not chased. Does not affect the OQ-C verdict."
  - "The torpedo controller's BASE CLASS NAME. The NiTimeController FAMILY is certain (SetTarget's body is decisive), but 'NiAlphaController' comes from a merged Ghidra symbol on 0x007D9B60 alone and was not verified against an NiRTTI string."
  - "DAT_009A28D0 / DAT_009A28D4 byte values (2PI / PI). These live in BSS and are not readable from the PE. The identification is inferred from the INITIALIZER'S STRUCTURE (0x00812D70 writes [9A28D0] = 2 * [9A28D4]; 0x00812D50 writes [9A28CC] = 0.5 * [9A28D4]) — high confidence, but an inference, not a byte read."
  - "Torpedo controller vtable slots 0 (0x004E3530) and 19 (0x004F5BA0) — overridden but not read. Neither is on the animation path."
  - "The five NiProperty class identities attached to the beam mesh (vtables 0x008896CC / 0x00889694 / 0x00888A40 / 0x00888A08 / 0x00888998) — inferred from BEHAVIOUR (z-test on / z-write off; additive blend word 0xFFB5; alpha 1.0 material) but NOT confirmed via NiRTTI."
  - "The exact value of the local-ship sound-gain constant at 0x0088BF24. One 2026-07-14 pass read it as 0.9f; another could not recover the literal. The remote fallback (0.6f) is certain."
  - "TorpedoTubeProperty+0x88 (ReloadDelay) now has NO known consumer: the CanFire cooldown gate reads +0x84. See OQ2."
companions:
  - docs/gameplay/combat-mechanics-re.md
  - docs/gameplay/damage-system.md
  - docs/gameplay/power-system.md
  - docs/protocol/set-phaser-level-protocol.md
  - docs/protocol/game-opcodes.md
---

> [!WARNING]
> **This doc was substantially wrong and has been rewritten (2026-07-13).** The prior revision advertised itself as "substantially trustworthy — ZERO formula errors, ZERO constant errors". That assessment was false. The re-audit found: a wrong class-hierarchy root, an **invented field** ("intensity mode") that does not exist, a phaser damage formula wrong in both numerator and denominator, a **fabricated constants table** (every float `DAT_` symbol in it is a folded literal that does not exist), a retracted correction (`C1`) that made the vtable *worse* than the text it replaced, and a network-authority model that got the sender backwards. Several of the prior revision's own "corrections" were the errors.
>
> **The lesson generalizes** (and matches [v5-validation-blind-spot](../../.claude/agent-memory/)): a v5 "verified" stamp attests that *addresses* were checked. It does not attest that the *semantics* attached to them are right, and it does not attest completeness. Treat confident prose in pre-2026-07-13 docs as a hypothesis.

> [!NOTE]
> **2026-07-14 rendering pass.** [Part 5](#part-5-rendering-visuals-and-audio) is new: the phaser beam pipeline (including what "phaser buildup" actually *is*), torpedo projectile visuals and animation, pulse/tractor rendering, weapon audio, and the headless-server implications. The pass also **closed prior OQ1, OQ2 and OQ3** and produced **two retractions** to the 2026-07-13 text — the "0.9/0.6 beam draw depth" is *sound gain*, and `0x00575270` is `PulseWeapon::GetDamageScale`, not a beam scale.
>
> **Method note worth keeping:** the highest-value functions in this pass (`PhaserBank::CanFire` / `Fire` / `StopFiring` / `SetPowerSetting`, `TorpedoTube::Fire` / `CanFire`, `Torpedo::Update`) have **no Ghidra function at all** — they are reachable only through vtable *data* pointers, which auto-analysis skips. All came out of raw pefile + capstone disassembly. **If a virtual is "missing from the corpus", that is a statement about Ghidra, not about the binary.**

# Bridge Commander Weapon Firing Mechanics

Reverse-engineered from `stbc.exe` via the decompiled corpus in `reference/decompiled/` and the SWIG binding table. This revision is written as a **behavioral specification** — formulas, field offsets, gate conditions, and wire layouts — with no reproduced source. That is deliberate: OpenBC is a clean-room reimplementation, and the prior revision's transcribed pseudocode blocks were a liability for that goal as well as a vector for the errors above.

## How this doc was settled

The single most valuable oracle is the **SWIG wrapper table** (`reference/decompiled/07_audio_input.c`, ~4,000 wrappers). SWIG wrappers compile virtual calls into an explicit vtable-offset dereference, which hands you **method name → exact vtable slot** with no inference required. They also expose field offsets directly, because most getters are inline reads. Where the SWIG table, the Python shadow classes (`reference/scripts/App.py`), and the C++ constructor chains agree, a claim is settled.

Two method notes that cost the prior revision dearly:

- The corpus now has **merged symbols**. Grepping `FUN_<addr>` silently misses functions that exist under real names. Grep the header-comment form (`====== 0x00572b80`) instead.
- Ghidra **folds `.rdata` float loads into literals**. A named `DAT_` for a float constant is therefore usually *not* recoverable from the decompile — and if a prior pass wrote one down, it may well have been invented. Verify existence before citing.

---

## Overview

Bridge Commander has three weapon families — **phasers** (continuous beam), **torpedoes** (projectile), and **pulse weapons** — each with a per-weapon object and a per-ship container that owns and schedules them.

### Class hierarchy

```
ShipSubsystem                vtable 0x00892FC4   size 0x88    IsA 0x8028
├── PoweredSubsystem         vtable 0x00892D98   size 0xA8
│   └── WeaponSystem         vtable 0x008938C4   size 0xF0    IsA 0x801D
│       ├── TorpedoSystem    vtable 0x00893598   size 0x11C   IsA 0x801E
│       ├── PhaserSystem     vtable 0x00893240   size 0xF4    IsA 0x801F
│       ├── PulseWeaponSystem vtable 0x008933B0  size 0xF0    IsA 0x8020
│       └── TractorBeamSystem
└── Weapon                   vtable 0x00893834   size 0xA0    IsA 0x802A
    ├── TorpedoTube          vtable 0x00893630   size 0xB0    IsA 0x802F
    └── EnergyWeapon         vtable 0x008930D8   size 0xC8    IsA 0x802B
        ├── PhaserBank       vtable 0x00893194   size 0x128   IsA 0x802C
        ├── PulseWeapon      vtable 0x00893318   size 0xD4    IsA 0x802D
        └── TractorBeamProjector
```

Four structural facts the prior revision got wrong, all of which matter for OpenBC:

1. **`0x00892FC4` is `ShipSubsystem`, not `Weapon`.** The real `Weapon` vtable is `0x00893834`.
2. **`Weapon` derives `ShipSubsystem` *directly*.** It is **not** a `PoweredSubsystem`. Only the *System* containers are powered — an individual phaser bank has no power state of its own; it reads its system's.
3. **`TorpedoTube` derives `Weapon` directly**, not `EnergyWeapon`. (Its constructor calls the `Weapon` constructor. The size arithmetic closes exactly: `Weapon` 0xA0 plus the tube's four own fields = 0xB0.) Torpedoes are not energy weapons, which is why they have no charge.
4. **`WeaponSystem` is a real class and the base of all four System containers** — not the loose "container" the prior revision described.

`PulseWeapon` sits on the **EnergyWeapon** branch, a sibling of `PhaserBank` — not on the torpedo branch.

### Weapon vtable slots

Names come from the SWIG wrappers, which dispatch through these slots by offset. This is direct evidence, not inference.

| Slot | Offset | Method | PhaserBank | TorpedoTube |
|------|--------|--------|------------|-------------|
| 0 | +0x00 | scalar deleting dtor | 0x00570EB0 | 0x0057C5C0 |
| 30 | +0x78 | **`StopFiring()`** | 0x00571200 (override) | 0x005833F0 (inherited base) |
| 31 | +0x7C | **`Fire(dt, flag)`** — guided, at a target | 0x00570FE0 | 0x0057C770 |
| 32 | +0x80 | **`FireDumb(dt, flag)`** — unguided | 0x0056FA00 (inherited) | 0x0057C9E0 (override) |
| 33 | +0x84 | **`CanFire()`** | 0x00571E60 | 0x0057D780 |
| 34 | +0x88 | **`CalculateRoughDirection()`** | 0x00572C50 | 0x0057DE90 |
| 35 | +0x8C | **`CalculateWeaponAppeal()`** — AI target scoring | (inherited) | (inherited) |
| 36 | +0x90 | **`EnergyWeapon::SetPowerSetting(int)`** | 0x00570F60 | n/a (not an EnergyWeapon) |

`WeaponSystem` has its own separate layout, including **+0x94 `SetGroupFireMode(mode)`**.

> [!IMPORTANT]
> **`+0x80` is `FireDumb`, not a "supplementary fire" path.** This is the prior revision's single most consequential error, because it gave OpenBC implementers actively wrong guidance about where to put which body.
>
> `TryFireWeapon` (`0x00584E40`) **never calls `+0x80`**. On a failed shot it clears the weapon's target and retries **`+0x7C`**. The only `+0x80` call site in the firing path is in `UpdateWeapons`, gated on *(the system has zero targets)* **and** *(`Weapon::IsDumbFire()` is set)*.
>
> The torpedo side corroborates this independently: `TorpedoTube::FireDumb` (`0x0057C9E0`) hard-codes the `noTarget` bit in the packet it emits, so it can *never* fire at a target. A path that cannot fire at a target is not the path normal combat runs through.

> [!NOTE]
> **`+0x88` is `CalculateRoughDirection`, not `IsFiring`.** An earlier audit memo asserted `vtable+0x88 = IsFiring`; that conflates a **field** offset with an identically-numbered **slot** offset. `IsFiring` never goes through a vtable — it is an inline read of the *field* at `+0x88`. Both `CalculateRoughDirection` implementations return a **direction**, not a position, so the prior revision's "GetFirePosition (torpedo)" was wrong twice over.

---

## Part 1: Phasers (Energy Weapons)

### 1.1 The four fields the prior revision collapsed into one

There is **no "intensity mode" field**. The prior revision invented one and then wrote a "clarification" explaining that it mysteriously lived in two places. In reality four distinct fields are read on the firing path:

| Field | Real identity | Oracle |
|-------|---------------|--------|
| `EnergyWeapon+0xAC` | **PowerSetting** — per-bank int, constructor default 1 | `swig_EnergyWeapon_GetPowerSetting` @ 0x00617E70 |
| `PhaserSystem+0xF0` | **PowerLevel** — the field opcode 0x12 (SetPhaserLevel) writes | `swig_PhaserSystem_GetPowerLevel` @ 0x00618550 |
| `PhaserBank+0xF4` | **Beam state machine** — 1 = ramp-up, 2 = lasing, 3 = sustain | written by the fire path |
| `PhaserBank+0xF0` | **Beam length** (distance to hit) — a *different* `+0xF0` from the parent's | scales the beam direction vector |

The prior "Clarification 1" was a misreading of the last two: `PhaserBank+0xF4` and `PhaserSystem+0xF0` are unrelated fields that happen to both be read while firing.

### 1.2 EnergyWeapon / PhaserBank field layout

| Offset | Type | Name | Notes |
|--------|------|------|-------|
| +0x18 | ptr | Property | `EnergyWeaponProperty*` |
| +0x1C | int | NumChildSubsystems | |
| +0x20 | ptr | ChildSubsystems | |
| +0x24 | ptr | ParentSubsystem | the owning `PhaserSystem` |
| +0x30 | float | Condition | absolute |
| **+0x34** | **float** | **ConditionPercentage** | **health ratio — NOT a power level** |
| +0x3C | float | LastUpdateLength | |
| +0x40 | ptr | ParentShip | |
| +0x44 | bool | Invincible | |
| +0x54 | float[3] | Position | |
| +0x88 | byte | IsFiring | (Weapon base) |
| +0x8C | int | TargetID | (Weapon base) |
| +0x90..+0x98 | float[3] | Target aim offset | (Weapon base) — source of the wire vec4 |
| +0x9C | float | Fire delay timer | (Weapon base) — randomized at construction |
| +0xA0 | float | ChargeLevel | |
| +0xAC | int | **PowerSetting** | default 1 |
| +0xBC | float | ChargePercentage | |
| +0xD8..+0xE0 | float[3] | Beam origin | |
| +0xE4..+0xEC | float[3] | Beam direction | |
| +0xF0 | float | **Beam length** | |
| +0xF4 | int | **Beam state** | 1 = ramp-up, 2 = lasing, 3 = sustain |
| +0xF8 | ptr | Beam visual object | |
| +0x118 | float | Damage-time accumulator | reset after each damage application |

> [!IMPORTANT]
> **`+0x34` is `ConditionPercentage`, a `ShipSubsystem` field shared by every subsystem.** The prior revision called it `power_level` and built the recharge formula, the damage formula, and the `IsDisabled` pseudocode on that misreading.

#### EnergyWeaponProperty (at +0x18)

| Offset | Name | Accessor |
|--------|------|----------|
| +0x20 | MaxCondition | |
| +0x40 | **DisabledPercentage** | (a fraction — the prior revision's "condition = 1000.0" row was wrong) |
| +0x68 | MaxCharge | 0x0056F900 |
| +0x6C | RechargeRate | 0x0056F8E0 |
| +0x70 | NormalDischargeRate | 0x0056F8F0 — **never read by the firing path** |
| +0x74 | MinFiringCharge | 0x0056F910 |
| +0x78 | MaxDamage | 0x0056F930 |
| +0x7C | MaxDamageDistance | 0x0056F940 |
| +0x80 | FireSound | |
| +0x84 | IndicatorIconNum | |
| +0x88 / +0x8C | Indicator icon X / Y | |

All six accessor addresses are confirmed and route through the property fetch at `0x0056F8D0`.

`EnergyWeaponProperty` derives `WeaponProperty`, and so does `TorpedoTubeProperty` — they are **siblings**. That is why both legitimately use the `+0x84`/`+0x88` byte range for entirely different things.

### 1.3 Charge: recharge, discharge, and the frozen third state

`PhaserBank::UpdateCharge` at **0x00572B80** has three outcomes, not two.

**Recharging** (`IsFiring == 0`):

```
charge += RechargeRate × ConditionPercentage × dt × powerFraction
if (weapon is NOT on the local player's ship)  charge ×= 1.25
charge = min(charge, MaxCharge)
```

A damaged phaser bank recharges proportionally slower, because `ConditionPercentage` is its own health ratio. The `1.25` is a **boost** for AI and remote ships, not a penalty.

> [!IMPORTANT]
> **The locality test reads `GameLive` (`0x0097FA89`), not `IsHost`.** The logic is: *assume local; if a live MP game is running, "local" means this weapon's ship is the local player's ship.* Two consequences OpenBC must reproduce:
> - In **single-player**, the test never runs, so every weapon counts as local and **the 1.25 boost is inert**.
> - On a **dedicated server** there is no local player ship, so **every ship gets the boost**.
>
> The prior revision rendered this global as `g_IsHost` — the exact pre-cascade flag-name inversion `CLAUDE.md` warns about.

**Discharging** (`IsFiring == 1` **and** beam state ∈ {2, 3}):

```
charge -= dischargeRate(PhaserSystem.PowerLevel) × dt
if (charge <= 0)  charge = 0; StopFiring()
```

**Frozen** (`IsFiring == 1` **and** beam state == 1): neither branch runs, so **charge does not change during beam ramp-up**. The prior revision missed this state entirely.

#### Discharge rate — selected by `PhaserSystem+0xF0` (PowerLevel)

| PowerLevel | Rate |
|------------|------|
| 0 (LOW) | 0.35 |
| 1 (MED) | **1.0** |
| 2 (HIGH) | **1.0** |
| anything else | 0.0 |

**Levels 1 and 2 are identical.** This is a shipped behaviour; document it, don't "fix" it. Note also that `NormalDischargeRate` (property `+0x70`) is **never read** by this path — it survives only in its accessor and the state serializer. Any mod that tunes it is tuning a dead field.

### 1.4 Phaser damage per tick

`0x00572A50`:

```
damage = MaxDamage
       × (bank.ConditionPercentage × system.ConditionPercentage)   // = GetOverallConditionPercentage
       × min(MaxDamageDistance / distance, 1.0)                    // DISTANCE FALLOFF
       × damageScale(PhaserSystem.PowerLevel)
       × dt
```

| PowerLevel | Damage scale |
|------------|--------------|
| 0 (LOW) | 0.25 |
| 1 (MED) | **0.5** |
| 2 (HIGH) | **0.5** |

> [!IMPORTANT]
> **The prior revision's third term was wrong in both numerator and denominator.** It claimed `min(current_charge / max_damage_distance, 1.0)` — dividing a charge by a distance. The real term is a **distance falloff**: full damage inside `MaxDamageDistance`, inverse falloff beyond it. **Charge does not enter the damage formula at all.** The `distance` argument is the beam length (`PhaserBank+0xF0`) and `dt` is the accumulator at `+0x118`.

Because both tables have MED == HIGH, **the phaser is effectively binary at the C++ level** (LOW vs not-LOW). Any HIGH-vs-MED difference the player perceives is UI, animation, or sound.

> [!WARNING]
> **Shipped bug.** In `0x00572A50` the damage-scale local is **left uninitialized** when `PhaserSystem+0xF0` falls outside {0, 1, 2} — and `PhaserSystem::SetPowerLevel` (`0x00574200`) writes that field **with no range check**. A script calling `SetPowerLevel(5)` produces garbage phaser damage from whatever happened to be on the stack. (The discharge-rate lookup is safe by contrast: it returns 0.0 for out-of-range.) OpenBC should clamp on write.

### 1.5 What actually happens on fire

`PhaserBank::Fire` is the vtable+0x7C entry at **`0x00570FE0`**; it does target lookup and arc math and then calls the beam driver **`PhaserBank::FireBeam` at `0x00571F40`**. (Both bodies were recovered on 2026-07-14 — see §1.6.)

**First shot** (`IsFiring` was 0) runs setup: acquire or create the beam visual, attach it to the scene, set beam state = 1 (ramp-up), zero the beam length, set `IsFiring` = 1. Then post **two** events: `0x00800081` and `0x0080007C` (ET_WEAPON_FIRED — the same event the torpedo path posts). The full visual pipeline is **Part 5**.

> [!WARNING]
> **Retracted: the "draw depth 0.9 local / 0.6 otherwise" claim.** Those numbers are **3D sound gain**, not a renderer value. `PhaserBank::Fire` looks up two sounds by name and writes `soundInstance+0x68` (the gain field) = a constant at `0x0088BF24` when the firing ship is the local player's ship, else `0.6f`. There is **no z-bias, no depth-write change, and no sort priority** anywhere on the beam path. Two independent 2026-07-14 Ghidra passes found this separately; the same shape appears in `PulseWeapon::Fire` and `TractorBeamProjector::Fire` (where the remote fallback is `0.5f`). See §6.5.

**Every subsequent tick** advances a three-state beam machine:

| State | Behaviour |
|-------|-----------|
| 1 — ramp-up | Wait on a clock timer, then advance to state 2 and start the beam animation. **Charge is frozen here.** |
| 2 — lasing | Trace the beam each tick; on timer completion advance to state 3. |
| 3 — sustain | Continue tracing and applying damage. |

**Damage** is applied along the traced beam segment, computing the per-tick damage of §1.4 and then zeroing the time accumulator at `+0x118`.

The prior revision's 7-step list here was largely unsourced and wrong: it named the wrong beam-creation function, invented a "beam velocity", and cited the **network receive/replay** function as something `Fire` calls.

### 1.6 CanFire — RECOVERED (2026-07-14)

**Prior OQ1 is closed.** `PhaserBank::CanFire` (`0x00571E60`, vtable+0x84) is not a Ghidra function — it is reachable only through a vtable *data* pointer, which auto-analysis skips. It was recovered by raw-disassembling `stbc.exe` with pefile + capstone, and the `PhaserBank` vtable at `0x00893194` was confirmed in the same pass by scanning `.rdata` for its four code addresses (`+0x78` StopFiring, `+0x7C` Fire, `+0x84` CanFire, `+0x90` SetPowerSetting).

The real gate list, in order:

1. **Ship alive** — false if the parent ship (`+0x40`) reports destroyed (`0x005AC450`, which the prior revision had correctly guessed as a ship-alive helper).
2. **Charge** — if the bank is *already* firing, require `ChargeLevel (+0xA0) > 0`. If it is *not* yet firing, require `ChargeLevel ≥ MinFiringCharge` (property `+0x74`). **The threshold to *start* a beam is higher than the threshold to *sustain* one** — that asymmetry is the whole reason a phaser can drain to empty mid-beam.
3. **Not disabled** — `DisabledPercentage (property+0x40) < bank.ConditionPercentage (+0x34) × system.ConditionPercentage (+0x34)`. Note this is the **product** of the two condition percentages, i.e. exactly `GetOverallConditionPercentage` — the same quantity the damage formula uses (§1.4).

That is three gates, not the prior revision's struck six. There is **no** power-diff check and **no** separate arc check inside `CanFire` — the arc test lives in `PhaserBank::CanHit` (`0x00571EE0`, `swig_PhaserBank_CanHit` @ 0x00619030), which compares against `ArcWidthAngleMin/Max` and `ArcHeightAngleMin/Max` (property `+0x94..+0xA0`).

**`PhaserBank::Fire` (`0x00570FE0`)** was recovered the same way. It calls `CanFire()`; on failure it calls `StopFiring()` and returns false. On success it looks up the target (`0x005852A0`), transforms the target position into ship-local space, computes the beam endpoints and aim angle (`0x005714A0`), transforms back to world space, and calls `FireBeam` (`0x00571F40`). **Every failure path calls `StopFiring()`** — which is what makes the beam vanish the instant a target is lost or charge runs out.

**`PhaserBank::SetPowerSetting(int)` (`0x00570F60`)** writes `PowerSetting` (`+0xAC`) and then sets `this+0xD4 = property+0x54 × scale`, where `scale = {0.5, 1.0, 1.0}[level]` (default 1.0 above 2). **`WeaponProperty+0x54` and the consumer of `+0xD4` are both unidentified** — flagged in `unverified`. Note this table is *another* MED == HIGH.

**Related gate logic** — `EnergyWeapon::GetChargePercentage` (`0x0056FDF0`) returns the cached charge percentage only when the **parent system is powered on** (`PoweredSubsystem::IsOn`, `+0x9C`) **and** the subsystem is not disabled; otherwise 0.0. The prior revision's `ship->is_alive` check at `+0x27` is fabricated — that gate is *power*, not *life*. (Life is checked in `CanFire`, gate 1.)

And `0x0056C350` is **`ShipSubsystem::IsDisabled`**:

```
disabled  ⟺  ConditionPercentage < property.DisabledPercentage
             OR (has children AND every child is disabled)
```

Note the recursion is an **all-children-disabled** rule. The prior revision named this "IsSubsystemAlive", then "corrected" it to "IsSubsystemDamaged" with an *any-child* rule — both wrong, and the helper it called "current HP" (`0x0056B960`) actually returns `property+0x40` (`DisabledPercentage`).

> [!CAUTION]
> `GetChargePercentage` performs **no NULL check** on the cast result before dereferencing it. If a phaser bank's parent is ever not a `PoweredSubsystem`, this faults.

### 1.7 Phaser power setting (opcode 0x12)

`PhaserSystem::SetPowerLevel` (`0x00574200`) — the target of the SWIG binding and the endpoint of opcode 0x12 — does three things: posts event `0x008000E0` (SetPhaserLevel) carrying the level as a char; walks its child banks, casts each to `PhaserBank`, and calls **`SetPowerSetting`** (vtable+0x90) on each, **forwarding only levels 0, 1, or 2**; and writes `system+0xF0 = level` itself, **unconditionally and unvalidated** (see the bug in §1.4).

> [!NOTE]
> **The prior revision's Open Question 1 is void, not answered.** It asked whether `SetPowerSetting` keeps `this+0xF4` and `parent+0xF0` "in sync". Those fields are a *beam state machine* and a *power level* — unrelated quantities that were never meant to be in sync. `parent+0xF0` is written by the **system**, not by the bank's `SetPowerSetting`. The bank's own per-bank setting is `+0xAC` (`PowerSetting`), which `SetPowerSetting` almost certainly writes — a strong inference from the SWIG getter, the constructor default, and the state serializer, but **not byte-verified** (`0x00570F60` is not in the corpus).

See [set-phaser-level-protocol.md](../protocol/set-phaser-level-protocol.md) for the wire format.

---

## Part 2: Torpedoes

### 2.1 TorpedoTube layout

`TorpedoTube` derives **`Weapon`**, so it inherits `IsFiring` (+0x88), `TargetID` (+0x8C), the aim offset (+0x90..+0x98) and the fire timer (+0x9C), and adds exactly four fields of its own — which is why its size is 0xB0 (Weapon's 0xA0 plus 0x10).

| Offset | Type | Name | Notes |
|--------|------|------|-------|
| +0x18 | ptr | Property | `TorpedoTubeProperty*` |
| +0x24 | ptr | ParentSubsystem | the owning `TorpedoSystem` |
| +0x34 | float | **ConditionPercentage** | (ShipSubsystem — *not* "power level") |
| +0x40 | ptr | ParentShip | |
| +0xA0 | int | **NumReady** | torpedoes currently loaded in this tube |
| +0xA4 | float | **LastFireTime** | initialized to **-1000.0f** |
| +0xA8 | byte | IsSkewFire | |
| +0xAC | **ptr** | **ReloadTimers** | **pointer to a heap float array**, one entry per slot |

> [!NOTE]
> **Prior OQ3 is closed: yes**, the constructor (`0x0057C4B0`) initializes `LastFireTime` to `-1000.0f`. That sentinel is exactly what makes a first shot pass any *"time since last fire ≥ delay"* comparison.
>
> `+0xAC` is a **pointer**, not an inline array — three proofs: the constructor stores NULL, the destructor frees it, and the state deserializer heap-allocates `numSlots × 4` bytes and stores the result there.

#### TorpedoTubeProperty (at +0x18)

`TorpedoTubeProperty` derives `WeaponProperty` — a **sibling** of `EnergyWeaponProperty`, which is why the two overlap in the `+0x84`/`+0x88` range without conflict.

| Offset | Name | Property accessor | Tube-side forwarder |
|--------|------|-------------------|---------------------|
| +0x6C..+0x74 | Direction[3] | | 0x0057C370 |
| +0x78..+0x80 | Right[3] | | 0x0057C3D0 |
| **+0x84** | **ImmediateDelay** | | **0x0057C400** |
| +0x88 | ReloadDelay | | 0x0057C410 |
| +0x8C | **MaxReady** | | 0x0057C420 |

The prior revision's `?? immediate_delay` row is resolved: **`+0x84`, accessor `0x0057C400`**.

Its "Clar4" (one field, two accessors) is right in substance but wrong in naming: **there is no `GetNumTubes` in the API at all**. The only binding is `GetMaxReady`. Everywhere the prior pseudocode said `GetNumTubes()`, the real call is `GetMaxReady()`. The semantic identity — *slots == max ready == timer-array length* — holds.

#### TorpedoSystem

| Offset | Name | Notes |
|--------|------|-------|
| +0x1C | NumWeapons | |
| +0x40 | OwnerShip | |
| +0xF0 | LastSystemFireTime | (a `TorpedoSystem` field — unrelated to `PhaserSystem+0xF0`, which is PowerLevel; different classes) |
| +0xF4 + N×4 | AmmoCounts[type] | rounds of each type **in stores** |
| +0x104 + N×4 | TorpedoDesc*[type] | `*ptr` = max capacity, `ptr+4` = projectile type id, `ptr+8` = a speed used in hit prediction |
| +0x114 | CurrentAmmoType | |
| **+0x118** | **LoadedCount** | rounds **currently sitting in tubes**, system-wide |

> [!IMPORTANT]
> **`+0x118` is a loaded-count, not "total ammo consumed".** It is incremented **only** by `ReloadTorpedo` and decremented by **both** `Fire` and `UnloadTorpedo`. A consumed-counter would only ever rise. This is a live inventory of rounds in tubes — and it is what finally makes the reload gate legible (§2.2).

### 2.2 Reload

`TorpedoTube::ReloadTorpedo` (**0x0057D8A0**) loads one round:

1. **Gate — tube has room:** `NumReady < property.MaxReady`.
2. **Gate — a round is available:** `AmmoCounts[currentType] ≠ LoadedCount` **and** `AmmoCounts[currentType] − LoadedCount ≥ 0`. In plain terms: *is there a round of this type in stores that isn't already sitting in a tube?* (The code really is written as a `≠` plus a `≥ 0` rather than a single `>`.)
3. Increment `NumReady`; increment the system's `LoadedCount`.
4. **Pick the slot with the largest timer** and mark it loaded by writing **`-1.0f`**. The scan is seeded at `-1.0f` with a strict `<` comparison, so an already-loaded slot can never be re-selected.
5. Post event **`0x00800065`** (ET_RELOAD_TORPEDO), bound to the tube.

> [!NOTE]
> **The prior revision's rationale for the slot choice was backwards.** It said "the longest-timer slot wins so the *most*-recently-fired tube reloads first". Timers *would* count **up** as a slot cools, so the largest timer is the slot that has been cooling **longest** — i.e. the *least* recently fired. It reads as a **FIFO** reload, which is the sensible design.

> [!WARNING]
> **…except the timers never count up.** The 2026-07-14 pass established that nothing ever advances them (§2.6), so this max-scan is **dead code** and `ReloadTorpedo` has no per-frame caller. Read this section as *design intent*, not shipped behaviour.

**`UnloadTorpedo` (`0x0057D9A0`)** — the prior description was incomplete. It gates on `NumReady ≠ 0`, decrements `NumReady`, converts the first slot with a timer `≤ 0` back to `0.0f`, and then — **conditionally**, based on a system-level check — decrements the system's `LoadedCount`. It also posts the *same* `0x00800066` (ET_TORPEDO_FIRED) event that firing posts, but with a **NULL** torpedo in the first object slot.

> [!CAUTION]
> That last point is a latent quirk worth flagging for OpenBC: **an unload emits a "torpedo fired" event with a null torpedo pointer.** Any listener that dereferences the torpedo would fault. Reproducing it faithfully is probably wrong; reproducing it *knowingly* is the point.

**`ClearTimers` (`0x0057C740`)** — writes `0` to every slot up to `MaxReady`. Confirmed exactly as the prior revision described.

### 2.3 Timer state encoding

| Value | Meaning |
|-------|---------|
| `-1.0f` | Slot is **loaded** — a torpedo is ready |
| `0.0f` | Cooldown just started |
| `> 0.0f` | Cooling — value is time elapsed since fire |

Firing converts a slot from `-1.0f` to `0.0f`. Reloading converts the longest-cooling slot back to `-1.0f`.

> [!WARNING]
> **This encoding is the *intent*, not the shipped behaviour.** Nothing ever advances a timer, so the "cooling" state is never actually occupied. See §2.6 — the array is vestigial and the real cooldown is the `LastFireTime` timestamp.

### 2.4 Fire

The two fire bodies are the **guided/unguided pair**, not "primary vs supplementary":

| Slot | Address | Identity |
|------|---------|----------|
| +0x7C | `0x0057C770` | **`TorpedoTube::Fire`** — targeted. The path `TryFireWeapon` actually drives. **Body recovered 2026-07-14.** |
| +0x80 | `0x0057C9E0` | **`TorpedoTube::FireDumb`** — unguided. Hard-codes the wire's `noTarget` bit. |

The decisive evidence is in the serializer: `FireDumb` passes a literal `1` as the argument that *forces* `noTarget`, so **every packet it emits omits the target block**. Since the receive path demonstrably reads target blocks, `FireDumb` cannot be the route for normal targeted combat.

**What `FireDumb` does** (and, by strong inference, what `Fire` does modulo targeting):

1. Check `CanFire()` (vtable+0x84); bail if false.
2. Create the torpedo projectile.
3. Record `LastFireTime` from the global game clock; decrement `NumReady`.
4. **Consume ammo** — decrement `AmmoCounts[currentType]`, and post event `0x00800067` **only if this system's ship is the local player's ship**.
5. Decrement the system's `LoadedCount` (clamped at 0).
6. Convert the first loaded slot (`≤ 0`) to `0.0f` — start its cooldown.
7. **Post event `0x00800066`** (ET_TORPEDO_FIRED), bound to (torpedo, tube).
8. **Post event `0x0080007C`** (ET_WEAPON_FIRED), bound to (tube, owner ship).
9. Record the system's `LastSystemFireTime`.
10. Send the TorpedoFire packet (§2.6).

> [!IMPORTANT]
> **Fire posts *two* events, not one.** The prior revision identified `0x0057DA20` as "SetupTorpedo" — it is not a setup function at all; it **allocates and posts the `0x00800066` event**. Its frontmatter note asserting "Event ID is `0x0080007C`, **NOT** `0x00800066`" is retracted: both fire, in that order.

**`TorpedoTube::Fire` (`0x0057C770`) — body recovered 2026-07-14** (raw disassembly; Ghidra has no function there). It answers prior OQ3: it **duplicates `FireDumb`'s bookkeeping rather than delegating** — but *both* delegate the actual projectile spawn to a shared routine at **`0x0057CD90`**. What `Fire` adds on top of the list above:

- A **firing-solution solve** (`0x005852A0`) — lead the target.
- An **arc / line-of-sight check** (`0x0057DA90`).
- On failure of either, a **fire-failed `TGEvent 0x00800037`**.
- The **target ID and target aim offset** written onto the torpedo.
- It passes **`noTarget = 0`** to the serializer, where `FireDumb` passes a literal `1` — independently re-confirming the `FireDumb` finding from the other side.

**There is no muzzle or launch flash created in C++.** The only launch hook is `TGEvent 0x00800066`, handled in Python — consistent with `GetLaunchSound()` living in the `.py` projectile module (Part 5).

### 2.5 CanFire — RECOVERED (2026-07-14)

**Prior OQ1 is closed for the torpedo side too.** `TorpedoTube::CanFire` (`0x0057D780`) was recovered by raw disassembly. Five gates:

1. **Ammo in the tube** — `NumReady (+0xA0) > 0`. (The prior revision's surviving first gate: confirmed.)
2. **Subsystem not disabled.**
3. **System-wide stagger** — `gameTime − TorpedoSystem+0xF0 > 0.5s`. **This is new**: no tube on the ship may fire within 0.5 s of *any other* tube. It is why a full spread walks out rather than arriving as one clump.
4. **Per-tube cooldown** — `gameTime − LastFireTime (+0xA4) ≥ property+0x84`.
5. **Power check.**

> [!NOTE]
> **Gate 4 confirms the prior revision's hypothesis exactly.** It reasoned that an `ImmediateDelay` (property `+0x84`) cooldown gate *must* exist, because `LastFireTime` is written by `Fire`, is seeded to `-1000.0f` (precisely the sentinel that makes a first shot always pass such a test), and `+0x84` had no other consumer in the corpus. All three inferences were right. The hypothesis is now evidence.
>
> The flip side: **`ReloadDelay` (property `+0x88`) now has no known consumer at all.** See OQ2.

The prior revision's struck gate 5 ("ammo available: `ammo_remaining > total_consumed`") stays struck — it does not exist. Ammo availability is enforced at **reload** time, not fire time.

### 2.6 Cooldown ticking — the question was malformed

**Prior OQ2 is void, not answered. There is no reload cooldown ticker, and there was never meant to be one.**

Both candidate ranges (`0x0057B8E0`–`0x0057C1E0` and `0x0057C5F0`–`0x0057C740`) were swept in Ghidra on 2026-07-14. Nothing advances the timers, because **nothing needs to**: reload gating is **timestamp-based, not countdown-based**. `CanFire` compares `gameTime` against the tube's `LastFireTime` (§2.5, gate 4). A timestamp needs no per-frame maintenance.

The per-slot timer array at `TorpedoTube+0xAC` — which the prior revision hunted a ticker *for* — is **vestigial**. Verified at the assembly level in **both** `Fire` and `FireDumb`: the loop scans for the first element `≤ 0.0f` and then writes `0.0f` to it. It writes zero to a slot that is already zero-or-less. **It is a no-op.**

```asm
fld   dword ptr [ecx + ebx*4]   ; tube->0xAC[i]
fcomp dword ptr [0x888b54]      ; DAT_00888B54 == 0.0f  (read from PE bytes)
test  ah, 0x41
jne   found
...
found:
mov   dword ptr [edx + ebx*4], 0   ; writes 0.0 to an element already <= 0.0
```

The only writer of the `-1.0f` "loaded" sentinel is `ReloadTorpedo`, and `ReloadTorpedo` has **no per-frame caller** (its only xrefs are `SetAmmoType` and its SWIG wrapper). So the max-scan the prior revision found so suggestive is scanning an array that the fire path never meaningfully populates.

*(Speculation, labelled as such: this reads as the residue of an abandoned per-slot countdown design that was replaced by the timestamp scheme before ship.)*

> [!IMPORTANT]
> **OpenBC should not implement the timer array.** Implement the timestamp gate. The array is still **state-serialized across the network** (`0x0057DF40` / `0x0057DFD0`), so a wire-compatible implementation must still *send* it — but it can send zeroes.

The prior revision's confident argument that "a ticker **must** exist, because otherwise the max-scan would be dead code" was sound reasoning from a false premise. The max-scan **is** dead code. This is a good cautionary case: *the code being pointless is always a live hypothesis.*

### 2.7 Ammo type switching and the implicit lockout

`TorpedoSystem::SetAmmoType` (`0x0057B230`) takes a type and a flag. **The flag's polarity: `0` is the reload path.** So the multiplayer path passes non-zero and leaves tubes **empty**.

For every tube: unload all loaded rounds; clear all cooldown timers; **and only if the flag is 0**, reload the tube to `MaxReady`.

Then — and this is missing from the prior revision — **the entire event block is gated on this system belonging to the local player's ship.** A dedicated server posts **none** of these events:

- Event `0x00800067` (ET_AMMO_TYPE_CHANGED), both slots bound to the system.
- Event `0x00800068` (ET_AMMO_SWITCH_STARTED) when the flag is **exactly 1**, with its second slot bound to the **player ship**.
- On the flag-is-0 (instant swap) path, a UI/audio hook the prior revision omitted entirely.

Finally, if the type actually changed **and** a live MP game is running **and** both the owner ship and player ship exist, a TGCharEvent `0x008000FE` (ET_TORP_TYPE_CHANGE) is sent — with a **host/client ownership branch**: a **client** announces the change only for **its own ship**; a **host** announces for its own ship and for ships it authoritatively owns, but stays silent for client-owned ships. The current type is written last, after the comparison.

#### The "lockout" is implicit — confirmed

There is no explicit lockout timer. In multiplayer, `SetAmmoType` unloads every tube, clears every timer, and does **not** reload — so all tubes restart their reload cycle from empty. The lockout is a *side effect*.

Refining the prior revision's duration claim: since all tubes clear simultaneously and each reloads on its own `ReloadDelay`, the **first** torpedo becomes available after the **shortest** `ReloadDelay` in the system, and the system is fully rearmed after the **longest**. The prior text gave only the latter.

### 2.8 TorpedoFire wire format (opcode 0x19)

**Serializer: `0x0057CB10`.**

```
[u8   0x19]                opcode
[i32  weaponObjID]         the tube's object id
[u8   torpedoModelIdx]     from the projectile
[u8   flags]               bit0 = caller flag
                           bit1 = tube.IsSkewFire
                           bit2 = noTarget  (no target resolved, OR forced by FireDumb)
[cv3  direction]           normalized; zeroed if length ≤ 1e-06
  if !noTarget:
[i32  targetID]
[cv4  aimOffset]           the Weapon base's aim offset (+0x90..+0x98),
                           scaled by the target's bounding-sphere radius
```

The prior revision's field table was right; it just never said where the vec4 comes from — it is the `Weapon` base's **target aim offset**.

> [!IMPORTANT]
> **"Clarification 2" is retracted. This is a client-vs-host split, not MP-vs-SP.**
>
> The outer guard is simply *a `TGWinsockNetwork` exists* (`0x0097FA78` non-NULL) — not a mode flag. Then it branches on **`IsHost` (`0x0097FA8A`)**:
> - **Client** → unicast to the **host connection** (`network+0x20`). The prior revision read this as `this+0x20` and called it "the SP path — sends to self/local". Wrong on all three counts.
> - **Host** → relay to the named group.
>
> So **clients send their own torpedo fire**, and the shooter receives its own echo. The prior Section 2.3's `if (g_IsHost)` gate cited `0x0097FA89`, which is **`GameLive`** under the 2026-05-28 flag cascade, not `IsHost`.

**Deserializer: `0x0069F930`.** Relay is **host-only** and excludes the original sender — the mechanism is a *remove-sender → send-to-group → re-add-sender* dance on the "Forward" group. Reads proceed in serializer order. If the target ID doesn't resolve locally, `noTarget` is **forcibly set** (graceful degradation). The bounding radius defaults to `1.0f` and is clamped up to `0.01f` if non-positive; the CompressedVector4 is read scaled by it. Dispatch goes to `0x0057D110` **with the TorpedoTube as `this`** — the prior revision called it a "TorpedoSystem-level fire handler"; it is a **TorpedoTube** method.

**Replay: `0x0057D110`.** Rebuilds the launch transform from the tube's `Right` vector, applies a `0.033 × Right` **skew** offset, and spawns the projectile using the type id from the system's per-type descriptor.

> [!NOTE]
> **Open question on the skew bit.** The local fire path decides whether to skew from the tube's `IsSkewFire` field (`+0xA8`), while the network replay path decides from **wire bit0** — but bit0 carries the *caller's* flag, and it is **bit1** that carries `IsSkewFire`. These do not obviously line up, and Ghidra's argument recovery in this area is demonstrably unreliable. **Do not assert bit0's producer semantics confidently.**

### 2.9 BeamFire wire format (opcode 0x1A)

**Serializer: `0x00575480`** — a genuine gap in the prior revision, which never identified the 0x1A sender at all.

```
[u8   0x1A]                opcode
[i32  weaponObjID]
[u8   beamTypeIdx]
[cv3  direction]
[u8   flags]               bit0 = caller flag
                           bit1 = HAS TARGET
  if hasTarget:
[i32  targetID]
```

> [!IMPORTANT]
> **The flag polarity is inverted relative to TorpedoFire.** BeamFire uses **bit1 = hasTarget**; TorpedoFire uses **bit2 = noTarget**. An implementation that shares a flag-decoding helper between the two will be subtly wrong.

Send authority is **identical in shape to TorpedoFire**: gated on a network object existing, then branching on `IsHost` — client unicasts to the host, host relays to the group. **Clients send their own beam fire.**

**Deserializer: `0x0069FBB0`.** Two corrections to the prior revision's read list:

- The second field is the **beam type/model index**, not "byte flags".
- The vector is a **direction**, not a "hit position" — the replay path scales it by a speed scalar and adds it to a world position.

Relay is gated on `IsHost` **and** sender ≠ self, using the same remove/send/re-add mechanism.

> [!CAUTION]
> Ghidra's argument mapping into the beam replay function (`0x005762B0`) is **unreliable** — the callee reads a return address, meaning the stack frame was misrecovered. Treat the argument order as **unverified**; the first parameter is almost certainly the target ID.

---

## Part 3: The WeaponSystem tick

### 3.1 Groups and firing chains

The prior revision used the words "group" and "firing chain" without ever defining them. They are the core of BC's weapon scheduling:

- A **group** is a single bit in `WeaponProperty::Groups` — a `uint` bitmask at `property+0x50`. Group ids are **1-based**, so there are at most 32. `Weapon::IsMemberOfGroup` (`0x00583240`) tests membership.
- A **firing chain** is a node in a linked list hanging off `WeaponSystem+0xDC` (count at `+0xD8`). **Its first dword is itself a group bitmask.** `GetFirstGroup` returns the lowest set bit + 1; `GetNextGroup` scans upward.

So a chain is an **ordered sequence of groups to try**, and each group is a **subset of the ship's weapons**. Firing sweeps groups within the active chain until one yields a shot. Chains are **authored as strings in the hardpoint file** (`WeaponSystemProperty::GetFiringChainString`).

### 3.2 UpdateWeapons (`0x00584930`)

Per frame:

1. Clear the caller's `didFire` output. **Bail if the owner ship is dead** (byte at `ownerShip+0x210`).
2. Prune dead entries from the target list (`0x00584CC0`), which resolves each entry and unlinks anything dead or unresolvable, decrementing the count at `+0xC0`.
3. **Resolve the working group — and note that `LastGroupFired` (`+0xBC`) is an *input*, not just an output.** If it is −1, take the chain's first group (or group 0, "all weapons", with no chain). Otherwise, **keep firing the group we last fired** if it is still a member of the chain's bitmask; if it isn't, fall back to the chain's first group. **The prior revision omitted this resume behaviour entirely.**
4. Build the candidate list: walk the weapon array **round-robin starting just past `LastWeaponIdx` (`+0xB4`)**, keeping weapons whose `Groups` bitmask contains the working group (or all weapons when the group is 0).
5. **Publish the working group via the virtual `SetGroupFireMode` (`WeaponSystem` vtable+0x94, writes `+0xB0`).** Also absent from the prior revision.
6. For each candidate, call `TryFireWeapon`. On success, record `LastWeaponIdx` / `LastGroupFired`, and **stop if in single-fire mode**. On failure, **clear that weapon's target id** and — **only if the system has zero targets and the weapon is a dumbfire weapon** — call `FireDumb` (vtable+0x80).
7. If the whole group produced nothing and a chain exists, advance to the next group in the chain (wrapping) and retry. If we arrive back at the starting group having fired nothing, reset `LastGroupFired` to −1 and give up for this tick.

Three further corrections:

- **`TryFireWeapon` returns a plain bool, not a tri-state.** The prior revision's `FIRED / CANNOT_FIRE / DELAY` enum is fiction. Consequently the failure branch (clear target, maybe `FireDumb`) runs on **any** non-fire — *including a pure timer-delay tick*, not only on a `CanFire` rejection.
- The prior revision's "`w->timer = 0; // Reset its delay timer`" is a **misread of the field**: the write is to `+0x8C`, the **TargetID**. It is `ClearTarget()`, not a timer reset.
- In single-fire mode the loop examines the last-fired weapon **twice** (first and last), because the upper bound is computed from `LastWeaponIdx + 1 + numWeapons` while the start index is `LastWeaponIdx`. Benign, but real.

The return value is the **last weapon examined**, not the last weapon fired — callers must key off the `didFire` output.

### 3.3 TryFireWeapon (`0x00584E40`)

1. If the system's **`ForceUpdate`** flag (`WeaponSystem+0xAC`) is clear, accumulate `dt` into the weapon's fire timer (`+0x9C`); otherwise force the timer to `0.33`. *(The prior revision called this flag "aim_assisted" and put it on the weapon. It is on the **system**, and it means "bypass the random inter-shot delay this tick".)*
2. If the weapon is not already firing and the timer is still below **0.33**, return false.
3. Re-seed the timer. **The test here reads the *pre-existing* timer, not a fresh random draw** — the prior revision had this backwards. Net effect: a **continuously-firing weapon gets its timer zeroed**; everything else draws a fresh random delay.
4. Call **`CanFire()`** (vtable+0x84). If false, call **`StopFiring()`** (vtable+0x78) and return false.
5. Call **`Fire(dt, 1)`** (vtable+0x7C). If it fires, return true.
6. Otherwise **clear the weapon's target id** and walk the system's target list (`+0xC4`). For each entry that resolves to a live Ship, re-point the weapon at it (writing target id + aim offset into `+0x8C..+0x98`) and **retry `Fire` (vtable+0x7C)**. Return true on the first success.

> [!IMPORTANT]
> **Step 6 calls `+0x7C`, not `+0x80`.** The prior revision's claim that this function "is the authority on vtable slot semantics: +0x7C primary, +0x80 supplementary" is **self-refuting** — the function never touches `+0x80`. The real authority is the SWIG table: `+0x7C` = `Fire` (guided), `+0x80` = `FireDumb` (unguided).

> [!NOTE]
> The random-draw helper could not be resolved (Ghidra failed to name it; it lands in the CRT import stubs). "A random float" is plausible from context but **unverified**.

### 3.4 Supporting functions

| Address | Real name | Prior name |
|---------|-----------|------------|
| 0x00584CC0 | `WeaponSystem::CleanupTargets` | ✅ same |
| 0x00584060 | `WeaponSystem::IsSingleFire` (reads `WeaponSystemProperty+0x50`) | ✅ same |
| 0x00584070 | `WeaponSystem::ShouldBeAimed` (property `+0x51`) | (absent) |
| **0x00583270** | **`Weapon::IsDumbFire()`** (property `+0x48`) | ❌ "GetCanFireFlag" |
| 0x00583240 | `Weapon::IsMemberOfGroup(g)` | (absent) |
| 0x0056C570 | `WeaponSystem::GetWeapon(i)` | (absent) |
| 0x00584600 | `WeaponSystem::Fire` — the *only* function dispatching all of +0x78/+0x7C/+0x80/+0x84 | (absent) |

Getting `IsDumbFire`'s name right is what makes the `UpdateWeapons` fallback legible for the first time: *"no targets, and this is a dumbfire weapon → fire it unguided."*

### 3.5 Shared event forwarding (`0x0069FDA0`)

Weapon **control** commands (start/stop firing, phaser level, torpedo type) are not bespoke messages — they are events relayed through one shared handler.

**Which opcodes actually route here:** `0x07, 0x08, 0x09, 0x0A, 0x0B, 0x0C, 0x0E, 0x0F, 0x10, 0x11, 0x12, 0x1B`. The prior revision wrote "0x07–0x12", which silently **includes `0x0D`** (it actually routes to the PythonEvent2 handler) and silently **omits `0x1B`** (TorpTypeChange).

Behaviour:

1. Rebuild the message from the wire via the polymorphic streamed-object factory.
2. **If host** (`IsHost`) — *not* "if multiplayer", as the prior revision said — **relay a clone** to the group. The group is resolved **by name**: the literal string `"Forward"`.
3. The relay **excludes the original sender** by removing them from the group, broadcasting, then re-adding them. This is the actual mechanism behind "forward to all *other* players".
4. **Dispatch locally only if the sender isn't us** — a host does not re-dispatch its own message.

---

## Part 4: Constants

> [!WARNING]
> **The prior revision's constants table was fabricated and has been replaced.** Every float `DAT_` symbol it listed — `DAT_00890550`, `DAT_00893170/74/78`, `DAT_0089317C/80/84`, `DAT_00893830`, `DAT_008936C0`, `DAT_00888B54`, `DAT_00888B58`, `DAT_00888860`, `DAT_0088B9C0`, `DAT_0088BEAC`, `DAT_0088BF24` — has **zero occurrences in the corpus**. Ghidra folds `.rdata` float loads into literals, so the **values** are recoverable from their call sites but the **addresses are not attested by anything in this repo**. The prior frontmatter's repeated "Byte-confirmed" notes are not reproducible.

| Value | Lives in | Role |
|-------|----------|------|
| 1.25 | `PhaserBank::UpdateCharge` (0x00572B80) | Recharge **boost** for weapons not on the local player's ship |
| 0.25 / 0.5 / 0.5 | `0x00572A50` | Phaser damage scale by PowerLevel (LOW/MED/HIGH; **MED == HIGH**) |
| 0.35 / 1.0 / 1.0 | `0x00572B00` | Phaser discharge rate by PowerLevel (**MED == HIGH**) |
| 0.2 / 0.5 / 1.0 | `0x00575270` | **`PulseWeapon::GetDamageScale`** by the bank's `PowerSetting` (`+0xAC`) — a genuine 3-way split. **Not a phaser beam scale** — see below. |
| 0.5 / 1.0 / 1.0 | `PhaserBank::SetPowerSetting` (0x00570F60) | Scales `property+0x54` into `PhaserBank+0xD4`. Both operands unidentified. **Another MED == HIGH.** |
| 0.35 | `0x00572800` → `0x004E6E90` | **Phaser beam ramp-up ("buildup") duration, seconds** — hardcoded (`0x3EB33333`) |
| 0.25 | `0x004E78B0` | Beam **extension** duration in state 2, seconds |
| 700.0 | `0x008E53DC` | `g_MaxPhaserRange` — the initial beam trace length (mutable, see below) |
| 0.5 | `0x00572440` | Phaser damage tick interval, seconds (`+0x118` accumulator vs `0x008E53E0`) |
| 0.5 | `TorpedoTube::CanFire` (0x0057D780) | **System-wide inter-tube fire stagger**, seconds |
| 60.0 | `Torpedo` ctor | Default torpedo lifetime, seconds |
| 0.3 / 0.7 / 3.3333 | `0x004F5600` (`0x0088CB58` / `0x0088CB5C` / `0x0088DD70`) | Torpedo flare-star alpha envelope: fade-in end, hold end, and the `1/0.3` slope. **Byte-verified in `.rdata`.** |
| 100.0 | `Torpedo::Update` (`0x0088CE78`) | Multiplier on the torpedo light's radius for ship attach/detach |
| 0.4 | `0x0088C5AC` | Torpedo flare quad half-size |
| 0.6 | `0x00571F40` | Phaser fire **sound gain** when the firing ship is *not* the local player's (`0.5` for pulse and tractor) |
| 0.33 | `TryFireWeapon` (0x00584E40) | Inter-shot fire-delay threshold |
| 0.033 | `0x0057D110` (**replay path**) | Torpedo skew-fire offset scale — applied as `direction + 0.033 × right`. The prior "Used In" column pointed at the serializer; it is used in the **receive** path. |
| 1e-06 | `0x0057CB10` | Velocity-normalize epsilon |
| 0.01f | `0x0069F930` | Fallback bounding radius when the target's radius is non-positive |

> [!IMPORTANT]
> **`0x00575270` was misattributed.** The 2026-07-13 revision listed it as "beam scale by PowerSetting". It is **`PulseWeapon::GetDamageScale`** — proven by `swig_PulseWeapon_GetDamageScale` (`0x00619400`), and its only other xrefs are `0x00576080` / `0x005762B0`, both pulse-weapon code. It multiplies the **pulse projectile's damage field** (`projectile+0x144`). It is **not on the phaser path at all**, and it scales *damage*, not any visual. Two independent 2026-07-14 passes found this separately.
>
> **`0x0088BF24` is real after all.** The 2026-07-13 revision listed it among the "fabricated" `DAT_` symbols with zero corpus hits. It exists — it is the local-player **sound-gain** constant in `PhaserBank::Fire`. It has zero hits in `reference/decompiled` because that function is not in the promoted corpus. *Absence from the corpus is not absence from the binary* — a useful correction to the 2026-07-13 method note.

Three rows of the old table were not merely unattested but **unsupported**:

- **`0x0088B9C0` "max charge ratio cap = 1.0"** — no such cap exists. Charge is clamped to `MaxCharge` (property `+0x68`), and `GetChargePercentage` applies no cap at all.
- **`0x0088BEAC` / `0x0088BF24` "torpedo scalers in TorpedoTube::SetupTorpedo"** — the cited function is misidentified (it posts an event; see §2.4) and **contains no float loads whatsoever**.

Two globals in that table **are** real, and neither is a constant:

| Address | What it actually is |
|---------|---------------------|
| **0x008E53DC** | **`PhaserBank::g_MaxPhaserRange`** — a **mutable static, settable from Python** (`swig_PhaserBank_SetMaxPhaserRange` @ 0x00618F60). Used as range². **Mods can change phaser range at runtime.** The prior revision listed it as a constant "RANGE_SCALE". |
| **0x008E5528** | A **group-NAME string (`char[]`)**, not an integer group id — the send helper takes a *name* and string-compares against the group array. And it is a **different string from `"Forward"`** (0x008D94A0): the group-registration function registers **two** groups, and the weapon **serializers** send to this one while the receive-side **relay** sends to `"Forward"`. Its content is unreadable without the binary. |

---

## Part 5: Rendering, visuals, and audio

> Added 2026-07-14. Recovered from live Ghidra plus **pefile + capstone raw disassembly** — several of the load-bearing functions here (`PhaserBank::CanFire`, `PhaserBank::Fire`, `TorpedoTube::Fire`, `TorpedoTube::CanFire`, `Torpedo::Update`) have **no Ghidra function at all**, because they are reachable only through vtable *data* pointers and auto-analysis skips those. Anything reached only from a vtable should be assumed missing from the decompile until proven otherwise.

### 5.0 The one fact that reorganizes everything

**Beams are C++. Projectiles are Python.**

| Weapon | Visual built by | Entry point |
|--------|-----------------|-------------|
| Phaser | **C++**, procedurally | `PhaserBank::StartFiring` → `0x004E6AB0` |
| Tractor beam | **C++**, procedurally | `TractorBeamProjector::Fire` (`0x0057F580`) |
| Torpedo | **Python**, per shot | `Torpedo::Create` (`0x00578180`) → `TG_CallPythonFunction(module, "Create", …)` |
| Pulse weapon | **Python**, per shot | `PulseWeapon::Fire` (`0x00576080`) → the same factory |

`Torpedo::Create` takes a **`char*` module name** — it `strlen`s and `strdup`s it immediately. So the `TorpedoSystem` per-type descriptor field this doc has been calling a *"projectile type id"* (`desc+4`) is **not numeric at all: it is a Python module name string** like `Tactical.Projectiles.PhotonTorpedo`. The wire's `u8 torpedoModelIdx` selects the *slot*; the slot holds the *string*. Corroborated from the other side: [`reference/scripts/Tactical/Projectiles/PhotonTorpedo.py`](../../reference/scripts/Tactical/Projectiles/PhotonTorpedo.py) defines exactly the `Create(pTorp)` entry point the C++ calls.

**There is no torpedo NIF model, no model cache, and no prototype clone.**

### 5.1 The phaser beam object graph

`PhaserBank+0xF8` holds a **`PhaserGraphic`** — a 0xF8-byte `NiNode` subclass (ctor `0x004E6AB0`, vtable `0x0088D5A4`, own NiRTTI at `0x00986368` registered by `0x004E4050`; the name string is byte-verified at `0x008E0FE0`). It is allocated lazily on the first shot in `PhaserBank::StartFiring` (`0x00572800`) and owns **five** children:

| Child | Size | Role | Class |
|-------|------|------|-------|
| 0 | 0x138 | **Beam tube mesh** (ctor `0x004E40A0`) | unnamed subclass reporting as **`NiTriShape`** |
| 1 | 0x154 | **Emitter light** | **`NiPointLight`** |
| 2 | 0x154 | **Impact light** | **`NiPointLight`** |
| 3 | 0x144 | **Emitter glow sprite** (ctor `0x004E60C0`) | unnamed subclass reporting as **`NiBillboardNode`** |
| 4 | 0x144 | **Impact glow sprite** | same |

Child roles are settled by the accessors (`0x004E7B00` → `GetAt(0)`, `0x004E7AC0` → 1, `0x004E7AB0` → 2, `0x004E7AE0` → 3, `0x004E7AF0` → 4), all thunking to `NiNode::GetAt` (`0x004321A0`). Note that only `PhaserGraphic` has an NiRTTI of its own — the tube mesh and the sprites are unnamed C++ subclasses that report their *base* class to the engine.

**The lights are real dynamic lights**, not fake glows: `0x004E6E90` calls `ship->vtable[0xD8]` (add light) and `0x004E7540` calls `ship->vtable[0xDC]` (remove light). Better still — in `0x00572440` the **impact light is attached to the *target* ship's light list** when the beam acquires it, and removed when the beam moves off. *That is how a phaser visibly illuminates the hull it is burning.*

**Render state.** Five `NiProperty` objects hang off the beam mesh, all identified via their `GetRTTI` stubs:

| Vtable | Class | Config as built |
|--------|-------|-----------------|
| `0x008896CC` | `NiTextureModeProperty` | |
| `0x00889694` | `NiVertexColorProperty` | |
| `0x00888A40` | `NiZBufferProperty` | **z-test ON, z-write OFF** |
| `0x00888A08` | `NiAlphaProperty` | blend enable; **src = `SRCALPHA`, dst = `ONE`** |
| `0x00888998` | `NiFogProperty` | |

The blend mode is **additive, scaled by vertex alpha** — which makes **per-vertex alpha the master visibility knob** for both the tube and the glow sprites. Hold onto that; it is what settles §5.4. The constructor also tags the mesh and sprites with a **`GlowPass : NiExtraData`** marker (`0x0088B730`) — a bloom render-pass flag.

**Scene-graph parent changes mid-fire.** At creation the beam node is attached to `ship+0x18` (the firing ship's root `NiNode`). On the **state 1 → 2 transition** it is **re-parented to `Set+0xA4`**, the Set's effects root. The beam leaves ship-local space the moment it starts lasing — so it no longer swings with the firing ship.

### 5.2 The buildup — beam state 1

This is the answer to "what is phaser buildup".

**Duration is a hardcoded `0.35 s`.** `StartFiring` calls `0x004E6E90` with the literal `0x3EB33333` (= 0.35f), which stores `beam+0xF0 = now` and `beam+0xF4 = 0.35`. It is **not** a property field and **not** animation-driven — just a delta against the global clock (`0x009A09D0 + 0x90`).

On entry, `0x004E6E90` **culls the tube mesh** (child 0) and **un-culls the two glow sprites**, then attaches both lights to the firing ship. Each tick, `0x004E7200` runs:

```
t      = clamp((now − beam.startTime) / beam.duration, 0, 1)
spread = (1 − t) × (ArcWidthAngleMax − ArcWidthAngleMin) × 0.5
ptA    = emitterStrip(aim + spread)
ptB    = emitterStrip(aim − spread)
light1.translate = sprite1.translate = ptA
light2.translate = sprite2.translate = ptB
return (t == 1.0)
```

So: **two glowing points appear at opposite ends of the emitter's arc and slide toward each other along the emitter strip, meeting at the aim point after 0.35 s.** Then the beam fires. That convergence *is* the buildup the player sees — there is **no separate pre-fire charge effect** keyed on `CanFire` or on a charge threshold, and the buildup does not begin until `Fire()` has already succeeded.

The emitter strip is parameterized by `PhaserProperty.Width (+0x140)` and `Length (+0x144)`. Each glow sprite (`0x004E60C0`) is **two concentric quads** (outer ±0.75 colored `InnerShellColor`, inner ±0.5 colored `InnerCoreColor`), scaled by `MainRadius (+0x118)`, textured with the **only hardcoded asset in the entire pipeline**: `Data/Textures/Tactical/PhaserLights.tga` (string at `0x008E0FF0`).

### 5.3 Lasing and sustain — states 2 and 3

**The trace** (`0x00572440`) sets the beam origin/direction and an initial length of `g_MaxPhaserRange` (`0x008E53DC` = **700.0**, and *mutable from Python*). It then runs a broadphase query (`0x005A7CF0`), filters to ship-class objects (`IsA(0x8007)`), skips the owner, calls each candidate's per-object ray/hull intersect (`obj->vtable[0x140]`), and keeps the **nearest** hit. On a hit it records the target id, hit position and hit normal, and sets **the beam length to the hit distance**. It fires event `0x00800082` on acquiring a target and `0x00800084` on losing one. Damage is applied when the `+0x118` accumulator exceeds **0.5 s**.

**The visual** (`0x004E78B0`, every tick in states 1→2, 2 and 3):

```
beam.translate = emitterPoint
t = clamp((now − beam.startTime) / beam.duration, 0, 1)   // duration re-armed to 0.25s in state 2
tubeMesh.SetAppCulled(false)
tubeMesh.SetDirLen(dir, t × traceLength, fullyExtended = (t == 1))
if (t == 1):
    impactLight.translate  = dir × traceLength
    impactSprite.translate = dir × traceLength
```

**The rendered beam grows.** Over the 0.25 s of state 2 its drawn length ramps from 0 to the full trace length — the "lance shooting out" look — and state 3 holds it there. So the visible sequence is: *0.35 s of two converging emitter sparks → 0.25 s of the beam extending → sustained beam.*

#### The tube geometry (`0x004E5040`, the tessellator)

**Two concentric tapered half-tubes** — an outer *shell* and an inner *core* — each 6 rings × `NumSides`, for `12 × NumSides` vertices and `20 × (NumSides − 1)` triangles. The tube axis is **+Y**, and the cross-section sweeps `θ = 0…π` only: it is a genuine **half**-cylinder. (The reason is in the next subsection — the mesh *rolls to face the camera*, so the far half would never be seen.)

**Ring axial positions.** The taper length, then the 6 rings:

```
t = clamp(0.5 × L × TaperRatio, TaperMinLength, TaperMaxLength)
if (free-flying  && 2t > L)  t = 0.35 × L
if (hitting      &&  t > L)  t = 0.80 × L

free-flying:  s = [0, t/2, t, L−t, L−t/2, L]    // tapered at BOTH ends
hitting:      s = [0, t/2, t, L,   L,     L]    // far end collapses → BLUNT tip at the impact point
```

**Ring radii.** `TaperRadius` is the **tip** radius and `MainRadius` the **body** radius:

```
R[0] = R[5] = TaperRadius
R[2] = MainRadius × distScale(distance from camera to ring 2)
R[3] = MainRadius × distScale(distance from camera to ring 3)
R[1] = TaperRadius + 0.75 × (R[2] − TaperRadius)      // k = 0.25
R[4] = TaperRadius + 0.75 × (R[3] − TaperRadius)
```

The `0.75` is what makes the taper **convex** — an ogive tip, not a linear cone.

**`CoreScale` scales the inner tube**, exactly as suspected: the core is emitted in the same loop at the same ring positions, with only its X and Z multiplied by `CoreScale`.

#### The camera-driven width scale — and a half-refuted hypothesis

The tessellator takes the **`NiCamera`** as an argument and computes the Euclidean distance from the camera to each of the two full-width rings. That distance drives:

```
d <  10.0   →  scale = max(d × 0.10, 0.5)     // NEAR: make the beam THINNER, floor 0.5×
d ≤ 100.0   →  scale = 1.0                     // normal
d >  100.0  →  scale = min(d × 0.01, 4.0)      // FAR: make it WIDER, cap 4×
```

> [!IMPORTANT]
> **The earlier "distance-based minimum-width clamp at 10.0" reading was half wrong.** The *far* branch is indeed anti-sub-pixel widening — up to **4×** past 400 units, so a distant beam stays visible. But `10.0` is the **near** threshold, and the near branch does the **opposite**: it makes the beam **thinner**, down to a `0.5×` floor, so a beam firing past your bridge camera doesn't blow up into a wall. There is no minimum-width clamp at 10.0. Also, **`0x004695F0` is not a distance helper at all** — it is `NiPoint3::operator-`.

The camera also drives a **roll quaternion** written to the mesh's *world* rotation, keeping the open face of the half-tube pointed at the viewer — **that is why only half a cylinder is ever built.** A frustum test against the beam's bounding sphere can skip the roll, but not the vertex rebuild.

#### Texture coordinates and vertex alpha

```
U = axial_s × LengthTextureTilePerUnit + scrollOffset          // ALONG the beam
V = (j / (N−1)) × PerimeterTile + (rollAngle / π) × PerimeterTile   // AROUND the perimeter
alpha[i] = ( lerp(0.7, 1.0, |viewDot|) × sin θ_j )²
```

`TextureSpeed` advances `scrollOffset` (`0x004E6030`), so the texture streams **along the beam's length** — and the `rollAngle` term in `V` keeps it pinned in world space as the half-tube rolls. The alpha term is a **soft silhouette falloff**: it goes to zero at the two edges of the half-tube (`θ = 0, π`) and peaks facing the camera, which is what stops the beam from reading as a hard-edged cylinder. Only alpha is recomputed per frame; RGB is baked once as a gradient across the sides.

**Every visual parameter comes from `PhaserProperty` — i.e. from the ship's hardpoint script. Nothing is hardcoded per species.** This table is the practical payload of the whole pass; the 2026-07-13 doc knew none of it. Offsets from the SWIG getters (`0x0063CF50`–`0x0063ECA0`), cross-checked against `class PhaserProperty(EnergyWeaponProperty)` in `reference/scripts/App.py`:

| Offset | Name | Type |
|--------|------|------|
| +0x94 / +0x98 | `ArcWidthAngleMin` / `Max` | float |
| +0x9C / +0xA0 | `ArcHeightAngleMin` / `Max` | float |
| +0xC8 / +0xCC | `PhaserTextureStart` / `PhaserTextureEnd` | float |
| +0xD0 | `PhaserWidth` | float |
| **+0xD4** | **`OuterShellColor`** | NiColorA |
| **+0xE4** | **`InnerShellColor`** | NiColorA |
| **+0xF4** | **`OuterCoreColor`** | NiColorA |
| **+0x104** | **`InnerCoreColor`** | NiColorA |
| +0x114 | `NumSides` | int |
| +0x118 | `MainRadius` | float |
| +0x11C | `TaperRadius` | float |
| +0x120 | `CoreScale` | float |
| +0x124 | `TaperRatio` | float |
| +0x128 / +0x12C | `TaperMinLength` / `TaperMaxLength` | float |
| +0x130 | `LengthTextureTilePerUnit` | float |
| +0x134 | `PerimeterTile` | float |
| +0x138 | `TextureSpeed` | float |
| **+0x13C** | **`TextureName`** | char* |
| +0x140 / +0x144 | `Width` / `Length` (emitter strip) | float |

### 5.4 Teardown — no fade

`PhaserBank::StopFiring` (`0x00571200`, vtable+0x78): if not firing, return. Otherwise clear `IsFiring`, **detach the beam node from its parent** (`NiNode::DetachChild`, `vtable[0xA0]`) and release it, then stop the two held sounds.

**The beam is detached from the scene graph, not hidden and not faded.** There is no alpha ramp, no `NiTimeController`, no death timer anywhere in the pipeline — the beam simply vanishes on the frame `StopFiring` runs. And since `Fire()` calls `StopFiring()` on *every* failure path (§1.6), that is what happens the instant charge hits zero, the target is lost, or aim leaves the arc.

### 5.5 Torpedo visuals

`CreateTorpedoModel` (`0x00578730` → builder `0x004F4630`) builds a **0xE8-byte billboard root** procedurally:

| | Present? | How |
|---|---|---|
| Mesh | **No** | no NIF, no `NiTriShape` from file |
| Glow sprite | **Yes** | 4-vertex quad (±0.5), additive `NiAlphaProperty` (src = SRCALPHA, dst = ONE), two emissive material passes at alpha 0.8 / 0.4 |
| Particle trail | **No** | but there *is* a **procedurally generated "flare star"** — `flareCount` quads (**8** for photon, **12** for quantum) at `rand()`-driven rotations, double-sided |
| Light | **Yes** | a directional-light-family node colored by the glow color |

No `NiParticles`, no `NiParticleSystem`, no `NiTextureEffect` on this path. `CreateDisruptorModel` (`0x005786A0` → `0x004DD250`) is the parallel variant.

> [!NOTE]
> The NI class *names* Ghidra reports inside `0x004F4630` come from the merged-symbol pass and look unreliable (it names a billboard root's constructor `NiBezierMesh_ctor`, which is implausible). **Trust the structure; do not trust those names.**

**Per-frame animation.** `Torpedo::Update` = `0x00578A30` (vtable slot 21). Motion is **constant-speed, steering-only** — `Torpedo::Guide` (`0x00578CB0`) rotates the velocity vector and renormalizes it to its *pre-existing* magnitude, so speed is fixed at launch and there is no acceleration. Turn authority **decays linearly to zero**:

```
maxTurnThisFrame = (guidanceRemaining / guidanceInitial) × MaxAngularAccel × dt
```

Full authority at spawn, none at guidance expiry — after which **the torpedo goes ballistic and coasts**. `Guide` caches the target's last-known position and steers to *that* when the target **cloaks**. Lifetime (`+0x138`, default `60.0`) counts down; at ≤ 0 the torpedo sets its dead flag and **simply disappears — no expiry explosion, no event.** Only the *disruptor* variant does per-frame visual work (`0x00578800`, aligning the bolt to velocity).

#### The torpedo animation controller — it spins, pulses, and twinkles

`0x004F5520` allocates a **0x64-byte custom `NiTimeController` subclass** (vtable `0x0088DD20`) and hands it the billboard root as its target via `NiTimeController::SetTarget` (`0x007DA2C0`). It is therefore **ticked by the engine's controller list — not from `Torpedo::Update`**. Its `Update(float t)` is vtable slot 14 (`+0x38`) = **`0x004F5780`**.

The base family is settled decisively: slot 16 is textbook `SetTarget` (it writes `m_pkTarget` at `+0x28` and splices `this` into the target's controller list via `m_spNext` at `+0x2C`), and the constructor seeds `+0x20 = -FLT_MAX` — the classic `m_fLastTime` "never updated" sentinel. (The base class *name* is not settled; see `unverified`.)

It drives **three** animations at once:

**1 — Spin.** A constant Y-axis rotation of the billboard root:

```
angle += dt × spinRate
if (angle > 2π)  angle -= 2π
if (angle > 4π)  angle = rand01() × 2π      // overshoot guard: re-randomize
root.m_kLocal.rotation = MakeYRotation(angle)   // 0x00813540
```

**2 — Scale pulse.** A half-sine "breathe" on the glow quad:

```
phase += dt × pulseRate
while (phase > π)  phase -= π                // π, NOT 2π
glowQuad.m_kLocal.scale = |lo + sin(phase) × (hi − lo)|
```

Wrapping at **π** rather than 2π is the whole trick: `sin` stays non-negative, so the scale sweeps `lo → hi → lo` and never inverts. The `fabs` is a winding-order guard. Note that only the **first** of the glow quads is pulsed — the second is a clone whose scale is set once at build time.

**3 — Flare-star alpha.** `0x004F5600` walks the flare mesh's `NiColorA` vertex-color array (stride 16, alpha at `+0xC`) and gives each flare quad an independent **trapezoid envelope** over a period `P`:

| `u = (t − start[i]) / P` | Alpha |
|---|---|
| `u < 0.30` | `u × 3.3333` — fade in |
| `u < 0.70` | `1.0` — hold |
| `u < 1.00` | `1.0 − (u − 0.70) × 3.3333` — fade out |
| `u ≥ 1.00` | 0, and the flare **respawns** with a fresh randomized start time |

All four constants are byte-verified in `.rdata` (`0x0088CB58` = 0.3, `0x0088CB5C` = 0.7, `0x00888860` = 1.0, `0x0088DD70` = 3.3333333 = 1/0.3). On the **first frame** every flare's start time is **de-phased** — `start[i] = t − rand01() × P` — which is why the flare star *twinkles* asynchronously instead of strobing as one block.

> [!IMPORTANT]
> **The disruptor gets no controller at all.** `0x004F5520` has exactly **one xref** in the entire binary, inside the photon/quantum builder. The disruptor bolt is instead animated **imperatively from the game loop**: `Torpedo::Update` does `if (torp+0x130 /*disruptor flag*/) call 0x00578800`, which reads the torpedo's velocity, normalizes it, and re-orients the bolt.
>
> So the two projectile families use **two entirely different animation architectures** — photon/quantum ride an engine `NiTimeController`; the disruptor is rebuilt by hand every frame. An OpenBC implementation that assumes one mechanism will get the other wrong.

#### `torp+0x168` is the torpedo's dynamic light

The earlier speculation that this cached a flare-modulation singleton is **refuted**. `0x004F58D0` is a hand-rolled **dynamic cast**: it takes the model root's first child and walks its RTTI parent chain looking for the NiRTTI of the `0x154`-byte **directional-light** node. `torp+0x168` caches the torpedo's own **light**.

Each frame, `Torpedo::Update` attaches or detaches that light to the **target ship** and the **firing ship** by radius:

```
r = light.radius × 100.0
if (|shipPos − torpPos|² ≤ r²)  ship.AttachEffect(light)    // vtable[0xD8]
else                            ship.DetachEffect()          // vtable[0xDC]
```

**The torpedo lights up the ships it flies past.** That is a genuinely nice touch, and it is a `NiDynamicEffect` attach/detach — the same mechanism the phaser beam uses to illuminate the hull it is burning (§5.1).

**Impact.** `Torpedo::DetectCollision` (`0x00579010`) excludes self-hits by parent id, then runs a **penetrating damage loop capped at 2 iterations**: it passes damage by reference; whatever survives the shield re-tests against the hull. On a kill the visual node is **culled**, not destroyed.

Impact *effects* are chosen in **`ShipClass::HandleWeaponHitEvent` (`0x005AF010`)** — `event+0x2C` is the weapon type (0 = phaser, 1 = torpedo) and `event+0x58` is 0 for a shield hit / nonzero for a hull hit — dispatching to the Python `Effects.TorpedoShieldHit` / `Effects.TorpedoHullHit` / `Effects.PhaserHullHit`. `TorpedoHullHit` builds a **TGSequence**: `CreateWeaponExplosion(radius × 3, 1.25)` plus (at LOD ≥ MEDIUM) a 50% chance of sparks, a 20% chance of smoke, and a random explosion sound.

> [!IMPORTANT]
> **Torpedo impact visuals do *not* go through opcode `0x29`.** `0x29` (VisibleDamage) is the cosmetic hull-breach **geometry deformation** system. The impact flash / sparks / smoke are TGSequence actions spawned **locally on every client** off the hit event. These are two independent cosmetic systems, and neither carries HP. See [damage-system.md](damage-system.md).

### 5.6 Pulse weapons and tractor beams

**A pulse is a projectile, not a beam.** `PulseWeapon::Fire` (`0x00576080`) and `FireAtTarget` (`0x005762B0`) both call the same projectile factory as the torpedo, which calls **Python `Create()`**. Its launch speed is *also* Python (`GetLaunchSpeed()`), its damage is `projectile+0x144 × GetDamageScale()` (`0x00575270`), and its lifetime is a scheduled `TGEvent 0x00800086`.

**The tractor beam is a beam, and it is a sibling of the phaser — not a subclass.** `PhaserGraphic` (`0x008E0FE0`) and `TractorBeamGraphic` (`0x008E1074`) are **parallel classes with no common ancestor and no shared builder** (`0x004E40A0` has exactly one caller). What they share is a *convention*: an identical procedural-tube property schema (`NumSides`, `MainRadius`, `Taper*`, the four colors, `TextureName`, `TextureSpeed`) and an identical `Update(start, dir, len, gameTime)` signature (`0x004E78B0` vs `0x004F8990`).

**There is no shared beam/effect base class in the binary.** An OpenBC implementation is free to factor one out — the original did not.

`TractorBeamProjector::Update` (`0x0057F8C0`) switches on `TractorBeamSystem+0xF4` (Mode) across 6 modes. The mode handlers are **pure physics** — force on the target, leftover energy accumulated back into the system. **The modes are not visually distinguished in C++ at all**: no per-mode color, no per-mode texture index. The beam is a single `TractorBeamGraphic` parameterized only by the static `TractorBeamProperty` colors. This corroborates [repair-tractor-analysis.md](repair-tractor-analysis.md).

### 5.7 Audio

`EnergyWeaponProperty+0x80` (`FireSound`) is a **base name**, from which **three** sounds are derived by string concatenation:

| Function | Sound | Cached at |
|----------|-------|-----------|
| `0x0056FC10` | `FireSound + "Start"` | `weapon+0xC0` |
| `0x0056FCC0` | `FireSound + "Loop"` | `weapon+0xC4` |
| — | the bare `FireSound` | (tractor only) |

Phasers play **Start + Loop** (play handles at `PhaserBank+0xA4` / `+0xA8`; the Loop instance gets its loop flag set). The tractor plays the bare `FireSound`.

**`TorpedoTubeProperty` has no sound field at all** — its entire SWIG surface is `Direction` / `Right` / `ImmediateDelay` / `ReloadDelay` / `MaxReady`. **Torpedo audio comes from the Python projectile module**, consistent with `GetLaunchSound()` living in the `.py`.

**Sound is not gated on locality — locality only selects the *gain*:**

| Site | Local gain | Remote gain |
|------|-----------|-------------|
| `PhaserBank::Fire` (`0x00571F40`) | const at `0x0088BF24` | **0.6** |
| `PulseWeapon::Fire` (`0x00576080`) | same const | **0.5** |
| `TractorBeamProjector::Fire` (`0x0057F580`) | same const | **0.5** |

"Local" means `ship == GetLocalPlayerShip()` (`0x004069B0` = `*(PlayWindow(0x0097E238) + 0x54)`). The actual guards on *whether a sound plays at all* are `ship->Set (+0x20) != NULL` and `set+0x74 != NULL` (the sound scene).

### 5.8 What this means for the headless dedicated server

> [!CAUTION]
> **`GetLocalPlayerShip()` returns NULL on a dedicated server — and that does not skip anything.** It merely selects the *quieter* branch of a gain assignment. **`0x0097FA88` (`HasLocalPlayer`) is not consulted on any weapon path traced in this pass.** Nothing on the weapon-fire path checks "am I headless?" before touching the scene graph.

Every weapon-firing path that touches the renderer or the scene graph, and therefore must be stubbed or made safe in OpenBC / the proxy:

| Path | What it does |
|------|--------------|
| `PhaserBank::StartFiring` (`0x00572800`) | `NiAlloc(0xF8)` and `AttachChild` to `ship+0x18` |
| `0x004E6AB0` | builds the tube mesh, 2 dynamic lights, 2 glow sprites |
| `0x004E6E90` | attaches lights via the owner's `vtable+0xD8` |
| `0x004E78B0` / `0x004F8990` | per-frame beam geometry rebuild (phaser / tractor) |
| `PhaserBank::FireBeam` (`0x00571F40`) | re-parents the beam to `Set+0xA4` on the state 1→2 transition |
| **`0x00578180`** | **calls Python `Create()`, which loads NIF nodes — the highest-risk path, because nothing in C++ gates it** |
| the three sound blocks | saved today only by `ship->Set` / `set+0x74` being NULL, which is fragile |

The projectile factory is the one to watch: **torpedo and pulse visuals are constructed by Python on the server too**, and the C++ side never asks whether a renderer exists.

---

## Part 6: Function reference

### Phaser

| Address | Name | Status |
|---------|------|--------|
| 0x00572B80 | `PhaserBank::UpdateCharge` | verified |
| 0x0056FD70 | `EnergyWeapon::UpdateCharge` (base, no discharge branch) | verified |
| 0x00572B00 | `PhaserBank::GetDischargeRate` | verified |
| 0x00572A50 | `PhaserBank::CalcDamagePerTick` | verified |
| 0x00571F40 | **PhaserBank fire body** (reached via vtable+0x7C) | high confidence |
| 0x00572800 | PhaserBank first-fire setup (beam creation) | verified |
| 0x005722B0 | PhaserBank beam trace + damage application | verified |
| 0x00574200 | `PhaserSystem::SetPowerLevel` — **no range check** | verified |
| 0x0056FDF0 | `EnergyWeapon::GetChargePercentage` | verified |
| 0x0056C350 | **`ShipSubsystem::IsDisabled`** | verified |
| 0x00562210 | **`PoweredSubsystem::Cast`** (was misnamed "GetShipFromParent") | verified |
| 0x0056B960 | Returns `property+0x40` **DisabledPercentage** (was misnamed "current HP") | verified |
| 0x00575480 | **`BeamFire` serializer (opcode 0x1A)** | verified |
| 0x005762B0 | BeamFire replay (receive path) | verified — args unreliable |
| 0x005AC450 | Ship-alive helper | plausible |
| 0x0056F8E0 / F8F0 / F900 / F910 / F930 / F940 | EnergyWeaponProperty accessors | verified |
| **0x00571E60** | **`PhaserBank::CanFire`** — 3 gates (§1.6) | ✅ **recovered 2026-07-14** (raw disasm) |
| **0x00570FE0** | **`PhaserBank::Fire`** (vtable+0x7C entry) | ✅ **recovered 2026-07-14** (raw disasm) |
| **0x00571200** | **`PhaserBank::StopFiring`** — detaches the beam node | ✅ **recovered 2026-07-14** (raw disasm) |
| **0x00570F60** | **`PhaserBank::SetPowerSetting`** — writes `+0xAC`, scales `property+0x54` into `+0xD4` | ✅ **recovered 2026-07-14** (raw disasm) |
| 0x00571EE0 | **`PhaserBank::CanHit(width, height)`** — the arc test | verified |
| 0x005714A0 | `PhaserBank::ComputeBeamEndpoints` | verified |
| **0x0056FA10** | `EnergyWeapon::CanFire` (base stub?) | ⚠️ **still not read** |

### Phaser beam rendering (all new, 2026-07-14)

| Address | Name | Status |
|---------|------|--------|
| 0x00572800 | `PhaserBank::StartFiring` — allocs the beam, attaches to `ship+0x18` | verified |
| 0x004E6AB0 | **Beam-assembly ctor** (0xF8, vtable 0x0088D5A4) — 5 children | verified — **class name unrecovered** |
| 0x004E40A0 | **Beam tube mesh ctor** — two tapered half-tubes | verified |
| 0x004E5040 | Beam tessellator (vtable slot 35) | verified — width curve not fully decoded |
| 0x004E60C0 | Glow sprite ctor — two concentric quads | verified |
| 0x004E6E90 | **`StartRampUp`** — culls the tube, attaches the lights, arms the 0.35 s timer | verified |
| 0x004E7200 | **`UpdateRampUp`** — the converging emitter sparks (**the "buildup"**) | verified |
| 0x004E78B0 | **Beam update** — the beam grows over 0.25 s | verified |
| 0x004E6030 | Beam texture scroll (`+= dt × TextureSpeed`) | verified |
| 0x004E7540 / 0x004E75B0 | Light removal / impact-sprite cull | verified |
| 0x00572440 | Beam **trace** — broadphase, nearest ship hit, sets beam length | verified |
| 0x008E53DC | `g_MaxPhaserRange` = **700.0**, mutable from Python | verified |
| 0x0063CF50–0x0063ECA0 | `PhaserProperty` SWIG getters (the visual field map, §5.3) | verified |

### Torpedo

| Address | Name | Status |
|---------|------|--------|
| 0x0057C4B0 | `TorpedoTube` ctor — inits `LastFireTime` to **-1000.0f** | verified |
| **0x0057C770** | **`TorpedoTube::Fire`** (vtable+0x7C, targeted) | ✅ **recovered 2026-07-14** (raw disasm) |
| 0x0057C9E0 | **`TorpedoTube::FireDumb`** (vtable+0x80, unguided) | verified |
| **0x0057D780** | **`TorpedoTube::CanFire`** (vtable+0x84) — 5 gates (§2.5) | ✅ **recovered 2026-07-14** (raw disasm) |
| 0x0057CD90 | **Shared projectile-spawn routine** — called by both `Fire` and `FireDumb` | verified |
| 0x005852A0 | Firing-solution solve (target lead) | role from call context |
| 0x0057DA90 | Arc / line-of-sight check | role from call context |

### Torpedo projectile and visuals (all new, 2026-07-14)

| Address | Name | Status |
|---------|------|--------|
| **0x00578180** | **`Torpedo::Create`** — takes a **Python module name**, calls `TG_CallPythonFunction(mod, "Create", …)` | verified |
| 0x005783D0 | `Torpedo` ctor — vtable 0x00893458, size 0x170, IsA **0x8009** | verified |
| 0x00578730 → 0x004F4630 | `CreateTorpedoModel` — glow billboard + procedural flare star + light. **No NIF, no particles.** | verified — NI class names unreliable |
| 0x005786A0 → 0x004DD250 | `CreateDisruptorModel` (parallel variant) | verified |
| **0x00578A30** | **`Torpedo::Update`** (vtable slot 21) | ✅ recovered (raw disasm) |
| 0x00578CB0 | **`Torpedo::Guide`** — constant speed, linearly decaying turn authority | verified |
| 0x00579010 | `Torpedo::DetectCollision` — penetrating damage loop, max 2 iterations | verified |
| **0x005AF010** | **`ShipClass::HandleWeaponHitEvent`** — selects the Python impact effect | verified |
| **0x004F5520** | **Torpedo visual controller ctor** — 0x64 bytes, vtable `0x0088DD20`, a custom `NiTimeController` subclass. **One xref in the binary.** | ✅ **recovered** (raw disasm) |
| **0x004F5780** | **`Update(float)`** (vtable slot 14) — **spin + scale pulse**, engine-ticked | ✅ **recovered** |
| **0x004F5600** | **Flare-star alpha envelope** — per-quad trapezoid, de-phased starts | ✅ **recovered** |
| 0x007D9B60 / 0x007DA2C0 | Controller base ctor / `NiTimeController::SetTarget` | verified — base **name** unconfirmed |
| **0x004F58D0** | **`Torpedo::GetLight`** — hand-rolled dynamic cast; result cached at `torp+0x168` | ✅ **recovered** |
| 0x00578800 | **Disruptor bolt re-orient** — imperative, called from `Torpedo::Update` | verified |
| 0x00813540 | `NiMatrix3::MakeYRotation` | verified |
| 0x005833F0 | **`Weapon::StopFiring`** (base — clears target id) | verified |
| 0x0057D8A0 | `TorpedoTube::ReloadTorpedo` | verified |
| 0x0057D9A0 | `TorpedoTube::UnloadTorpedo` | verified |
| 0x0057C740 | `TorpedoTube::ClearTimers` | verified |
| 0x0057DA20 | **`PostTorpedoFiredEvent`** (event 0x00800066) — *not* "SetupTorpedo" | verified |
| 0x0057B230 | `TorpedoSystem::SetAmmoType` | verified |
| 0x0057B4D0 | **`TorpedoSystem::ConsumeAmmo`** — *not* "available_count--" | verified |
| 0x0057B560 / 0x0057B570 | Increment / decrement `LoadedCount` (+0x118) | verified |
| 0x0057CB10 | `TorpedoFire` serializer (opcode 0x19) | verified |
| 0x0057D110 | **`TorpedoTube::FireFromNetwork`** (replay) — *not* a TorpedoSystem method | verified |
| 0x0057C400 / C410 / C420 | ImmediateDelay / ReloadDelay / MaxReady accessors | verified |
| 0x0057DF40 / 0x0057DFD0 | TorpedoTube Write / ReadState | verified |

### WeaponSystem and handlers

| Address | Name | Status |
|---------|------|--------|
| 0x00584930 | `WeaponSystem::UpdateWeapons` | verified |
| 0x00584E40 | `WeaponSystem::TryFireWeapon` | verified |
| 0x00584600 | `WeaponSystem::Fire` — dispatches all four fire slots | verified |
| 0x00584CC0 | `WeaponSystem::CleanupTargets` | verified |
| 0x00584060 | `WeaponSystem::IsSingleFire` | verified |
| 0x00583270 | **`Weapon::IsDumbFire`** | verified |
| 0x00586220 / 0x00586250 | `GetFirstGroup` / `GetNextGroup` (firing chains) | verified |
| 0x0069F930 | TorpedoFire handler (0x19) | verified |
| 0x0069FBB0 | BeamFire handler (0x1A) | verified |
| 0x0069FDA0 | Shared event forward (0x07-0x0C, 0x0E-0x12, 0x1B) | verified |

---

## Open questions

**OQ-B — The beam width curve.** The tessellator (`0x004E5040`) does camera-distance work past `0x004E5191` (`0x004695F0`, threshold `10.0`) that was not decoded — evidently a distance-based width clamp so a beam never goes sub-pixel. `PhaserProperty.PhaserWidth (+0xD0)` and `CoreScale (+0x120)` are almost certainly consumed there, but that was **not proven**, and those two fields therefore have no confirmed consumer.

**OQ-C — Is the beam's impact glow sprite ever visible?** `0x004E75B0` culls child 4 and zeroes its 8 vertex alphas; `0x004E78B0` un-culls it but **also zeroes the alphas**. On a literal reading it renders fully transparent during sustained fire. This may be a **shipped bug**, but it should not be asserted without a runtime capture. *Needs: an in-game observation, not more RE.*

**OQ-D — `WeaponProperty+0x54` and `PhaserBank+0xD4`.** `SetPowerSetting` scales the former by `{0.5, 1.0, 1.0}` into the latter. Neither has a SWIG accessor, and `+0xD4`'s consumer is unidentified. It is the only per-bank quantity `PowerSetting` is known to produce, so it likely matters.

**OQ-E — `TorpedoTubeProperty+0x88` (`ReloadDelay`) has no consumer.** `CanFire`'s cooldown gate reads `+0x84` (`ImmediateDelay`). Nothing reads `+0x88`. Given that the per-slot reload timers are also dead (§2.6), the whole "reload" half of the tube design looks vestigial — but `ReloadDelay` is still authored in hardpoint files, so **a mod tuning it is tuning nothing.** Worth one confirming sweep.

**OQ-F — The five `NiProperty` identities on the beam mesh** (vtables `0x008896CC` / `0x00889694` / `0x00888A40` / `0x00888A08` / `0x00888998`). Their *behaviour* is settled (z-test on / z-write off; an additive blend word `0xFFB5`; an alpha-1.0 material), but they were not confirmed via NiRTTI. Also unrecovered: the **name** of the beam-assembly class itself (vtable `0x0088D5A4`).

**OQ-G — The TorpedoFire skew bit.** Local fire reads `IsSkewFire` from the tube's field; network replay reads it from **wire bit0** — but bit1 is what carries that field. These don't line up, and Ghidra's argument recovery here is unreliable (§2.8). *(Carried over.)*

**OQ-H — The string at `0x008E5528`.** The weapon serializers send to a group named by this string; the receive-side relay sends to `"Forward"`. Same group under two names, or two different groups? *Needs: a byte read of the string. (Carried over.)*

### Closed on the 2026-07-14 rendering pass

- **OQ-A** (the torpedo visual's animation controller, `0x004F5520`): **closed — and the answer is three animations, not one.** It is a custom `NiTimeController` subclass ticked by the **engine**, driving a Y-axis **spin**, a half-sine **scale pulse** on the glow quad, and a de-phased **trapezoid alpha envelope** on each flare-star quad. The **disruptor gets no controller at all** and is instead rebuilt imperatively from `Torpedo::Update`. §5.5.
- **The `torp+0x168` speculation is refuted.** It is not a flare-modulation singleton — it caches the torpedo's **dynamic light**, which `Torpedo::Update` attaches to and detaches from nearby ships by radius. The torpedo lights the ships it flies past. §5.5.
- **Prior OQ1** (`PhaserBank::CanFire` and `TorpedoTube::CanFire` bodies): **both recovered.** §1.6 and §2.5. Neither is a Ghidra function — both came out of raw pefile + capstone disassembly. The torpedo gate list confirms the prior revision's `ImmediateDelay` hypothesis *and* reveals an undocumented **0.5 s system-wide inter-tube stagger**.
- **Prior OQ2** (the torpedo cooldown ticker): **void — the question was malformed.** There is no ticker because reload gating is timestamp-based. The timer array is vestigial and the max-scan that motivated the question is dead code. §2.6.
- **Prior OQ3** (`TorpedoTube::Fire`): **recovered.** It duplicates `FireDumb`'s bookkeeping; both delegate the spawn to `0x0057CD90`. §2.4.
- **Prior OQ6** (the float constant addresses): **partially closed, and the premise was too strong.** `0x0088BF24` is *real* — it is the local-player sound-gain constant. It has zero hits in `reference/decompiled` only because `PhaserBank::Fire` is not in the promoted corpus. **Absence from the corpus ≠ absence from the binary.**

### Closed on the 2026-07-13 pass

- **Prior OQ3** (TorpedoTube ctor init of `LastFireTime`): **yes, -1000.0f.** Confirmed in the constructor.
- **Prior OQ4** (the `GetMaxCharge` double-fetch): **real, source-level, harmless.** The identical shape appears in *both* `PhaserBank::UpdateCharge` and the base `EnergyWeapon::UpdateCharge` — a decompiler artifact would not reproduce identically across two independently-compiled functions. The accessor is pure, so the fetches always agree. A clean-room implementation should simply cache it.
- **Prior OQ1** (does `SetPowerSetting` sync `this+0xF4` and `parent+0xF0`?): **void — the question was malformed.** Those two fields are a beam state machine and a power level. They were never meant to be in sync.
- **Prior OQ2** (what is `0x0057C770`?): **reframed and largely answered.** `0x0057C770` is `Fire` (guided) and `0x0057C9E0` is `FireDumb` (unguided) — the guided/unguided pair, not "primary vs supplementary". Only the body remains unread (now OQ3 above).

---

## Cross-references

- [combat-mechanics-re.md](combat-mechanics-re.md) — the 2026-07-13 audit that seeded this one. Its §4 class tree had two further errors (`Weapon` shown under `PoweredSubsystem`; `TorpedoTube` shown under `EnergyWeapon`); **both were corrected there on 2026-07-13** as a result of this audit.
- [damage-system.md](damage-system.md) — where weapon damage lands. Per-weapon `MaxDamage` comes from `EnergyWeaponProperty+0x78`; the 6000.0f figure cited there is the collision path's inlined value, not a weapon value.
- [power-system.md](power-system.md) — `PhaserSystem` / `TorpedoSystem` are `PoweredSubsystem`s **via `WeaponSystem`**; individual weapons are not powered at all.
- [set-phaser-level-protocol.md](../protocol/set-phaser-level-protocol.md) — opcode 0x12, which writes `PhaserSystem+0xF0` (PowerLevel).
- [game-opcodes.md](../protocol/game-opcodes.md) — opcodes 0x19 (TorpedoFire) and 0x1A (BeamFire) have dedicated handlers; the weapon *control* opcodes route through the shared forwarder (§3.5).
