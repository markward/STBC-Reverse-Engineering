# Game Reverse Engineer Memory

## Project: STBC Dedicated Server (Star Trek: Bridge Commander)
- DDraw proxy DLL (`src/proxy/ddraw_main.c` + 7 `.inc.c` split files), cross-compiled from WSL2
- NetImmerse 3.1 engine, Winsock UDP, embedded Python 1.5.2 (SWIG 1.x)
- stbc.exe: 32-bit Windows, base 0x400000, ~5.9MB
- Goal: behavioral specs for OpenBC (clean-room reimplementation) — do NOT paste game source into deliverable docs

## Start here
- [utopiamodule-flag-triplet-swig-oracle.md](utopiamodule-flag-triplet-swig-oracle.md) — **0x0097FA88/89/8A settled by SWIG**: shipped names `IsClient`/`IsMultiplayer`/`IsHost`. FA89↔FA8A were **transposed** (not a 3-cycle); FA88's name was right, its gloss wasn't — a **listen host has IsClient=1**
- [host-authority-idiom.md](host-authority-idiom.md) — `(GameLive==0)||(IsHost!=0)` = the "am I authoritative?" gate. Repair + battery recharge are HOST-ONLY. Anti-cheat hash is LIVE. ship+0x2E4 = NetPlayerID
- [merged-symbols-contamination.md](merged-symbols-contamination.md) — DO NOT re-apply `tools/merged/stbc_merged_symbols.csv`. Stream-method rotation REPAIRED; derived-class misnaming STILL UNFIXED (~150-230 of 315)
- [utopiaapp-singleton-and-clock.md](utopiaapp-singleton-and-clock.md) — 0x009A09D0 = UtopiaApp singleton, NOT a "Clock object". +0x54 = realTime, not frameTime
- [text-segment-origin-map.md](text-segment-origin-map.md) — whole-binary origin triage; .text link-order bands. Ghidra misses ~1,106 SWIG cast thunks
- [key-functions.md](key-functions.md) — address tables: networking, ship/damage, engine, allocator
- [engine-internals.md](engine-internals.md) — CRITICAL FLAGS (corrected), RTTI, NI/TG vtables, TGObject IDs, TGEvent
- [gameplay-and-protocol.md](gameplay-and-protocol.md) — hardpoints, power, 0x1C, combat, TGMessage routing, GameSpy, cut content
- [architecture.md](architecture.md) — detailed architecture notes
- [server-computation-model.md](server-computation-model.md) — what the server COMPUTES vs RELAYS

## Protocol & transport
- [complete-opcode-table.md](complete-opcode-table.md) — full verified opcode table (41 + Python)
- [transport-layer.md](transport-layer.md) — 7 factory types, wire formats, fragments
- [object-recovery-protocol.md](object-recovery-protocol.md) — opcodes 0x1D/0x1E/0x1F
- [pythonevent-egress-hosteventhandler.md](pythonevent-egress-hosteventhandler.md) — opcode 0x06 egress. HostEventHandler 0x006a1150 → "NoMe" group (0x008e5528). SUBSYSTEM_HIT never hits the wire
- [wire-container-class-identification-20260528.md](wire-container-class-identification-20260528.md) — FUN_006B82A0 / vtable 0x008958D0 is TGMessage, not TGBufferStream

## Collision
- [collision-storm-faa2-settings-byte.md](collision-storm-faa2-settings-byte.md) — **top hypothesis for the ~43 ev/s storm.** `DAT_0097FAA2` = Settings byte 2 = a **load-shedding master toggle** that replicates host→client into `MainWindow(8)+0xB4` (**W8**). We send 0 ⇒ every client runs the loosest collision cooldown (0.1s flat, LOOSE 170/228/343 ladder, no 1.333). **Refutes hypotheses (b) and (c).** Names: 0x005AF9C0 CollisionEffectHandler, 0x005AFAB0 HostCollisionEffectHandler, 0x005AE140 IsPlayerShip, 0x005AE170 GetTarget
- [collision-dispatch-topology.md](collision-dispatch-topology.md) — CORRECTS collision-detection-system.md + collision-rate-limiting.md: 2 independent pipelines; gate is GameLive not IsHost
- [collision-rate-limiter.md](collision-rate-limiter.md) — Ship__CheckCollisionRateLimit (0x005a22a0): per-pair timer, cooldown table, distance gates
- [collision-damage.md](collision-damage.md)

## AI
- [ai-codeai-optimization-registry.md](ai-codeai-optimization-registry.md) — vtable +0x34 swaps a PreprocessingAI for a native C++ node by Python CLASS NAME; those 4 .py classes never run
- [preprocessing-ai-status-pipeline.md](preprocessing-ai-status-pipeline.md) — PS_*/US_* enums, Update status map, DoPreprocessing time gate, ET_AI_DONE(0x800016)

## Subsystems
- [targeting-system-audit-20260714.md](targeting-system-audit-20260714.md) — refutes targeting-system.md. 0x005B0BB0 = StopFiringAllWeapons; target change IS sent client→host; `_DAT_00888860` FABRICATED
- [sensor-subsystem-event-layer.md](sensor-subsystem-event-layer.md) — sensor contacts are PLAYER-CENTRIC & client-side. Holds the SWIG const-table mining trick for exact ET_*/CT_* values
- [shield-facing-index-map.md](shield-facing-index-map.md) — **SETTLED**: facing 0=+Y FRONT, 1=-Y REAR, 2=+Z TOP, 3=-Z BOTTOM, 4=-X LEFT, 5=+X RIGHT. The 0x0056A8D0 temp array is **{y,z,x}** — reading it as {x,y,z} gives a cyclic relabel. BC axes: +Y fore, +Z dorsal, +X starboard. GetOppositeShield is a shipped `i-1` bug
- [shipsubsystem-base-layout.md](shipsubsystem-base-layout.md) — DEFINITIVE ShipSubsystem + SubsystemProperty field maps. +0x34 = condition RATIO; maxCondition = property+0x20
- [phaser-beam-tessellator-and-glow.md](phaser-beam-tessellator-and-glow.md) — tube tessellator 0x004E5040; PhaserWidth (+0xD0) is dead; PhaserGraphic : NiNode
- [phaser-beam-visual-pipeline.md](phaser-beam-visual-pipeline.md) — PhaserBeam 0x004E6AB0, 3-state machine. "0.9/0.6 draw depth" is SOUND VOLUME; 0x00575270 = PulseWeapon::GetDamageScale
- [impulse-engine-subsystem.md](impulse-engine-subsystem.md) — GetCurMaxSpeed = cached +0xAC; GetMaxSpeed (0x00561230) = live formula
- [in-system-warp.md](in-system-warp.md) — ship-navigation.md §4 substantially wrong. No ship+0x84. Gates on ImpulseEngine +0x2CC. Not replicated; driven from Python
- [weaponproperty-0x54-and-phaserbank-0xd4.md](weaponproperty-0x54-and-phaserbank-0xd4.md) — WeaponProperty+0x54 = DamageRadiusFactor; PhaserBank+0xD4 dead. 0x005859D0 = IsCachedValidTarget
- [torpedo-visual-controller.md](torpedo-visual-controller.md) — FUN_004F5520 = NiTimeController subclass; torp+0x168 = dynamic LIGHT. Disruptor gets NO controller

## Class hierarchies & naming
- [objectclass-template-family-and-class-ids.md](objectclass-template-family-and-class-ids.md) — definitive 0x8003-0x802f class-ID table; ShipClass cached-subsystem map (+0x2B0..+0x2DC); ship+0x29C is an EXCLUSION list
- [ghidra-naming-passes.md](ghidra-naming-passes.md) — naming passes 5-9D (~6973 named, ~38.2%)
- [subsystem-vtable-map.md](subsystem-vtable-map.md) — 19 vtable addresses, 30-slot map
- [tg-animation-layer.md](tg-animation-layer.md) — animation controller = `TGAnimBlender` (0x60 bytes); no reverse playback
- [tg-action-layer.md](tg-action-layer.md) — TGAction family; vtable +0x40 Play/+0x44 Restart/+0x48 Skip/+0x4C Abort/+0x50 Completed
- [character-class.md](character-class.md) — CharacterClass = 0x8016, NOT 0x8009 (=Torpedo); tgset-system.md is wrong
- [bridge-crew-game-layer.md](bridge-crew-game-layer.md) — 79-slot CharacterClass vtable; DoHullDamage is PYTHON; 5 corrections
- [bridge-camera-and-speech.md](bridge-camera-and-speech.md) — ZoomCameraObjectClass (0x80C0); speaking queue is PER-CHARACTER, no arbiter
- [bridge-vfx-cpp-surface.md](bridge-vfx-cpp-surface.md) — no NiLight & no particle code in BridgeObjectClass; "lighting" = vertex-color LUT remap
- [tg-ui-2d-draw-path.md](tg-ui-2d-draw-path.md) — the entire 2D/HUD/font draw path. DAT_00995A48 is TGMovieManager+0x48 (Bink HBINK), NOT a render-suppress flag
- [bridge-viewscreen-render.md](bridge-viewscreen-render.md) — the viewscreen is NOT render-to-texture; 2nd full render through a cloned NiCamera
- [weapon-class-hierarchy.md](weapon-class-hierarchy.md) — weapon/projectile classes
- [torpedo-projectile-rendering.md](torpedo-projectile-rendering.md) — torpedo visuals are PYTHON, not NIF. No reload ticker — reload is a TIMESTAMP compare
- [weapon-visual-effects.md](weapon-visual-effects.md) — 0x00575270 = PulseWeapon::GetDamageScale; the 0.9/0.6 is 3D sound volume
- [ui-class-hierarchy.md](ui-class-hierarchy.md) · [hardpoint-property-system.md](hardpoint-property-system.md)

## NetImmerse core
- [ni-vtable-oracle-and-streaming-misnames.md](ni-vtable-oracle-and-streaming-misnames.md) — recover EVERY NI class vtable from the `B8 <&ms_RTTI> C3` GetRTTI stub in slot 0. DB class prefixes unreliable
- [particle-system-tick.md](particle-system-tick.md) — the particle tick end to end. Update 0x007B1B90 → UpdateParticles 0x007B0330. NiGravity layout byte-exact

## Pipelines
- [main-loop-timing.md](main-loop-timing.md) — main loop, NiApp vtable, clock sources
- [renderer-surface-map.md](renderer-surface-map.md) — RENDERER RECON. NiD3DRender sizeof 0x2AC, vtable 0x00898984 (55 slots)
- [renderer-slice-s1-ddraw-and-niapplication.md](renderer-slice-s1-ddraw-and-niapplication.md) — 0x007b7000-0x007bfcf0 is NiApplication, NOT DirectX
- [d3d7-geometry-submission.md](d3d7-geometry-submission.md) — THE DRAW PATH → DrawIndexedPrimitiveVB. Double-buffered VB pool
- [nid3drender-core.md](nid3drender-core.md) — the 55-slot NiD3DRender vtable + full 0x2AC struct map
- [ni-scenegraph-culling-camera.md](ni-scenegraph-culling-camera.md) — THE CULL PIPELINE + NiCamera struct (0x224)
- [renderer-pipeline-analysis.md](renderer-pipeline-analysis.md) · [nif-loading-pipeline.md](nif-loading-pipeline.md)
- [ship-creation-callchain.md](ship-creation-callchain.md) · [subsystem-creation-analysis.md](subsystem-creation-analysis.md)

## Ghidra DB state
- [ghidra-persisted-damage-vfx-names.md](ghidra-persisted-damage-vfx-names.md) — 25 damage-VFX renames LIVE in `~/stbc`. Holds the `get_xrefs_to` vtable-slot oracle. Key bodies have NO function object

## Solved crashes
- [crash-analysis.md](crash-analysis.md) — InitNetwork crash chain
- [ebp-corruption-crash.md](ebp-corruption-crash.md) — EBP/RunPyCode (SOLVED)
- [tgl-null-crash.md](tgl-null-crash.md) · [compressed-vector-crash.md](compressed-vector-crash.md)
- [boot-player-analysis.md](boot-player-analysis.md) · [initnet-duplicates.md](initnet-duplicates.md) · [ship-0x140-analysis.md](ship-0x140-analysis.md)

## Doc validation (v5 campaign, 2026-05-28)
- [function-map-validation-20260528.md](function-map-validation-20260528.md) — partition exact; 18,249 in-body funcs
- [rtti-catalog-validation-20260528.md](rtti-catalog-validation-20260528.md) — 117 regs EXACT; TG section has systematic address error
- [function-mapping-report-validation-20260528.md](function-mapping-report-validation-20260528.md) — doc stale; true coverage 4,797/25.8% (not 83%)

## Audits (2026-07-13 unless noted; each re-audits a published doc)
- [self-destruct-audit-20260714.md](self-destruct-audit-20260714.md) — 0x005AF5F0 = DestroySystem, 0x005AF4A0 = DamageSystem. ship+0x2C4 = Hull; +0x2E9 Invincible/+0x2EA Hurtable/+0x2E4 NetPlayerID
- [hp-damage-pipeline.md](hp-damage-pipeline.md) — the REAL HP pipeline. All HP = subsystem condition (+0x30); sole decrementer DamageSystem 0x005AF4A0
- [visible-damage-vs-hp-damage.md](visible-damage-vs-hp-damage.md) — DoDamage/ProcessDamage/DamageVolume is the COSMETIC geometry system, not HP
- [niavobject-transform-and-damage-adjudication-20260714.md](niavobject-transform-and-damage-adjudication-20260714.md) — NiAVObject+0x94 = world SCALE, not bounding radius. Kills damage-system.md's normalization box. Carve/debris is SP-only → real per-life leak in MP
- [visible-damage-geometry-consumer.md](visible-damage-geometry-consumer.md) — REAL MESH DESTRUCTION, not decals. Voxel carve → triangle deletion → debris spawn. ship+0x140 written at 0x00591AEA
- [damage-system-audit-20260713.md](damage-system-audit-20260713.md) — newest damage word. 0x00593C10 = ApplySplashDamage; all 6 "byte-confirmed" DAT_ floats were FABRICATED
- [shield-system-audit-20260714.md](shield-system-audit-20260714.md) — newest shield word. ShieldClass settled via SWIG; 6 residual defects
- [shield-damage-adversarial-audit-20260713.md](shield-damage-adversarial-audit-20260713.md) — WeaponHitEvent field map; corpus hole: 4,170 LAB_ symbols have no body — "no caller found" proves nothing
- [shield-system-audit-20260713.md](shield-system-audit-20260713.md) — superseded by the 2026-07-14 memo where they disagree
- [collision-shield-damage-audit.md](collision-shield-damage-audit.md) — collision-shield-interaction.md thesis FALSE; collision HP path = FUN_005AFAD0
- [weapon-system-audit-20260713.md](weapon-system-audit-20260713.md) — Weapon vtable slots +0x78..+0x84 SWIG-settled; BeamFire serializer 0x00575480
- [weapon-repair-audit-20260713.md](weapon-repair-audit-20260713.md) — Weapon vtable 0x00893834; CanFire = vtable+0x84
- [phaser-system-audit-20260713.md](phaser-system-audit-20260713.md) — three "power" fields conflated; ShipSubsystem+0x34 = ConditionPercentage
- [tractor-and-explosion-audit.md](tractor-and-explosion-audit.md) — tractor dispatch FUN_0057f8c0; Explosion 0x29 wire is RADIUS-then-DAMAGE
- [tractor-beam-audit-20260713.md](tractor-beam-audit-20260713.md) — System/Projector +0xF0..+0xFC offset collision
- [repair-system-audit-20260713.md](repair-system-audit-20260713.md) — RepairSubsystem::Update absent from corpus (recovered — see host-authority-idiom.md); ShipSubsystem+0x44 = Invincible
- [swig-name-recovery-technique.md](swig-name-recovery-technique.md) — the method: mine SWIG wrappers in `07_audio_input.c` for names, offsets, vtable slots

## Standing lessons
- **Published docs can be wrong.** Many `docs/` files carry pre-v5 errors (inverted flag names, invented branches, misread call direction). Verify against `reference/decompiled/` before building on any claim. **Never verify a doc against another doc.**
- **Ghidra loses args.** Functions decompiled as taking 1 param often take 2 — call sites reveal the truth. Duplicated virtual-call lines in a dispatcher usually mean Ghidra collapsed two object pointers into one variable.
- **Float DAT_ addresses are usually unverifiable from the decompile** (Ghidra inlines them as literals). Read the bytes out of the PE with pefile, or say you can't.
- **`18_data_tables.c` has NO vtable byte dumps.** Any "slot N = 0x…" claim is unverifiable from `reference/decompiled/`. Only slot 0 is inferable. To read a real vtable, dump it from the PE.
- **An "address gap missing from all 19 decompiled files" usually means Ghidra has NO FUNCTION there** — auto-analysis skips code reachable only via vtable DATA pointers. GhidraMCP 1.4 has **no create_function endpoint**. **Workaround: raw-disassemble the PE yourself.** `stbc.exe` is at `/Users/mward/Downloads/Bridge Commander/stbc.exe` (**this is the DEMO 1.0 build, 6,164,543 bytes — not retail v1.1**; spot-check a known function's bytes against the corpus before trusting an address). `file_offset = VA - 0x400000` per section; pip capstone+pefile into a venv (PEP 668 blocks a bare pip install). Do NOT name the helper script `dis.py` — it shadows the stdlib `dis` that capstone imports.
- **TG class-name oracle: vtable slot 9 (+0x24) = GetClassName()**, returns a literal string. `get_xrefs_from(<slot9 addr>)` names any TG class in one call.
- **`reference/decompiled/` carries merged real symbols.** Grepping `FUN_<addr>` can return zero hits for a function that exists under a real name. Locate by the `// ====== 0x<addr>` header first.
- **When a "type ID" is passed to something that immediately strlen's it, it's a STRING.** Several BC "type id" fields are really Python module names — the game defers whole subsystems to script.
