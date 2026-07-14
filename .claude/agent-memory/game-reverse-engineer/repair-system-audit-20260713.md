---
name: repair-system-audit-20260713
description: Audit of repair half of docs/gameplay/repair-tractor-analysis.md — Update fn absent from corpus, real handler names, SubsystemProperty layout, +0x44=Invincible not isDisabled
metadata:
  type: project
---

# Repair system audit (2026-07-13) — `docs/gameplay/repair-tractor-analysis.md` Part 1

**Why:** v5 pass claimed "RepairSubsystem::Update byte-confirmed at 0x005652a0". It is NOT in
`reference/decompiled/` at all. Everything downstream of it (rate formula, ET_REPAIR_COMPLETED /
CANNOT_BE_COMPLETED post sites) is unverifiable from this corpus.

**How to apply:** Before citing the repair-rate formula, say it is unverifiable from the merged
corpus (it may still be true — it came from an objdump pass, not Ghidra).

## Corpus holes in the repair region (05_game_mission.c)
Function headers jump 0x005651c0 -> 0x00565520 (~0x360 gap = Update + siblings),
0x00565890 -> 0x00565900 (contains HandleHitEvent @0x005658d0),
0x00565a10 -> 0x00565d30 (contains 4 handlers). These are `LAB_` targets, never promoted to
functions by Ghidra. **Corpus gaps are common — "absent from corpus" != "absent from binary".**

## Real names recovered (from the registration fn at 0x00565d40)
| Addr | Real name |
|---|---|
| 0x005658d0 | RepairSubsystem::HandleHitEvent (LAB only) |
| 0x00565900 | RepairSubsystem::AddToRepairList(sub, int bPostEvent=1) |
| 0x00565980 | RepairSubsystem::HandleRepairCompleted |
| 0x00565a10 | RepairSubsystem::HandleSubsystemRebuilt |
| 0x00565a80 | RepairSubsystem::HandleRepairCannotBeCompleted (LAB only) |
| 0x00565b30 | RepairSubsystem::HandleAddToRepairList (LAB only) |
| 0x00565b50 | RepairSubsystem::HandleIncreasePriority (LAB only) |
| 0x00565cd0 | RepairSubsystem::HandleSetPlayer... (LAB only, cond-handler) |
| 0x00565d40 | static handler-name REGISTRATION (not HandleHitEvent — doc mislabels) |
| 0x00565dd0 | event-ID -> handler binding: 0x00800076, 0x008000DF, 0x0080000E |

## SubsystemProperty layout (from text serializer @09_multiplayer_game.c ~line 1215)
+0x20 MaxCondition, +0x24 Critical(b), +0x25 Targetable(b), +0x26 Primary(b),
+0x28..0x30 Position, +0x34/+0x38 Position2D, +0x3C RepairComplexity,
+0x40 DisabledPercentage, +0x44 Radius.
RepairSubsystemProperty adds +0x4C MaxRepairPoints (f), +0x50 NumRepairTeams (i).

## ShipSubsystem instance (size 0x88, vtable 0x00892fc4)
+0x04 network object ID, +0x18 property, +0x1C child count, +0x20 child array,
+0x30 condition, +0x34 conditionPct, +0x38 combinedConditionPct, +0x3C dt,
+0x40 parent ship, **+0x44 = Invincible** (SetInvincible, recursive — NOT isDisabled),
+0x45 wasDisabled latch, +0x6C/+0x70/+0x74 timer handles (events 0x6F/0x70/0x71).
IsDisabled (0x0056c350) is COMPUTED, never stored.

## RepairComplexity is a divisor — independently proven
`ShipSubsystem::GetRepairPointsNeeded` (SWIG @0x0060d1c0) = (MaxCondition - condition) *
RepairComplexity. Repair (0x0056bd90) = condition + points/complexity. Inverse pair.

## Event post sites (grepped)
0x0080006B posted by SetCondition (0x0056c470), gated on ship+0x14C(LifeTime) >= DAT_008e5c18.
0x00800072/0x00800073 posted by ShipSubsystem::Update (0x0056bc60) on disabled/enabled transition.
0x00800070 + 0x0080006F + 0x00800071 = recurring timers scheduled in 0x0056bde0 (SetParentShip).
0x00800076 posted by EngRepairPane (0x005519e0) on UI click.
**0x00800074 / 0x00800075 have ZERO post sites in the corpus** — only subscription registrations in
MultiplayerGame::HostEventHandler (09_multiplayer_game.c:6270-6271). Consistent with the missing
0x005652a0 being the poster.
