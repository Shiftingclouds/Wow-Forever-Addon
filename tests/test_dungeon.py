"""The dungeon guide's run tracking (Core/Dungeon.lua), on the fixture's Deadmines.

Stops in route order: 1 Rhahk'Zor, 2 Miner Johnson (rare), 3 Sneed's Shredder, 4 Gilnid,
5 Mr. Smite, 6 Captain Greenskin, 7 Cookie (optional), 8 Edwin VanCleef."""
import pytest

DEADMINES = 36
RHAHKZOR, SNEED, GILNID, SMITE, COOKIE, VANCLEEF = 2741, 2742, 2743, 2745, 2746, 2747


@pytest.fixture
def d(fc):
    fc.load_core()
    fc.data()
    return fc.ns.Dungeon


def view(d):
    return d.View()


def test_nothing_is_tracked_outside_a_known_dungeon(d):
    assert d.Current() is None and d.View() is None
    assert d.Enter(99999) is None and d.View() is None
    assert d.Enter(None) is None


def test_entering_starts_a_run_at_the_first_boss(d):
    assert d.Enter(DEADMINES) == "deadmines"
    v = view(d)
    assert (v.title, v.done, v.total) == ("Deadmines", 0, 6), "six bosses; the rare and the optional one are extras"
    assert (v.target, v.step.name) == (1, "Rhahk'Zor")
    assert v.step.go is None and v.floor == 291
    assert [s.name for s in v.steps.values()][:3] == ["Rhahk'Zor", "Miner Johnson", "Sneed's Shredder"]


def test_a_boss_kill_ticks_it_off_and_moves_to_the_next_boss(d):
    d.Enter(DEADMINES)
    assert d.BossKilled(RHAHKZOR) is True
    v = view(d)
    assert v.done == 1 and v.steps[1].done is True
    assert (v.target, v.step.name) == (3, "Sneed's Shredder"), "the rare Miner Johnson is not the next stop"
    assert v.step.note == "Destroy the Shredder, then kill Sneed when he jumps out"
    assert v.last == "Rhahk'Zor"


def test_an_unknown_encounter_changes_nothing(d):
    d.Enter(DEADMINES)
    assert d.BossKilled(123456) is False
    assert view(d).done == 0


def test_bosses_killed_out_of_order_are_still_ticked(d):
    d.Enter(DEADMINES)
    d.BossKilled(GILNID)
    v = view(d)
    assert v.steps[4].done is True and (v.target, v.step.name) == (1, "Rhahk'Zor")


def test_killing_an_extra_counts_it_done_but_not_as_a_boss(d):
    d.Enter(DEADMINES)
    d.BossKilled(COOKIE)
    v = view(d)
    assert v.steps[7].done is True and v.done == 0


def test_the_next_step_key_ticks_the_current_stop(d):
    d.Enter(DEADMINES)
    d.Next()
    v = view(d)
    assert v.steps[1].done is True and v.step.name == "Sneed's Shredder" and v.done == 1


def test_back_undoes_the_last_tick_whoever_made_it(d):
    d.Enter(DEADMINES)
    d.BossKilled(RHAHKZOR)
    d.Next()                       # Sneed, by hand
    d.Back()
    assert view(d).step.name == "Sneed's Shredder" and view(d).done == 1
    d.Back()
    assert view(d).step.name == "Rhahk'Zor" and view(d).done == 0
    d.Back()                       # nothing left to undo
    assert view(d).done == 0


def test_choosing_a_stop_makes_it_the_next_one_until_it_is_done(d):
    d.Enter(DEADMINES)
    d.Choose(2)                    # the rare
    assert view(d).step.name == "Miner Johnson"
    d.Next()
    assert view(d).steps[2].done is True and view(d).step.name == "Rhahk'Zor"


def test_the_floor_follows_the_next_stop(d):
    d.Enter(DEADMINES)
    for enc in (RHAHKZOR, SNEED, GILNID):
        d.BossKilled(enc)
    v = view(d)
    assert v.step.name == "Mr. Smite" and v.floor == 292
    assert v.step.go == "on to Ironclad Cove"
    assert [h.text for h in v.hints.values()] == ["Gunpowder: fire the cannon at the cove door"]


def test_no_hints_on_a_floor_without_any(d):
    d.Enter(DEADMINES)
    assert len(list(view(d).hints.values())) == 0


def test_all_bosses_done_finishes_the_run(d):
    d.Enter(DEADMINES)
    for enc in (RHAHKZOR, SNEED, GILNID, SMITE, 2744, VANCLEEF):
        d.BossKilled(enc)
    v = view(d)
    assert (v.done, v.total) == (6, 6) and v.target is None and v.step is None and v.complete is True


def test_a_named_room_is_remembered_and_unknown_names_are_ignored(d):
    d.Enter(DEADMINES)
    assert d.Room("Mast Room") is True and view(d).room == "Mast Room"
    assert d.Room("Stormwind City") is False and view(d).room == "Mast Room"
    assert d.Room("") is False


def test_coming_back_into_the_same_dungeon_keeps_the_run(d):
    d.Enter(DEADMINES)
    d.BossKilled(RHAHKZOR)
    d.Leave()
    assert d.View() is None
    assert d.Enter(DEADMINES) == "deadmines" and view(d).done == 1, "died and ran back in"


def test_reset_starts_the_run_again(d):
    d.Enter(DEADMINES)
    d.BossKilled(RHAHKZOR)
    d.Reset()
    assert view(d).done == 0 and view(d).step.name == "Rhahk'Zor"


def test_listing_every_dungeon_by_level(d):
    rows = list(d.List().values())
    assert [(r.key, r.name, r.low, r.high) for r in rows] == [("deadmines", "Deadmines", 18, 24)]


def test_listeners_hear_about_changes(d, fc):
    fc.lua.execute("local ns = ...; Heard = 0; ns.Dungeon.OnChange(function() Heard = Heard + 1 end)", fc.ns)
    d.Enter(DEADMINES)
    d.BossKilled(RHAHKZOR)
    d.Next()
    assert fc.lua.globals().Heard == 3


def test_without_data_nothing_breaks(d, fc):
    fc.ns.Data = None
    assert d.Enter(DEADMINES) is None and d.View() is None and len(list(d.List().values())) == 0
