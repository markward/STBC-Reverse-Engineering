> [docs](../README.md) / gameplay

# Gameplay Documentation

Combat mechanics, subsystems, and game systems.

| Document | Contents |
|----------|----------|
| [combat-mechanics-re.md](combat-mechanics-re.md) | Consolidated combat RE: shields, cloak, weapons, repair, tractor |
| [damage-system.md](damage-system.md) | The **HP** half of damage: collision, weapon, explosion paths → `SetCondition`. **Corrected 2026-07-14 — OQ2/OQ3 closed; the "bounding-radius units / 1.5 swallows every subsystem" box is RETRACTED** |
| [damage-vfx-rendering.md](damage-vfx-rendering.md) | The **cosmetic** half: destructible geometry (voxel carve → triangle deletion → component split → **physics debris**), the shield bubble, impact VFX, death VFX. **Closes OQ2: the weapon-vs-shield absorb routine is `ShipClass::ApplyWeaponHit` (0x005AED90)** — a vtable-only body invisible to every corpus grep. Retracts "splash is the only shield drain" |
| [shield-system.md](shield-system.md) | 6-facing ellipsoid shields, absorption, power-budget recharge |
| [cloaking-state-machine.md](cloaking-state-machine.md) | Cloak device: 4 states, shield disable, energy failure |
| [weapon-firing-mechanics.md](weapon-firing-mechanics.md) | Phaser charge/discharge, torpedo reload, CanFire gates |
| [targeting-system.md](targeting-system.md) | Ship targeting: 6-field state block, 4 events, weapon/AI/UI integration. **Rewritten 2026-07-14 — the 2026-05-28 "verified" pass had its headline inverted.** Target state IS replicated client→host (opcode 0x0D); changing target stops all fire; 18 corrections |
| [sensor-subsystem.md](sensor-subsystem.md) | SensorSubsystem (ship+0x2C8): range formula, cloak/nebula/probe visibility rules, >120% boost reveal, player-centric contact manager. **Rewritten 2026-07-14 after a 4-agent re-audit — the 2026-05-28 "verified" pass was wrong in every section** |
| [power-system.md](power-system.md) | Reactor/battery/conduit model, AdjustPower, per-ship tables |
| [repair-system.md](repair-system.md) | Queue data structure, repair rate formula, priority toggle |
| [repair-tractor-analysis.md](repair-tractor-analysis.md) | Repair teams + tractor beam: 6 modes, multiplicative drag |
| [repair-event-object-ids.md](repair-event-object-ids.md) | Repair event object ID analysis |
| [collision-detection-system.md](collision-detection-system.md) | 3-tier collision: sweep-and-prune, bounding sphere, narrow phase |
| [collision-shield-interaction.md](collision-shield-interaction.md) | Collision-shield: directional absorption, two-step damage |
| [self-destruct-pipeline.md](self-destruct-pipeline.md) | Opcode 0x13: 3 execution paths, PowerSubsystem cascade |
| [objcreate-unknown-species-analysis.md](objcreate-unknown-species-analysis.md) | ObjCreate with unknown species: failure modes, crash risks |
| [tgset-system.md](tgset-system.md) | SetClass / BridgeSet / WarpSet, TGSetManager, EnterSet / ExitSet |
| [bridge-character-system.md](bridge-character-system.md) | Bridge crew: CharacterClass (0x8016), TG animation layer, chair/door set animations, mission walk-on/walk-off choreography |
| [bridge-rendering.md](bridge-rendering.md) | Bridge rendering + VFX: viewscreen = 2nd render pass (not RTT), vertex-colour LUT "lighting", BridgeEffectAction particles, random console picker, LCARS flicker, alert states, `DoHullDamage(1.0)` defect |
