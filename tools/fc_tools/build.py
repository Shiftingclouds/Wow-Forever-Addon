"""Build the ForeverCompendium_Data addon (or the small test fixture) from the game tables,
ForeverDB and What's Training.

    python -m fc_tools.build [--build <version>] [--offline]
    python -m fc_tools.build --fixture tests/fixtures/data_small.lua --spells 2331,2329,...
"""
import argparse
import datetime
import json
import re
import shutil
import sys
import time
from collections import Counter
from pathlib import Path

from fc_tools import areas, dungeons, farms, foreverdb, itemsources, luaout, measure, quests, travel, wago, whatstraining, zones
from fc_tools.nodes import Nodes, world_map
from fc_tools.recipes import PROFESSIONS, Recipe, build_ranks, build_recipes, build_trainers
from fc_tools.sources import MAX_BEST, Places, _npc_entry, build_sources, self_check, unlisted_nodes

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_BUILD = "1.60.1.71542"
INTERFACE = "16001"
WAGO_CACHE = ROOT / ".cache" / "wago"
FDB_CACHE = ROOT / ".cache" / "foreverdb"
EXTRA_CACHE = ROOT / ".cache" / "foreverdb_full.json"
OUT_DIR = ROOT / "ForeverCompendium_Data"
CONTENT = ROOT / "content"
WT_LICENSE = ROOT / "vendor" / "whats-training" / "LICENSE"
FDR_DIR = ROOT / "vendor" / "forever-dungeon-routes"   # Forever Dungeon Routes data files, GPL-3.0-or-later
OPENMAP_DIR = ROOT / "vendor" / "openmap"               # OpenMap's places table (transports, entrances), MIT
MAX_FILE_BYTES = 3_500_000  # a data file that would grow past this continues in <name>_2.lua, ...
# file -> the FCData tables it holds, in load order
FILES = {
    "Meta.lua": ("meta", "professions", "gather", "pathOverrides"),
    "Recipes.lua": ("recipes", "byProfession", "byProduct", "usedIn", "specs", "factions", "ranks",
                    "specTrainers"),
    "Items.lua": ("items",),
    "Sources.lua": ("sources",),
    "Places.lua": ("npcs", "objs", "maps", "trainers", "npcDrops", "npcLoots", "npcSkins", "npcSells",
                   "npcTrains", "mapGather", "mapNpcs"),
    "Dungeons.lua": ("dungeons", "dungeonByInstance"),
    "Travel.lua": ("taxi", "taxiPaths", "travelLinks"),
    "Farms.lua": ("farms",),
    "Nodes.lua": ("nodeKinds", "nodes"),
    "Quests.lua": ("quests", "questHubs", "questGear", "questPar"),
}


def _json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _date_of(path: Path) -> str:
    return datetime.date.fromtimestamp(path.stat().st_mtime).isoformat()


def load_inputs(build: str, offline: bool) -> dict:
    tables = {}
    for name in wago.TABLES:
        path = WAGO_CACHE / build / f"{name}.csv"
        if not path.exists():
            if offline:
                raise SystemExit(f"--offline: {path} is not cached")
            path = wago.fetch_table(name, build, WAGO_CACHE)
        tables[name] = wago.read_table(path)
    if offline:
        missing = [n for n in foreverdb.FILES if not (FDB_CACHE / n).exists()]
        if missing or not foreverdb.licence_files(FDB_CACHE):
            raise SystemExit(f"--offline: ForeverDB is not fully cached in {FDB_CACHE}")
        fdb_dir = FDB_CACHE
    else:
        fdb_dir = foreverdb.fetch(FDB_CACHE)
    fixes = {int(k): int(v) for k, v in _json(CONTENT / "learn_ranks.json").items()}
    taught, people = whatstraining.load_sources()
    db = foreverdb.load(fdb_dir)
    if offline and not EXTRA_CACHE.exists():
        raise SystemExit(f"--offline: the quest texts are not cached in {EXTRA_CACHE}")
    extra = foreverdb.fetch_extra(EXTRA_CACHE)
    zones.add_missing(db, tables["UiMapAssignment"], _json(CONTENT / "zone_levels.json"))
    return {"build": build, "tables": tables, "db": db, "fdb_dir": fdb_dir,
            "extra": extra, "wt": whatstraining.load(), "taught": taught, "people": people, "fixes": fixes,
            "trainers": _json(CONTENT / "trainers.json"),
            "gathering": _json(CONTENT / "gathering.json"),
            "facts": load_facts(),
            "path_overrides": _json(CONTENT / "path_overrides.json")}


def load_facts(path: Path = CONTENT / "corrections.json") -> dict:
    """The facts about items and creatures entered by hand, each with its reason in the file."""
    raw = _json(path)
    return {"currencies": {name: entry["sellers"] for name, entry in raw["currencies"].items()},
            "sellers": {int(e["item"]): [int(e["npc"])] for e in raw["sellers"]},
            "levels": {int(e["npc"]): [e["min"], e["max"]] for e in raw["levels"]},
            "standing": {int(e["npc"]): {k: e[k] for k in ("needs", "side") if k in e} for e in raw["standing"]},
            "notes": {int(e["item"]): e["text"] for e in raw["notes"]},
            "closed": raw["closed"],
            "fished": [int(i) for i in raw["fished"]["items"]]}


def favor_prices(records: dict[int, Recipe]) -> dict[int, int]:
    """Recipe item -> its price in Merchant's Favor, for the recipes that name one."""
    return {item: r.favor for r in records.values() if r.favor for item in r.recipe_items}


def _rep_record(rep: list[tuple[int, int]], db: dict) -> dict | None:
    """The standing a recipe asks for: {faction, level, side}, and in `alt` a second faction that
    will do as well. `side` marks a faction only that side can earn, from ForeverDB's rfaci."""
    out = None
    for faction, level in reversed(rep):
        serves = (db.get("rfaci", {}).get(faction) or [None])[0]
        out = {"faction": faction, "level": level, "side": {"a": "A", "h": "H"}.get(serves),
               "alt": out}
        out = {k: v for k, v in out.items() if v is not None}
    return out


# What's Training still has the area number Blackrock Depths had before Forever.
AREA_NOW = {1585: 17803}


def _place_name(area: int | None, dungeon_records: dict, maps: dict) -> str | None:
    """The name of the dungeon or zone with this area number. A dungeon's wings share one name
    ("Dire Maul: East")."""
    area = AREA_NOW.get(area, area)
    names = {re.split(r":| - | \(", d["name"])[0].strip()
             for d in dungeon_records.values() if area and d.get("area") == area}
    names = names or {m["name"] for m in maps.values() if area and m.get("area") == area}
    return names.pop() if len(names) == 1 else None


def _recipe_record(r: Recipe, db: dict, dungeon_records: dict, maps: dict) -> dict:
    return {"name": r.name, "skillLine": r.skill_line, "yellow": r.yellow, "grey": r.grey,
            "learn": r.learn, "learnSrc": r.learn_src, "how": r.how, "trainCost": r.train_cost,
            "makes": r.makes, "makesCount": r.makes_count, "enchant": True if r.enchant else None,
            "mats": [v for pair in r.mats for v in pair], "recipeItems": r.recipe_items or None,
            "trainers": r.trainers or None, "spec": r.spec, "rep": _rep_record(r.rep, db),
            "favor": r.favor, "side": r.side, "fromSide": r.from_side or None,
            "noSkill": r.no_skill or None, "unlisted": r.unlisted or None,
            "low": r.low, "high": r.high, "place": r.place, "cooldown": r.cooldown,
            "from": r.found or None, "fromPlace": _place_name(r.found_area, dungeon_records, maps),
            "quest": (db.get("quest", {}).get(r.needs_quest) or [None])[0]}


# What the title of someone who teaches or works in a profession has in it ("Expert Alchemist",
# "Alchemy Trainer"). "Physician", "Chef" and the like name none and say nothing.
TITLES = {171: ("alchem",), 164: ("blacksmith",), 333: ("enchant",), 202: ("engineer",), 165: ("leather",),
          197: ("tailor",), 185: ("cook",), 129: ("first aid",), 182: ("herbal",), 186: ("mining", "miner"),
          393: ("skinn",), 356: ("fish",)}


def drop_other_trades(records: dict[int, Recipe], db: dict) -> None:
    """Take out of a recipe's trainers whoever has the title of another profession: What's Training
    lists two mining trainers for the transmutes of iron and mithril. A recipe with nobody left is
    not learned from a trainer, so that way to learn it goes too, and its price."""
    for r in records.values():
        kept = []
        for npc in r.trainers:
            row = db.get("npc", {}).get(npc) or ()
            title = (row[1] or "").lower() if len(row) > 1 else ""
            named = {line for line, words in TITLES.items() if any(w in title for w in words)}
            if not named or r.skill_line in named:
                kept.append(npc)
        if r.trainers and not kept:
            r.how = [way for way in r.how or () if way != "trainer"] or None
            r.unlisted = r.how is None
            r.train_cost = None
        r.trainers = kept


def add_standing(npcs: dict, standing: dict[int, dict]) -> None:
    """Mark the people whose faction starts hostile (content/corrections.json, "standing"): `needs`
    names the faction whose standing one must earn first, `side` the only side it deals with."""
    for npc, marks in standing.items():
        if npc in npcs:
            npcs[npc].update(marks)


def _add_teachers(npcs: dict, records: dict[int, Recipe], people: dict[int, dict],
                  dungeon_records: dict, db: dict) -> None:
    """A creature who teaches a recipe inside a dungeon has no spot on a zone map, so ForeverDB's
    places leave them out. They get a record that names the dungeon instead."""
    for npc in {n for r in records.values() for n in r.trainers}:
        person = people.get(npc)
        if person is None or npcs.get(npc, {}).get("spots"):
            continue
        row = _npc_entry(db.get("npc", {}).get(npc), db.get("nfac", {}).get(npc))
        entry = npcs.setdefault(npc, {"name": person["name"], **{k: v for k, v in row.items() if v}})
        inside = [k for k, d in dungeon_records.items() if d.get("area") == person.get("area", -1)]
        if len(inside) == 1:
            entry["dungeon"] = inside[0]


def _node_names(gathering: dict) -> dict[str, int]:
    """Every gathering node of content/gathering.json: {name: skill needed}."""
    return {n["name"]: n["skill"] for line, nodes in gathering.items() if line.isdigit() for n in nodes}


def _gather(gathering: dict, db: dict, nodes: Nodes | None = None) -> tuple[dict, list[str]]:
    """The nodes of each gathering profession as the pack holds them, and the names ForeverDB does
    not know. `zones`: where the node itself grows, most places first, left out when no place is
    recorded. `grey`: the skill from which a node that differs from the usual rule gives nothing."""
    known = {row[0] for row in db.get("obj", {}).values() if row}
    out, dropped = {}, []
    for line, rows in gathering.items():
        if not line.isdigit():
            continue  # the "label" entry
        kept = [dict(n) for n in rows if n["name"] in known]
        for n in kept:
            grows = [m for m, _ in nodes.zones(n["name"])[:MAX_BEST]] if nodes else []
            if grows:
                n["zones"] = grows
        dropped += [f"{line}: {n['name']}" for n in rows if n["name"] not in known]
        out[int(line)] = kept
    return out, dropped


# What an enchanter can disenchant: armour and weapons of uncommon, rare or epic quality.
# Slots are ItemSparse.InventoryType; shirts (4), bags (18), tabards (19), ammunition (24) and
# quivers (27) are left out, and so is what the game flags as not to be disenchanted
# (ItemSparse.Flags_0: nine crafted wands, and the PvP rank gear).
DISENCHANT_QUALITIES = {2, 3, 4}
DISENCHANT_SLOTS = {1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 20, 21, 22, 23, 25, 26, 28}
NO_DISENCHANT_FLAG = 0x8000

# Names the game's makers gave their own test, removed and never finished items. Capitals and
# places matter: Old Blunderbuss, Gloves of Old and High Test Eternium Fishing Line are real.
PLACEHOLDER_NAME = re.compile(
    r"^(?:Monster - |Deprecated |Unused |DNT |QA(?=[A-Z ])|(?:Level \d+ |Fast |\d+%? )?Test )"
    r"|\[PH\]|[\[(]DNT[\])]|\(old2?\)|\([Tt]est\)|\(Deprecated\)"
    r"|DEPRECATED|UNUSED|TEST|(?<![A-Z])OLD")
# What the game's files call an item whose name they no longer hold, and what players read instead.
GONE_NAME, GONE_WORDS = "DEPRECATED ITEM", "Removed item"


def _number(row, column) -> int:
    """An integer column of a table row; 0 when the row or the column is missing or empty."""
    value = row.get(column) if row else None
    try:
        return int(value) if value not in (None, "") else 0
    except ValueError:
        return 0


def assemble_items(db: dict, sparse: dict | None = None, extra=(), skipped: list | None = None,
                   all_items: bool = True) -> dict[int, dict]:
    """Every item in ForeverDB's `item` table plus the `extra` ids (recipe materials, products and
    recipe items): {id: {name, quality, req, sell, de, hidden}}. The name comes from the game table ItemSparse first,
    else ForeverDB; an item with no name in either is left out and appended to `skipped`.
    With `all_items` False only the `extra` ids are considered (the test fixture)."""
    sparse = sparse or {}
    fdb_items = db.get("item", {})
    items = {}
    for item in sorted((set(fdb_items) if all_items else set()) | set(extra)):
        row, fdb = sparse.get(item), fdb_items.get(item)
        name = (row["Display_lang"] if row and row["Display_lang"] else None) or             (fdb[0] if fdb and fdb[0] else None)
        if not name:
            if skipped is not None:
                skipped.append(item)
            continue
        quality = int(row["OverallQualityID"]) if row and row["OverallQualityID"] != "" else             (fdb[1] if fdb and len(fdb) > 1 else None)
        req = fdb[2] if fdb and len(fdb) > 2 and isinstance(fdb[2], int) and fdb[2] > 0 else None
        record = {"name": name, "quality": quality, **({"req": req} if req else {})}
        sell = _number(row, "SellPrice")
        if sell > 0:
            record["sell"] = sell          # copper a vendor pays for one
        if quality in DISENCHANT_QUALITIES and _number(row, "InventoryType") in DISENCHANT_SLOTS \
                and not _number(row, "Flags_0") & NO_DISENCHANT_FLAG:
            record["de"] = True            # armour or a weapon of uncommon quality or better
        if PLACEHOLDER_NAME.search(name):
            record["hidden"] = True        # search leaves it out
        items[item] = record
    return items


def assemble(inputs: dict, records: dict[int, Recipe], full: bool = True) -> dict:
    """The whole pack, as {table name: value}, for the given recipes. `full` adds every item and
    creature ForeverDB knows; False keeps to what the recipes reference (the test fixture)."""
    db, tables = inputs["db"], inputs["tables"]
    sparse = {int(r["ID"]): r for r in tables["ItemSparse"]}
    drop_other_trades(records, db)

    by_profession: dict[int, list[int]] = {}
    by_product: dict[int, list[int]] = {}
    used_in: dict[int, list[int]] = {}
    for spell, r in sorted(records.items()):
        by_profession.setdefault(r.skill_line, []).append(spell)
        # a recipe that uses up what it makes (The Mortar: Reloaded refills a Goblin Mortar) is no
        # way to get that item
        if r.makes and r.makes not in {item for item, _ in r.mats}:
            by_product.setdefault(r.makes, []).append(spell)
        for item, _ in r.mats:
            if spell not in used_in.setdefault(item, []):
                used_in[item].append(spell)
    for spells in by_profession.values():
        spells.sort(key=lambda s: (records[s].yellow, records[s].name, s))

    mats = {item for r in records.values() for item, _ in r.mats}
    recipe_items = {i for r in records.values() for i in r.recipe_items}
    products = {r.makes for r in records.values() if r.makes}
    skipped: list[int] = []
    items = assemble_items(db, sparse, mats | recipe_items | products, skipped, all_items=full)
    for item in (mats | products) & items.keys():
        if _number(sparse.get(item), "Bonding") in (1, 4, 5):
            items[item]["bound"] = True
        items[item].pop("hidden", None)   # a recipe needs or makes it, whatever its name says
        if items[item]["name"] == GONE_NAME:
            items[item].update(name=GONE_WORDS, gone=True)
    buy_prices = {i: (int(r["BuyPrice"] or 0), int(r["VendorStackCount"] or 0))
                  for i, r in sparse.items()}
    line_of = {int(r["Spell"]): int(r["SkillLine"]) for r in tables["SkillLineAbility"]}
    listed = db.get("spf", {}).get("ProfessionTrainers", {})
    trainers, spec_trainers, teachers = build_trainers(listed, line_of, inputs["wt"],
                                                       inputs["taught"], inputs["trainers"])
    places = build_sources(db, set(items) if full else mats | recipe_items, buy_prices,
                           _node_names(inputs["gathering"]), {i: v["name"] for i, v in items.items()},
                           all_creatures=full, teachers=teachers, favor=favor_prices(records),
                           quest_items={i for i, r in sparse.items() if _number(r, "Bonding") == 4},
                           facts=inputs.get("facts"))
    places["trainers"] = trainers
    nodes = _node_names(inputs["gathering"])
    growing = Nodes(db, Places(db), nodes)
    gather, _ = _gather(inputs["gathering"], db, growing)
    overrides = {int(k): v for k, v in inputs["path_overrides"].items()}
    meta = {"build": inputs["build"], "built": datetime.date.today().isoformat(),
            "foreverdb": db.get("meta", {}).get("hash"),
            "farmDate": db.get("meta", {}).get("build")}
    guide = _dungeons(full, inputs["build"])
    _areas(inputs["build"], places["maps"], guide["dungeons"])
    _add_teachers(places["npcs"], records, inputs["people"], guide["dungeons"], db)
    add_standing(places["npcs"], (inputs.get("facts") or {}).get("standing", {}))
    spell_names = {int(r["ID"]): r["Name_lang"] for r in tables["SpellName"]}
    specs = {r.spec for r in records.values() if r.spec} | set(spec_trainers)
    factions = {f for r in records.values() for f, _ in r.rep}
    return {"meta": meta,
            "professions": {line: {"name": n, "kind": k} for line, (n, k) in PROFESSIONS.items()},
            "recipes": {s: _recipe_record(r, db, guide["dungeons"], places["maps"])
                        for s, r in records.items()},
            "specs": {s: spell_names[s] for s in sorted(specs)},
            "factions": {f: db["rfac"][f] for f in sorted(factions) if f in db.get("rfac", {})},
            "ranks": build_ranks(tables, inputs["wt"], inputs["taught"], listed),
            "specTrainers": spec_trainers,
            "byProfession": by_profession, "byProduct": by_product, "usedIn": used_in,
            "items": items, "gather": gather, "pathOverrides": overrides, **places,
            "farms": farms.build(db, places, {i for i in mats if i in items and not items[i].get("bound")}, nodes),
            **(world_map(growing) if full else {}),
            **_quests(inputs, sparse, full),
            **guide,
            **_travel(inputs["build"], db),
            "_nameless_items": skipped}


def _quests(inputs: dict, sparse: dict, full: bool) -> dict:
    """The Leveling page's tables. The game table Item (what kind of thing a reward is) is read from the
    download cache, fetched like AreaTable:
        curl -L -o .cache/wago/<build>/Item.csv "https://wago.tools/db2/Item/csv?version=<build>"
    Without it the page names rewards but cannot tell who can wear them."""
    if not full:
        return {"quests": {}, "questHubs": {}, "questGear": {}, "questPar": {}}
    table = WAGO_CACHE / inputs["build"] / "Item.csv"
    if not table.exists():
        print(f"No Item.csv in {table.parent}: quest rewards get no kind.")
    kinds = {int(r["ID"]): r for r in wago.read_table(table)} if table.exists() else {}
    return quests.build(inputs["db"], Places(inputs["db"]), inputs["extra"], sparse, kinds)


def _areas(build: str, maps: dict, dungeon_records: dict) -> None:
    """Give zones and dungeons the game's area number, which is their number on Wowhead. The
    two game tables (UiMapAssignment, AreaTable) are read from the download cache; fetch them
    with curl when they are missing, as for the travel tables:
        curl -L -o .cache/wago/<build>/AreaTable.csv "https://wago.tools/db2/AreaTable/csv?version=<build>"
    Without them the pages keep a Wowhead search by name."""
    assigned, table = (WAGO_CACHE / build / f"{name}.csv" for name in ("UiMapAssignment", "AreaTable"))
    if not (assigned.exists() and table.exists()):
        print(f"No UiMapAssignment.csv / AreaTable.csv in {WAGO_CACHE / build}: zones and dungeons "
              "get no area number.")
        return
    instances = WAGO_CACHE / build / "Map.csv"
    areas.add(maps, dungeon_records, wago.read_table(assigned), wago.read_table(table),
              wago.read_table(instances) if instances.exists() else ())


def _travel(build: str, db: dict) -> dict:
    """Flight points, their connections, and the boats, zeppelins and skyships. The two game tables
    (TaxiNodes, TaxiPath) are read from the download cache; fetch them with curl when they are
    missing (wago.tools refuses Python's own downloader):
        curl -L -o .cache/wago/<build>/TaxiNodes.csv "https://wago.tools/db2/TaxiNodes/csv?version=<build>"
    Boats, zeppelins and skyships come from OpenMap's data (MIT), kept in vendor/openmap; the tram
    and the portal to Darnassus are entered by hand in travel.py. UiMapAssignment, the table
    _areas reads too, places the ones in the zones that are new in Forever on their maps.
    Without the tables the pack has no travel data and pages fall back to a heading and a distance."""
    nodes, paths = (WAGO_CACHE / build / f"{name}.csv" for name in ("TaxiNodes", "TaxiPath"))
    if not (nodes.exists() and paths.exists()):
        print(f"No TaxiNodes.csv / TaxiPath.csv in {WAGO_CACHE / build}: the pack gets no travel data.")
        return {"taxi": {}, "taxiPaths": {}, "travelLinks": {}}
    assigned = WAGO_CACHE / build / "UiMapAssignment.csv"
    zones = travel.Zones(Places(db), wago.read_table(assigned) if assigned.exists() else [])
    return travel.assemble(wago.read_table(nodes), wago.read_table(paths),
                           travel.read_transports(OPENMAP_DIR / "Places.lua") + travel.BY_HAND, zones)


def _dungeons(full: bool, build: str) -> dict:
    """The dungeon guide's tables, from the vendored Forever Dungeon Routes data and
    content/dungeons.json; the test fixture carries one dungeon. The levels the Group Finder
    suggests come from its table in the download cache, fetched like AreaTable:
        curl -L -o .cache/wago/<build>/GroupFinderActivity.csv "https://wago.tools/db2/GroupFinderActivity/csv?version=<build>"
    """
    finder = WAGO_CACHE / build / "GroupFinderActivity.csv"
    if not finder.exists():
        print(f"No GroupFinderActivity.csv in {WAGO_CACHE / build}: dungeons get no suggested levels.")
    built = dungeons.assemble(FDR_DIR, only=None if full else {"deadmines"},
                              activities=wago.read_table(finder) if finder.exists() else ())
    return {"dungeons": built, "dungeonByInstance": dungeons.by_instance(built)}


def write_addon(pack: dict, inputs: dict, out_dir: Path = OUT_DIR) -> dict[str, int]:
    """Write the data addon; returns {file name: size}. A file that grows past MAX_FILE_BYTES
    continues in numbered files, all named in the .toc in order."""
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    build = inputs["build"]
    lua_files = []
    for name, keys in FILES.items():
        written = luaout.write_pack(out_dir / name, build, {k: pack[k] for k in keys},
                                    max_bytes=MAX_FILE_BYTES)
        lua_files += [p.name for p in written]
    toc = [f"## Interface: {INTERFACE}", "## Title: Forever Compendium Data",
           "## Notes: Recipe and where-to-get-it data for Forever Compendium. Loaded on demand.",
           f"## Version: {build}", "## LoadOnDemand: 1",
           "## X-License: GPL-3.0; data sources and their licences in the LICENSE-*.txt files",
           "", *lua_files]
    (out_dir / "ForeverCompendium_Data.toc").write_text("\n".join(toc) + "\n", encoding="utf-8",
                                                        newline="\n")
    for lic in foreverdb.licence_files(inputs["fdb_dir"]):
        shutil.copyfile(lic, out_dir / lic.name)
    shutil.copyfile(WT_LICENSE, out_dir / "LICENSE-WhatsTraining.txt")
    shutil.copyfile(FDR_DIR / "LICENSE.txt", out_dir / "LICENSE-ForeverDungeonRoutes.txt")
    shutil.copyfile(OPENMAP_DIR / "LICENSE.txt", out_dir / "LICENSE-OpenMap.txt")
    return {p.name: p.stat().st_size for p in sorted(out_dir.iterdir())}


def write_sources_json(inputs: dict, path: Path = CONTENT / "sources.json") -> None:
    build, meta = inputs["build"], inputs["db"].get("meta", {})
    wago_files = [WAGO_CACHE / build / f"{n}.csv" for n in wago.TABLES]
    wt_files = [p for d in (whatstraining.DEFAULT_DIR, whatstraining.SOURCES_DIR)
                for p in sorted((ROOT / d).glob("*.lua"))]
    entries = [
        {"name": "wago.tools game tables", "address": "https://wago.tools/db2",
         "licence": "Blizzard Entertainment game data (World of Warcraft: Forever client tables)",
         "feeds": "recipes, skill thresholds, reagents, products, recipe items, item names "
                  "and quality, where a recipe is made and how long it cools down", "build": build, "tables": wago.TABLES,
         "fetched": min(_date_of(p) for p in wago_files)},
        {"name": "ForeverDB", "address": "https://github.com/foreverfraddons/forever-db",
         "licence": "GPL-3.0; its data sources and their licences are listed in "
                    "LICENSE-DATA.txt (shipped in ForeverCompendium_Data)",
         "feeds": "vendors and prices, drops, skinning, gathering nodes, world drops, quests and their "
                  "rewards, containers, events, disenchanting, NPC and "
                  "object names and places, profession trainers, maps and level ranges, item "
                  "names and quality where the game tables lack them, farm sites and recent loot reports",
         "version": meta.get("build"), "hash": meta.get("hash"),
         "fetched": _date_of(inputs["fdb_dir"] / foreverdb.FILES[0])},
        {"name": "What's Training", "address": "vendor/whats-training (copied from the installed "
         "addon, Interface\\AddOns\\WhatsTraining\\Crafting\\Recipes\\Camelot, and its companion "
         "addon Interface\\AddOns\\WhatsTraining_RecipeSources\\Camelot)",
         "licence": "MIT (vendor/whats-training/LICENSE, shipped as LICENSE-WhatsTraining.txt)",
         "feeds": "skill needed to learn a recipe, how it is learned, trainer cost, specialisation, "
                  "reputation, Merchant's Favor and side; from WhatsTraining_RecipeSources the "
                  "trainers of each recipe and rank, and the chests and packages recipes come from",
         "version": whatstraining.version(), "fetched": min(_date_of(p) for p in wt_files)},
        {"name": "Levels of the zones Forever added", "address": "content/zone_levels.json",
         "licence": "hand-entered facts",
         "feeds": "the level ranges of Mount Hyjal, Zephras Isle and Shen'dralas, which ForeverDB "
                  "does not have; their place in the world is from the game table UiMapAssignment"},
        {"name": "Forever Dungeon Routes", "address": "vendor/forever-dungeon-routes (seven data "
         "files of the installed addon; no pictures and no hand-drawn maps)",
         "licence": "GPL-3.0-or-later, copyright 2026 Checkov23 (vendor/forever-dungeon-routes/"
                    "LICENSE.txt, shipped as LICENSE-ForeverDungeonRoutes.txt)",
         "feeds": "dungeon routes, boss order and places, notes, rooms, floors, entrances and the "
                  "file numbers of the game's minimap pictures", "version": "1.7.3"},
        {"name": "Flight points", "address": "https://wago.tools/db2 (TaxiNodes, TaxiPath)",
         "licence": "Blizzard Entertainment game data (World of Warcraft: Forever client tables)",
         "feeds": "flight masters' places and which flight points connect", "build": build},
        {"name": "OpenMap", "address": "vendor/openmap (its places table, made from the game's tables)",
         "licence": "MIT (vendor/openmap/LICENSE.txt, shipped as LICENSE-OpenMap.txt)",
         "feeds": "boats, zeppelins and skyships with their docks, and some dungeon entrances"},
        {"name": "Group Finder levels", "address": "https://wago.tools/db2/GroupFinderActivity",
         "licence": "Blizzard Entertainment game data (World of Warcraft: Forever client tables)",
         "feeds": "the levels suggested for each dungeon", "build": build},
        {"name": "Dungeon additions", "address": "content/dungeons.json",
         "licence": "hand-entered facts",
         "feeds": "summoned and rare bosses, notes on entrances and reworded tips"},
        {"name": "Gathering skill table", "address": "content/gathering.json",
         "licence": "hand-entered facts (the Classic-era skill each node needs)",
         "feeds": "the skill needed to gather each herb, ore vein and other node (Classic values)",
         "note": "Classic-era values entered by hand; on 2026-12-21, 48 of them equalled the node "
                 "skill ForeverDB reads from the locks of build 1.60.1.71542, and the game's Lock "
                 "table asks for mining 300 at a Heavy Thorium Vein. Ooze Covered Iron Deposit, "
                 "Small Obsidian Chunk and Large Obsidian Chunk have no value there and are "
                 "labelled \"from Classic, not rechecked\"; Demonsage, Marefoil and the three "
                 "starter nodes are labelled \"from Forever guides\""},
        {"name": "Corrections entered by hand", "address": "content/corrections.json",
         "licence": "hand-entered facts, each with its source in the file",
         "feeds": "which sellers take another currency than gold, sellers and levels from "
                  "Blizzard's hotfix notes that ForeverDB lacks, which fish are caught by fishing, "
                  "notes on where a few items come from, which raids are not open yet, "
                  "who belongs to a faction that starts hostile"},
    ]
    path.write_text(json.dumps(entries, indent=2) + "\n", encoding="utf-8", newline="\n")


def write_report(pack: dict, recipe_report: list[str], inputs: dict, sizes: dict[str, int],
                 path: Path = ROOT / "build" / "report.md", measurement: dict | None = None,
                 seconds: float | None = None) -> str:
    recipes, npcs = pack["recipes"], pack["npcs"]
    lines = ["# Data build report", "", f"Game build {inputs['build']}, ForeverDB "
             f"{pack['meta']['foreverdb']}, built {pack['meta']['built']}.", "",
             f"## Recipes per profession ({len(recipes)} in all)", ""]
    for line, (name, _) in PROFESSIONS.items():
        lines.append(f"- {name} ({line}): {len(pack['byProfession'].get(line, []))}")
    dropped = [r for r in recipe_report if r.startswith("unreleased:")]
    lines += ["", f"## Dropped recipes ({len(dropped)})", "",
              "Dropped because a reagent or the product has no name in ItemSparse or ForeverDB:", ""]
    lines += [f"- {r}" for r in dropped] or ["- none"]
    line_of = {int(r["Spell"]): int(r["SkillLine"]) for r in inputs["tables"]["SkillLineAbility"]
               if r["SkillLine"].isdigit() and int(r["SkillLine"]) in PROFESSIONS}
    by_line = Counter(line_of.get(int(r.split()[1]), 0) for r in dropped)
    lines += ["", "Dropped per profession (the profession is that of the recipe's spell):", ""]
    lines += [f"- {name} ({line}): {by_line.get(line, 0)}" for line, (name, _) in PROFESSIONS.items()]
    lines += [f"- not known: {by_line.get(0, 0)}"] if by_line.get(0) else []
    others = [r for r in recipe_report if not r.startswith("unreleased:")]
    lines += ["", f"## Other recipe notes ({len(others)})", ""] + ([f"- {r}" for r in others]
                                                                   or ["- none"])
    no_learn = {line: sorted(s for s in pack["byProfession"].get(line, [])
                             if recipes[s]["learn"] is None) for line in PROFESSIONS}
    lines += ["", f"## Recipes with no learning skill ({sum(map(len, no_learn.values()))})", ""]
    for line, spells in no_learn.items():
        lines.append(f"- {PROFESSIONS[line][0]}: {len(spells)}"
                     + (f" ({', '.join(f'{s} {recipes[s]['name']}' for s in spells)})"
                        if spells else ""))
    vendor_ids = sorted({v["npc"] for s in pack["sources"].values() for v in s.get("vendors", [])})
    spotless = [n for n in vendor_ids if not npcs.get(n, {}).get("spots")]
    lines += ["", f"## Vendors with no map spot ({len(spotless)} of {len(vendor_ids)})", ""]
    lines += [f"- {n} {npcs.get(n, {}).get('name') or '(no name)'}" for n in spotless] or ["- none"]
    sold = [s for s in pack["sources"].values() if s.get("vendors")]
    priced = sum(1 for s in sold if "vendorPrice" in s)
    lines += ["", "## Vendor prices from the game table", "",
              f"{len(sold)} vendor-sold items: {priced} with a vendorPrice, "
              f"{len(sold) - priced} without (BuyPrice 0 or not in ItemSparse)."]
    currencies = Counter(s["currency"] for s in pack["sources"].values() if "currency" in s)
    lines += ["", "## Items not bought with gold", ""]
    lines += [f"- {name}: {n}" for name, n in currencies.most_common()] or ["- none"]
    reasons = Counter(e["why"] for s in pack["sources"].values() for e in s.get("special", ())
                      if e.get("occasional"))
    lines += ["", "## Sellers who are not always there (items they sell)", ""]
    lines += [f"- {why}: {n}" for why, n in reasons.most_common()] or ["- none"]
    shut = {n: r["closed"] for n, r in npcs.items() if r.get("closed")}
    looted = [n for n in shut if itemsources.loots(inputs["db"], f"c{n}")]
    lines += ["", f"## Creatures of raids that are not open yet ({len(shut)})", ""]
    lines += [f"- {raid}: {n}" for raid, n in Counter(shut.values()).most_common()] or ["- none"]
    if looted:
        lines += [f"- LOOTED IN FOREVER: {', '.join(map(str, looted))}. The raid has opened, or the creature "
                  "stands elsewhere too: see \"closed\" in content/corrections.json."]
    passed, total = self_check(inputs["db"])
    lines += ["", "## Conversion self-check", "",
              f"{passed} of {total} NPCs with both spm and spw ({100 * passed / total:.1f}%) have "
              f"a converted spw point on the same map within 0.03 of an spm point."]
    unlisted = unlisted_nodes(inputs["db"], _node_names(inputs["gathering"]))
    lines += ["", f"## Objects not in gathering.json giving an item at 50% or more ({len(unlisted)})",
              "", "Left out of the pack (chests, crates, quest objects, or nodes to add by hand):",
              ""]
    lines += [f"- {o} {name or '(no name)'}: items {', '.join(map(str, items))}"
              for o, name, items in unlisted] or ["- none"]
    _, gone = _gather(inputs["gathering"], inputs["db"])
    lines += ["", f"## Gathering nodes dropped ({len(gone)})", ""] + ([f"- {g}" for g in gone]
                                                                      or ["- none"])
    new = ("npcDrops", "npcSkins", "npcSells", "npcTrains", "mapGather", "mapNpcs")
    ranks = Counter(n.get("rank", 0) for n in npcs.values())
    lines += ["", "## Creature and zone tables", ""]
    lines += [f"- {t}: {len(pack[t])}" for t in new]
    lines += [f"- npcs with a level range: {sum(1 for n in npcs.values() if 'min' in n)} "
              f"of {len(npcs)}", f"- npcs with a subtitle: {sum(1 for n in npcs.values() if 'sub' in n)}",
              f"- maps with a rect: {sum(1 for m in pack['maps'].values() if 'rect' in m)} "
              f"of {len(pack['maps'])}",
              "- npc rank counts (0 = normal, not written): "
              + ", ".join(f"{r}: {c}" for r, c in sorted(ranks.items()))]
    counted = ("items", "sources", "npcs", "objs", "maps", "trainers", "npcDrops", "npcLoots", "npcSkins",
               "npcSells", "npcTrains", "mapGather", "mapNpcs")
    lines += ["", "## Table counts", ""] + [f"- {t}: {len(pack[t]):,}" for t in counted]
    lines += [f"- items left out for having no name in ItemSparse or ForeverDB: "
              f"{len(pack.get('_nameless_items', [])):,}"]
    lua_sizes = {n: b for n, b in sizes.items() if n.endswith(".lua")}
    lines += ["", "## Files", ""] + [f"- {n}: {b:,} bytes" for n, b in sizes.items()]
    lines += [f"- total of the Lua data files: {sum(lua_sizes.values()):,} bytes"]
    if seconds is not None:
        lines += ["", "## Build run time", "", f"- {seconds:.1f} s"]
    if measurement:
        lines += ["", "## Measurement (loaded in lupa.lua51)", ""] + measure.lines(measurement)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "\n".join(lines) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")
    return text


def other_checkout(here: Path) -> Path | None:
    """The project folder `here` is in, when these tools belong to another one. Python finds the
    installed fc_tools before those of a second copy, and a build there would then write here."""
    for folder in (here, *here.parents):
        if (folder / "tools" / "fc_tools" / "build.py").is_file():
            return None if folder.resolve() == ROOT else folder
    return None


def main(argv=None) -> int:
    copy = other_checkout(Path.cwd())
    if copy:
        raise SystemExit(f"You are in {copy}, but these tools belong to {ROOT} and would write "
                         f"there. Set PYTHONPATH to {copy / 'tools'} first.")
    ap = argparse.ArgumentParser(prog="python -m fc_tools.build")
    ap.add_argument("--build", default=DEFAULT_BUILD, help="game build of the tables")
    ap.add_argument("--offline", action="store_true", help="use cached downloads only")
    ap.add_argument("--refresh-foreverdb", action="store_true", help="download and verify the latest farm data")
    ap.add_argument("--fixture", help="write a small pack to this path instead of the addon")
    ap.add_argument("--spells", help="comma-separated recipe spell IDs for --fixture")
    args = ap.parse_args(argv)
    if bool(args.fixture) != bool(args.spells):
        ap.error("--fixture and --spells go together")

    started = time.perf_counter()
    if args.refresh_foreverdb:
        if args.offline:
            ap.error("--refresh-foreverdb needs network access")
        foreverdb.fetch(FDB_CACHE, refresh=True)
        foreverdb.fetch_extra(EXTRA_CACHE, refresh=True)
    inputs = load_inputs(args.build, args.offline)
    records, recipe_report = build_recipes(inputs["tables"], inputs["wt"], inputs["fixes"],
                                           {i for i, r in inputs["db"].get("item", {}).items()
                                            if r and r[0]}, inputs.get("taught"))
    if args.fixture:
        spells = [int(s) for s in args.spells.split(",")]
        missing = [s for s in spells if s not in records]
        if missing:
            print(f"not in the built recipes: {missing}", file=sys.stderr)
            return 1
        pack = assemble(inputs, {s: records[s] for s in spells}, full=False)
        out = Path(args.fixture)
        out = out if out.is_absolute() else ROOT / out
        luaout.write_pack(out, args.build, {k: v for k, v in pack.items() if not k.startswith("_")},
                          note=" (test fixture: spells " + args.spells + ")")
        print(f"Wrote {out} ({out.stat().st_size:,} bytes)")
        return 0

    pack = assemble(inputs, records)
    sizes = write_addon(pack, inputs)
    write_sources_json(inputs)
    measurement = measure.measure(OUT_DIR)
    report = write_report(pack, recipe_report, inputs, sizes, measurement=measurement,
                          seconds=time.perf_counter() - started)
    problems = measure.over_limits(measurement)
    print(report.split("## Dropped")[0].rstrip())
    print(f"Wrote {OUT_DIR}, content/sources.json and build/report.md")
    if problems:
        print("LIMIT EXCEEDED, do not commit this data: " + "; ".join(problems), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
