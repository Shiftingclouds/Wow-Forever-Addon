"""Read the What's Training data vendored under vendor/whats-training: its recipe tables
(Camelot) and its lists of who teaches, sells or hides each recipe (RecipeSources)."""
from pathlib import Path

import lupa.lua51 as lupa51

ROOT = Path(__file__).resolve().parents[2]
HOME = ROOT / "vendor" / "whats-training"
DEFAULT_DIR = "vendor/whats-training/Camelot"
SOURCES_DIR = "vendor/whats-training/RecipeSources"
SIDE = {"Alliance": "A", "Horde": "H"}


def version() -> str:
    """The version of the addon the files were copied from, written beside them. Nothing else
    in the project repeats the number."""
    return (HOME / "VERSION").read_text(encoding="utf-8").strip()


def _folder(dir: str | Path) -> Path:
    folder = Path(dir)
    return folder if folder.is_absolute() else ROOT / folder


def _run(lua, path: Path, *args) -> None:
    chunk = lua.eval("loadstring")(path.read_text(encoding="utf-8"), "@" + path.name)
    if isinstance(chunk, tuple):
        raise RuntimeError(f"cannot compile {path}: {chunk[1]}")
    chunk(*args)


def _values(table) -> list:
    return list(table.values()) if table is not None else []


def _requirements(row) -> dict:
    """What a recipe asks for besides skill. Only what the row says: a missing key is not known."""
    out = {}
    for key, column in (("teach", "teach"), ("spec", "spec"), ("favor", "merchantFavor"),
                        ("level", "level")):
        if row[column]:             # a level of 0 means none is asked for
            out[key] = int(row[column])
    if row["rank"] is not None:
        out["rank"] = str(row["rank"])
    if row["bound"] is not None:
        out["bound"] = bool(row["bound"])
    if row["faction"] is not None:
        out["faction"] = SIDE[row["faction"]]       # only this side can learn it
    # which side a source serves; "source" is all of them together
    sides = {key: SIDE[row[column]] for key, column in
             (("source", "sourceFaction"), ("quest", "questFaction"), ("vendor", "vendorFaction"))
             if row[column] is not None}
    if sides:
        out["sides"] = sides
    # faction, standing, the addon's own label, and again for a second faction
    flat = _values(row["reputation"])
    if flat:
        out["rep"] = [(int(flat[i]), int(flat[i + 1])) for i in range(0, len(flat) - 1, 3)]
    return out


def load(dir: str | Path = DEFAULT_DIR) -> dict[int, dict]:
    """Spell ID -> {"skill": int, "how": [str], "cost": int | None}, and when the row has them
    teach (the item that teaches it), spec, favor, level, rank, bound, faction, sides and
    rep [(faction, standing)] with standing 5 Friendly, 6 Honored, 7 Revered, 8 Exalted."""
    out: dict[int, dict] = {}
    for path in sorted(_folder(dir).glob("*.lua")):
        lua = lupa51.LuaRuntime(unpack_returned_tuples=True)
        ns = lua.eval("function() return {Recipes = {}, "
                      "L = setmetatable({}, {__index = function(_, k) return k end})} end")()
        _run(lua, path, "WhatsTraining", ns)
        for _line, rows in ns.Recipes.items():
            for row in rows.values():
                if row["spell"] is None or row["skill"] is None:
                    continue
                out[int(row["spell"])] = {
                    "skill": int(row["skill"]),
                    "how": [str(v) for v in _values(row["source"])],
                    "cost": int(row["cost"]) if row["cost"] is not None else None,
                    **_requirements(row),
                }
    return out


def _person(source) -> dict:
    """A creature: its name, the side it serves, its places [(uiMap, x, y)] with x and y 0..1,
    and the area number of the first place (all there is for a creature inside a dungeon)."""
    out = {"name": str(source["name"]), "side": SIDE.get(source["side"]), "places": []}
    for place in _values(source["places"]):
        pins = _values(place["pins"])
        if place["map"] is not None:
            out["places"] += [(int(place["map"]), pins[i] / 100, pins[i + 1] / 100)
                              for i in range(0, len(pins) - 1, 2)]
        if place["area"] is not None:
            out.setdefault("area", int(place["area"]))
    return out


def _found(row, sources) -> list[tuple[str, int | None]]:
    """The named chests, packages and objects a recipe comes from: [(name, area | None)]."""
    kept = []
    numbers = [n for drop in _values(row["drops"]) if drop["category"] in ("container", "object")
               for n in _values(drop["sources"])]
    if row["acquisition"] is not None:
        numbers += [at["source"] for at in _values(row["acquisition"]["world_object"])]
    for number in numbers:
        source = sources[number]
        areas = {place["area"] for place in _values(source["places"])}
        entry = (str(source["name"]), int(areas.pop()) if len(areas) == 1 else None)
        if entry not in kept:
            kept.append(entry)
    return kept


def load_sources(dir: str | Path = SOURCES_DIR) -> tuple[dict[int, dict], dict[int, dict]]:
    """(recipes, people). recipes: spell ID -> trainers and vendors (creature IDs), quests
    [{"name", "givers"}], found (see _found), crafted_by (the specialisation of the player who
    makes the recipe) and needs_quest (the quest a vendor asks for), each only when listed.
    people: creature ID -> see _person."""
    folder = _folder(dir)
    lua = lupa51.LuaRuntime(unpack_returned_tuples=True)
    _run(lua, folder / "Data.lua")      # the numbered list every other file points into
    for path in sorted(folder.glob("*.lua")):
        if path.name != "Data.lua":
            _run(lua, path)
    data = lua.globals().WhatsTraining_RecipeSourcesData
    sources = data["sources"]
    people = {int(s["id"]): _person(s) for s in sources.values() if s["kind"] == "npc"}

    def creatures(numbers) -> list[int]:
        return [int(sources[n]["id"]) for n in _values(numbers) if sources[n]["kind"] == "npc"]

    recipes: dict[int, dict] = {}
    for spell, row in data["recipes"].items():
        quests = [{"name": str(q["name"]),
                   "givers": sorted({n for a in _values(q["alternatives"])
                                     for n in creatures(a["starts"])})}
                  for q in _values(row["quests"])]
        made = row["acquisition"] and row["acquisition"]["crafted"]
        asked = {o["requiredQuest"] for o in _values(row["vendorOffers"])} - {None}
        entry = {"trainers": creatures(row["trainers"]), "vendors": creatures(row["vendors"]),
                 "quests": quests, "found": _found(row, sources),
                 "crafted_by": made and made["specializationSpell"],
                 "needs_quest": asked.pop() if len(asked) == 1 else None}
        recipes[int(spell)] = {k: v for k, v in entry.items() if v}
    return recipes, people
