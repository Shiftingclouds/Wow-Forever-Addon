import pytest


@pytest.fixture
def fc(fc):
    fc.load_core()
    return fc


def test_history_and_recents(fc):
    N = fc.ns.Nav
    N.Push("recipe", 2331); N.Push("profession", 197); N.Push("recipe", 2331)
    assert [(r.page, r.id) for r in N.Recents().values()] == [("recipe", 2331), ("profession", 197)]
    assert tuple(N.Back()) == ("profession", 197)
    assert tuple(N.Back()) == ("recipe", 2331)
    assert N.Back() is None


def test_recents_capped_at_twenty(fc):
    for i in range(1, 31): fc.ns.Nav.Push("recipe", i)
    r = list(fc.ns.Nav.Recents().values())
    assert len(r) == 20 and r[0].id == 30


def test_favourites_toggle_and_persist(fc):
    N = fc.ns.Nav
    assert N.ToggleFavourite("recipe", 2331) is True
    assert N.ToggleFavourite("recipe", 2331) is False
    N.ToggleFavourite("profession", 197)
    assert fc.lua.eval("#ForeverCompendiumDB.favourites") == 1


def test_pages_without_id_stay_out_of_recents(fc):
    N = fc.ns.Nav
    N.Push("home"); N.Push("recipe", 2331); N.Push("search", "linen", True)
    assert [(r.page, r.id) for r in N.Recents().values()] == [("recipe", 2331)]
    assert tuple(N.Back()) == ("recipe", 2331)
    assert N.Back() == "home"


def test_replace_changes_current_without_growing_history(fc):
    N = fc.ns.Nav
    N.Push("home"); N.Push("search", "li", True); N.Replace("search", "linen")
    assert tuple(N.Current()) == ("search", "linen")
    assert N.Back() == "home"


def test_favourites_list_and_saved_tables_missing(fc):
    fc.lua.execute("ForeverCompendiumDB = { version = 1 }")
    N = fc.ns.Nav
    N.Push("recipe", 1)
    N.ToggleFavourite("recipe", 2331)
    assert N.IsFavourite("recipe", 2331) is True
    assert N.IsFavourite("recipe", 1) is False
    assert [(f.page, f.id) for f in N.Favourites().values()] == [("recipe", 2331)]


def test_can_go_back_only_with_history(fc):
    N = fc.ns.Nav
    assert N.CanGoBack() is False
    N.Push("home")
    assert N.CanGoBack() is False
    N.Push("recipe", 1)
    assert N.CanGoBack() is True
    N.Back()
    assert N.CanGoBack() is False


def test_back_brings_a_page_back_with_what_was_noted_on_it(fc):
    N = fc.ns.Nav
    N.Push("recipe", 1)
    assert N.Noted() is None
    N.Note(12)
    N.Push("recipe", 2)
    assert N.Noted() is None
    N.Back()
    assert N.Noted() == 12
    N.Push("recipe", 2)
    N.Push("recipe", 1)
    assert N.Noted() is None, "opened again from elsewhere: a fresh page"


def test_a_damaged_saved_list_keeps_what_is_whole(fc):
    fc.lua.execute("""ForeverCompendiumDB = { recents = { 5, { page = "recipe", id = 1 }, "x", { id = 3 } },
        favourites = { false, { page = "item", id = 2 } } }""")
    N = fc.ns.Nav
    assert [(r.page, r.id) for r in N.Recents().values()] == [("recipe", 1)]
    assert [(r.page, r.id) for r in N.Favourites().values()] == [("item", 2)]
    N.Push("recipe", 7)
    assert N.IsFavourite("item", 2) is True and len(N.Recents()) == 2
