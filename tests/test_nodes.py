"""Herbs, veins and other gathering nodes: where each grows and what it gives."""
import json
from pathlib import Path

import pytest

from fc_tools import build, farms
from fc_tools.nodes import Nodes
from fc_tools.sources import Places, build_sources

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "ForeverCompendium_Data"
LOW, HIGH, FAR = 10, 11, 12      # a zone of level 1-10, one of 50-60 beside it, one elsewhere
ORE, STONE, GEM, DUST, HERB = 1, 2, 3, 4, 5
VEIN, RICH, OOZE, BUSH = 100, 101, 102, 103


def ring(count, x=0, y=0):
    """`count` spawn points 25 yards apart, starting at x, y."""
    return [v for i in range(count) for v in (x + 25 * (i % 10), y + 25 * (i // 10))]


@pytest.fixture
def db():
    return {
        "item": {ORE: ["Iron Ore"], STONE: ["Heavy Stone"], GEM: ["Jade"], DUST: ["Bauxite"], HERB: ["Firebloom"]},
        "obj": {VEIN: ["Iron Deposit"], RICH: ["Iron Deposit"], OOZE: ["Ooze Covered Iron Deposit"],
                BUSH: ["Firebloom"]},
        "npc": {}, "umap": {LOW: ["Low", 0, 3, 0], HIGH: ["High", 0, 3, 0], FAR: ["Far", 0, 3, 0]},
        "gnode": {VEIN: {"k": "m", "i": [ORE, STONE, GEM, DUST], "sk": 125}, RICH: {"k": "m", "i": [ORE, STONE]},
                  OOZE: {"k": "m", "i": [ORE, DUST], "sk": 125}, BUSH: {"k": "h", "i": [DUST, HERB], "sk": 205}},
        "odrop": {ORE: [VEIN, 10000, RICH, 0, OOZE, 10000], STONE: [VEIN, 4000, RICH, 0], GEM: [VEIN, 100],
                  DUST: [VEIN, 300, OOZE, 10000, BUSH, 0], HERB: [BUSH, 10000]},
        "drop": {GEM: [900, 100, 901, 100, 902, 100]}, "skin": {},
        "seen": {f"o{VEIN}": {ORE: [200, 200], STONE: [80, 200], DUST: [6, 200]},
                 f"o{OOZE}": {ORE: [1, 1], DUST: [1, 1]}, f"o{BUSH}": {HERB: [30, 30]}},
        "spw": {f"o{VEIN}": [[0, *ring(12, 100, 100)]], f"o{OOZE}": [[0, *ring(6, 100, 500)]],
                f"o{BUSH}": [[1, *ring(20, 100, 100)]]},
        "spm": {f"o{RICH}": {HIGH: [500, 500]}},
        "spf": {"Zones": {LOW: dict(map=0, minX=0, maxX=1000, minY=0, maxY=1000, low=1, high=10),
                          HIGH: dict(map=0, minX=900, maxX=2100, minY=0, maxY=1000, low=50, high=60),
                          FAR: dict(map=1, minX=0, maxX=1000, minY=0, maxY=1000, low=40, high=50)}},
    }


NODES = {"Iron Deposit": 125, "Ooze Covered Iron Deposit": 125, "Firebloom": 205}


def sources(db, *items, nodes=NODES):
    return build_sources(db, set(items), node_names=nodes)


# Which zones a node grows in (the Herbalism and Mining pages) ----------------------------------

def test_a_herb_names_only_the_zones_it_grows_in_itself(db):
    """Bauxite comes from Firebloom and from iron: that does not put Firebloom where the iron is."""
    rows, _ = build._gather({"182": [{"name": "Firebloom", "skill": 205}],
                             "186": [{"name": "Iron Deposit", "skill": 125}]}, db, Nodes(db, Places(db), NODES))
    assert rows[182] == [{"name": "Firebloom", "skill": 205, "zones": [FAR]}]
    assert rows[186][0]["zones"] == [LOW, HIGH], "most spots first, over every object of that name"


def test_a_node_with_no_recorded_place_names_no_zone(db):
    db["obj"][200] = ["Hakkari Thorium Vein"]
    rows, _ = build._gather({"186": [{"name": "Hakkari Thorium Vein", "skill": 275}]}, db,
                            Nodes(db, Places(db), {"Hakkari Thorium Vein": 275}))
    assert rows == {186: [{"name": "Hakkari Thorium Vein", "skill": 275}]}


def test_a_lone_spot_of_a_high_herb_in_a_starter_zone_is_moved_over_the_border(db):
    db["spw"][f"o{BUSH}"] = [[0, *ring(12, 1200, 100), 960, 500]]
    db["zbord"] = {1: dict(c=0, ui=LOW, n=9, w=[[0, 0, 1000, 0, 1000, 1000, 0, 1000]]),
                   2: dict(c=0, ui=HIGH, n=9, w=[[1000, 0, 2100, 0, 2100, 1000, 1000, 1000]])}
    spots = Nodes(db, Places(db), NODES).spots("Firebloom")
    assert set(spots) == {HIGH} and len(spots[HIGH]) == 13 and (.5, .95) in spots[HIGH]
    # three spots are no slip of the border, and a low herb may grow in a low zone
    db["spw"][f"o{BUSH}"] = [[0, *ring(12, 1200, 100), 960, 500, 960, 600, 960, 700]]
    assert len(Nodes(db, Places(db), NODES).spots("Firebloom")[LOW]) == 3
    db["spw"][f"o{BUSH}"] = [[0, *ring(12, 1200, 100), 960, 500]]
    assert LOW in Nodes(db, Places(db), {"Firebloom": 15}).spots("Firebloom")


# What a zone page lists under "Gathering here" --------------------------------------------------

def test_a_zone_lists_the_ore_before_the_stones_and_leaves_out_gems(db):
    db["spm"][f"o{RICH}"][HIGH] = [100 * i + 50 for i in range(8) for _ in (0, 1)]
    out = sources(db, ORE, STONE, GEM, DUST, HERB)["mapGather"]
    assert out[LOW] == [ORE, 18, STONE, 12], "a 1% gem and a dust seen in 6 of 200 loots are not what grows here"
    assert out[FAR] == [HERB, 20]
    assert out[HIGH] == [ORE, 8, STONE, 8]


def test_a_zone_leaves_out_what_was_found_in_fewer_than_five_places(db):
    db["spw"][f"o{BUSH}"] = [[1, *ring(4, 100, 100)]]
    assert FAR not in sources(db, HERB)["mapGather"]


def test_a_zone_lists_an_ore_however_many_richer_zones_there_are(db):
    zones = db["spf"]["Zones"]
    for i in range(8):
        zones[50 + i] = dict(map=1, minX=0, maxX=1000, minY=2000 * i + 2000, maxY=2000 * i + 3000, low=50, high=60)
        db["spw"][f"o{BUSH}"].append([1, *ring(30, 100, 2000 * i + 2100)])
    out = sources(db, HERB)
    assert out["mapGather"][FAR] == [HERB, 20]
    assert len(out["sources"][HERB]["zones"]) == 5, "the item's own short list stays short"


# Where an item comes from (its own page) --------------------------------------------------------

def test_a_single_lucky_loot_is_not_the_first_source(db):
    src = sources(db, DUST)["sources"][DUST]
    assert src["nodes"][0] == {"obj": VEIN, "pct": 3, "n": 6, "of": 200}
    assert src["nodes"][1] == {"obj": OOZE, "pct": 100, "n": 1, "of": 1}
    assert src["zones"] == [{"map": LOW, "n": 12}], "the zones of the node that is named"


def test_nodes_of_one_name_are_one_source(db):
    src = sources(db, ORE)["sources"][ORE]
    assert [n["obj"] for n in src["nodes"]] == [VEIN, OOZE]
    assert src["zones"] == [{"map": LOW, "n": 12}, {"map": HIGH, "n": 1}]


def test_an_old_chance_that_many_loots_never_showed_is_left_out(db):
    """Quest things: half of all veins by the old tables, none in 200 loots."""
    db["odrop"][GEM] = [VEIN, 5000]
    assert "nodes" not in sources(db, GEM)["sources"].get(GEM, {})
    db["odrop"][GEM] = [VEIN, 100]          # one in a hundred may well not have come yet
    assert sources(db, GEM)["sources"][GEM]["nodes"] == [{"obj": VEIN, "pct": 1}]


def test_an_ores_own_vein_with_the_most_places_is_named_first(db):
    """Mithril: 1155 veins gave ore in 258 of 262 loots; 23 ooze covered ones, never looted, are
    taken to give it always. That is no reason to name them, or their zones, before the others."""
    db["seen"] = {f"o{VEIN}": {ORE: [258, 262], STONE: [80, 262]}}
    db["spw"][f"o{OOZE}"] = [[1, *ring(6, 100, 500)]]
    src = sources(db, ORE)["sources"][ORE]
    assert [n["obj"] for n in src["nodes"]] == [VEIN, OOZE]
    assert src["zones"] == [{"map": LOW, "n": 12}, {"map": HIGH, "n": 1}]


def test_an_ores_own_vein_comes_before_another_that_holds_some(db):
    db["obj"][104] = ["Rich Slag Heap"]
    db["odrop"][ORE] += [104, 10000]
    db["spw"]["o104"] = [[1, *ring(30, 100, 100)]]
    db["seen"]["o104"] = {ORE: [40, 40]}
    src = sources(db, ORE, nodes={**NODES, "Rich Slag Heap": 100})["sources"][ORE]
    assert [n["obj"] for n in src["nodes"]] == [VEIN, OOZE, 104]


# Farm rows --------------------------------------------------------------------------------------

def farm(db, *items):
    out = build_sources(db, set(db["item"]), node_names=NODES)
    return farms.build(db, out, set(items), NODES)


def by_zone(rows):
    return {r["map"]: r for r in rows}


def test_a_farm_row_says_how_often_the_material_came(db):
    rows = farm(db, ORE, STONE, DUST, GEM)
    assert GEM not in rows
    stone = by_zone(rows[STONE])[LOW]
    assert (stone["node"], stone["pct"], stone["got"], stone["sample"], stone["skill"]) == ("Iron Deposit", 40, 80, 200, 125)
    # the herb or ore a node is named after needs no proof, however few loots there are
    ore = by_zone(rows[ORE])
    assert (ore[LOW]["pct"], ore[LOW]["sample"]) == (100, 200)


def test_a_scarce_material_is_farmed_at_the_node_that_has_really_given_it(db):
    rows = farm(db, DUST)[DUST]
    assert [(r["node"], r["pct"], r["got"], r["sample"]) for r in rows if r["map"] == LOW] == \
        [("Iron Deposit", 3, 6, 200)]
    assert not [r for r in rows if r["node"] == "Firebloom"], "never in 30 loots of the bush"


def test_a_farm_row_names_the_herb_that_was_really_looted(db):
    """Elwynn has as many Wilted Peacebloom as Peacebloom, and one loot of it on record."""
    db["obj"][110] = ["Wilted Firebloom"]
    db["gnode"][110] = {"k": "h", "i": [HERB]}
    db["odrop"][HERB] += [110, 10000]
    db["seen"]["o110"] = {HERB: [1, 1]}
    db["spw"]["o110"] = [[1, *ring(30, 100, 500)]]
    row, = farm(db, HERB)[HERB]
    assert (row["node"], row["n"], row["sample"]) == ("Firebloom", 20, 30)


def test_the_placeholder_school_of_fish_is_no_source_of_herbs(db):
    db["obj"].update({180184: ["School of Fish"], 180185: ["Floating Wreckage"]})
    db["gnode"].update({180184: {"k": "f", "i": [HERB]}, 180185: {"k": "f", "i": [HERB]}})
    db["odrop"][HERB] += [180184, 10000, 180185, 3000]
    db["spw"].update({"o180184": [[1, 300, 900]], "o180185": [[1, 900, 900]]})
    rows = farm(db, HERB)[HERB]
    assert {r["node"] for r in rows} == {"Firebloom", "Floating Wreckage"}


def test_the_content_file_names_the_six_nodes_of_forever():
    listed = json.loads((ROOT / "content" / "gathering.json").read_text(encoding="utf-8"))
    skill = {n["name"]: (int(line), n["skill"], n.get("grey")) for line in ("182", "186") for n in listed[line]}
    assert skill["Heavy Thorium Vein"] == (186, 300, None)
    assert skill["Demonsage"] == skill["Marefoil"] == (182, 300, None)
    assert skill["Poor Copper Vein"] == (186, 1, 20)
    assert skill["Stunted Silverleaf"] == skill["Wilted Peacebloom"] == (182, 1, 20)


# The real pack ----------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def pack():
    if not (PACK / "ForeverCompendium_Data.toc").exists():
        pytest.skip("ForeverCompendium_Data is absent")
    from conftest import FC
    fc = FC()
    for line in (PACK / "ForeverCompendium_Data.toc").read_text(encoding="utf-8").splitlines():
        if line.strip().endswith(".lua"):
            fc._run(PACK / line.strip(), ("ForeverCompendium_Data", fc.lua.table()))
    return fc.lua.globals().FCData


def zones_of(pack, line, node):
    row = next(n for n in pack.gather[line].values() if n.name == node)
    return [pack.maps[m].name for m in row.zones.values()] if row.zones else []


def gathered(pack, ui_map):
    flat = list(pack.mapGather[ui_map].values())
    return {pack["items"][i].name: n for i, n in zip(flat[::2], flat[1::2])}, \
        [pack["items"][i].name for i in flat[::2]]


def test_real_nodes_name_the_zones_they_grow_in(pack):
    assert zones_of(pack, 182, "Firebloom") == ["Tanaris", "Searing Gorge", "Badlands", "Blasted Lands"]
    assert zones_of(pack, 182, "Gromsblood") == ["Felwood", "Blasted Lands", "Desolace", "Ashenvale"]
    assert zones_of(pack, 182, "Wintersbite") == ["Alterac Mountains"]
    assert zones_of(pack, 186, "Incendicite Mineral Vein") == ["Wetlands"]
    for node in ("Ooze Covered Iron Deposit", "Hakkari Thorium Vein", "Small Obsidian Chunk", "Large Obsidian Chunk"):
        assert zones_of(pack, 186, node) == []
    for line, node in ((186, "Heavy Thorium Vein"), (182, "Demonsage"), (182, "Marefoil")):
        assert zones_of(pack, line, node) == ["Mount Hyjal"]


def test_real_zone_pages_list_what_grows_there(pack):
    duskwood, order = gathered(pack, 1431)
    for ore in ("Silver Ore", "Tin Ore", "Gold Ore", "Iron Ore", "Copper Ore", "Bruiseweed"):
        assert duskwood[ore] > 90, ore
    assert order.index("Bruiseweed") < order.index("Coarse Stone")
    elwynn, _ = gathered(pack, 1429)
    assert elwynn["Copper Ore"] > 100 and elwynn["Silverleaf"] > 70 and elwynn["Peacebloom"] > 40
    hyjal, _ = gathered(pack, 2482)
    assert hyjal["Heavy Thorium Ore"] == 134 and hyjal["Demonsage"] > 60 and hyjal["Black Lotus"] >= 6
    assert "Iron Ore" in gathered(pack, 2548)[0] and "Peacebloom" in gathered(pack, 2521)[0]
    assert "Grave Moss" in gathered(pack, 2652)[0]
    for ui_map, flat in pack.mapGather.items():
        assert min(list(flat.values())[1::2]) >= 5, ui_map


def test_real_materials_of_the_new_nodes_have_a_source_and_a_farm(pack):
    for item in (248815, 248821, 248823):
        src = pack.sources[item]
        assert pack.maps[src.zones[1].map].name == "Mount Hyjal", item
    for item in (248821, 248823, 248822, 248824, 248825):
        assert any(r.map == 2482 for r in pack.farms[item].values()), item
    counts = {m: sum(r.map == m for rows in pack.farms.values() for r in rows.values()) for m in (2482, 2521, 2652)}
    assert counts[2482] >= 44 and counts[2521] >= 24 and counts[2652] >= 11, counts


def test_real_bauxite_comes_from_mithril_first(pack):
    src = pack.sources[249425]
    assert pack.objs[src.nodes[1].obj].name == "Mithril Deposit"
    assert pack.maps[src.zones[1].map].name in ("The Hinterlands", "Badlands")
    rows = list(pack.farms[249425].values())
    assert any(r.node == "Mithril Deposit" for r in rows)
    lucky = [r for r in rows if r.node == "Ooze Covered Gold Vein"]
    assert all(r.sample < 10 for r in lucky)
    for item in (249391, 249426, 249399, 249424, 249274):        # the other scarce materials
        assert pack.farms[item], item


def test_real_mithril_comes_from_mithril_deposits(pack):
    src = pack.sources[3858]
    assert pack.objs[src.nodes[1].obj].name == "Mithril Deposit"
    assert [pack.maps[z.map].name for z in src.zones.values()][:3] == ["The Hinterlands", "Badlands", "Alterac Mountains"]


def test_real_peacebloom_is_not_fished(pack):
    assert not [r for r in pack.farms[2447].values() if r.kind == "fish"]
    assert [r for r in pack.farms[3820].values() if r.kind == "fish"], "Stranglekelp does come from pools"


def test_every_place_goes_on_the_map_in_the_game_as_six_digits():
    from types import SimpleNamespace

    from fc_tools.nodes import world_map
    nodes = SimpleNamespace(
        skill={"Copper Vein": 1, "Peacebloom": 1, "Shoal": 1}, objects={"Copper Vein": [1], "Peacebloom": [2], "Shoal": [3]},
        db={"gnode": {1: {"k": "m"}, 2: {"k": "h"}, 3: {"k": "f"}}}, places=SimpleNamespace(zones={10: {}}),
        main=lambda name: {"Copper Vein": 2770}.get(name),
        spots=lambda name: {10: {(.5, .25), (.041, .9), (0, .5)}, 99: {(.5, .5)}})
    got = world_map(nodes)
    assert got["nodeKinds"] == {"Copper Vein": {"kind": "ore", "skill": 1, "item": 2770}, "Peacebloom": {"kind": "herb", "skill": 1}}
    assert got["nodes"] == {10: {"Copper Vein": "041900500250", "Peacebloom": "041900500250"}}, "no fish, no unknown map, nothing off its edge"
