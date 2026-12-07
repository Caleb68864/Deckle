from dataclasses import replace

import pytest

pytest.importorskip("PySide6")
from PySide6.QtWidgets import QApplication

from deckle.app.state import AppState
from deckle.app.views.card_layout_panel import CardLayoutPanel
from deckle.core.models import *


class Timer:
    def __init__(self, *args): pass
    def start(self): pass
    def cancel(self): pass


def fixture_project():
    assets=[]
    for name in ("front", "back"):
        ref=SourceRef(f"/{name}.pdf",0,("a" if name=="front" else "b")*64,100,140)
        assets.append(CardAsset(name,name+".png",f"/{name}.png","c"*64,SourcePage(ref,0,False)))
    card=CardEntry("one",CardFace("front"),CardFace("back"))
    return Project([],LayoutSettings((612,792),18,"left"),None,"cards",CardDeck(tuple(assets),(card,),CardSettings()))


@pytest.fixture(scope="module")
def app(): return QApplication.instance() or QApplication([])


def panel_for(app, **kwargs):
    state=AppState(fixture_project(),project_path="/tmp/card-ui.deckle",timer_factory=Timer)
    panel=CardLayoutPanel(state,**kwargs)
    return state,panel


def test_01_preset_combo_items(app):
    _,p=panel_for(app)
    assert [p.preset.itemData(i) for i in range(p.preset.count())]==[None,"poker","bridge","tarot","mini_us","mini_euro"]
    assert "2.5 x 3.5 in" in p.preset.itemText(1)


def test_02_choose_preset_sets_size(app):
    changes=[]; s,p=panel_for(app,on_change=lambda:changes.append(1)); p.preset.setCurrentIndex(2)
    assert (s.project.card_deck.settings.width_pt,s.project.card_deck.settings.height_pt)==(162,252)
    assert len(changes)==1


def test_03_combo_follows_settings(app):
    _,p=panel_for(app); p.set_value("width_pt",126); p.set_value("height_pt",180); p.refresh()
    assert p.preset.currentData()=="mini_us"
    p.set_value("width_pt",130); assert p.preset.currentData() is None


def test_04_preset_error_is_shown(app):
    s,p=panel_for(app); before=s.project.card_deck.settings
    deck=s.project.card_deck
    s.mutate(lambda project:replace(project,card_deck=replace(deck,settings=replace(deck.settings,margin_x_pt=300))))
    before=s.project.card_deck.settings
    p.preset.setCurrentIndex(2)
    assert p.error.text() and s.project.card_deck.settings==before


def test_05_guide_turns_on_cut_marks(app):
    _,p=panel_for(app); p.corner_guide.setCurrentIndex(1)
    assert p.state.project.card_deck.settings.corner_guide=="rounded"
    assert p.state.project.card_deck.settings.cut_marks and not p.cut_marks.isEnabled() and p.corner_radius_pt.isEnabled()


def test_06_guide_none_reenables(app):
    _,p=panel_for(app); p.corner_guide.setCurrentIndex(1); p.corner_guide.setCurrentIndex(0)
    assert p.cut_marks.isEnabled() and not p.corner_radius_pt.isEnabled()
    assert p.state.project.card_deck.settings.cut_marks


def test_07_radius_box_commits(app):
    s,p=panel_for(app); p.corner_guide.setCurrentIndex(1); p.corner_radius_pt.setValue(6); p.corner_radius_pt.editingFinished.emit()
    assert s.project.card_deck.settings.corner_radius_pt==6.0


def test_08_readout_text(app):
    _,p=panel_for(app)
    assert p.fit_readout.text().startswith("3x2 = 6 per sheet; cards cover 56.2%") and p.rotate_button.isEnabled()


def test_09_rotate_button(app):
    s,p=panel_for(app); p.rotate_button.click()
    d=s.project.card_deck
    assert (d.settings.width_pt,d.settings.height_pt)==(252,180)
    assert d.cards[0].front.rotate_deg==90 and "2x4 = 8 per sheet" in p.fit_readout.text()
    assert not p.rotate_button.isEnabled() and s.dirty and s.can_undo


def test_10_cut_order_saves_pdf(app,tmp_path):
    import pikepdf
    _,p=panel_for(app,save_path_getter=lambda:str(tmp_path/"cuts.pdf")); p.cut_order_button.click()
    with pikepdf.open(tmp_path/"cuts.pdf") as pdf: assert len(pdf.pages)==1
    assert "10 cuts" in p.status.text()


def test_11_cut_order_cancel_and_asset_refusal(app,tmp_path):
    _,p=panel_for(app,save_path_getter=lambda:""); p.cut_order_button.click(); assert not list(tmp_path.iterdir())
    asset=tmp_path/"asset.png"; asset.write_bytes(b"keep")
    deck=p.state.project.card_deck
    p.state.mutate(lambda project:replace(project,card_deck=replace(deck,assets=(replace(deck.assets[0],original_path=str(asset)),deck.assets[1]))))
    p.save_path_getter=lambda:str(asset); p.cut_order_button.click()
    assert asset.read_bytes()==b"keep" and p.error.text()


def test_12_notice_visible_and_old_controls_work(app):
    s,p=panel_for(app); p.unit.setCurrentText("mm")
    assert p.notice.text().startswith("Not verified on paper")
    assert p.width_pt.value()==pytest.approx(63.5)
