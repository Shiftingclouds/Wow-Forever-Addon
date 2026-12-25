"""Can this character farm it: easily, with effort, or hardly without a group."""
import pytest

from test_levelling_advice import PACK, Player

EASY, EFFORT, GROUP, SKILL = "easy", "effort", "group", "skill"


@pytest.fixture
def reach(fc):
    fc.load_core()
    fc.data()
    fc.lua.execute("""
        local d = ...
        d.npcs = { [1]={name="Wolf", min=10, max=12, spots={{1429,.5,.5}}}, [2]={name="Ogre", min=30, max=32, spots={{1429,.5,.5}}},
            [3]={name="Lord", min=20, max=20, rank=1}, [4]={name="Guard", min=5, max=5, side="A", spots={{1429,.5,.5}}},
            [5]={name="Ghost", min=1, max=1, event="Hallow's End", spots={{1429,.5,.5}}} }
        d.maps[1429] = { name="Elwynn Forest", low=1, high=10, rect={0,1,0,1} }
        d.maps[1431] = { name="Duskwood", low=18, high=30, rect={0,1,0,1} }
        d.objs = { [7]={name="Tin Vein"} }
        d.gather = { [186]={ {name="Tin Vein", skill=65, zones={1431}} } }
        d.professions = { [186]={name="Mining"}, [393]={name="Skinning"}, [197]={name="Tailoring"} }
        d.items = { [100]={name="Fur"}, [101]={name="Eye"}, [102]={name="Seal"}, [103]={name="Tin Ore"}, [104]={name="Hide"},
            [105]={name="Thread"}, [106]={name="Bolt"}, [107]={name="Robe"}, [108]={name="Badge"} }
        d.sources = {
            [100]={ drops={ {npc=2,pct=40,n=8,of=20}, {npc=1,pct=30,n=30,of=100} } },
            [101]={ drops={ {npc=2,pct=40,n=8,of=20}, {npc=1,pct=.5,n=1,of=200} } },
            [102]={ drops={ {npc=3,pct=50,n=9,of=20} } },
            [103]={ nodes={ {obj=7,pct=100,n=9,of=9} }, zones={ {map=1431,n=5} }, drops={ {npc=1,pct=5,n=5,of=100} } },
            [104]={ skins={ {npc=2,pct=80} } },
            [105]={ vendors={ {npc=4,price=10} } },
            [108]={ drops={ {npc=4,pct=90,n=90,of=100}, {npc=5,pct=90,n=90,of=100} } } }
        d.recipes = { [900]={spell=900,name="Bolt",skillLine=197,learn=1,makes=106,mats={100,2}},
            [901]={spell=901,name="Robe",skillLine=197,learn=20,makes=107,mats={106,2,105,1,101,1,102,1,103,1}},
            [902]={spell=902,name="Late",skillLine=197,learn=290,makes=107,mats={104,1}} }
        d.byProfession = { [197]={900,901,902} }
        d.byProduct = { [106]={900}, [107]={901,902} }
        d.farms = {}
    """, fc.ns.Data)
    return fc


@pytest.mark.parametrize("level, rank, mine, grade", [
    (10, None, 10, EASY), (13, None, 10, EFFORT), (14, None, 10, GROUP), (10, 4, 10, EASY),
    (20, 1, 20, GROUP), (20, 1, 25, EFFORT), (20, 1, 30, EASY), (20, 3, 34, GROUP), (20, 3, 35, EFFORT),
    (None, None, 10, None), (10, None, 0, None)])
def test_a_creature_is_judged_by_its_level_and_whether_it_is_elite(reach, level, rank, mine, grade):
    assert reach.ns.Reach.Creature(level, rank, mine) == grade


@pytest.mark.parametrize("item, mine, grade", [
    (100, 12, EASY), (100, 9, EFFORT), (100, 5, GROUP),
    (101, 12, GROUP),       # the wolf gives it once in 200: no way to farm it
    (102, 12, GROUP), (102, 30, EASY),
    (105, 12, None),        # from a vendor alone: nothing to farm
    (108, 12, None),        # a guard of one's own side, and a ghost of another season
])
def test_an_item_is_as_easy_as_its_easiest_real_source(reach, state, item, mine, grade):
    assert reach.ns.Reach.Item(item, state(level=mine, faction="A"))[0] == grade


def test_a_vein_asks_for_the_skill_and_then_for_the_level_of_its_zone(reach, state):
    item = lambda **k: reach.ns.Reach.Item(103, state(**k))
    assert tuple(item(level=20)) == (SKILL, "needs Mining 65")
    assert tuple(item(level=20, professions=[(186, "Mining", 40, 75)])) == (SKILL, "needs Mining 65")
    mining = [(186, "Mining", 70, 75)]
    assert item(level=20, professions=mining)[0] == EASY
    assert item(level=15, professions=mining)[0] == EFFORT
    assert item(level=10, professions=mining)[0] == GROUP


def test_a_hide_asks_for_skinning(reach, state):
    assert tuple(reach.ns.Reach.Item(104, state(level=40))) == (SKILL, "needs Skinning 160")
    assert reach.ns.Reach.Item(104, state(level=40, professions=[(393, "Skinning", 160, 225)]))[0] == EASY


def test_each_place_on_an_item_page_says_how_hard_it_is_easiest_first(reach, state):
    view = reach.ns.EntityView.Item(100, state(level=12, faction="A"))
    assert [(s.npc, s.reach) for s in view.sources.values() if s.kind == "drop"] == [
        (1, "level 10-12 · easy"), (2, "level 30-32 · not alone")]
    assert view.reach == "At your level: easy to farm."
    view = reach.ns.EntityView.Item(102, state(level=12, faction="A"))
    assert view.sources[1].reach == "level 20 elite · not alone"
    assert view.reach == "At your level: near impossible without a group."


def test_without_a_known_level_nothing_is_judged(reach, state):
    view = reach.ns.EntityView.Item(100, state(level=0))
    assert view.reach is None and [s.reach for s in view.sources.values()] == ["level 30-32", "level 10-12"]


def test_a_profession_sorts_its_raw_materials_by_how_hard_they_are(reach, state):
    groups = reach.ns.Reach.Materials(197, state(level=12, professions=[(197, "Tailoring", 30, 75)]))
    assert {g.grade: list(g["items"].values()) for g in groups.values()} == {
        EASY: [100], GROUP: [101, 102], SKILL: [103]}, "the bolt is counted as its fur, thread is bought"
    assert [g.grade for g in groups.values()] == [EASY, GROUP, SKILL]


@pytest.mark.skipif(not (PACK / "ForeverCompendium_Data.toc").exists(), reason="ForeverCompendium_Data is absent")
def test_mageweave_with_the_real_pack(fc):
    """The owner's own example: "when i click on magecloth ... whether or not something is within my range"."""
    p = Player(fc, level=28)
    p.skills = {197: ("Tailoring", 137, 150)}
    p.ns.State.Refresh()
    grade = lambda item: p.ns.Reach.Item(item, p.ns.State.Get())[0]
    assert (grade(2589), grade(2592), grade(4338)) == (EASY, EASY, GROUP)
    p.ns.UI.Open("profession", 197)
    f = p.ns.UI.PageFrame("profession")
    rows = ["".join(x.text for x in i.parts.values()) for i in f.list["items"].values() if i.kind == "links"]
    assert any(r.startswith("Easy: ") and "Linen Cloth" in r for r in rows)
    assert any(r.startswith("Near impossible without a group: ") and "Mageweave Cloth" in r for r in rows)


def test_a_recipe_with_no_recorded_skill_adds_no_materials(reach, state):
    reach.lua.execute("local d = ... d.recipes[902].learn = nil", reach.ns.Data)
    groups = reach.ns.Reach.Materials(197, state(level=12, professions=[(197, "Tailoring", 30, 75)]))
    assert all(104 not in list(g["items"].values()) for g in groups.values())


def test_a_gatherer_is_told_to_raise_the_skill_and_a_crafter_which_kind(reach, state):
    skills = [(197, "Tailoring", 30, 75), (393, "Skinning", 30, 75)]
    first = lambda line: [r[1].text for r in reach.ns.ProfessionView.Materials(line, state(level=40, professions=skills)).values()]
    assert first(393) == ["Needs more skill: "]
    assert first(197)[-1] == "Needs a gathering skill: "
    assert first(182) == [], "the herbs themselves are listed on that page"


def test_the_words_have_colours_on_the_item_page_and_a_place_on_the_card_beside_an_item(fc):
    fc.load_all()
    g, lua = fc.lua.globals(), fc.lua
    fc.game(Level=lambda: 8)
    fc.ns.UI.EnsureData()
    lua.execute("""
        FCData.npcs[90001] = {name="Easy Wolf", min=5, max=6, spots={{1429,.5,.5}}}
        FCData.npcs[90002] = {name="Hard Wolf", min=30, max=31, spots={{1429,.5,.5}}}
        FCData.sources[2589] = {drops={{npc=90001,pct=40,n=40,of=100},{npc=90002,pct=40,n=40,of=100}}}
        FCData.sources[765] = {drops={{npc=90002,pct=40,n=40,of=100}}}
    """)
    fc.ns.State.Refresh()
    color = lambda r: list(r.textColor.values())[:3]
    theme = lambda name: list(fc.ns.Theme.color[name].values())[:3]
    fc.ns.UI.Open("item", 2589)
    rows = [r for r in fc.ns.UI.PageFrame("item").list.rows.values() if r.IsShown(r)]
    notes = {r.note.text: color(r.note) for r in rows if r.note.text}
    assert notes["level 5-6 · easy"] == theme("good") and notes["level 30-31 · not alone"] == theme("bad")
    top = [r for r in rows if (r.text.text or "").startswith("At your level")][0]
    assert top.text.text == "At your level: easy to farm." and color(top.text) == theme("good")
    others = [r for r in rows if r is not top and r.text.IsShown(r.text)]
    assert all(color(r.text) == theme("textDim") for r in others), "a row used again is dim again"
    show = lambda item: fc.ns.UI.HoverCard.Show(fc.ns.UI.frame, item)
    show(2589)
    card = fc.ns.UI.HoverCard.frame
    assert card.level.text == "At your level" and card.grade.label.text == "easy" and card.grade.IsShown(card.grade)
    show(765)
    assert card.grade.label.text == "not alone"
    show(999999)
    assert not card.grade.IsShown(card.grade) and not card.level.IsShown(card.level)
    assert not list(g.WowStub.printed.values())
