# Key Function Addresses (stbc.exe, base 0x400000)

## Networking / multiplayer
| Address | Name | Role |
|---------|------|------|
| 0x006a1b10 | ChecksumCompleteHandler | Sends 0x00 + 0x01 |
| 0x006a1e70 | NewPlayerInGameHandler | InitNetwork + replicates objects |
| 0x00504c10 | MW::ReceiveMessageHandler | Client: dispatches 0x00/0x01/0x16 |
| 0x0069f620 | MP game object processor | Deserializes game objects from network |
| 0x0069f2a0 | MpgameHandleMessage | Game opcode dispatcher (jump table 0x0069F534) |
| 0x006b4c10 | TGNetwork::SendTGMessage | __thiscall(this, targetID, msg, opt) |
| 0x006b4560 | TGWinsockNetwork::Update | Main loop: send/receive/events |
| 0x006b4de0 | SendTGMessageToGroup | Send to named group |
| 0x006b70d0 | TGNetwork_AddGroup | Create/register network group |
| 0x0069e590 | MultiplayerGame ctor | "NoMe"/"Forward" groups, all handlers |
| 0x0069ebb0 | MultiplayerGame dtor | Cleanup groups, handlers |
| 0x0069efc0 | InitializeAllSlots | Loop 0-15, init player slots |
| 0x0069efe0 | RegisterHandlerNames | Debug names for 29 handlers |
| 0x006a7770 | InitPlayerSlot | baseObjID = N*0x40000+0x3FFFFFFF |
| 0x00504d30 | SettingsHandler (0x00) | Game settings, mission name, clock sync |
| 0x00504f10 | CreateMultiplayerGame (0x01) | AI.Setup.GameInit + MPGame ctor + mission load |
| 0x006a0080 | ExplosionHandler (0x29) | AoE damage: objID+CompVec4+CF16+CF16 |
| 0x006a01b0 | HostMsgHandler (0x13) | Self-destruct via PowerSubsystem |
| 0x006a05e0 | EnterSetHandler (0x1F) | Map/set transition |
| 0x006a1150 | HostEventHandler | Serialize event -> "NoMe" group |
| 0x006a1240 | ObjectExplodingHandler | MP: forward to "NoMe"; SP: apply visual |
| 0x006a2470 | Handler_CollisionEffect_0x15 | 26.0f gap gate; rewrites event type to 0x008000FC |

## Ship / subsystem / damage
| Address | Name | Role |
|---------|------|------|
| 0x005b17f0 | Ship_WriteStateUpdate | Pos/orient/subsys/weapons to stream |
| 0x005b21c0 | Ship_ReadStateUpdate | Receives state update |
| 0x005b3e20 | Ship_LinkAllSubsystemsToParents | Moves children from 0x284 to parents |
| 0x005b5030 | Ship_LinkSubsystemToParent | Identifies parent, AddChild |
| 0x005af5f0 | DoDamageToSelf | __thiscall(ship*, powerSS*): maxHP damage to reactor |
| 0x005af4a0 | DoDamageToSelf_Inner | force_kill, GodMode gate, cascade |
| 0x005afea0 | ShipDeathHandler | Fires ET_OBJECT_EXPLODING (0x0080004E) |
| 0x0056c310 | GetMaxHP | reads property+0x20 via ss+0x18 |
| 0x0056c330 | IsDead | death flag at property+0x24 |
| 0x0056c470 | SetCondition | set HP, fire SUBSYSTEM_HIT |
| 0x0050d070 | TopWindow::SelfDestructHandler | Ctrl+D: SP/host=direct, client=send 0x13 |

## Engine / app / Python
| Address | Name | Role |
|---------|------|------|
| 0x0043b4f0 | UtopiaApp::MainTick | Clock, timers, events, scheduler, scene |
| 0x006cdd20 | UtopiaApp::OnIdle | UpdateTime, frame limiter, sound, states |
| 0x007b8790 | NiApp::Process | PeekMessage loop (NOT overridden by BC) |
| 0x0071a9e0 | NiClock::Update | timeGetTime/QPC delta computation |
| 0x006dc490 | TGTimerManager::Update | Walk sorted timer list, fire expired |
| 0x0046f420 | FrameBudgetScheduler | 16-sample ring, 4 priority tiers |
| 0x0040ffb0 | SimulationTick | Runs both collision pipelines, then scene update |
| 0x006d1e10 | TGLFile::FindEntry | NULL this -> patched |
| 0x006f8490 | ImportAndGetAttr | Import Python module + getattr |
| 0x006f8650 | GetPythonVariable | Read Python var into C |
| 0x006f8ab0 | TG_CallPythonFunction | Call Python function from C++ |
| 0x004069b0 | GetLocalPlayerShip | PlayWindow(0x0097e238)+0x54 |

## Memory allocator
- FUN_00717840 = NiAlloc (4-byte size header); FUN_00717960 = NiFree; FUN_007179c0 = NiRealloc
- Small allocs (<=0x80) use pool; large use CRT malloc; `[ptr-4]` corruption = fatal

## Ship creation chain
FUN_0069f620 -> FUN_005a1f50 -> FUN_005b0e80 (vtable, InitObject)
