---
name: damage-pipeline-audit
description: Audit of combat-mechanics-re.md Section 1 vs reference/decompiled — DoDamage has 4 xrefs (not 3), collision constants are 0.1/0.1 literals (not DAT_00893f28/DAT_0088bf28)
metadata:
  type: project
---

# Damage Pipeline — audit findings (2026-07-13)

Audited `docs/gameplay/combat-mechanics-re.md` Section 1 against `reference/decompiled/`
(refreshed dump: many damage funcs now carry merged symbol names — grep the
`// ====== 0x<addr>  <name> ======` headers, NOT `FUN_<addr>`).

**Corrections found (doc still uncorrected as of this audit):**
- `DoDamage` (0x00594020) has **4** call sites, not 3. Fourth is `FUN_005941b0` (0x005941b0),
  a by-value vec3 shim called from SWIG `swig_DamageableObject_AddObjectDamageVolume`
  (0x00608cb0, 07_audio_input.c:7966) — i.e. **Python scripts can invoke DoDamage directly**.
  The tractor-no-damage negative claim still holds (no tractor handler in the set).
- Collision formula constants: the multiplier/addend are **0.1f and 0.1f literals**
  (`raw*0.1 + 0.1`, cap 0.5, radius 6000.0). `DAT_00893f28` / `DAT_0088bf28` /
  `DAT_008887a8` / `DAT_0088bacc` appear **nowhere** in the decompiled corpus — Ghidra folds
  those float pool slots into literals. Don't cite DAT symbols that only exist in raw disasm.
- `ProcessDamage` (0x00593e50) has 3 callers: DoDamage, Handler_Explosion_0x29 (0x006a0080),
  and **FUN_00595890** (a ReadFromStream vtable slot that replays serialized damage volumes) —
  the third is missing from the doc.
- `FUN_005af010` -> `FUN_005af420` is **conditional** on hit-descriptor byte +0x58 (shield-hit
  descriptors take the FUN_005af160 path and never reach ApplyWeaponDamage).
- `FUN_00593f30` notification has **3** gates: `this+0x1c4 == 0` && `DAT_008e5c1c != 0`
  && `DAT_0097fa89 == 0`. Per CLAUDE.md's corrected flag table 0x0097fa89 = **GameLive**,
  not IsHost — the doc's "CLIENT ONLY / IsHost==0" label is suspect.

Damage descriptor = NiAlloc(0x38) built by `FUN_004bbde0(vec3*, damage, radius)`;
fields +0x14 (radius) and +0x1c (falloff) get scaled by ship+0x1B8/+0x1BC only when != 1.0f.
