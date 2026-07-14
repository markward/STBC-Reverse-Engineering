> [docs](../README.md) / engine

# Engine Documentation

NetImmerse 3.1 / Gamebryo internals, class catalogs, and function maps.

| Document | Contents |
|----------|----------|
| [v5-validation-status.md](v5-validation-status.md) | V5 re-validation campaign tracker (status: partial, 2026-05-28) |
| [renderer-function-map.md](renderer-function-map.md) | **Renderer census (2026-07-14)**: ~1,900 functions in 3 tiers, per-frame pipeline, 55-slot NiRender vtable, draw path, ~55 classes, struct layouts, HUD/font path, particle tick. **§11 documents the merged-symbols contamination; §12 the `.rdata` vtable blind spot — read both before trusting any `Ni*` name.** |
| [rtti-class-catalog.md](rtti-class-catalog.md) | 670 classes: 129 NI, 124 TG, ~420 game (RTTI extraction) |
| [nirtti-factory-catalog.md](nirtti-factory-catalog.md) | 117 NiRTTI factory registrations with addresses |
| [gamebryo-cross-reference.md](gamebryo-cross-reference.md) | 129 NI classes cross-referenced: Gb 1.2, MWSE, nif.xml |
| [netimmerse-vtables.md](netimmerse-vtables.md) | Vtable maps for 6 core NI classes |
| [tg-hierarchy-vtables.md](tg-hierarchy-vtables.md) | TGObject → Ship vtable inheritance chain (9 classes, ~92 slots) |
| [event-system-architecture.md](event-system-architecture.md) | TGEventManager dispatch, handler tables, TGCallback layout |
| [ui-class-hierarchy.md](ui-class-hierarchy.md) | UI inheritance tree, MainWindow type IDs, event constants |
| [function-map.md](function-map.md) | 18K-function organized map |
| [function-mapping-report.md](function-mapping-report.md) | Annotation script reference (currently unapplied); current naming = 25.8% |
| [decompiled-functions.md](decompiled-functions.md) | Key function analysis (network / checksum / event focus) |
