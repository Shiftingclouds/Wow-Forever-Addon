import pytest


@pytest.fixture
def fc(fc):
    fc.load_core()
    fc.data()
    return fc


def test_snapshot_and_change_notification(fc):
    fc.game(Level=lambda: 22, Professions=lambda: fc.lua.table(fc.lua.table(skillLine=197, name="Tailoring", skill=30, max=75)),
            Zone=lambda: fc.lua.table(map=1436, name="Westfall", subzone="Moonbrook", inInstance=False),
            OpenProfession=lambda: None, TrackedQuestTitle=lambda: None, KnowsSpell=lambda s: s == 2963)
    calls = []
    fc.ns.State.OnChange(lambda: calls.append(1))
    fc.ns.State.Refresh(); fc.ns.State.Refresh()
    assert len(calls) == 1                                   # second refresh saw no change
    s = fc.ns.State.Get()
    assert (s.level, s.zone.name, s.professions[1].skill) == (22, "Westfall", 30)
    assert dict(fc.ns.State.Known(197)) == {2963: True}
    fc.game(Level=lambda: 23); fc.ns.State.Refresh()
    assert len(calls) == 2


def test_no_professions(fc):
    fc.game(Level=lambda: 1, Professions=lambda: fc.lua.table(), Zone=lambda: fc.lua.table(name="Northshire"),
            OpenProfession=lambda: None, TrackedQuestTitle=lambda: None, KnowsSpell=lambda s: False)
    fc.ns.State.Refresh()
    assert len(fc.ns.State.Get().professions) == 0 and fc.ns.State.Profession(197) is None


def test_get_before_refresh_is_valid_and_empty(fc):
    s = fc.ns.State.Get()
    assert s.level == 0 and len(s.professions) == 0 and s.zone is not None
    assert s.openProfession is None and s.quest is None
    assert fc.ns.State.Profession(197) is None
    assert len(fc.ns.State.Known(197)) == 0


def test_pinned_is_read_from_saved_variables(fc):
    fc.ns.DB().pinnedRecipe = 2387
    assert fc.ns.State.Get().pinned == 2387


def test_event_burst_refreshes_once(fc):
    n = []
    reads = []
    fc.ns.State.OnChange(lambda: n.append(1))
    fc.game(Level=lambda: reads.append(1) or 40)
    fc.lua.execute('WowStub.HoldTimers()')
    for e in ("BAG_UPDATE_DELAYED", "BAG_UPDATE_DELAYED", "ZONE_CHANGED"):
        fc.lua.globals().WowStub.Fire(e)
    assert len(reads) == 0                      # nothing refreshed while timers are held
    fc.lua.execute('WowStub.RunTimers()')
    assert len(reads) == 1                      # one refresh for the whole burst
    assert len(n) == 1


def test_handler_error_printed_once_per_distinct_text(fc):
    ran = []
    errs = ["first"]
    fc.lua.globals().Boom = fc.lua.eval('function(msg) return function() error(msg, 0) end end')(errs[0])
    fc.ns.On("MY_EVENT", fc.lua.globals().Boom)
    fc.ns.On("MY_EVENT", lambda: ran.append(1))
    W = fc.lua.globals().WowStub
    for _ in range(3):
        W.Fire("MY_EVENT")
    assert len(ran) == 3
    assert sum("MY_EVENT" in str(x) for x in W.printed.values()) == 1
    fc.ns.On("MY_EVENT", fc.lua.eval('function() error("second", 0) end'))
    W.Fire("MY_EVENT")
    texts = [str(x) for x in W.printed.values() if "MY_EVENT" in str(x)]
    assert len(texts) == 2 and "second" in texts[1]


def test_report_once_helper(fc):
    fc.ns.ReportOnce("k", "hello"); fc.ns.ReportOnce("k", "hello"); fc.ns.ReportOnce("k2", "hello")
    assert [str(x) for x in fc.lua.globals().WowStub.printed.values()].count("hello") == 2


def test_every_wired_event_schedules_a_refresh(fc):
    events = ["PLAYER_ENTERING_WORLD", "PLAYER_LEVEL_UP", "ZONE_CHANGED", "ZONE_CHANGED_INDOORS",
              "ZONE_CHANGED_NEW_AREA", "SKILL_LINES_CHANGED", "NEW_RECIPE_LEARNED", "TRADE_SKILL_SHOW",
              "TRADE_SKILL_CLOSE", "BAG_UPDATE_DELAYED", "SUPER_TRACKING_CHANGED"]
    level = [0]
    fc.game(Level=lambda: level[0])
    n = []
    fc.ns.State.OnChange(lambda: n.append(1))
    for e in events:
        level[0] += 1
        fc.lua.globals().WowStub.Fire(e)
        assert len(n) == level[0], e


def test_game_wrappers_survive_missing_api(fc):
    G = fc.ns.Game
    assert G.Level() == 0
    assert len(G.Professions()) == 0
    assert G.BagCount(1) == 0 and G.TotalCount(1) == 0
    assert G.OpenProfession() is None
    assert G.TrackedQuestTitle() is None
    assert G.KnowsSpell(1) is False
    assert G.Zone().inInstance is False
    assert isinstance(G.Build(), str)


def test_open_profession_tracks_window_events(fc):
    fc.lua.execute('C_TradeSkillUI = { GetBaseProfessionInfo = function() return { professionID = 197 } end }')
    G = fc.ns.Game
    assert G.OpenProfession() is None
    fc.lua.globals().WowStub.Fire("TRADE_SKILL_SHOW")
    assert G.OpenProfession() == 197
    fc.lua.globals().WowStub.Fire("TRADE_SKILL_CLOSE")
    assert G.OpenProfession() is None


def test_game_reads_through_real_api(fc):
    fc.lua.execute('''
        GetBuildInfo = function() return "1.60.1", "71139" end
        UnitLevel = function() return 31 end
        IsPlayerSpell = function(id) return id == 5 end
        C_Item = { GetItemCount = function(id, bank) return bank and 9 or 4 end }
        GetProfessions = function() return 1, nil, 3 end
        GetProfessionInfo = function(i)
            if i == 1 then return "Tailoring", 0, 30, 75, 0, 0, 197 end
            return "Archaeology", 0, 5, 75, 0, 0, 794
        end
    ''')
    G = fc.ns.Game
    assert G.Build() == "1.60.1.71139" and G.Level() == 31
    assert G.KnowsSpell(5) is True and G.KnowsSpell(6) is False
    assert (G.BagCount(1), G.TotalCount(1)) == (4, 9)
    p = G.Professions()
    assert len(p) == 1 and (p[1].skillLine, p[1].name, p[1].skill, p[1].max) == (197, "Tailoring", 30, 75)


def test_professions_fallback_to_skill_lines(fc):
    fc.lua.execute('''
        GetNumSkillLines = function() return 3 end
        GetSkillLineInfo = function(i)
            if i == 1 then return "Professions", true end
            if i == 2 then return "Tailoring", false, nil, 40, nil, nil, 150 end
            return "Riding", false, nil, 10, nil, nil, 75
        end
    ''')
    p = fc.ns.Game.Professions()
    assert len(p) == 1 and (p[1].skillLine, p[1].skill, p[1].max) == (197, 40, 150)


def test_game_call_errors_give_empty_value(fc):
    fc.lua.execute('UnitLevel = function() error("boom") end; GetBuildInfo = function() error("x") end')
    assert fc.ns.Game.Level() == 0


def test_unknown_event_does_not_stop_loading(fc):
    # fresh runtime: events the client does not know must not break loading
    import conftest
    other = conftest.FC()
    other.lua.execute('WowStub.UnknownEvents = { SUPER_TRACKING_CHANGED = true }')
    other.load_core()
    other.game(Level=lambda: 7)
    other.lua.globals().WowStub.Fire("PLAYER_LEVEL_UP")
    assert other.ns.State.Get().level == 7


def test_one_failing_handler_does_not_stop_others(fc):
    seen = []
    fc.lua.execute('function ErrOnce() error("bad handler") end')
    fc.ns.On("MY_EVENT", fc.lua.globals().ErrOnce)
    fc.ns.On("MY_EVENT", lambda: seen.append(1))
    fc.lua.globals().WowStub.Fire("MY_EVENT")
    assert seen == [1]
    printed = [str(x) for x in fc.lua.globals().WowStub.printed.values()]
    assert any("MY_EVENT" in p and "bad handler" in p for p in printed)
