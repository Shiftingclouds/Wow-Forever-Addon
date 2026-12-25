"""Turn ForeverDB's tables into where-to-get-it records and the places they name."""
import math

from fc_tools import itemsources, nodes as gathering
from fc_tools.recipes import PROFESSIONS
from fc_tools.zones import Outlines, capital, is_continent

MAX_BEST = 5      # nodes, zones, skins
MAX_DROPS = 10
MAX_NPC_ITEMS = 30   # items listed under one creature's drops or skins
MAX_NPC_SELLS = 270  # above the longest list there is (266), so no seller's goods are cut
MAX_MAP_NPCS = 400   # the fullest zone, The Barrens, has about 330
MAX_SPOTS = 3
SAME_SPOT = 0.03  # two spots on one map closer than this count as the same place
SAME_PLACE = 20   # yards between a spawn point and the mark a player made standing at it
MARK_CELLS = 50   # most marks were rounded to the middle of a cell, so many to a map's width and height
MAX_LEVEL = 63    # of a creature in this game; 9999, -1 and the like are placeholders


# Robots a player summons: recorded wherever someone used one, so never a place to go and buy.
# Field Repair Bot 74A, Reagent Bot, Repair Bot.
SUMMONED = {14337, 242498, 254695}

CELL = 64.0  # yards per ZoneCells cell, fitted against ForeverDB's own map spots (see report)


def zone_grid(zone_cells: dict) -> dict[int, tuple[int, int, dict[int, list[int]]]]:
    """Decode spf.ZoneCells: per continent, column key -> uiMap of each row (run-length "map n ...")."""
    grid = {}
    for cont, g in zone_cells.items():
        columns = {}
        for key, runs in g.get("columns", {}).items():
            parts = runs.split()
            rows: list[int] = []
            for i in range(0, len(parts) - 1, 2):
                rows.extend([int(parts[i])] * int(parts[i + 1]))
            columns[key] = rows
        grid[cont] = (g["i0"], g["j0"], columns)
    return grid


def _grid_zone(grid, cont: int, wx: float, wy: float) -> int | None:
    if not grid or cont not in grid:
        return None
    i0, j0, columns = grid[cont]
    rows = columns.get(math.floor(wx / CELL) - i0)
    row = math.floor(wy / CELL) - j0
    return rows[row] if rows and 0 <= row < len(rows) else None


def _contains(z: dict, wx: float, wy: float) -> bool:
    return z["minX"] <= wx <= z["maxX"] and z["minY"] <= wy <= z["maxY"]


def world_to_map(zones: dict, cont: int, wx: float, wy: float,
                 grid: dict | None = None) -> tuple[int, float, float] | None:
    """World position -> (uiMap, x, y). The zone is the one ZoneCells names when a grid is given
    and that zone's rectangle holds the point, else the smallest containing rectangle."""
    named = _grid_zone(grid, cont, wx, wy)
    if named in zones and zones[named]["map"] == cont and _contains(zones[named], wx, wy):
        ui_map, z = named, zones[named]
    else:
        best = None
        for m, zone in zones.items():
            if zone["map"] != cont or not _contains(zone, wx, wy):
                continue
            area = (zone["maxX"] - zone["minX"]) * (zone["maxY"] - zone["minY"])
            if best is None or (area, m) < best[0]:
                best = ((area, m), m, zone)
        if best is None:
            return None
        _, ui_map, z = best
    return (ui_map, *on_map(z, wx, wy))


def on_map(z: dict, wx: float, wy: float) -> tuple[float, float]:
    """World position -> (x, y) on the zone's map, 0..1 each."""
    return (z["maxY"] - wy) / (z["maxY"] - z["minY"]), (z["maxX"] - wx) / (z["maxX"] - z["minX"])


class Places:
    """Spawn points of NPCs and objects as (uiMap, x, y), with the zone borders decoded once."""

    def __init__(self, db: dict):
        self.db = db
        spf = db.get("spf", {})
        self.zones = spf.get("Zones", {})
        self.grid = zone_grid(spf.get("ZoneCells", {}))
        # The world spawn points come from databases of the original game. A zone Forever added is
        # named for one of them only when the same creature or object was seen there in Forever.
        self.old = {m: z for m, z in self.zones.items() if not z.get("added")}
        self.outlines = Outlines(db.get("zbord", {}), self.zones)
        self._world: dict[str, list] = {}
        self._cells: dict[tuple[int, int, int], set[str]] | None = None

    def _marks(self, key: str) -> list[tuple[int, float, float, bool]]:
        """The spots of `key` marked on a map in the game, and whether they were rounded to the
        middle of a cell of 2% of the map (most creatures' are)."""
        out = []
        for ui_map, flat in self.db.get("spm", {}).get(key, {}).items():
            if ui_map in self.zones:
                coarse = all(v % 20 == 10 for v in flat)
                out.extend((ui_map, flat[i] / 1000, flat[i + 1] / 1000, coarse)
                           for i in range(0, len(flat) - 1, 2))
        return out

    def _is_at(self, mark: tuple[int, float, float, bool], x: float, y: float) -> bool:
        """Is this the place (x, y) of the mark's own map?"""
        ui_map, mx, my, coarse = mark
        if coarse:
            return abs(mx - x) <= .0105 and abs(my - y) <= .0105
        z = self.zones[ui_map]
        return math.hypot((mx - x) * (z["maxY"] - z["minY"]), (my - y) * (z["maxX"] - z["minX"])) <= SAME_PLACE

    def _marked_at(self, ui_map: int, wx: float, wy: float) -> int:
        """How many creatures and objects were marked on this zone's map in the cell the point lies in."""
        def cell(m, x, y):
            return m, math.floor(x * MARK_CELLS + 1e-6), math.floor(y * MARK_CELLS + 1e-6)

        if self._cells is None:
            self._cells = {}
            for key in self.db.get("spm", {}):
                for m, x, y, _ in self._marks(key):
                    self._cells.setdefault(cell(m, x, y), set()).add(key)
        return len(self._cells.get(cell(ui_map, *on_map(self.zones[ui_map], wx, wy)), ()))

    def _by_neighbours(self, zone: int, own: set[int], cont: int, wx: float, wy: float) -> int:
        """The terrain puts the point into `zone`. When nothing was ever marked there on that zone's
        map, but two or more things were on the map of the next one, the game shows the next zone's.
        Marks have no height, though: under the troggs of Loch Modan the dwarves of the Badlands dig.
        So what was itself marked in `zone` elsewhere goes only to a map it was marked on too.
        The capitals lie inside other zones and are told apart by other means, so they stay out."""
        if zone in itemsources.CAPITALS or self._marked_at(zone, wx, wy):
            return zone
        beside = {m: self._marked_at(m, wx, wy) for m, z in self.zones.items()
                  if z["map"] == cont and m not in itemsources.CAPITALS
                  and (m in own or m in self.old and zone not in own)
                  and _contains(z, wx, wy)}
        best = max(beside, key=lambda m: (beside[m], -m), default=None)
        return best if best and beside[best] >= 2 else zone

    def _zone_at(self, cont: int, wx: float, wy: float, height: float | None, marks: list) -> int | None:
        """The zone a world spawn point is in: by the terrain, unless the same creature or object was
        marked at this very place on another zone's map, or only others were. The game knows its caves
        and mines, the terrain above them belongs to the next zone here and there."""
        marked = [m[0] for m in marks if self.zones[m[0]]["map"] == cont
                  and self._is_at(m, *on_map(self.zones[m[0]], wx, wy))]
        own = {m[0] for m in marks}
        city = capital(self.zones, cont, wx, wy, height)
        inside = [city] if city else [m for m in self.outlines.at(cont, wx, wy) if m in self.old or m in own]
        for ui_map in inside:
            if ui_map in marked:
                return ui_map
        if marked:
            return marked[0]
        if city:
            return city
        if inside:
            return self._by_neighbours(next((m for m in inside if m in own), inside[0]), own, cont, wx, wy)
        spot = (world_to_map({m: self.old[m] for m in own if m in self.old}, cont, wx, wy)
                or world_to_map(self.old, cont, wx, wy, self.grid))
        return spot and spot[0]

    def spw(self, key: str) -> list[tuple[int, float, float]]:
        """Every spw point of `key` ("c<npc>" or "o<obj>") that falls in a known zone. The border of a
        zone runs a little beyond its map here and there. A point out there cannot be shown and is
        left out; when a creature has no other, any zone's map that holds the point will do."""
        if key not in self._world:
            out, beyond, marks = [], [], self._marks(key)
            heights = {(g[0], g[i], g[i + 1]): g[i + 2] for g in self.db.get("spwz", {}).get(key, [])
                       for i in range(1, len(g) - 2, 3)}
            for group in self.db.get("spw", {}).get(key, []):
                cont = group[0]
                for i in range(1, len(group) - 1, 2):
                    wx, wy = group[i], group[i + 1]
                    ui_map = self._zone_at(cont, wx, wy, heights.get((cont, wx, wy)), marks)
                    if ui_map is not None:
                        holds = _contains(self.zones[ui_map], wx, wy)
                        spot = (ui_map, *on_map(self.zones[ui_map], wx, wy)) if holds else \
                            world_to_map(self.old, cont, wx, wy, self.grid)
                        if spot:
                            (out if holds else beyond).append(spot)
            self._world[key] = out or beyond
        return self._world[key]

    def spm(self, key: str) -> list[tuple[int, float, float]]:
        return spm_points(self.db, key)

    def points(self, keys) -> dict[int, set[tuple[float, float]]]:
        """uiMap -> the places where any of `keys` is, each counted once: a mark on the map where a
        world spawn point lies is the same place."""
        out: dict[int, set] = {}
        for key in keys:
            for ui_map, x, y in self.spw(key):
                out.setdefault(ui_map, set()).add((round(x, 3), round(y, 3)))
        world = {m: list(spots) for m, spots in out.items()}
        for key in keys:
            known = [m for m in self._marks(key) if not any(self._is_at(m, *p) for p in world.get(m[0], ()))]
            other = [(m, x, y) for m, x, y in self.spm(key) if m not in self.zones]
            for ui_map, x, y in [m[:3] for m in known] + other:
                out.setdefault(ui_map, set()).add((x, y))
        return out


def spm_points(db: dict, key: str) -> list[tuple[int, float, float]]:
    out = []
    for ui_map in sorted(db.get("spm", {}).get(key, {})):
        flat = db["spm"][key][ui_map]
        out.extend((ui_map, flat[i] / 1000, flat[i + 1] / 1000) for i in range(0, len(flat) - 1, 2))
    return out


def _spots(places: Places, key: str) -> list[list]:
    """Up to three places of a creature. A mark on the map of a whole continent says next to nothing,
    so it counts only when no other place is known."""
    known = places.spm(key) + places.spw(key)
    known = [s for s in known if not is_continent(places.db, s[0])] or known
    candidates = [(m, round(x, 3), round(y, 3)) for m, x, y in known]
    kept: list[tuple[int, float, float]] = []

    def near(c):
        return any(k[0] == c[0] and math.hypot(k[1] - c[1], k[2] - c[2]) < SAME_SPOT for k in kept)

    for distinct_maps in (True, False):
        for c in candidates:
            if len(kept) == MAX_SPOTS:
                break
            if distinct_maps and any(k[0] == c[0] for k in kept):
                continue
            if not near(c):
                kept.append(c)
    return [list(c) for c in kept]


def _best(flat: list, kind: str, limit: int = MAX_BEST, allowed=None) -> list[dict]:
    """The best `limit` (who, chance) pairs of a flat list, only `allowed` ones when given."""
    pairs = [(flat[i], flat[i + 1]) for i in range(0, len(flat) - 1, 2)
             if allowed is None or flat[i] in allowed]
    # best chance first; chance 0 means unknown and goes last; ties by ID for a stable order
    pairs.sort(key=lambda p: (p[1] == 0, -p[1], p[0]))
    return [{kind: who, "pct": chance / 100} for who, chance in pairs[:limit]]



def self_check(db: dict) -> tuple[int, int]:
    """(passed, total) over NPCs with both spm and spw: passed when a converted spw point lies on
    the same uiMap within SAME_SPOT of one of its spm points."""
    places, passed, total = Places(db), 0, 0
    for key in db.get("spm", {}):
        if not key.startswith("c") or key not in db.get("spw", {}):
            continue
        total += 1
        marked = places.spm(key)
        if any(q[0] == p[0] and math.hypot(q[1] - p[1], q[2] - p[2]) <= SAME_SPOT
               for p in places.spw(key) for q in marked):
            passed += 1
    return passed, total


def _obj_name(db: dict, obj: int) -> str | None:
    row = db.get("obj", {}).get(obj)
    return row[0] if row else None


def _node_pairs(db: dict, item: int, node_names: set[str],
                node_loots: itemsources.NodeLoots | None = None) -> list:
    """The odrop list of `item`, flat, keeping only objects that are listed gathering nodes.
    Things to wear never come from a node, and with `node_loots` a high chance that Forever's own
    loots do not bear out is left out as well."""
    if itemsources.wearable(db, item):
        return []
    flat = db.get("odrop", {}).get(item, [])
    out = []
    for i in range(0, len(flat) - 1, 2):
        name = _obj_name(db, flat[i])
        if name in node_names and not (node_loots and node_loots.rules_out(name, item, flat[i + 1])):
            out += [flat[i], flat[i + 1]]
    return out


def unlisted_nodes(db: dict, node_names: set[str], min_pct: float = 50) -> list[tuple]:
    """(objID, name, [itemIDs]) for odrop objects giving an item at min_pct% or more whose name
    is not a listed gathering node: candidates to add to content/gathering.json by hand."""
    found: dict[int, set[int]] = {}
    for item, flat in db.get("odrop", {}).items():
        for i in range(0, len(flat) - 1, 2):
            if flat[i + 1] >= min_pct * 100 and _obj_name(db, flat[i]) not in node_names:
                found.setdefault(flat[i], set()).add(item)
    return [(o, _obj_name(db, o), sorted(items)) for o, items in sorted(found.items())]


def _field_at(row: list, i: int):
    return row[i] if len(row) > i else None


def _level(value) -> int | None:
    """A level a creature can have; none, 0 and placeholders such as 9999 or -1 are not recorded."""
    return value if value and 1 <= value <= MAX_LEVEL else None


def _npc_entry(row: list | None, faction: str | None = None) -> dict:
    """Name, level range, rank, subtitle and side from a ForeverDB npc row and its `nfac` entry.
    A level that is not recorded is left out; so is rank 0 (normal), a missing subtitle, and the
    side of a creature that serves both factions or is not listed."""
    if not row:
        return {}
    title = _field_at(row, 1)
    return {"name": row[0], "sub": None if title == "UNUSED" else title or None, "min": _level(_field_at(row, 2)),
            "max": _level(_field_at(row, 3)), "rank": _field_at(row, 4) or None,
            "side": faction if faction in ("A", "H") else None}


def _ranked(rows: list[dict], limit: int) -> list:
    """Flat (item, pct, ...) of one creature's items, the most certain chance first, unknown last."""
    return [v for r in itemsources.best_items(rows, limit) for v in (r["item"], r["pct"])]


def _sellers(db: dict) -> dict[int, list[int]]:
    """Item -> every creature that sells it. ForeverDB's list per item (`vend`) stops at 30 names,
    in number order; what each creature sells (`vp`, `vendx`) is complete, so both are joined. The
    addon shows only the nearest seller, so a missing one sends the player to the wrong place."""
    out = {item: list(npcs) for item, npcs in db.get("vend", {}).items()}
    known = {item: set(npcs) for item, npcs in out.items()}
    extra: dict[int, set[int]] = {}
    for table in ("vp", "vendx"):
        for npc, goods in db.get(table, {}).items():
            for item in goods:
                if npc not in known.get(item, ()):
                    extra.setdefault(item, set()).add(npc)
    for item, npcs in extra.items():
        out.setdefault(item, []).extend(sorted(npcs))
    return out


def _creature_items(item_ids: set[int], named: dict[int, str], sellers: dict[int, list[int]],
                    dropped: dict[int, list[dict]], hides: itemsources.Skins) -> tuple[dict, dict, dict]:
    """The complete lists turned round: per named creature, what it drops, what it skins into
    (lists of {item, pct, n, of}) and what it sells (items), for `item_ids` only. `dropped`: item
    -> the creatures that drop it, as `itemsources.creature_rows` judged them."""
    drops: dict[int, list[dict]] = {}
    skins: dict[int, list[dict]] = {}
    sells: dict[int, list[int]] = {}
    for item in item_ids:
        for row in dropped.get(item, ()):
            drops.setdefault(row["npc"], []).append({**row, "item": item})
        for row in hides.rows(item, named):
            skins.setdefault(row["npc"], []).append({**row, "item": item})
        for npc in sellers.get(item, ()):
            if npc in named:
                sells.setdefault(npc, []).append(item)
    return drops, skins, sells


def build_sources(db: dict, item_ids: set[int],
                  buy_prices: dict[int, tuple[int, int]] | None = None,
                  node_names: set[str] | None = None,
                  item_names: dict[int, str] | None = None,
                  all_creatures: bool = True, teachers: dict[int, int] | None = None,
                  favor: dict[int, int] | None = None, quest_items: set[int] | None = None,
                  facts: dict | None = None) -> dict:
    """`teachers`: creature -> the profession it teaches (default: ForeverDB's list of trainers).
    `buy_prices`: item -> (BuyPrice, VendorStackCount) from the game's ItemSparse table; an item
    sold for gold by someone who is always there gets `vendorPrice`, the copper price of one unit.
    `favor`: item -> its price in Merchant's Favor. `quest_items`: items the game table marks as
    quest items. `facts`: what is entered by hand (content/corrections.json, see build.py).
    `node_names`: object names that are gathering nodes (content/gathering.json); only those
    objects become `nodes` and feed `zones`. Chests, crates and other objects are left out. Given
    as {name: skill needed}, the skill helps to tell a node from a slip of the border.
    `item_names`: item -> name, to order what a creature sells (default: ForeverDB's item names).
    `all_creatures`: every named creature with a map spot or a role (drops, skins, sells, trains)
    is kept; False keeps only the creatures the kept `sources` entries and trainers name (the
    test fixture). The creature-to-item tables always come from the complete ForeverDB tables,
    restricted to `item_ids` and to the creatures kept."""
    places = Places(db)
    buy_prices = buy_prices or {}
    node_names = node_names or set()
    named = {n: r[0] for n, r in db.get("npc", {}).items() if r and r[0] and not itemsources.MAKERS.search(r[0])}
    names = item_names or {i: r[0] for i, r in db.get("item", {}).items() if r}
    # what the game itself calls unused is neither sold nor found
    item_ids = {i for i in item_ids if not itemsources.UNREAL.search(names.get(i) or "")}
    facts = facts or {}
    by_hand = facts.get("sellers", {})
    sellers = {item: [n for n in npcs if n not in itemsources.PLACEHOLDERS]
               for item, npcs in _sellers(db).items()}
    for item, npcs in by_hand.items():
        sellers[item] = sellers.get(item, []) + [n for n in npcs if n not in sellers.get(item, [])]
    judge = itemsources.Sellers(db, facts.get("currencies"), by_hand, favor, facts.get("closed"))
    hides = itemsources.Skins(db)
    shut = itemsources.closed_objects(db, facts.get("closed") or [])
    node_loots = itemsources.NodeLoots(db, node_names)
    disenchanted = itemsources.disenchanting(db)
    fished = set(facts.get("fished", ()))
    dropped = {item: itemsources.creature_rows(db, item, named, sellers.get(item, ()),
                                               item in (quest_items or ()), names.get(item) or "")
               for item in item_ids}
    nodes = gathering.Nodes(db, places, node_names)
    given: dict[int, list[dict]] = {}      # item -> the nodes that give it
    sources: dict[int, dict] = {}
    for item in sorted(item_ids):
        src: dict = judge.fields(item, [n for n in sellers.get(item, []) if n in named and n not in SUMMONED],
                                 *buy_prices.get(item, (0, 1)))
        best = itemsources.best_creatures(db, dropped[item], MAX_DROPS, judge.occasion, judge.closed)
        if best:
            src["drops"] = best
            clams = itemsources.clams(db, item, dropped[item], names, named)
            if clams:
                src["inside"] = clams      # beside `drops` it is the better advice and shown first
        best = itemsources.best_creatures(db, hides.rows(item, named), MAX_BEST, judge.occasion, judge.closed)
        if best:
            src["skins"] = best
        found = _node_pairs(db, item, node_names, node_loots)
        # not the herbs and veins that only grow in a closed raid: they go into the note below
        node_flat = [v for i in range(0, len(found), 2) if found[i] not in shut for v in found[i:i + 2]]
        if node_flat:
            given[item] = nodes.giving(item, node_flat)
            src.update(gathering.fields(given[item], nodes, MAX_BEST))
        if db.get("world", {}).get(item) is not None:
            src["world"] = db["world"][item]
        if item in disenchanted:
            src["disenchant"] = disenchanted[item]
        if item in fished:
            src["fished"] = True
        name = names.get(item)
        if not src and not itemsources.unreal(name):
            # nothing better is known: name the quests and containers ForeverDB has for it
            src = {**itemsources.quest_fields(db, item),
                   **itemsources.container_fields(db, item, name, names, node_names, shut)}
            if not src and db.get("drop", {}).get(item) and not name.startswith("Waylaid Supplies:") \
                    and not any(n in named for n in db["drop"][item][0::2]):
                src["nameless"] = True
        if item in facts.get("notes", {}):
            src["note"] = facts["notes"][item]
        elif found and not node_flat:
            grown = sorted({db["obj"][obj][0] for obj in found[::2]})[:itemsources.MAX_NAMES]
            src["note"] = f"Gathered from {', '.join(grown)} {itemsources.not_open(shut[found[0]])}"
        if src:
            sources[item] = src

    if teachers is None:
        teachers = db.get("spf", {}).get("ProfessionTrainers", {})
    trainers: dict[int, list[int]] = {}
    for npc, line in teachers.items():
        if line in PROFESSIONS and npc in named:
            trainers.setdefault(line, []).append(npc)
    trainers = {line: sorted(npcs) for line, npcs in sorted(trainers.items())}
    train_of = {npc: line for line, npcs in trainers.items() for npc in npcs}

    drops, skins, sells = _creature_items(item_ids, named, sellers, dropped, hides)
    if all_creatures:
        candidates = set(named)
    else:
        candidates = {e["npc"] for s in sources.values() for f in ("vendors", "special", "drops", "skins")
                      for e in s.get(f, [])} | set(train_of)
    roles = set(drops) | set(skins) | set(sells) | set(train_of)
    factions = db.get("nfac", {})   # npc -> "A", "H" or "AH"
    npcs: dict[int, dict] = {}
    for npc in sorted(candidates):
        # a boss of a closed raid may have a place outside, where he stood while its gate was opened
        spots = [] if npc in judge.closed else _spots(places, f"c{npc}")
        if not all_creatures or spots or npc in roles:
            entry = {**_npc_entry(db["npc"][npc], factions.get(npc)), "spots": spots,
                     "side": itemsources.side_of(factions.get(npc), spots, npc in sells or npc in train_of,
                                                 {g[0] for g in db.get("spw", {}).get(f"c{npc}", ())}),
                     "event": judge.occasion.get(npc),      # there only on this occasion
                     "closed": judge.closed.get(npc),       # only in this raid, which is not open yet
                     "moreDrops": max(0, len(drops.get(npc, ())) - MAX_NPC_ITEMS)}
            if npc in facts.get("levels", {}):
                entry["min"], entry["max"] = facts["levels"][npc]
            npcs[npc] = {k: v for k, v in entry.items() if v}
    obj_ids = {e["obj"] for s in sources.values() for e in s.get("nodes", [])}
    objs = {}
    for o in sorted(obj_ids):
        row = db.get("obj", {}).get(o)
        objs[o] = {"name": row[0]} if row and row[0] else {}

    # creatures looted only a few times: [loots, item, times it came, ...] in place of a percentage
    few = {n: r[0]["of"] for n, rows in drops.items() if n in npcs
           for r in [[r for r in rows if r.get("of", itemsources.ENOUGH_LOOTS) < itemsources.ENOUGH_LOOTS]] if r}
    npc_loots = {n: [of] + [v for r in itemsources.best_items(drops[n], MAX_NPC_ITEMS) if "n" in r
                            for v in (r["item"], r["n"])] for n, of in sorted(few.items())}
    reverse = {
        "npcDrops": {n: _ranked(r, MAX_NPC_ITEMS) for n, r in drops.items() if n in npcs},
        "npcSkins": {n: _ranked(r, MAX_NPC_ITEMS) for n, r in skins.items() if n in npcs},
        "npcSells": {n: sorted(i, key=lambda x: ((names.get(x) or "").lower(), x))[:MAX_NPC_SELLS]
                     for n, i in sells.items() if n in npcs},
        "npcTrains": {n: line for n, line in train_of.items() if n in npcs}}

    map_gather = gathering.by_zone(nodes, given)
    useful = set().union(*(set(t) for t in reverse.values()))
    # a list that must be cut keeps its people: they are what a zone page is looked up for
    people = set(reverse["npcSells"]) | set(reverse["npcTrains"])
    on_map: dict[int, list[int]] = {}
    for npc, n in npcs.items():
        if npc in useful:
            for m in {s[0] for s in n.get("spots", [])}:
                on_map.setdefault(m, []).append(npc)

    def by_name(npc: int) -> tuple:
        return (npcs[npc].get("name") or "").lower(), npc

    map_npcs = {m: sorted(sorted(ids, key=lambda i: (i not in people, by_name(i)))[:MAX_MAP_NPCS], key=by_name)
                for m, ids in on_map.items()}
    spot_maps = {s[0] for n in npcs.values() for s in n.get("spots", [])}

    maps = build_maps(db, set(map_gather) | set(map_npcs) | spot_maps)
    for m, ids in on_map.items():
        if len(ids) > MAX_MAP_NPCS:
            maps[m]["more"] = len(ids) - MAX_MAP_NPCS      # creatures the list of the zone leaves out

    return {"sources": sources, "npcs": npcs, "objs": objs, "trainers": trainers, **reverse,
            "npcLoots": npc_loots, "mapGather": map_gather, "mapNpcs": map_npcs, "maps": maps}


def build_maps(db: dict, ui_maps: set[int]) -> dict[int, dict]:
    """The named maps plus their parents, with level ranges where ForeverDB has them."""
    umap, zones = db.get("umap", {}), db.get("spf", {}).get("Zones", {})
    out: dict[int, dict] = {}
    todo = sorted(ui_maps)
    while todo:
        m = todo.pop()
        if m in out:
            continue
        row, zone = umap.get(m), zones.get(m, {})
        entry = {"name": row[0] if row else None,
                 "parent": row[1] if row and len(row) > 1 and row[1] else None,
                 "low": zone.get("low") or None, "high": zone.get("high") or None,
                 "rect": [zone[k] for k in ("minX", "maxX", "minY", "maxY")]
                 if all(k in zone for k in ("minX", "maxX", "minY", "maxY")) else None,
                 "byCreatures": zone.get("byCreatures")}      # the levels are those of its creatures
        out[m] = {k: v for k, v in entry.items() if v is not None}
        if entry["parent"] is not None and entry["parent"] in umap:
            todo.append(entry["parent"])
    return dict(sorted(out.items()))
