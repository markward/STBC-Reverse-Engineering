# ImpulseEngineSubsystem (2026-07-13)

Class vtable 0x00892d10, ctor FUN_00561050, sizeof = 0xBC (dtor FUN_00561140 frees 0xbc).
Inherits PoweredSubsystem -> ShipSubsystem -> TGEventHandlerObject.

## Field layout (ImpulseEngineSubsystem-specific)
| Off | Field | Evidence |
|-----|-------|----------|
| 0xA8 | TractorBeamSystem* | swig SetTractorBeamSystem 0x0061b870 writes it; obj-ref resolve/fixup 0x005617a0/0x005617d0 |
| 0xAC | m_fCurMaxSpeed (float, CACHED) | swig GetCurMaxSpeed 0x0061b640 = plain read of this+0xAC |
| 0xB0 | m_fCurMaxAccel | swig 0x0061b6b0 |
| 0xB4 | m_fCurMaxAngularVelocity | swig 0x0061b720 |
| 0xB8 | m_fCurMaxAngularAccel | swig 0x0061b790 |

ctor zeroes 0xA8..0xB8. WriteToStream 0x005616a0 / ReadFromStream 0x00561710 serialize
(objptr 0xA8, then 4 floats 0xAC,0xB0,0xB4,0xB8) -> these ARE replicated in ObjCreate.

## Live computed getters (NOT cached)
- FUN_00561230 = GetMaxSpeed  (prop+0x4C base)
- FUN_00561330 = GetMaxAccel  (prop+0x50)
- FUN_00561430 = GetMaxAngularVelocity (prop+0x54)
- FUN_00561530 = GetMaxAngularAccel (prop+0x58)

Formula (all four identical shape):
```
if (IsDisabled() || !on(+0x9c)) return 0;
base = prop[+0x4c..0x58];  n = numChildren(+0x1c);  cur = base;
for i in 0..n-1: pod = child(i);
    share = base/n;
    if (!pod->IsDisabled()) share = (1 - pod->conditionRatio(+0x34)) * share;
    cur -= share;                      // fully-disabled pod costs its whole share
if (tractor(+0xa8)) cur *= (1 - tractorDrag);   // FUN_005822d0 = tb+0xfc / tb+0xf8
clamp cur <= base; if (cur < 0) return 0;
return powerSetting(+0x90) * cur;      // accel/angular variants clamp the tractor term to [0,1]
```

## Related offsets
- ShipSubsystem: +0x18 property, +0x1c childCount, +0x20 child array, +0x30 condition,
  +0x34 conditionRatio (= cond/maxCond, set in SetCondition 0x0056c470), +0x40 owning Ship
- SubsystemProperty: +0x20 maxCondition, +0x24 dead flag, +0x40 disabledPercentage,
  +0x48 normalPowerWanted, +0x4C/0x50/0x54/0x58 impulse max speed/accel/angVel/angAccel
- IsDisabled = FUN_0056c350: conditionRatio < prop+0x40, OR (has children AND all children disabled)
- PoweredSubsystem: +0x88 powerReceived, +0x8c powerWanted, +0x90 powerSetting fraction
  (0..1.25; network byte*0.01, sign = on/off), +0x94 received/wanted, +0x9c on flag, +0xa0 powerMode
  Update = FUN_00562470; SetPowerFraction = FUN_00562430; ReadStateUpdate = FUN_00562900

## OPEN: who writes +0xAC per tick
No writer of impulse+0xAC exists in reference/decompiled other than ctor (0) and ReadFromStream.
Ship physics READS the cached fields (e.g. FUN_005acfa0 clamps angular accel with ship+0x2cc -> +0xb8;
ship+0x2cc = impulse subsystem ptr). The dump has an unexplained gap 0x005617E0-0x0056213F with zero
functions — almost certainly ImpulseEngineSubsystem::Update (vtable slot 25 / +0x64) lives there.
Similar gaps exist in sibling classes (e.g. 0x005629d0-0x00563390, which per subsystem-vtable-map.md
does contain 0x00562a40) => the reference dump omits functions in these ranges. VERIFY WITH GHIDRA.

## Gotcha
Naming is counter-intuitive: Python GetMaxSpeed() is the LIVE damage/power/tractor-adjusted value;
GetCurMaxSpeed() is a cached field (likely the same value, possibly ramped, written in Update).
AI/Preprocessors.py:523 uses GetCurMaxSpeed; SSDiag.py:114 prints both.
