Depends: none
After: all
Verify: tests/test_card_presets.py tests/test_card_aids_docs.py
Requires: docs/ROADMAP.md, docs/decisions.md

# 10 - Fold the reports into ROADMAP, decisions and CHANGELOG (runs last, alone)

## Goal

Record what the queue built, what stays unverified, and each decision the agents took.
Documents only: no code, no test edits.

## Allowed files

`docs/ROADMAP.md`, `docs/decisions.md`, `CHANGELOG.md`, `project/specs/README.md` (only its "As built" section),
`project/specs/reports/10.md`. Nothing else.

## Read

Every `project/specs/reports/NN.md` (01-09; if one is missing or says `partial`/`blocked`, say so and fold what exists),
`docs/ROADMAP.md` section "3. Features" (read how rows look: `| **F13** ... |`; find the highest F number and the card-related rows),
the last 40 lines of `docs/decisions.md` (entry format `## YYYY-MM-DD - title` with bullets), the top of `CHANGELOG.md`.

## Build

1. `docs/ROADMAP.md`: add one new row in section 3b (next free feature number, status mark matching the file's convention
   for "built, not verified on paper") titled **Card presets and cut aids**: what exists (presets, corner guides,
   cut-order sheet, utilisation readout, CLI commands, panel controls), the spec files, test file names, the baseline and
   final test counts from the reports, and a **Still open** list that must include: **[HUMAN]** print and test-cut one
   sheet to check sizes, corner guides, cut order and the rotated back orientation; the unconfirmed sources for tarot, mini
   (US) and mini Euro; no CLI route creates a card project. Do not mark anything verified.
2. `docs/decisions.md`: one dated entry `2026-12-07 - Card presets and cut aids (decided by agent; owner may revisit)` with a
   bullet per "Decided by agent" line across the reports (shortened, each with its "Reverse by"), plus bullets for the standing
   choices in the queue README: marks point at corners and the radius lives on the cut-order sheet; guides require cut marks;
   defaults omitted from saved files so existing projects stay byte-identical; rotation is width/height swap plus a 90 degree face
   turn; cut order is "all horizontal then all vertical".
3. `CHANGELOG.md`: under `[Unreleased]` / `### Added`, one bullet for the feature, ending with "Not verified on paper."
4. `project/specs/README.md`: fill "As built" with one short paragraph per spec from the reports.
5. Report: list every "Needs from others" and "Not verified" item from the nine reports, unedited in meaning.
   Also run the complete suite once and record the summary line.

Example decisions line: `- Guides need cut marks: the 3 pt mark margin is the only free space around a card; the
validator refuses the combination rather than silently switching marks on. Reverse by: drop the check in validate_card_deck.`

## Tests

None new. The Verify paths must still pass.

## Acceptance

Both docs edited as described; nothing marked verified; the report quotes the final full-suite summary line.
