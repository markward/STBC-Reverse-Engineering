# Documentation Writer — Memory

Cross-session notes on STBC doc style, the doc-index map, and patterns that work for this codebase.
Each entry is one line; the detail lives in the linked topic file. Keep it that way.

## Index

**4-family v5 campaign closed 2026-05-28 at 59/59 docs validated** (engine 10, protocol 22,
networking 11, gameplay 16). Post-campaign re-audits are now the main mode of work.

### Cross-cutting rules and conventions

- [verified status criteria](verified-status-criteria.md) — when a doc earns `verified` vs `partial`
- [refutation-heavy render](refutation-heavy-render-patterns.md) — refuting N published claims in a doc worth preserving; **rule: a DISPUTED binary fingerprint blocks `verified` even when every claim closes**
- [v5 named-function convention](v5-named-function-convention.md) — demoting pre-v5 annotation-script names without dropping addresses
- [address-first authoring](address-first-authoring.md) — lead each entry with its hex address; lowest-drift pattern we have
- [catalog row disposition tree](catalog-row-disposition-tree.md) — keep / keep-as-is / internal-only / drop, for pre-v5 catalog rows
- [load-bearing correction disambiguation](load-bearing-correction-disambiguation.md) — rendering "two globals were conflated" corrections
- [cross-source doc render patterns](cross-source-doc-render-patterns.md) — two-tag convention: stbc.exe vs external corpora
- [process-meta doc pattern](process-meta-doc-pattern.md) — coverage reports / pass narratives validate by content removal, not re-anchoring
- [parallel census render patterns](parallel-census-render-patterns.md) — N-slice parallel RE sweeps; conflict sections, honest coverage, tool-limitation findings

### Engine family

- [v5 foundation claim patterns](v5-foundation-claim-patterns.md) — evidence rows for totals, address ranges, exhaustive partitions
- [vtable doc render patterns](vtable-doc-render-patterns.md) — address reassignment, two-stage construction, vtable-size vs object-size
- [TG vtable render patterns](tg-vtable-render-patterns.md) — __purecall reclassification, universal slots, zero-xref negative claims
- [leaf doc render patterns](leaf-doc-render-patterns.md) — event system + UI hierarchy leaves; anchored-vs-inferred methodology
- [engine family close batch](engine-family-close-batch.md) — deferred batch tasks from engine close

### Protocol family (22/22)

- [protocol family inventory](protocol-family-inventory.md) — the 22-doc map + top cross-doc disagreements
- [protocol family campaign close](protocol-family-campaign-close.md) — **canonical anchor table** for any future protocol leaf
- [protocol hub doc render](protocol-hub-doc-render.md) — hub/index docs; DATA-only xref disclosure
- [foundation doc class-identity inversion](foundation-doc-class-identity-inversion.md) — when v5 flips a class identity that cascades into validated companions
- [transport-foundation render patterns](transport-foundation-render-patterns.md) — framing/reliability layers; function-creation NOTE block
- [opcode catalog render patterns](opcode-catalog-render-patterns.md) — one-per-dispatcher catalogs when the binary is clean
- [dispatcher subordinate render patterns](dispatcher-subordinate-render-patterns.md) — sub-catalogs; wire-observed-but-unlocated sections
- [python-messages render patterns](python-messages-render-patterns.md) — three-tag triage; width-correction ≠ stock-invalidation
- [architectural reframe render patterns](architectural-reframe-render-patterns.md) — count-of-mechanisms flips ("two becomes three")
- [stateupdate render patterns](stateupdate-render-patterns.md) — the zero-material-corrections shape (~120 clean claims)
- [thin handler-index render patterns](thin-handler-index-render-patterns.md) — sender/receiver symmetry tables; delegation to siblings
- [objcreate-serialization render patterns](objcreate-serialization-render-patterns.md) — same-total-bytes-order-inverted; Two-Pass diagram
- [named-slot table render patterns](named-slot-table-render-patterns.md) — partial-enumeration errors in slot tables
- [large-catalog sampling render patterns](large-catalog-sampling-render-patterns.md) — ~250-claim catalogs validated by N=4 sampling
- [class-identity mid-tier render patterns](class-identity-mid-tier-render-patterns.md) — fabricated-parent + vtable slot-count corrections
- [leaf cascade render patterns](leaf-cascade-render-patterns.md) — mid-tier identity flip cascading to sibling classes
- [first-verified-leaf render patterns](first-verified-leaf-render-patterns.md) — the `verified` leaf shape + what NOT to do
- [verified-leaf-with-cascade render patterns](verified-leaf-with-cascade-render-patterns.md) — `verified` + minor corrections + created functions
- [architectural discovery render patterns](architectural-discovery-render-patterns.md) — leaf surfaces a MAJOR finding that closes a foundation OQ
- [command-message-triad render patterns](command-message-triad-render-patterns.md) — gate-semantic inversions (FLT_MAX sentinel, not threshold)
- [foundation-cascade leaf render patterns](foundation-cascade-leaf-render-patterns.md) — all corrections cascade from a foundation; container-aliasing
- [batched sibling render patterns](batched-sibling-render-patterns.md) — two sibling docs, one shared evidence packet
- [cross-source leaf render patterns](cross-source-leaf-render-patterns.md) — paired-trace differential docs; marking historical sections

### Networking family (11/11, 2026-05-28)

All follow the same shape; open the specific memo when re-touching that doc.

- [cipher](networking-cipher-render-patterns-20260528.md) · [gamespy](networking-gamespy-render-patterns-20260528.md) · [gamespy crypto](networking-gamespy-crypto-render-patterns-20260528.md) · [netimmerse transport](networking-netimmerse-transport-render-patterns-20260528.md) · [network-protocol](networking-network-protocol-render-patterns-20260528.md) · [tgmessage cleanroom](networking-tgmessage-cleanroom-render-patterns-20260528.md)
- [multiplayer-flow](networking-multiplayer-flow-render-patterns-20260528.md) · [ack-outbox](networking-ack-outbox-render-patterns-20260528.md) · [fragmented-ack](networking-fragmented-ack-render-patterns-20260528.md) · [ship-death](networking-ship-death-render-patterns-20260528.md)
- [disconnect-flow](networking-disconnect-flow-render-patterns-20260528.md) — its FUN_0069efe0 binding-table evidence cascaded into protocol leaf #18

### Gameplay family (16/16, 2026-05-28)

- [damage-system](gameplay-damage-system-render-patterns-20260528.md) — foundation #1; 5 corrections, 10 magic constants byte-confirmed
- [shield-system](gameplay-shield-system-render-patterns-20260528.md) — foundation #2; ShieldProperty +0x48 identity reframe; fabricated recharge table
- [power-system](gameplay-power-system-render-patterns-20260528.md) — foundation #3; AddPowerToBatteries gate INVERTED; 26 renames
- [collision-detection](gameplay-collision-detection-render-patterns-20260528.md) — foundation #4; 34 addrs + 15 constants byte-confirmed
- [weapon-firing](gameplay-weapon-firing-render-patterns-20260528.md) — foundation #5; IsSubsystemAlive return-semantics INVERTED
- [ai-architecture](gameplay-ai-architecture-render-patterns-20260528.md) — foundation #6; zero material corrections
- [combat-mechanics consolidator](consolidator-doc-verified-render-patterns.md) — mid #7; the consolidator-doc pattern
- [cloaking](gameplay-mid-cloaking-render-patterns-20260528.md) — mid #8; event-ID swap; CloakTime 5.0f not 3.0f
- [repair batch](gameplay-repair-batch-render-patterns-20260528.md) — mid #9+#10 batched; 8 functions CREATED
- [ship-navigation](ship-navigation-render-patterns-20260528.md) — mid #11; **OpenBC-blocking** velocity field-offset swap
- [collision batch](gameplay-collision-batch-leaf-render-patterns.md) — leaf #12+#13; vtable+0x150 is a RET-only stub
- [self-destruct](gameplay-leaf-14-self-destruct-render-patterns.md) — leaf #14; DAT_008E5C18 FLT_MAX dying-sentinel guard
- [repair-event-ids](gameplay-leaf-16-repair-event-ids-render-patterns-20260528.md) — leaf #16; single-writer proof via 4-xref result

## Standing debt

- **Binary fingerprint is wrong corpus-wide.** 32 docs carry `size: 6394712`; the real on-disk
  stbc.exe is **6,164,543** bytes (and CLAUDE.md's "~5.9MB" prose agrees with the real one). Nobody
  knows which build `6394712` came from. Needs one evidenced corpus-wide decision — do **not** fix it
  doc-by-doc. First recorded in bridge-character-system.md §11.3 (2026-07-14).
- **CLAUDE.md advertises three reference corpora that DO NOT EXIST**: `engine/gamebyro-1.2-source/`,
  `engine/nif.xml`, `engine/mwse/`. `engine/` contains only `readme.md`. Verified 2026-07-14 during the
  renderer census — four of seven slices went looking and found nothing. Either restore or stop
  advertising. Do not cite these paths as sources in any doc.
- **`tools/merged/stbc_merged_symbols.csv` is CONTAMINATED and re-applying it will re-break the Ghidra
  DB.** Adjudicated 2026-07-14. Two error classes, both mechanical, both exactly fixable:
  **(A) class prefix** — each NI class block named after a DERIVED class, not the base it implements
  (`NiColorData_ctor` @0x007d87a0 is really `NiObject::NiObject`; `NiBezierMesh_ctor` @0x007e37c0 is
  really `NiNode::NiNode`). Population at risk 315 `Ni*` names; **129 proven wrong** across 12 blocks;
  estimate ~150-230 (50-70%). **Concentrates on ABSTRACT bases (4/4 tested wrong)** — a base's .text
  block inherits its first derived child's name. **(B) streaming rotation** — importer wrote names in
  DECLARATION order (Register, Load, Link, Save) against a vtable in MEMORY order. True order:
  **slot 4=LoadBinary, 5=LinkObject, 6=RegisterStreamables, 7=SaveBinary**. **85 bad names.**
  Scope is BOUNDED: only the 1,005 non-swig rows are at risk; the 3,976 `swig_*` rows are ground truth.
  Fix oracles (exact, no heuristics): (1) rename every block from the literal string `NiRegister_X`
  passes to the factory registry — never from a sibling; (2) rename methods by vtable slot.
  See docs/engine/renderer-function-map.md §11.
- **~20 vtable-only-reachable addresses cannot be renamed over MCP** (GhidraMCP 1.4 has no
  `create_function`; Ghidra never promotes bytes with no CALL edge). They need a manual `F` in the GUI.
  Recover their bodies by raw-disassembling the PE with capstone. See bridge-character-system.md §11.1.
