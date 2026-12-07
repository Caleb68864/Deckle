## Result

partial. The reported full-suite failure is reproducible, but cannot be repaired within the allowed files. The card layout panel already provides controls for the five options. The audit fails because its fixed `GUI_FLAGS` / `EXEMPT` tables in `tests/test_settings_exposure.py` do not classify these newly added CLI flags.

## Files

- `project/specs/reports/integration-gate6-1.md` — recorded the finding and required follow-up.

## Tests

- Focused command: `QT_QPA_PLATFORM=offscreen PYTHONPATH=/home/caleb/Projects/Deckle-luna PYTHONDONTWRITEBYTECODE=1 /home/caleb/Projects/Deckle/.venv/bin/python -m pytest tests/test_settings_exposure.py::test_every_cli_flag_is_either_exposed_or_exempt -q --tb=short --no-header -p no:cacheprovider`
- Focused summary: `1 failed in 1.28s`; undecided flags: `--corner-guide`, `--corner-radius-mm`, `--cut-marks`, `--preset`, `--rotate-cards`.
- Full suite: not rerun; the supplied full-suite output reports `1 failed, 3134 passed, 23 skipped` and identifies the same failure.
- Baseline: the supplied run is the post-integration failure report; no pre-change baseline was available in this repair turn.

## Decisions

- Decided by agent (owner may revisit): leave the valid CLI options and existing panel controls intact because the only direct fix is an edit to the disallowed existing test audit; removing options would regress the CLI feature. Reverse by: update `GUI_FLAGS` in `tests/test_settings_exposure.py` to map these five flags to their card settings or documented panel actions, then rerun the audit.

## Verified facts

- The five strings are registered in `deckle/cli/options.py`.
- `deckle/app/views/card_layout_panel.py` implements preset selection, cut marks, corner guide and radius controls, and a rotate-cards button.
- The focused audit fails with exactly the five reported undecided flags.

## Needs from others

- The owner of `tests/test_settings_exposure.py` must classify the card options in `GUI_FLAGS` (mapping project settings where applicable and documenting `--rotate-cards` as the panel action), or the integration repair's allowed-file list must explicitly permit that test file.

## Not verified

No output was checked on paper, with a guillotine, a corner punch, or a printer.
