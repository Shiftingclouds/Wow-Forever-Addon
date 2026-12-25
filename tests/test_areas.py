"""The game's area number for each zone and dungeon.

Wowhead's zone pages are numbered by the game's own area table (the owner checked a zone and
three dungeons in a browser), so a zone or dungeon that has its area number gets a
direct address instead of a search by name."""
from pathlib import Path

import pytest

from fc_tools import areas

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "ForeverCompendium_Data"


def assignment(ui_map, area):
    return {"UiMapID": str(ui_map), "AreaID": str(area)}


def area(i, name, continent, parent=0):
    return {"ID": str(i), "AreaName_lang": name, "ContinentID": str(continent), "ParentAreaID": str(parent)}


# Zones -------------------------------------------------------------------------------------

def test_a_map_takes_the_one_area_the_game_assigns_it():
    rows = [assignment(1431, 10), assignment(1429, 12)]
    assert areas.zone_areas(rows) == {1431: 10, 1429: 12}


def test_a_map_with_no_area_of_its_own_gets_none():
    rows = [assignment(1415, 0), assignment(947, 0), assignment(947, 0)]
    assert areas.zone_areas(rows) == {}


def test_rows_without_an_area_do_not_hide_the_one_that_has_it():
    assert areas.zone_areas([assignment(1431, 0), assignment(1431, 10), assignment(1431, 10)]) == {1431: 10}


def test_a_map_spread_over_several_areas_gets_none():
    assert areas.zone_areas([assignment(5, 10), assignment(5, 12)]) == {}


# Dungeons ----------------------------------------------------------------------------------

def test_a_dungeon_takes_the_one_top_area_of_its_instance():
    rows = [area(717, "The Stockade", 34), area(5000, "Cell Block", 34, parent=717), area(10, "Duskwood", 0)]
    assert areas.dungeon_area(rows, 34, "Stormwind Stockade") == 717


def test_among_several_top_areas_the_one_with_the_dungeons_name_wins():
    rows = [area(206, "Westfall", 36), area(207, "The Great Sea", 36), area(1581, "The Deadmines", 36)]
    assert areas.dungeon_area(rows, 36, "Deadmines") == 1581


def test_a_dungeon_whose_name_fits_two_areas_gets_none():
    rows = [area(16544, "City of Dalaran", 2959), area(16560, "City of Dalaran", 2959),
            area(16562, "Hillsbrad Foothills", 2959)]
    assert areas.dungeon_area(rows, 2959, "City of Dalaran") is None


def test_the_instances_own_area_settles_two_areas_with_the_dungeons_name():
    rows = [area(16544, "City of Dalaran", 2959), area(16560, "City of Dalaran", 2959)]
    assert areas.dungeon_area(rows, 2959, "City of Dalaran", own=16544) == 16544
    assert areas.dungeon_area(rows, 2959, "City of Dalaran", own=5) is None


def test_the_instances_own_area_changes_nothing_else():
    """For Blackrock Depths it still says 1584, the Classic number; Forever's page is 17803."""
    rows = [area(17803, "Blackrock Depths", 230)]
    assert areas.dungeon_area(rows, 230, "Blackrock Depths", own=1584) == 17803


def test_a_dungeon_whose_name_fits_none_of_several_areas_gets_none():
    rows = [area(1, "North Wing", 7), area(2, "South Wing", 7)]
    assert areas.dungeon_area(rows, 7, "The Keep") is None


def test_an_instance_the_table_does_not_know_gets_none():
    assert areas.dungeon_area([area(10, "Duskwood", 0)], 999, "Nowhere") is None


# Into the pack -----------------------------------------------------------------------------

def test_the_numbers_are_written_onto_the_maps_and_dungeons_that_have_one():
    maps = {1431: {"name": "Duskwood"}, 1415: {"name": "Eastern Kingdoms"}}
    dungeons = {"stockade": {"name": "Stormwind Stockade", "instance": 34},
                "keep": {"name": "The Keep", "instance": 7}}
    areas.add(maps, dungeons, [assignment(1431, 10), assignment(1415, 0)], [area(717, "The Stockade", 34)])
    assert maps == {1431: {"name": "Duskwood", "area": 10}, 1415: {"name": "Eastern Kingdoms"}}
    assert dungeons["stockade"]["area"] == 717 and "area" not in dungeons["keep"]


@pytest.mark.skipif(not PACK.is_dir(), reason="ForeverCompendium_Data has not been built")
def test_real_pack_zones_and_dungeons_carry_their_area_numbers():
    from test_pack import _real_pack
    d, _ = _real_pack()
    assert d["maps"][1431].area == 10, "Duskwood, the one the owner checked on Wowhead"
    assert d["maps"][2521].area == 16593, "Zephras Isle, new in WoW: Forever"
    assert d["maps"][1415].area is None, "a continent is not a zone"
    assert d["dungeons"].deadmines.area == 1581
    assert d["dungeons"].alcazprison.area == 16620
    assert d["dungeons"].dalaran.area == 16544, "two areas share its name: the instance names this one"
    assert d["dungeons"].blackrockdepths.area == 17803
    assert d["dungeons"].stratholme.area == d["dungeons"].stratholme_undead.area == 2017
    zones = [m for m in d["maps"].values() if m.low]
    assert all(m.area for m in zones), "every zone with a level range has its number"
