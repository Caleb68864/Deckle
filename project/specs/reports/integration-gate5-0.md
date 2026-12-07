## Result

partial. The full suite still has the same two failures. Both are blocked by file ownership limits: satisfying the checks requires updating `CHANGELOG.md` and `tests/test_settings_exposure.py`, neither of which is an allowed integration-repair path.

## Files

- `project/specs/reports/integration-gate5-0.md` — recorded the baseline and the ownership blockers. No source or test files changed.

## Tests

Exact command:

```sh
QT_QPA_PLATFORM=offscreen PYTHONPATH=/home/caleb/Projects/Deckle-luna PYTHONDONTWRITEBYTECODE=1 /home/caleb/Projects/Deckle/.venv/bin/python -m pytest -q --tb=short --no-header -p no:cacheprovider
```

Baseline (the run performed for this repair): `2 failed, 3133 passed, 23 skipped, 7 warnings in 281.82s`.

Failing tests:

- `tests/test_docs_are_current.py::test_the_changelog_names_every_cli_command` — `CHANGELOG.md` does not name `card-apply`, `card-cuts`, or `card-presets`.
- `tests/test_settings_exposure.py::test_every_cli_flag_is_either_exposed_or_exempt` — the five new card flags have neither a GUI classification nor a written exemption.

Final run: same command and same result: `2 failed, 3133 passed, 23 skipped, 7 warnings in 281.82s`. No changes were made after the baseline run.

## Decisions

- Decided by agent (owner may revisit): leave both failures unchanged because fixing them requires files expressly excluded by the integration repair's allowed paths. Reverse by: authorize edits to `CHANGELOG.md` and `tests/test_settings_exposure.py`, then add the three command names and classify the five card flags in the audit.

## Verified facts

- The parser exposes the three named card commands, and the two reported assertions fail for exactly the missing command names and five unclassified flags shown above.
- `project/specs/README.md` assigns `CHANGELOG.md` to spec 10; `tests/test_settings_exposure.py` is not among the integration repair's allowed paths.

## Needs from others

- Spec 10 owner: add `card-presets`, `card-apply`, and `card-cuts` to the changelog so the command inventory test passes.
- Test/audit owner: classify `--corner-guide`, `--corner-radius-mm`, `--cut-marks`, `--preset`, and `--rotate-cards` in `tests/test_settings_exposure.py`. These are card workspace controls, while the existing audit models book `LayoutSettings`; an exemption should explain that distinction, or the audit can be extended by its owner to include card controls.

## Not verified

No output was checked on paper, with a guillotine, a corner punch, or a printer.
