"""The Crafting page, driven through tests/lua/uistub.lua.

Owner's request from the game (2026-11-29): start from the character's own
professions; show what gives a skill-up; offer filters for everything I can
make and everything I know, with what each sells for and whether it can be
disenchanted."""
import pytest


@pytest.fixture
def craft(fc):
    fc.load_all()
    fc.bags = {2589: 7, 2320: 3}
    fc.profs = [dict(skillLine=197, name="Tailoring", skill=40, max=75)]
    fc.game(BagCount=lambda i: fc.bags.get(i, 0), TotalCount=lambda i: fc.bags.get(i, 0),
            KnowsSpell=lambda s: s in (2963, 2387),
            Professions=lambda: fc.lua.table(*[fc.lua.table(**p) for p in fc.profs]))
    fc.ns.UI.Toggle()
    yield fc
    assert list(fc.lua.globals().WowStub.printed.values()) == []


def page(fc):
    fc.ns.UI.Open("crafting")
    return fc.ns.UI.PageFrame("crafting")


def names(f):
    return [r.name.pieces[1].label.GetText(r.name.pieces[1].label) for r in f.list.rows.values() if r.IsShown(r)]


def chip_texts(chips):
    return [c.label.GetText(c.label) for c in chips if c.IsShown(c)]


def click(fc, f, text):
    for c in list(f.professionChips.values()) + list(f.modeChips.values()):
        if c.IsShown(c) and c.label.GetText(c.label) == text:
            c.Click(c)
            return
    raise AssertionError(text)


def test_it_opens_on_the_characters_own_profession(craft):
    f = page(craft)
    assert chip_texts(f.professionChips.values()) == ["Tailoring", "All professions"]
    assert [c.selected for c in f.professionChips.values() if c.IsShown(c)] == [True, False]
    assert f.profession == 197


def test_it_opens_on_what_gives_a_skill_up(craft):
    f = page(craft)
    assert chip_texts(f.modeChips.values()) == ["Gives skill", "Can make now", "Recipes I know", "All recipes"]
    assert f.mode == "skill" and next(iter(f.modeChips.values())).selected is True
    assert names(f) == ["Bolt of Linen Cloth", "Linen Cloak"], "what the bags can make first; the cloak has no bolts"


def test_a_row_shows_crafts_colour_and_what_it_sells_for(craft):
    craft.ns.Data["items"][2996].sell = 40
    f = page(craft)
    row = f.list.rows[1]
    assert row.times.GetText(row.times) == "3x"
    green = [round(v, 3) for v in craft.ns.Theme.color.green.values()]
    assert [round(v, 3) for v in row.numbers.textColor.values()] == green
    assert row.sell.GetText(row.sell) == "40c vendor"
    assert row.de.GetText(row.de) == ""


def test_a_product_that_disenchants_says_so(craft):
    cloak = craft.ns.Recipes.Get(2387).makes
    craft.ns.Data["items"][cloak].de = True
    f = page(craft)
    click(craft, f, "Recipes I know")
    by_name = {n: r for n, r in zip(names(f), [r for r in f.list.rows.values() if r.IsShown(r)])}
    assert by_name["Linen Cloak"].de.GetText(by_name["Linen Cloak"].de) == "Disenchants"
    assert by_name["Bolt of Linen Cloth"].de.GetText(by_name["Bolt of Linen Cloth"].de) == ""


def test_the_views_narrow_and_widen_the_list(craft):
    f = page(craft)
    craft.profs[0]["skill"] = 60                       # the bolt is grey now
    craft.ns.State.Refresh()
    f = page(craft)
    assert names(f) == [] and f.empty.IsShown(f.empty)
    assert "skill" in f.empty.GetText(f.empty)
    click(craft, f, "Can make now")
    assert names(f) == ["Bolt of Linen Cloth"] and not f.empty.IsShown(f.empty)
    click(craft, f, "Recipes I know")
    assert names(f) == ["Bolt of Linen Cloth", "Linen Cloak"]
    click(craft, f, "All recipes")
    assert names(f) == ["Bolt of Linen Cloth", "Linen Cloak"], "all Tailoring recipes in this small pack"


def test_all_professions_lists_everything_with_its_profession(craft):
    f = page(craft)
    click(craft, f, "All professions")
    assert f.profession is None and f.mode == "all"
    assert len(list(f.list["items"].values())) == len(list(craft.ns.Data.recipes.keys()))
    row = f.list.rows[1]
    assert row.profession.IsShown(row.profession) and row.profession.pieces[1].page == "profession"


def test_a_profession_of_my_own_needs_no_profession_column(craft):
    f = page(craft)
    assert not f.list.rows[1].profession.IsShown(f.list.rows[1].profession)


def test_the_name_filter_narrows_the_list(craft):
    f = page(craft)
    click(craft, f, "Recipes I know")
    f.SetFilter(f, "cloak")
    assert names(f) == ["Linen Cloak"]


def test_a_recipe_name_opens_its_page(craft):
    f = page(craft)
    piece = f.list.rows[1].name.pieces[1]
    piece.Click(piece)
    cur = craft.ns.UI.Current()
    assert tuple(cur) == ("recipe", 2963)


def test_without_professions_it_shows_every_recipe_and_says_why(fc):
    fc.load_all()
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False,
            Professions=lambda: fc.lua.table())
    fc.ns.UI.Toggle()
    f = page(fc)
    assert chip_texts(f.professionChips.values()) == ["All professions"]
    assert f.mode == "all" and len(names(f)) > 0
    assert f.note.GetText(f.note) == "You have no crafting professions yet, so this lists every recipe."
    assert list(fc.lua.globals().WowStub.printed.values()) == []


def test_the_all_recipes_button_of_a_profession_page_opens_that_profession(craft):
    craft.ns.UI.Crafting.Choose(171)
    f = page(craft)
    assert f.profession == 171 and f.mode == "all"
    assert chip_texts(f.professionChips.values()) == ["Tailoring", "Alchemy", "All professions"]
    assert len(names(f)) == 2


def test_refreshing_keeps_the_chosen_view_and_builds_no_new_frames(craft):
    f = page(craft)
    click(craft, f, "Recipes I know")
    before = len(craft.lua.globals().WowStub.frames)
    for _ in range(3):
        craft.ns.UI.Refresh()
    assert f.mode == "known" and names(f) == ["Bolt of Linen Cloth", "Linen Cloak"]
    assert len(craft.lua.globals().WowStub.frames) == before


def test_a_bag_change_updates_the_counts(craft):
    f = page(craft)
    craft.bags[2589] = 20
    craft.ns.UI.Refresh()
    assert f.list.rows[1].times.GetText(f.list.rows[1].times) == "10x"
