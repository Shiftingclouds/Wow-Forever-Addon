"""The best gold farms of the day, from TradeSkillMaster's prices
(owner, 2026-12-28: "daily checks on best gold farms to stay ahead of the herd")."""
import pytest

from letters import overlaps, use_real_widths
from test_farm_order import land, shown  # noqa: F401  (fixtures)
from test_farms import install_market, page, rows, setup  # noqa: F401  (fixtures)


def install_tsm(fc, **more):
    """TSM as it answers: a number, or nil and why; an error for what is no item string."""
    fc.lua.execute("""
        tsm = {
            [2589] = {DBMinBuyout=300, DBMarket=250, DBHistorical=100, DBRegionSoldPerDay=500},
            [2996] = {DBMinBuyout=90, DBMarket=95, DBHistorical=100, DBRegionSoldPerDay=900},
            [2320] = {DBMinBuyout=50, DBMarket=60, DBHistorical=20, DBRegionSoldPerDay=80},
        }
        asked = 0
        TSM_API = {GetCustomPriceValue=function(key, item)
            assert(key ~= TSM_API, "no colon")
            asked = asked + 1
            local id = tonumber(item:match("^i:(%d+)$")) or error("bad item string")
            local value = tsm[id] and tsm[id][key]
            if value then return value end
            return nil, "no value"
        end}""")


def quote(fc, item):
    return fc.ns.Prices.Quote(item)


# Prices ------------------------------------------------------------------------------------------

def test_tsm_gives_a_price_without_a_scan(setup):
    assert quote(setup, 2589) is None
    install_tsm(setup)
    assert quote(setup, 2589) == (250, 0, 300, "tsm"), "worth the lower of the two, costs what is asked"
    assert quote(setup, 2996) == (90, 0, 90, "tsm")
    now = setup.ns.Prices.Market(2589)
    assert (now.usual, now.change, now.sold) == (100, 1.5, 500)
    assert setup.ns.Prices.Market(4) is None and quote(setup, 4) is None


def test_a_scan_of_today_comes_first_and_an_older_one_last(setup):
    install_market(setup)
    install_tsm(setup)
    assert quote(setup, 2589)[0] == 100, "scanned today"
    assert quote(setup, 2996)[0] == 90, "scanned yesterday: TSM is newer"
    assert quote(setup, 2320)[0] == 50, "two days old"
    setup.lua.execute("TSM_API = nil")
    assert quote(setup, 2996)[:2] == (390, 1)


def test_each_number_is_asked_for_once_and_an_error_is_no_price(setup):
    install_tsm(setup)
    quote(setup, 2589), quote(setup, 2589)
    assert setup.lua.globals().asked == 4
    setup.lua.execute("TSM_API.GetCustomPriceValue = function() error('changed') end")
    assert quote(setup, 2996) is None and quote(setup, 2589)[0] == 250


# The orders --------------------------------------------------------------------------------------

def test_most_money_goes_by_tsm_and_says_how_the_price_stands(land):
    install_tsm(land)
    found = {r.item: r for r in rows(land, sort="money")}
    assert found[2589].worth == 100 and found[2589].change == 1.5 and found[2589].sold == 500


def test_rising_prices_lists_what_is_well_above_its_usual_price(land):
    install_tsm(land)
    land.lua.execute("(...).farms[2320] = {{kind='drop', npc=110, map=1420, n=9, points={.5,.5}, pct=50}}", land.ns.Data)
    assert [r.item for r in rows(land, sort="rise")] == [2589, 2320], "150% before the same 150%, better paid"
    land.lua.execute("tsm[2320].DBHistorical = nil")
    assert [r.item for r in rows(land, sort="rise", exact=2996)] == []
    land.lua.execute("TSM_API = nil")
    assert rows(land, sort="rise") == []


def test_what_hardly_sells_stands_behind(land):
    install_tsm(land)
    land.lua.execute("""
        tsm[2320].DBMinBuyout, tsm[2320].DBMarket, tsm[2320].DBRegionSoldPerDay = 90000, 90000, 3
        (...).farms[2320] = {{kind='drop', npc=110, map=1420, n=9, points={.5,.5}, pct=50}}""", land.ns.Data)
    found = rows(land, sort="money", mine=True)
    assert [(r.item, r.slow) for r in found] == [(2589, False), (2320, True)]


def test_a_chance_nobody_has_confirmed_stands_behind(land):
    """Old lists say 45% for a gem from murlocs; no loot in Forever has shown it."""
    install_tsm(land)
    land.lua.execute("""
        tsm[2320].DBMinBuyout, tsm[2320].DBMarket = 90000, 90000
        (...).farms[2320] = {{kind='drop', npc=110, map=1420, n=9, points={.5,.5}, pct=45}}""", land.ns.Data)
    assert [(r.item, r.unsure) for r in rows(land, sort="money", mine=True)] == [(2589, False), (2320, True)]
    assert not any("90" in line or "9g" in line for line in land.ns.Farms.Tip().values())


def test_materials_cost_what_is_asked_and_the_product_sells_for_the_lower_price(setup):
    install_tsm(setup)
    setup.lua.execute("tsm[2996].DBMinBuyout, tsm[2996].DBMarket = 9000, 5000")
    row, = rows(setup, "craft")
    assert row.gross == 2 * 5000 and row.cost == 2 * 300 + 50


# The tip -----------------------------------------------------------------------------------------

def said(fc):
    return list(fc.lua.globals().WowStub.printed.values())


@pytest.fixture
def day(page):
    page.lua.execute("today = '2026-12-28'; date = function() return today end")
    page.game(Character=lambda: "Van Hailen", Level=lambda: 10,
              Professions=lambda: page.lua.table(page.lua.table(skillLine=182, skill=50)))
    install_tsm(page)
    return page


def login(fc):
    fc.lua.globals().WowStub.Fire("PLAYER_LOGIN")
    fc.ns.State.Refresh()


def test_once_a_day_the_best_farms_are_in_chat(day):
    login(day)
    lines = said(day)
    assert lines[0].endswith("best farms for you today. /fc today shows the list.")
    assert "Tirisfal Glades" in lines[1] and "%" in " ".join(lines)
    assert 2 <= len(lines) <= 5 and len(set(lines)) == len(lines)
    login(day)
    assert said(day) == lines, "not again at the next login or /reload"
    day.lua.execute("today = '2026-12-29'")
    login(day)
    assert len(said(day)) == 2 * len(lines)
    day.game(Character=lambda: "Another")
    login(day)
    assert len(said(day)) == 3 * len(lines), "each character has its own"


def test_the_tip_has_the_best_of_each_kind_before_a_second_one(day):
    day.ns.UI.EnsureData()
    day.lua.execute("""
        local d = ...
        local function site(t) t.map, t.n, t.points, t.sample = 1420, 9, {.2,.5}, 50; return t end
        tsm = {}
        for i, id in ipairs({2589, 2996, 2320, 2963}) do
            d.items[id] = d.items[id] or {name = "Thing " .. id}
            tsm[id] = {DBMinBuyout=1000-i, DBMarket=1000-i, DBHistorical=i == 4 and 100 or 1000, DBRegionSoldPerDay=500}
        end
        d.farms = {[2589]={site{kind="drop",npc=110,pct=100}}, [2996]={site{kind="drop",npc=110,pct=50}},
                   [2320]={site{kind="herb",node="Weed",skill=1,pct=10}}, [2963]={site{kind="drop",npc=110,pct=20}}}
    """, day.ns.Data)
    day.ns.State.Refresh()
    lines = list(day.ns.Farms.Tip().values())
    name = day.ns.Recipes.ItemName
    assert [line.split(":")[0] for line in lines] == [name(2589), name(2320), name(2996), "Rising"]
    assert lines[0] == f"{name(2589)}: ~9s 99c a kill (9s 99c each), Guardian in Tirisfal Glades"
    assert "a herb" in lines[1] and lines[3].startswith(f"Rising: {name(2963)}: ~1s 99c a kill (9s 96c each, +896%)")
    day.ns.Data.farms[2963][1].pct = 2
    assert len(day.ns.Farms.Tip()) == 3, "however much it rose, 20 copper a kill is not worth the trip"


def test_the_tip_waits_for_a_quiet_moment(day):
    later = []
    day.lua.globals().C_Timer.After = lambda delay, fn: later.append((delay, fn))
    day.lua.globals().UIStub.inCombat = True
    day.ns.UI.Farms.Tip()
    assert said(day) == [] and [delay for delay, _ in later] == [60]
    day.lua.globals().UIStub.inCombat = False
    later[0][1]()
    assert len(said(day)) >= 2 and len(later) == 1


def test_no_tip_without_tsm_or_when_it_is_off(day):
    day.lua.execute("kept = TSM_API; TSM_API = nil")
    login(day)
    assert said(day) == []
    day.lua.execute("TSM_API = kept")
    day.ns.DB().tipOff = True
    login(day)
    assert said(day) == []


# The page ----------------------------------------------------------------------------------------

def test_fc_today_opens_the_list_for_this_character(day):
    day.lua.globals().SlashCmdList.FOREVERCOMPENDIUM("today")
    f = day.ns.UI.PageFrame("farms")
    assert f.opt.sort == "money" and f.opt.mine and f.orders.money.selected and f.filters.mine.selected
    first = shown(f)[0]
    assert "TSM price" in first.info.text and "sold a day" in first.info.text


def test_rising_prices_is_an_order_and_says_what_it_needs(day):
    day.lua.globals().SlashCmdList.FOREVERCOMPENDIUM("farm")
    f = day.ns.UI.PageFrame("farms")
    rise = f.orders.rise
    assert rise.label.text == "Rising prices"
    rise.Click(rise)
    assert "+150% over usual" in shown(f)[0].info.text and "usual price" in f.note.text
    day.lua.execute("TSM_API = nil")
    f.Apply(f, True)
    assert f.empty.IsShown(f.empty) and "TradeSkillMaster" in f.empty.text


def fc_(day, text):
    day.lua.globals().SlashCmdList.FOREVERCOMPENDIUM(text)
    return day.ns.UI.PageFrame("farms")


def test_the_list_goes_by_the_characters_level_without_being_asked(day):
    """Owner, 2026-12-28: "should be able to filter that based on character level automatically"."""
    day.game(Level=lambda: 2)
    day.ns.State.Refresh()
    f = fc_(day, "farm")
    assert f.opt.mine and f.filters.mine.selected and not f.reset.IsShown(f.reset), "that is how it starts"
    assert all(r.record.reachable for r in shown(f)) and "Level 2" in f.note.text
    few = len(shown(f))
    f.SetMode(f, "sell")
    assert f.opt.mine
    f.SetMode(f, "saved")
    assert not f.opt.mine, "what the player saved is never hidden"
    f.SetMode(f, "farm")
    day.game(Level=lambda: 10)
    day.ns.State.Refresh()
    assert len(shown(f)) > few and "Level 10" in f.note.text, "a new level shows more at once"


def test_a_question_about_one_material_is_answered_in_full(day):
    day.game(Level=lambda: 2)
    day.ns.State.Refresh()
    f = fc_(day, "farm linen")
    assert not f.opt.mine and shown(f)
    day.ns.UI.Open("farms", 2589)
    assert f.opt.exact == 2589 and not f.opt.mine and shown(f)


def test_turned_off_it_stays_off_and_reset_goes_back_to_how_it_starts(day):
    f = fc_(day, "farm")
    f.filters.mine.Click(f.filters.mine)
    assert not f.opt.mine and not f.reset.IsShown(f.reset)
    day.ns.UI.Open("settings")
    f = fc_(day, "farm")
    assert not f.opt.mine, "the player's choice is remembered"
    assert fc_(day, "today").opt.mine, "today's farms are always for this character"
    f = fc_(day, "farm")
    f.filters.mine.Click(f.filters.mine)
    f.filters.here.Click(f.filters.here)
    f.reset.Click(f.reset)
    assert f.opt.mine and not f.opt.here


def test_what_is_in_the_bags_is_priced_whoever_drops_it(day):
    day.game(Level=lambda: 2)
    day.ns.State.Refresh()
    f = fc_(day, "gold")
    f.filters.bags.Click(f.filters.bags)
    assert not f.opt.mine
    f.filters.bags.Click(f.filters.bags)
    assert f.opt.mine


def test_with_nothing_for_this_level_it_says_so(day):
    day.game(Level=lambda: 1, Professions=lambda: day.lua.table())
    day.ns.State.Refresh()
    f = fc_(day, "farm")
    herbs = next(b for b in f.types.values() if b.kindID == "herb")
    herbs.Click(herbs)
    assert not shown(f) and f.empty.IsShown(f.empty) and "My level & skills" in f.empty.text


@pytest.mark.parametrize("width", (960, 1300))
def test_the_new_order_fits_on_the_page(day, width):
    use_real_widths(day.lua)
    day.lua.globals().SlashCmdList.FOREVERCOMPENDIUM("today")
    window = day.ns.UI.frame
    window.SetSize(window, width, 680)
    f = day.ns.UI.PageFrame("farms")
    for order in ("rise", "money"):
        f.orders[order].Click(f.orders[order]) if f.opt.sort != order else None
        chips = [f.orders.near, f.orders.money, f.orders.rise, f.filters.here, f.filters.mine, f.filters.reports]
        assert all(a.GetRight(a) <= b.GetLeft(b) for a, b in zip(chips, chips[1:]))
        assert max(c.GetRight(c) for c in chips) <= f.GetRight(f) + .01
        for r in shown(f):
            assert overlaps(day.lua, r) == []
