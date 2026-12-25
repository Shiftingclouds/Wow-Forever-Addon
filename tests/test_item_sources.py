"""Where items come from and what they cost, judged from ForeverDB's raw rows (small made-up data)."""
import json

import pytest

from conftest import ROOT
from fc_tools import farms
from fc_tools.build import favor_prices, load_facts
from fc_tools.sources import build_sources

LHARA, GRAPHED, SMITH, TRADER, FARMER, HOLIDAY = 10, 11, 12, 13, 14, 15
LEATHER, RECIPE, ORB, ARROW, CLOTH, RING, FISH, BOOK, DUST, BLADE = range(100, 110)


@pytest.fixture
def db():
    return {
        "item": {LEATHER: ["Medium Leather", 1, 0, 1, 7, 6, 0], RECIPE: ["Recipe: Owl Potion", 1, 0, 1, 9, 6, 0],
                 ORB: ["Blue Orb", 1, 0, 1, 7, 7, 0], ARROW: ["Rough Arrow", 1, 0, 1, 6, 2, 24],
                 CLOTH: ["Silk Cloth", 1, 0, 1, 7, 5, 0], RING: ["Marsh Ring", 2, 0, 1, 4, 0, 11],
                 FISH: ["Oily Blackmouth", 1, 0, 1, 7, 11, 0], BOOK: ["Plain Book", 1, 0, 1, 15, 0, 0],
                 DUST: ["Dream Dust", 1, 0, 1, 7, 12, 0], BLADE: ["Moonsilver Blade", 1, 0, 1, 2, 7, 13]},
        "npc": {LHARA: ["Lhara", "Darkmoon Faire Exotic Goods", 35, 35, 0],
                GRAPHED: ["Mister Graphed", "Agent of the Black Market", 40, 40, 0],
                SMITH: ["Gor'mak", "Blacksmith", 30, 30, 0], TRADER: ["Trader", "Trade Goods", 30, 30, 0],
                FARMER: ["Trade Supplier", "Trade Goods", 30, 30, 0],
                HOLIDAY: ["Wulmort Jinglepocket", "Smokywood Pastures", 30, 30, 0],
                20: ["Stitches", None, 35, 35, 1], 21: ["Southsea Freebooter", None, 44, 45, 0],
                22: ["Old Weaver", None, 40, 40, 0], 23: ["Baron Charr", None, 58, 58, 1],
                24: [None, None, 60, 60, 3]},
        "obj": {50: ["Golden Sansam"], 51: ["Oily Blackmouth School"], 52: ["Battered Chest"],
                53: ["TWO-SOLUTION TEST"], 54: ["Never Seen Chest"]},
        "vend": {}, "vp": {}, "vendx": {}, "drop": {}, "skin": {}, "odrop": {}, "world": {}, "nfac": {},
        "spm": {"o50": {1429: [500, 500]}, "o52": {1429: [400, 500]}}, "spw": {},
        "spf": {"Zones": {}, "ProfessionTrainers": {}}, "umap": {1429: ["Elwynn Forest", None, 3, 0]},
    }


def item(db, wanted, **options):
    return build_sources(db, {wanted}, **options)["sources"].get(wanted, {})


# ------------------------------------------------------------------- what is not bought with gold

def test_a_recipe_sold_for_merchants_favor_has_no_gold_price(db):
    db["vp"] = {SMITH: {RECIPE: [0, 1]}}
    src = item(db, RECIPE, buy_prices={RECIPE: (7000, 1)}, favor={RECIPE: 180})
    assert "vendorPrice" not in src and "vendors" not in src
    assert (src["currency"], src["favor"]) == ("Merchant's Favor", 180)
    assert src["special"] == [{"npc": SMITH, "why": "for 180 Merchant's Favor"}]


def test_a_favor_recipe_without_any_recorded_price_is_not_sold_for_gold_either(db):
    db["vend"] = {RECIPE: [SMITH]}
    src = item(db, RECIPE, buy_prices={RECIPE: (7000, 1)}, favor={RECIPE: 60})
    assert src["favor"] == 60 and "vendorPrice" not in src and "vendors" not in src


def test_a_price_of_nothing_at_every_seller_means_another_currency(db):
    db["vp"] = {TRADER: {ORB: [0, 1]}}
    src = item(db, ORB, buy_prices={ORB: (7000, 1)})
    assert src["currency"] == "a special currency" and "vendorPrice" not in src
    assert src["special"] == [{"npc": TRADER, "why": "for a special currency"}]


def test_a_known_currency_is_named(db):
    db["vp"] = {TRADER: {ORB: [0, 1]}}
    facts = {"currencies": {"Tarnished Undermine Reals": [TRADER]}}
    src = item(db, ORB, buy_prices={ORB: (7000, 1)}, facts=facts)
    assert src["currency"] == "Tarnished Undermine Reals"
    assert src["special"][0]["why"] == "for Tarnished Undermine Reals"


def test_a_single_seller_with_no_price_anywhere_is_simply_not_recorded(db):
    db["vp"] = {TRADER: {ORB: [0, 1]}}
    src = item(db, ORB)
    assert src == {"vendors": [{"npc": TRADER}]}, "neither a currency nor a price of 0 is claimed"


def test_favor_prices_follow_the_items_that_teach_the_recipes():
    class Taught:
        favor, recipe_items = 45, [RECIPE]

    class Plain:                      # sold for gold
        favor, recipe_items = None, [ORB]
    assert favor_prices({1: Taught(), 2: Plain()}) == {RECIPE: 45}


# ------------------------------------------------------------------------ prices of the sellers

def test_the_black_market_price_is_the_recorded_one(db):
    db["vp"] = {GRAPHED: {ORB: [500000, 1]}}
    src = item(db, ORB, buy_prices={ORB: (4000, 1)})
    assert "vendorPrice" not in src and "vendors" not in src
    assert src["special"] == [{"npc": GRAPHED, "why": "black market", "occasional": True, "price": 500000}]


def test_a_clearly_dearer_seller_keeps_his_own_price(db):
    db["vp"] = {TRADER: {ORB: [9000, 1]}}
    assert item(db, ORB, buy_prices={ORB: (4000, 1)})["vendorPrice"] == 9000
    db["vp"][FARMER] = {ORB: [4000, 1]}
    assert item(db, ORB, buy_prices={ORB: (4000, 1)})["vendorPrice"] == 4000, "the cheaper seller"


def test_a_reputation_discount_is_not_everyones_price(db):
    db["vp"] = {TRADER: {ORB: [450, 1]}}
    assert item(db, ORB, buy_prices={ORB: (500, 1)})["vendorPrice"] == 500


def test_arrows_keep_the_price_of_their_stack(db):
    db["vp"] = {TRADER: {ARROW: [10, 200]}}
    src = item(db, ARROW, buy_prices={ARROW: (10, 200)})
    assert (src["vendorPrice"], src["stack"], src["stackPrice"]) == (0.05, 200, 10)


# ------------------------------------------------------------------ sellers who are not always there

def test_the_darkmoon_faire_is_not_an_everyday_seller(db):
    db["vend"] = {LEATHER: [LHARA]}
    db["skin"] = {LEATHER: [21, 5000]}
    src = item(db, LEATHER, buy_prices={LEATHER: (200, 1)})
    assert "vendors" not in src and "vendorPrice" not in src
    assert src["special"] == [{"npc": LHARA, "why": "Darkmoon Faire only", "occasional": True, "price": 200}]


def test_an_everyday_seller_stays_beside_the_faire(db):
    db["vend"] = {LEATHER: [LHARA, TRADER]}
    src = item(db, LEATHER, buy_prices={LEATHER: (200, 1)})
    assert src["vendors"] == [{"npc": TRADER}] and src["vendorPrice"] == 200
    assert [s["npc"] for s in src["special"]] == [LHARA]


def test_holiday_sellers_are_named_with_their_holiday(db):
    db["vend"] = {ORB: [HOLIDAY]}
    db["nevent"], db["gevent"] = {HOLIDAY: [2]}, {2: "Feast of Winter Veil"}
    out = build_sources(db, {ORB})
    assert out["sources"][ORB]["special"][0]["why"] == "Feast of Winter Veil only"
    assert out["npcs"][HOLIDAY]["event"] == "the Feast of Winter Veil"


def test_a_night_creature_is_not_an_event(db):
    db["vend"] = {ORB: [TRADER]}
    db["nevent"], db["gevent"] = {TRADER: [27]}, {27: "Night"}
    out = build_sources(db, {ORB})
    assert out["sources"][ORB]["vendors"] == [{"npc": TRADER}] and "event" not in out["npcs"][TRADER]


def test_placeholder_sellers_are_not_offered(db):
    db["npc"][7747] = ["World Mount Vendor", None, 5, 5, 0]
    db["vend"] = {ORB: [7747]}
    out = build_sources(db, {ORB})
    assert ORB not in out["sources"] and 7747 not in out["npcSells"]


def test_bosses_the_game_lists_as_sellers_sell_nothing(db):
    """The Beast and Ras Frostwhisper stand in ForeverDB's list of sellers with one item each."""
    db["npc"].update({10430: ["The Beast", None, 62, 62, 3], 14322: ["Stomper Kreeg", "The Drunk", 57, 57, 1]})
    db["vend"] = {ORB: [10430], BOOK: [14322]}
    out = build_sources(db, {ORB, BOOK}, facts={"notes": {ORB: "Skinned from The Beast."}})
    assert out["sources"][ORB] == {"note": "Skinned from The Beast."} and 10430 not in out["npcSells"]
    assert out["sources"][BOOK] == {"vendors": [{"npc": 14322}]}, "this boss really sells drinks"


def test_a_shopkeeper_inside_one_sides_city_serves_that_side(db):
    db["vend"] = {ORB: [TRADER, FARMER]}
    db["nfac"] = {TRADER: "AH", FARMER: "AH"}
    db["spm"].update({f"c{TRADER}": {1455: [330, 670]}, f"c{FARMER}": {1429: [330, 670]}})
    npcs = build_sources(db, {ORB})["npcs"]
    assert npcs[TRADER]["side"] == "A" and "side" not in npcs[FARMER]


@pytest.mark.parametrize("world,side", [(449, "A"), (450, "H"), (229, None)])
def test_the_officers_halls_admit_one_side_only(db, world, side):
    """Captain Dirgehammer stands in the Champions' Hall, a world of its own without a map to show;
    the Horde was offered him as the only seller of 278 items."""
    db["vend"] = {ORB: [TRADER]}
    db["nfac"] = {TRADER: "AH", 23: "AH"}
    db["spw"] = {f"c{TRADER}": [[world, -8.5, 72.1]], "c23": [[world, 1, 1]]}
    db["drop"] = {CLOTH: [23, 500]}
    npcs = build_sources(db, {ORB, CLOTH})["npcs"]
    assert npcs[TRADER].get("side") == side and "spots" not in npcs[TRADER]
    assert "side" not in npcs[23], "only who sells or teaches there"
    db["spm"][f"c{TRADER}"] = {1429: [330, 670]}
    assert "side" not in build_sources(db, {ORB})["npcs"][TRADER], "a place on a map says more"


def test_sellers_and_levels_entered_by_hand(db):
    facts = {"sellers": {BLADE: [TRADER]}, "levels": {21: [51, 52]}, "notes": {BLADE: "A note."}}
    db["drop"] = {CLOTH: [21, 500]}
    out = build_sources(db, {BLADE, CLOTH}, buy_prices={BLADE: (32768, 1)}, facts=facts)
    assert out["sources"][BLADE] == {"vendors": [{"npc": TRADER}], "note": "A note."}, "his price is not recorded"
    assert out["npcSells"][TRADER] == [BLADE]
    assert (out["npcs"][21]["min"], out["npcs"][21]["max"]) == (51, 52)


# --------------------------------------------------------------------------------------- drops

def seen(db, npc, thing, n, of):
    db.setdefault("seen", {}).setdefault(f"c{npc}", {})[thing] = [n, of]


def test_well_counted_creatures_come_before_one_lucky_kill(db):
    db["drop"] = {CLOTH: [20, 10000, 21, 1050, 22, 1500]}
    seen(db, 20, CLOTH, 1, 1)
    seen(db, 21, CLOTH, 54, 519)
    drops = item(db, CLOTH)["drops"]
    assert [d["npc"] for d in drops] == [21, 22, 20], "counted, then an old chance, then one kill"
    assert drops[0] == {"npc": 21, "pct": 10.4, "n": 54, "of": 519}
    assert (drops[2]["n"], drops[2]["of"]) == (1, 1) and "n" not in drops[1]


def test_a_creature_found_everywhere_comes_before_one_that_stands_alone(db):
    db["drop"] = {CLOTH: [20, 3000, 21, 2000]}
    db["spm"]["c21"] = {1429: [i for i in range(100, 124)]}        # 12 places
    assert [d["npc"] for d in item(db, CLOTH)["drops"]] == [21, 20]


def test_an_old_chance_that_forever_contradicts_is_dropped_everywhere(db):
    db["drop"] = {CLOTH: [21, 9000, 22, 100]}
    seen(db, 21, ORB, 14, 78)
    seen(db, 22, ORB, 14, 78)
    out = build_sources(db, {CLOTH, ORB})
    assert [d["npc"] for d in out["sources"][CLOTH]["drops"]] == [22], "1% in 78 loots proves nothing"
    assert CLOTH not in out["npcDrops"].get(21, [])
    db["item"][CLOTH][4] = 12                                       # a quest item only drops on the quest
    assert [d["npc"] for d in item(db, CLOTH)["drops"]] == [21, 22]
    db["item"][CLOTH][4] = 7
    assert len(item(db, CLOTH, quest_items={CLOTH})["drops"]) == 2


def test_the_farms_page_leaves_out_contradicted_chances_too(db):
    db["drop"] = {CLOTH: [21, 9000, 22, 9000]}
    db["spm"].update({"c21": {1429: [100, 100]}, "c22": {1429: [200, 200]}})
    seen(db, 21, ORB, 14, 78)
    places = {"npcs": {21: {"name": "a", "min": 5}, 22: {"name": "b", "min": 5}},
              "maps": {1429: {"name": "Elwynn Forest", "low": 1, "high": 10}}}
    assert [r["npc"] for r in farms.build(db, places, {CLOTH})[CLOTH]] == [22]


def test_shopkeepers_do_not_drop_their_own_goods(db):
    db["vend"] = {CLOTH: [TRADER, FARMER]}
    db["drop"] = {CLOTH: [TRADER, 0, FARMER, 300, 21, 0]}
    out = build_sources(db, {CLOTH})
    assert [d["npc"] for d in out["sources"][CLOTH]["drops"]] == [FARMER, 21]
    assert TRADER not in out["npcDrops"] and 21 in out["npcDrops"]


def test_waylaid_supplies_do_not_drop_in_forever(db):
    db["item"][CLOTH][0] = "Waylaid Supplies: Silk Cloth"
    db["drop"] = {CLOTH: [21, 0]}
    out = build_sources(db, {CLOTH})
    assert CLOTH not in out["sources"] and 21 not in out["npcDrops"]


def test_event_creatures_come_last_and_say_so(db):
    db["drop"] = {ORB: [23, 7500, 21, 500]}
    db["nevent"], db["gevent"] = {23: [72]}, {72: "Elemental Invasion: Baron Charr (Un'goro Crater)"}
    out = build_sources(db, {ORB})
    assert [d["npc"] for d in out["sources"][ORB]["drops"]] == [21, 23]
    assert out["npcs"][23]["event"] == "the Elemental Invasion"


def test_the_summoned_lords_of_silithus_are_an_occasion(db):
    """They come when players use a Wind Stone, so nobody finds one standing there."""
    db["npc"].update({30: ["High Marshal Whirlaxis", "Abyssal High Council", 63, 63, 3],
                      31: ["Azure Templar", "Abyssal Council", 60, 60, 1]})
    db["drop"] = {ORB: [30, 5400, 31, 5000, 21, 720]}
    out = build_sources(db, {ORB})
    assert [d["npc"] for d in out["sources"][ORB]["drops"]] == [21, 30, 31]
    assert {out["npcs"][n]["event"] for n in (30, 31)} == {"a summoning at a Wind Stone"}


def test_a_creature_page_counts_the_loots_when_they_are_few(db):
    db["drop"] = {CLOTH: [20, 5000, 21, 1050], ORB: [20, 2500]}
    seen(db, 20, CLOTH, 2, 4)
    seen(db, 21, CLOTH, 54, 519)
    out = build_sources(db, {CLOTH, ORB})
    assert out["npcLoots"] == {20: [4, CLOTH, 2]}
    assert out["npcDrops"][21] == [CLOTH, 10.4]


def test_a_cut_list_of_drops_knows_how_many_are_missing(db):
    for i in range(500, 542):
        db["drop"][i] = [21, 100 + i]
    out = build_sources(db, set(range(500, 542)))
    assert len(out["npcDrops"][21]) == 60 and out["npcs"][21]["moreDrops"] == 12


@pytest.mark.parametrize("lo,hi,want", [(9999, 9999, (None, None)), (-1, -1, (None, None)),
                                        (77, 77, (None, None)), (62, 63, (62, 63)), (1, 9999, (1, None))])
def test_impossible_levels_are_not_recorded(db, lo, hi, want):
    db["npc"][21][2:4] = lo, hi
    db["drop"] = {CLOTH: [21, 100]}
    rec = build_sources(db, {CLOTH})["npcs"][21]
    assert (rec.get("min"), rec.get("max")) == want


# --------------------------------------------------------------- raids that are not open yet

HOUND, HOUND_COPY, RAGNAROS, RAJAXX, TWIN, ANDOROV = 40, 41, 42, 43, 44, 45
RAIDS = [{"map": 409, "raid": "Molten Core", "creatures": [RAGNAROS]},
         {"map": 509, "raid": "Ruins of Ahn'Qiraj", "creatures": [RAJAXX]}]


@pytest.fixture
def raids(db):
    """A hound inside Molten Core, its second number without a place, a boss without a place, one
    who also stands at the gate of his raid, a creature that lives elsewhere too, and a seller."""
    db["npc"].update({HOUND: ["Ancient Core Hound", None, 62, 62, 1], HOUND_COPY: ["Ancient Core Hound"],
                      RAGNAROS: ["Ragnaros", None, 63, 63, 3], RAJAXX: ["General Rajaxx", None, 63, 63, 3],
                      TWIN: ["Rat", None, 1, 1, 0], ANDOROV: ["Lieutenant General Andorov", None, 60, 60, 1]})
    db["spf"]["Zones"][1451] = dict(map=1, minX=-9000, maxX=-7000, minY=0, maxY=3000, low=55, high=59)
    db["spw"] = {f"c{HOUND}": [[409, 700, -800, 710, -810]], f"c{RAJAXX}": [[509, -9133, 1599], [1, -8132, 1525]],
                 f"c{TWIN}": [[409, 700, -800], [1, -8000, 100]], f"c{ANDOROV}": [[509, -8538, 1486]]}
    return db


def test_a_creature_of_a_closed_raid_comes_last_and_names_the_raid(raids):
    raids["drop"] = {ORB: [HOUND, 10000, RAGNAROS, 9000, 23, 7500, 21, 100, 20, 0]}
    raids["nevent"], raids["gevent"] = {23: [72]}, {72: "Elemental Invasion: Baron Charr"}
    seen(raids, HOUND, ORB, 50, 50)
    out = build_sources(raids, {ORB}, facts={"closed": RAIDS})
    assert [d["npc"] for d in out["sources"][ORB]["drops"]] == [21, 20, 23, HOUND, RAGNAROS]
    assert out["npcs"][HOUND]["closed"] == out["npcs"][RAGNAROS]["closed"] == "Molten Core"
    assert not any("closed" in out["npcs"][n] for n in (20, 21, 23))


def test_a_reachable_creature_is_never_cut_for_one_of_a_closed_raid(raids):
    for i in range(50, 62):
        raids["npc"][i] = [f"Firewalker {i}", None, 62, 62, 1]
        raids["spw"][f"c{i}"] = [[409, i, i]]
    raids["drop"] = {ORB: [v for i in range(50, 62) for v in (i, 9000)] + [21, 10]}
    drops = item(raids, ORB, facts={"closed": RAIDS})["drops"]
    assert drops[0]["npc"] == 21 and len(drops) == 10


def test_who_belongs_to_a_closed_raid(raids):
    raids["drop"] = {ORB: [v for n in (HOUND, HOUND_COPY, RAGNAROS, RAJAXX, TWIN) for v in (n, 100)]}
    npcs = build_sources(raids, {ORB}, facts={"closed": RAIDS})["npcs"]
    assert {n: npcs[n].get("closed") for n in (HOUND, HOUND_COPY, RAGNAROS, RAJAXX, TWIN)} == {
        HOUND: "Molten Core", HOUND_COPY: "Molten Core", RAGNAROS: "Molten Core",
        RAJAXX: "Ruins of Ahn'Qiraj", TWIN: None}
    assert "spots" not in npcs[RAJAXX], "he is at the gate only while it is being opened"
    assert npcs[TWIN]["spots"]
    raids["spm"][f"c{HOUND}"] = {1429: [500, 500]}         # someone met one in Elwynn Forest
    npcs = build_sources(raids, {ORB}, facts={"closed": RAIDS})["npcs"]
    assert "closed" not in npcs[HOUND] and "closed" not in npcs[HOUND_COPY]


def test_deleting_its_entry_opens_a_raid(raids):
    raids["drop"] = {ORB: [HOUND, 9000, 21, 100]}
    out = build_sources(raids, {ORB}, facts={"closed": RAIDS[1:]})
    assert [d["npc"] for d in out["sources"][ORB]["drops"]] == [HOUND, 21] and "closed" not in out["npcs"][HOUND]


def test_a_seller_inside_a_closed_raid_sets_no_price(raids):
    raids["vend"] = {ORB: [ANDOROV], BOOK: [ANDOROV, TRADER]}
    prices = {ORB: (4000, 1), BOOK: (4000, 1)}
    out = build_sources(raids, {ORB, BOOK}, buy_prices=prices, facts={"closed": RAIDS})
    assert out["sources"][ORB] == {"special": [
        {"npc": ANDOROV, "why": "in Ruins of Ahn'Qiraj, not open yet", "occasional": True}]}
    assert out["npcs"][ANDOROV]["closed"] == "Ruins of Ahn'Qiraj"
    assert out["sources"][BOOK]["vendors"] == [{"npc": TRADER}] and out["sources"][BOOK]["vendorPrice"] == 4000


def test_a_herb_that_grows_only_in_a_closed_raid_is_no_way_to_get_anything(raids):
    """Bloodvine comes from the Dreamfoil of Zul'Gurub: nobody should pick Dreamfoil for it elsewhere.
    But it is said, last: 2% from a creature is not how the thing is really got."""
    raids["obj"][56] = ["Golden Sansam"]
    raids["spw"]["o56"] = [[409, 700, -800]]
    raids["odrop"], raids["drop"] = {ORB: [56, 1500], CLOTH: [50, 1500, 56, 1500]}, {ORB: [HOUND, 200]}
    out = build_sources(raids, {ORB, CLOTH}, node_names={"Golden Sansam"}, facts={"closed": RAIDS})
    assert out["sources"][ORB] == {"drops": [{"npc": HOUND, "pct": 2}],
                                   "note": "Gathered from Golden Sansam in Molten Core, not open yet"}
    assert [n["obj"] for n in out["sources"][CLOTH]["nodes"]] == [50] and "note" not in out["sources"][CLOTH]
    out = build_sources(raids, {ORB}, node_names={"Golden Sansam"}, facts={"closed": RAIDS[1:]})
    assert "nodes" in out["sources"][ORB] and "note" not in out["sources"][ORB], "the raid has opened"


def test_a_thing_that_lies_only_in_a_closed_raid_says_so(raids):
    """The Frozen Runes of Naxxramas read "Picked up from the ground", as if a player only had to look."""
    raids["obj"].update({58: ["Plain Book"], 59: ["Plain Book"]})
    raids["spw"]["o58"] = [[409, 700, -800]]
    raids["odrop"] = {BOOK: [58, 10000, 59, 10000]}
    assert item(raids, BOOK, facts={"closed": RAIDS}) == {
        "note": "Picked up from the ground in Molten Core, not open yet"}
    assert item(raids, BOOK) == {"ground": []}
    raids["spm"]["o59"] = {1429: [100, 100]}                # one lies in Elwynn Forest too
    assert item(raids, BOOK, facts={"closed": RAIDS}) == {"ground": [1429]}


def test_a_chest_inside_a_closed_raid_says_so(raids):
    raids["obj"][57] = ["Cache of the Firelord"]
    raids["spw"]["o57"] = [[409, 700, -800]]
    raids["odrop"] = {BOOK: [57, 10000, 52, 300]}
    assert item(raids, BOOK, facts={"closed": RAIDS}) == {
        "inside": ["Battered Chest", "Cache of the Firelord (in Molten Core, not open yet)"]}
    assert item(raids, BOOK) == {"inside": ["Cache of the Firelord", "Battered Chest"]}


# ------------------------------------------------------------------------------------ skinning

HIDE, SCALE = 110, 111


@pytest.fixture
def hides(db):
    db["item"].update({HIDE: ["Rugged Hide", 1, 0, 1, 7, 6, 0], SCALE: ["Devilsaur Leather", 1, 0, 1, 7, 6, 0]})
    return db


def skinned_from(db, thing):
    return [(s["npc"], s["pct"]) for s in item(db, thing)["skins"]]


def test_chances_of_one_creature_that_add_up_to_too_much_are_not_recorded(hides):
    """A skinned animal gives one thing. Here two old records were laid one over the other."""
    hides["skin"] = {HIDE: [20, 9600, 21, 740], LEATHER: [20, 9500, 21, 9260]}
    assert skinned_from(hides, HIDE) == [(21, 7.4), (20, 0)]
    assert skinned_from(hides, LEATHER) == [(21, 92.6), (20, 0)]
    # a little over 100% is still said to be right
    hides["skin"][LEATHER][1] = 3300
    assert skinned_from(hides, HIDE) == [(20, 96), (21, 7.4)]


def test_what_was_only_looted_from_the_same_corpse_does_not_count_against_a_hide(hides):
    hides["skin"] = {LEATHER: [21, 7600], CLOTH: [21, 7500]}
    assert skinned_from(hides, LEATHER) == [(21, 76)]


@pytest.mark.parametrize("rate", [10000, 5000, 3333, 2500, 2000, 1667])
def test_a_chance_from_one_to_six_animals_is_not_recorded(hides, rate):
    hides["skin"] = {HIDE: [20, rate, 21, 740], LEATHER: [21, 9260]}
    assert skinned_from(hides, HIDE) == [(21, 7.4), (20, 0)]


def test_two_hides_from_three_animals_say_as_little(hides):
    """Plaguehound Runt: 2 of 3 gave a Pristine Hide, which others give once in a hundred."""
    hides["skin"] = {HIDE: [20, 6667, 21, 740], LEATHER: [20, 3333, 21, 9260]}
    assert skinned_from(hides, HIDE) == [(21, 7.4), (20, 0)]
    hides["skin"][LEATHER][1] = 2963                       # the other chances tell of 27 animals
    assert skinned_from(hides, HIDE) == [(20, 66.67), (21, 7.4)]


def test_an_item_without_any_chance_left_keeps_its_order(hides):
    hides["skin"] = {SCALE: [20, 2500, 21, 10000, 22, 5000]}
    out = build_sources(hides, {SCALE})
    assert out["sources"][SCALE]["skins"] == [{"npc": 21, "pct": 0}, {"npc": 22, "pct": 0}, {"npc": 20, "pct": 0}]
    assert out["npcSkins"][21] == [SCALE, 0]


def test_the_farms_page_uses_the_same_skinning_chances(hides):
    hides["skin"] = {HIDE: [20, 10000, 21, 740], SCALE: [22, 10000]}
    hides["spm"].update({"c20": {1429: [100, 100]}, "c21": {1429: [200, 200]}, "c22": {1429: [300, 300]}})
    places = {"npcs": {n: {"name": f"Mob {n}", "min": 5} for n in (20, 21, 22)},
              "maps": {1429: {"name": "Elwynn Forest", "low": 1, "high": 10}}}
    rows = farms.build(hides, places, {HIDE, SCALE})
    assert [(r["npc"], r["pct"]) for r in rows[HIDE]] == [(21, 7.4)]
    assert [(r["npc"], r["pct"]) for r in rows[SCALE]] == [(22, None)], "the place is known, the chance is not"


def test_meat_and_eggs_are_not_skinned(db):
    db["item"][BOOK] = ["Small Egg", 1, 0, 1, 7, 8, 0]
    db["skin"], db["drop"] = {BOOK: [21, 10000]}, {BOOK: [22, 6200]}
    out = build_sources(db, {BOOK})
    assert out["sources"][BOOK] == {"drops": [{"npc": 22, "pct": 62}]} and 21 not in out["npcSkins"]


# ---------------------------------------------------------------------------------------- clams

CLAM, PEARL, SACK = 120, 121, 122


@pytest.fixture
def shore(db):
    db["item"].update({CLAM: ["Big-mouth Clam", 1, 0, 1, 15, 0, 0], PEARL: ["Golden Pearl", 2, 0, 1, 7, 7, 0],
                       SACK: ["Sack of Gems", 1, 0, 1, 15, 0, 0]})
    db["drop"] = {CLAM: [21, 4700], PEARL: [22, 20]}
    db["idrop"] = {PEARL: [SACK, 3850, CLAM, 125]}
    seen(db, 21, CLAM, 47, 100)
    return db


def test_a_pearl_names_its_clam_beside_the_creatures(shore):
    src = item(shore, PEARL)
    assert src["inside"] == ["Big-mouth Clam"], "the gem pouch holds one more often, but who finds that?"
    assert src["drops"] == [{"npc": 22, "pct": 0.2}]


def test_a_clam_does_not_come_before_a_creature_that_surely_gives_more(shore):
    seen(shore, 22, PEARL, 5, 100)                          # 5% against 47% of 1.25%
    assert "inside" not in item(shore, PEARL)
    shore["seen"]["c22"][PEARL] = [1, 1]                    # one lucky loot proves nothing
    assert item(shore, PEARL)["inside"] == ["Big-mouth Clam"]


def test_a_clam_nobody_can_find_is_no_advice(shore):
    del shore["drop"][CLAM]
    assert "inside" not in item(shore, PEARL)


def test_clams_are_named_the_likeliest_first(shore):
    shore["item"][123] = ["Thick-shelled Clam", 1, 0, 1, 15, 0, 0]
    shore["drop"][123] = [22, 3000]
    shore["idrop"][PEARL] += [123, 340]
    assert item(shore, PEARL)["inside"] == ["Thick-shelled Clam", "Big-mouth Clam"]


# ------------------------------------------------------------- names not meant for the player

def test_names_the_games_makers_left_are_not_shown(db):
    db["npc"].update({32: ["<TXT>Northpass Capture Quest Doodad", None, 1, 1, 0],
                      33: ["Mottled Riptooth", "UNUSED", 28, 28, 0], 34: ["GONG BOY DND DNR", None, 1, 1, 0]})
    db["item"][RING][0] = "UNUSED ITEM"
    db["obj"][55] = ["Corrupted Moonwell Spell Focus (DND)"]
    db["spm"].update({key: {1429: [500, 500]} for key in ("c32", "c34", "o55")})
    db["vend"], db["skin"] = {RING: [TRADER], ORB: [TRADER]}, {RING: [21, 900]}
    db["drop"], db["odrop"] = {RING: [32, 500, 33, 500], ORB: [32, 500, 33, 500]}, {BOOK: [55, 10000]}
    out = build_sources(db, {RING, ORB, BOOK})
    assert not {32, 34} & set(out["npcs"]) and "sub" not in out["npcs"][33]
    assert set(out["sources"]) == {ORB} and [d["npc"] for d in out["sources"][ORB]["drops"]] == [33]
    assert out["npcSells"] == {TRADER: [ORB]} and out["npcDrops"] == {33: [ORB, 5]} and out["npcSkins"] == {}


# ------------------------------------------------------------------- nodes, fish and the rest

def test_a_ring_does_not_grow_on_a_herb(db):
    db["odrop"] = {RING: [50, 10000]}
    assert item(db, RING, node_names={"Golden Sansam"}) == {}


def test_an_old_high_chance_from_a_node_needs_forever_loots(db):
    db["odrop"] = {ORB: [50, 5000], CLOTH: [50, 200]}
    assert "nodes" in item(db, ORB, node_names={"Golden Sansam"}), "no loots recorded: kept"
    db["seen"] = {"o50": {LEATHER: [9, 9]}}
    assert "nodes" not in item(db, ORB, node_names={"Golden Sansam"})
    assert "nodes" in item(db, CLOTH, node_names={"Golden Sansam"}), "a rare find proves nothing in 9 loots"


def test_fish_are_caught_by_fishing(db):
    db["odrop"] = {FISH: [51, 8500]}
    assert item(db, FISH) == {"fished": True}
    assert item(db, CLOTH, facts={"fished": [CLOTH]}) == {"fished": True}


def test_quests_and_containers_are_named_when_nothing_else_is_known(db):
    db["rew"] = {BOOK: [1, 2, 3, 4]}
    db["quest"] = {1: ["A Good Deed", 5, 1], 2: ["Never Used", 5, 1], 3: ["Not in Forever", 5, 1], 4: {}}
    db["qflag"], db["qgone"], db["qnoclient"] = {1: "A", 2: "Au"}, {}, {3: 1}
    db["odrop"] = {BOOK: [52, 300, 53, 900, 54, 900]}
    db["idrop"] = {BOOK: [ORB, 400]}
    assert item(db, BOOK) == {"quests": ["A Good Deed"], "questSide": "A", "inside": ["Blue Orb", "Battered Chest"]}
    db["vend"] = {BOOK: [TRADER]}
    assert item(db, BOOK) == {"vendors": [{"npc": TRADER}]}


def test_items_that_are_not_in_the_game_get_no_source(db):
    db["item"][BOOK][0] = "Deprecated Plain Book"
    db["odrop"] = {BOOK: [52, 300]}
    db["drop"] = {BOOK: [24, 300]}
    assert item(db, BOOK) == {}


def test_a_drop_from_nameless_creatures_only_says_so(db):
    db["drop"] = {BOOK: [24, 300]}
    assert item(db, BOOK) == {"nameless": True}


def test_dusts_come_from_disenchanting(db):
    db["drule"] = [[2, -1, 2, 46, 50, 1, 0], [2, -1, 2, 51, 55, 2, 0]]
    db["dloot"] = {8: [[DUST, 7500, 1, 2], [ORB, 500, 1, 1]], 9: [[DUST, 7500, 2, 5]]}
    db["idis"] = {}
    for i in range(600, 612):
        db["item"][i] = ["Blade", 2, 0, 48, 2, 7, 13]
        db["item"][i + 20] = ["Blade", 2, 0, 52, 2, 7, 13]
        db["idis"].update({i: 8, i + 20: 9})
    assert item(db, DUST) == {"disenchant": {"quality": 2, "low": 46, "high": 55}}
    assert item(db, ORB) == {}, "5% is luck, not a source"


def test_guards_and_townsfolk_are_not_the_first_to_kill(db):
    db["drop"] = {CLOTH: [20, 10000, 21, 100]}
    db["nfac"] = {20: "A"}
    assert [d["npc"] for d in item(db, CLOTH)["drops"]] == [21, 20]


def test_cloth_is_never_skinned(db):
    db["skin"] = {CLOTH: [21, 10000], LEATHER: [21, 9500]}
    out = build_sources(db, {CLOTH, LEATHER})
    assert CLOTH not in out["sources"] and out["npcSkins"][21] == [LEATHER, 95]
    db["spm"]["c21"] = {1429: [100, 100]}
    places = {"npcs": {21: {"name": "a", "min": 5}}, "maps": {1429: {"name": "Elwynn Forest", "low": 1, "high": 10}}}
    assert list(farms.build(db, places, {CLOTH, LEATHER})) == [LEATHER]


def test_bags_of_the_season_of_discovery_are_not_named(db):
    db["item"][219526] = ["Mission Brief: Duskwood", 1, 0, 1, 15, 0, 0]
    db["idrop"] = {BOOK: [219526, 400]}
    assert item(db, BOOK) == {}
    db["drop"] = {219526: [21, 100]}
    assert item(db, BOOK) == {"inside": ["Mission Brief: Duskwood"]}


def test_a_thing_that_lies_in_the_world_says_in_which_zones(db):
    db["obj"].update({60: ["Plain Book"], 61: ["Plain Book"], 62: ["Plain Book"]})
    db["odrop"] = {BOOK: [60, 10000, 61, 10000, 62, 10000]}
    assert item(db, BOOK) == {}, "nobody recorded where: it may not be in the game"
    db["spm"].update({"o60": {1431: [100, 100, 200, 200]}, "o61": {1429: [1, 1]}})
    assert item(db, BOOK) == {"ground": [1431, 1429]}, "most places first"
    db["spm"] = {}
    db["spw"] = {"o60": [[0, 5, 5]]}
    assert item(db, BOOK) == {"ground": []}, "it lies somewhere, no zone recorded"


def test_the_corrections_file_is_read_and_names_its_sources():
    raw = json.loads((ROOT / "content" / "corrections.json").read_text(encoding="utf-8"))
    entries = [*raw["currencies"].values(), *raw["sellers"], *raw["levels"], *raw["notes"], raw["fished"],
               *raw["closed"]]
    assert entries and all(e["source"].strip() for e in entries)
    facts = load_facts()
    assert 248196 in facts["currencies"]["Merchant's Favor"] and facts["currencies"]["Darkmoon tickets"] == [14828]
    assert facts["sellers"] == {268484: [3539]} and facts["levels"] == {9162: [51, 52]}
    assert set(facts["notes"]) == {13468, 12731, 15409, 274030} and 251524 in facts["fished"]
    assert {r["map"]: r["raid"] for r in facts["closed"]} == {
        409: "Molten Core", 469: "Blackwing Lair", 309: "Zul'Gurub", 509: "Ruins of Ahn'Qiraj",
        531: "Temple of Ahn'Qiraj", 533: "Naxxramas"}, "Onyxia's Lair, Barrow Deeps and Hyjal Summit are open"


def test_people_of_a_hostile_faction_are_marked_with_its_name():
    """Meilosh teaches tailoring in a tunnel whose furbolgs attack until one has worked for them."""
    from fc_tools.build import add_standing
    raw = json.loads((ROOT / "content" / "corrections.json").read_text(encoding="utf-8"))
    assert all(e["source"].strip() for e in raw["standing"])
    standing = load_facts()["standing"]
    assert standing[11557] == standing[11555] == {"needs": "Timbermaw Hold"}
    npcs = {11557: {"name": "Meilosh", "min": 55}, 1: {"name": "Someone"}}
    add_standing(npcs, standing)
    assert npcs == {11557: {"name": "Meilosh", "min": 55, "needs": "Timbermaw Hold"}, 1: {"name": "Someone"}}
    add_standing(npcs, {})
