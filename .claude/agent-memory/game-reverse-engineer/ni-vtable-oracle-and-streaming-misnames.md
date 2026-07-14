# NI class→vtable oracle, and the DB-wide streaming mis-name (2026-07-14, slice S6)

## The oracle: recover EVERY NetImmerse class's vtable without trusting a single symbol

NetImmerse emits `GetRTTI()` as a 6-byte stub **`B8 <&ms_RTTI> C3`** in **vtable slot 0** of every
NI class. `NiRTTI` layout is `{const char* name; NiRTTI* parent;}`.

`ms_RTTI` is **constructed at runtime** by a static initializer, so its name pointer is *garbage in
the file image* — you cannot read class names straight out of `.data`. Recover them from the ctor
call pattern in `.text`:

```
push <"NiFoo" strptr>        ; 68 xx xx xx xx
mov  ecx, <&ms_RTTI>         ; B9 xx xx xx xx      (within ~20 bytes)
call NiRTTI::NiRTTI
```

Pipeline (all offline, capstone+pefile on the PE — no Ghidra needed):
1. regex `\x68(....)` where the target is a `Ni*` string, then find `\xb9(....)` within 20 bytes
   → **map ms_RTTI addr → class name**. Yields **119 classes** in stbc.exe.
2. regex `\xb8(....)\xc3` where the imm is a known ms_RTTI → **GetRTTI stubs** (123 found).
3. scan `.rdata` for each stub address as a dword → that position **is vtable slot 0**.
   → **101 NI vtables** located, class-labelled.

Verified independently: `NiParticleSystemController::TargetIsRequiredType` (0x007B3BA0) calls
`target->vtable[0]()` then walks `->parent` at `+0x04`. Confirms slot 0 = GetRTTI and the NiRTTI layout.

### Two traps that will silently ruin this
- **NI vtables are contiguous in `.rdata` with no padding.** You cannot delimit them by scanning
  for gaps/runs — adjacent vtables merge into one giant run. Bound each by the next *known class*
  vtable start.
- **NI vtables are NOT confined to 0x898000+.** `NiBillboardNode`'s vtable is at **0x0088CD48**,
  interleaved among game-class vtables. Any address-window filter loses classes.
- The **derived ctor is inlined into the `NiFactory_*` function**; the factory's `call` goes to the
  *base* ctor. The most-derived vtable is stored by a `mov [reg], <vt>` **inside the factory**.
  `sizeof` = the `NiAlloc` (0x00718CB0) argument in the factory.

## Confirmed NiObject base vtable slot map

| Slot | +off | Method |
|---|---|---|
| 0 | 0x00 | GetRTTI (`B8 <&ms_RTTI> C3`) |
| 1 | 0x04 | CreateClone |
| 2 | 0x08 | ProcessClone |
| 3 | 0x0C | post-link/copy hook |
| 4 | 0x10 | **LoadBinary** |
| 5 | 0x14 | LinkObject |
| 6 | 0x18 | RegisterStreamables |
| 7 | 0x1C | **SaveBinary** |
| 8 | 0x20 | IsEqual |
| 9 | 0x24 | AddViewerStrings |
| 10 | 0x28 | scalar deleting dtor |
| 11 | 0x2C | no-op default (0x0040DA50 = bare `ret`) |

## ⚠ DB-WIDE MIS-NAME: `*_RegisterStreamables` is actually `LoadBinary`

**Every** NI class has vtable slot 4 named `<Class>_RegisterStreamables` in the Ghidra DB.
**Slot 4 is `LoadBinary`.** The names for slots 4/5/6 are a **3-way rotation** of the truth.

Proof is byte-level, not inference:
- `NiStream` holds the **read** stream at `+0x40`, the **write** stream at `+0x44`.
- `NiBinaryStream::Read` = vtable `+0x08`; `Write` = vtable `+0x0C`.
- `NiGravity` slot 4 (0x0079ED90) does `stream[+0x40]->vtable[+0x08](dst,4)` — **reads**.
- `NiGravity` slot 7 (0x0079EE30) does `stream[+0x44]->vtable[+0x0C](src,4)` — **writes**.
- Probe across 11 classes: slot 4 → read stream, slot 7 → write stream in **10/11**.

Affected DB names: `_RegisterStreamables` **34**, `_LoadBinary` **24**, `_LinkObject` **23**.
(`_SaveBinary`, `_IsEqual`, `_AddViewerStrings` are correct.)

## ⚠ Class prefixes in this DB are unreliable (sibling / ICF misattribution)

The bulk namer attributed shared and ICF-folded bodies to whichever class it saw first.
A `<Class>_` prefix means only "appears in at least one vtable of a class with that name".
Verified examples: `NiEnvMappedTriShape_AddViewerStrings` (0x007F3320) is really
**NiTriShape**'s; `NiTriStrips_Display` (0x007F0090) is not a Display at all but
**PurgeRendererData**; NiTriShapeData's slots carry `NiEnvMappedTriShapeData_*` names.

**Class-name oracle when in doubt:** slot 9 (`AddViewerStrings`) reads the class's own `ms_RTTI` —
read that immediate and resolve it through the ms_RTTI→name map above.

## Renderer seam (open)

`NiGeometry + 0xE0` = cached **renderer-side** data object. Released by
`NiTriBasedGeom_PurgeRendererData` @ **0x007F0090** (vtable slot 24), which calls the object's
**vtable slot 0 with arg 1** — a deleting dtor at slot 0 means it is a plain MSVC class, *not* an
NiObject (NiObject's dtor is slot 10). **Nothing found that WRITES `+0xE0`** — a full `.text` scan
for `mov dword [reg+0xE0], reg` yields 5 sites, none in geometry/renderer code. Finding the writer
gives the draw/submit path.

Caution: the "D3D backend" window 0x7CB000–0x7D8000 is **not purely D3D** — NiTriShape's own base
slots 3/22/25 (0x007DD3F0 / 0x007DD230 / 0x007DC5F0) live inside it. Do not use an address window
to decide "is this renderer code".

## Reference sources — actual state on this machine

- `engine/gamebyro-1.2-source/`, `engine/nif.xml`, `engine/mwse/` **do not exist** in the checkout;
  `engine/` holds only `readme.md` (an archive.org URL).
- **nif.xml is at `/Users/mward/Documents/Projects/nifxml/nif.xml`** — full V3.1 coverage, excellent
  for LoadBinary/SaveBinary field order. Confirmed NiGravity field-for-field.
- `/Users/mward/Downloads/Gamebryo 1.2 Source.rar` **cannot be extracted here**: `7z` reports
  `Unsupported Method` on the compressed members. Only *stored* members come out, so a partial
  extraction looks like it worked but leaves **0-byte headers**. Needs a real `unrar`.
  The BC-relevant classes live in **`CoreLibs/NiOldParticle/`** — BC ships the *old* particle system.
- The shared scratchpad is used by sibling agents concurrently — **namespace your files**
  (another slice clobbered my `peutil.py` mid-run).
