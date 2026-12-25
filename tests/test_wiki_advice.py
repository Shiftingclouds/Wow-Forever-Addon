"""Zone pages that say what each person is for, and "used in" lists that know the character.

Owner's report from the game (2026-11-29): a zone listed every vendor with no
word on what they sell and no way to narrow the list; a material's "used in"
list did not say which recipes the character knows or can make at their skill."""
import pytest

EXTRA = r"""
local D = FCData
D.professions[171] = { name = "Alchemy", kind = "craft" }
D.items[16] = { name = "Test Dye", quality = 1 }
D.items[17] = { name = "Test Bleach", quality = 1 }
D.items[18] = { name = "Test Salt", quality = 1 }
D.recipes[501] = { name = "Easy Robe", skillLine = 197, learn = 10, how = { "trainer" }, yellow = 30, grey = 50, mats = { 10, 1 } }
D.recipes[502] = { name = "Hard Robe", skillLine = 197, learn = 100, how = { "trainer" }, yellow = 120, grey = 140, mats = { 10, 1 } }
D.recipes[503] = { name = "Thread Potion", skillLine = 171, learn = 1, how = { "trainer" }, yellow = 20, grey = 40, mats = { 10, 1 } }
D.recipes[504] = { name = "Plain Robe", skillLine = 197, learn = 15, how = { "vendor" }, yellow = 35, grey = 55, mats = { 10, 2 } }
D.byProfession = { [197] = { 500, 501, 502, 504 }, [171] = { 503 } }
D.usedIn = { [10] = { 501, 502, 503, 504 } }
"""


@pytest.fixture
def w(fc, state):
    fc.load_core()
    fc.data("tests/fixtures/data_sources.lua")
    fc.lua.execute(EXTRA)
    fc.known = {501}
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: s in fc.known)
    fc.tailor = lambda skill=20: state(professions=[(197, "Tailoring", skill, 75)], zone_map=1429)
    fc.nobody = lambda: state(professions=[], zone_map=1429)
    return fc


# Zone pages ------------------------------------------------------------------------------

def people(view):
    return {r.name: r for r in view.npcs.values()}


def test_a_vendor_row_says_what_it_sells(w):
    rows = people(w.ns.EntityView.Zone(1429, w.nobody()))
    assert rows["Vendor One"].what == "Sells Test Thread"
    assert rows["Vendor One"].group == "vendor"


def test_a_trainer_row_names_the_profession_and_comes_under_trainers(w):
    rows = people(w.ns.EntityView.Zone(1429, w.nobody()))
    assert rows["Vendor Two"].group == "trainer"
    assert rows["Vendor Two"].what == "Tailoring trainer · sells Test Thread"


def test_a_long_stock_is_cut_to_three_names_and_a_count(w):
    w.lua.execute("FCData.npcSells[1] = { 14, 16, 17, 18, 10 }")
    rows = people(w.ns.EntityView.Zone(1429, w.nobody()))
    assert rows["Vendor One"].what == "Sells Test Thread, Test Bleach, Test Dye, +2 more", "crafting materials first, then by name"


def test_a_creature_row_gives_its_level_and_what_it_drops(w):
    rows = people(w.ns.EntityView.Zone(1431, w.nobody()))
    assert rows["Fel Interloper"].group == "creature"
    assert rows["Fel Interloper"].what == "Level 52-54 · drops Test Felcloth"


def test_people_useful_to_my_professions_are_marked_and_come_first(w):
    w.lua.execute("""
        FCData.npcs[8] = { name = "Aaron the Grocer", spots = { { 1429, 0.5, 0.5 } } }
        FCData.npcSells[8] = { 14 }
        FCData.mapNpcs[1429] = { 8, 1, 2 }""")
    view = w.ns.EntityView.Zone(1429, w.tailor())
    rows = people(view)
    assert rows["Vendor One"].mine is True and rows["Vendor One"].what == "Sells Test Thread (for Tailoring)"
    assert rows["Aaron the Grocer"].mine is False
    vendors = [r.name for r in view.npcs.values() if r.group == "vendor"]
    assert vendors == ["Vendor One", "Aaron the Grocer"], "useful before alphabetical"
    assert rows["Vendor Two"].mine is True, "my profession's trainer"


def test_the_view_counts_each_group(w):
    view = w.ns.EntityView.Zone(1429, w.nobody())
    assert (view.groups.trainer, view.groups.vendor, view.groups.creature) == (1, 1, 0)


# "Used in" on an item page ----------------------------------------------------------------

def uses(view):
    return [(r.name, r.mine, r.known, r.atMySkill, r.note) for r in view.usedIn.values()]


def test_used_in_says_what_i_know_and_what_my_skill_allows(w):
    view = w.ns.EntityView.Item(10, w.tailor(20))
    assert uses(view) == [
        ("Easy Robe", True, True, True, "you know it · orange"),
        ("Plain Robe", True, False, True, "not learned (vendor)"),
        ("Hard Robe", True, False, False, "needs Tailoring 100"),
        ("Thread Potion", False, False, False, "not your profession"),
    ]
    assert view.usedInMine == 2


def test_a_known_recipe_that_no_longer_gives_skill_says_grey(w):
    view = w.ns.EntityView.Item(10, w.tailor(60))
    assert uses(view)[0] == ("Easy Robe", True, True, True, "you know it · grey")


def test_without_professions_every_use_is_plain(w):
    view = w.ns.EntityView.Item(10, w.nobody())
    assert [r.note for r in view.usedIn.values()] == ["", "", "", ""]
    assert view.usedInMine == 0
    assert [r.name for r in view.usedIn.values()] == ["Easy Robe", "Hard Robe", "Plain Robe", "Thread Potion"]


def test_only_the_recipes_on_the_page_are_asked_about(w):
    asked = []
    w.game(KnowsSpell=lambda s: asked.append(s) or False)
    w.ns.EntityView.Item(10, w.tailor(20))
    assert sorted(asked) == [501, 502, 504], "my profession's uses, each once; not the whole profession"


# The pages ---------------------------------------------------------------------------------

@pytest.fixture
def wui(fc):
    fc.load_all(data_file="tests/fixtures/data_sources.lua")
    fc.known = {501}
    fc.profs = [dict(skillLine=197, name="Tailoring", skill=20, max=75)]
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: s in fc.known,
            Professions=lambda: fc.lua.table(*[fc.lua.table(**p) for p in fc.profs]))
    fc.ns.UI.Toggle()
    fc.lua.execute(EXTRA)
    yield fc
    assert list(fc.lua.globals().WowStub.printed.values()) == []


def texts(fc, frame):
    return list(fc.lua.globals().UIStub.Texts(frame).values())


def chip(frame, text):
    for c in frame.chips.values():
        if c.IsShown(c) and c.label.GetText(c.label) == text:
            return c
    raise AssertionError(text)


def test_an_item_page_opens_on_the_uses_at_my_skill(wui):
    wui.ns.UI.Open("item", 10)
    f = wui.ns.UI.PageFrame("item")
    shown = texts(wui, f)
    assert "Used in, at your skill (2 of 4)" in shown
    assert "Easy Robe" in shown and "you know it · orange" in shown
    assert "Plain Robe" in shown and "not learned (vendor)" in shown
    assert "Hard Robe" not in shown and "Thread Potion" not in shown
    assert chip(f, "At my skill").selected is True


def test_all_uses_shows_the_rest_with_why_not(wui):
    wui.ns.UI.Open("item", 10)
    f = wui.ns.UI.PageFrame("item")
    c = chip(f, "All uses")
    c.Click(c)
    shown = texts(wui, f)
    assert "Used in (4)" in shown
    assert "Hard Robe" in shown and "needs Tailoring 100" in shown
    assert "Thread Potion" in shown and "not your profession" in shown


def test_an_item_none_of_my_recipes_use_has_no_filter(wui):
    wui.profs.clear()
    wui.ns.State.Refresh()
    wui.ns.UI.Open("item", 10)
    f = wui.ns.UI.PageFrame("item")
    assert "Used in (4)" in texts(wui, f)
    assert all(not c.IsShown(c) for c in f.chips.values())


def test_a_zone_page_groups_people_and_says_what_each_is_for(wui):
    wui.ns.UI.Open("zone", 1429)
    f = wui.ns.UI.PageFrame("zone")
    shown = texts(wui, f)
    assert "Trainers (1)" in shown and "Vendors (1)" in shown
    assert not any(t.startswith("Creatures (") for t in shown), "none here: no empty section"
    assert "Vendor One" in shown and "   Sells Test Thread (for Tailoring)" in shown
    assert "   Tailoring trainer · sells Test Thread" in shown


def test_a_zone_page_can_be_narrowed_to_one_group(wui):
    wui.ns.UI.Open("zone", 1429)
    f = wui.ns.UI.PageFrame("zone")
    assert [c.label.GetText(c.label) for c in f.chips.values()] == ["All", "Trainers", "Vendors", "Creatures"]
    c = chip(f, "Vendors")
    c.Click(c)
    shown = texts(wui, f)
    assert "Vendors (1)" in shown and "Vendor One" in shown
    assert "Trainers (1)" not in shown and "Vendor Two" not in shown
    assert "Gathering here" not in shown
    assert c.selected is True


def test_another_zone_starts_on_all_again(wui):
    UI = wui.ns.UI
    UI.Open("zone", 1429)
    f = UI.PageFrame("zone")
    c = chip(f, "Vendors")
    c.Click(c)
    UI.Open("zone", 1431)
    assert chip(f, "All").selected is True
    assert "Creatures (1)" in texts(wui, f)
    assert "   Level 52-54 · drops Test Felcloth" in texts(wui, f)


def test_what_my_professions_use_is_named_first_in_a_vendors_line(w):
    w.lua.execute("""
        FCData.usedIn[16] = { 503 }                 -- the dye is an alchemist's material, not mine
        FCData.npcSells[1] = { 14, 16, 10 }""")
    rows = people(w.ns.EntityView.Zone(1429, w.tailor()))
    assert rows["Vendor One"].what == "Sells Test Thread, Test Dye, Test Trinket (for Tailoring)"


def test_a_recipe_nobody_can_learn_yet_is_not_counted_as_mine_to_learn(w):
    w.lua.execute("FCData.recipes[504].unlisted = true; FCData.recipes[502].learn = 5;"
                  "FCData.recipes[502].side = 'H'")
    view = w.ns.EntityView.Item(10, w.tailor(20))
    rows = {r.name: (r.atMySkill, r.note) for r in view.usedIn.values()}
    assert rows["Plain Robe"] == (False, "not known to be available yet")
    assert rows["Hard Robe"] == (True, "not learned (trainer)"), "side of the character not known"
    st = w.tailor(20)
    st.faction = "A"
    rows = {r.name: (r.atMySkill, r.note) for r in w.ns.EntityView.Item(10, st).usedIn.values()}
    assert rows["Hard Robe"] == (False, "Horde only")
