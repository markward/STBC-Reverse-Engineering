# game-reverse-engineer memory

- [Visible damage vs HP](visible-damage-vs-hp.md) — `DoDamage`/`AddDamage` is cosmetic hull-breach geometry, NOT hit points; HP lives in `SetCondition`. Includes opcode 0x29 double-scaling quirk.

## Working notes
- `reference/decompiled/*.c` headers are `// ====== 0xADDR  Name ======` — grep those as well as `FUN_` names, since merged symbols mean many functions now have real names.
- SWIG wrappers in `07_audio_input.c` / `15_python_swig.c` are the **best oracle for field offsets and developer-intended names** (e.g. `swig_Torpedo_SetDamage` → torpedo+0x144). Always cross-check a guessed offset against its SWIG accessor before claiming semantics.
- The shipped Python in `reference/scripts/` (esp. `Effects.py`, `loadspacehelper.py`, `App.py`) names C++ API args directly — a free ground truth for argument order.
