"""Card sheet size, fit, border, and bleed controls."""
from dataclasses import replace
from deckle.core.models import CardSettings

from deckle.core.card_layout import card_grid_summary


#: Points per unit, in the order the unit list offers them -- the same four
#: units the book layout panel offers, so cm is not a book-only unit.
UNIT_FACTORS = {"pt": 1.0, "mm": 72.0 / 25.4, "cm": 72.0 / 2.54, "in": 72.0}

#: What each control is for. Every control has one: the panel's labels are
#: terse ("Black beyond cut"), and the only explanation it gave was one
#: hint line under the border boxes.
TOOLTIPS = {
    "unit": "The unit every length here is typed in. Sizes are stored in points, so "
            "switching re-displays the same card -- it never changes it.",
    "paper": "The sheet the cards are printed on. The grid is centred on it.",
    "width_pt": "The card's finished width, after cutting -- 2.5in (180pt) for a poker card.",
    "height_pt": "The card's finished height, after cutting -- 3.5in (252pt) for a poker card.",
    "margin_x_pt": "Kept clear at the left and right edges of the sheet, where most "
                   "printers cannot print.",
    "margin_y_pt": "Kept clear at the top and bottom edges of the sheet, where most "
                   "printers cannot print.",
    "gap_x_pt": "Space between neighbouring cards across the sheet. 0 shares one cut "
                "between them.",
    "gap_y_pt": "Space between neighbouring cards down the sheet. 0 shares one cut "
                "between them.",
    "fit": "Fit entire image shows all of the artwork and may leave bands at two edges. "
           "Fill (crop) covers the card and trims what overhangs.",
    "border": "Draw a black frame around every card face, inside and beyond the cut, so "
              "a cut that wanders slightly still lands on black.",
    "border_width_pt": "How far the black frame reaches inside the cut line. The artwork "
                       "is fitted inside it.",
    "bleed_pt": "How far the black reaches beyond the cut line, to cover a cut or a "
                "back that lands slightly off.",
    "cut_marks": "Short lines just outside each card's corners, to cut along.",
    "corner_radius_pt": "Radius shown by the corner guide on the cut-order sheet.",
}


class CardLayoutPanel:
    def __init__(self,state,parent=None,on_change=None,save_path_getter=None):
        from PySide6.QtWidgets import (QCheckBox,QComboBox,QDoubleSpinBox,QFormLayout,QLabel,QWidget,QPushButton,QFileDialog)
        self.state,self.on_change=state,on_change or (lambda:None)
        self.save_path_getter = save_path_getter or (lambda: QFileDialog.getSaveFileName(self.widget,"Save cut-order sheet","","PDF (*.pdf)")[0])
        self._boxes={}; self._labels={}
        self.widget=QWidget(parent); form=QFormLayout(self.widget); d=state.project.card_deck.settings if state.project.card_deck else CardSettings()
        self.error=QLabel(""); self.error.setWordWrap(True); self.error.setStyleSheet("color: #b00020"); form.addRow(self.error)
        def number(label,key,value,minimum=0.0,maximum=5000.0):
            box=QDoubleSpinBox(self.widget); box.setToolTip(TOOLTIPS[key]); box.setRange(minimum,maximum); box.setDecimals(3); box.setSingleStep(1); box.setValue(value); box.setSuffix(" pt"); box.editingFinished.connect(lambda k=key,b=box:self._commit(k,b)); label_widget=QLabel(label,self.widget); form.addRow(label_widget,box); setattr(self,key,box); self._boxes[key]=box; self._labels[key]=(label_widget,label)
        self.unit=QComboBox(); self.unit.addItems(list(UNIT_FACTORS)); self.unit.setToolTip(TOOLTIPS["unit"]); self.unit.currentTextChanged.connect(self._unit_changed); form.addRow("Length units:",self.unit)
        self.paper=QComboBox(); self.paper.addItem("Letter portrait",(612.0,792.0)); self.paper.addItem("Letter landscape",(792.0,612.0)); self.paper.addItem("A4 portrait",(595.275590551,841.88976378)); self.paper.addItem("A4 landscape",(841.88976378,595.275590551)); self.paper.setToolTip(TOOLTIPS["paper"]); self.paper.currentIndexChanged.connect(self.set_paper); form.addRow("Sheet:",self.paper)
        from deckle.core.card_presets import CARD_PRESETS
        self.preset=QComboBox(self.widget); self.preset.addItem("Custom",None)
        for preset in CARD_PRESETS:
            if preset.key == "mini_euro":
                label=f"{preset.label}  44 x 68 mm"
            else:
                label=f"{preset.label}  {preset.width_pt/72:g} x {preset.height_pt/72:g} in"
            self.preset.addItem(label,preset.key)
        self.preset.setToolTip("One-click finished card sizes. They are trade conventions, not a formal standard, and have not been checked against printed cards.")
        self.preset.currentIndexChanged.connect(lambda: self.apply_preset(self.preset.currentData()) if self.preset.currentData() else None)
        form.addRow("Card size:",self.preset)
        number("Finished width (pt):","width_pt",d.width_pt,0.001); number("Finished height (pt):","height_pt",d.height_pt,0.001)
        number("Side margins (pt):","margin_x_pt",d.margin_x_pt); number("Top/bottom margins (pt):","margin_y_pt",d.margin_y_pt)
        number("Horizontal gap (pt):","gap_x_pt",d.gap_x_pt); number("Vertical gap (pt):","gap_y_pt",d.gap_y_pt)
        self.fit=QComboBox(); self.fit.addItem("Fit entire image","contain"); self.fit.addItem("Fill (crop)","cover"); self.fit.setCurrentIndex(0 if d.fit=="contain" else 1); self.fit.setToolTip(TOOLTIPS["fit"]); self.fit.currentIndexChanged.connect(lambda:self.set_value("fit",self.fit.currentData())); form.addRow("Image fit:",self.fit)
        self.border=QCheckBox("Black border"); self.border.setToolTip(TOOLTIPS["border"]); self.border.setChecked(d.border_enabled); self.border.toggled.connect(lambda v:self.set_value("border_enabled",v)); form.addRow(self.border)
        number("Inside cut border (pt):","border_width_pt",d.border_width_pt); number("Black beyond cut (pt):","bleed_pt",d.bleed_pt)
        self.cut_marks=QCheckBox("Cut marks"); self.cut_marks.setToolTip(TOOLTIPS["cut_marks"]); self.cut_marks.setChecked(d.cut_marks); self.cut_marks.toggled.connect(lambda v:self.set_value("cut_marks",v)); form.addRow(self.cut_marks)
        self.corner_guide=QComboBox(self.widget)
        for label,key in (("No corner guides","none"),("Rounded-corner guides","rounded"),("Corner-punch guides","punch")):
            self.corner_guide.addItem(label,key)
        self.corner_guide.setToolTip("Short ticks outside each card corner mark where to round it. The radius is drawn on the cut-order sheet. Not verified on paper.")
        self.corner_guide.currentIndexChanged.connect(lambda: self._set_guide(self.corner_guide.currentData()))
        form.addRow("Corner guides:",self.corner_guide)
        number("Corner radius (pt):","corner_radius_pt",d.corner_radius_pt,0.001)
        self.hint=QLabel("Black beyond the cut helps cover small front/back shifts. More allowance may fit fewer cards on a sheet."); self.hint.setWordWrap(True); form.addRow(self.hint)
        self.capacity=QLabel(""); form.addRow("Sheet capacity:",self.capacity)
        self.fit_readout=QLabel(""); self.fit_readout.setWordWrap(True); form.addRow(self.fit_readout)
        self.rotate_button=QPushButton("Rotate cards 90 degrees",self.widget); self.rotate_button.setToolTip("Swaps the card's width and height and turns every face 90 degrees. How the back side lands after flipping the sheet is not verified on paper."); self.rotate_button.clicked.connect(self.rotate_cards); form.addRow(self.rotate_button)
        self.cut_order_button=QPushButton("Save cut-order sheet...",self.widget); self.cut_order_button.setToolTip("Write a one-page PDF showing the numbered cuts for this sheet."); self.cut_order_button.clicked.connect(self.save_cut_order); form.addRow(self.cut_order_button)
        self.status=QLabel(""); form.addRow(self.status)
        from deckle.core.card_presets import UNVERIFIED_NOTICE
        self.notice=QLabel(UNVERIFIED_NOTICE); self.notice.setWordWrap(True); self.notice.setStyleSheet("font-size:  small"); form.addRow(self.notice)
        self.refresh()

    def apply_preset(self,key):
        if key is None:return
        try:
            from deckle.core.card_presets import apply_preset
            from deckle.core.cards import validate_card_deck
            deck=self.state.project.card_deck
            settings=apply_preset(deck.settings,key)
            changed=replace(deck,settings=settings)
            validate_card_deck(changed)
            card_grid_summary(changed,self.state.project.layout.paper)
            self.state.mutate(lambda p:replace(p,card_deck=changed))
            self.error.setText(""); self.on_change(); self.refresh()
        except ValueError as exc:self.error.setText(str(exc)); self.refresh()

    def _set_guide(self,key):
        if key is None:return
        self._set_settings(corner_guide=key,cut_marks=True if key != "none" else self.state.project.card_deck.settings.cut_marks)

    def _set_settings(self,**values):
        try:
            from deckle.core.cards import validate_card_deck
            deck=self.state.project.card_deck; settings=replace(deck.settings,**values); changed=replace(deck,settings=settings)
            validate_card_deck(changed); self.state.mutate(lambda p:replace(p,card_deck=changed))
            self.error.setText(""); self.on_change(); self.refresh()
        except ValueError as exc:self.error.setText(str(exc)); self.refresh()

    def rotate_cards(self):
        from deckle.core.card_utilisation import rotated_deck
        changed=rotated_deck(self.state.project.card_deck)
        self.state.mutate(lambda p:replace(p,card_deck=changed)); self.error.setText(""); self.on_change(); self.refresh()

    def save_cut_order(self):
        path=self.save_path_getter()
        if not path:return
        from deckle.core.card_cuts import write_cut_order_pdf
        from deckle.core.outputs import output_path_problem
        deck=self.state.project.card_deck
        for asset in deck.assets:
            problem=output_path_problem(path,asset.original_path)
            if problem:self.error.setText(problem); return
        try:
            from pathlib import Path
            count=write_cut_order_pdf(deck.settings,self.state.project.layout.paper,path)
        except (ValueError,OSError) as exc:self.error.setText(str(exc)); return
        self.error.setText(""); self.status.setText(f"Wrote {count} cuts to {Path(path).name}.")

    def _factor(self):
        return UNIT_FACTORS[self.unit.currentText()]

    def _unit_changed(self,unit):
        factor=self._factor()
        for key,box in self._boxes.items():
            box.blockSignals(True); box.setValue(getattr(self.state.project.card_deck.settings,key)/factor); box.setSuffix(" "+unit); box.blockSignals(False)
            label,original=self._labels[key]; label.setText(original.replace("(pt)",f"({unit})"))

    def _commit(self,key,box):
        """Apply a box the user has left, if they changed what it shows.

        Qt fires ``editingFinished`` when focus merely leaves a box, so
        tabbing through the panel used to re-apply every value. In a unit
        other than points that was not even harmless: the box holds the
        stored length rounded to three decimals, so leaving a 100pt card
        width in mm wrote back 35.278mm, which is 100.0006pt.
        """
        stored=getattr(self.state.project.card_deck.settings,key)
        if round(stored/self._factor(),box.decimals())==box.value():
            return
        self.set_value(key,box.value()*self._factor())

    def set_value(self,key,value):
        try:
            deck=self.state.project.card_deck
            settings=replace(deck.settings,**{key:value})
            from deckle.core.cards import validate_card_deck
            validate_card_deck(replace(deck,settings=settings))
            self.state.mutate(lambda p:replace(p,card_deck=replace(p.card_deck,settings=settings)))
            self.error.setText("")
            self.on_change(); self.refresh()
        except ValueError as exc:
            self.error.setText(str(exc))
            self.refresh()

    def set_paper(self,index):
        paper=self.paper.currentData()
        if paper:self.state.mutate(lambda p:replace(p,layout=replace(p.layout,paper=paper))); self.on_change(); self.refresh()

    def refresh(self):
        if self.state.project.card_deck is None: return
        d=self.state.project.card_deck.settings
        from deckle.core.card_presets import matching_preset
        self.preset.blockSignals(True); self.preset.setCurrentIndex(next((i for i in range(self.preset.count()) if self.preset.itemData(i)==matching_preset(d)),0)); self.preset.blockSignals(False)
        self.corner_guide.blockSignals(True); self.corner_guide.setCurrentIndex(next(i for i in range(self.corner_guide.count()) if self.corner_guide.itemData(i)==d.corner_guide)); self.corner_guide.blockSignals(False)
        self.cut_marks.setEnabled(d.corner_guide=="none"); self.cut_marks.setToolTip("Corner guides require cut marks." if d.corner_guide!="none" else TOOLTIPS["cut_marks"])
        self.corner_radius_pt.setEnabled(d.corner_guide!="none")
        factor=self._factor()
        for key,box in self._boxes.items():
            box.blockSignals(True); box.setValue(getattr(d,key)/factor); box.blockSignals(False)
        self.border_width_pt.setEnabled(d.border_enabled); self.bleed_pt.setEnabled(d.border_enabled)
        self.paper.blockSignals(True)
        idx=next((i for i in range(self.paper.count()) if self.paper.itemData(i)==self.state.project.layout.paper),-1)
        custom_index=next((i for i in range(self.paper.count()) if self.paper.itemData(i) is None),-1)
        if idx<0:
            if custom_index<0:
                self.paper.addItem("Custom current size",None)
                custom_index=self.paper.count()-1
            self.paper.setItemText(custom_index, f"Custom ({self.state.project.layout.paper[0]:g} × {self.state.project.layout.paper[1]:g} pt)")
            self.paper.setCurrentIndex(custom_index)
        else:
            if custom_index>=0:self.paper.removeItem(custom_index)
            self.paper.setCurrentIndex(idx)
        self.paper.blockSignals(False)
        try:
            summary=card_grid_summary(self.state.project.card_deck,self.state.project.layout.paper)
            self.capacity.setText(f"{summary.columns} × {summary.rows} = {summary.capacity} cards per sheet; {summary.sheet_count} sheet(s)")
        except ValueError as exc:self.capacity.setText(str(exc))
        try:
            from deckle.core.card_utilisation import card_utilisation, utilisation_text
            from deckle.core.cards import active_copy_count
            deck=self.state.project.card_deck
            utilisation=card_utilisation(d,self.state.project.layout.paper,active_copy_count(deck))
            self.fit_readout.setText(utilisation_text(utilisation)); self.rotate_button.setEnabled(utilisation.suggest_rotate)
        except ValueError as exc:self.fit_readout.setText(str(exc)); self.rotate_button.setEnabled(False)
