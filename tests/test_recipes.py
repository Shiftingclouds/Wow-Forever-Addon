import pytest


@pytest.fixture
def fc(fc):
    fc.load_core()
    fc.data()
    fc.game(Build=lambda: "1.60.1.71139")
    return fc


@pytest.fixture
def fc_nodata(fc):
    fc.ns.Data = None
    return fc


def test_colour_bands(fc):  # Linen Cloak: yellow 35, grey 60, green 47
    R = fc.ns.Recipes
    r = R.Get(2387)
    assert r.green == 47
    assert [R.Colour(r, s) for s in (1, 34, 35, 46, 47, 59, 60, 300)] == \
        ["orange", "orange", "yellow", "yellow", "green", "green", "grey", "grey"]


def test_chance(fc):
    R = fc.ns.Recipes
    r = R.Get(2387)
    assert R.Chance(r, 10) == 1 and R.Chance(r, 35) == 1 and R.Chance(r, 60) == 0
    assert abs(R.Chance(r, 40) - 0.8) < 1e-9


def test_lists(fc):
    R = fc.ns.Recipes
    assert [r.spell for r in R.ForProfession(197).values()] == [2963, 2387]
    bolt = R.Get(2963).makes
    assert [r.spell for r in R.UsedIn(bolt).values()] == [2387]
    assert [r.spell for r in R.Making(bolt).values()] == [2963]
    assert len(R.UsedIn(999999)) == 0 and R.Get(999999) is None


def test_get_is_stable_across_calls(fc):
    R = fc.ns.Recipes
    a, b = R.Get(2387), R.Get(2387)
    assert (a.spell, a.green, a.name) == (b.spell, b.green, b.name) == (2387, 47, "Linen Cloak")


def test_item_name(fc):
    assert fc.ns.Recipes.ItemName(2996) == "Bolt of Linen Cloth"
    assert fc.ns.Recipes.ItemName(999999) == "Item 999999"


def test_status_ok(fc):
    assert tuple(fc.ns.Recipes.Status()) == ("ok", "1.60.1.71139", "1.60.1.71139")
    assert fc.ns.Recipes.Footer() == "Source: game data + ForeverDB · build 1.60.1.71139"


def test_status_missing(fc_nodata):
    assert fc_nodata.ns.Recipes.Status()[0] == "missing"


def test_status_stale(fc):
    fc.game(Build=lambda: "1.60.2.80000")
    status, pack, game = fc.ns.Recipes.Status()
    assert (status, pack, game) == ("stale", "1.60.1.71139", "1.60.2.80000")
    assert fc.ns.Recipes.Footer().endswith("game is now 1.60.2.80000")


def test_game_build_erroring_or_absent_does_not_raise(fc):
    def boom():
        raise RuntimeError("no")
    fc.game(Build=boom)
    assert fc.ns.Recipes.Status()[0] == "ok"
    fc.ns.Game = None
    assert fc.ns.Recipes.Status()[0] == "ok"


def test_every_function_is_safe_without_data(fc_nodata):
    R, S = fc_nodata.ns.Recipes, fc_nodata.ns.Search
    assert R.Get(2387) is None
    assert len(R.ForProfession(197)) == 0
    assert len(R.Making(2996)) == 0
    assert len(R.UsedIn(2996)) == 0
    assert R.ItemName(2996) == "Item 2996"
    assert R.Status()[0] == "missing"
    assert "not recorded yet" in R.Footer()
    assert len(S.Find("linen")) == 0
    assert len(S.Find("l")) == 0
    assert len(S.Find(None)) == 0


def test_a_recipe_that_gives_no_skill_is_always_grey(fc):
    R = fc.ns.Recipes
    r = R.Get(2331)
    assert R.Colour(r, 30) == "orange" and R.Chance(r, 30) == 1
    r.noSkill = True
    assert R.Colour(r, 30) == "grey" and R.Chance(r, 30) == 0
