"""Recipe cooldowns over all characters (owner's request, 2026-12-28)."""
import pytest

from test_settings import ui  # noqa: F401  (fixture)


@pytest.fixture
def c(ui):  # noqa: F811
    ui.ns.UI.EnsureData()
    ui.me, ui.known, ui.left = "Me-Realm", {1, 2, 3, 4}, {}
    ui.lua.execute("""local d = ...
        local function r(id, name, cooldown) d.recipes[id] = {name=name, spell=id, skillLine=171, learn=1, yellow=5, grey=9, mats={}, cooldown=cooldown, makes=1251} end
        r(1, "Transmute: Arcanite", 169200) r(2, "Transmute: Iron to Gold", 82800) r(3, "Elixir", nil) r(4, "Quick One", 60)
        d.byProfession[171] = {1, 2, 3, 4}""", ui.ns.Data)
    ui.game(Character=lambda: ui.me, Faction=lambda: "H", RecipeCooldown=lambda s: ui.left.get(s, 0),
            Professions=lambda: ui.lua.table(ui.lua.table(skillLine=171, name="Alchemy", skill=300, max=300)),
            KnowsSpell=lambda s: s in ui.known, KnownRecipes=lambda line: None)
    ui.lua.execute("local ns, knows = ... ns.State.Knows = function(s) return knows(s) end", ui.ns, lambda s: s in ui.known)
    ui.ns.State.Refresh()
    ui.C = ui.ns.Cooldowns
    ui.rows = lambda now: [(r.name, r.who, r.left) for r in ui.C.List(now).values()]
    return ui


def test_transmutes_wait_together(c):
    c.C.Read(1000, 171)
    assert c.rows(1000) == [("Transmutes (2)", "Me", 0)], "known and ready; the short one is not listed"
    assert c.C.Made(1, 1000)
    # the other one is held up for as long as its own cooldown lasts
    assert sorted(c.rows(1000)) == [("Transmute: Arcanite", "Me", 169200), ("Transmute: Iron to Gold", "Me", 82800)]
    assert not c.C.Made(3, 1000) and not c.C.Made(4, 1000)


def test_the_game_corrects_what_was_worked_out(c):
    c.C.Made(1, 1000)
    c.left = {1: 5000, 2: 5000}
    c.C.Read(1010)
    assert c.rows(1010) == [("Transmutes (2)", "Me", 5000)]
    c.left = {}
    c.C.Read(1012, 197)
    assert c.rows(1012)[0][2] > 0, "'nothing' only counts for the profession whose window is open"
    c.C.Read(1012, 171)
    assert c.rows(1012) == [("Transmutes (2)", "Me", 0)]


def test_an_answer_right_after_the_craft_is_too_early(c):
    c.C.Made(1, 1000)
    c.C.Read(1002, 171)
    assert c.rows(1002)[-1][2] > 0


def test_each_is_told_once_whoever_it_belongs_to(c):
    c.C.Made(1, 1000)
    c.me = "Alt-Realm"
    c.ns.State.Refresh()
    news = lambda now: list(c.C.News(now).values())
    assert news(2000) == []
    assert news(1000 + 90000) == ["Me: Transmutes"]
    assert news(1000 + 90001) == []
    assert news(1000 + 169201) == ["Me: Transmutes"], "the longer one"
    assert news(10**7) == []


def test_a_notice_and_the_switch(c):
    c.lua.execute("clock = 1000 time = function() return clock end")
    c.C.Made(1, 1000)
    shown = lambda: c.lua.globals().ForeverCompendiumNotice
    c.lua.globals().WowStub.HoldTimers()
    c.lua.globals().clock = 10**6
    c.C.Look()
    assert shown().IsShown(shown()) and shown().rows[1].note.text == "Transmutes"
    c.lua.globals().WowStub.RunTimers()
    assert not shown().IsShown(shown()), "gone after a while"
    c.ns.Options.Set("cooldownAlert", False)
    c.C.Made(1, 10**6)
    c.lua.globals().clock = 10**7
    c.C.Look()
    assert not shown().IsShown(shown())


@pytest.mark.parametrize("left, words", [(0, "ready"), (59, "1 min"), (7800, "2 h 10"), (3 * 86400 + 4 * 3600, "3 d 4 h")])
def test_words(c, left, words):
    assert c.C.Words(left) == words


def test_what_the_client_says(ui):  # noqa: F811
    ui.lua.execute("""function GetTime() return 100 end
        C_TradeSkillUI = { GetRecipeCooldown = function() return left end }
        C_Spell = { GetSpellCooldown = function() return info end }""")
    G, ask = ui.lua.globals(), ui.ns.Game.RecipeCooldown
    assert ask(1) == 0
    G.left = 500
    assert ask(1) == 500
    G.left, G.info = None, ui.lua.table(startTime=50, duration=200)
    assert ask(1) == 150
    G.info = ui.lua.table(startTime=0, duration=0)
    assert ask(1) == 0
    G.info = ui.lua.table(startTime=2 ** 32 / 1000 - 40, duration=200)
    assert round(ask(1)) == 60, "started before the computer did"


def test_what_became_ready_while_i_was_away_is_told_at_login():
    from conftest import FC
    fc = FC()
    fc.load_all()
    fc.lua.execute("time = function() return 10^6 end")
    fc.game(Character=lambda: "Me-Realm", InCombat=lambda: False)
    fc.ns.DB().cooldowns = fc.lua.table_from({"Alt-Realm": fc.lua.table_from({2963: 5000})})
    fc.lua.globals().WowStub.HoldTimers()
    fc.lua.globals().WowStub.Fire("PLAYER_LOGIN")
    assert fc.ns.Data is None, "not in the rush of logging in"
    fc.ns.Cooldowns.Look()
    n = fc.lua.globals().ForeverCompendiumNotice
    assert n.rows[1].note.text.startswith("Alt: ")


def test_no_data_is_loaded_when_there_is_nothing_to_tell():
    from conftest import FC
    fc = FC()
    fc.load_all()
    fc.lua.execute("time = function() return 10 end")
    fc.game(Character=lambda: "Me-Realm", InCombat=lambda: False, Professions=lambda: fc.lua.table())
    fc.ns.DB().cooldowns = fc.lua.table_from({"Alt-Realm": fc.lua.table_from({2963: 5000})})
    fc.ns.Cooldowns.Look()
    assert fc.ns.Data is None
