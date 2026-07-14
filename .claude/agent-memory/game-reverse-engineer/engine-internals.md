# Engine Internals: RTTI, Vtables, Events, Object IDs

## CRITICAL FLAGS (corrected 2026-05-28 — earlier notes had these INVERTED)
| Address | Name | Meaning |
|---------|------|---------|
| 0x0097FA88 | HasLocalPlayer | 1 = has local player ship; 0 = dedicated server |
| 0x0097FA89 | GameLive | 1 = live MP game running; 0 = SP or pre-game |
| 0x0097FA8A | IsHost | 1 = host or SP; 0 = client |

Byte-level evidence from MultiplayerGame_Start (~0x00438C70). Many pre-2026-05-28 docs still use
the old (wrong) labels IsClient/IsHost/IsMultiplayer — the addresses are right, the NAMES are wrong.

## RTTI / Type System
- NO MSVC RTTI (/GR-); NiRTTI hash table at DAT_009a2b98; 117 factory registrations; ~670 classes
- Catalogs: `docs/engine/rtti-class-catalog.md`, `docs/engine/nirtti-factory-catalog.md`

## NI 3.1 Vtable Layout
- See `docs/engine/netimmerse-vtables.md`
- Slot 0 = GetRTTI (NOT dtor); slot 10 = dtor (+0x28)
- NiObject:12 | NiObjectNET:12 | NiAVObject:39 | NiNode:43 | NiGeometry:64 | NiTriShape:68
- NiAVObject world transform: rotation matrix @ +0x64, translation @ +0x88, scale @ +0x94,
  NiBound @ +0x40 (center xyz + radius @ +0x4C), velocity @ +0x98

## TG Hierarchy Vtable Layout (Phase 8B, updated Phase 9D)
- See `docs/engine/tg-hierarchy-vtables.md`
- **DIFFERENT from NiObject**: TG slot 0 = scalar_deleting_dtor (NOT GetRTTI)
- Ship does NOT inherit from NiObject. Chain: TGObject -> TGStreamedObject -> TGStreamedObjectEx
  -> TGEventHandlerObject -> TGSceneObject -> ObjectClass -> PhysicsObjectClass
  -> DamageableObject -> Ship
- TGObject vtable at 0x00896278 (NOT 0x008963BC — that's TGHashTable or similar)
- Ship vtable at 0x00894340, 92 slots (0x170 bytes), object size 0x328
- DamageableObject ALSO has 92 slots; Ship adds none
- Universal slots: 1=GetTypeID, 2=IsTypeID(int), 9=GetClassName, 10=GetSwigTypeName,
  11=GetObjectPtrTypeName
- Key slots: 4/5=Write/ReadFromStream, 20=HandleEvent, 21=Update,
  70=InitObject (DamageableObject__InitObject=0x005a2030), 72/73=Write/ReadStateUpdate,
  80=RayIntersect, 82=CollisionTest_A, 84=CheckCollision,
  85=ApplyCollisionDamage(DO)/CollisionDamageWrapper(Ship), 88/89=SetupProperties/LinkSubsystems,
  90-91=dtors

## Type IDs seen in collision dispatch
0x8007 PhysicsObject | 0x8008 Ship (used by CastToShip FUN_005ab670) | 0x8009 Torpedo
| 0x8125 DamageableObject

## TGObject ID System
- ALL game objects (ships, subsystems, events) inherit TGObject (ctor FUN_006f0a70)
- `obj+0x04` = unique network object ID from global counter DAT_0095b078
- `DAT_0099a67c` = global hash table objectID -> object ptr; `FUN_006f0ee0` = lookup by ID
- Subsystem IDs are NOT derived from ship base ID — sequential from the global counter

## TGEvent System
- TGEvent (0x28 bytes): +0x08=source, +0x0C=dest, +0x10=eventType
- TGCharEvent (0x2C bytes, factory 0x10C): +0x28=charData
- TGObjPtrEvent (0x2C bytes, factory 0x010C, ctor 0x00403290, vtable 0x0088869C): +0x28=obj_ptr
  - Key types: ET_SUBSYSTEM_HIT(0x6B), ET_WEAPON_FIRED(0x7C), ET_STOP_FIRING_NOTIFY(0xDC)
- TGEventManager (0x0097f838): singleton, PostEvent -> ProcessEvent + broadcast
- See `ghidra-naming-passes.md` Pass 8C for the complete function table

## Game Flow Class Hierarchy
- PlayWindow = "Game" in SWIG (g_TopWindow), vtable 0x008887e8, +0x54=playerShip, +0x60=godMode
- PlayWindow -> MultiplayerGame (vtable 0x0088b480)
- TWO PlayWindow classes: PlayWindow(0x00405c10)=game state vs PlayViewWindow(0x004fc480)=UI

## Main Loop & Timing
- See `main-loop-timing.md`
- PeekMessage busy loop (NiApplication pattern), NO Sleep in main loop
- NiClock at 0x0099c6b0: timeGetTime() * 0.001f, optional QPC
- Frame rate limiter (1/60) gates rendering only, NOT game logic
- Stock dedicated = 100% CPU busy loop; our proxy = SetTimer ~60Hz

## Ghidra Workarounds
- Some vtable entries are NOT in the Ghidra function DB; use objdump raw disasm:
  `i686-w64-mingw32-objdump -d -M intel --start-address=X --stop-address=Y stbc.exe`
- DAT_0088b9c0 = 1.0 as DOUBLE (8 bytes); `fcomp QWORD PTR` reads double not float
- 0x0078xxxx = Python 1.5.2 Parser (NOT NIF): FUN_007840f0 = PyNode_AddChild
- **Ghidra inlines float constants as literals** — DAT_ addresses for floats often appear NOWHERE
  in `reference/decompiled/`. Confirming a float's address requires the binary, not the decompile.
- `reference/decompiled/` file names mislead: all collision code is in `05_game_mission.c`,
  not `06_physics_collision.c`.
