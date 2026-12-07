# Integration gate 6.0

## Result

partial. The reported suite failure cannot be repaired within the permitted file ownership: the failing test's static audit metadata lives in `tests/test_settings_exposure.py`, which is not an allowed path. The card panel already exposes preset selection, cut marks, corner guide and radius, and rotation controls. No source or test file was changed.

## Files

- `project/specs/reports/integration-gate6-0.md` — this report.

## Tests

- Focused: `QT_QPA_PLATFORM=offscreen PYTHONPATH=/home/caleb/Projects/Deckle-luna PYTHONDONTWRITEBYTECODE=1 /home/caleb/Projects/Deckle/.venv/bin/python -m pytest tests/test_settings_exposure.py::test_every_cli_flag_is_either_exposed_or_exempt -q --tb=short --no-header -p no:cacheprovider` — 1 failed, 1.36s; same five undecided flags as the supplied run.
- Import proof: `PYTHONPATH=/home/caleb/Projects/Deckle-luna /home/caleb/Projects/Deckle/.venv/bin/python -c "import deckle,tests;print(deckle.__file__,tests.__file__)"` from `/tmp` — both imports resolve under `/home/caleb/Projects/Deckle-luna/`.
- Full suite baseline supplied in the task: 1 failed, 3134 passed, 23 skipped, 7 warnings in 331.29s. Failure: `tests/test_settings_exposure.py::test_every_cli_flag_is_either_exposed_or_exempt`. No final full-suite run was made because no permitted implementation or test change was available.

## Decisions

- Decided by agent (owner may revisit): leave the settings exposure test and audit metadata unchanged because neither path is in the integration repair's allowed files, and do not add runtime coupling from app code into the test module. Reverse by: authorize an edit to `tests/test_settings_exposure.py` and classify the five flags as GUI controls backed by the card layout panel.

## Verified facts

- The failing test reports exactly `--corner-guide`, `--corner-radius-mm`, `--cut-marks`, `--preset`, and `--rotate-cards` as undecided.
- `deckle/app/views/card_layout_panel.py` contains controls for those options, including the rotate button.
- The focused test reproduces the supplied failure, and the import proof resolves to the worktree.

## Needs from others

- The owner of the settings exposure audit must add the five card flags to `GUI_FLAGS` (or provide a justified exemption where appropriate) in `tests/test_settings_exposure.py`. The current permitted paths do not include that test.

## Not verified

No output was checked on paper, with a guillotine, a corner punch, or a printer.
