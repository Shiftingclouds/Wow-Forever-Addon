import pytest


@pytest.fixture
def fc(fc):
    fc.load_core()
    fc.data()
    return fc


def test_suggestions(fc, state):
    s = state(professions=[(197, "Tailoring", 30, 75), (186, "Mining", 12, 75)], open=197)
    out = [(x.page, x.id, x.title) for x in fc.ns.Suggest.For(s).values()]
    assert out == [("profession", 197, "Tailoring 30 · next steps"),
                   ("profession", 186, "Mining 12 · where to gather")]


def test_suggestions_with_no_professions(fc, state):
    out = list(fc.ns.Suggest.For(state(professions=[])).values())
    assert [(x.page, x.title) for x in out] == [("crafting", "Browse all recipes")]


def test_suggestions_pinned_recipe_with_short_materials(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0)
    s = state(professions=[(197, "Tailoring", 30, 75)], pinned=2387)
    out = [(x.page, x.id, x.title) for x in fc.ns.Suggest.For(s).values()]
    assert out == [("recipe", 2387, "Linen Cloak · 2 materials short"),
                   ("profession", 197, "Tailoring 30 · next steps")]


def test_suggestions_at_most_three(fc, state):
    s = state(professions=[(197, "Tailoring", 30, 75), (171, "Alchemy", 5, 75),
                           (186, "Mining", 12, 75), (182, "Herbalism", 3, 75)])
    assert len(fc.ns.Suggest.For(s)) == 3


def test_strip(fc, state):
    s = state(level=22, zone=("Westfall", "Moonbrook"), professions=[(197, "Tailoring", 30, 75)], quest="The Defias Brotherhood")
    assert [(e.key, e.text) for e in fc.ns.Suggest.Strip(s).values()] == [
        ("place", "Westfall · Moonbrook"), ("level", "Level 22"),
        ("prof", "Tailoring 30"), ("quest", "On: The Defias Brotherhood")]


def test_strip_empty_subzone(fc, state):
    s = state(zone=("Westfall", ""))
    assert fc.ns.Suggest.Strip(s)[1].text == "Westfall"


def test_strip_in_instance_and_with_pinned_recipe(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0)
    s = state(level=22, instance="The Deadmines", professions=[], pinned=2387)
    e = list(fc.ns.Suggest.Strip(s).values())
    assert e[0].text == "The Deadmines"
    assert e[-1].key == "need" and e[-1].text.startswith("Need: 1 Bolt of Linen Cloth · Made with Tailoring")


def test_no_data_gives_valid_output(fc, state):
    fc.ns.Data = None
    s = state(professions=[(197, "Tailoring", 30, 75)], open=197, pinned=2387)
    out = list(fc.ns.Suggest.For(s).values())
    assert out[0].title == "Tailoring 30 · next steps"
    assert [e.key for e in fc.ns.Suggest.Strip(s).values()] == ["place", "level", "prof"]
    assert [x.page for x in fc.ns.Suggest.For(state(professions=[])).values()] == ["crafting"]


def test_one_material_short_is_singular(fc, state):
    # Linen Cloak needs Bolt of Linen Cloth and Coarse Thread: with thread in bags only one is short
    fc.game(BagCount=lambda i: 5 if i == 2320 else 0, TotalCount=lambda i: 5 if i == 2320 else 0)
    s = state(professions=[(197, "Tailoring", 30, 75)], pinned=2387)
    assert fc.ns.Suggest.For(s)[1].title == "Linen Cloak · 1 material short"


def test_strip_place_links_to_the_zone_page(fc, state):
    s = state(zone=("Elwynn Forest", "Goldshire"), zone_map=1429)
    place = fc.ns.Suggest.Strip(s)[1]
    assert (place.key, place.text, place.page, place.id) == ("place", "Elwynn Forest · Goldshire", "zone", 1429)


def test_strip_place_is_plain_in_an_instance_or_an_unknown_map(fc, state):
    s = state(instance="The Deadmines", zone_map=1429)
    assert fc.ns.Suggest.Strip(s)[1].page is None
    s = state(zone=("Somewhere", ""), zone_map=999999)
    assert fc.ns.Suggest.Strip(s)[1].page is None
    s = state(zone=("Somewhere", ""))
    assert fc.ns.Suggest.Strip(s)[1].page is None


def test_strip_need_entry_carries_the_item_and_its_source(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0)
    s = state(professions=[], pinned=2387)
    need = list(fc.ns.Suggest.Strip(s).values())[-1]
    assert (need.key, need.page, need.id, need.item, need.count) == ("need", "recipe", 2387, 2996, 1)
    assert need.source.kind == "craft" and need.source.recipe == 2963


def test_strip_need_source_skips_vendors_of_the_other_side(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0)
    fc.lua.execute("for _, v in ipairs(FCData.sources[785].vendors) do FCData.npcs[v.npc].side = 'H' end")
    need = lambda f: list(fc.ns.Suggest.Strip(state(professions=[], pinned=2331, faction=f)).values())[-1]
    assert need("H").item == 785 and need("H").source.kind == "vendor"
    assert need("A").item == 785 and need("A").source.kind != "vendor"


# Final fix, small 8: a profession the game gave no name keeps the pack's name ---------------

def test_profession_without_a_name_falls_back_to_the_pack(fc, state):
    s = state(professions=[(197, None, 30, 75)], open=197)
    assert fc.ns.Suggest.For(s)[1].title == "Tailoring 30 · next steps"
    strip = [e.text for e in fc.ns.Suggest.Strip(s).values() if e.key == "prof"]
    assert strip == ["Tailoring 30"]
