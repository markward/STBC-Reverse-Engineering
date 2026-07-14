---
name: utopiaapp-singleton-and-clock
description: 0x009A09D0 is the UtopiaApp singleton (NOT a "Clock object", NOT plain NiApplication). Full 3-level ctor chain, sizeof 0xBC, and the real time-field map.
metadata:
  type: project
---

# 0x009A09D0 = the UtopiaApp singleton

**CLAUDE.md's old row `| 0x009a09d0 | Clock object ptr (+0x90=gameTime, +0x54=frameTime) |` was
half wrong.** There is no "Clock object". The pointer is the game's Application singleton.

## Proof chain (all byte-level, PE + Ghidra)
- `swig_UtopiaApp_GetApp` @ **0x005EB6B0** → `SWIG_NewPointerObj(DAT_009a09d0, <UtopiaApp swig type>)`.
  That is a one-line, unambiguous identity proof.
- `swig_new_UtopiaApp` @ **0x005EB2E0** → `NiAlloc(0xBC)` then `FUN_00437FB0`. **sizeof(UtopiaApp) = 0xBC**,
  which exactly covers every offset ever observed on this pointer (last dword +0xB8).

## Ctor chain (3 levels, single inheritance)
| Addr | Class | vtable | Notes |
|---|---|---|---|
| 0x007B7180 | `NiApplication` | 0x008988D4 | **publishes the singleton: `DAT_009A09D0 = this`** |
| 0x006CD790 | mid class (TG app layer) | 0x00895B8C | reads `UI Preferences` from the ini; sets renderer type at +0x28 |
| 0x00437FB0 | **`UtopiaApp`** | 0x00889A98 | called by `swig_new_UtopiaApp` |

Ghidra drops `this` on the `NiApplication_ctor(...)` call inside 0x006CD790 — standard.

## Field map (verified)
NiApplication base part:
- `+0x28` renderer type (0=D3D 1=OpenGL 2=software 3=other)
- **`+0x54` realTime** (float, accumulated real seconds) — `UtopiaModule.GetRealTime()` returns exactly this
- `+0x58` lastTime (init −1.0f), `+0x5C` **real frame delta**, `+0x60` accum, `+0x64` frameCount (init −1)
- `+0x74` **min frame interval** (sec/frame). `swig_UtopiaApp_SetFrameRate` writes `1.0f/fps` here;
  UtopiaApp ctor sets `0x3C888889` = 1/60

UtopiaApp derived part (all init'd in 0x00437FB0 / 0x006CD790):
- `+0x8C` pause state (`IsGamePaused` = `state==2 || state==3`)
- **`+0x90` gameTime** (float) — `UtopiaModule.Get/SetGameTime`. **89 reads in the corpus, the single most-read field**
- `+0x94` game frame delta, clamped by `+0x9C`
- `+0x9C` max game frame delta / "time rate" (`SetTimeRate`; ctor = 0.25f)
- `+0xA0` time scale (`SetTimeScale`; ctor = 1.0f)
- `+0xA8`/`+0xAC` screen width/height; `+0x34` bit depth

## Do NOT confuse with UtopiaModule
`UtopiaModule` is a **different object**, the static global at **0x0097FA00** (`+0x78` = TGWinsockNetwork*,
`+0x8A` = IsHost — matches the CLAUDE.md flag table). Proof: `swig_UtopiaModule_IsHost` reads `self+0x8A`
and `swig_UtopiaModule_GetNetwork` reads `self+0x78`, but `swig_UtopiaModule_GetGameTime/SetGameTime/
GetRealTime/IsGamePaused/SetTimeRate` **ignore `self`** and go straight to `DAT_009A09D0 + 0x90/0x54/0x8C/0x9C`.
Those UtopiaModule methods are thin forwarders onto the UtopiaApp singleton.

## Corrected CLAUDE.md row
`| 0x009a09d0 | UtopiaApp singleton ptr (sizeof 0xBC; +0x90=gameTime, +0x94=game frame delta, +0x54=realTime, +0x5c=real frame delta, +0x74=min frame interval). Derives from NiApplication (base ctor 0x007B7180 publishes it). NOT a separate "Clock object". |`
