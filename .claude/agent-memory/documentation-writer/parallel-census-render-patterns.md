---
name: parallel-census-render-patterns
description: How to render an N-slice parallel RE census into one reference doc — conflict tables, honest coverage, and the "census not decompile" frame
metadata:
  type: project
---

# Rendering a parallel N-slice RE census

First instance: `docs/engine/renderer-function-map.md` (7 slices, 2026-07-14, ~1,900 functions,
~500 named). Shape is reusable for any future "N agents swept a subsystem in parallel" job.

**Why:** A census is NOT a v5 re-validation. Nobody re-anchored an existing doc; N agents swept
virgin address ranges in parallel and came back with overlapping, partially-contradictory findings.
The doc's job is to be the durable record AND to preserve the disagreements, not resolve them.

**How to apply:**

1. **Say "census, not complete decompile" in the first NOTE block.** Give the honest ratio
   (named / total) up front. The temptation to imply completeness is the main failure mode.
2. **`status: partial` is correct and non-negotiable** when Low-confidence rows survive. Do not
   promote. (Also: the corpus-wide DISPUTED binary fingerprint independently blocks `verified` —
   see the standing debt in MEMORY.md.)
3. **Give conflicts their own numbered section at the END** (`§15 Open questions and live
   disagreements`), and cross-link *into* it from every body table where the conflict appears
   (`— see §15.2`). Never silently pick a winner in the body. Where you do offer a provisional
   call, label it "Provisional call:" and say what would settle it.
   - Conflict types seen: same-address-different-name (not a real conflict — reconcile and say so);
     different-address-same-class (real, needs an `.rdata` dump); opposite renames already applied
     to the live DB by two slices (the dangerous one — flag as LIVE).
   - **Expect a late adjudication pass to overturn a slice.** It happened here: an adversarial
     verifier arrived mid-write and reversed S4 on the NiObject slot order. Structure the doc so a
     reversal is a *localized edit* — conflicts confined to one section, cross-linked from the body —
     and this costs 20 minutes instead of a rewrite. When it lands, convert the conflict section from
     "unresolved, both sides" to "RESOLVED, here's who was right AND WHY the loser got it wrong."
     The why is the durable part: S4 lost because it read slot roles off existing DB *names* rather
     than off bodies — i.e. it inherited the contamination it was auditing. **Evidence must not be
     downstream of the thing it is auditing.** That lesson outlives the specific conflict.
   - Do NOT let an adjudication silently add claims you can't source. A concurrent edit asserted "the
     conflicting renames have since been repaired in the live DB" — nobody said that. Changed it to
     "cleanup still outstanding; do not assume this has been done."
4. **Lead with the merged artifact, not the slice reports.** The per-frame pipeline (one end-to-end
   trace stitched from 3 slices) is the single most valuable section. Put a "if you read one section"
   pointer above the fold. Slice-shaped structure = a filing cabinet nobody reads.
5. **Tool-limitation findings deserve their own section.** The `.rdata` vtable blind spot (Ghidra
   auto-analysis doesn't follow vtable pointers → no function object → rename/decompile both fail;
   GhidraMCP 1.4 has no `create_function`) hit 4 of 7 slices. Quantify it per-slice, then state the
   one-pass fix. This is the highest-leverage thing a census can surface.
6. **Contaminated-source findings get a `> [!WARNING]` and an on-disk verification.** Before writing
   "the CSV still contains the bad mappings," `grep` the CSV and cite the row numbers. Took 30
   seconds and turned a relayed claim into a first-hand one.
7. **Cite the negative results.** "S5 scanned every SetRenderState call site and found zero with a
   constant state ID inside the renderer block" is a finding, not a gap. So is "no caller exists
   anywhere in the corpus for 0x007CB770."
8. **Check the brief's own premises.** CLAUDE.md advertises `engine/gamebyro-1.2-source/`,
   `engine/nif.xml`, `engine/mwse/`; `engine/` contains only `readme.md`. Four slices went looking.
   Flag repo-instruction defects in the doc — it is documentation debt with a blast radius.

**Coverage table shape that worked:** per-slice table (range / functions / named this pass / named
after / blocked-by-tooling) then a consolidated table, then a caveat paragraph — "do not read
'~500 named' as '~500 understood'; the functions actually *read* number closer to 150."
