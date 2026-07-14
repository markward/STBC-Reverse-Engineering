# SensorSubsystem event layer (audited 2026-07-14, byte-verified from stbc.exe)

**The whole sensor contact system is PLAYER-CENTRIC and client-side.** Only the *local player's*
SensorSubsystem (`ShipClass+0x2C8`) ever has sensor event handlers bound or a scan timer scheduled.
On a dedicated server with no local player ship, none of it runs. Not replicated.

## Globals
| Addr | What |
|---|---|
| `0x0098C000` | the sensor **contact-tracking singleton** (~0x68 bytes; ctor `0x005683A0`). `+0x60` = current player's SensorSubsystem\*. `+0x64` = "sensors-were-dead" byte. Two contact lists: near-proximity at `+0x30..+0x40`, far-proximity at `+0x48..+0x58`; pending-identify list at `+0x1C/+0x20` |
| `0x0098C0B0` | SensorSubsystem's **static class-level event-handler map** (its getter is `0x00566E10: mov eax,0x98c0b0; ret`, a vtable slot). Init flag byte at `0x0098BF6C` |
| `0x0097F838` | event-manager sub-object: handler-name→fn registry + pending-event canceller (`0x006DE420`) |
| `0x0097F864` | event-manager handler table: `0x006DB380` = AddHandler, `0x006DB530` = RemoveHandler |
| `0x0097F898` | timed-event queue: `0x006DC3F0` = enqueue |
| `0x008E50F4` | **1.0f** — the periodic-rescan interval (only 2 xrefs: `0x00567F0F`, `0x0056814E`) |
| `0x00888B54` / `0x00888B5C` | **0.0f / 4.0f** — generic pooled float literals, NOT sensor tunables (dozens of xrefs binary-wide). `0x005671C0` = `fld [0x888b5c]; ret` → returns 4.0 = the identify DELAY in seconds |

## The six handlers (`FUN_00566F50` registers names; `FUN_00566FD0` binds two of them)
`0x006DA130(fn,name)` = register a **member (thiscall)** handler by name; `0x006DA160(fn,name)` =
register a **static (cdecl)** handler by name. Binding to an event happens later, by name.

| Handler | Address | Event | Bound to |
|---|---|---|---|
| HandleSetPlayer | **0x00567CF0** (cdecl) | ET_SET_PLAYER `0x80000E` | global (obj=NULL), via `0x006DB380` in `FUN_00566FD0` |
| HandleEnterSet | 0x00567F60 | ET_ENTERED_SET `0x80005D` | player's SensorSubsystem |
| HandleExitSet | **0x00567FF0** | ET_EXITED_SET `0x80005F` | player's SensorSubsystem |
| HandleShipDecloaked | 0x00568040 | **ET_DECLOAK_COMPLETED `0x80007A`** (no ET_SENSORS_*_DECLOAKED exists) | player's SensorSubsystem |
| HandleShipIdentified | 0x00568080 | ET_SENSORS_SHIP_IDENTIFIED `0x800088` | player's SensorSubsystem |
| HandlePeriodicScanEvent | 0x005680C0 | ET_SENSORS_PERIODIC_SCAN `0x80008B` | **class-level map @0x0098C0B0** → runs with `this` = the instance the timer targeted |

`HandleSetPlayer` is the pivot: it removes the 4 instance handlers + cancels the pending scan timer on
the OLD player's SensorSubsystem, then re-adds them to the NEW one and seeds the first scan timer.

## Event IDs (from the SWIG const table, 0x20-byte entries, name ptr + value)
`0x800087` RANGE_CHANGED · `0x800088` SHIP_IDENTIFIED · `0x800089` SHIP_NEAR_PROXIMITY ·
`0x80008A` SHIP_FAR_PROXIMITY · `0x80008B` PERIODIC_SCAN. (Beware docs that shift these by 3 —
`0x800085`/`0x800086` are TRACTOR_TARGET_DOCKED / TORPEDO_START_HOMING.)
**Table-mining trick**: SWIG const table lives ~`0x00903000-0x00910000`; entries are
`[0,0,1,name_ptr,value,0,0,0]` — walk it to resolve any `ET_*` / `CT_*` constant exactly.

## The scan tick
`HandlePeriodicScanEvent(this=SensorSubsystem, evt)`:
1. `FUN_00568520` with ECX = the **singleton 0x0098C000** (the sweep — global, not per-instance).
2. new TGEvent (0x28 B, ctor `0x006D5C00`): src=dst=`this`, type `0x80008B`.
3. new timer (0x20 B, ctor `0x006DCF50`): fire = `[0x009A09D0]+0x90` (UtopiaApp gameTime) **+ 1.0f**.
4. `this+0xC4` = timer handle (`timer+4`); enqueue on `0x0097F898`; chain to Python via `0x006D90E0`.

Sweep `FUN_00568520`: gets player ship (`FUN_004069B0`), requires ship+0x2C8 and ship+0x20 (Set);
gates on `*(float*)(sensors+0x88) > 0` (sensor range/power); enumerates **all ShipClass (type 0x8006)**
objects via `FUN_0040AFE0(0x8006,&count)` and calls `FUN_005685B0(target)` on each non-player ship.
`FUN_005685B0` maintains the two contact lists and emits `0x800089`/`0x80008A` proximity events with an
**entered/left boolean at event+0x19 bit0**; crossing the identify threshold calls `FUN_00568AD0`, which
schedules an `ET_SENSORS_SHIP_IDENTIFIED` (0x2C-byte event, target id at `+0x28`) **4.0 s** later.
