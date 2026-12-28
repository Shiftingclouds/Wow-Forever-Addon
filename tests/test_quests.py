"""The quests for the Leveling page: what the builder makes of ForeverDB (owner's request, 2026-12-28)."""
from fc_tools import quests
from fc_tools.quests import ALLIANCE, HORDE, build, counts, gear, pace, races

ZONES = {1429: {"map": 0, "minX": 0, "maxX": 5000, "minY": 0, "maxY": 5000, "name": "Elwynn Forest"},
         1411: {"map": 1, "minX": 0, "maxX": 1000, "minY": 0, "maxY": 1000, "name": "Durotar"}}


class Spots:
    """Stands in for fc_tools.sources.Places: who stands where."""
    zones = ZONES

    def __init__(self, at):
        self.at = at

    def points(self, keys):
        out = {}
        for key in keys:
            for m, x, y in self.at.get(key, ()):
                out.setdefault(m, []).append((x, y))
        return out


def world(**more):
    """Four quests: kills next door, a letter to the far end, an escort, and one of a holiday."""
    db = {
        "quest": {1: ["Wolves", 5, 3], 2: ["A Letter", 5, 3], 3: ["The Lost Guard", 5, 3], 4: ["Feast", 5, 3],
                  5: ["Second Wolves", 6, 4]},
        "qx": {1: {8: [10]}, 2: {}, 3: {}, 4: {11: -22}, 5: {3: [1], 4: [99], 8: [10]}},
        "qrw": {1: [50, 400, [700], []], 2: [0, 400, [], []], 3: [0, 400, [], []], 4: [0, 400, [], []], 5: [0, 500, [], []]},
        "qg": {n: ["c1"] for n in (1, 2, 3, 4, 5)}, "qe": {1: ["c1"], 2: ["c2"], 3: ["c1"], 4: ["c1"], 5: ["c1"]},
        "npc": {1: ["Marshal", 0, 0, 0, None], 2: ["Baker", 0, 0, 0, None], 10: ["Timber Wolf", 5, 5, 0, 0]},
        "obj": {}, "item": {}, "qflag": {}, "qgone": {}, "qnoclient": {},
    }
    db.update(more)
    places = Spots({"c1": [(1429, .5, .5)], "c2": [(1429, .5, .95)], "c10": [(1429, .52, .5), (1429, .53, .5)]})
    texts = {1: "Kill 8 Timber Wolves.", 2: "Take the letter to the Baker.", 3: "Escort the guard back.",
             5: "Kill 12 Timber Wolves."}
    return build(db, places, {"objectives": texts}, {}, {})


def test_the_words_of_a_quest_say_how_many():
    assert counts("Slay 15 Defias Trappers and 8 Defias Smugglers.", ["Defias Trapper", "Defias Smuggler"]) == [15, 8]
    assert counts("Bring ten Wolf Meats to him", ["Wolf Meat"]) == [10]
    assert counts("Find the lost ring.", ["Lost Ring"]) == [1]


def test_races_give_the_side_and_name_them_only_when_some_are_left_out():
    assert races(None) == (None, None)
    assert races(ALLIANCE) == ("A", None)
    assert races(HORDE) == ("H", None)
    assert races(ALLIANCE | HORDE) == (None, None)
    assert races(1 | 4) == ("A", [1, 3])


def test_kills_next_door_beat_a_long_walk():
    q = world()["quests"]
    assert q[1]["go"] == [{"map": 1429, "x": .52, "y": .5, "n": 8, "what": "Timber Wolf"}] or q[1]["go"][0]["n"] == 8
    assert q[1]["kills"] == 8
    assert q[2]["walk"] > 60 and "go" not in q[2]
    assert pace(q[1]) > pace(q[2])


def test_an_escort_takes_its_time_and_a_holiday_is_no_way_to_level():
    q = world()["quests"]
    assert q[3]["work"] >= quests.NO_IDEA
    assert 4 not in q


def test_what_is_gone_from_the_game_is_left_out():
    assert 1 not in world(qgone={1: True})["quests"]
    assert 1 not in world(qreplaced={1: 5})["quests"]


def test_a_forerunner_nobody_can_do_does_not_block_the_next():
    q = world()["quests"]
    assert q[5]["any"] == [1] and "all" not in q[5]


def test_only_times_measured_twice_count():
    assert "took" not in world(qwk={1: [90, 1]})["quests"][1]
    assert world(qwk={1: [90, 3]})["quests"][1]["took"] == 90


def test_givers_who_stand_together_are_one_stop():
    built = world()
    assert {built["quests"][n]["hub"] for n in (1, 2, 3, 5)} == {1}
    assert built["questHubs"][1] == {"map": 1429, "x": .5, "y": .5}


def test_every_level_has_a_yardstick():
    par = world()["questPar"]
    assert set(par) == set(range(1, 61)) and all(isinstance(n, int) for n in par.values())


def test_grinding_does_not_make_a_quest_good():
    few = dict(xp=100, level=10, work=600, walk=0, kills=2)
    many = dict(few, kills=500)
    assert pace(many) == 3 * 100 * 60 / 600
    assert pace(few) < pace(many)


def test_gear_keeps_what_can_be_worn_and_bags():
    row = dict(AllowableClass="-1", ItemLevel="12", OverallQualityID="2", RequiredLevel="7", ContainerSlots="0")
    sparse = {1: dict(row, InventoryType="5"), 2: dict(row, InventoryType="0"),
              3: dict(row, InventoryType="18", ContainerSlots="8"), 4: dict(row, InventoryType="19")}
    kinds = {i: dict(ClassID="4", SubclassID="2") for i in sparse}
    assert gear([1, 2, 3, 4], sparse, kinds) == {1: [5, 4, 2, 12, 2, 7, 0, 0], 3: [18, 4, 2, 12, 2, 7, 0, 8]}
