"""Where items come from and what they cost, on the real data pack (skipped when it is absent)."""
import csv
import json

import re

import pytest

from conftest import FC, ROOT

PACK = ROOT / "ForeverCompendium_Data"
pytestmark = pytest.mark.skipif(not (PACK / "ForeverCompendium_Data.toc").exists(),
                                reason="ForeverCompendium_Data is absent")


@pytest.fixture(scope="module")
def real():
    if not (PACK / "ForeverCompendium_Data.toc").exists():
        pytest.skip("ForeverCompendium_Data is absent")
    fc = FC()
    for line in (PACK / "ForeverCompendium_Data.toc").read_text(encoding="utf-8").splitlines():
        if line.strip().endswith(".lua"):
            fc._run(PACK / line.strip(), ("ForeverCompendium_Data", fc.lua.table()))
    fc.load_core()
    fc.ns.Data = fc.lua.globals().FCData
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0)
    return fc


def state(fc, faction="A", uimap=1429, x=0.42, y=0.65):
    return fc.lua.table_from({"zone": fc.lua.table(map=uimap, x=x, y=y), "faction": faction,
                              "professions": fc.lua.table(), "level": 30})


def item(fc, name):
    return min(i for i, r in fc.ns.Data["items"].items() if r.name == name)


def lines(fc, name, **where):
    v = fc.ns.EntityView.Item(item(fc, name), state(fc, **where))
    return v.price, [s.text for s in v.sources.values()]


def test_camp_vendor_recipes_cost_favor_not_silver(real):
    price, texts = lines(real, "Recipe: Elixir of the Owl", faction="H")
    assert "Merchant's Favor" in price and "Vendor" not in price
    assert texts[0].startswith("Sold by ") and "Merchant's Favor)" in texts[0]
    price, _ = lines(real, "Channeler's Ring")
    assert price == "Costs Tarnished Undermine Reals"
    d = real.ns.Data
    assert sum(1 for _, s in d.sources.items() if s.currency == "Merchant's Favor") > 300
    assert not [i for i, s in d.sources.items() if s.currency and s.vendorPrice]


def test_the_black_market_asks_gold_not_silver(real):
    price, texts = lines(real, "Black Lotus")
    assert price == "Black market: 50g each"
    assert texts[0].startswith("Gathered from Black Lotus in ")
    assert texts[-2].startswith("Sold by Mister Graphed") and texts[-2].endswith("(black market, 50g each)")
    assert texts[-1].startswith("Also a 1 to 3% chance of a bonus one from Gromsblood")
    leather = item(real, "Pristine Leather")
    assert real.ns.Prices.Cost(leather) == (None, None)
    copper, how = real.ns.Prices.Estimate(leather)
    assert how == "estimate" and copper < 50000


def test_leather_and_herbs_do_not_send_you_to_the_darkmoon_faire(real):
    for name, start in (("Light Leather", "Skinned from "), ("Medium Leather", "Skinned from "),
                        ("Rugged Leather", "Skinned from "), ("Dreamfoil", "Gathered from "),
                        ("Golden Sansam", "Gathered from ")):
        _, texts = lines(real, name)
        assert texts[0].startswith(start), texts[0]
    price, texts = lines(real, "Medium Leather")
    assert price == "Darkmoon Faire: 2s each"
    assert texts[-1] == "Sold by Lhara, Elwynn Forest (Darkmoon Faire only, 2s each)"


def test_essences_name_a_creature_before_a_transmute(real):
    _, water = lines(real, "Essence of Water")
    counted = r"Dropped by [A-Z][\w' -]+ \([\d.]+%, \d+ of \d+ loots\)"     # who is first changes with the loots
    assert re.fullmatch(counted, water[0]), water[0]
    assert water[-1].startswith("Made with Alchemy: Transmute")
    _, earth = lines(real, "Essence of Earth")
    assert re.fullmatch(counted, next(t for t in earth if t.startswith("Dropped")))


def test_the_first_creature_is_a_counted_one(real):
    d = real.ns.Data
    for name in ("Linen Cloth", "Silk Cloth", "Mageweave Cloth", "Runecloth"):
        first = d.sources[item(real, name)].drops[1]
        assert first.of >= 20, name
    mats = {m for _, r in d.recipes.items() for m in list(r.mats.values())[::2]}
    lucky = [i for i in mats if d.sources[i] and d.sources[i].drops and (d.sources[i].drops[1].of or 99) <= 3]
    assert len(lucky) <= 5, "109 materials rested on fewer than 10 loots before"


CLOSED = {"Molten Core", "Blackwing Lair", "Zul'Gurub", "Ruins of Ahn'Qiraj", "Temple of Ahn'Qiraj", "Naxxramas"}


def test_creatures_of_closed_raids_are_marked_and_named_last(real):
    d = real.ns.Data
    closed = {n: r.closed for n, r in d.npcs.items() if r.closed}
    assert set(closed.values()) == CLOSED and len(closed) > 200
    for npc in (12118, 11502, 11663, 11664, 11583, 15989, 15517, 15341, 14515, 15082):
        assert npc in closed, d.npcs[npc].name
    assert not [n for n in closed if d.npcs[n].spots], "none of them stands anywhere a player can go"
    onyxia = item_npc(d, "Onyxia")
    assert onyxia not in closed and 10162 not in closed, "Lord Victor Nefarius also comes to Blackrock Spire"
    for i, src in d.sources.items():
        for rows in (src.drops, src.skins):
            shut = [r.npc in closed for r in rows.values()] if rows else []
            assert shut == sorted(shut), i
    first = [i for i, s in d.sources.items() if s.drops and s.drops[1].npc in closed]
    assert not [i for i in first if any(r.npc not in closed for r in d.sources[i].drops.values())]


def item_npc(d, name):
    return min(n for n, r in d.npcs.items() if r.name == name)


def test_an_unknown_creature_is_not_named_before_the_boss_of_a_closed_raid(real):
    """Lucifriend and the Hydraxian Firefighter have no place, no chance and no loots, and all they are
    listed for comes from Molten Core. They stood before Lucifron and Ragnaros, who always drop it."""
    d = real.ns.Data
    for name, first in (("Hand of Lucifron", "Lucifron"), ("Essence of the Firelord", "Ragnaros"),
                        ("Narain's Scrying Goggles", "Molten Giant")):
        assert d.npcs[d.sources[item(real, name)].drops[1].npc].name == first
    assert d.npcs[228353].closed == d.npcs[229840].closed == "Molten Core"


def test_what_is_gathered_or_picked_up_only_in_a_closed_raid_says_so(real):
    assert lines(real, "Frozen Rune")[1] == ["Picked up from the ground in Naxxramas, not open yet"]
    for name, nodes in (("Souldarite", "Hakkari Thorium Vein"),
                        ("Bloodvine", "Dreamfoil, Golden Sansam, Mountain Silversage")):
        gathered = [t for t in lines(real, name)[1] if t.startswith("Gathered ")]
        assert gathered == [f"Gathered from {nodes} in Zul'Gurub, not open yet"]


def test_every_boss_the_game_lists_for_a_closed_raid_is_marked(real):
    """The game's own list of bosses, when the download is at hand (it is not part of the project)."""
    table = ROOT / ".cache" / "wago" / real.ns.Data.meta.build / "DungeonEncounter.csv"
    if not table.exists():
        pytest.skip("DungeonEncounter.csv is not cached")
    maps = {str(r["map"]) for r in json.loads((ROOT / "content" / "corrections.json").read_text(encoding="utf-8"))["closed"]}
    with table.open(encoding="utf-8-sig", newline="") as f:
        bosses = {r["Name_lang"] for r in csv.DictReader(f) if r["MapID"] in maps}
    found = {r.name: r.closed for _, r in real.ns.Data.npcs.items() if r.name in bosses}
    assert len(found) > 45 and all(found.values()), [n for n, raid in found.items() if not raid]


def test_nothing_is_priced_by_a_seller_inside_a_closed_raid(real):
    d = real.ns.Data
    for i in (13444, 13446, 14530, 22219, 22221):
        src = d.sources[i]
        assert not src.vendors and src.vendorPrice is None, i
        seller, = src.special.values()
        assert (seller.npc, seller.why, seller.occasional, seller.price) == (
            15471, "in Ruins of Ahn'Qiraj, not open yet", True, None)
    assert "Vendor" not in (lines(real, "Major Healing Potion")[0] or "")


def test_bosses_do_not_sell_their_own_remains(real):
    assert lines(real, "Human Head of Ras Frostwhisper")[1] == ["Dropped by Ras Frostwhisper (100%)"]
    assert lines(real, "Pristine Hide of the Beast")[1] == [
        "Skinned from The Beast in Upper Blackrock Spire (from Classic, not rechecked)"]
    assert real.ns.Data.npcSells[14322], "Stomper Kreeg really sells drinks"


def test_essences_name_a_creature_that_is_always_there(real):
    for name, first in (("Essence of Air", "Dust Stormer"), ("Essence of Fire", "Fireguard Destroyer")):
        drops = [t for t in lines(real, name)[1] if t.startswith("Dropped by ")]
        assert drops[0].startswith("Dropped by " + first), drops[0]
    d = real.ns.Data
    assert d.npcs[15204].event == d.npcs[15220].event == "a summoning at a Wind Stone"
    for i, src in d.sources.items():
        late = [bool(d.npcs[r.npc].event) for r in src.drops.values() if not d.npcs[r.npc].closed] if src.drops else []
        assert late == sorted(late), i


def test_skinning_names_a_creature_with_a_chance_that_can_be_right(real):
    d = real.ns.Data
    first = {name: d.sources[item(real, name)].skins[1] for name in (
        "Light Leather", "Medium Leather", "Heavy Leather", "Thick Leather", "Rugged Leather", "Light Hide",
        "Medium Hide", "Heavy Hide", "Thick Hide", "Rugged Hide", "Pristine Hide", "Fel Leather")}
    for name, row in first.items():
        assert row.pct > 0, name
        if name.endswith(" Leather"):
            assert 50 < row.pct < 95, name
    assert all(first[n].pct < 20 for n in ("Light Hide", "Thick Hide", "Rugged Hide", "Pristine Hide"))
    few = {round(100 / n, 2) for n in range(1, 7)}
    assert not [i for i, s in d.sources.items() if s.skins for r in s.skins.values() if r.pct in few]
    assert not [i for i, rows in d.farms.items() for r in rows.values() if r.kind == "skin" and r.pct in few]
    # Un'Goro's devilsaurs give their leather, how often is not known
    devilsaurs = {d.npcs[r.npc].name: r.pct for r in d.sources[15417].skins.values()}
    assert {"Tyrant Devilsaur", "Ironhide Devilsaur"} <= set(devilsaurs) <= {
        "Tyrant Devilsaur", "Ironhide Devilsaur", "Devilsaur"} and all(0 <= p <= 100 for p in devilsaurs.values())
    # a place whose chance is not known is still offered, one creature for each zone
    farms = [(i, r.map) for i, rows in d.farms.items() for r in rows.values() if r.kind == "skin"]
    assert len(farms) == len(set(farms))
    assert [r for rows in d.farms.values() for r in rows.values() if r.kind == "skin" and r.pct is None]


def test_meat_is_dropped_not_skinned(real):
    for name in ("Chunk of Boar Meat", "Small Egg", "Mystery Meat", "Red Wolf Meat", "Tender Wolf Meat", "Tough Condor Meat"):
        assert lines(real, name)[1][0].startswith("Dropped by "), name
        assert not [r for r in (real.ns.Data.farms[item(real, name)] or real.lua.table()).values() if r.kind == "skin"]


def test_pearls_and_clam_meat_name_their_clam(real):
    d = real.ns.Data
    for name, clams in (("Golden Pearl", ["Big-mouth Clam"]), ("Black Pearl", ["Big-mouth Clam"]),
                        ("Iridescent Pearl", ["Thick-shelled Clam", "Big-mouth Clam"]),
                        ("Tangy Clam Meat", ["Thick-shelled Clam"]), ("Clam Meat", ["Small Barnacled Clam"])):
        src = d.sources[item(real, name)]
        assert list(src.inside.values()) == clams and src.drops, name
        for clam in clams:
            best = d.sources[item(real, clam)].drops[1]
            assert best.of >= 20 and best.pct > 25, clam
    # nothing but a clam stands beside drops: the pages show `inside` before them
    both = [n for _, s in d.sources.items() if s.inside and s.drops for n in s.inside.values()]
    assert both and all(n.endswith(" Clam") for n in both)


def test_two_materials_nobody_drops_say_where_they_come_from(real):
    assert lines(real, "Refined Deeprock Salt")[1] == ["Made by using a Salt Shaker on Deeprock Salt, once every 71 hours"]
    assert lines(real, "Malleable Essence of Nature")[1] == [
        "From disenchanting gear of Hyjal Summit or The Barrow Deeps (from Forever guides)"]


def test_no_name_of_the_games_makers_is_shown(real):
    d = real.ns.Data
    assert not [r.name for _, r in d.npcs.items() if r.name.startswith("<") or "DND" in r.name or r.sub == "UNUSED"]
    assert not [n for _, s in d.sources.items() if s.inside for n in s.inside.values() if "DND" in n]
    unused = {i for i, r in d["items"].items() if "UNUSED" in r.name}
    assert unused and not [n for n, sold in d.npcSells.items() if unused & set(sold.values())]


def test_no_seller_drops_his_own_goods(real):
    d = real.ns.Data
    bad = 0
    for npc, sold in d.npcSells.items():
        drops = d.npcDrops[npc]
        if drops:
            flat, goods = list(drops.values()), set(sold.values())
            bad += sum(1 for i, pct in zip(flat[::2], flat[1::2]) if pct == 0 and i in goods)
    assert bad == 0
    assert not [n for n in d.npcs if n in (2286, 7747, 217689) and d.npcSells[n]]


def test_the_other_sides_recipe_says_so(real):
    name = "Recipe: Westfall Stew"
    assert lines(real, name, faction="H")[1] == ["Sold only by Alliance vendors"]
    assert lines(real, name, faction="A")[1][0].startswith("Sold by ")


def test_the_officers_goods_are_for_their_own_side(real):
    """278 items are sold by nobody but the four sellers in the Alliance officers' hall."""
    sold = lambda i, side: [s.text for s in real.ns.EntityView.Item(i, state(real, side)).sources.values()]
    for i, seller in ((231563, "Captain Dirgehammer"), (234588, "Captain O'Neal")):
        assert sold(i, "H") == ["Sold only by Alliance vendors"]
        assert sold(i, "A") == [f"Sold by {seller}"]
    assert [real.ns.Data.npcs[n].side for n in (12777, 12781, 12782, 12783)] == ["A"] * 4


def test_people_of_a_hostile_faction_say_whose_standing_they_ask_for(real):
    d = real.ns.Data
    assert {n: r.needs for n, r in d.npcs.items() if r.needs} == {
        11557: "Timbermaw Hold", 11555: "Timbermaw Hold", 256629: "Barkskin Burrow"}
    assert 11557 in d.trainers[197].values(), "Meilosh does teach, once he is a friend"
    assert d.npcs[219].side == "A", "Groundskeeper Lomar is of Stormwind"


def test_every_dust_essence_and_shard_comes_from_disenchanting(real):
    assert "From disenchanting uncommon items, item level 46-55" in lines(real, "Dream Dust")[1]
    assert lines(real, "Large Brilliant Shard")[1][0] == "From disenchanting rare items, item level 56+"
    assert lines(real, "Nexus Crystal")[1][0] == "From disenchanting epic items, item level 56+"


def test_fish_are_fished(real):
    assert lines(real, "Oily Blackmouth")[1][0].startswith("Fished in ")
    assert lines(real, "Raw Nightfin Snapper")[1] == ["Caught by fishing"]
    assert lines(real, "Whimsyfin")[1] == ["Caught by fishing"]
    eel = lines(real, "Stonescale Eel")[1][0]
    assert eel.startswith("Fished in ") and any(z in eel for z in ("Tanaris", "Feralas", "Azshara", "Stranglethorn Vale"))


def test_arrows_are_priced_by_the_stack(real):
    assert lines(real, "Rough Arrow")[0] == "Vendor: 10c for 200"
    assert lines(real, "Razor Arrow")[0] == "Vendor: 3s for 200"


def test_levels_events_and_corrections(real):
    d = real.ns.Data
    assert not [n for n, r in d.npcs.items() if not 1 <= (r.min or 1) <= 63 or not 1 <= (r.max or 1) <= 63]
    assert (d.npcs[9162].min, d.npcs[9162].max) == (51, 52)
    assert d.npcs[14461].event == "the Elemental Invasion"
    assert lines(real, "Moonsilver Blade", faction="H")[1] == ["Sold by Ott, Hillsbrad Foothills"]
    assert lines(real, "Moonsilver Blade", faction="H")[0] is None


def test_rings_do_not_grow_on_herbs(real):
    d = real.ns.Data
    assert not [i for i in range(12009, 12015) if d.sources[i] and d.sources[i].nodes]
    waylaid = [i for i, r in d["items"].items() if r.name.startswith("Waylaid Supplies:")]
    assert waylaid and not [i for i in waylaid if d.sources[i] and d.sources[i].drops]


def test_quests_and_containers_fill_the_gaps(real):
    d = real.ns.Data
    quests = sum(1 for _, s in d.sources.items() if s.quests)
    inside = sum(1 for _, s in d.sources.items() if s.inside)
    assert quests > 2000 and inside > 700
    assert lines(real, "Snowrunners")[1] == ["Dropped by a creature whose name is not recorded"]


def test_the_nearest_seller_is_nearest_in_yards(real):
    flux = item(real, "Strong Flux")
    first = real.ns.Sources.For(flux, real.lua.table(map=1434, x=0.05, y=0.35), "A")[1]
    assert first.text == "Sold by Mazk Snipeshot, Stranglethorn Vale"


def test_the_other_capital_is_not_offered(real):
    d = real.ns.Data
    for npc in (13433, 13435):                       # Winter Veil sellers in Ironforge and Stormwind
        assert d.npcs[npc].side == "A" and d.npcs[npc].event == "the Feast of Winter Veil"


def test_every_source_text_still_cuts_into_links(real):
    for faction in ("A", "H"):
        zone = real.lua.table(map=1429, x=0.4, y=0.6)
        for i, _ in real.ns.Data.sources.items():
            for s in real.ns.Sources.For(i, zone, faction).values():
                parts = list(real.ns.Links.Parts(s).values())
                assert "".join(p.text for p in parts) == s.text
                assert "(0.0%" not in s.text and "\u2014" not in s.text
                if s.npc:
                    assert any(p.page == "npc" for p in parts), s.text


def test_blood_of_heroes_is_picked_up_in_the_plaguelands(real):
    assert lines(real, "Blood of Heroes")[1] == ["Picked up from the ground in Western Plaguelands, Eastern Plaguelands"]


def test_every_seller_and_every_price_has_a_reader(real):
    """No creature page and no item page fails or shows an empty price, whatever fields it carries."""
    d, here = real.ns.Data, state(real)
    for npc, _ in d.npcSells.items():
        assert all(r.price != "" for r in real.ns.EntityView.Npc(npc, here).sells.values())
    for i, _ in d.sources.items():
        assert real.ns.EntityView.Item(i, here).price != ""
