"""The card beside an item and the box with a web address, in their new look (2026-12-22)."""
import pytest

from letters import cut_off, overlaps, seen, use_real_widths, written
from test_levelling_advice import PACK, Player

THEMES = ("night", "glass", "warcraft", "slate", "arcane", "contrast")


def fine(ui, frame):
    """Nothing cut off, nothing on top of something else, nothing outside, nothing tiny."""
    assert cut_off(ui.lua, frame) == [] and overlaps(ui.lua, frame) == []
    for b in written(ui.lua, frame):
        assert b.size >= 14, b.text
        assert b.left >= frame.GetLeft(frame) and b.right <= frame.GetRight(frame) + .01, b.text
        assert b.top <= frame.GetTop(frame) and b.bottom >= frame.GetBottom(frame) - .01, b.text


@pytest.fixture
def ui(fc):
    fc.load_all()
    fc.g = fc.lua.globals()
    fc.g.WowStub.Fire("PLAYER_LOGIN")
    use_real_widths(fc.lua)
    fc.ns.Widgets.SetTheme("night")
    fc.ns.UI.EnsureData()
    fc.game(BagCount=lambda i: 6, TotalCount=lambda i: 18)
    fc.anchor = fc.lua.execute("""
        local f = CreateFrame("Frame", nil, UIParent)
        f:SetSize(20, 20)
        f:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 100, -100)
        return f""")

    def card(item):
        fc.ns.UI.HoverCard.Show(fc.anchor, item)
        return fc.ns.UI.HoverCard.frame
    fc.card = card
    yield fc
    assert list(fc.g.WowStub.printed.values()) == []


def test_the_card_has_a_picture_a_name_and_the_places(ui):
    c = ui.card(2320)
    said = [b.text for b in written(ui.lua, c)]
    assert said[:2] == ["Coarse Thread", "6 in bags, 12 in the bank"] and said[3].startswith("Sold by ")
    assert said[2] == "Vendor it: 2c each", "what to do with it"
    assert c.GetWidth(c) == 300 and c.icon.itemID == 2320 and c.icon.GetWidth(c.icon) == 40
    title = c.title.rows[1].pieces[1].label
    assert "Almendra-Bold" in title.font[1] and title.font[2] == 21
    row = c.rows[1]
    assert row.art.GetWidth(row.art) == 20 and row.art.file.endswith("Painted\\gold.tga")
    fine(ui, c)
    ui.ns.DB().paintedArt = False
    ui.ns.Widgets.Repaint()
    assert row.art.file.endswith("Symbols\\gold.tga")


def test_the_next_card_leaves_nothing_of_the_last(ui):
    ui.lua.execute("FCData.sources[2589].quests = { 'A', 'B', 'C', 'D' }")
    c = ui.card(2589)
    high = c.GetHeight(c)
    assert "more places: click to see all" in " ".join(b.text for b in written(ui.lua, c))
    frames = len(ui.g.WowStub.frames)
    c = ui.card(999999)
    said = [b.text for b in written(ui.lua, c)]
    assert said == ["Item 999999", "6 in bags, 12 in the bank", "No source recorded yet"]
    assert c.GetHeight(c) < high
    ui.card(2589)
    assert len(ui.g.WowStub.frames) == frames and c.GetHeight(c) == high


@pytest.mark.parametrize("theme", THEMES)
def test_the_card_and_the_box_are_solid_in_every_theme(ui, theme):
    ui.ns.UI.ShowLink("https://www.wowhead.com/forever/item=765")
    c, box = ui.card(2320), ui.ns.UI.linkBox
    ui.ns.Widgets.SetTheme(theme)
    for f in (c, box):
        assert list(f.shape.fill.color.values()) == list(ui.ns.Theme.color.bg.values())
        assert list(f.back.color.values()) == list(ui.ns.Theme.color.bg.values()) and f.back.color[4] == 1
        fine(ui, f)


@pytest.mark.skipif(not (PACK / "ForeverCompendium_Data.toc").exists(), reason="ForeverCompendium_Data is absent")
@pytest.mark.parametrize("faction", ["A", "H"])
def test_no_item_has_a_name_or_a_place_that_is_cut_off(fc, faction):
    p = Player(fc, level=60, faction=faction)
    use_real_widths(p.lua)
    ns = p.ns
    ns.State.Refresh()
    anchor = p.g.UIParent
    items = [i for i in ns.Data["items"]]
    texts = {}
    for i in items:                                      # the longest names, and the longest places of each kind
        h = ns.HelperView.Hover(i, ns.State.Get())
        for text in [h.title] + [r.text for r in h.rows.values()]:
            assert text.count(" each") <= 1, text
            key = " ".join(text.split()[:2]) if text != h.title else "name"
            texts.setdefault(key, []).append((len(text), i))
    longest = {i for found in texts.values() for _, i in sorted(found)[-6:]}
    assert len(longest) > 40
    for i in longest:
        ns.UI.HoverCard.Show(anchor, i)
        card = ns.UI.HoverCard.frame
        try:
            fine(p, card)
        except AssertionError as e:
            raise AssertionError(f"{i}: {[b.text for b in written(p.lua, card)]}") from e
        assert card.GetHeight(card) < 400


def test_the_address_box(ui):
    url = "https://www.wowhead.com/forever/item=765/silverleaf"
    ui.ns.UI.ShowLink(url)
    box = ui.ns.UI.linkBox
    said = [b.text for b in written(ui.lua, box)]
    assert said == ["Web address", "Press Ctrl+C, then paste it into your web browser.", "Close"] or sorted(said) == \
        sorted(["Web address", "Press Ctrl+C, then paste it into your web browser.", "Close"])
    assert box.GetWidth(box) == 440 and box.edit.GetText(box.edit) == url
    assert box.edit.GetHeight(box.edit) == box.close.GetHeight(box.close) == 34
    assert box.edit.shape.fill.texture == ui.ns.Theme.texture.fill17
    title = [b for b in written(ui.lua, box) if b.text == "Web address"][0]
    assert title.size == 24 and "Almendra-Bold" in title.font
    fine(ui, box)
    for b in seen(ui.lua, box):
        if b.kind == "EditBox":
            assert b.left > box.GetLeft(box) and b.right < box.GetRight(box)
    box.close.Click(box.close)
    assert not box.IsShown(box)
