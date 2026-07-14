# Original Source Tree Recovery — stbc.exe (2026-07-14)

Foundational dig for the **matching decompilation** effort. Everything here is from
`/Users/mward/Documents/Projects/bc_dauntless/game/stbc.exe`,
**md5 `214c7978057557d51ba61881e3b4dc8c`, 6,164,543 bytes** — the ONLY stbc.exe on disk.

> ⚠️ Docs cite `size: 6394712` (31 docs) and `size: 6182400` (28 docs). **Both are wrong** for this
> binary. Before a matching decomp starts, the corpus must agree on which exe is canonical.

## The headline facts

| Fact | Value | Evidence |
|---|---|---|
| Project codename | **Utopia** | PDB path; `g_kUtopiaModule`; `UtopiaApp`/`UtopiaModule` SWIG classes |
| Source root | **`C:\Utopia\current\code\`** | PDB path, file off `0x5E1010` |
| PDB | `C:\Utopia\current\code\ReleaseSymbols\stbc.pdb` | Debug dir, CV_INFO_PDB20, sig `0x3CA505B2`, age 3 |
| Build config | **ReleaseSymbols** | PDB dir name |
| Link time | **2002-04-09 21:14:56 UTC** | `TimeDateStamp = 0x3CB359D0` |
| Toolchain | **MSVC 6.0, linker 6.00.8447 (SP5/SP6)** | OptionalHeader linker 6.0; Rich prodid 4 build 8447 |
| MSVC RTTI | **DISABLED (`/GR-`) for all game+NI code** | Only 21 TypeDescriptors, ALL CRT/STL |
| String pooling | **OFF (no `/GF`)** — literals live in writable `.data` | strings at `.data` 0x008D8000+ |
| `assert()` | **compiled out** — ZERO `__FILE__` leakage | exhaustive `\.(cpp|h|c|inl)\0` scan = 0 hits |

## Recovered source filenames — the complete list (it is short)

| String | File off | Note |
|---|---|---|
| `KeyboardBinding.cpp` / `KeyboardBinding.h` | `0x4E4CCE` | In a banner the tool prints into a generated `.py`. **Only real game source filenames in the binary.** |
| `cPickle.c,v 1.63 1999/02/05` | `0x564907` | Python 1.5.2 RCS Id |
| `cStringIO.c,v 2.16 1999/02/08` | `0x565A69` | Python 1.5.2 RCS Id |

**Negative result (important):** there is no `__FILE__`/assert path leakage. TG had a custom assert
(`%s(%i) : Assertion ( %s ) failed...  %s` @ `0x55C854`, "Assert failed!" @ `0x55C7CC`) but it is
`NDEBUG`-dead in the shipped build. **The source tree must be reconstructed structurally, not by grep.**

## THE KEY ARTIFACT — .text is banded by library, in link order

Method: `.data` string literals are per-`.obj` contiguous and objs are laid out in link order, so
mapping each function to the mean address of the string literals it references produces a monotone
staircase. Validated: NI's three copyright banners appear in `.data` in the order
NiAnimation → NiDirect3D → NiMain, and `.text` reproduces exactly that order.

| `.text` range | Component | `.data` string band |
|---|---|---|
| `0x00401000`–`0x005AB000` | **Game (Utopia) core** | `0x008D8000`–`0x008E6000` |
| `0x005AB000`–`0x0074A560` | **SWIG bindings + TG runtime** | `0x00914000`–`0x0095D000` |
| `0x0074A560`–`0x00792000` | **Python 1.5.2** | `0x0095D000`–`0x00976000` |
| `0x00792000`–`0x007BBD00` | **NiAnimation** (NetImmerse 3.1) | `0x00976000`+ |
| `0x007BBD00`–`0x007E6810` | **NiDirect3D** (NetImmerse 3.1) | `0x00976700`+ |
| `0x007E6810`–`0x0086F000` | **NiMain** (NetImmerse 3.1) | `0x009780B8`+ |
| `0x0086F000`–`0x008879F2` | **MSVC CRT** (libc + STL + MASM) | (no string refs) |

Reusable: `.rdata` refs give a second, independent monotone staircase (cleanest in the CRT tail).

## Rich header (FULL parse — earlier partial parses missed half the records)

DanS @ `0x80`, Rich @ `0x100`, key `0xA8F5D212`. **Total 1348 records.**

| prodid | build | count | Attribution |
|---|---|---|---|
| 11 C++ | 8966 | **446** | Game code (Utopia) — TG's compiler |
| 10 C | 8966 | 80 | Python 1.5.2, built by TG in-tree |
| 11 C++ | 8799 | **147** | **NetImmerse 3.1** (≈129 NI classes) — prebuilt by NDL |
| 10 C | 8047 | 209 | MSVC CRT `libc.lib` (tiny one-fn objs) |
| 11 C++ | 8047 | 19 | MSVC STL — **explains why the only 21 RTTI TDs are STL** |
| 14 Masm613 | 7299 | 53 | CRT hand-written asm |
| 12 AliasObj60 | 7291 | 29 | linker alias records |
| 1 Import | 0 | 230 | import thunks (9 DLLs) |
| 4 Linker600 | 8447 | 102 | VC6 SP5/SP6 linker |
| 19 Linker512 | 8034/9049 | 12/7 | librarian records |
| 49 Utc12_2_CPP | 9044 | 4 | — |
| 6 Cvtres | 1735 | 1 | the single `.res` |
| 0 unknown | 0 | 9 | — |

**Real compiland count ≈ 996** (C+C+++MASM+alias). Cross-check: bytes/obj is sane in every band
(game 6.7 KB, NI 6.0 KB, Python 3.7 KB, CRT 0.5 KB).

## Multiple inheritance — EXACTLY 4 classes (this is the big matching-decomp win)

Only **17 adjustor thunks** (`sub ecx, N ; jmp`) exist in the whole 4.4 MB `.text`.

| Secondary vftable | this-adjust | Ctors | 2nd-base ctor |
|---|---|---|---|
| `0x0088B314` | +0x08 | `0x004420D0`, `0x004421F0` | `FUN_00701580` |
| `0x0088BC64` | +0x28 | `0x00478A50`, `0x00478B60`, `0x00479DE0` | `FUN_00701580` |
| `0x0089344C` | +0x108 | `0x005783D0`, `0x00578660` | `FUN_005B95A0` |
| `0x00896454` | +0x20 | `0x006FD140`, `0x00704AD0`, `0x00704B30` | `FUN_00701580` |

- The shared mixin is **`FUN_00701580`** — a 0x10-byte class `{vtable 0x008967C0, count=0, cap=1, NiAlloc(4) array}`.
  Almost certainly **TGEventHandlerObject** (growable handler list). 7 callers total.
- All 4 use **plain non-virtual MI** (constant `sub ecx`; virtual bases would need vtordisp thunks).
- **No virtual inheritance anywhere in game/NI code.**
- 138 ctors write vtables at ≥2 `this`-offsets, but those are **composition** (embedded member objects),
  not MI. Composition vs MI-without-override are **byte-identical** in MSVC6 output — so outside these
  4 classes the decomp team can choose freely.

## Third-party versions pinned

- **NetImmerse 3.1** — NiMain / NiDirect3D / NiAnimation, "Copyright 2000 Numerical Design, Ltd.",
  NIF format v3.1 (`0x575ED4`, `0x5766D8`, `0x578090`)
- **Python 1.5.2** — literal `1.5.2` @ `0x575B08`; cPickle 1.63, cStringIO 2.16
- **Miles Sound System** — `mss32.dll` (import only)
- **Bink** — `binkw32.dll` (import only)
- **GameSpy QR SDK** — `\gamename\%s\gamever\%s\location\%d`, `\queryid\1.1\`
- DirectDraw 7 / DINPUT / WSOCK32 / WINMM / COMCTL32

## Dead ends — do not repeat

- **Grepping for `.cpp` / `assert` paths is a dead end.** Asserts are `NDEBUG`-stripped; the exhaustive
  NUL-terminated-extension scan returns exactly zero. Don't re-run it.
- **MSVC RTTI is a dead end for the class graph** (`/GR-`). The 670-class catalog comes from
  NiRTTI + TG name strings + SWIG tables, NOT MSVC RTTI. Use the SWIG PyMethodDef tables instead —
  they give class → method → vtable slot with zero inference.
- Naive per-function `.data`-ref monotonicity is ~45% noise. It only works at **library** granularity
  (or with a proper changepoint segmentation); the staircase merges objs and is a **lower bound**
  (66 segments recovered vs ~996 real objs).

## Left on the table

- Per-`.obj` segmentation inside a band (needs a better changepoint estimator than the greedy staircase).
- Naming the 4 MI classes (identify `FUN_00701580`'s class from the SWIG table / TG name strings).
- `stbc.pdb` may exist in the wild — the "ReleaseSymbols" config means TG *shipped symbols internally*.
  Worth hunting; it would hand us the entire source tree for free.
