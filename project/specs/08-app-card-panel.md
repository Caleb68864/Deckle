Depends: 01, 02, 04, 05
Verify: tests/test_card_aids_panel.py tests/test_card_workspace.py tests/test_card_output_ready.py
Requires: tests/test_card_aids_panel.py

# 08 - App: card layout panel gets presets, guides, the readout and the cut-order sheet

## Goal

Everything the CLI reached in specs 06-07 becomes reachable in the card layout panel, using
the panel's existing patterns (owner rule: anything a user can change by the CLI is in the app).

## Allowed files

Edit `deckle/app/views/card_layout_panel.py` only; create `tests/test_card_aids_panel.py`; report `reports/08.md`.
Do not edit `main.py`, `cards_view.py` or `project_actions.py`.

## Read

`card_layout_panel.py` (the `number()` helper, `TOOLTIPS`, `set_value`, `refresh`, `_unit_changed`),
`tests/test_card_workspace.py` (copy its `Timer`, `fixture_project`, `app` fixture), the core modules
from specs 01, 04, 05 (`card_presets`, `card_cuts`, `card_utilisation`).

## Build (all in `CardLayoutPanel.__init__` / methods; constructor gains `save_path_getter=None` at the end)

1. **Preset combo** `self.preset` (QComboBox), row "Card size:" before "Finished width". Item 0 "Custom" (data `None`);
   then one item per `CARD_PRESETS` entry labelled `"{label}  {w:g} x {h:g} in"` (mini Euro: `"... 44 x 68 mm"`),
   data = key. Tooltip: "One-click finished card sizes. They are trade conventions, not a formal standard, and have
   not been checked against printed cards." Selecting a preset calls a new `apply_preset(key)` that does one
   `validate_card_deck` + one `state.mutate` + `on_change()` + `refresh()` using `card_presets.apply_preset`
   (same error path as `set_value`: `ValueError` text into `self.error`). Choosing "Custom" does nothing.
   `refresh()` sets the combo (signals blocked) to `matching_preset(settings)` or "Custom".
2. **Corner guide combo** `self.corner_guide`: "No corner guides" / "Rounded-corner guides" / "Corner-punch guides",
   data `none|rounded|punch`. Choosing a guide other than none sets `cut_marks=True` and the guide in **one** mutate
   (guides need cut marks); `self.cut_marks` is disabled while a guide is on (tooltip says why). A
   **radius box** `self.corner_radius_pt` made with the existing `number(...)` helper ("Corner radius (pt):"; add its
   `TOOLTIPS` entry; minimum 0.001), enabled only when a guide is on. Tooltips on the guide combo: "Short ticks outside
   each card corner mark where to round it. The radius is drawn on the cut-order sheet. Not verified on paper."
3. **Readout** `self.fit_readout` (QLabel, word wrap): `utilisation_text(card_utilisation(settings, paper, copies))`
   with `copies = active_copy_count(deck)`; on `ValueError` it shows the message. Below it `self.rotate_button`
   ("Rotate cards 90 degrees"), enabled only when `suggest_rotate`; click replaces the deck with
   `rotated_deck(deck)` via `state.mutate`, `on_change()`, `refresh()`. Tooltip: "Swaps the card's width and height and
   turns every face 90 degrees. How the back side lands after flipping the sheet is not verified on paper."
4. **Cut-order button** `self.cut_order_button` ("Save cut-order sheet..."): gets a path from
   `save_path_getter()` (default: a `QFileDialog.getSaveFileName` wrapper with filter "PDF (*.pdf)", returning `""` when
   cancelled); empty path does nothing; otherwise `write_cut_order_pdf(settings, paper, path)`; on `ValueError` or
   `OSError` the message goes in `self.error` and nothing else changes; success sets `self.status` (QLabel) to
   `"Wrote {n} cuts to {basename}."`. Refuse a path that is one of the deck's asset files (use the `output_path_problem`
   core helper the CLI uses; find it with grep) with the problem text in `self.error`.
5. **Notice** `self.notice` QLabel (word wrap, small) showing `UNVERIFIED_NOTICE`, at the bottom of the form.
6. Existing behaviour (units, errors, capacity label, committing) is unchanged.

Example: new default Letter deck: `fit_readout` text starts `3x2 = 6 per sheet; cards cover 56.2%`; the rotate button is
enabled; clicking it makes `state.project.card_deck.settings.width_pt == 252.0` and height 180.0, and the readout then
says `2x4 = 8 per sheet`, with the rotate button disabled.

## Tests (`tests/test_card_aids_panel.py`, offscreen, copy fixtures)

1. `test_01_preset_combo_items`: items are Custom + five labels in order; the poker label contains "2.5 x 3.5 in".
2. `test_02_choose_preset_sets_size`: choose bridge: settings 162 x 252, `on_change` called once.
3. `test_03_combo_follows_settings`: set width/height by hand to 126 x 180 then `refresh()`: combo shows Mini (US); width 130 shows Custom.
4. `test_04_preset_error_is_shown`: patch `validate_card_deck`'s failure path by choosing a preset on a deck whose margins make it not fit (margins 300): `self.error` is non-empty and settings unchanged.
5. `test_05_guide_turns_on_cut_marks`: choose rounded: guide `rounded`, `cut_marks` True, the checkbox disabled, radius box enabled.
6. `test_06_guide_none_reenables`: back to none: checkbox enabled again, radius box disabled, project settings keep `cut_marks` True.
7. `test_07_radius_box_commits`: set the radius box to 6 and call `editingFinished` handling as the existing tests do: `corner_radius_pt` 6.0.
8. `test_08_readout_text`: default deck: readout starts with `3x2 = 6 per sheet; cards cover 56.2%`; the rotate button enabled.
9. `test_09_rotate_button`: click: size 252 x 180, faces rotated 90, readout shows 8 per sheet, button disabled, undo-able through `state` the same way other panel edits are (assert `state` marks the project modified, as the existing tests do).
10. `test_10_cut_order_saves_pdf`: panel built with `save_path_getter=lambda: str(tmp_path/"cuts.pdf")`: click writes a one-page PDF; `status` contains "10 cuts".
11. `test_11_cut_order_cancel_and_asset_refusal`: getter returning `""` writes nothing; getter returning an asset's file path leaves the asset byte-identical and sets `error`.
12. `test_12_notice_visible_and_old_controls_work`: `notice` text starts "Not verified on paper"; the unit combo still converts a box (mm) as in `test_card_workspace.py`.

## Acceptance

Twelve tests pass; `tests/test_card_workspace.py` and `tests/test_card_output_ready.py` pass unedited; no label or tooltip uses "verified"
unqualified, "accurate" or "exact".
