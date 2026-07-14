# Project *Utopia* — Matching Decompilation of Star Trek: Bridge Commander

**Status:** Design approved 2026-07-14. Awaiting implementation plan.
**Goal:** Recover C/C++ source for `stbc.exe` that recompiles under MSVC 6 to byte-identical machine code, function by function.

The codename is the original one. The PE debug directory still carries
`C:\Utopia\current\code\ReleaseSymbols\stbc.pdb`, which is also why the binary
is full of `UtopiaModule`, `g_kUtopiaModule`, and `"Saving Utopia time, %f"`.

---

## 1. Why matching, and not "just make it compile"

Two projects were on the table:

- **Matching decompilation** — source that compiles to byte-identical code.
- **Functional recompilation** — source that compiles and runs; exact bytes not required.

We chose matching. The reason is not purity, it is **the oracle**.

Ghidra's C output is confidently wrong in a hundred subtle ways: invented locals,
wrong struct offsets, mangled calling conventions, phantom casts. In a functional
recompile there is no way to *detect* any of that — you would be debugging a 6 MB
game by feel, with 698,000 lines of decompiler output as your only guide. Every
project that has taken that road has stalled.

A matching decomp gets a hard, mechanical answer to "is this function correct?"
for every one of ~11,000 functions. It costs more per function and it *terminates*.

We also get the functional recompile for free as a by-product, so nothing is lost.

---

## 2. The target, pinned

| | |
|---|---|
| File | `stbc.exe` |
| Size | 6,164,543 bytes |
| MD5 | `214c7978057557d51ba61881e3b4dc8c` |
| Linked | 2002-04-09 21:14:56 UTC |
| Toolchain | MSVC 6.0 SP5/SP6 (linker 6.00.8447) |
| Architecture | x86-32, image base `0x400000`, 5 sections |

### 2.1 Binary provenance — a known, bounded risk

Three variants of `stbc.exe` exist in the wild: retail original, a no-CD patched
build, and the GOG.com release. **We do not have the retail original**, and the
sizes cited throughout `docs/` (`6394712`, `6182400`) match *neither* each other
nor the binary on disk. The docs are wrong; the binary is the ground truth.

We proceed anyway, because the risk is bounded:

- A no-CD patch of this era is a handful of bytes inside a single CD-check function.
- reccmp scores **per function**, so a patched function cannot contaminate its neighbours.
- Patched functions self-announce: they will be the only ones that refuse to match
  for no structural reason. We flag and exclude them when they surface.

The PE checksum test is **inconclusive**, not clean: the stored checksum is
`0x00000000`, meaning the linker never set it (normal for EXEs). It is not evidence
of tampering, and it is not evidence of integrity. What we *can* say is that the file
ends with 63 trailing bytes that are exactly the `CV_INFO_PDB20` debug record — no
appended loader, no packer, no injected section. Structurally it is clean VC6 output.

**Decision:** pin `214c7978…` in the project config. If a pristine retail binary
surfaces, re-scoring against it is a one-line config change.

### 2.2 Recovered build flags

Each of these is a project-killer if wrong.

| Flag | Value | Evidence |
|---|---|---|
| CRT linkage | `/MT` (static) | No `MSVCRT.dll` import; `HeapAlloc`/`RtlUnwind`/`TlsAlloc` import pattern; `libcmt` anchors (`_malloc` `0x0085B028`) |
| **RTTI** | **`/GR-` (OFF)** | Only 21 `_TypeDescriptor`s exist, all CRT/STL. **Vtables therefore have no `-4` Complete Object Locator.** Building with `/GR` shifts every vtable by 4 bytes and nothing in the game matches. |
| Optimization | `/O2` (implies `/Ob2 /Oi /Og`) | Observed inlining of NI templates and math ops |
| String pooling | **no `/GF`** | String literals live in **writable `.data`**, contiguous per-`.obj`, in link order. This is what makes §5 possible. |
| Exceptions | `/GX` — **per-TU, must verify** | `TGStreamException` uses real `throw`/`catch`; `19_exception_unwind.c` exists. But NI libs may have been built `/GX-`. Prolog bytes differ. Do not assume one global setting. |

---

## 3. Scope

Ghidra's DB holds 23,188 entries. **18,494 are real functions**; the other 4,695 are
artifacts (`Unwind@`, `Catch@`, `switchD`, `j_`, thunks) and are not functions at all.

| Bucket | Fns | % | Disposition |
|---|---|---|---|
| **Game code proper** | **7,149** | 38.7% | **Hand-decompile** |
| **TG\* framework** | **2,653** | 14.3% | **Hand-decompile** |
| NetImmerse 3.1 | 2,620 | 14.2% | ~40% hand, ~60% adapted from Gamebryo 1.2 |
| SWIG 1.x wrappers | 4,074 | 22.0% | Regenerate from reconstructed `.i` files |
| ↳ SWIG cast thunks + init (Ghidra missed) | ~1,107 | — | Regenerate |
| Python 1.5.2 | 1,097 | 5.9% | Upstream source **+ BC's patches** (see §7.3) |
| MSVC 6 CRT | 801 | 4.3% | Link `libcmt.lib`. Never decompile. |
| GameSpy QR SDK | 100 | 0.5% | Obtainable |
| Unclassified | ~0 | — | — |

**Bottom line: ~11,000 functions of genuine hand-decompilation** (9,802 game+TG, plus
NetImmerse's hard ~1,000–1,800). Another ~1,600 are adaptable from Gamebryo. The
remaining ~7,200 are linked, regenerated, or obtained.

This is large but **finite**, and — critically — it is ~11,000 *independent* units.
That is the shape that parallelises.

> **CORRECTED SCOPE (2026-07-14, Phase 0 Task 5 — measured, not estimated).** The
> figures above were derived from the 18,494-function Ghidra export, which **omits
> the vtable-only virtuals** Ghidra never promoted (it follows CALLs; virtuals are
> reached only through vtable slots). The `.reloc`-anchored vtable pass recovered
> **3,857** such functions, so the **true corpus is 22,351 functions**, and the
> per-bucket "we owe" counts rise accordingly:
>
> | Bucket | export-only | + vtable-only | disposition |
> |---|---|---|---|
> | game | 7,103 | **9,361** | hand-decompile |
> | tg | 2,679 | **3,355** | hand-decompile |
> | netimmerse | 2,618 | **3,441** | ~60% hand, rest from Gb 1.2 |
>
> **True hand-decompilation scope ≈ 14,800 functions** (game+TG 12,716 + ~60% of
> NI's 3,441), not ~11,000. The vtable-only virtuals concentrate in the polymorphic
> game and NI class hierarchies, which is why they land where they do. The project
> is correspondingly larger but the shape is unchanged: still finite, still
> independent units. Note these 3,857 have **no decompiled body** yet — before the
> grind can touch them, `tools/ghidra_recover_vtable_functions.py` must be run with
> `DRY_RUN=False` and `reference/decompiled/` re-exported (a Phase 2 prerequisite,
> not a Phase 0 blocker).

### 3.1 Corrections to existing project docs

Two claims currently in `CLAUDE.md` are false and would have poisoned the decomp:

1. **"MWSE NI 4.0.0.2 headers have identical struct sizes to NI 3.1."** They do not.
   NI 4.0 deleted three V3.1-only fields (`Velocity`, `Has Bounding Volume`,
   `Bounding Volume`). MWSE matches only at the two classes that lost nothing:

   | Class | NI 3.1 (real) | MWSE 4.0 | |
   |---|---|---|---|
   | NiObject | 0x08 | 0x08 | match |
   | NiObjectNET | 0x14 | 0x14 | match |
   | NiAVObject | **0xC8** | 0x90 | **+0x38** |
   | NiNode | **0xE8** | 0xB0 | **+0x38** |

   A decomp built on that assumption fails at the second class and poisons every descendant.

2. **The `reference/decompiled/NN_*.c` filenames are fictional.** They are fixed
   address slices with aspirational names. `07_audio_input.c` is mostly SWIG wrappers;
   `14_gamespy.c` is mostly TG serialization. Do not use them as a semantic index.

Also note: `engine/**` is gitignored. The Gamebryo 1.2 source is **not in a fresh
clone** — `engine/readme.md` is a one-line archive.org pointer.

---

## 4. The harness

[reccmp](https://github.com/isledecomp/reccmp) — the toolchain from the LEGO Island
decomp, now used by Peggle Deluxe and Colin McRae Rally 2.0. It targets exactly our
class of binary: 32-bit x86, old MSVC.

You annotate each function with its original address:

```c
// FUNCTION: STBC 0x005afd70
void Ship::ApplyDamageAtPoint(const NiPoint3& pt, float dmg) { ... }
```

reccmp compiles the tree, reads our build's PDB, and diffs *that function's* machine
code against the same address in the real binary, scoring 0–100%. It also validates
vtables (`reccmp-vtable`), global data (`reccmp-datacmp`), and stack layout
(`reccmp-stackcmp`), and emits per-function accuracy plus an aggregate progress number.

Three consequences shape the entire project:

1. **Functions need no coordination.** Each is a self-contained unit labelled with an
   address. A thousand functions is a thousand independent agent tasks.
2. **Progress is measurable from an empty repo.** The game does not need to link, let
   alone run, to know we are at 3% or 40%.
3. **The oracle is objective.** No "looks right to me."

---

## 5. Link order — the problem most decomps discover too late

In MSVC, `.text` is laid out one `.obj` at a time, in source order. That means the
original **link order is part of the answer**, not an implementation detail.

It bites hardest via **COMDAT folding**. Observe:

- `NiObject::GetRTTI` sits at **`0x00458770`** — in the *game* address band.
- `NiObject`'s constructor sits at **`0x007d87a0`** — 3.5 MB away, in the NI band.

The NiRTTI macro defines `GetRTTI` *inline in a header*, so it is emitted as a COMDAT
in every translation unit that includes it, and the linker keeps whichever copy came
first in link order — which happened to be a game `.obj`. **The address of any
header-inline virtual is determined by link order, not by which `.cpp` we put it in.**

Relatedly, the slot-11 no-op at `0x0040da50` (a single `C3`) is *shared* by NiObject,
NiObjectNET, NiAVObject and NiNode — identical-COMDAT folding. Identical empty bodies
collapse to one address and cannot be uniquely attributed.

### 5.1 Why we can actually solve this

The binary was built **without `/GF`**. String literals therefore live in writable
`.data`, contiguous per-`.obj`, laid out in link order. Mapping each function to the
mean `.data` address of the string literals it references produces a **monotone
staircase across the entire 4.75 MB of `.text`** — verified, with no interleaving.

It validates independently: NetImmerse's three copyright banners appear in `.data` in
the order NiAnimation → NiDirect3D → NiMain, and `.text` reproduces *exactly* that order.

Current state: a greedy segmentation recovers **66 segments** against ~996 real objects.
That is a reliable *library* partition, not yet a per-`.obj` partition — cross-`.obj`
string references merge blocks. Getting to per-`.obj` needs a proper changepoint
estimator over the joint (`.data` string, `.rdata` const) signal. **This is tractable
and it is Phase 0's highest-value engineering task.**

### 5.2 The module map (established)

| `.text` range | Component |
|---|---|
| `0x00401000`–`0x005AB000` | Game (Utopia) core |
| `0x005AB000`–`0x0074A560` | SWIG bindings + TG runtime |
| `0x0074A560`–`0x00792000` | Python 1.5.2 |
| `0x00792000`–`0x007BBD00` | NiAnimation |
| `0x007BBD00`–`0x007E6810` | NiDirect3D |
| `0x007E6810`–`0x0086F000` | NiMain |
| `0x0086F000`–`0x008879F2` | MSVC CRT (libc + STL + MASM) |

### 5.3 The `.obj` budget

Full Rich-header parse (1,348 records) gives **~996 compilands**:

| prodid | build | count | Attribution |
|---|---|---|---|
| 11 C++ | 8966 | **446** | **Game code (Utopia)** |
| 10 C | 8966 | **80** | **Python 1.5.2, built in-tree by TG** |
| 11 C++ | 8799 | 147 | NetImmerse 3.1 (≈129 NI classes + support) |
| 10 C | 8047 | 209 | MSVC CRT `libc.lib` |
| 11 C++ | 8047 | 19 | MSVC STL |
| 14 MASM 6.13 | 7299 | 53 | CRT hand-written asm |
| others | — | 141 | linker/librarian/import/res records |

**~526 objects are the game itself.** That is our source-file budget.

Corroboration: the 19 STL objects at build 8047 are exactly why the only MSVC RTTI in
the binary is 21 STL type descriptors — Microsoft ships STL with `/GR`, TG built
everything else `/GR-`.

---

## 6. Architecture — four layers, strictly bottom-up

### L0 — Harness
reccmp config, MSVC 6 build files, and a **function inventory database**:
`address → bucket → obj → class → owner → status → match %`. Every other layer
reports into it. The aggregate match % is the project's single progress number.

### L1 — Foundation inlines *(first vertical slice)*
`NiRefObject` refcounting · smart pointers · class-scoped `operator new`/`NiAlloc` ·
`NiPoint3`/`NiMatrix3`/`NiTransform` · `NiTArray`.

These are inlined at *thousands* of call sites. `NiAlloc` alone appears ~3,900 times
across the corpus. Specific traps:

- **Ref-count assignment is inc-before-dec**, with no self-assignment guard:
  ```cpp
  if (pkObject)   pkObject->IncRefCount();
  if (m_pkObject) m_pkObject->DecRefCount();
  m_pkObject = pkObject;
  ```
  Reverse the order, or add a `this != &other` check that was never there, and
  thousands of sites mismatch at once.
- **`operator new` is class-scoped and routes to `NiAlloc`.** Factories compile to
  `push 0xE8; call NiAlloc` (the NiNode factory, literal size). Let `new` route to the
  CRT and *every construction site in the binary* mismatches.
- **MSVC 6 has no reliable NRVO.** Returning `NiPoint3` by value produces a hidden
  return-slot pointer and a copy. That copy is *in the original binary*. Do not "clean it up."
- **x87 80-bit intermediates make expression association observable.** `a*b + c*d` and
  `c*d + a*b` emit different instruction order. Transcribe in source order; never reassociate.

### L2 — Class skeletons
Vtable-ordered class declarations, **generated, not hand-written**. The SWIG
`PyMethodDef` tables give class → method → slot with zero inference, and we have the
vtables.

**Virtual declaration order must come from the binary, never from Gamebryo's headers.**
The NI 3.1 vtable is a *permutation* of Gamebryo 1.2's — `GetRTTI` is slot 0 in BC but
slot 1 in Gb; the destructor is slot 10 in BC but slot 0 in Gb. In MSVC, vtable slot
order *is* virtual declaration order. `#include` your way to a vtable and the engine
silently diverges at `NiObject`, slot 0, and every class inherits the error.

> **Gamebryo 1.2 is a semantics oracle, not a code donor.** Use it for names, member
> sets, and algorithm shape. Take every layout and ordering decision from the binary.

### L3 — The grind
~11,000 independent functions. Agent-parallel, reccmp-scored.

---

## 7. Findings that materially reduce or shape the work

### 7.1 Multiple inheritance is almost absent — a major win
The entire 4.4 MB `.text` contains **17 adjustor thunks** (`sub ecx, N ; jmp`), all
referenced from secondary vftables, resolving to **exactly 4 classes using MI**.

All 17 are *constant-displacement* thunks. Virtual bases would require `vtordisp`
thunks that load the displacement from memory. **There is no virtual inheritance
anywhere in the game or the engine.** That removes the single worst matching-decomp landmine.

Better still: **outside those 4 classes, MI-without-override and plain composition emit
byte-identical MSVC 6 output.** So sub-objects may be modelled either way, freely. Only
these 4 must be true MI (three of them share one mixin, near-certainly `TGEventHandlerObject`).

### 7.2 File names are recoverable; directories are not
`assert()` is compiled out (`NDEBUG`). An exhaustive scan for strings ending in
`.cpp/.c/.h/.hpp/.inl` returns **exactly zero** hits. The original directory tree
**cannot be recovered from the binary** and we will not fabricate one.

However, one surviving string — `"Please check KeyboardBinding.cpp or KeyboardBinding.h
if there is a problem"` — establishes that TG used **one class per `.cpp`/`.h` pair,
named after the class**. With ~526 game objects and ~420 catalogued game classes, that
convention very nearly closes the gap: file *names* derive from class names.

### 7.3 Python 1.5.2 is not a drop-in
3% of the Python band's calls go *into* the TG band. BC patched Python's import
machinery (`TG_ImportModule` `0x006F7D90`) and its allocator (~150 calls into
`0x00718D60`/`0x00718DA0`/`0x00718DC0`). Budget "upstream source **plus** BC's patches."

### 7.4 Ghidra missed 64 KB of real code
`0x00648000`–`0x00658000` contains **zero Ghidra functions** but is real code: 1,102
identity thunks (`mov eax,[esp+4]; ret` — the C++ pointer-adjustment thunks behind
SWIG's `Cast` methods) plus a 46 KB generated global-table initializer. Nothing `CALL`s
them via `E8` and no pointer targets them, which is why auto-analysis never made
functions. It is all generated binding code, so it costs nothing — but it is a live
reminder that **Ghidra's "not present" is not evidence of absence.**

### 7.5 The asymmetric bet: hunt for `stbc.pdb`
The build config was literally named **`ReleaseSymbols`**. TG produced a PDB. If it
survived anywhere — a demo, a beta, a patch installer, a leaked SDK, the modding scene
— it hands us function names, exact function boundaries, struct layouts, and source
file names with line numbers. **It would obsolete most of §5 and much of L2.**

Cheap to attempt, enormous if it lands. Runs in parallel with everything else.

---

## 8. Phasing

### Phase 0 — this week (no compiler required)
1. **PDB hunt** (parallel, cheap, asymmetric)
2. Repo scaffold: `reccmp-project.yml`, MSVC 6 build files, annotation conventions
3. **Link-order reconstruction** — changepoint estimator, 66 segments → ~526 objects
4. **Foundation headers** (L1) written and argued against the disassembly by hand
5. Class-header generator (L2) from SWIG `PyMethodDef` tables + vtables
6. Function inventory DB, seeded from the triage
7. Fix the false claims in `CLAUDE.md` (§3.1)

Phase 0 deliberately produces **zero decompiled game functions**. It produces the
infrastructure that makes the following ~11,000 converge instead of thrash. This trade
is explicitly accepted.

### Phase 1 — day 1 on the Windows box: close the loop
Install MSVC 6 → build → reccmp runs → **drive the L1 foundation inlines to 100%.**

**This is a hard gate.** If L1 does not match, we stop and fix it, because nothing
above it can match either. Finding that in week 2 costs days; finding it in month 6
costs the project.

### Phase 2 — the grind
Agent fleet over the function inventory, reccmp-scored, aggregate % as the progress number.

---

## 9. Risks

| Risk | Severity | Mitigation |
|---|---|---|
| **Link order / COMDAT placement** | **High** | The hardest structural problem. §5.1 staircase is the attack. Accept that some header-inline virtuals may be unplaceable until link order is nailed. |
| Binary provenance (no-CD patch) | Low | Bounded to 1–3 functions; they self-announce. §2.1. |
| MSVC 6 acquisition + Wine/Windows setup | Medium | Windows machine arrives week of 2026-07-20. Blocking for Phase 1 only. |
| NI 3.1 has no public source | Medium | Gb 1.2 cuts *comprehension* time ~40–50%; it does **not** cut byte-matching iteration time. Budget accordingly. |
| SWIG codegen matching | Medium | Codegen problem, not RE. `tools/abi_export/` already holds 3,976 signatures + the 630-class graph needed to rebuild the `.i` files. |
| Per-TU `/GX` variance | Medium | Verify per translation unit; do not assume a global flag. |

---

## 10. Definition of done

`reccmp` reports **100% aggregate match** across all non-excluded functions, and the
resulting `stbc.exe` is byte-identical to `214c7978…` modulo the enumerated no-CD
exclusion list.

Intermediate milestones are simply the aggregate percentage. It only goes up.
