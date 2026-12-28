"""What took Mastercraft's place: other characters, mail, bank, trainer, fishing, collecting, what was
paid, disenchanting (owner's request, 2026-12-28)."""
import pytest

from test_settings import printed, ui  # noqa: F401  (fixture)

LINEN, THREAD, ROD, LURE, PATTERN = 2589, 2320, 6256, 6529, 6270


@pytest.fixture
def h(ui):  # noqa: F811
    ui.ns.UI.EnsureData()
    ui.me, ui.known, ui.profs, ui.bags, ui.bank = "Me-Realm", {70001}, [(197, 40)], {}, {}
    ui.price, ui.facts, ui.worn = {}, dict(quality=1, bind=0, **{"class": 7}), {}
    ui.lua.execute("""local d = ...
        for id in pairs(d.recipes) do d.recipes[id].side = nil end
        d.items[2589], d.items[2320] = {name="Linen Cloth"}, {name="Coarse Thread"}
        d.items[6270] = {name="Pattern: Vest"}
        d.usedIn = {[2589] = {70001}}
        d.recipes[70001] = {name="Shirt", spell=70001, skillLine=197, learn=10, yellow=50, green=70, grey=90, mats={2589, 2, 2320, 1}, makes=2996}
        d.recipes[70002] = {name="Vest", spell=70002, skillLine=197, learn=50, yellow=90, green=105, grey=120, mats={2589, 2}, recipeItems={6270}, makes=1251}
        d.byProduct[2996], d.byProduct[1251] = {70001}, {70002}
        d.byProfession[197] = {70001, 70002}""", ui.ns.Data)
    count = lambda b, i: sum(s[1] for s in b if s[0] == i)
    ui.bags, ui.bank = [], []
    stacks = lambda: ui.lua.table(*[ui.lua.table(bag=0, slot=i + 1, item=s[0], count=s[1], bound=len(s) > 2, locked=False) for i, s in enumerate(ui.bags)])
    ui.game(Character=lambda: ui.me, Faction=lambda: "H", BagStacks=stacks, SellPrice=lambda i: 10,
            Professions=lambda: ui.lua.table(*[ui.lua.table(skillLine=a, name="x", skill=s, max=300) for a, s in ui.profs]),
            KnowsSpell=lambda s: s in ui.known, KnownRecipes=lambda line: None, ItemFacts=lambda i: ui.lua.table_from(ui.facts),
            UpgradeGain=lambda i, l=None: None, PawnUpgrade=lambda i, l=None: None,
            BagCount=lambda i: count(ui.bags, i), TotalCount=lambda i: count(ui.bags, i) + count(ui.bank, i),
            InCombat=lambda: False, OnTaxi=lambda: False, Resting=lambda: False)
    ui.lua.execute("""local ns, price, knows, known = ...
        ns.Prices.Market = function() return nil end
        ns.Prices.Auction = function() return nil end
        ns.Prices.Quote = function(i) return price(i) end
        ns.State.Knows = function(s) return knows(s) end
        ns.State.Known = function(line) return known(line) end""", ui.ns, lambda i: ui.price.get(i), lambda s: s in ui.known,
        lambda line: ui.lua.table_from({s: True for s in ui.known}) if line == 197 else ui.lua.table())
    db = ui.ns.DB()
    db.characters = ui.lua.table_from({"Alt-Realm": ui.lua.table(side="H", profs=ui.lua.table_from({197: 60}))})
    db.recipesKnown = ui.lua.table_from({
        "Alt-Realm": ui.lua.table_from({197: ui.lua.table(70001), "side": "H"}),
        "Far-Other": ui.lua.table_from({197: ui.lua.table(70001), "side": "H"}),
        "Foe-Realm": ui.lua.table_from({197: ui.lua.table(70001), "side": "A"})})
    ui.ns.State.Refresh()
    ui.fire = lambda *a: ui.lua.globals().WowStub.Fire(*a)
    ui.card = lambda name: ui.lua.globals()["ForeverCompendium" + name]
    ui.up = lambda name: ui.card(name) is not None and bool(ui.card(name).IsShown(ui.card(name)))
    ui.rows = lambda name: [(r.text.text, r.note.text) for r in ui.card(name).rows.values() if r.IsShown(r)]
    return ui


# Other characters ----------------------------------------------------------------------------------------

def test_only_characters_the_mail_reaches(h):
    assert [c.name for c in h.ns.Crafters.Others().values()] == ["Alt"], "same realm and side"
    assert list(h.ns.Crafters.Who(h.ns.Recipes.Making(2996)).values()) == ["Alt"]
    advice = h.ns.Verdict.For(2996)
    assert "Alt can make it" in [x.text for x in advice.lines.values()]


def test_recipes_are_remembered_but_not_lost_to_an_empty_answer(h):
    h.ns.Crafters.Learn()
    mine = lambda: list(h.ns.DB().recipesKnown["Me-Realm"][197].values())
    assert mine() == [70001]
    h.known = set()
    h.ns.Crafters.Learn()
    assert mine() == [70001]


def test_a_pattern_says_who_can_learn_it(h):
    a = h.ns.Verdict.For(PATTERN)
    assert (a.kind, a.text) == ("keep", "Keep it to learn at skill 50")
    h.profs = [(197, 55)]
    h.ns.State.Refresh()
    assert h.ns.Verdict.For(PATTERN).text == "Learn it: new for you"
    h.profs = []
    h.ns.State.Refresh()
    a = h.ns.Verdict.For(PATTERN)
    assert (a.kind, a.to) == ("send", "Alt")
    assert h.ns.Verdict.For(PATTERN, None, True).kind != "send", "soulbound"


def test_the_letter_is_filled_in_but_never_sent(h):
    h.profs = []
    h.ns.State.Refresh()
    h.bags = [(LINEN, 20), (THREAD, 5), (LINEN, 7), (LINEN, 3, "bound")]
    h.lua.execute("""letter, sent = {}, 0
        local function box(k) return {SetText=function(_, t) letter[k] = t end} end
        SendMailNameEditBox, SendMailSubjectEditBox = box("to"), box("about")
        MailFrameTab_OnClick = function(_, n) letter.tab = n end
        GetSendMailItem = function(i) return letter[i] end
        ClearCursor = function() held = nil end
        C_Container = {PickupContainerItem=function(b, s) held = b .. ":" .. s end}
        ClickSendMailItemButton = function(i) letter[i] = held end
        SendMail = function() sent = sent + 1 end""")
    h.fire("MAIL_SHOW")
    assert h.rows("MailCard") == [("Write to Alt", "27 Linen Cloth")]
    row = h.card("MailCard").rows[1]
    row.Click(row)
    L = h.lua.globals().letter
    assert (L.to, L.tab, L[1], L[2], L[3]) == ("Alt", 2, "0:1", "0:3", None)
    assert h.lua.globals().sent == 0
    h.fire("MAIL_CLOSED")
    assert not h.up("MailCard")
    h.ns.Options.Set("mailCard", False)
    h.fire("MAIL_SHOW")
    assert not h.up("MailCard")


# Bank and trainer -------------------------------------------------------------------------------------------

def test_the_bank_card_takes_what_the_batch_lacks(h):
    h.ns.State.SetPin(70001, 5)
    h.ns.State.Refresh()
    h.bags, h.bank = [(LINEN, 4)], [(LINEN, 50)]
    taken = []
    h.game(TakeFromBank=lambda i, n: taken.append((i, n)))
    h.ns.DB().bankFolded = False
    h.fire("BANKFRAME_OPENED")
    assert h.rows("BankCard") == [("Take 6 Linen Cloth", "For your pinned batch")]
    row = h.card("BankCard").rows[1]
    row.Click(row)
    assert taken == [(LINEN, 6)]
    h.fire("BANKFRAME_CLOSED")
    assert not h.up("BankCard")


@pytest.fixture
def bank(h):
    """A bank window of Baganator's with its tag; the game's own is there but never seen."""
    h.ns.State.SetPin(70001, 5)
    h.ns.State.Refresh()
    h.bags, h.bank = [(LINEN, 4)], [(LINEN, 50)]
    h.lua.execute("""
        Frames, Listeners = {}, {}
        Baganator = { API = { Skins = { RegisterListener = function(fn) Listeners[#Listeners + 1] = fn end, GetAllFrames = function() return Frames end } } }
        function BagWindow(tag, l, t, w, h)
            local f = CreateFrame("Frame", nil, UIParent)
            f:SetSize(w, h)
            f:SetPoint("TOPLEFT", UIParent, "BOTTOMLEFT", l, t)
            Frames[#Frames + 1] = { regionType = "ButtonFrame", region = f, tags = { tag } }
            return f
        end""")
    h.window = lambda *a: h.lua.globals().BagWindow(*a)

    def enter():
        h.ns.UI.Hud.Refresh()
        h.fire("BANKFRAME_OPENED")
    h.enter = enter
    return h


def box(f):
    return f.GetLeft(f), f.GetRight(f), f.GetTop(f), f.GetBottom(f)


def apart(a, b):
    (al, ar, at, ab), (bl, br, bt, bb) = box(a), box(b)
    return ar <= bl + .5 or br <= al + .5 or ab >= bt - .5 or bb >= at - .5


def test_the_bank_tips_begin_as_a_square_at_the_windows_corner(bank):
    w = bank.window("bank", 100, 700, 500, 400)
    bank.enter()
    square = bank.card("BankCardSquare")
    assert square.IsVisible(square) and not bank.up("BankCard")
    l, r, t, b = box(square)
    assert r <= w.GetLeft(w) and b >= w.GetTop(w), "above the corner, left of the bag slots"
    assert "1 thing" in square.words
    square.Click(square)
    assert bank.up("BankCard") and square.IsVisible(square)
    bank.fire("BANKFRAME_CLOSED")
    assert not bank.up("BankCard") and not square.IsShown(square)
    bank.fire("BANKFRAME_OPENED")
    assert bank.up("BankCard"), "as it was left"
    square.Click(square)
    assert not bank.up("BankCard")
    bank.fire("BANKFRAME_CLOSED"), bank.fire("BANKFRAME_OPENED")
    assert not bank.up("BankCard") and square.IsVisible(square)


def test_the_cross_folds_the_bank_card(bank):
    bank.window("bank", 100, 700, 500, 400)
    bank.ns.DB().bankFolded = False
    bank.enter()
    card = bank.card("BankCard")
    card.close.Click(card.close)
    assert not bank.up("BankCard") and bank.up("BankCardSquare") and bank.ns.DB().bankFolded is True


@pytest.mark.parametrize("left,top,bag", [(20, 740, (560, 500, 420, 460)), (500, 700, (20, 600, 420, 400)), (300, 760, (880, 420, 400, 400)), (0, 768, None)])
def test_the_open_card_finds_room_in_front(bank, left, top, bag):
    P = bank.lua.globals().UIParent
    w = bank.window("bank", left, top, 440, 300)
    others = [bank.window("backpack", *bag)] if bag else []
    bank.ns.DB().bankFolded = False
    bank.enter()
    card, square = bank.card("BankCard"), bank.card("BankCardSquare")
    l, r, t, b = box(card)
    assert l >= -.5 and b >= -.5 and r <= P.GetWidth(P) + .5 and t <= P.GetHeight(P) + .5, "on the screen"
    for other in [w, square] + others:
        assert apart(card, other)
    assert card.strata == "HIGH" and card.raised


def test_a_full_screen_leaves_the_card_on_it_all_the_same(bank):
    P = bank.lua.globals().UIParent
    bank.window("bank", 0, P.GetHeight(P), P.GetWidth(P), P.GetHeight(P))
    bank.ns.DB().bankFolded = False
    bank.enter()
    l, r, t, b = box(bank.card("BankCard"))
    assert l >= -.5 and b >= -.5 and r <= P.GetWidth(P) + .5 and t <= P.GetHeight(P) + .5


def test_whole_stacks_come_until_there_are_enough(ui):  # noqa: F811
    ui.lua.execute("""used = {}
        Enum = Enum or {}
        Enum.BagIndex = {CharacterBankTab_1 = 6}
        local stacks = {{itemID=1, stackCount=5}, {itemID=2, stackCount=5}, {itemID=1, stackCount=5}, {itemID=1, stackCount=5}}
        C_Container = {GetContainerNumSlots=function(b) return b == 6 and 4 or 0 end, GetContainerItemInfo=function(_, s) return stacks[s] end,
            UseContainerItem=function(b, s) used[#used + 1] = s end}""")
    assert ui.ns.Game.TakeFromBank(1, 7) == 10
    assert list(ui.lua.globals().used.values()) == [1, 3]


def test_the_trainer_card_names_what_the_guide_needs(h):
    step = lambda **k: h.lua.table_from({"kind": "craft", **k})
    h.lua.execute("local ns, steps = ... ns.ProfessionView.Steps = function() return steps end", h.ns,
                  h.lua.table(step(spell=70002, unknown=True, to=70, **{"from": 50})))
    h.game(TrainerServices=lambda: h.lua.table(*[h.lua.table(index=i, name=x, cost=200) for i, x in ((3, "Vest"), (4, "Cape"))]))
    h.fire("TRAINER_SHOW")
    (text, note), = h.rows("TrainerCard")
    assert text == "Learn Vest" and note.startswith("Your guide makes it from 50 to 70, 2s")
    assert h.card("TrainerCard").more.text == "1 more here can wait"
    h.fire("TRAINER_CLOSED")
    assert not h.up("TrainerCard")


def test_both_orders_of_what_a_trainer_answers(ui):  # noqa: F811
    ui.lua.execute("""local all = {{"Head", "header"}, {"A", "available"}, {"B", "", "available"}, {"C", "unavailable"}, {"D", "", "used"}}
        GetNumTrainerServices = function() return #all end
        GetTrainerServiceInfo = function(i) return unpack(all[i]) end
        GetTrainerServiceCost = function() return 7 end""")
    assert [(s.index, s.name, s.cost) for s in ui.ns.Game.TrainerServices().values()] == [(2, "A", 7), (3, "B", 7)]


# Tracking ------------------------------------------------------------------------------------------------------

def test_a_word_when_nothing_is_tracked_once_a_zone(h):
    h.profs, h.known, h.on = [(186, 50)], {2580}, False
    zone = {"map": 1}
    h.game(Tracking=lambda spells: h.on, Zone=lambda: h.lua.table(map=zone["map"], x=.5, y=.5, inInstance=False))
    h.ns.State.Refresh()
    seen = []
    h.lua.execute("local ns, seen = ... ns.UI.Toast.Show = function(_, text) seen(text) end", h.ns, seen.append)
    h.fire("ZONE_CHANGED_NEW_AREA")
    h.fire("PLAYER_CONTROL_GAINED")
    assert seen == ["Find Minerals is off"]
    zone["map"], h.on = 2, True
    h.fire("ZONE_CHANGED_NEW_AREA")
    zone["map"], h.on = 3, None      # the game does not say, or something else is tracked on purpose
    h.fire("ZONE_CHANGED_NEW_AREA")
    zone["map"], h.on = 4, False
    h.ns.Options.Set("trackHint", False)
    h.fire("ZONE_CHANGED_NEW_AREA")
    assert len(seen) == 1


# Collecting -------------------------------------------------------------------------------------------------------

def test_collect_twenty(h):
    h.bags, h.bank = [(LINEN, 5)], [(LINEN, 3)]
    fc = h.lua.globals().SlashCmdList.FOREVERCOMPENDIUM
    fc("track 20 linen cloth")
    assert h.rows("GoalCard") == [("Linen Cloth", "8 of 20")]
    assert h.ns.Verdict.For(LINEN).text == "Keep: you collect 20 and have 8"
    assert not h.up("Notice")
    h.lua.globals().WowStub.HoldTimers()
    h.bags = [(LINEN, 18)]
    h.fire("BAG_UPDATE_DELAYED")
    h.lua.globals().WowStub.RunTimers()
    assert h.rows("GoalCard") == [("Linen Cloth", "Done: 21 of 20")]
    assert list(h.ns.Goals.News().values()) == [], "said once"
    h.ns.UI.SideCards.Collect(LINEN, 0)
    assert not h.up("GoalCard")


@pytest.mark.parametrize("typed, item, want", [("20 linen cloth", LINEN, 20), ("Linen 5", LINEN, 5), ("coarse thread", THREAD, 20),
                                               ("nonsense", None, 'No item called "nonsense".')])
def test_reading_what_was_typed(h, typed, item, want):
    got = h.ns.Goals.Read(typed)
    assert got == (item, want)


def test_ten_goals_at_most(h):
    assert all(h.ns.Goals.Set(i, 5) for i in range(1, 11))
    assert not h.ns.Goals.Set(11, 5)
    assert h.ns.Goals.Set(3, 0) and h.ns.Goals.Set(11, 5)


# What was paid ------------------------------------------------------------------------------------------------------

def test_the_average_of_what_was_paid(h):
    P = h.ns.Paid
    P.Add(LINEN, 10, 1000)
    P.Add(LINEN, 10, 3000)
    assert P.Each(LINEN) == 200
    P.Add(LINEN, 200, 10000)
    assert P.Each(LINEN) == 50, "old purchases fade"
    assert "you paid 50c each lately" in [x.text for x in h.ns.Verdict.For(LINEN).lines.values()]
    h.ns.Options.Set("paid", False)
    assert P.Each(LINEN) is None


def test_a_recipe_at_what_was_paid(h):
    R = h.ns.Recipes.Get(70001)
    h.lua.execute("local ns = ... ns.Prices.Cost = function(i) return i == 2320 and 10 or nil end", h.ns)
    assert h.ns.Paid.Recipe(R) is None
    h.ns.Paid.Add(LINEN, 1, 100)
    assert h.ns.Paid.Recipe(R) == 210


def test_only_a_purchase_that_went_through_counts(h):
    P = h.ns.Paid
    h.lua.execute("""C_AuctionHouse = {StartCommoditiesPurchase=function() end, ConfirmCommoditiesPurchase=function() end, PlaceBid=function() end,
            GetAuctionInfoByID=function(id) return {itemKey={itemID=2320}, buyoutAmount=500, quantity=5} end}
        hooksecurefunc = function(t, k, fn) local old = t[k] t[k] = function(...) old(...) fn(...) end end""")
    h.load("ForeverCompendium/Core/Paid.lua")
    P, AH = h.ns.Paid, h.lua.globals().C_AuctionHouse
    AH.StartCommoditiesPurchase(LINEN, 10)
    h.fire("COMMODITY_PRICE_UPDATED", 90, 900)
    AH.ConfirmCommoditiesPurchase(LINEN, 10)
    assert P.Each(LINEN) is None
    h.fire("COMMODITY_PURCHASE_SUCCEEDED")
    assert P.Each(LINEN) == 90
    AH.PlaceBid(7, 100)
    h.fire("AUCTION_HOUSE_PURCHASE_COMPLETED", 7)
    assert P.Each(THREAD) is None, "a bid is no purchase"
    AH.PlaceBid(7, 500)
    h.fire("AUCTION_HOUSE_PURCHASE_COMPLETED", 7)
    assert P.Each(THREAD) == 100


# Disenchanting -----------------------------------------------------------------------------------------------------

def test_an_enchanter_hears_when_dust_is_worth_more(h):
    h.lua.execute("""local d = ...
        d.items[5000] = {name="Green Helm", de=true}
        d.items[10940], d.items[10938] = {name="Strange Dust"}, {name="Lesser Magic Essence"}
        d.sources[10940] = {disenchant={low=5, high=25, quality=2}}
        d.sources[10938] = {disenchant={low=5, high=15, quality=2}}""", h.ns.Data)
    h.price = {10940: 1000, 10938: 1000}
    h.facts = {"quality": 2, "bind": 2, "class": 4, "level": 20}
    assert h.ns.Verdict.For(5000).kind == "vendor", "no enchanter"
    h.profs = [(333, 50)]
    h.ns.State.Refresh()
    a = h.ns.Verdict.For(5000)
    assert a.text == "Disenchant it: ~15s, mostly Strange Dust"
    assert h.ns.Verdict.For(5000, None, True).kind == "dust", "soulbound too"
    h.price[5000] = 5000
    assert h.ns.Verdict.For(5000).kind == "sell", "it brings more as it is"
    h.price.pop(5000)
    h.ns.Options.Set("dustAdvice", False)
    assert h.ns.Verdict.For(5000).kind == "vendor"


# Fishing ------------------------------------------------------------------------------------------------------------

@pytest.fixture
def fish(h):
    h.profs, h.pole, h.lure = [(356, 60)], None, None
    h.bags = [(ROD, 1), (6367, 1), (LURE, 3)]
    h.game(IsPole=lambda i: i in (ROD, 6367), Worn=lambda s: h.pole if s == 16 else None, PoleWorn=lambda: h.pole in (ROD, 6367),
           LureLeft=lambda: h.lure, SpellName=lambda s: "Fishing" if s in (7620, 7731) else "Other")
    h.ns.State.Refresh()
    h.button = lambda: h.lua.globals().ForeverCompendiumFishButton
    h.macro = lambda: h.button().GetAttribute(h.button(), "macrotext")
    return h


def test_one_button_for_pole_lure_and_cast(fish):
    B = fish.ns.UI.FishBar
    fish.fire("PLAYER_EQUIPMENT_CHANGED")
    assert not fish.up("FishBar"), "no pole in hand"
    assert B.Toggle() and fish.macro() == "/equip item:6367", "the better pole"
    fish.pole = 6367
    B.Refresh()
    assert fish.macro() == "/use item:6529\n/use 16"
    fish.lure = 300
    B.Refresh()
    assert fish.macro() == "/cast Fishing"
    assert "lure 5 min" in fish.card("FishBar").note.text
    fish.lure = None
    fish.ns.Options.Set("fishLure", False)
    B.Refresh()
    assert fish.macro() == "/cast Fishing"


def test_a_size_changed_in_a_fight_leaves_the_bar_alone(fish):
    fish.pole = ROD
    fish.fire("PLAYER_EQUIPMENT_CHANGED")
    bar = fish.card("FishBar")
    before = bar.GetScale(bar)
    fish.game(InCombat=lambda: True)
    fish.ns.Options.Set("townScale", 1.25)
    fish.ns.UI.Rescale()
    assert bar.GetScale(bar) == before
    fish.game(InCombat=lambda: False)
    fish.ns.UI.Rescale()
    assert bar.GetScale(bar) == 1.25


def test_it_stops_asking_for_a_lure_that_never_shows(fish):
    F, fish.pole = fish.ns.Fishing, ROD
    assert F.Next()[0] == "lure"
    F.LurePut(0)
    F.LurePut(3)
    assert F.Next()[0] == "lure", "a second click on the same cast is not a second try"
    F.LurePut(20)
    assert F.Next() == "cast"


def test_the_bar_comes_with_the_pole_and_is_gone_in_a_fight(fish):
    fish.pole = ROD
    fish.fire("PLAYER_EQUIPMENT_CHANGED")
    assert fish.up("FishBar")
    fish.fire("PLAYER_REGEN_DISABLED")
    assert not fish.up("FishBar")
    fish.game(InCombat=lambda: True)
    before = fish.macro()
    fish.lure = 100
    fish.ns.UI.FishBar.Refresh()
    assert not fish.up("FishBar") and fish.macro() == before, "a secure button is not touched in a fight"
    fish.game(InCombat=lambda: False)
    fish.fire("PLAYER_REGEN_ENABLED")
    assert fish.up("FishBar")
    fish.ns.Options.Set("fishBar", False)
    fish.ns.UI.FishBar.Refresh()
    assert not fish.up("FishBar")


def test_the_weapons_come_back(fish):
    worn, equipped = {16: 100, 17: 200}, []
    fish.game(Worn=lambda s: worn.get(s), Equip=lambda i, s: equipped.append((i, s)))
    fish.ns.UI.FishBar.Toggle()
    b = fish.button()
    b.scripts.PreClick(b)
    fish.pole = 6367
    fish.ns.UI.FishBar.Refresh()
    back = fish.card("FishBar").back
    assert back.IsShown(back)
    back.Click(back)
    assert equipped == [(100, 16), (200, 17)]


def test_the_log_of_the_catch(fish):
    F = fish.ns.Fishing
    one = lambda item, n: fish.lua.table(fish.lua.table(item=item, count=n))
    assert F.Catch(one(LINEN, 1), 1420, 10)
    assert not F.Catch(one(LINEN, 1), 1420, 10.5), "the game says it twice"
    assert F.Catch(one(LINEN, 2), 1420, 30) and F.Catch(one(THREAD, 1), 1421, 60)
    assert [(w.map, w.n, w.worth, w["items"][1].n) for w in F.Log().values()] == [(1420, 2, 30, 3), (1421, 1, 10, 1)]
    assert F.Session().n == 3 and F.Session().worth == 40
    F.Forget()
    assert not list(F.Log().values()) and F.Session().n == 0


def test_the_sound_is_put_back(fish):
    vol = {"Sound_MusicVolume": "0.4", "Sound_AmbienceVolume": "0.6", "Sound_SFXVolume": "0.5"}
    before = dict(vol)
    fish.game(CVar=vol.get, SetCVar=lambda k, v: vol.update({k: v}))
    fish.fire("UNIT_SPELLCAST_CHANNEL_START", "player", "x", 7731)
    assert vol == before, "off unless asked for"
    fish.ns.Options.Set("fishLoud", True)
    fish.fire("UNIT_SPELLCAST_CHANNEL_START", "player", "x", 1)
    assert vol == before, "not for another spell"
    fish.fire("UNIT_SPELLCAST_CHANNEL_START", "player", "x", 7731)
    assert vol["Sound_MusicVolume"] == "0" and vol["Sound_SFXVolume"] == "1"
    fish.fire("UNIT_SPELLCAST_CHANNEL_START", "player", "x", 7731)
    fish.fire("UNIT_SPELLCAST_CHANNEL_STOP", "player", "x", 7731)
    assert vol == before and fish.ns.DB().fishSound is None


# The page -----------------------------------------------------------------------------------------------------------

def test_every_tab_of_the_tracker(fish):
    ns, UI = fish.ns, fish.ns.UI
    ns.DB().cooldowns = fish.lua.table_from({"Alt-Realm": fish.lua.table_from({70001: 0})})
    ns.Fishing.Catch(fish.lua.table(fish.lua.table(item=LINEN, count=2)), 1420, 100)
    ns.Goals.Set(LINEN, 20)
    fish.lua.execute("""local d = ...
        d.maps[1420] = {name="Tirisfal Glades", rect={0,3000,0,3000}, parent=1415}
        d.nodeKinds = {["Copper Vein"]={kind="ore",skill=1,item=2770}}
        d.nodes = {[1420]={["Copper Vein"]="500500100100"}}""", ns.Data)
    fish.game(Zone=lambda: fish.lua.table(map=1420, x=.4, y=.4, name="Tirisfal Glades", inInstance=False),
              Position=lambda: ns.Travel.World(1420, .4, .4)[1:])
    page = lambda: UI.PageFrame("tracker")
    shown = lambda: [(r.name, r.details) for r in page().list["items"].values()]
    UI.Tracker.Open("cooldowns")
    assert shown()[0][0] == "Shirt" and "Alt" in shown()[0][1]
    UI.Tracker.Open("characters")
    assert {n for n, _ in shown()} == {"Me (you)", "Alt", "Far", "Foe"}
    page().SetFilter(page(), "Shirt")
    (name, details), = shown()
    assert name == "Shirt" and details.startswith("Made by ") and "Alt" in details
    page().SetFilter(page(), "")
    UI.Tracker.Open("goals")
    assert shown() == [("Linen Cloth", "0 of 20")]
    row = page().list["items"][1]
    row.one[2]()
    assert ns.Goals.Want(LINEN) == 25
    UI.Tracker.Open("nodes")
    assert shown()[0][0] == "Copper Vein" and "2 places" in shown()[0][1]
    UI.Tracker.Open("fishing")
    assert shown() == [("Tirisfal Glades: 1 catch", "2 Linen Cloth")]


def test_collect_on_the_page_of_an_item(h):
    h.ns.UI.Open("item", LINEN)
    chip = h.ns.UI.PageFrame("item").collect
    assert chip.label.text == "Collect 20"
    chip.Click(chip)
    assert h.ns.Goals.Want(LINEN) == 20 and chip.label.text == "Collecting 20"
    chip.Click(chip)
    assert h.ns.Goals.Want(LINEN) is None
