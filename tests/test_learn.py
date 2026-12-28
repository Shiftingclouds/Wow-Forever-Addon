"""What the addon learns from the player's own play (owner's request, 2026-12-28)."""
import pytest

from test_leveling import judge, quests  # noqa: F401  (fixture)
from test_farms import setup  # noqa: F401  (fixture)


@pytest.fixture
def learn(quests):  # noqa: F811
    quests.L = quests.ns.Learn
    quests.L.Reset(0)
    quests.L.Progress(quests.lua.table(), 0)
    quests.t = lambda **kw: quests.lua.table_from({int(k[1:]): v for k, v in kw.items()})
    quests.set = lambda *ids: quests.lua.table_from({i: True for i in ids})
    return quests


def test_a_quest_is_timed_from_step_to_step(learn):
    L = learn.L
    L.Accepted(1, 100)                      # the way to the giver is not counted
    L.Progress(learn.t(q1=3), 160)
    L.Progress(learn.t(q1=8), 220)
    L.TurnedIn(1, learn.set(1), 250)
    assert list(L.QuestTime(1)) == [150, 1]
    L.Accepted(1, 300)
    L.TurnedIn(1, learn.set(), 350)
    assert list(L.QuestTime(1)) == [100, 2], "the average"


def test_quests_done_side_by_side_share_the_time(learn):
    L = learn.L
    L.Accepted(1, 0)
    L.Accepted(2, 0)
    L.Progress(learn.t(q1=1, q2=0), 60)
    L.Progress(learn.t(q1=1, q2=1), 100)
    L.TurnedIn(1, learn.set(1, 2), 160)     # the way back is for both
    L.TurnedIn(2, learn.set(2), 160)
    assert L.QuestTime(1)[0] == 90 and L.QuestTime(2)[0] == 70, "160 seconds together, as played"


def test_a_break_does_not_count(learn):
    L = learn.L
    L.Accepted(1, 0)
    L.Progress(learn.t(q1=1), 100)
    L.Away(True, 110)
    L.Away(False, 5000)
    L.TurnedIn(1, learn.set(1), 5060)
    assert L.QuestTime(1)[0] == 160
    L.Accepted(2, 6000)
    L.TurnedIn(2, learn.set(2), 60000)
    assert L.QuestTime(2)[0] == 480, "never more than eight minutes in one go"


def test_what_was_done_before_login_is_no_progress(learn):
    L = learn.L
    L.Accepted(1, 0)
    L.Reset(1000)
    L.Progress(learn.t(q1=5), 1010)
    L.Progress(learn.t(q1=6), 1030)
    L.TurnedIn(1, learn.set(1), 1040)
    assert L.QuestTime(1)[0] == 40


def test_a_quest_given_up_or_never_seen_taken_is_not_timed(learn):
    L = learn.L
    L.Accepted(1, 0)
    L.Dropped(1)
    L.TurnedIn(1, learn.set(1), 100)
    L.TurnedIn(2, learn.set(2), 200)
    assert L.QuestTime(1) is None and L.QuestTime(2) is None


def test_switched_off_it_learns_nothing(learn):
    learn.ns.DB().learnOff = True
    L = learn.L
    L.Accepted(1, 0)
    L.TurnedIn(1, learn.set(1), 100)
    L.Loot(loot(learn, ("a", 110, 2589)), 1420, 10)
    assert L.QuestTime(1) is None and L.Drops(110, 2589) is None


def test_my_own_time_changes_the_verdict_for_every_character(learn):
    assert judge(learn, 1).verdict == "best"
    learn.ns.DB().learnedQuests = learn.lua.table_from({1: learn.lua.table(n=1, s=3600), 2: learn.lua.table(n=1, s=3600)})
    j = judge(learn, 1)
    assert j.verdict == "skip" and j.mine == 3600


def test_estimates_follow_once_enough_quests_are_timed(learn):
    L = learn.L
    guess = lambda quest: 100
    learn.ns.DB().learnedQuests = learn.lua.table_from({n: learn.lua.table(n=1, s=50) for n in range(1, 5)})
    assert list(L.Factor(guess)) == [1, 4]
    learn.ns.DB().learnedQuests[5] = learn.lua.table(n=1, s=50)
    assert list(L.Factor(guess)) == [.5, 5]
    before = learn.ns.Leveling
    assert judge(learn, 9).verdict == "best", "being fast at everything changes no order"
    assert before.Route(before.Who(), 1)[1].minutes > 0


# Loot --------------------------------------------------------------------------------------------------

def loot(fc, *found):
    return fc.lua.table_from([fc.lua.table(guid=g, npc=n, **({"copper": -i} if i < 0 else {"item": i, "count": 1}))
                              for g, n, i in found])


def test_drops_are_counted_once_a_corpse(learn):
    L = learn.L
    L.Loot(loot(learn, ("a", 110, 2589), ("a", 110, 2589), ("b", 110, 2320)), 1420, 0)
    L.Loot(loot(learn, ("a", 110, 2589)), 1420, 5)
    assert list(L.Drops(110, 2589)) == [1, 2]
    assert L.Drops(111, 2589) is None


def test_my_loots_are_laid_over_the_recorded_chance(learn):
    L = learn.L
    learn.ns.DB().learnedDrops = learn.lua.table_from({110: learn.lua.table(n=50, i=learn.lua.table_from({2589: 40}))})
    assert L.Chance(110, 2589, 40, 50) == 60, "50 recorded at 40%, 50 of mine at 80%"
    assert L.Chance(111, 2589, 40, 50) == 40
    assert L.Chance(110, 2589, None, None) == 80


def test_an_hour_in_a_zone(learn):
    L = learn.L
    learn.lua.execute("local ns = ... ns.Prices.Quote = function() return nil end ns.Game.SellPrice = function() return 10 end", learn.ns)
    for i in range(61):
        L.Loot(loot(learn, (f"g{i}", 110, 2589), (f"g{i}", 110, -90)), 1420, i * 10)
    z = L.Zones()[1]
    assert (z.map, z.corpses, z.seconds) == (1420, 61, 615)
    assert round(z.rate) == round(61 * 100 * 3600 / 615)
    L.Loot(loot(learn, ("late", 110, -90)), 1420, 99999)
    assert L.Zones()[1].seconds == 630, "a break is not farming"


def test_a_damaged_save_does_no_harm(learn):
    db = learn.ns.DB()
    db.learnedQuests, db.learnedDrops, db.learnedZones = 5, learn.lua.table_from({110: 7}), learn.lua.table_from({1420: 1})
    L = learn.L
    assert L.QuestTime(1) is None and L.Drops(110, 1) is None and len(L.Zones()) == 0
    L.Loot(loot(learn, ("x", 110, 2589)), 1420, 0)
    assert list(L.Drops(110, 2589)) == [1, 1]


def test_the_loot_window_is_read(fc):
    fc.load_core()
    fc.lua.execute("""
        GOLD_AMOUNT, SILVER_AMOUNT, COPPER_AMOUNT = "%d Gold", "%d Silver", "%d Copper"
        local wolf, thief = "Creature-0-1-2-3-299-0001", "Creature-0-1-2-3-300-0002"
        local slots = { {wolf, "3 Silver\\n40 Copper"}, {wolf, "Pelt", 2, "|Hitem:750::|h"}, {thief, "Key", 1, "|Hitem:9::|h"},
            {"GameObject-0-1-2-3-1731-0003", "Ore", 1, "|Hitem:2770::|h"} }
        GetNumLootItems = function() return #slots end
        GetLootSourceInfo = function(i) return slots[i][1], 1 end
        GetLootSlotInfo = function(i) return 1, slots[i][2], slots[i][3] or 0 end
        GetLootSlotLink = function(i) return slots[i][4] end
        UnitGUID = function() return thief end
        UnitIsDead = function() return false end
    """)
    found = [dict(e.items()) for e in fc.ns.Game.Loot().values()]
    wolf = "Creature-0-1-2-3-299-0001"
    assert found == [{"guid": wolf, "npc": 299, "copper": 340}, {"guid": wolf, "npc": 299, "item": 750, "count": 2}], \
        "not from a vein, and not what a thief takes from the living"


def test_the_game_drives_it(learn):
    learn.lua.execute("""
        local ns = ...
        now, progress = 0, {}
        GetTime = function() return now end
        ns.Game.QuestProgress = function() return progress end
        WowStub.Fire("PLAYER_LOGIN") WowStub.Fire("QUEST_LOG_UPDATE")
        now = 10 WowStub.Fire("QUEST_ACCEPTED", 1)
        now = 70 progress = {[1] = 1} WowStub.Fire("QUEST_LOG_UPDATE")
        now = 90 WowStub.Fire("QUEST_TURNED_IN", 1, 800, 0) WowStub.Fire("QUEST_REMOVED", 1)
    """, learn.ns)
    assert list(learn.L.QuestTime(1)) == [80, 1]
