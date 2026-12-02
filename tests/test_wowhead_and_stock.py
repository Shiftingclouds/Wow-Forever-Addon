"""Bank and alts in the Crafting tab, and a Wowhead address for everything.

Owner's requests from the game (2026-11-29):
- "the crafting section should check banks and alts too, and it should show things you can
  make that have skill up but you don't have mats for, and ones you can and do."
- "the most important thing, is to link everything to a wowhead page for forever. so i can
  click on anything or a button next to them and it will open the page for it"

The game cannot open a web browser from an addon; the nearest thing is the address box,
ready to copy. Right-clicking any name now brings it up."""
import pytest

BOLT, CLOAK = 2963, 2387
LINEN, THREAD, BOLT_ITEM = 2589, 2320, 2996


# Counting bank and alts ------------------------------------------------------------------------

@pytest.fixture
def cl(fc, state):
    fc.load_core()
    fc.data()
    fc.bags, fc.total, fc.alts = {LINEN: 7, THREAD: 3}, {}, {}
    fc.game(BagCount=lambda i: fc.bags.get(i, 0),
            TotalCount=lambda i: fc.total.get(i, fc.bags.get(i, 0)),
            AltCount=lambda i: fc.alts.get(i, 0),
            KnowsSpell=lambda s: s in (BOLT, CLOAK))
    fc.rows = lambda mode, skill=40: list(
        fc.ns.CraftList.Build(state(professions=[(197, "Tailoring", skill, 75)]), mode, None, "").values())
    return fc


def test_have_counts_the_bank_and_the_alts_apart(cl):
    cl.bags[BOLT_ITEM], cl.total[BOLT_ITEM], cl.alts[BOLT_ITEM] = 1, 5, 9
    have = cl.ns.Counts.Have(BOLT_ITEM)
    assert (have.bags, have.bank, have.alts) == (1, 4, 9)
    assert cl.ns.Counts.Have(LINEN).alts == 0


def test_gives_skill_now_lists_what_i_lack_the_materials_for_too(cl):
    rows = cl.rows("skill")
    assert [(r.spell, r.times, r.stored) for r in rows] == [(BOLT, 3, 0), (CLOAK, 0, 0)], "the bolt can be made; the cloak has no bolts"
    assert all(r.colour != "grey" for r in rows)


def test_what_the_bank_and_alts_could_make_is_counted_as_stored(cl):
    cl.total[BOLT_ITEM] = 2          # two bolts in the bank
    cl.alts[BOLT_ITEM] = 4           # four more on alts
    cloak = [r for r in cl.rows("skill") if r.spell == CLOAK][0]
    assert (cloak.times, cloak.stored) == (0, 3), "six bolts stored, but only three thread in the bags"
    cl.alts[THREAD] = 10
    cloak = [r for r in cl.rows("skill") if r.spell == CLOAK][0]
    assert cloak.stored == 6


def test_makeable_first_then_stored_then_missing(cl):
    cl.ns.Recipes.Get(CLOAK).yellow = 45                 # the cloak is orange at 40, the bolt green
    assert [r.spell for r in cl.rows("skill")] == [BOLT, CLOAK], "the bags can make the bolt: it leads whatever its colour"
    cl.bags.clear()
    cl.alts[BOLT_ITEM], cl.alts[THREAD] = 5, 5
    assert [r.spell for r in cl.rows("skill")] == [CLOAK, BOLT], "now only the cloak can be made, from the alts"


def test_a_grey_recipe_is_still_left_out_of_gives_skill(cl):
    assert [r.spell for r in cl.rows("skill", skill=60)] == [CLOAK] or all(r.colour != "grey" for r in cl.rows("skill", skill=60))


def test_can_make_now_is_still_about_the_bags(cl):
    cl.alts[BOLT_ITEM] = 5
    assert [r.spell for r in cl.rows("make")] == [BOLT]


# The pages ---------------------------------------------------------------------------------------

@pytest.fixture
def ui(fc):
    fc.load_all()
    fc.bags, fc.total, fc.alts = {LINEN: 7, THREAD: 3}, {}, {}
    fc.game(BagCount=lambda i: fc.bags.get(i, 0),
            TotalCount=lambda i: fc.total.get(i, fc.bags.get(i, 0)),
            AltCount=lambda i: fc.alts.get(i, 0),
            KnowsSpell=lambda s: s in (BOLT, CLOAK),
            Professions=lambda: fc.lua.table(fc.lua.table(skillLine=197, name="Tailoring", skill=40, max=75)))
    fc.G = fc.lua.globals()
    fc.ns.UI.Toggle()
    yield fc
    assert list(fc.G.WowStub.printed.values()) == []


def shown_rows(f):
    return [r for r in f.list.rows.values() if r.IsShown(r)]


def name_of(row):
    return row.name.pieces[1].label.GetText(row.name.pieces[1].label)


def test_the_crafting_tab_says_what_can_be_made_from_where(ui):
    ui.total[BOLT_ITEM], ui.alts[BOLT_ITEM] = 1, 1
    ui.ns.UI.Open("crafting")
    rows = {name_of(r): r for r in shown_rows(ui.ns.UI.PageFrame("crafting"))}
    assert rows["Bolt of Linen Cloth"].times.GetText(rows["Bolt of Linen Cloth"].times) == "3x"
    assert rows["Linen Cloak"].times.GetText(rows["Linen Cloak"].times) == "+2 stored"
    ui.total.clear()
    ui.alts.clear()
    ui.ns.UI.Refresh()
    rows = {name_of(r): r for r in shown_rows(ui.ns.UI.PageFrame("crafting"))}
    assert rows["Linen Cloak"].times.GetText(rows["Linen Cloak"].times) == "need materials"


def test_both_bags_and_stored(ui):
    ui.alts[LINEN] = 10
    ui.ns.UI.Open("crafting")
    row = shown_rows(ui.ns.UI.PageFrame("crafting"))[0]
    assert row.times.GetText(row.times) == "3x (+5 stored)"


def test_a_recipe_page_counts_alts_with_the_bank(ui):
    ui.total[BOLT_ITEM], ui.alts[BOLT_ITEM] = 4, 2
    ui.ns.UI.Open("recipe", CLOAK)
    texts = list(ui.G.UIStub.Texts(ui.ns.UI.PageFrame("recipe")).values())
    assert "0/1 (+6 bank/alts)" in texts
    ui.alts.clear()
    ui.ns.UI.Refresh()
    assert "0/1 (+4 in bank)" in list(ui.G.UIStub.Texts(ui.ns.UI.PageFrame("recipe")).values())


# Wowhead ------------------------------------------------------------------------------------------

BASE = "https://www.wowhead.com/forever/"


def test_every_kind_of_page_has_a_wowhead_address(ui):
    W = ui.ns.UI.WowheadFor
    assert W("recipe", 2387) == BASE + "spell=2387"
    assert W("item", 2589) == BASE + "item=2589"
    assert W("npc", 1307) == BASE + "npc=1307"
    assert W("profession", 197) == BASE + "skill=197"
    assert W("dungeon", "deadmines") == BASE + "zone=1581"
    assert ui.ns.Data.maps[1431].name == "Duskwood" and W("zone", 1431) == BASE + "zone=10"
    assert W("crafting", None) is None and W("zone", 999999) is None and W("item", None) is None


def test_a_zone_or_dungeon_without_an_area_number_falls_back_to_a_search_by_name(ui):
    W = ui.ns.UI.WowheadFor
    ui.ns.Data.maps[1415].area = None                    # a continent: the game gives it no area
    assert W("zone", 1415) == BASE + "search?q=Eastern+Kingdoms"
    ui.ns.Data.maps[1449].area = None
    assert W("zone", 1449) == BASE + "search?q=Un%27Goro+Crater"
    ui.ns.Data.dungeons.deadmines.area = None
    assert W("dungeon", "deadmines") == BASE + "search?q=Deadmines"


def box_url(ui):
    box = ui.ns.UI.linkBox
    return box.edit.GetText(box.edit) if box and box.IsShown(box) else None


def test_right_clicking_a_name_brings_up_its_wowhead_address(ui):
    ui.ns.UI.Open("recipe", CLOAK)
    f = ui.ns.UI.PageFrame("recipe")
    piece = f.subLine.pieces[1]                          # "Tailoring"
    piece.Click(piece, "RightButton")
    assert box_url(ui) == BASE + "skill=197"
    assert tuple(ui.ns.UI.Current()) == ("recipe", CLOAK), "a right-click does not leave the page"
    piece.Click(piece, "LeftButton")
    assert tuple(ui.ns.UI.Current()) == ("profession", 197)


def test_right_clicking_an_item_brings_up_the_items_address(ui):
    ui.ns.UI.Open("recipe", CLOAK)
    row = next(r for r in shown_rows(ui.ns.UI.PageFrame("recipe")) if r.tag.IsShown(r.tag))
    item = row.matItem.itemID
    row.matItem.Click(row.matItem, "RightButton")
    assert box_url(ui) == BASE + "item=" + str(item)
    assert tuple(ui.ns.UI.Current()) == ("recipe", CLOAK)


def test_right_clicking_a_row_in_a_plain_list_works_too(ui):
    ui.ns.UI.Open("recipe", CLOAK)
    ui.ns.UI.Open("recent")
    f = ui.ns.UI.PageFrame("recent")
    row = next(r for r in f.list.rows.values() if r.IsShown(r))
    row.Click(row, "RightButton")
    assert box_url(ui) == BASE + "spell=" + str(CLOAK)


def test_every_page_with_an_address_shows_the_wowhead_button(ui):
    UI = ui.ns.UI
    for page, key, want in (("profession", 197, "skill=197"), ("dungeon", "deadmines", "zone=1581")):
        UI.Open(page, key)
        assert UI.wowheadButton.IsShown(UI.wowheadButton), page
        UI.wowheadButton.Click(UI.wowheadButton)
        assert box_url(ui) == BASE + want
    UI.Open("crafting")
    assert not UI.wowheadButton.IsShown(UI.wowheadButton)


def test_the_window_says_how_and_the_box_says_what_to_do(ui):
    UI = ui.ns.UI
    assert UI.wowheadHint.GetText(UI.wowheadHint) == "Right-click any name for its Wowhead page."
    UI.ShowLink(BASE + "item=1")
    assert UI.linkBox.hint.GetText(UI.linkBox.hint) == "Press Ctrl+C, then paste it into your web browser. Escape closes this."
