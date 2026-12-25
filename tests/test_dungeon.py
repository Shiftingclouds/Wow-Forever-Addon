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


# A new copy of the dungeon ------------------------------------------------------------------------
# The game does not say which copy of a dungeon the character is in (T:dungeons-1).

ALL = (RHAHKZOR, SNEED, GILNID, SMITE, 2744, VANCLEEF)
HOUR = 3600


def test_a_finished_dungeon_entered_again_starts_a_new_run(d):
    d.Enter(DEADMINES, None, 100)
    for enc in ALL:
        d.BossKilled(enc, 200)
    assert view(d).complete is True
    d.Leave(300)
    d.Enter(DEADMINES, None, 900)
    assert view(d).done == 0 and view(d).step.name == "Rhahk'Zor"


def test_a_boss_that_is_alive_again_means_a_new_copy(d):
    d.Enter(DEADMINES, None, 100)
    d.BossKilled(RHAHKZOR, 200)
    d.BossKilled(SNEED, 400)
    d.Leave(500)
    d.Enter(DEADMINES, None, 1000)
    assert view(d).done == 2, "half done: perhaps only a walk outside"
    d.BossPulled(RHAHKZOR, 1100)
    assert view(d).done == 0
    d.BossKilled(RHAHKZOR, 1200)
    assert view(d).done == 1 and view(d).step.name == "Sneed's Shredder"


def test_a_boss_killed_again_starts_the_new_run_with_that_kill(d):
    d.Enter(DEADMINES, None, 100)
    d.BossKilled(RHAHKZOR, 200)
    d.BossKilled(SNEED, 400)
    d.BossKilled(RHAHKZOR, 2000)
    assert view(d).done == 1 and view(d).steps[1].done is True and view(d).steps[3].done is False


def test_one_kill_reported_twice_is_one_kill(d):
    d.Enter(DEADMINES, None, 100)
    d.BossKilled(RHAHKZOR, 200)
    d.BossKilled(SNEED, 230)
    d.BossKilled(SNEED, 231)        # BOSS_KILL and ENCOUNTER_END both arrive
    assert view(d).done == 2


def test_a_boss_ticked_by_hand_was_not_killed(d):
    d.Enter(DEADMINES, None, 100)
    d.Next(110)                     # Rhahk'Zor, ticked by mistake
    d.BossPulled(RHAHKZOR, 900)
    assert view(d).done == 1, "his first fight is no sign of a new copy"
    d.BossKilled(RHAHKZOR, 960)
    assert view(d).done == 1


def test_the_games_reset_message_ends_the_run_while_outside(d):
    d.Enter(DEADMINES, None, 100)
    d.BossKilled(RHAHKZOR, 200)
    d.SystemMessage("Deadmines has been reset.")
    assert view(d).done == 1, "inside, it speaks of another copy"
    d.Leave(300)
    d.SystemMessage("Wailing Caverns has been reset.")
    d.SystemMessage("You have been in the Deadmines before.")
    d.SystemMessage(None)           # a value this client hides
    d.Enter(DEADMINES, None, 400)
    assert view(d).done == 1
    d.Leave(500)
    d.SystemMessage("Deadmines has been reset.")
    d.Enter(DEADMINES, None, 600)
    assert view(d).done == 0


def test_the_reset_message_is_read_in_the_players_language(d, fc):
    fc.lua.globals().INSTANCE_RESET_SUCCESS = "%s wurde zur\u00fcckgesetzt."
    where = fc.lua.table_from({"name": "Die Todesminen"})
    d.Enter(DEADMINES, where, 100)
    d.BossKilled(RHAHKZOR, 200)
    d.Leave(300)
    d.SystemMessage("Die Todesminen wurde zur\u00fcckgesetzt.")
    d.Enter(DEADMINES, where, 400)
    assert view(d).done == 0


# A reload in the middle of a run (T:dungeons-7) ------------------------------------------------------

def reload(fc, keep=True):
    """The addon loaded afresh, with the saved variables of the first one."""
    import conftest
    again = conftest.FC()
    if keep:
        dump = fc.lua.eval("""function()
            local function ser(v)
                if type(v) == "table" then
                    local o = {}
                    for k, x in pairs(v) do o[#o + 1] = "[" .. ser(k) .. "]=" .. ser(x) end
                    return "{" .. table.concat(o, ",") .. "}"
                elseif type(v) == "string" then return string.format("%q", v) end
                return tostring(v)
            end
            return ser(ForeverCompendiumDB)
        end""")()
        again.lua.execute("ForeverCompendiumDB = " + dump)
    again.load_core()
    again.data()
    return again.ns.Dungeon


def test_a_reload_in_the_middle_of_a_run_keeps_it(d, fc):
    d.Enter(DEADMINES, None, 100)
    d.BossKilled(RHAHKZOR, 200)
    d.Next(300)
    d.Choose(7, 310)
    after = reload(fc)
    assert after.Current() is None and after.Preview("deadmines").done == 0, "taken up again only inside"
    after.Enter(DEADMINES, None, 400)
    v = after.View()
    assert v.done == 2 and v.step.name == "Cookie" and v.last == "Sneed's Shredder"
    assert v.confirmed == 1, "and which one the game reported"
    after.BossPulled(RHAHKZOR, 500)
    assert after.View().done == 0, "the rule for a new copy still holds"


def test_a_run_from_hours_ago_is_not_taken_up_again(d, fc):
    d.Enter(DEADMINES, None, 100)
    d.BossKilled(RHAHKZOR, 200)
    after = reload(fc)
    after.Enter(DEADMINES, None, 200 + 3 * HOUR + 1)
    assert after.View().done == 0


def test_a_finished_run_stays_on_show_after_a_reload_but_not_on_the_next_visit(d, fc):
    d.Enter(DEADMINES, None, 100)
    for enc in ALL:
        d.BossKilled(enc, 200)
    after = reload(fc)
    after.Enter(DEADMINES, None, 260)
    assert after.View().complete is True, "still inside"
    after.Leave(300)
    after.Enter(DEADMINES, None, 400)
    assert after.View().done == 0


def test_a_run_finished_before_a_logout_outside_is_over(d, fc):
    d.Enter(DEADMINES, None, 100)
    for enc in ALL:
        d.BossKilled(enc, 200)
    after = reload(fc)
    after.Leave(500)                # the game put the character outside
    after.Enter(DEADMINES, None, 900)
    assert after.View().done == 0


def test_looking_at_a_dungeon_saves_nothing(d, fc):
    d.Preview("deadmines")
    d.Enter(DEADMINES, None, 100)
    d.View()
    d.Leave(200)
    assert fc.ns.DB().dungeonRuns is None


def test_a_run_of_other_stops_or_damaged_data_is_not_taken_up(d, fc):
    d.Enter(DEADMINES, None, 100)
    d.BossKilled(RHAHKZOR, 200)
    fc.lua.execute("""for _, mine in pairs(ForeverCompendiumDB.dungeonRuns) do
        mine.runs.deadmines.stops = "Another Boss|" .. mine.runs.deadmines.stops end""")
    after = reload(fc)
    after.Enter(DEADMINES, None, 300)
    assert after.View().done == 0, "after an update its numbers would tick the wrong bosses"
    fc.lua.execute("ForeverCompendiumDB.dungeonRuns = { ['local'] = { runs = { deadmines = 5 }, wings = {} } }")
    after = reload(fc)
    after.Enter(DEADMINES, None, 300)
    assert after.View().done == 0


# Wings: several dungeons that share one instance (T:dungeons-2, T:dungeons-3) -----------------------

KEEP = """
    local function wing(name, floor, rooms, stops, picture)
        local rec = { name = "The Keep: " .. name, instance = 7, levels = { 20, 30 }, stops = stops, rooms = {},
            floors = { { map = floor, name = name .. " Hall", yards = { 1000, 500 }, picture = picture } },
            paths = {}, hints = {} }
        for i, room in ipairs(rooms) do rec.rooms[i] = { name = room, boxes = {} } end
        return rec
    end
    local function boss(name, x, y, ...)
        return { kind = "boss", name = name, x = x, y = y, floor = 0, encounters = { ... } }
    end
    FCData = { dungeonByInstance = { [7] = { "east", "west" } }, dungeons = {
        east = wing("East", 71, { "Library", "Yard" }, { boss("Ada", 0.1, 0.1, 501), boss("Bo", 0.2, 0.1, 502) }),
        west = wing("West", 72, { "Chapel", "Yard" }, { boss("Cy", 0.1, 0.1, 601), boss("Di", 0.1, 0.2, 602),
            boss("Ed", 0.1, 0.3, 602) }),
    } }
    for _, rec in pairs(FCData.dungeons) do
        for _, stop in ipairs(rec.stops) do stop.floor = rec.floors[1].map end
    end
"""


@pytest.fixture
def keep(fc):
    fc.load_core()
    fc.lua.execute(KEEP)
    fc.ns.Data = fc.lua.globals().FCData
    fc.where = lambda **what: fc.lua.table_from(what)
    return fc


def test_the_games_map_tells_which_wing_you_are_in(keep):
    d = keep.ns.Dungeon
    assert d.Enter(7) == "east", "nothing to go by: the first"
    assert d.Enter(7, keep.where(map=72)) == "west", "and it is looked at again when the room changes"
    assert d.Enter(7, keep.where(map=9999)) == "west"


def test_a_room_only_one_wing_has_tells_the_wing(keep):
    d = keep.ns.Dungeon
    d.Enter(7)
    assert d.Enter(7, keep.where(room="Yard")) == "east", "both have a Yard"
    assert d.Enter(7, keep.where(room="Chapel")) == "west"
    assert d.Enter(7, keep.where(room="Yard")) == "west"
    assert d.Enter(7, keep.where(room="East Hall")) == "east", "the name of its floor will do too"


def test_a_boss_tells_the_wing_as_soon_as_the_fight_begins(keep):
    d = keep.ns.Dungeon
    d.Enter(7)
    d.BossPulled(601, 100)
    assert d.Current() == "west"


def test_running_back_after_a_wipe_shows_the_same_wing(keep):
    d = keep.ns.Dungeon
    d.Enter(7, keep.where(map=72), 100)
    d.BossKilled(601, 200)
    d.Leave(300)
    assert d.Enter(7, None, 400) == "west" and d.View().done == 1


def test_the_wing_of_the_last_visit_is_remembered_through_a_reload(keep):
    d = keep.ns.Dungeon
    d.Enter(7, keep.where(room="Chapel"), 100)
    who = list(keep.ns.DB().dungeonRuns.values())[0]
    assert who.wings[7] == "west"


def test_a_way_through_to_the_other_wing_does_not_tell_the_wing(keep):
    keep.lua.execute("FCData.dungeons.east.rooms[1].passage = true")
    d = keep.ns.Dungeon
    d.Enter(7, keep.where(room="Chapel"))
    assert d.Enter(7, keep.where(room="Library")) == "west"


def test_where_a_wing_has_no_map_of_its_own_the_map_tells_nothing(keep):
    """Upper Blackrock Spire: the game can only show a map of the lower half there."""
    keep.lua.execute("FCData.dungeons.west.floors[1].picture = true")
    d = keep.ns.Dungeon
    d.Enter(7, keep.where(room="Chapel"))
    assert d.Enter(7, keep.where(map=71)) == "west"


def test_a_map_that_a_boss_kill_has_proved_wrong_is_not_believed_again(keep):
    d = keep.ns.Dungeon
    d.Enter(7, keep.where(map=71))
    d.BossKilled(601, 100)
    assert d.Enter(7, keep.where(map=71)) == "west"


def test_two_bosses_in_one_fight_are_ticked_together(keep):
    d = keep.ns.Dungeon
    d.Enter(7)
    d.BossKilled(601, 100)
    keep.lua.execute("local ns = ...; Heard = 0; ns.Dungeon.OnChange(function() Heard = Heard + 1 end)", keep.ns)
    d.BossKilled(602, 200)
    v = d.View()
    assert (v.done, v.total, v.complete) == (3, 3, True)
    assert keep.lua.globals().Heard == 1


def test_a_new_copy_is_new_for_every_wing(keep):
    d = keep.ns.Dungeon
    d.Enter(7, None, 100)
    d.BossKilled(501, 200)
    d.BossKilled(601, 300)
    assert d.Current() == "west" and d.Preview("east").done == 1
    d.BossPulled(501, 2000)
    assert d.Current() == "east" and d.View().done == 0 and d.Preview("west").done == 0


def test_walking_through_to_another_wing_and_back_keeps_a_finished_one(keep):
    d = keep.ns.Dungeon
    d.Enter(7, keep.where(map=71), 100)
    d.BossKilled(501, 200)
    d.BossKilled(502, 300)
    d.Enter(7, keep.where(map=72), 400)
    d.Enter(7, keep.where(map=71), 500)
    assert d.View().complete is True
    d.Leave(600)
    d.Enter(7, keep.where(map=71), 700)
    assert d.View().done == 0


# Which way to go (T:dungeons-4, 8, 13) -----------------------------------------------------------------

def test_the_way_is_told_from_the_boss_done_last(d, fc):
    d.Enter(DEADMINES)
    assert view(d).go is None and view(d).started is False, "nothing done: from the entrance"
    d.BossKilled(RHAHKZOR)
    fc.lua.execute("local ns = ...; ns.Data.dungeons.deadmines.stops[3].go = 'north, from a rare nobody met'", fc.ns)
    v = view(d)                    # from (0.3653, y) of Rhahk'Zor, not from Miner Johnson who was skipped
    a, b, yards = v.steps[1], v.steps[3], v.floors[1].yards
    east, south = (b.x - a.x) * yards[1], (b.y - a.y) * yards[2]
    assert east > 0 and south > 0 and abs(east - south) < 0.4 * max(east, south)
    assert v.started is True and v.go.startswith("south-east, about "), v.go


def test_the_way_follows_bosses_killed_out_of_order(d):
    d.Enter(DEADMINES)
    d.BossKilled(SMITE)            # on the second floor; the first boss is on the first
    assert view(d).step.name == "Rhahk'Zor"
    assert view(d).go == "on to floor 1", "that floor is called Deadmines too"


def test_floors_that_share_a_name_are_told_apart_by_number(d, fc):
    fc.lua.execute("""local ns = ...
        for _, floor in ipairs(ns.Data.dungeons.deadmines.floors) do floor.name = "Deadmines" end""", fc.ns)
    d.Enter(DEADMINES)
    for enc in (RHAHKZOR, SNEED, GILNID):
        d.BossKilled(enc)
    assert view(d).go == "on to floor 2"
    rec = d.Get("deadmines")
    assert [d.FloorName(rec, m)[0] for m in (291, 292)] == ["Floor 1", "Floor 2"]


def test_without_the_size_of_the_floor_no_way_is_made_up(d, fc):
    fc.lua.execute("local ns = ...; ns.Data.dungeons.deadmines.floors[1].yards = nil", fc.ns)
    d.Enter(DEADMINES)
    d.BossKilled(RHAHKZOR)
    assert view(d).go is None and view(d).started is True


# Other things ----------------------------------------------------------------------------------------------

def test_a_boss_whose_death_is_not_reported_is_ticked_with_the_last_one(d, fc):
    """Bossman Toof in Krol'dok Stronghold."""
    fc.lua.execute("local ns = ...; ns.Data.dungeons.deadmines.stops[5].encounters = {}", fc.ns)
    d.Enter(DEADMINES)
    for enc in (RHAHKZOR, SNEED, GILNID, 2744):
        d.BossKilled(enc)
    assert view(d).step.name == "Mr. Smite"
    d.BossKilled(VANCLEEF)
    assert view(d).complete is True and view(d).last == "Edwin VanCleef"


def test_a_boss_that_is_done_cannot_be_the_next_step(d):
    d.Enter(DEADMINES)
    d.BossKilled(RHAHKZOR)
    d.Choose(1)
    d.Back()
    assert view(d).step.name == "Rhahk'Zor" and view(d).done == 0
    d.BossKilled(RHAHKZOR)
    assert view(d).step.name == "Sneed's Shredder"


def test_a_tip_that_stands_at_several_places_is_listed_once_with_their_letters(d, fc):
    fc.lua.execute("""local ns = ...
        ns.Data.dungeons.deadmines.hints = {
            { floor = 291, x = 0.1, y = 0.1, text = "A shrine" }, { floor = 291, x = 0.2, y = 0.2, text = "He can stand here" },
            { floor = 292, x = 0.3, y = 0.3, text = "A cannon" }, { floor = 291, x = 0.4, y = 0.4, text = "He can stand here" } }
        """, fc.ns)
    d.Enter(DEADMINES)
    v = view(d)
    assert [(h.letters, h.text) for h in v.hints.values()] == [("a", "A shrine"), ("b, d", "He can stand here")]
    assert [(m.letter, m.floor) for m in v.marks.values()] == [("a", 291), ("b", 291), ("c", 292), ("d", 291)]
    assert [r.letters for r in d.Tips("deadmines")[0].values()] == ["a", "b, d", "c"], "the page lists every floor"


def test_one_boss_and_two_bosses(d):
    assert d.Bosses(1) == "1 boss" and d.Bosses(0) == "0 bosses" and d.Bosses(6) == "6 bosses"


def test_the_list_gives_the_levels_the_group_finder_suggests(d, fc):
    fc.lua.execute("local ns = ...; ns.Data.dungeons.deadmines.suggested = { 17, 26 }", fc.ns)
    row = list(d.List().values())[0]
    assert (row.low, row.high, row.suggested) == (17, 26, True)
