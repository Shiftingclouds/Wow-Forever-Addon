"""Build the ForeverCompendium_Data addon (or the small test fixture) from the game tables,
ForeverDB and What's Training.

    python -m fc_tools.build [--build <version>] [--offline]
    python -m fc_tools.build --fixture tests/fixtures/data_small.lua --spells 2331,2329,...
"""
import argparse
import datetime
import json
import shutil
import sys
import time
from collections import Counter
from pathlib import Path

from fc_tools import areas, dungeons, farms, foreverdb, luaout, measure, travel, wago, whatstraining
from fc_tools.recipes import PROFESSIONS, Recipe, build_recipes
from fc_tools.sources import build_sources, self_check, unlisted_nodes

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_BUILD = "1.60.1.71139"
INTERFACE = "16001"
WAGO_CACHE = ROOT / ".cache" / "wago"
FDB_CACHE = ROOT / ".cache" / "foreverdb"
OUT_DIR = ROOT / "ForeverCompendium_Data"
CONTENT = ROOT / "content"
WT_LICENSE = ROOT / "vendor" / "whats-training" / "LICENSE"
FDR_DIR = ROOT / "vendor" / "forever-dungeon-routes"   # Forever Dungeon Routes data files, MIT
OPENMAP_DIR = ROOT / "vendor" / "openmap"               # OpenMap's places table (transports), MIT
MAX_FILE_BYTES = 3_500_000  # a data file that would grow past this continues in <name>_2.lua, ...
# file -> the FCData tables it holds, in load order
FILES = {
    "Meta.lua": ("meta", "professions", "gather", "pathOverrides"),
    "Recipes.lua": ("recipes", "byProfession", "byProduct", "usedIn"),
    "Items.lua": ("items",),
    "Sources.lua": ("sources",),
    "Places.lua": ("npcs", "objs", "maps", "trainers", "npcDrops", "npcSkins", "npcSells",
                   "npcTrains", "mapGather", "mapNpcs"),
    "Dungeons.lua": ("dungeons", "dungeonByInstance"),
    "Travel.lua": ("taxi", "taxiPaths", "travelLinks"),
    "Farms.lua": ("farms",),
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
    return {"build": build, "tables": tables, "db": foreverdb.load(fdb_dir), "fdb_dir": fdb_dir,
            "wt": whatstraining.load(), "fixes": fixes,
            "gathering": _json(CONTENT / "gathering.json"),
            "path_overrides": _json(CONTENT / "path_overrides.json")}


def _recipe_record(r: Recipe) -> dict:
    return {"name": r.name, "skillLine": r.skill_line, "yellow": r.yellow, "grey": r.grey,
            "learn": r.learn, "learnSrc": r.learn_src, "how": r.how, "trainCost": r.train_cost,
            "makes": r.makes, "makesCount": r.makes_count, "enchant": True if r.enchant else None,
            "mats": [v for pair in r.mats for v in pair], "recipeItems": r.recipe_items or None}


def _node_names(gathering: dict) -> set[str]:
    return {n["name"] for line, nodes in gathering.items() if line.isdigit() for n in nodes}


def _gather(gathering: dict, db: dict) -> tuple[dict, list[str]]:
    known = {row[0] for row in db.get("obj", {}).values() if row}
    out, dropped = {}, []
    for line, nodes in gathering.items():
        if not line.isdigit():
            continue  # the "label" entry
        kept = [{"name": n["name"], "skill": n["skill"]} for n in nodes if n["name"] in known]
        dropped += [f"{line}: {n['name']}" for n in nodes if n["name"] not in known]
        out[int(line)] = kept
    return out, dropped


# What an enchanter can disenchant: armour and weapons of uncommon, rare or epic quality.
# Slots are ItemSparse.InventoryType; shirts (4), bags (18), tabards (19), ammunition (24) and
# quivers (27) are left out. A few such items are flagged "cannot be disenchanted" in the game;
# that flag is not read, so the page says "can probably be disenchanted".
DISENCHANT_QUALITIES = {2, 3, 4}
DISENCHANT_SLOTS = {1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 20, 21, 22, 23, 25, 26, 28}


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
    recipe items): {id: {name, quality, req, sell, de}}. The name comes from the game table ItemSparse first,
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
        if quality in DISENCHANT_QUALITIES and _number(row, "InventoryType") in DISENCHANT_SLOTS:
            record["de"] = True            # armour or a weapon of uncommon quality or better
        items[item] = record
    return items


def assemble(inputs: dict, records: dict[int, Recipe], full: bool = True) -> dict:
    """The whole pack, as {table name: value}, for the given recipes. `full` adds every item and
    creature ForeverDB knows; False keeps to what the recipes reference (the test fixture)."""
    db, tables = inputs["db"], inputs["tables"]
    sparse = {int(r["ID"]): r for r in tables["ItemSparse"]}

    by_profession: dict[int, list[int]] = {}
    by_product: dict[int, list[int]] = {}
    used_in: dict[int, list[int]] = {}
    for spell, r in sorted(records.items()):
        by_profession.setdefault(r.skill_line, []).append(spell)
        if r.makes:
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
    buy_prices = {i: (int(r["BuyPrice"] or 0), int(r["VendorStackCount"] or 0))
                  for i, r in sparse.items()}
    places = build_sources(db, set(items) if full else mats | recipe_items, buy_prices,
                           _node_names(inputs["gathering"]), {i: v["name"] for i, v in items.items()},
                           all_creatures=full)
    gather, _ = _gather(inputs["gathering"], db)
    overrides = {int(k): v for k, v in inputs["path_overrides"].items()}
    meta = {"build": inputs["build"], "built": datetime.date.today().isoformat(),
            "foreverdb": db.get("meta", {}).get("hash"),
            "farmDate": db.get("meta", {}).get("build")}
    guide = _dungeons(full)
    _areas(inputs["build"], places["maps"], guide["dungeons"])
    return {"meta": meta,
            "professions": {line: {"name": n, "kind": k} for line, (n, k) in PROFESSIONS.items()},
            "recipes": {s: _recipe_record(r) for s, r in records.items()},
            "byProfession": by_profession, "byProduct": by_product, "usedIn": used_in,
            "items": items, "gather": gather, "pathOverrides": overrides, **places,
            "farms": farms.build(db, places, {i for i in mats if i in items and not items[i].get("bound")}),
            **guide,
            **_travel(inputs["build"]),
            "_nameless_items": skipped}


def _areas(build: str, maps: dict, dungeon_records: dict) -> None:
    """Give zones and dungeons the game's area number, which is their number on Wowhead. The
    two game tables (UiMapAssignment, AreaTable) are read from the download cache; fetch them
    with curl when they are missing, as for the travel tables:
        curl -L -o .cache/wago/<build>/AreaTable.csv "https://wago.tools/db2/AreaTable/csv?build=<build>"
    Without them the pages keep a Wowhead search by name."""
    assigned, table = (WAGO_CACHE / build / f"{name}.csv" for name in ("UiMapAssignment", "AreaTable"))
    if not (assigned.exists() and table.exists()):
        print(f"No UiMapAssignment.csv / AreaTable.csv in {WAGO_CACHE / build}: zones and dungeons "
              "get no area number.")
        return
    areas.add(maps, dungeon_records, wago.read_table(assigned), wago.read_table(table))


def _travel(build: str) -> dict:
    """Flight points, their connections, and the boats and zeppelins. The two game tables
    (TaxiNodes, TaxiPath) are read from the download cache; fetch them with curl when they are
    missing (wago.tools refuses Python's own downloader):
        curl -L -o .cache/wago/<build>/TaxiNodes.csv "https://wago.tools/db2/TaxiNodes/csv?build=<build>"
    Boats and zeppelins come from OpenMap's data (MIT), kept in vendor/openmap.
    Without the tables the pack has no travel data and pages fall back to a heading and a distance."""
    nodes, paths = (WAGO_CACHE / build / f"{name}.csv" for name in ("TaxiNodes", "TaxiPath"))
    if not (nodes.exists() and paths.exists()):
        print(f"No TaxiNodes.csv / TaxiPath.csv in {WAGO_CACHE / build}: the pack gets no travel data.")
        return {"taxi": {}, "taxiPaths": {}, "travelLinks": {}}
    return travel.assemble(wago.read_table(nodes), wago.read_table(paths),
                           travel.read_transports(OPENMAP_DIR / "Places.lua"))


def _dungeons(full: bool) -> dict:
    """The dungeon guide's tables, from the vendored Forever Dungeon Routes data; the test
    fixture carries one dungeon."""
    built = dungeons.assemble(FDR_DIR, only=None if full else {"deadmines"})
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
    wt_files = sorted((ROOT / whatstraining.DEFAULT_DIR).glob("*.lua"))
    entries = [
        {"name": "wago.tools game tables", "address": "https://wago.tools/db2",
         "licence": "Blizzard Entertainment game data (World of Warcraft: Forever client tables)",
         "feeds": "recipes, skill thresholds, reagents, products, recipe items, item names "
                  "and quality", "build": build, "tables": wago.TABLES,
         "fetched": min(_date_of(p) for p in wago_files)},
        {"name": "ForeverDB", "address": "https://github.com/foreverfraddons/forever-db",
         "licence": "GPL-3.0; its data sources and their licences are listed in "
                    "LICENSE-DATA.txt (shipped in ForeverCompendium_Data)",
         "feeds": "vendors and prices, drops, skinning, gathering nodes, world drops, NPC and "
                  "object names and places, profession trainers, maps and level ranges, item "
                  "names and quality where the game tables lack them, farm sites and recent loot reports",
         "version": meta.get("build"), "hash": meta.get("hash"),
         "fetched": _date_of(inputs["fdb_dir"] / foreverdb.FILES[0])},
        {"name": "What's Training", "address": "vendor/whats-training (copied from the installed "
         "addon, Interface\\AddOns\\WhatsTraining\\Crafting\\Recipes\\Camelot)",
         "licence": "MIT (vendor/whats-training/LICENSE, shipped as LICENSE-WhatsTraining.txt)",
         "feeds": "skill needed to learn a recipe, how it is learned, trainer cost",
         "version": "11.4.9", "fetched": min(_date_of(p) for p in wt_files)},
        {"name": "Gathering skill table", "address": "content/gathering.json",
         "licence": "hand-entered facts (the Classic-era skill each node needs)",
         "feeds": "the skill needed to gather each herb, ore vein and other node (Classic values)",
         "note": "Classic-era values entered by hand and not rechecked in Forever; the pages "
                 "label them \"from Classic, not rechecked\""},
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
    counted = ("items", "sources", "npcs", "objs", "maps", "trainers", "npcDrops", "npcSkins",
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


def main(argv=None) -> int:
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
    inputs = load_inputs(args.build, args.offline)
    records, recipe_report = build_recipes(inputs["tables"], inputs["wt"], inputs["fixes"],
                                           {i for i, r in inputs["db"].get("item", {}).items()
                                            if r and r[0]})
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
