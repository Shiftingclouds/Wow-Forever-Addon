"""One pinned batch, seen from the recipe page, Suggested, and the status bar."""
import pytest


@pytest.fixture
def tailor(fc):
    fc.load_all()
    fc.bags, fc.bank, fc.alts = {}, {}, {}
    fc.known = {2387, 2963}
    fc.game(BagCount=lambda i: fc.bags.get(i, 0),
            TotalCount=lambda i: fc.bags.get(i, 0) + fc.bank.get(i, 0),
            AltCount=lambda i: fc.alts.get(i, 0),
            KnowsSpell=lambda s: s in fc.known,
            Professions=lambda: fc.lua.table(fc.lua.table(skillLine=197, name="Tailoring", skill=30, max=75)))
    fc.ui = fc.ns.UI
    fc.ui.Toggle()
    fc.ui.Open("recipe", 2387)
    fc.recipe = fc.ui.PageFrame("recipe")
    yield fc
    assert list(fc.lua.globals().WowStub.printed.values()) == []


def pin(tailor, crafts=4):
    r = tailor.recipe
    for _ in range(crafts - 1):
        r.plus.Click(r.plus)
    r.pinButton.Click(r.pinButton)
    assert r.plan.IsVisible(r.plan)
    r.plan.Click(r.plan)
    return tailor.ui.PageFrame("home").plan


def test_plan_survives_navigation_and_changing_the_batch_updates_every_view(tailor):
    p = pin(tailor)
    assert p.plan.crafts == 4 and p.plan.next.count == 4
    assert tailor.ns.Suggest.Strip(tailor.ns.State.Get())[3].count == 4
    p.action.Click(p.action)
    assert tailor.ui.Current() == ("recipe", 2963)
    assert tailor.recipe.crafts == 4
    assert tailor.ns.DB().pinnedRecipe == 2387
    tailor.ui.Back()
    p.open.Click(p.open)
    r = tailor.recipe
    assert r.crafts == 4
    r.minus.Click(r.minus)
    assert tailor.ns.DB().pinnedCrafts == 3
    view = tailor.ns.RecipeView.Build(2387, tailor.ns.State.Get())
    assert view.makesCount == 3 and view.mats[1].need == 3 and view.cost == "30c"
    assert "0/3" in tailor.lua.globals().UIStub.Texts(r).values()
    r.plan.Click(r.plan)
    assert p.plan.next.count == 3
    p.open.Click(p.open)
    r.pinButton.Click(r.pinButton)
    assert tailor.ns.DB().pinnedRecipe is None and tailor.ns.DB().pinnedCrafts is None
    tailor.ui.Open("home")
    assert not p.IsShown(p)


def test_existing_pin_and_invalid_quantities(tailor):
    db = tailor.ns.DB()
    db.pinnedRecipe = 2387
    for value, expected in [(None, 1), (-3, 1), (3.8, 3), ("bad", 1), (99999, 999)]:
        db.pinnedCrafts = value
        tailor.ns.State.Refresh()
        r = tailor.recipe
        assert r.crafts == expected
        assert bool(r.minus.IsEnabled(r.minus)) == (expected > 1)
        assert bool(r.plus.IsEnabled(r.plus)) == (expected < 999)
        assert r.itemButton.GetRight(r.itemButton) <= r.minus.GetLeft(r.minus)


def test_stock_before_a_purchase_but_only_bags_count_as_ready(tailor):
    tailor.bank[2320] = 2
    tailor.alts[2996] = 4
    p = pin(tailor)
    assert p.plan.ready == 0
    assert p.plan.next.item == 2320
    assert p.plan.next.source.text == "Take 2 from your bank. You'll still need 2 more."
    assert not p.waypoint
    tailor.bank.clear()
    tailor.bags[2320] = 2
    tailor.lua.globals().WowStub.Fire("BAG_UPDATE_DELAYED")
    assert p.plan.next.item == 2996 and "other characters" in p.plan.next.source.text
    assert p.plan.ready == 0
    assert tailor.ns.Suggest.Strip(tailor.ns.State.Get())[3].item == 2996


def test_materials_ready_persists_and_does_not_claim_an_unknown_recipe_is_known(tailor):
    tailor.bags.update({2996: 4, 2320: 3})
    p = pin(tailor)
    g = tailor.lua.globals()
    assert p.plan.ready == 1 and p.plan.next.count == 1
    assert p.progress.fraction == .5 and p.action.label.text == "Show on map"
    tailor.lua.execute("local ns = ...; ns.Waypoint.Show = function(map, x, y) Destination = {map,x,y} end", tailor.ns)
    s = p.plan.next.source
    p.action.Click(p.action)
    assert list(g.Destination.values()) == [s.map, s.x, s.y]
    tailor.bags[2320] = 4
    tailor.known.clear()
    g.WowStub.Fire("BAG_UPDATE_DELAYED")
    assert p.IsVisible(p) and p.progress.fraction == 1 and p.plan.next is None
    assert p.ready.IsShown(p.ready) and not p.item.IsShown(p.item)
    assert p.action.label.text == "How to learn"
    assert tailor.ns.Suggest.Strip(tailor.ns.State.Get())[3].key == "ready"
    tailor.known.add(2387)
    g.WowStub.Fire("NEW_RECIPE_LEARNED", 2387)
    assert p.action.label.text == "View recipe"
    p.action.Click(p.action)
    assert tailor.ui.Current() == ("recipe", 2387)


def test_pinned_batch_fits_on_small_and_large_windows(tailor):
    tailor.bags[2996] = 4
    p = pin(tailor)
    home = tailor.ui.PageFrame("home")
    for width, height in [(960, 680), (1400, 820), (960, 680)]:
        tailor.ui.SetWindowSize(width, height)
        assert p.title.GetRight(p.title) < p.progress.GetLeft(p.progress)
        assert p.title.GetBottom(p.title) > p.item.GetTop(p.item)
        assert p.item.GetBottom(p.item) >= p.where.GetTop(p.where)
        assert p.where.GetBottom(p.where) > p.GetBottom(p)
        assert p.where.GetRight(p.where) < p.action.GetLeft(p.action)
        assert p.GetBottom(p) > home.cards[1].GetTop(home.cards[1])
        assert home.cards[1].GetBottom(home.cards[1]) > home.columns.GetTop(home.columns)


def test_multiple_outputs_and_enchantments(tailor):
    tailor.ns.Recipes.Get(2387).makesCount = 2
    v = tailor.ns.RecipeView.Build(2387, tailor.ns.State.Get(), 4)
    assert v.makesCount == 8 and v.mats[1].need == 4
    tailor.ui.Open("recipe", 7418)
    p = pin(tailor, 2)
    assert p.plan.crafts == 2 and p.plan.spell == 7418
    assert p.icon.picture.texture.endswith("enchanting.tga"), "it makes no item: the profession stands for it"


def test_component_rounds_up_without_replacing_the_pin(tailor):
    tailor.ns.Recipes.Get(2963).makesCount = 2
    tailor.bags[2996] = 1
    p = pin(tailor, 6)
    assert p.plan.next.count == 5
    p.action.Click(p.action)
    assert tailor.recipe.recipeID == 2963 and tailor.recipe.crafts == 3
    assert tailor.ns.DB().pinnedRecipe == 2387 and tailor.ns.DB().pinnedCrafts == 6


def test_nearby_vendor_wins_across_zone_boundaries(tailor):
    tailor.lua.execute("""
      FCData.maps[947] = {}
      FCData.maps[1] = {parent = 947}
      FCData.maps[2] = {parent = 1, rect = {0, 100, 0, 100}}
      FCData.maps[3] = {parent = 1, rect = {3000, 3100, 0, 100}}
      FCData.maps[4] = {parent = 1, rect = {100, 200, 0, 100}}
      FCData.npcs[1] = {spots = {{3, 0.5, 0.5}}}
      FCData.npcs[2] = {spots = {{4, 0.5, 0.5}}}
    """)
    ids = tailor.lua.table_from([1, 2])
    nearest = tailor.ns.Sources.Nearest
    assert nearest(ids, tailor.lua.table(map=2, x=.5, y=.5))[0] == 2
    assert nearest(ids, tailor.lua.table(map=2))[0] == 1
    assert nearest(ids, tailor.lua.table(map=3, x=.5, y=.5))[0] == 1
