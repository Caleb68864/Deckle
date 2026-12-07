## Result

partial. The GUIDE now lists all registered card CLI commands and flags. The
full suite still has two failures that require paths outside this repair's
allowed files: adding the card commands to `CHANGELOG.md`, and adding the new
flags to the exemption/GUI decision table in `tests/test_settings_exposure.py`.

## Files

- `docs/GUIDE.md`: documented `card-presets`, `card-apply`, `card-cuts`, their
  options, and the required unverified notice.
- `project/specs/reports/integration-gate4-0.md`: this report.

## Tests

Focused command:

```text
QT_QPA_PLATFORM=offscreen PYTHONPATH=/home/caleb/Projects/Deckle-luna PYTHONDONTWRITEBYTECODE=1 /home/caleb/Projects/Deckle/.venv/bin/python -m pytest tests/test_docs_are_current.py::test_the_guide_documents_every_cli_command tests/test_docs_are_current.py::test_the_guide_documents_every_cli_option tests/test_docs_are_current.py::test_the_changelog_names_every_cli_command tests/test_settings_exposure.py::test_every_cli_flag_is_either_exposed_or_exempt -q --tb=short --no-header -p no:cacheprovider
```

Summary: 2 passed, 2 failed. The GUIDE command and option inventory tests pass;
the CHANGELOG and exposure audit fail for the restrictions described above.

Full suite command:

```text
QT_QPA_PLATFORM=offscreen PYTHONPATH=/home/caleb/Projects/Deckle-luna PYTHONDONTWRITEBYTECODE=1 /home/caleb/Projects/Deckle/.venv/bin/python -m pytest -q --tb=short --no-header -p no:cacheprovider
```

Provided pre-repair baseline: 4 failed, 3121 passed, 23 skipped, 7 warnings in
280.60s. Final: 2 failed, 3123 passed, 23 skipped, 7 warnings in 311.09s.
Remaining failures: `tests/test_docs_are_current.py::test_the_changelog_names_every_cli_command`
and `tests/test_settings_exposure.py::test_every_cli_flag_is_either_exposed_or_exempt`.

## Decisions

- Decided by agent (owner may revisit): Documented the card commands and
  options in the GUIDE because it is listed under spec 09 file ownership and
  resolves two of the four failures. Reverse by: remove the card command rows
  and Trading-card commands subsection from `docs/GUIDE.md`.
- Decided by agent (owner may revisit): Left `CHANGELOG.md` and
  `tests/test_settings_exposure.py` untouched because the integration repair
  expressly prohibits project state file edits and existing test edits.
  Reverse by: authorize the changelog and audit-test edits in a follow-up.

## Verified facts

- The focused GUIDE command and option inventory tests passed.
- The final full suite had two failures, both naming the card CLI additions.
- The card CLI options are present on the parser and in the card layout panel;
  the settings exposure audit is hard-coded to book layout settings and does
  not account for card panel controls.

## Needs from others

- Update `CHANGELOG.md` to name `card-presets`, `card-apply`, and `card-cuts`.
- Update the settings exposure audit to record or account for the five new card
  CLI flags. The existing test classifies only book layout controls, while the
  card controls live in the card layout panel.

## Not verified

No output was checked on paper, with a guillotine, a corner punch, or a printer.
