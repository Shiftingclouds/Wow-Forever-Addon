"""The Leveling page: the best quests, those to skip, the rewards, the route and the other characters
(owner's request, 2026-12-28)."""
import pytest

from conftest import FC
from test_farms import setup  # noqa: F401  (fixture)

WORLD = """
    local d = ...
    d.maps[947] = {name="Azeroth"}
    d.maps[1415] = {name="Eastern Kingdoms", parent=947}
    d.maps[1420] = {name="Tirisfal Glades", low=1, high=10, parent=1415, rect={0,3000,0,3000}}
    d.maps[1421] = {name="Silverpine Forest", low=10, high=20, parent=1415, rect={0,3000,3000,6000}}
    d.questPar = {}
    for level = 1, 60 do d.questPar[level] = 100 end
    d.questHubs = { {map=1420,x=.5,y=.5,name="Brill"}, {map=1421,x=.5,y=.5,name="The Sepulcher"}, {map=1420,x=.9,y=.9} }
    d.questGear = { [2996] = {5,4,1,30,2,8,0,0}, [2320] = {5,4,4,30,2,8,0,0}, [2589] = {18,1,0,5,1,0,0,10},
        [2321] = {18,11,2,5,1,0,0,10} }
    local function q(name, more)
        local r = {name=name, level=10, min=8, xp=800, work=240, walk=60, hub=1,
            start={who="Deathguard", map=1420, x=.5, y=.5}, stop={who="Deathguard", map=1420, x=.5, y=.5},
            go={{map=1420, x=.55, y=.5, n=8, what="Bat"}}}
        for k, v in pairs(more or {}) do r[k] = v end
        return r
    end
    d.quests = {
        [1] = q("Bats"),                                             -- 800 XP in about 4 minutes
        [2] = q("More Bats", {any={1}}),
        [3] = q("A Long Letter", {xp=80, work=24, walk=900}),
        [4] = q("The Robe", {xp=300, work=600, walk=300, choice={2996, 2320}}),
        [5] = q("Alliance Only", {side="A"}),
        [6] = q("For Mages", {classes=128, own=true, xp=200}),
        [7] = q("Old News", {level=2, min=1}),
        [8] = q("The Deep", {dungeon="The Pit", elite=true}),
        [9] = q("Worgs", {hub=2, start={who="Ranger", map=1421, x=.5, y=.5}, stop={who="Ranger", map=1421, x=.5, y=.5}}),
        [10] = q("The Ogre", {elite=true}),
        [11] = q("Later", {min=11, level=12}),
        [12] = q("Tailors", {skill={197, 200}}),
    }
"""


@pytest.fixture
def quests(setup):  # noqa: F811
    fc = setup
    fc.lua.execute(WORLD, fc.ns.Data)
    fc.log, fc.done, fc.worn, fc.xp = {}, set(), 10, (100, 1000, 0)
    fc.game(Faction=lambda: "H", Class=lambda: "WARLOCK", ClassID=lambda: 9, RaceID=lambda: 5,
            Experience=lambda: fc.xp, Resting=lambda: False, WornLevel=lambda slot: fc.worn,
            UpgradeGain=lambda item: None, QuestLog=lambda: fc.lua.table_from(fc.log),
            QuestsDone=lambda: fc.lua.table_from({i: True for i in fc.done}))
    fc.ns.State.Refresh()
    return fc


def judge(fc, quest):
    return fc.ns.Leveling.Judge(quest, fc.ns.Leveling.Who())


def listed(found):
    return [r.quest for r in found.values()]


def test_the_fast_one_is_worth_it_and_the_long_walk_is_not(quests):
    assert judge(quests, 1).verdict == "best"
    j = judge(quests, 3)
    assert (j.verdict, j.why) == ("skip", "a long way for 80 XP")


def test_a_reward_worth_having_is_never_skipped(quests):
    j = judge(quests, 4)
    assert (j.verdict, j.reward.item, j.reward.levels) == ("miss", 2996, 20), "the cloth, not the plate"
    quests.worn = 30
    assert judge(quests, 4).verdict == "skip", "what is worn is as good"


def test_a_big_bag_is_a_prize_and_a_quiver_only_for_a_hunter(quests):
    quests.lua.execute("local d = ... d.quests[1].fixed, d.quests[2].fixed = {2589}, {2321}", quests.ns.Data)
    assert (judge(quests, 1).verdict, judge(quests, 1).reward.bag) == ("miss", 10)
    assert judge(quests, 2).reward is None
    quests.game(Class=lambda: "HUNTER", ClassID=lambda: 3)
    quests.ns.State.Refresh()
    assert judge(quests, 2).reward.item == 2321


def test_a_better_judge_of_gear_is_asked_first(quests):
    quests.game(UpgradeGain=lambda item: 0.12 if item == 2996 else None)
    assert judge(quests, 4).reward.gain == .12
    quests.game(UpgradeGain=lambda item: -0.2)
    assert judge(quests, 4).reward is None


def test_a_poor_step_to_a_good_reward_is_not_skipped(quests):
    quests.lua.execute("local d = ... d.quests[4].any = {3}", quests.ns.Data)
    j = judge(quests, 3)
    assert j.verdict != "skip" and j.opens.quest == 4


def test_what_is_too_low_is_left(quests):
    share = quests.ns.Leveling.Share
    assert [round(share(10, n), 1) for n in (9, 15, 16, 17, 18, 19, 20, 30)] == [1, 1, .8, .6, .4, .2, .1, .1]
    assert (judge(quests, 7).verdict, judge(quests, 7).why) == ("skip", "too low for you now")


def test_my_own_mark_wins_and_the_same_again_takes_it_off(quests):
    L = quests.ns.Leveling
    L.Mark(1, "skip")
    assert (judge(quests, 1).verdict, judge(quests, 1).why) == ("skip", "your choice")
    L.Mark(1, "skip")
    assert judge(quests, 1).verdict == "best"
    L.Mark(3, "do")
    assert judge(quests, 3).verdict == "good"


def test_the_route_leaves_out_what_is_not_for_me(quests):
    L = quests.ns.Leveling
    stops = list(L.Route(L.Who(), 6).values())
    assert stops[0].name == "Brill, Tirisfal Glades"
    first = listed(stops[0].rows)
    assert first[:2] == [1, 2] or {1, 2} <= set(first), "and what opens there on the way"
    seen = {n for s in stops for n in listed(s.rows)}
    assert not seen & {3, 5, 6, 7, 8, 10, 12}
    assert 9 in seen, "the next town follows"
    assert stops[0]["from"] == 10.1 and stops[0].to > 11


def test_what_is_done_or_in_the_log_is_not_offered_again(quests):
    L = quests.ns.Leveling
    quests.done, quests.log = {1}, {2: "active"}
    seen = {n for s in L.Route(L.Who(), 6).values() for n in listed(s.rows)}
    assert not seen & {1, 2}


def test_at_the_top_there_is_no_route(quests):
    quests.game(Level=lambda: 60)
    quests.ns.State.Refresh()
    L = quests.ns.Leveling
    assert len(L.Route(L.Who(), 6)) == 0


def test_the_log_puts_what_is_ready_first(quests):
    L = quests.ns.Leveling
    quests.log = {1: "active", 9: "ready", 999: "active"}
    rows, ready = L.Log(L.Who())
    assert listed(rows) == [9, 1] and ready == 800


def test_the_next_step_hands_in_does_or_takes(quests):
    L = quests.ns.Leveling
    def step():
        who = L.Who()
        n = L.Next(who, L.Route(who, 6))
        return n.verb, n.quest
    assert step()[0] == "Take"
    quests.lua.execute("local d = ... d.quests[9].go[1] = {map=1421, x=.5, y=.6, what='Worg'}", quests.ns.Data)
    quests.log = {9: "active"}
    quests.done = {1, 2, 4, 11}
    assert step() == ("Do", 9)
    quests.log = {9: "ready"}
    assert step() == ("Hand in", 9)


def test_the_prizes_the_skips_and_the_dungeons(quests):
    L = quests.ns.Leveling
    who = L.Who()
    assert listed(L.Prizes(who)) == [4]
    assert set(listed(L.Skips(who))) == {3, 7}
    pit = L.Dungeons(who)[1]
    assert (pit.name, listed(pit.rows), pit.xp) == ("The Pit", [8], 800)


def test_a_class_quest_is_for_its_class(quests):
    quests.game(Class=lambda: "MAGE", ClassID=lambda: 8)
    quests.ns.State.Refresh()
    assert (judge(quests, 6).verdict, judge(quests, 6).why) == ("miss", "a quest for your class")
    assert 6 in listed(quests.ns.Leveling.Prizes(quests.ns.Leveling.Who()))


def test_other_characters_gain_rest_while_away(quests):
    L = quests.ns.Leveling
    quests.xp = (250, 1000, 100)
    quests.game(Resting=lambda: True)
    L.Remember(1000000, "Brill")
    me = L.Characters(1000000 + 2 * 86400)[1]
    assert (me.level, me.share, me.next, me.full) == (10, .25, "Brill", False)
    assert round(me.rested, 2) == .4, "a tenth it had, and 15% of a level a day in an inn"
    assert L.Characters(1000000 + 30 * 86400)[1].rested == 1.5, "never more than one and a half"


def test_a_page_of_characters_survives_a_damaged_save(quests):
    quests.lua.execute("local ns = ... ns.DB().characters = {['A-B']=5, ['C-D']={level='x'}, ['E-F']={level=12}}", quests.ns)
    assert [c.name for c in quests.ns.Leveling.Characters(5).values()] == ["E"]


def test_xp_an_hour_counts_over_a_level(quests):
    L = quests.ns.Leveling
    quests.xp = (900, 1000, 0)
    L.Watch(0)
    quests.game(Level=lambda: 11)
    quests.xp = (100, 1200, 0)
    L.Watch(600)
    assert L.Rate(100) is None, "too early to say"
    assert L.Rate(600) == 1200


# The page ------------------------------------------------------------------------------------------

@pytest.fixture
def page():
    fc = FC()
    fc.load_all()
    fc.ns.UI.EnsureData()
    fc.lua.execute(WORLD, fc.ns.Data)
    fc.log, fc.done = {}, set()
    fc.game(Faction=lambda: "H", Class=lambda: "WARLOCK", ClassID=lambda: 9, RaceID=lambda: 5, Level=lambda: 10,
            Experience=lambda: (100, 1000, 500), Resting=lambda: False, WornLevel=lambda slot: 10,
            UpgradeGain=lambda item: None, QuestLog=lambda: fc.lua.table_from(fc.log),
            QuestsDone=lambda: fc.lua.table_from({i: True for i in fc.done}), Character=lambda: "Test-A",
            Zone=lambda: fc.lua.table(map=1420, x=.5, y=.5, name="Tirisfal Glades", inInstance=False))
    fc.ns.State.Refresh()
    fc.ns.UI.Open("leveling")
    fc.page = fc.ns.UI.PageFrame("leveling")
    return fc


def show(fc, mode):
    fc.page.mode = mode
    fc.page.Apply(fc.page, True)
    return list(fc.page.list["items"].values())


def test_every_tab_draws(page):
    for mode in ("route", "prizes", "skips", "dungeons", "characters"):
        assert show(page, mode), mode
        assert not page.page.empty.IsShown(page.page.empty)
    assert "Level 10" in page.page.status.text and "900 XP to go" in page.page.status.text


def test_the_filter_drops_headings_with_nothing_under_them(page):
    show(page, "route")
    page.page.SetFilter(page.page, " WORGS ")
    items = list(page.page.list["items"].values())
    assert len(items) == 2 and items[0].head and items[1].quest == 9
    page.page.SetFilter(page.page, "nothing like it")
    assert page.page.empty.IsShown(page.page.empty)


def test_skip_and_do_it_anyway(page):
    show(page, "route")
    rows = [r for r in page.page.list.rows.values() if r.record.quest == 1]
    rows[0].mark.scripts.OnClick(rows[0].mark)
    assert 1 in [r.quest for r in show(page, "skips")]
    assert page.page.reset.IsShown(page.page.reset)
    page.page.reset.scripts.OnClick(page.page.reset)
    assert 1 not in [r.quest for r in show(page, "skips")]


def test_the_command_opens_it(page):
    page.ns.UI.Open("home")
    page.lua.globals().SlashCmdList.FOREVERCOMPENDIUM("level")
    assert page.page.IsVisible(page.page)


def test_a_word_in_chat_when_a_quest_is_offered(page):
    page.lua.execute("local ns = ... said = {} ns.Print = function(t) said[#said + 1] = t end", page.ns)
    g = page.lua.globals()
    def offer(quest):
        page.lua.execute(f"GetQuestID = function() return {quest} end")
        g.WowStub.Fire("QUEST_DETAIL")
        lines = list(g.said.values())
        g.said = page.lua.table()
        return lines
    assert offer(3) == ["A Long Letter: you can skip this one, a long way for 80 XP."]
    assert offer(3) == [], "said once"
    assert offer(4)[0].startswith("The Robe: don't miss it, it gives ")
    assert offer(9) == [], "nothing to say about an ordinary one"
    page.ns.DB().questHintOff = True
    assert offer(7) == []


def test_a_dungeon_quest_is_not_skipped_for_the_way_there(page):
    page.ns.Data.quests[8].walk = 5000
    show(page, "dungeons")
    assert [r.judge.verdict for r in page.page.list["items"].values() if r.quest == 8] == ["good"]


def test_the_guide_pins_the_next_step_once(page):
    page.lua.execute("local ns = ... pins = {} ns.Waypoint.Place = function(m, x, y, l) pins[#pins + 1] = l return true end", page.ns)
    pins = page.lua.globals().pins
    page.ns.UI.Leveling.Guide(False)
    assert len(pins) == 0, "off until it is asked for"
    page.page.guide.scripts.OnClick(page.page.guide)
    assert len(pins) == 1
    page.ns.UI.Leveling.Guide(False)
    assert len(pins) == 1, "the same step is not said twice"
