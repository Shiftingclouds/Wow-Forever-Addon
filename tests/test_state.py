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
              "TRADE_SKILL_CLOSE", "TRADE_SKILL_LIST_UPDATE", "BAG_UPDATE_DELAYED", "SUPER_TRACKING_CHANGED"]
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


# Profession window helper wrappers (Task 16) ---------------------------------------------

def test_craft_wrappers_without_the_api(fc):
    G = fc.ns.Game
    assert G.CanCraft() is False
    assert G.Craft(2963, 6) is False
    assert G.StopCraft() is False
    assert G.ProfessionFrame() is None
    fc.lua.execute('C_TradeSkillUI = {}')
    assert G.CanCraft() is False and G.Craft(2963, 6) is False and G.StopCraft() is False


def test_craft_calls_craft_recipe_with_exactly_its_arguments(fc):
    fc.lua.execute('''
        CraftArgs = {}
        C_TradeSkillUI = { CraftRecipe = function(...)
            CraftArgs[#CraftArgs + 1] = { n = select("#", ...), ... }
        end }
    ''')
    G = fc.ns.Game
    assert G.CanCraft() is True
    assert G.Craft(2963, 6) is True
    calls = list(fc.lua.globals().CraftArgs.values())
    assert len(calls) == 1
    assert (calls[0].n, calls[0][1], calls[0][2]) == (2, 2963, 6)


def test_craft_that_raises_gives_false(fc):
    fc.lua.execute('C_TradeSkillUI = { CraftRecipe = function() error("not now") end }')
    assert fc.ns.Game.Craft(2963, 6) is False
    assert fc.lua.globals().WowStub.printed[1] is None


def test_stop_craft_calls_stop_recipe_repeat_when_it_exists(fc):
    fc.lua.execute('StopCalls = 0; C_TradeSkillUI = { StopRecipeRepeat = function(...)'
                   ' StopCalls = StopCalls + 1 + select("#", ...) end }')
    assert fc.ns.Game.StopCraft() is True
    assert fc.lua.globals().StopCalls == 1                  # once, with no arguments
    fc.lua.execute('C_TradeSkillUI.StopRecipeRepeat = function() error("x") end')
    assert fc.ns.Game.StopCraft() is False


def test_profession_frame_is_the_first_shown_window(fc):
    fc.lua.execute('''
        local function frame(shown) return { IsShown = function() return shown end } end
        ProfessionsFrame = frame(false)
        TradeSkillFrame = frame(true)
        CraftFrame = frame(true)
    ''')
    def which():
        # the global name of the frame the wrapper returned (lupa tables do not compare by ==)
        return fc.lua.execute('''
            local ns = ...
            local f = ns.Game.ProfessionFrame()
            if f == nil then return nil end
            for _, n in ipairs({ "ProfessionsFrame", "TradeSkillFrame", "CraftFrame" }) do
                if _G[n] == f then return n end
            end
            return "something else"
        ''', fc.ns)
    assert which() == "TradeSkillFrame"
    fc.lua.execute('ProfessionsFrame = { IsShown = function() return true end }')
    assert which() == "ProfessionsFrame"
    fc.lua.execute('''
        ProfessionsFrame = { IsShown = function() error("broken") end }
        TradeSkillFrame = 5
    ''')
    assert which() == "CraftFrame"
    fc.lua.execute('CraftFrame = nil')
    assert which() is None


# Final fix, Important 2: which call says a recipe is known ------------------------------------

def test_knows_spell_asks_the_spell_book_first(fc):
    fc.lua.execute('''
        Enum = { SpellBookSpellBank = { Player = 0, Pet = 1 } }
        SpellBookCalls = {}
        C_SpellBook = { IsSpellKnown = function(id, bank)
            SpellBookCalls[#SpellBookCalls + 1] = tostring(id) .. ":" .. tostring(bank)
            return id == 5 end }
    ''')
    G = fc.ns.Game
    assert G.KnowsSpell(5) is True and G.KnowsSpell(6) is False
    assert list(fc.lua.globals().SpellBookCalls.values()) == ["5:0", "6:0"]


def test_knows_spell_falls_back_to_is_player_spell_then_is_spell_known(fc):
    G = fc.ns.Game
    fc.lua.execute('IsPlayerSpell = function(id) return id == 7 end')
    assert G.KnowsSpell(7) is True and G.KnowsSpell(8) is False
    fc.lua.execute('IsPlayerSpell = nil; IsSpellKnown = function(id) return id == 8 end')
    assert G.KnowsSpell(8) is True and G.KnowsSpell(7) is False


def test_knows_spell_is_true_when_any_source_says_so(fc):
    fc.lua.execute('''
        C_SpellBook = { IsSpellKnown = function() return false end }
        IsPlayerSpell = function() error("boom") end
        IsSpellKnown = function(id) return id == 9 end
    ''')
    assert fc.ns.Game.KnowsSpell(9) is True and fc.ns.Game.KnowsSpell(10) is False


def test_knows_spell_with_an_erroring_spell_book_uses_the_next(fc):
    fc.lua.execute('''
        C_SpellBook = { IsSpellKnown = function() error("no bank") end }
        IsPlayerSpell = function(id) return id == 11 end
    ''')
    assert fc.ns.Game.KnowsSpell(11) is True


# Final fix, Important 4: the character's faction ---------------------------------------------

def test_faction_from_unit_faction_group(fc):
    G = fc.ns.Game
    assert G.Faction() is None                                   # no such function
    fc.lua.execute('UnitFactionGroup = function(unit) if unit == "player" then return "Alliance", "Alliance" end end')
    assert G.Faction() == "A"
    fc.lua.execute('UnitFactionGroup = function() return "Horde", "Horde" end')
    assert G.Faction() == "H"
    fc.lua.execute('UnitFactionGroup = function() return "Neutral", "Neutral" end')
    assert G.Faction() is None
    fc.lua.execute('UnitFactionGroup = function() error("x") end')
    assert G.Faction() is None


def test_snapshot_carries_the_faction(fc):
    fc.game(Faction=lambda: "H")
    fc.ns.State.Refresh()
    assert fc.ns.State.Get().faction == "H"


def test_state_helper_takes_a_faction(fc, state):
    assert state(faction="A").faction == "A" and state().faction is None


# Final fix, Important 7: professions the GetProfessions slots do not hold --------------------

SKILL_INFO = '''
    C_SkillInfo = { GetSkillLineInfoByID = function(id)
        if id == 129 then return { name = "First Aid", rank = 40, maxRank = 75 } end
        if id == 197 then return { name = "Tailoring", rank = 30, maxRank = 75 } end
        return nil
    end }
'''


def test_professions_from_skill_line_info_alone(fc):
    fc.lua.execute(SKILL_INFO)
    p = {r.skillLine: (r.name, r.skill, r.max) for r in fc.ns.Game.Professions().values()}
    assert p == {129: ("First Aid", 40, 75), 197: ("Tailoring", 30, 75)}


def test_professions_from_slots_and_skill_line_info_without_duplicates(fc):
    fc.lua.execute(SKILL_INFO + '''
        GetProfessions = function() return 1 end
        GetProfessionInfo = function(i) return "Tailoring", 0, 31, 75, 0, 0, 197 end
    ''')
    rows = [(r.skillLine, r.skill) for r in fc.ns.Game.Professions().values()]
    assert rows == [(197, 31), (129, 40)]                        # slots first, then the rest


def test_skill_line_info_with_rank_zero_or_errors_is_not_learned(fc):
    fc.lua.execute('''
        C_SkillInfo = { GetSkillLineInfoByID = function(id)
            if id == 129 then return { name = "First Aid", rank = 0, maxRank = 0 } end
            if id == 185 then error("boom") end
            return nil
        end }
    ''')
    assert len(fc.ns.Game.Professions()) == 0


# Final fix, small 7: the coalesced refresh timer reports its errors like the handlers ---------

def test_refresh_timer_error_is_reported_once_and_does_not_escape(fc):
    fc.lua.execute('local ns = ...; ns.State.Refresh = function() error("boom", 0) end', fc.ns)
    W = fc.lua.globals().WowStub
    for _ in range(2):
        W.HoldTimers()
        W.Fire("ZONE_CHANGED")
        W.RunTimers()                                       # must not raise
    printed = [str(x) for x in W.printed.values()]
    assert printed == ["Forever Compendium: error in state refresh: boom"]
