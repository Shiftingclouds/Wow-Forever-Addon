"""The art delivery format, in-game theme switches and profession gallery."""
from pathlib import Path

import pytest

from test_art import read_tga

ADDON = Path(__file__).resolve().parents[1] / "ForeverCompendium"
ART = ADDON / "Art" / "Painted"
SKILLS = {
    129: "firstaid", 164: "blacksmithing", 165: "leatherworking", 171: "alchemy",
    182: "herbalism", 185: "cooking", 186: "mining", 197: "tailoring",
    202: "engineering", 333: "enchanting", 356: "fishing", 393: "skinning",
}
COMMON = set("book home crafting professions dungeons farms favourites recent settings "
             "item recipe zone npc gold pin search valley gate".split())


def test_tga_format_and_transparent_edges():
    files = {p.stem: p for p in ART.glob("*.tga")}
    assert files.keys() == COMMON | set(SKILLS.values())
    for name, path in files.items():
        raw = path.read_bytes()
        width, height, pixel = read_tga(raw)
        size = (512, 256) if name in ("valley", "gate") else (128, 128) if name == "book" else (64, 64)
        assert (width, height) == size, name
        assert sum(a > 100 for a in raw[21::4]) > width * height / 4, name
        assert not any(pixel(x, y)[3] for x in range(width) for y in (0, height-1)), name
        assert not any(pixel(x, y)[3] for x in (0, width-1) for y in range(height)), name


@pytest.fixture
def opened(fc):
    fc.load_all()
    fc.g = fc.lua.globals()
    fc.g.WowStub.Fire("PLAYER_LOGIN")
    fc.game(Professions=lambda: fc.lua.table(fc.lua.table(skillLine=197, skill=62, max=150)))
    fc.ns.State.Refresh()
    fc.ui = fc.ns.UI
    fc.ui.Toggle()
    yield fc
    assert not list(fc.g.WowStub.printed.values())


def test_book_and_artwork_switch_repaint_already_built_frames(opened):
    fc, ui = opened, opened.ui
    stamp = ui.minimapButton.emblem
    assert stamp.texture == ui.titleBar.emblem.picture.texture == fc.ns.Theme.texture.minimapIcon
    assert "## IconTexture: " + stamp.texture in (ADDON / "ForeverCompendium.toc").read_text(encoding="utf-8")
    pic = ui.PageFrame("home").localGuide.picture
    assert pic.texture.endswith(r"Painted\valley.tga")
    assert pic.GetWidth(pic) == 2 * pic.GetHeight(pic)
    ui.Open("settings")
    toggle = fc.g.UIStub.FindButton(ui.PageFrame("settings"), "Painted artwork: on")
    toggle.Click(toggle)
    assert fc.ns.DB().paintedArt is False
    assert stamp.texture.endswith(r"Symbols\book.tga") and pic.texture.endswith(r"Symbols\rose.tga")
    assert pic.GetWidth(pic) == pic.GetHeight(pic)
    fc.ns.Widgets.SetTheme("arcane")
    assert not stamp.illustrated
    toggle.Click(toggle)
    assert stamp.illustrated and pic.illustrated
    fc.ns.Widgets.SetTheme("contrast")
    assert not stamp.illustrated and not pic.illustrated
    fc.ns.Widgets.SetTheme("glass")
    assert stamp.illustrated and pic.illustrated


def test_fallback_and_untinted_hover(opened):
    fc = opened
    nav = fc.ui.navButtons[1]
    for event in ("OnEnter", "OnLeave"):
        nav.GetScript(nav, event)(nav)
        assert list(nav.symbol.color.values()) == [1, 1, 1, 1]
    fc.g.UIStub.missingTextures[nav.symbol.texture] = True
    fc.ns.Widgets.Repaint()
    assert nav.symbol.texture.endswith(r"Symbols\home.tga")
    assert list(nav.symbol.color.values()) == list(fc.ns.Theme.color.accent.values())


def test_profession_cards_and_reused_search_rows(opened):
    ui = opened.ui
    ui.Open("professions")
    gallery = ui.PageFrame("professions").list
    cards = list(gallery.rows.values())
    assert len(cards) == 12 and gallery.MaxOffset(gallery) == 0
    for i, card in enumerate(cards):
        assert card.badge.texture.endswith("Painted\\" + SKILLS[card.id] + ".tga")
        assert card.GetBottom(card) >= gallery.GetBottom(gallery)
        if i % 2:
            assert cards[i-1].GetRight(cards[i-1]) < card.GetLeft(card)
    tailor = cards[0]
    assert tailor.id == 197 and tailor.bar.fraction == pytest.approx(62/150)
    tailor.Click(tailor)
    assert ui.PageFrame("profession").badge.texture == tailor.badge.texture
    ui.Search("tailoring")
    s = ui.PageFrame("search")
    row = s.list.rows[1]
    assert row.symbol.texture == tailor.badge.texture
    ui.Search("enchanting")
    assert row.symbol.texture.endswith(r"Painted\enchanting.tga")
    ui.Search("Deadmines")
    assert row.symbol.texture.endswith(r"Painted\dungeons.tga")


def test_odd_size_gallery_scrolls_by_row_and_reuses_cards(opened):
    fc = opened
    fc.lua.execute('local ns=...; ns.Data.professions[999]={name="Zoology", kind="gather"}', fc.ns)
    fc.ui.Open("professions")
    gallery = fc.ui.PageFrame("professions").list
    assert gallery.MaxOffset(gallery) == 1
    gallery.Scroll(gallery, 3)
    last = gallery.rows[11]
    assert last.label.text == "Zoology" and last.badge.texture.endswith(r"Painted\professions.tga")
    assert not gallery.rows[12].IsShown(gallery.rows[12])
    gallery.ScrollToTop(gallery)
    assert gallery.rows[1].id == 197 and gallery.rows[12].IsShown(gallery.rows[12])


def test_dungeon_book_follows_instance_changes(fc):
    fc.load_all()
    g = fc.lua.globals()
    g.UIStub.instance = 36
    g.WowStub.Fire("PLAYER_ENTERING_WORLD")
    fc.ns.UI.EnsureData()
    fc.ns.Data.dungeons.deadmines.floors = fc.lua.table()      # one without a map has the painting
    fc.ns.UI.Toggle()
    p = fc.ns.UI.PageFrame("home").localGuide.picture
    assert p.texture.endswith(r"Painted\gate.tga")
    g.UIStub.instance = None
    g.WowStub.Fire("PLAYER_ENTERING_WORLD")
    assert p.texture.endswith(r"Painted\valley.tga")
    assert not list(g.WowStub.printed.values())
