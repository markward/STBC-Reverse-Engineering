# stbc.exe .text origin map (function-origin triage, 2026-07-14)

`.text` = 0x00401000–0x00887FFF (vsize 0x4869F2). Ghidra DB has 23,188 entries;
**18,494 are real functions** (the `reference/decompiled/` export == exactly this set);
the other 4,695 are Ghidra artifacts (`Unwind@`, `Catch@`, `switchD`, `j_`, thunks).

## The binary is ONE monotonic link order

Decisive evidence: string-literal .data addresses referenced by a function increase
**monotonically** with the function's .text address across the entire binary. One `.obj`
order, no interleaving. So library bands are contiguous and boundaries are crisp.
Method: parse `// ====== 0xADDR NAME ======` headers from `reference/decompiled/*.c`,
regex the `s_..._<dataaddr>` symbols out of each body, bucket by 32 KB.

**The 19 `reference/decompiled/NN_*.c` filenames are meaningless** — they are fixed
address slices, not semantic groupings. `07_audio_input.c` is mostly SWIG;
`14_gamespy.c` is mostly TG serialization; `16_netimmerse.c` is genuinely NI.

## Band table

| Band | Range | Real fns | Content |
|---|---|---|---|
| Game code | 0x00401000–0x005B4000 | 6,133 | ships/weapons/AI/UI/mission |
| (pre-SWIG) | 0x005B4000–0x005BAD40 | 59 | unnamed; SWIG support or game tail |
| **SWIG 1.x** | 0x005BAD40–0x00648000 | 4,074 | 3,976 `swig_*` + ~98 helpers. First = `SWIG_InitAppc_pre` 0x5BAD40; last = 0x647FC0 |
| **SWIG (Ghidra-MISSED)** | 0x00648040–0x00658000 | ~1,106 + 1 | 1,102 `mov eax,[esp+4]; ret` identity thunks + 4 null-checked upcast thunks (16 B each, to 0x64C570), then a ~46 KB straight-line global-table initializer. **Ghidra has ZERO functions here.** No E8 call and no data pointer targets it. |
| Game code | 0x00658000–0x006A8000 | 911 | bridge/character/MultiplayerGame/NetFile |
| (pre-GameSpy) | 0x006A8000–0x006A9930 | 13 | RASAPI32 modem check (BC's own) |
| **GameSpy SDK** | 0x006A9930–0x006AD700 | 100 | QR1/master server. Call closure: **88% internal, 12% CRT, 0% outward** — textbook 3rd-party lib |
| (post-GameSpy) | 0x006AD700–0x006B0000 | 33 | mixed |
| **TG framework** | 0x006B0000–0x00748480 | 2,653 | TGNetwork, TGBufferStream, TGEvent/Timer, TGL, TGSoundManager/TGMusic (Miles glue), TGSymbolEngine crash handler, TGTRACE, TG UI toolkit (TGPane/TGRootPane/TGDialogWindow/TGConsole). 81% self-contained |
| **Python 1.5.2** | 0x00748480–0x0078CBD0 | 1,097 | Objects+Python core+Parser+Modules (`initcmath` 0x786E20, `initlocale` 0x78B7D0, `initcPickle` 0x78C950 are the LAST Python fns). 89% internal / 8% CRT / **3% into TG band = BC patched Python's import layer** |
| **NetImmerse 3.1** | 0x0078CBD0–0x00851000 | 2,620 | first = `NiRegister_NiListener` 0x78CBD0; last = `NiFactory_NiBezierCylinder` 0x850A30 |
| **MSVC6 CRT + C++ stdlib** | 0x00851000–0x00872000 | 801 | 97% self-contained. iostream (`uflow` 0x8563F1, `_Gninc` 0x856C1E), `__global_unwind2` 0x859378, `_malloc` 0x85B028, `__CxxThrowException@8` 0x85BA2B, `entry` 0x85AC73 |

Totals sum exactly to 18,494.

## CRT is STATIC (no MSVCRT.dll import)
Import table has HeapAlloc/HeapFree/RtlUnwind/GetCPInfo/LCMapString/GetStartupInfoA +
TlsAlloc/InterlockedIncrement/InitializeCriticalSection → **libcmt.lib (/MT)**, MSVC 6.0.
Miles (`_AIL_*`) and Bink (`_Bink*`) are DLL imports — **no Miles/Bink code in the binary**.

## COMDAT contamination caveat
NI/TG C++ inlines and templates are folded into whichever .obj instantiated them FIRST,
so NI code is sprinkled into the game band: e.g. `0x00414540` = `NiPoint3::Set`
(called 190× from NI), `0x00454C90` = `NiTPointerArray::SetSize` (uses NiAlloc/NiFree).
74 distinct such targets are reached from the NI band; ZERO of them are called *only*
by library bands, so band-attribution over-counts "game code" by an unquantified
low-hundreds. NI's allocator itself sits at 0x00717840–0x00718DC0 (inside the TG band) —
CRT, Python and NI all call it.

## Bottom line for a matching decomp
- Must hand-decompile: **game 7,149 + TG 2,653 = 9,802 (53.0%)**
- If NI 3.1 source can't be sourced/matched: **+2,620 → 12,422 (67.2%)**
- Link/regenerate instead: CRT 801, Python 1,097, GameSpy 100, SWIG ~5,180.
