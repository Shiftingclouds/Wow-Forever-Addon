"""One line of advice for an item, from every addon that knows something (owner's request, 2026-12-28)."""
import pytest

from test_settings import button, g, settings, tab, texts, ui  # noqa: F401  (fixture)

ITEM = 2589      # Linen Cloth in the little test data


@pytest.fixture
def v(ui):  # noqa: F811
    ui.ns.UI.EnsureData()
    ui.profs = []
    ui.facts = dict(quality=1, bind=0)
    ui.game(Professions=lambda: ui.lua.table(*[ui.lua.table(skillLine=n, name="x", skill=s, max=300) for n, s in ui.profs]),
            Faction=lambda: "H", Character=lambda: "Me-Realm", SellPrice=lambda i: 10, ItemFacts=lambda i: ui.lua.table(**ui.facts),
            BagCount=lambda i: 0, TotalCount=lambda i: 0, UpgradeGain=lambda i, l=None: None, PawnUpgrade=lambda i, l=None: None)
    ui.lua.execute("""local ns = ...
        price, sold = nil, 5
        ns.Prices.Market = function() return price and {price=price, ask=price, sold=sold, change=.3} end
        ns.Prices.Auction = function() return nil end
        ns.Prices.Quote = function() return price end
        for id in pairs(ns.Data.recipes) do ns.Data.recipes[id].side = nil end
        ns.Data.usedIn = {[2589] = {70001}}
        ns.Data.recipes[70001] = {name="Shirt", spell=70001, skillLine=197, learn=10, yellow=50, grey=90, mats={2589, 2}}""", ui.ns)
    ui.ns.DB().characters = None
    ui.ns.State.Refresh()

    def ask(*args):
        ui.ns.State.Refresh()
        return ui.ns.Verdict.For(ITEM, *args)
    ui.ask = ask
    return ui


def lines(advice):
    return [f"{x['from']}: {x.text}" for x in advice.lines.values()]


def test_vendor_or_auction(v):
    assert v.ask().text == "Vendor it: 10c each" and v.ask().value is None
    v.lua.globals().price = 11
    assert v.ask().kind == "vendor", "after the auction house's cut that brings no more"
    v.lua.globals().price = 200
    a = v.ask()
    assert (a.text, a.value) == ("Auction it: ~2s each", "~2s at auction, 10c at a vendor")
    assert "TradeSkillMaster: 2s each, 30% dearer than usual" in lines(a)
    v.lua.globals().sold = .1
    assert v.ask().text.endswith("but it rarely sells")
    assert v.ask(None, True).kind == "vendor", "soulbound"
    v.facts = dict(quality=0, bind=0)
    assert v.ask().kind == "vendor", "grey things go to a vendor"


def test_keep_for_my_profession_before_selling(v):
    v.lua.globals().price = 200
    v.profs = [(197, 40)]
    a = v.ask()
    assert a.text == "Keep: for your Tailoring, 1 recipe" and a.value.startswith("~2s at auction")
    v.profs = [(197, 100)]
    assert v.ask().kind == "sell", "the recipe is grey by now"


def test_cloth_is_kept_for_what_the_bolts_become(v):
    v.lua.execute("""local d = ...
        d.recipes[70001].makes = 2996
        d.usedIn[2996] = {70002}
        d.recipes[70002] = {name="Robe", spell=70002, skillLine=197, learn=100, yellow=120, grey=150, mats={2996, 3}}""", v.ns.Data)
    v.profs = [(197, 100)]
    assert v.ask().text == "Keep: for your Tailoring, 1 recipe", "the bolt is grey, the robe is not"
    v.profs = [(197, 200)]
    assert v.ask().kind == "vendor"


def test_send_it_to_the_character_who_needs_it(v):
    who = lambda side, skill: v.lua.table(side=side, profs=v.lua.table_from({197: skill}))
    v.ns.DB().characters = v.lua.table_from({"Ann-Realm": who("H", 45), "Bob-Realm": who("A", 45), "Cat-Other": who("H", 45), "Me-Realm": who("H", 45)})
    assert v.ask().text == "Send to Ann: Tailoring, 1 recipe"
    assert v.ask(None, True).kind == "vendor", "bound: it cannot be sent"


def test_the_pinned_batch_comes_first(v):
    v.profs = [(197, 40)]
    v.ns.State.SetPin(70001, 5)
    assert v.ask().text == "Keep: your pinned batch needs 10 more"


def test_gear_two_opinions(v):
    v.game(UpgradeGain=lambda i, l=None: .12, PawnUpgrade=lambda i, l=None: True)
    assert v.ask().text == "Wear it: 12% better"
    assert lines(v.ask())[:2] == ["Leveling BiS: 12% better than what you wear", "Pawn: an upgrade for you"]
    v.game(PawnUpgrade=lambda i, l=None: False)
    assert v.ask().text == "Wear it: 12% better, but Pawn disagrees"
    v.game(UpgradeGain=lambda i, l=None: -.03, PawnUpgrade=lambda i, l=None: True)
    assert v.ask().text == "Maybe wear it: Pawn says yes, Leveling BiS no"
    v.game(PawnUpgrade=lambda i, l=None: False)
    assert v.ask().kind == "vendor"


def test_quest_items_stay(v):
    v.facts = dict(quality=1, bind=4)
    v.lua.globals().price = 200
    assert v.ask().text == "Keep: a quest item"


def test_other_addons_are_asked_and_can_be_left_out(fc):
    fc.load_core()
    fc.lua.execute("""
        C_Item = C_Item or {}
        C_Item.GetItemInfo = function(i) return "Hat", "|Hitem:5::|h", 2, 10, 5, "Armor", "Cloth", 1, "HEAD", 1, 70, 4, 1, 2 end
        PawnIsReady = function() return true end
        PawnIsItemDefinitivelyAnUpgrade = function(link) return link == "|Hitem:5::|h" end
        ForeverLevelingBiS_API = { UPGRADE_GAIN = .04, GetGain = function() return .1, false end }
        Syndicator = { API = { GetInventoryInfoByItemID = function() return { characters = {
            { character = "Ann", bags = 1, bank = 2 }, { character = "Bob", mail = 9 }, { character = "Cat", bags = 0 } } } end } }
        TSM_API = { GetCustomPriceValue = function() return 100 end }""")
    G, O = fc.ns.Game, fc.ns.Options
    assert (G.PawnUpgrade(5), G.UpgradeGain(5), G.UpgradeLeast(), G.AltCount(5)) == (True, .1, .04, 12)
    assert [(c.name, c.count) for c in G.AltCounts(5).values()] == [("Bob", 9), ("Ann", 3)]
    facts = G.ItemFacts(5)
    assert (facts.quality, facts["class"], facts.bind) == (2, 4, 2)
    assert fc.ns.Prices.HasMarket()
    for name in ("pawn", "bis", "syndicator", "tsm"):
        O.Set("from_" + name, False)
    assert (G.PawnUpgrade(5), G.UpgradeGain(5), G.AltCount(5)) == (None, None, 0)
    assert not fc.ns.Prices.HasMarket()


def test_an_addon_that_breaks_does_no_harm(v):
    v.lua.execute("PawnIsItemDefinitivelyAnUpgrade = function() error('no') end PawnIsReady = nil "
                  "ForeverLevelingBiS_API = { GetGain = function() error('no') end } Syndicator = { API = 5 }")
    assert v.ask().kind == "vendor"


def test_the_line_on_the_games_tooltip(fc):
    fc.lua.execute("""
        Enum = Enum or {} Enum.TooltipDataType = { Item = 0 } ITEM_SOULBOUND = "Soulbound"
        TooltipDataProcessor = { AddTooltipPostCall = function(kind, fn) onTip = fn end }""")
    fc.load_all()
    g(fc).WowStub.Fire("PLAYER_LOGIN")
    fc.game(SellPrice=lambda i: 10)
    said = fc.lua.eval("function(tip, id, bound) tip:SetText('x') onTip(tip, {id=id, lines={{leftText=bound}}}) return table.concat(tip.lines, '|') end")
    tip = g(fc).GameTooltip
    assert "Vendor it: 10c each" in said(tip, ITEM, "Soulbound")
    fc.ns.Options.Set("tipAdvice", False)
    assert said(tip, ITEM, None) == "x"


def test_the_item_page_lists_who_says_what(v):
    v.lua.globals().price = 200
    v.ns.UI.Open("item", ITEM)
    said = texts(v, v.ns.UI.PageFrame("item"))
    assert "What to do with it" in said and any(t.startswith("TradeSkillMaster: 2s") for t in said)


def test_the_addons_tab_says_what_runs_and_what_overlaps(ui):  # noqa: F811
    ui.game(AddonLoaded=lambda name: name in ("Pawn", "Mastercraft"))
    settings(ui)
    said = texts(ui, tab(ui, "addons"))
    assert any(t.startswith("Running. Gives a second opinion") for t in said)
    assert any(t.startswith("Not running. Would give fresh auction") for t in said)
    assert any(t.startswith("Mastercraft:") for t in said) and not any(t.startswith("Forever Dungeon Routes:") for t in said)
