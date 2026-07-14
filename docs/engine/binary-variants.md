> [docs](../README.md) / [engine](README.md) / binary-variants.md

---
title: stbc.exe Binary Variants
type: reference
audience: re-engineer
validated: 2026-07-14
status: partial — taxonomy from project owner; only the demo build is fingerprinted on this machine
---

# stbc.exe Binary Variants

**Five distinct `stbc.exe` builds are in circulation**, and they get mixed together freely in mods,
forum posts, tutorials, and RE writeups. Because every address in this repo is absolute
(`base 0x00400000`), citing an offset without saying *which build* is a latent error. This page exists
so docs can point here instead of each inventing a `size:` field.

## The five builds

| # | Build | Notes |
|---|---|---|
| 1 | **Demo (v1.0)** | Freely distributed demo. Smaller feature set |
| 2 | **Retail CD (v1.0)** | Original disc release |
| 3 | **Retail CD (v1.1)** | The v1.1 patch applied. **← the build this project targets** |
| 4 | **Retail CD (v1.1), cracked** | v1.1 with the CD check removed (no-disc play). Same logic, patched loader |
| 5 | **GOG.com digital (v1.2?)** | Modern 202x digital re-release. Version number unconfirmed |

You will see all five referenced in the wild. Treat any address from an outside source as
**build-unqualified until proven otherwise.**

## What is actually on this machine

| Path | Size (bytes) | MD5 | Build |
|---|---|---|---|
| `stbcdemo/stbc.exe` | 6,168,647 | `127cc1cae1169300b600fcaf01730187` | **#1 — Demo (v1.0)** |
| `game/server/stbc.exe` | *(absent)* | — | expected **#3** |
| `game/client/stbc.exe` | *(absent)* | — | expected **#3** |

`game/server/` and `game/client/` are gitignored and **unpopulated in this checkout**, so the retail
binary the project actually runs against cannot be fingerprinted here.

## Which build is the decompiled corpus?

**Believed to be #3 (Retail CD v1.1)** — per the project owner. It is *not* the demo: the demo on disk
is 6,168,647 bytes, which matches neither size claimed anywhere in `docs/`.

This is **not independently verified in this checkout**, because the binary is absent. Treat it as an
owner-asserted fact, not a byte-anchored one.

## The conflicting `size:` fields — do not trust them

Docs in this repo carry **two different sizes** for `stbc.exe`, roughly evenly split:

| Claimed size | Appears in |
|---|---|
| `6394712` | ~32 doc frontmatter blocks |
| `6182400` | ~28 doc frontmatter blocks |

**Neither has been verified against a binary in this checkout, and at most one can be right.** They were
propagated by copy-paste through the v5 frontmatter template, not measured. `bridge-character-system.md`
already flagged the discrepancy independently (comparing against the demo, which is a third number
again).

**Guidance:**

- Do **not** add a `size:` field to new docs unless you have measured the binary you actually used.
- Do **not** "fix" an existing `size:` by copying the other value — that just launders a guess.
- When it matters, cite the build by **name** (`Retail CD v1.1`) and link here.

## Why this bites

The v1.0 → v1.1 patch changed code. An address valid in one build is not guaranteed valid in another,
and a function that exists in retail may be absent or relocated in the demo. Most of this repo's RE was
done against a single build and is self-consistent *within* that build — the risk is in **importing**
an address from an outside source, or in someone later re-deriving offsets against a different exe and
concluding the docs are wrong when they are merely build-mismatched.

## Open

- **Fingerprint the retail v1.1 binary** (size + MD5) once a populated `game/` install is available,
  and record it above. That single measurement retires the `6394712` vs `6182400` question for good.
- Confirm the GOG build's actual version number.
