"""Which trainer a character is sent to (2026-12-21).

At level 22 to 35 the panel named Meilosh (a Timbermaw Hold furbolg, hostile to newcomers), Master Mycologist
Shurome of Felwood and Kaylaena Springwhisper of Mount Hyjal, because it took the straight line as the way."""
import pytest

from conftest import FC, ROOT

PACK = ROOT / "ForeverCompendium_Data"
ELWYNN, STORMWIND, DUSKWOOD, WETLANDS, DARKSHORE, TANARIS, FELWOOD = 1429, 1453, 1431, 1437, 1439, 1446, 1448

# The real maps of the fixture, a handful of trainers, and one boat between Stormwind and Auberdine.
WORLD = """
local D = FCData
D.maps[1448] = { name = "Felwood", parent = 1414, low = 48, high = 55, rect = { 3300, 7133, -4108, 1642 } }
D.npcs[901] = { name = "Goldshire Trainer", spots = { { 1429, 0.43, 0.65 } } }
D.npcs[902] = { name = "Stormwind Trainer", side = "A", spots = { { 1453, 0.5, 0.5 } } }
D.npcs[903] = { name = "Felwood Trainer", spots = { { 1448, 0.5, 0.5 } } }
D.npcs[904] = { name = "Tanaris Trainer", spots = { { 1446, 0.5, 0.3 } } }
D.npcs[905] = { name = "Meilosh", needs = "Timbermaw Hold", spots = { { 1448, 0.65, 0.01 } } }
D.npcs[906] = { name = "Core Trainer", closed = "Molten Core" }
D.npcs[907] = { name = "Annora", dungeon = "deadmines" }
D.npcs[908] = { name = "Horde Trainer", side = "H", spots = { { 1429, 0.42, 0.65 } } }
D.npcs[909] = { name = "Eastvale Trainer", spots = { { 1429, 0.8, 0.7 } } }
D.npcs[910] = { name = "Tower Trainer", spots = { { 1431, 0.1, 0.5 } } }
D.taxi, D.taxiPaths = {}, {}
D.travelLinks = {
  { kind = "boat", side = "A", name = "Stormwind - Auberdine", to = "Stormwind", c = 1414, x = 6548.3, y = 942.2,
    map = 1439, mx = .305, my = .409, tc = 1415, tx = -8654.5, ty = 1344.4, tmap = 1453 },
}
"""


@pytest.fixture
def fc(fc):
    fc.load_core()
    fc.data("tests/fixtures/data_small.lua")
    fc.lua.execute(WORLD)
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    return fc


@pytest.fixture
def pick(fc, state):
    """The name of the trainer picked from these, for a character of this level at this place."""
    def pick(ids, level=20, at=(ELWYNN, .42, .65), faction="A", note=False):
        here = state(level=level, zone_map=at[0], zone_xy=at[1:] or None, faction=faction)
        npc, _, says = fc.ns.Sources.Trainer(fc.lua.table_from(ids), here)
        name = npc and fc.ns.Data.npcs[npc].name
        return (name, says) if note else name
    return pick


def test_a_trainer_in_your_zone_wins_over_one_in_the_city(pick):
    assert pick([902, 901]) == "Goldshire Trainer"
    assert pick([902, 901, 909], at=(ELWYNN, .79, .69)) == "Eastvale Trainer", "the nearer one of the zone"
    assert pick([902, 901, 910], at=(ELWYNN, .05, .9)) == "Goldshire Trainer", "though Duskwood is nearer"
    assert pick([902, 908]) == "Stormwind Trainer", "never one of the other side"
    assert pick([902, 908], faction="H") == "Horde Trainer"
    assert pick([908]) is None and pick([]) is None


def test_without_data_nothing_is_raised(fc):
    fc.ns.Data = None
    assert fc.ns.Sources.Trainer(fc.lua.table(901), fc.lua.table())[0] == 901
    assert fc.ns.Sources.Trainer(None, None)[0] is None


def test_a_trainer_in_a_zone_above_your_level_is_the_last_choice(pick):
    here = (DARKSHORE, .37, .44)
    assert pick([903, 902], level=35, at=here) == "Stormwind Trainer"
    assert pick([903, 902], level=47, at=here) == "Stormwind Trainer"
    assert pick([903, 902], level=48, at=here) == "Felwood Trainer"
    assert pick([903, 904], level=35, at=here) == "Tanaris Trainer", "nobody else: the zone least above them"
    assert pick([903], level=5, at=here) == "Felwood Trainer"
    assert pick([903, 902], level=0, at=here) == "Felwood Trainer", "the level is not known"


def test_who_stands_beside_you_is_within_reach(pick):
    assert pick([902, 904], level=37, at=(TANARIS, .5, .3)) == "Tanaris Trainer"


def test_a_trainer_who_asks_for_standing_is_named_only_when_nobody_else_is_left(pick):
    here = (FELWOOD, .6, .1)
    assert pick([905, 903], level=55, at=here) == "Felwood Trainer"
    assert pick([905, 902], level=55, at=here) == "Stormwind Trainer"
    assert pick([905, 903], level=5) == "Felwood Trainer", "a high zone is still better than closed doors"
    assert pick([905], at=here, note=True) == ("Meilosh", "needs Timbermaw Hold reputation")
    assert pick([905, 902], at=here, note=True) == ("Stormwind Trainer", None)


def test_a_trainer_in_a_closed_raid_is_the_very_last(pick):
    assert pick([906, 905]) == "Meilosh"
    assert pick([906], note=True) == ("Core Trainer", "in Molten Core, not open yet")


def test_a_trainer_inside_a_dungeon_comes_after_those_outside(fc, pick):
    fc.lua.execute("FCData.dungeons.deadmines.suggested = { 17, 26 }")
    assert pick([907, 902]) == "Stormwind Trainer"
    assert pick([907, 904], level=20) == "Annora", "the dungeon is for this level, Tanaris is not"
    assert pick([907, 904], level=41) == "Tanaris Trainer"


def test_the_way_counts_not_the_straight_line(fc, pick):
    """From Auberdine a walk through Felwood is shorter on the map than the boat to Stormwind."""
    here = (DARKSHORE, .33, .41)
    fc.lua.execute("FCData.npcs[911] = { name = 'Dustwallow Trainer', spots = { { 1445, 0.66, 0.5 } } }")
    near = lambda: fc.ns.Sources.Nearest(fc.lua.table_from([902, 911]), fc.lua.table(map=1439, x=.33, y=.41), "A")[0]
    assert near() == 911
    assert pick([911, 902], level=40, at=here) == "Stormwind Trainer"
    fc.lua.execute("FCData.travelLinks = {}")
    assert pick([902, 911], level=40, at=(DARKSHORE, .37, .48)) == "Dustwallow Trainer", "no boat: no way across"


def test_without_a_side_the_city_wins_over_a_wild_zone_about_as_far(fc, pick):
    fc.lua.execute("FCData.npcs[912] = { name = 'Westfall Trainer', spots = { { 1436, 0.7, 0.3 } } }")
    assert pick([912, 902], faction=None, at=(ELWYNN, .42, .65)) == "Stormwind Trainer"
    assert pick([912, 902], faction=None, at=(1436, .9, .3)) == "Westfall Trainer"
    assert pick([904, 902], level=60, faction=None, at=(DUSKWOOD, .7, .5)) == "Stormwind Trainer", "same continent first"


def test_without_a_place_a_city_comes_first(pick):
    assert pick([910, 902], at=(None,)) == "Stormwind Trainer"
    assert pick([910, 902], at=(WETLANDS,)) == "Stormwind Trainer"
    assert pick([902, 910], at=(DUSKWOOD,)) == "Tower Trainer", "their own zone is known"


def count_ways(fc):
    """Counts how often the ways from a spot are worked out (Ways) and how many places are looked up (Routes)."""
    fc.lua.execute("""
        local ns = ...
        Routes, Ways = 0, 0
        local minutes = ns.Travel.Minutes
        ns.Travel.Minutes = function(...)
          Ways = Ways + 1
          local to = minutes(...)
          return to and function(...) Routes = Routes + 1; return to(...) end
        end""", fc.ns)


def test_ways_are_worked_out_once_until_you_move_or_learn_a_flight_point(fc, pick):
    count_ways(fc)
    asked = lambda: fc.lua.globals().Routes
    here = (WETLANDS, .11, .61)
    assert pick([902, 901, 910], at=here) == pick([902, 901, 910], at=here)
    first = asked()
    assert first == 3 and fc.lua.globals().Ways == 1, "one calculation for all three"
    pick([901, 910], at=(WETLANDS, .115, .612))
    assert asked() == first, "a few steps further, and part of the same people"
    pick([901, 910], at=(WETLANDS, .3, .61))
    assert asked() == first + 2
    pick([901, 910], at=here)
    pick([901, 910], at=(WETLANDS, .3, .61))
    assert asked() == first + 2, "to and fro between two places, as when gathering"
    assert fc.lua.globals().Ways == 2
    fc.lua.execute("local ns = ...; ns.Travel.Learn({ 7 })", fc.ns)
    pick([901, 910], at=(WETLANDS, .3, .61))
    assert asked() == first + 4
    pick([901], at=(WETLANDS, .3, .61), level=60)
    assert asked() == first + 4, "one name is no choice"


def test_the_way_to_a_door_is_remembered_too(fc, pick):
    """A trainer inside a dungeon stands, for the way there, at its entrance."""
    fc.lua.execute("""
        FCData.npcs[914] = { name = "Miller", dungeon = "mill" }
        FCData.dungeons.mill = { name = "The Mill", entrance = { map = 1431, x = 0.3, y = 0.3 } }""")
    count_ways(fc)
    pick([907, 914], at=(WETLANDS, .11, .61))
    first = fc.lua.globals().Routes
    assert first == 2
    pick([907, 914], at=(WETLANDS, .11, .61))
    assert fc.lua.globals().Routes == first


def test_a_trainer_in_a_home_zone_of_the_other_side_comes_after_the_others(fc, pick):
    """Horde alchemists of level 12 were sent to Odd Child in Westfall, by zeppelin to Stranglethorn and
    on foot from there, to save one minute on the way to their own trainer in Silverpine Forest."""
    fc.lua.execute("""
        FCData.npcs[915] = { name = "Westfall Hermit", spots = { { 1436, 0.6, 0.6 } } }
        FCData.npcs[916] = { name = "Silverpine Trainer", side = "H", spots = { { 1421, 0.43, 0.41 } } }
        FCData.npcs[917] = { name = "Barrens Hermit", spots = { { 1413, 0.62, 0.38 } } }""")
    here = (DUSKWOOD, .3, .5)
    assert pick([915, 916], level=25, at=here, faction="H") == "Silverpine Trainer"
    assert pick([915, 902], level=25, at=here) == "Westfall Hermit", "at home it is the sooner one"
    assert pick([915, 916], level=25, at=(1436, .5, .5), faction="H") == "Westfall Hermit", "they are there already"
    assert pick([915, 903], level=25, at=here, faction="H") == "Westfall Hermit", "Felwood is above them"
    assert pick([915], level=25, at=here, faction="H") == "Westfall Hermit", "nobody else"
    fc.lua.execute("""FCData.taxi[80] = { name = "Ratchet, The Barrens", side = "B", c = 1414, x = -898.2, y = -3769.7,
        map = 1413, mx = 0.63, my = 0.37 }""")
    assert pick([917, 902], level=25, at=(TANARIS, .5, .3)) == "Barrens Hermit", "Ratchet's flight master serves both"
    fc.lua.execute("FCData.taxi[80].side = 'H'")
    assert pick([917, 902], level=25, at=(TANARIS, .5, .3)) == "Stormwind Trainer"


def test_on_a_ship_a_place_on_the_continents_map_is_not_where_they_are(fc, pick):
    fc.lua.execute("FCData.npcs[918] = { name = 'Waldor', spots = { { 1415, 0.4, 0.4 }, { 1431, 0.6, 0.6 } } }")
    assert pick([918, 902], level=60, at=(1415, .5, .5)) == "Stormwind Trainer"
    npc, spot, _ = fc.ns.Sources.Trainer(fc.lua.table(918), fc.lua.table_from(
        {"level": 60, "faction": "A", "zone": fc.lua.table(map=1415, x=.5, y=.5)}))
    assert (npc, spot[1]) == (918, DUSKWOOD)


# In the words of the pages ------------------------------------------------------------------------

def text(parts):
    return "".join(p.text for p in parts.values())


def test_the_recipe_page_names_that_trainer_and_what_he_asks_for(fc, state):
    here = state(level=35, zone_map=DARKSHORE, zone_xy=(.37, .44), faction="A")
    fc.lua.execute("FCData.recipes[2331].trainers = { 903, 902, 905 }")
    v = fc.ns.RecipeView.Build(2331, here)
    assert v.learn == "Trainer, skill 25 · costs 1s · nearest: Stormwind Trainer, Stormwind City"
    assert (v.learnTrainer.npc, v.learnTrainer.map) == (902, STORMWIND)
    fc.lua.execute("FCData.recipes[2331].trainers = { 905 }")
    v = fc.ns.RecipeView.Build(2331, here)
    assert v.learn == "Trainer, skill 25 · costs 1s · nearest: Meilosh, Felwood · needs Timbermaw Hold reputation"
    assert text(v.learnParts) == v.learn


RANKS = """FCData.ranks = { [197] = { { name = "Apprentice", from = 1, cap = 75 },
  { name = "Journeyman", from = 50, cap = 150, how = "trainer", cost = 500, level = 20, trainers = { %s } } } }"""


def rank_lines(fc, state, trainers, level, at=(DARKSHORE, .37, .44)):
    fc.lua.execute(RANKS % trainers)
    here = state(level=level, zone_map=at[0], zone_xy=at[1:], faction="A", professions=[(197, "Tailoring", 75, 75)])
    return [text(p) for p in fc.ns.ProfessionView.Build(197, here).steps[1].lines.values()]


@pytest.mark.parametrize("trainers, line", [
    ("903, 902, 905", "Nearest: Stormwind Trainer, Stormwind City · costs 5s"),
    ("905", "Nearest: Meilosh, Felwood · needs Timbermaw Hold reputation · costs 5s")])
def test_the_next_rank_names_that_trainer_too(fc, state, trainers, line):
    assert rank_lines(fc, state, trainers, 22) == [line]


def test_the_next_rank_looks_at_the_level_it_can_be_learned_at(fc, state):
    fc.lua.execute("FCData.npcs[913] = { name = 'Dabyrie Trainer', spots = { { 1437, 0.1, 0.6 } } }")   # from level 20
    assert rank_lines(fc, state, "904, 913", 12)[1] == "Nearest: Dabyrie Trainer, Wetlands · costs 5s"


def test_the_list_of_trainers_puts_those_you_cannot_use_yet_last(fc, state):
    fc.lua.execute("FCData.trainers[197] = { 906, 905, 903, 904, 902, 901, 908 }")
    here = state(level=20, zone_map=ELWYNN, zone_xy=(.42, .65), faction="A")
    rows = list(fc.ns.ProfessionView.Build(197, here).trainers.values())
    assert [r.name for r in rows] == ["Goldshire Trainer", "Stormwind Trainer", "Tanaris Trainer", "Felwood Trainer",
                                      "Meilosh", "Core Trainer"]
    assert [(r.where, r.says) for r in rows][-3:] == [
        ("Felwood", None), ("Felwood", "needs Timbermaw Hold reputation"), ("", None)], "the zone alone is the link"
    assert (rows[0].map, rows[0].x, rows[0].y) == (ELWYNN, .43, .65)


# The real pack: every crafting profession, levels 5 to 60, from the starting towns and capitals -------------

TOWNS = {"A": {"Goldshire": (1429, .42, .65), "Kharanos": (1426, .47, .52), "Dolanaar": (1438, .56, .58),
               "Stormwind": (1453, .6, .6), "Ironforge": (1455, .5, .5), "Darnassus": (1457, .5, .5)},
         "H": {"Razor Hill": (1411, .52, .42), "Bloodhoof Village": (1412, .47, .6), "Brill": (1420, .6, .52),
               "Orgrimmar": (1454, .5, .6), "Thunder Bluff": (1456, .47, .5), "Undercity": (1458, .65, .45)}}
CRAFTS = (129, 164, 165, 171, 185, 197, 202, 333)
FAR = {"Meilosh", "Master Mycologist Shurome", "Kaylaena Springwhisper"}


@pytest.fixture(scope="module")
def real():
    if not (PACK / "ForeverCompendium_Data.toc").exists():
        pytest.skip("ForeverCompendium_Data is absent")
    fc = FC()
    for line in (PACK / "ForeverCompendium_Data.toc").read_text(encoding="utf-8").splitlines():
        if line.strip().endswith(".lua"):
            fc._run(PACK / line.strip(), ("ForeverCompendium_Data", fc.lua.table()))
    fc.load_core()
    fc.ns.Data = fc.lua.globals().FCData
    fc.ns.Data.npcs[11557].needs = "Timbermaw Hold"         # Meilosh; the pack says so itself once it is rebuilt
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    return fc


def lists_of(real):
    """(profession, what is taught, its trainers): every rank, and ten recipes spread over the skill range."""
    d = real.ns.Data
    for line in CRAFTS:
        for rank in d.ranks[line].values():
            if rank.trainers:
                yield d.professions[line].name, rank.name, rank.trainers, rank.level or 0
        taught = sorted((r.learn, s, r) for s, r in d.recipes.items()
                        if r.skillLine == line and r.trainers and r.learn and not r.unlisted)
        for learn, _, r in taught[::max(1, len(taught) // 10)][:10]:
            yield d.professions[line].name, r.name, r.trainers, 0


def reachable(real, npc, level, town):
    d = real.ns.Data
    rec = d.npcs[npc]
    if rec.needs or rec.closed:
        return False
    if not rec.spots:
        return d.dungeons[rec.dungeon].suggested[1] <= level
    return any(s[1] == town or (d.maps[s[1]].low or 0) <= level for s in rec.spots.values() if d.maps[s[1]].rect)


@pytest.mark.parametrize("faction", ["A", "H"])
def test_the_named_trainer_is_one_the_character_can_reach(real, faction):
    d, asked, astray = real.ns.Data, 0, []
    for level in (5, 15, 22, 35, 48, 60):
        for town, (at, x, y) in TOWNS[faction].items():
            here = real.lua.table_from({"level": level, "faction": faction, "zone": real.lua.table(map=at, x=x, y=y)})
            for prof, what, trainers, needed in lists_of(real):
                asked += 1
                npc = real.ns.Sources.Trainer(trainers, here, needed)[0]
                ours = [t for t in trainers.values() if d.npcs[t].side in (None, faction)]
                if any(reachable(real, t, max(level, needed), at) for t in ours) \
                        and not reachable(real, npc, max(level, needed), at):
                    astray.append((prof, what, level, town, d.npcs[npc].name))
                assert npc is None if not ours else npc in ours
                if npc and d.npcs[npc].name in FAR:
                    assert level >= 48 or all(d.npcs[t].name in FAR for t in ours), (prof, what, level, town)
    assert asked > 3000 and astray == []


def test_the_reported_cases(real):
    def rank(line, level, faction, town):
        at, x, y = TOWNS[faction][town] if town in TOWNS[faction] else (1439, .37, .44)
        here = real.lua.table_from({"level": level, "faction": faction, "zone": real.lua.table(map=at, x=x, y=y)})
        expert = next(r for r in real.ns.Data.ranks[line].values() if r.name == "Expert")
        return real.ns.Data.npcs[real.ns.Sources.Trainer(expert.trainers, here, expert.level)[0]].name
    assert rank(197, 35, "H", "Orgrimmar") == "Josef Gregorian"                  # was Meilosh, Felwood
    assert rank(171, 35, "H", "Orgrimmar") == "Doctor Herbert Halsey"            # was Shurome, Felwood
    assert rank(202, 35, "A", "Darnassus") == "Springspindle Fizzlegear"         # was Kaylaena, Mount Hyjal
    assert rank(171, 22, "A", "Auberdine") in ("Ainethil", "Sylvanna Forestmoon")
    assert rank(197, 22, "A", "Auberdine") in ("Georgio Bolero", "Lawrence Schneider")
    assert rank(197, 50, "A", "Darnassus") != "Meilosh"


def test_horde_alchemists_are_not_sent_to_westfall(real):
    """With the flight points a young character has: from Mulgore, the Barrens and Thousand Needles."""
    d, lua = real.ns.Data, real.lua
    potion = next(r for r in d.recipes.values() if r.name == "Lesser Discolored Healing Potion")
    names = {d.npcs[t].name for t in potion.trainers.values()}
    assert "Odd Child" in names and len(names) > 1
    points = {t.name.split(",")[0]: i for i, t in d.taxi.items() if t.side == "H"}
    known, asked = real.ns.Travel.Known, set()
    try:
        for learned in (["Undercity"], ["Orgrimmar", "Crossroads"], ["Orgrimmar", "Crossroads", "Undercity"]):
            ids = lua.table_from({points[name]: True for name in learned})
            real.ns.Travel.Known = lua.eval("function(ids) return function() return ids end end")(ids)
            for at, x, y in ((1412, .47, .6), (1413, .52, .3), (1441, .45, .5), (1454, .5, .6)):
                here = lua.table_from({"level": 12, "faction": "H", "zone": lua.table(map=at, x=x, y=y)})
                asked.add(d.npcs[real.ns.Sources.Trainer(potion.trainers, here)[0]].name)
    finally:
        real.ns.Travel.Known = known
    assert asked == names - {"Odd Child"}


def test_beginners_in_a_starting_town_stay_there(real):
    d = real.ns.Data
    for faction, towns in TOWNS.items():
        for town, (at, x, y) in towns.items():
            here = real.lua.table_from({"level": 5, "faction": faction, "zone": real.lua.table(map=at, x=x, y=y)})
            for line in CRAFTS:
                ours = [t for t in d.trainers[line].values() if d.npcs[t].side in (None, faction) and d.npcs[t].spots
                        and any(s[1] == at for s in d.npcs[t].spots.values())]
                if ours:
                    assert real.ns.Sources.Trainer(d.trainers[line], here)[0] in ours, (town, line)


def test_the_panels_button_leads_to_the_trainer_its_text_names(fc, state):
    """The text took the reachable trainer and the button the nearest one: 342 of 1,728 ranks (2026-12-22)."""
    fc.lua.execute("""FCData.ranks = FCData.ranks or {}
        FCData.ranks[197] = { { name = "Apprentice", from = 1, cap = 75, how = "trainer" },
            { name = "Journeyman", from = 50, cap = 150, how = "trainer", trainers = { 903, 902, 907 } } }""")
    here = dict(level=20, faction="A", professions=[(197, "Tailoring", 75, 75)], open=197, zone_map=DARKSHORE, zone_xy=(.5, .1))
    fc.lua.execute("FCData.maps[1439].low = 10")
    card = fc.ns.HelperView.Build(197, state(**here)).now
    said = "".join(p.text for line in card.lines.values() for p in line.values())
    assert "Nearest: Stormwind Trainer, Stormwind City" in said
    assert (card.action.place.label, card.action.place.map) == ("Stormwind Trainer", STORMWIND)
    fc.ns.Data.ranks[197][2].trainers = fc.lua.table_from([907])
    card = fc.ns.HelperView.Build(197, state(**here)).now
    door = fc.ns.Data.dungeons.deadmines.entrance
    assert (card.action.place.label, card.action.place.map, card.action.place.x) == ("Annora", door.map, door.x), \
        "to the entrance, for one inside a dungeon"
    fc.ns.Data.ranks[197][2].trainers = fc.lua.table_from([906])
    assert fc.ns.HelperView.Build(197, state(**here)).now.action is None, "nobody is sent into a closed raid"


@pytest.mark.parametrize("faction, at", [("A", (1453, .5, .5)), ("A", (1437, .1, .6)), ("H", (1454, .5, .65)), ("H", (1434, .3, .75))])
def test_on_the_real_pack_every_rank_button_leads_to_the_one_named(faction, at):
    fc = FC()
    for line in (PACK / "ForeverCompendium_Data.toc").read_text(encoding="utf-8").splitlines():
        if line.strip().endswith(".lua"):
            fc._run(PACK / line.strip(), ("ForeverCompendium_Data", fc.lua.table()))
    fc.load_core()
    data = fc.ns.Data = fc.lua.globals().FCData
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    t, wrong, seen = fc.lua.table_from, [], 0
    for skill_line, prof in data.professions.items():
        for level in (10, 35, 60):
            for cap in (75, 150, 225):
                here = t({"level": level, "faction": faction, "zone": t({"map": at[0], "x": at[1], "y": at[2]}),
                          "professions": t([t({"skillLine": skill_line, "name": prof.name, "skill": cap, "max": cap})])})
                card = fc.ns.HelperView.Build(skill_line, here).now
                if not (card.action and card.action.kind == "map"):
                    continue
                seen += 1
                said = "".join(p.text for line in card.lines.values() for p in line.values())
                if card.action.place.label not in said:
                    wrong.append((prof.name, level, cap, card.action.place.label, said))
    assert seen > 40 and wrong == []
