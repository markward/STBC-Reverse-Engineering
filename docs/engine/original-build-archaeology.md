# Original Build Archaeology — stbc.exe

Everything recovered about how `stbc.exe` was originally built. Load-bearing for
Project Utopia (the matching decompilation). Compiled from the Phase 0 recon and
execution, 2026-07-14.

## The binary

| | |
|---|---|
| File | `stbc.exe` (retail / no-CD) |
| Size | 6,164,543 bytes |
| MD5 | `214c7978057557d51ba61881e3b4dc8c` |
| SHA-256 | `f2e2a7daf7b8b6bfae72c81c5810d3e6ee9c5575383e1d6eb5c7c63c3a383fbc` |
| Linked | 2002-04-09 21:14:56 UTC |
| Linker | MSVC 6.00.8447 (VC6 SP5/SP6) |
| Image base | 0x400000; sections `.text .rdata .data .rsrc .reloc` |

## The PDB path — project codename **Utopia**

The PE debug directory still carries the original build output path:

```
C:\Utopia\current\code\ReleaseSymbols\stbc.pdb
```

- Project codename **Utopia** (also visible in `UtopiaModule`, `g_kUtopiaModule`,
  `"Saving Utopia time, %f"`).
- Source root `C:\Utopia\current\code\`; VCS with a trunk (`current`) and branches.
- Build config **`ReleaseSymbols`** — a PDB WAS produced. If a copy survives
  anywhere it obsoletes most reconstruction work (see `pdb-hunt.md`).

The **demo** build carries a sibling path `C:\UTOPIA\BRANCHES\DEMO\CODE\ReleaseSymbols\stbc_s.pdb`
(md5 `127cc1c…`, linked 2002-02-09) — a second link of the same tree, used as an
oracle (see `../../decomp/LINK-ORDER-FINDINGS.md`).

## Build flags (each is a project-killer if wrong)

| Flag | Value | Evidence |
|---|---|---|
| CRT | `/MT` static | no `MSVCRT.dll` import; `_malloc` @ 0x0085B028 |
| **RTTI** | **`/GR-` OFF** | only 21 type descriptors, all CRT/STL; **verified in Phase 0** — slot 0 of every one of 626 vtables is a real `.text` function, so there is no -4 COL |
| Opt | `/O2` (⇒ `/Ob2`) | observed inlining; NiAlloc inlined at 4,135 sites |
| String pooling | **no `/GF`** | string literals in writable `.data`, per-obj contiguous (this enabled the link-order staircase analysis) |
| Exceptions | `/GX` per-TU | `TGStreamException`; verify per translation unit |

## Compiland budget (Rich header, 1,348 records)

~996 compilands; **~526 are the game itself** (446 C++ + 80 C at build 8966).
147 C++ objs at 8799 ≈ NetImmerse; 209 C + 19 C++ at 8047 = MSVC CRT/STL.

## Function inventory (measured in Phase 0)

**22,351 real functions** — the 18,494 in the Ghidra export PLUS **3,857 vtable-only
virtuals** Ghidra never promoted (it follows CALLs; virtuals are reached only via
vtable slots). Recovered by `.reloc`-anchored vtable analysis.

| Bucket | count | disposition |
|---|---|---|
| game | 9,361 | hand-decompile |
| swig | 4,165 | regenerate from `.i` |
| netimmerse | 3,441 | ~60% hand, rest from Gb 1.2 |
| tg | 3,355 | hand-decompile |
| python | 1,074 | upstream + BC patches |
| crt | 855 | link `libcmt` |
| gamespy | 100 | obtain |

True hand-decompilation scope ≈ **14,800** functions.

## Class layout facts

- **Only 4 classes use multiple inheritance**; **zero virtual inheritance** in the
  whole binary. Verified: exactly 17 adjustor thunks, all constant-displacement
  (`sub ecx, imm`), adjusts {0x08, 0x20, 0x28, 0x108}. No `vtordisp` thunks exist.
- Outside those 4 classes, MI-without-override and composition emit identical bytes.
- **NiObject size 0x08; the vtable is a *permutation* of Gamebryo 1.2's** (GetRTTI
  slot 0 in BC vs slot 1 in Gb; dtor slot 10 vs slot 0). Take vtable order from the
  binary, never from a Gb header.

## Source-tree recoverability

`assert()` is compiled out (`NDEBUG`) — an exhaustive scan for `.cpp/.c/.h` paths
returns exactly **zero** hits in both retail and demo (both leak only
`KeyboardBinding.cpp`). The original directory tree is **not recoverable from the
binary**. But the one surviving string establishes the **one-class-per-`.cpp`/`.h`**
convention, so file *names* derive from the ~420 catalogued class names even though
directories do not.

## Corrections to prior project docs

- MWSE NI 4.0.0.2 headers do **not** have identical struct sizes to NI 3.1 — they
  diverge by +0x38 at NiAVObject and every descendant (`CLAUDE.md` corrected).
- The `reference/decompiled/NN_*.c` filenames are **fictional** address slices, not
  semantic labels.
