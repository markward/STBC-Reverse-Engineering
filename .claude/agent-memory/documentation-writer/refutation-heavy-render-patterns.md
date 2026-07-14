---
name: refutation-heavy-render-patterns
description: 8 render patterns for updating a well-written doc when a live-Ghidra pass CLOSES its open items but REFUTES 6 published claims — plus the "don't promote to verified on a disputed fingerprint" rule
metadata:
  type: feedback
---

# Refutation-heavy re-validation render (bridge-character-system.md, 2026-07-14)

The hard case: the existing doc is **unusually good** (narrative, opinionated, "here is the
load-bearing idea" framing), and the new pass both *closes* its open items and *refutes* six of its
published claims. Preserving voice while contradicting the author is the whole job.

**Why:** The user explicitly said "preserve its voice (it is unusually well-written)". A refutation
rendered as a dry errata table would have destroyed exactly the thing that made the doc worth keeping.

**How to apply:** when an evidence packet's corrections outnumber its additions on a doc you'd be sad
to flatten.

## P1 — "What changed on <date>" section with a C1..Cn was/is table, right after the intro
Put it BEFORE the body, not in an appendix. Two columns, `Was` / `Is`, one row per refutation, each
row ending in a section pointer. Readers who have the old version in their head get repaired in 30
seconds; readers who don't, skip it. Do NOT bury refutations only at their section — do both.

## P2 — Correct in place with a `> [!WARNING] REFUTED:` block AT the section, never a bare edit
Every C-row in P1 gets a matching in-section WARNING that quotes the old claim before giving the new
one. Silent correction is the failure mode: a reader with a cached mental model never learns they
were wrong.

## P3 — Say WHY the error was easy to make
The single highest-value sentence in the whole render. E.g. "Skip and Completed have byte-identical
bodies — matching on body text will hand you the wrong slot. Match on the vtable." That converts a
correction into a transferable technique. Ask the packet for this if it isn't there.

## P4 — Address-shuffle corrections get a 3-column Slot / Was published as / Actually table
When slot NUMBERS were right but ADDRESSES were wrong, say that explicitly — it tells the reader
which of their downstream notes survive.

## P5 — Upgrade INFERENCE → PROOF as its own beat, don't just delete the hedge
"That was an inference on <old date>. **It is now proof.**" then the mechanism. Deleting the hedge
silently loses the information that it *used* to be uncertain, which is what a future re-validator
needs to calibrate the rest of the doc.

## P6 — A refuted 1:1 mapping gets a side-by-side two-column table of the two orderings
Don't just say "different order". Show both, aligned by offset, so the reader can see the swap. Then
state the consequence in implementation terms ("will silently swap loop and exclusive on every
animation in the game").

## P7 — Tooling-gap open items are a TABLE, not prose, and must say "knowledge gap vs tooling gap"
When N addresses can't be renamed because GhidraMCP has no `create_function` and Ghidra never
promoted vtable-only-reachable bytes to functions: list every address, and state plainly that they
are *fully decompiled* — only the DB rename is blocked. Otherwise the next agent re-does the RE.

## P8 — Recover-by-capstone is a technique worth naming in the doc body
Vtable-DATA-only overrides are invisible to Ghidra auto-analysis (no CALL edge ⇒ no function ⇒
nothing to decompile). Raw-disassembling the PE with capstone is the escape hatch. This recurs across
the whole action/animation layer — name it once, loudly, and cross-link.

## THE RULE: a disputed binary fingerprint blocks `verified`
Even when every claim closes. Here: frontmatter said `size: 6394712`, on-disk stbc.exe is 6,164,543
(and CLAUDE.md's own "~5.9MB" prose agrees with the *real* one). 32 docs carry the wrong value; zero
carry the right one.

- **Record it, do not fix it.** Fixing one doc makes it inconsistent with 31 others and proves
  nothing; fixing all 32 asserts which build was analysed, which nobody knows.
- Annotate the frontmatter value with an inline `# DISPUTED` comment + section pointer. Leave the
  value alone.
- Add a `status_note:` explaining that the doc is `partial` for *fingerprint* reasons, not *claim*
  reasons. That distinction matters — a reader must not conclude the addresses are shaky.
- Surface it as corpus-wide documentation debt in the report to the user.

Related: [[verified-status-criteria]], [[load-bearing-correction-disambiguation]],
[[address-first-authoring]].
