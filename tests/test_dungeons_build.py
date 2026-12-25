"""The dungeon data: built from Forever Dungeon Routes' open-licensed files in vendor/.

Owner's request (2026-11-29): dungeon help "so i know exactly what to do and where
to go each dungeon", with the map showing where they are."""
import json
import re
from pathlib import Path

import pytest

from fc_tools import dungeons

ROOT = Path(__file__).resolve().parent.parent
VENDOR = ROOT / "vendor" / "forever-dungeon-routes"


@pytest.fixture(scope="module")
def built():
    return dungeons.assemble(VENDOR)


def test_the_vendored_files_keep_their_licence():
    text = (VENDOR / "LICENSE.txt").read_text(encoding="utf-8")
    assert "GNU GENERAL PUBLIC LICENSE" in text and "Version 3" in text, "release 1.7.3 is GPL-3.0-or-later"


def test_deadmines_has_its_floors_with_the_games_map_and_their_size_in_yards(built):
    dm = built["deadmines"]
    assert (dm["name"], dm["instance"], dm["levels"]) == ("Deadmines", 36, [18, 24])
    assert [f["map"] for f in dm["floors"]] == [291, 292]
    first = dm["floors"][0]
    assert first["name"] == "Deadmines"
    assert first["yards"] == [559, 373], "width and height of the floor map, from its world rectangle"
    assert "picture" not in first


def test_bosses_come_in_route_order_with_their_place_note_and_encounter(built):
    bosses = built["deadmines"]["stops"]
    assert [b["name"] for b in bosses] == ["Rhahk'Zor", "Miner Johnson", "Sneed's Shredder", "Gilnid", "Mr. Smite",
                                           "Captain Greenskin", "Cookie", "Edwin VanCleef"]
    sneed = bosses[2]
    assert (sneed["kind"], sneed["floor"], sneed["x"], sneed["y"]) == ("boss", 291, 0.5025, 0.8664)
    assert sneed["encounters"] == [2742]
    assert sneed["note"] == "Destroy the Shredder, then kill Sneed when he jumps out"
    assert bosses[1]["kind"] == "rare" and bosses[6]["kind"] == "optional"
    assert "note" not in bosses[0]


def test_each_stop_says_which_way_it_is_from_the_one_before(built):
    bosses = built["deadmines"]["stops"]
    assert "go" not in bosses[0], "the first stop: follow the route from the entrance"
    gilnid = bosses[3]            # from Sneed's Shredder (0.5025, 0.8664) to (0.6121, 0.5957), map 559 x 373 yards
    assert gilnid["go"] == "north-east, about 120 yards"
    smite = bosses[4]             # the first stop on the second floor
    assert smite["go"] == "on to Ironclad Cove"


def test_route_lines_are_kept_per_floor_and_kind(built):
    paths = built["deadmines"]["paths"]
    assert [(p["kind"], p["floor"]) for p in paths] == [("main", 291), ("main", 292), ("side", 291), ("side", 292)]
    assert len(paths[0]["pts"]) % 2 == 0 and len(paths[0]["pts"]) >= 20
    assert all(0 <= v <= 1 for v in paths[0]["pts"])
    assert paths[2]["title"] == "Miner Johnson"


def test_hints_and_rooms_and_the_entrance(built):
    dm = built["deadmines"]
    assert dm["hints"] == [{"floor": 292, "x": 0.1987, "y": 0.5317, "text": "Gunpowder: fire the cannon at the cove door"}]
    assert [r["name"] for r in dm["rooms"]] == ["Goblin Foundry", "Ironclad Cove", "Mast Room"]
    assert all(len(box) == 6 for r in dm["rooms"] for box in r["boxes"])
    assert dm["entrance"] == {"map": 1436, "x": 0.382, "y": 0.7748}


def test_only_english_is_kept(built):
    text = json.dumps(built["deadmines"])
    assert "nameDE" not in text and "noteFR" not in text and "Todesminen" not in text


def test_a_new_forever_dungeon_has_steps_but_no_game_map(built):
    hall = built["hallofthanes"]
    assert hall["floors"][0]["picture"] is True, "its map is an artist's picture we may not copy"
    assert len(hall["stops"]) > 0


def test_raids_are_left_out_for_now(built):
    source = (VENDOR / "Dungeons.lua").read_text(encoding="utf-8")
    raids = re.findall(r'key = "([a-z0-9_]+)"[^\n]*raid = true', source)
    assert raids, "the source does list raids"
    assert not set(raids) & set(built)
    assert not {"barrowdeeps", "hyjalsummit"} & set(built), "new raids of release 1.7.3"


def test_no_picture_of_the_source_is_named_in_the_data(built):
    """Its hand-drawn maps are an artist's own; the pack only names files of the game by number."""
    text = json.dumps(built)
    assert not re.search(r"Interface|AddOns|\.(blp|tga|png|jpg)", text, re.I)
    for key, d in built.items():
        for floor in d["floors"]:
            assert set(floor) <= {"map", "name", "yards", "picture", "minimap"}, key


def test_a_fixture_can_ask_for_one_dungeon():
    only = dungeons.assemble(VENDOR, only={"deadmines"})
    assert list(only) == ["deadmines"]


def test_byInstance_points_at_the_dungeon_key(built):
    index = dungeons.by_instance(built)
    assert index[36] == ["deadmines"]


# The game's minimap pictures of a floor ---------------------------------------------------------

def test_a_floor_carries_the_games_minimap_pictures_placed_on_its_map(built):
    """Forever Dungeon Routes' table names the game's own minimap pictures by file number
    and where each lies on the 1002 x 668 floor map; no picture file is copied. Places are kept
    as fractions of the map, so they scale with whatever size it is drawn at."""
    parts = built["ragefire"]["floors"][0]["minimap"]
    assert len(parts) == 13
    assert parts[0] == [213057, 0.5464, 0.3469, 0.1732, 0.2599, 0, 1, 1, 1, 0, 0, 1, 0, 0]
    assert all(len(p) == 14 and isinstance(p[0], int) for p in parts)


def test_the_new_dungeons_the_game_has_no_map_of_get_minimap_pictures_too(built):
    floor = built["ruinsoflordaeron"]["floors"][0]
    assert floor.get("picture") is True and len(floor["minimap"]) > 3
    for key in ("alcazprison", "blackmawhold", "drownedcity", "excavationsite", "hallofthanes", "kroldok",
                "shapersterrace"):
        assert built[key]["floors"][0].get("minimap"), key


def test_a_floor_the_table_does_not_have_carries_none(built):
    underbelly = built["dalaran"]["floors"][1]
    assert underbelly["map"] == 1029592 and "minimap" not in underbelly, "The Underbelly"


# Bosses: every dungeon has some -------------------------------------------------------------------

def names(record, *kinds):
    return [s["name"] for s in record["stops"] if not kinds or s["kind"] in kinds]


def test_every_dungeon_has_bosses(built):
    assert [key for key, d in built.items() if not d["stops"]] == []


def test_maraudon_and_dire_maul_north_have_the_route_that_visits_every_boss(built):
    """The source keeps a LIST of routes for them, and the build used to drop it."""
    maraudon = names(built["maraudon"], "boss")
    assert maraudon[:3] == ["Noxxion", "Razorlash", "Lord Vyletongue"], "both sides, not only the purple one"
    assert "Princess Theradras" in maraudon
    north = names(built["diremaul_north"], "boss")
    assert len(north) == 7 and north[-1] == "King Gordok" and "Guard Mol'dar" in north, "not the tribute run"


def test_stratholme_is_two_dungeons_one_for_each_gate(built):
    living, undead = built["stratholme"], built["stratholme_undead"]
    assert (living["name"], undead["name"]) == ("Stratholme: Living Side", "Stratholme: Undead Side")
    assert living["instance"] == undead["instance"] == 329
    assert dungeons.by_instance(built)[329] == ["stratholme", "stratholme_undead"]
    assert "Balnazzar" in names(living) and "Baron Rivendare" not in names(living)
    assert names(undead)[-1] == "Baron Rivendare"
    assert [f["map"] for f in living["floors"]] == [317] and [f["map"] for f in undead["floors"]] == [318]
    assert "go" not in undead["stops"][0], "no way from the last boss of the other side"
    rooms = [{r["name"] for r in side["rooms"]} for side in (living, undead)]
    assert "The Scarlet Bastion" in rooms[0] and "Slaughter Square" in rooms[1] and not rooms[0] & rooms[1]


def test_the_build_stops_when_a_dungeon_has_no_bosses(tmp_path):
    import shutil
    folder = tmp_path / "routes"
    shutil.copytree(VENDOR, folder)
    routes = folder / "DefaultRoutes.lua"
    text = routes.read_text(encoding="utf-8")
    routes.write_text(text + "\nlocal _, DR = ...\nDR.DefaultRoutes.deadmines = nil\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="deadmines"):
        dungeons.assemble(folder, only={"deadmines"})


# Corrected orders and hand-entered additions --------------------------------------------------------

def test_blackmaw_hold_starts_with_impaan_and_ends_with_varrox(built):
    bosses = names(built["blackmawhold"], "boss")
    assert bosses[0] == "Impaan the Imprisoner" and bosses[-1] == "Varrox Bleakhoof"
    behemoth = next(s for s in built["blackmawhold"]["stops"] if s["name"] == "Blackmaw Behemoth")
    assert "Clawbert first" in behemoth["note"]


def test_kroldok_counts_ashka_and_toof_as_bosses(built):
    assert {"Handler Ashka", "Bossman Toof"} <= set(names(built["kroldok"], "boss"))


def test_the_summoned_bosses_stand_with_the_boss_whose_room_they_use(built):
    """Encounters 3758 to 3761 of the game's own table, which the source does not list."""
    for key, name, encounter, host in (("blackrockdepths", "Theldren", 3758, "Ring of Law"),
                                       ("diremaul_east", "Isalien", 3759, "Alzzin the Wildshaper"),
                                       ("stratholme", "Jarien and Sothos", 3760, "Balnazzar"),
                                       ("lowerblackrock", "Mor Grayhoof", 3761, "War Master Voone")):
        stops = built[key]["stops"]
        at = names(built[key]).index(name)
        stop, before = stops[at], stops[at - 1]
        assert (stop["kind"], stop["encounters"]) == ("optional", [encounter]), name
        assert before["name"] == host and (stop["x"], stop["y"]) == (before["x"], before["y"]), name
        assert stop["note"].startswith("Optional: "), name
    assert "Ring of Law event" in next(s for s in built["blackrockdepths"]["stops"] if s["name"] == "Theldren")["note"]
    hints = [h["text"] for h in built["lowerblackrock"]["hints"]]
    assert not any("Mor Grayhoof" in h for h in hints), "he is a stop now, not a remark"


def test_the_rares_the_source_lacks_are_listed_without_an_invented_place(built):
    assert "Umbra" in names(built["drownedcity"], "rare")
    for key, rares in (("blackmawhold", ["Tunnelweb Matriarch", "Mopes", "Sabella No-Eyes"]), ("kroldok", ["Kroog"])):
        last = built[key]["stops"][-len(rares):]
        assert [s["name"] for s in last] == rares, "they come last, so the numbers on the map stay in order"
        for stop in last:
            assert stop["kind"] == "rare" and stop["encounters"] == []
            assert not {"floor", "x", "y", "go"} & set(stop), "nobody has recorded a place"


def test_roogug_keeps_his_place_and_says_where_else_to_look(built):
    """Only one source says he moved in Forever; three guides still put him first."""
    first = built["razorfenkraul"]["stops"][0]
    assert (first["name"], first["x"], first["y"]) == ("Roogug", 0.6637, 0.4417)
    assert "may have moved" in first["note"] and "past Overlord Ramtusk" in first["note"]
    assert not any("now stands" in h["text"] for h in built["razorfenkraul"]["hints"])
    line = next(p for p in built["razorfenkraul"]["paths"] if p.get("title") == "Roogug")
    assert abs(line["pts"][-2] - first["x"]) < 0.02 and abs(line["pts"][-1] - first["y"]) < 0.02


# Entrances -----------------------------------------------------------------------------------------------

def test_every_dungeon_says_where_its_entrance_is(built):
    assert [key for key, d in built.items() if not d.get("entrance", {}).get("map")] == []
    ruins, dalaran = built["ruinsoflordaeron"]["entrance"], built["dalaran"]["entrance"]
    assert (ruins["map"], ruins["x"], ruins["y"]) == (1458, 0.725, 0.114)
    assert (dalaran["map"], dalaran["x"], dalaran["y"]) == (1416, 0.085, 0.593)
    assert "Dalaran Sewer Key" in dalaran["note"]
    assert "High Seat" in built["hallofthanes"]["entrance"]["note"]


def test_the_two_gates_of_stratholme_are_two_places(built):
    main, service = built["stratholme"]["entrance"], built["stratholme_undead"]["entrance"]
    assert main["map"] == service["map"] == 1423
    assert (main["x"], main["y"]) != (service["x"], service["y"])
    assert "main gate" in main["note"] and "service gate" in service["note"]


def test_only_places_on_a_zone_map_are_read_as_entrances(tmp_path):
    """OpenMap's older entries are yards of the whole continent, not parts of a map."""
    table = tmp_path / "Places.lua"
    table.write_text("""local _, ns = ...
ns.MapPlaces = { instances = {
  { 0, -9000, 400, { { 34, "The Stockade", false, 24, 32 } } },
  { nil, 0.5, 0.25, { { 2999, "Ruins of Lordaeron", false, 15, 22 } }, map = 1458 },
} }""", encoding="utf-8")
    assert dungeons.read_entrances(table) == {2999: {"map": 1458, "x": 0.5, "y": 0.25}}


# Levels ------------------------------------------------------------------------------------------------

def activity(i, instance, low, high, category=2):
    return {"ID": str(i), "GroupFinderCategoryID": str(category), "MapID": str(instance),
            "MinLevel": str(low), "MaxLevelSuggestion": str(high)}


def test_the_suggested_levels_are_the_group_finders():
    rows = [activity(1, 36, 17, 26), activity(2, 36, 60, 60, category=114),
            activity(805, 189, 30, 38), activity(829, 189, 33, 41)]
    assert dungeons.suggested_levels(rows, "deadmines", 36) == [17, 26], "category 114 has raid versions"
    assert dungeons.suggested_levels(rows, "sm_graveyard", 189) == [30, 38], "each wing has its own row"
    assert dungeons.suggested_levels(rows, "sm_library", 189) == [33, 41]
    assert dungeons.suggested_levels(rows, "nowhere", 999) is None
    assert dungeons.suggested_levels([activity(1, 7, 0, 0)], "keep", 7) is None
    assert dungeons.suggested_levels([activity(1, 7, 10, 20), activity(2, 7, 30, 40)], "keep", 7) is None


# Words ---------------------------------------------------------------------------------------------------

def every_text(record):
    return ([s["note"] for s in record["stops"] if s.get("note")] + [h["text"] for h in record["hints"]]
            + [record["entrance"].get("note") or ""])


def test_no_text_speaks_of_a_control_this_addon_does_not_have(built):
    missing = re.compile(r"dashed|level tabs|map switches|other two are marked|not in the game's boss list|Portal D|or by hand")
    found = [(key, text) for key, d in built.items() for text in every_text(d) if missing.search(text)]
    assert found == []


def test_the_build_stops_when_a_reworded_text_is_gone_from_the_source(tmp_path):
    own = json.loads(dungeons.CONTENT.read_text(encoding="utf-8"))
    own["texts"]["A line the source does not have"] = "Something else"
    changed = tmp_path / "dungeons.json"
    changed.write_text(json.dumps(own), encoding="utf-8")
    with pytest.raises(RuntimeError, match="A line the source does not have"):
        dungeons.assemble(VENDOR, content=changed)


def test_a_floor_is_never_called_by_the_name_of_the_whole_dungeon(built):
    ways = {key: [s.get("go") for s in built[key]["stops"]] for key in ("blackmawhold", "dalaran", "alcazprison")}
    assert ways["blackmawhold"][1] == "on to floor 2", "numbered as on the dungeon's page"
    assert "on to floor 2" in ways["alcazprison"]
    for key, d in built.items():
        assert not any(s.get("go") == f"on to {d['name']}" for s in d["stops"]), key
