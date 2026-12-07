## Result

partial. No permitted source or test edit can resolve either remaining failure.
The CHANGELOG check requires `CHANGELOG.md`, which the standing rules explicitly
forbid editing. The CLI flag audit requires a decision in
`tests/test_settings_exposure.py`, but existing tests are explicitly outside the
allowed files. Hiding commands or flags in the parser would break the shipped
card CLI behavior and its card tests, so that is not a safe repair.

## Files

- `project/specs/reports/integration-gate4-1.md`: recorded the restriction and
  the required follow-up edits. No source or test files changed.

## Tests

No tests run during this repair: the prior integration run supplied in the task
already isolates the two failures and no permitted implementation change could
affect them.

Provided final suite summary: 2 failed, 3123 passed, 23 skipped, 7 warnings in
320.92s. Failures:

- `tests/test_docs_are_current.py::test_the_changelog_names_every_cli_command`
- `tests/test_settings_exposure.py::test_every_cli_flag_is_either_exposed_or_exempt`

## Decisions

- Decided by agent (owner may revisit): Leave `CHANGELOG.md` untouched because
  the standing rules prohibit editing it, even though the test requires the
  card command names there. Reverse by: authorize this file and add
  `card-presets`, `card-apply`, and `card-cuts` to its CLI entry.
- Decided by agent (owner may revisit): Leave `tests/test_settings_exposure.py`
  untouched because existing test files are outside the integration repair's
  allowed paths. Reverse by: authorize the audit update and account for
  `--corner-guide`, `--corner-radius-mm`, `--cut-marks`, `--preset`, and
  `--rotate-cards` as controls in the card layout panel.
- Decided by agent (owner may revisit): Preserve the registered CLI commands
  and flags because suppressing them would undo the requested card CLI and
  conflict with its tests. Reverse by: change the card CLI feature scope and
  its tests together.

## Verified facts

- `project/specs/README.md` assigns card CLI implementation files to specs 06
  and 07 and the panel to spec 08; it assigns no ownership of the CHANGELOG or
  the existing settings exposure test to this repair.
- The two failures reported in the supplied full-suite output correspond to
  the missing command names and five undecided flags listed above.
- `git status --short` showed pre-existing worktree modifications; no source
  or test files were changed in this repair.

## Needs from others

- An authorized owner must add the three card CLI command names to
  `CHANGELOG.md`.
- An authorized owner must update the settings exposure audit to account for
  the card CLI flags and card layout panel.

## Not verified

No output was checked on paper, with a guillotine, a corner punch, or a
printer.
