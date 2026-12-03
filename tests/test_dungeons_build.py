"""The dungeon data: built from Forever Dungeon Routes' open-licensed files in vendor/.

Owner's request (2026-11-29): dungeon help "so i know exactly what to do and where
to go each dungeon", with the map showing where they are."""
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
    assert "MIT License" in text and "Checkov23" in text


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
    import json
    text = json.dumps(built["deadmines"])
    assert "nameDE" not in text and "noteFR" not in text and "Todesminen" not in text


def test_a_new_forever_dungeon_has_steps_but_no_game_map(built):
    hall = built["hallofthanes"]
    assert hall["floors"][0]["picture"] is True, "its map is an artist's picture we may not copy"
    assert len(hall["stops"]) > 0


def test_raids_are_left_out_for_now(built):
    import re
    source = (VENDOR / "Dungeons.lua").read_text(encoding="utf-8")
    raids = re.findall(r'key = "([a-z0-9_]+)"[^\n]*raid = true', source)
    assert raids, "the source does list raids"
    assert not set(raids) & set(built)


def test_a_fixture_can_ask_for_one_dungeon():
    only = dungeons.assemble(VENDOR, only={"deadmines"})
    assert list(only) == ["deadmines"]


def test_byInstance_points_at_the_dungeon_key(built):
    index = dungeons.by_instance(built)
    assert index[36] == ["deadmines"]


# The game's minimap pictures of a floor ---------------------------------------------------------

def test_a_floor_carries_the_games_minimap_pictures_placed_on_its_map(built):
    """Forever Dungeon Routes' table (MIT) names the game's own minimap pictures by file number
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
