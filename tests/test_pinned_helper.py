"""The helper never changes a player's pin or crafts without a click."""
import pytest

from letters import unfold


@pytest.fixture
def player(fc):
    fc.load_all()
    fc.g = fc.lua.globals()
    fc.fire = fc.g.WowStub.Fire
    fc.bags, fc.bank, fc.alts = {2589: 8}, {}, {}
    fc.skills = [(197, "Tailoring", 25), (171, "Alchemy", 1), (333, "Enchanting", 1)]
    fc.known = {2963, 2387, 7418}
    fc.game(Professions=lambda: fc.lua.table(*[
            fc.lua.table(skillLine=n, name=name, skill=s, max=75) for n, name, s in fc.skills]),
            KnowsSpell=lambda s: s in fc.known,
            BagCount=lambda i: fc.bags.get(i, 0),
            TotalCount=lambda i: fc.bags.get(i, 0) + fc.bank.get(i, 0),
            AltCount=lambda i: fc.alts.get(i, 0))
    fc.db = fc.ns.DB()
    fc.db.pinnedRecipe, fc.db.pinnedCrafts = 2963, 4

    def open_profession(line=197):
        fc.g.UIStub.openProfession = line
        fc.g.WowStub.HoldTimers()
        fc.fire("TRADE_SKILL_SHOW")
        fc.g.WowStub.RunTimers()
        return unfold(fc.g.ForeverCompendiumHelper)

    fc.open = open_profession
    fc.calls = lambda: list(fc.g.UIStub.tradeCalls.values())
    yield fc
    assert list(fc.g.WowStub.printed.values()) == []


def click(b):
    b.Click(b)


def texts(p, h):
    return list(p.g.UIStub.Texts(h).values())


def can_craft(h):
    """The one main button is there and starts a craft; else it is hidden or finds something."""
    main = h.card.main
    return main.IsVisible(main) and h.view.now.action.kind == "craft"


def test_exact_batch_can_cross_skill_boundary_without_repeating(player):
    p = player
    h = p.open()
    assert h.pinMode.selected and h.view.now.pinned
    assert "Craft 4" in texts(p, h) and "Ready in bags. Makes 4." in texts(p, h)
    assert h.card.plan.GetRight(h.card.plan) < h.GetRight(h)
    click(h.skillMode)
    assert not h.view.now.pinned and h.view.now.spell == 2387
    assert h.view.now.craftCount == 0  # the skill path now suggests a cloak
    click(h.pinMode)
    assert p.calls() == []
    click(h.card.main)
    assert p.calls() == ["CraftRecipe 2963 4"]
    assert list(p.g.UIStub.tradePending.values()) == [0]
    p.skills[0] = (197, "Tailoring", 29)
    p.bags.clear()
    p.fire("BAG_UPDATE_DELAYED")
    assert not can_craft(h) and p.db.pinnedCrafts == 4
    assert p.calls() == ["CraftRecipe 2963 4"]


def test_pinned_counts_show_storage_and_farm_link_without_crafting(player):
    p = player
    p.bags[2589] = 3
    p.bank[2589] = 2
    p.alts[2589] = 5
    h = p.open()
    p.ns.Data.farms = p.lua.table_from({2589: p.lua.table()})
    p.fire("BAG_UPDATE_DELAYED")
    said = " ".join(" ".join(texts(p, h)).split())
    assert "Take 2 Linen Cloth from your bank. You'll still need 3 more." in said, "it says what lies there"
    assert not can_craft(h)
    p.bank.clear()
    p.fire("BAG_UPDATE_DELAYED")
    assert "Check your other characters for 5 Linen Cloth ." in " ".join(" ".join(texts(p, h)).split())
    p.alts.clear()
    p.fire("BAG_UPDATE_DELAYED")
    assert "Need 5 more" in texts(p, h)
    assert h.view.details[1].need == 8 and h.view.details[1].have == 3
    assert "Find Linen Cloth" in texts(p, h)
    click(h.card.main)
    assert p.ns.UI.Current() == ("farms", 2589)
    click(h.card.plan)
    assert p.ns.UI.Current() == "home"
    assert p.db.pinnedRecipe == 2963 and p.calls() == []


@pytest.mark.parametrize("change", ["bags", "known", "pin", "count", "profession", "api", "skill"])
def test_stale_button_never_sends_an_outdated_batch(player, change):
    p = player
    h = p.open()
    assert can_craft(h)
    if change == "bags":
        p.bags[2589] = 7
    elif change == "known":
        p.known.clear()
    elif change == "pin":
        p.db.pinnedRecipe = 2387
    elif change == "count":
        p.db.pinnedCrafts = 2
    elif change == "profession":
        p.g.UIStub.openProfession = 171
    elif change == "api":
        p.lua.execute("C_TradeSkillUI.CraftRecipe = nil")
    else:
        p.skills.clear()
    click(h.card.main)
    assert p.calls() == []


def test_no_batch_action_for_unknown_recipe_or_enchant(player):
    p = player
    p.known.remove(2963)
    h = p.open()
    assert "Learn it first: " in texts(p, h)
    assert not can_craft(h)
    p.fire("TRADE_SKILL_CLOSE")
    p.db.pinnedRecipe = 7418
    p.game(BagCount=lambda _: 500)
    p.open(333)
    assert h.view.now.pinned and h.view.now.enchant
    assert not can_craft(h)
    assert "Cast it from the profession window." in texts(p, h)
    assert p.calls() == []


def test_pin_does_not_replace_a_different_profession_and_reopen_defaults_to_pin(player):
    p = player
    h = p.open(171)
    assert not h.pinMode.IsShown(h.pinMode)
    p.fire("TRADE_SKILL_CLOSE")
    p.open(197)
    click(h.skillMode)
    assert not h.view.now.pinned
    p.fire("BAG_UPDATE_DELAYED")
    assert not h.view.now.pinned
    p.fire("TRADE_SKILL_CLOSE")
    p.open(197)
    assert h.view.now.pinned
    p.db.pinnedRecipe = None
    p.ns.State.Refresh()
    assert not h.pinMode.IsShown(h.pinMode) and not h.card.plan.IsShown(h.card.plan)
    assert p.calls() == []


def test_live_recipe_page_updates_pin_and_counts_in_open_helper(player):
    p = player
    h = p.open()
    p.ns.UI.Open("recipe", 2963)
    page = p.ns.UI.PageFrame("recipe")
    click(page.plus)
    assert h.view.now.crafts == 5 and not can_craft(h)
    click(page.minus)
    assert h.view.now.crafts == 4 and can_craft(h)
    click(page.pinButton)
    assert not h.pinMode.IsShown(h.pinMode)
    assert p.calls() == []


def test_yield_does_not_inflate_the_quantity_sent_to_the_game(player):
    p = player
    h = p.open()
    p.ns.Data.recipes[2963].makesCount = 3
    p.fire("BAG_UPDATE_DELAYED")
    assert "Ready in bags. Makes 12." in texts(p, h)
    click(h.card.main)
    assert p.calls() == ["CraftRecipe 2963 4"]
