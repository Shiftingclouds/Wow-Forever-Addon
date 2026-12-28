"""The freeze watch (owner, 2026-12-28): a long frame is noted with the addons that used it."""
import pytest

PROFILER = """
    Enum = Enum or {} Enum.AddOnProfilerMetric = { LastTime = 3 }
    Used = {}
    C_AddOnProfiler = {
        GetTopKAddOnsForMetric = function(m, k) assert(m == 3 and k > 0) return Used end,
        GetOverallMetric = function() local n = 0 for _, u in ipairs(Used) do n = n + u.metricValue end return n end,
    }
    function Busy(a, x, b, y) Used = a and { { addOnName = a, metricValue = x }, b and { addOnName = b, metricValue = y } or nil } or {} end
"""


@pytest.fixture
def lag(fc):
    fc.lua.execute(PROFILER)
    fc.load_all()
    fc.G = fc.lua.globals()
    fc.said = []
    fc.ns.Print = lambda *a: fc.said.append(a[0])
    fc.G.WowStub.Fire("PLAYER_LOGIN")
    fc.step = fc.ns.Lag.Step
    return fc


def settle(lag):
    for _ in range(20):
        lag.step(1)


def test_a_freeze_names_the_addon(lag):
    lag.G.Busy("Slow", 3000)
    lag.step(3.2)
    assert not lag.ns.DB().lag, "a loading screen has just gone"
    lag.G.Busy()
    settle(lag)
    lag.ns.DB().lag = None
    lag.step(.05)
    assert not lag.ns.DB().lag
    lag.G.WowStub.Fire("ACTIONBAR_PAGE_CHANGED")
    lag.G.Busy("Slow", 2900, "Small", 2)
    lag.step(3.2)
    lag.G.Busy("Other", 6)
    lag.step(.02)
    one = lag.ns.DB().lag[1]
    assert one.seconds == 3.2 and one.page and [list(a.values()) for a in one.addons.values()] == [["Slow", 2900]]
    lag.ns.Lag.Print()
    assert "3.2 s (bar page changed): Slow 2.9 s" in lag.said[-1]


def test_the_account_may_come_a_frame_later(lag):
    settle(lag)
    lag.ns.DB().lag = None
    lag.G.Busy()
    lag.step(1)
    lag.G.Busy("Late", 900)
    lag.step(.02)
    assert lag.ns.DB().lag[1].addons[1][1] == "Late" and not lag.ns.DB().lag[1].page


def test_the_game_itself_and_no_more_than_twenty(lag):
    settle(lag)
    lag.G.Busy()
    for _ in range(40):
        lag.step(.5)
    assert len(lag.ns.DB().lag) == 20
    lag.ns.Lag.Print()
    assert "no addon, the game itself" in lag.said[-1] and len(lag.said) == 6


def test_a_client_that_does_not_measure(fc):
    fc.load_all()
    for _ in range(20):
        fc.ns.Lag.Step(1)
    assert fc.ns.DB().lag[1].addons is None


def test_it_can_be_switched_off(lag):
    lag.ns.Options.Set("lagWatch", False)
    lag.ns.Lag.Refresh()
    lag.ns.Lag.Print()
    assert "off" in lag.said[-1]
