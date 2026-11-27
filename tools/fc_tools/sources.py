"""Turn ForeverDB's tables into where-to-get-it records and the places they name."""
import math

from fc_tools.recipes import PROFESSIONS

MAX_VENDORS = 40
MAX_BEST = 5
MAX_SPOTS = 3
SAME_SPOT = 0.03  # two spots on one map closer than this count as the same place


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
    return (ui_map, (z["maxY"] - wy) / (z["maxY"] - z["minY"]),
            (z["maxX"] - wx) / (z["maxX"] - z["minX"]))


class Places:
    """Spawn points of NPCs and objects as (uiMap, x, y), with the zone grid decoded once."""

    def __init__(self, db: dict):
        self.db = db
        spf = db.get("spf", {})
        self.zones = spf.get("Zones", {})
        self.grid = zone_grid(spf.get("ZoneCells", {}))

    def spw(self, key: str) -> list[tuple[int, float, float]]:
        """Every spw point of `key` ("c<npc>" or "o<obj>") that falls in a known zone."""
        out = []
        for group in self.db.get("spw", {}).get(key, []):
            cont = group[0]
            for i in range(1, len(group) - 1, 2):
                spot = world_to_map(self.zones, cont, group[i], group[i + 1], self.grid)
                if spot is not None:
                    out.append(spot)
        return out

    def spm(self, key: str) -> list[tuple[int, float, float]]:
        return spm_points(self.db, key)


def spm_points(db: dict, key: str) -> list[tuple[int, float, float]]:
    out = []
    for ui_map in sorted(db.get("spm", {}).get(key, {})):
        flat = db["spm"][key][ui_map]
        out.extend((ui_map, flat[i] / 1000, flat[i + 1] / 1000) for i in range(0, len(flat) - 1, 2))
    return out


def _spots(places: Places, key: str) -> list[list]:
    candidates = [(m, round(x, 3), round(y, 3)) for m, x, y in places.spm(key) + places.spw(key)]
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


def _best(flat: list, kind: str) -> list[dict]:
    pairs = [(flat[i], flat[i + 1]) for i in range(0, len(flat) - 1, 2)]
    # best chance first; chance 0 means unknown and goes last; ties by ID for a stable order
    pairs.sort(key=lambda p: (p[1] == 0, -p[1], p[0]))
    return [{kind: who, "pct": chance / 100} for who, chance in pairs[:MAX_BEST]]


def _unit_price(db: dict, npc: int, item: int) -> int | None:
    x = db.get("vendx", {}).get(npc, {}).get(item)
    if x and x.get("p") is not None:
        price, stack = x["p"], x.get("s") or 1
    else:
        v = db.get("vp", {}).get(npc, {}).get(item)
        if not v or v[0] is None:
            return None
        price, stack = v[0], (v[1] if len(v) > 1 and v[1] else 1)
    return math.ceil(price / stack)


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


def _node_pairs(db: dict, item: int, node_names: set[str]) -> list:
    """The odrop list of `item`, flat, keeping only objects that are listed gathering nodes."""
    flat = db.get("odrop", {}).get(item, [])
    return [v for i in range(0, len(flat) - 1, 2) if _obj_name(db, flat[i]) in node_names
            for v in (flat[i], flat[i + 1])]


def unlisted_nodes(db: dict, node_names: set[str], min_pct: float = 50) -> list[tuple]:
    """(objID, name, [itemIDs]) for odrop objects giving an item at min_pct% or more whose name
    is not a listed gathering node: candidates to add to content/gathering.json by hand."""
    found: dict[int, set[int]] = {}
    for item, flat in db.get("odrop", {}).items():
        for i in range(0, len(flat) - 1, 2):
            if flat[i + 1] >= min_pct * 100 and _obj_name(db, flat[i]) not in node_names:
                found.setdefault(flat[i], set()).add(item)
    return [(o, _obj_name(db, o), sorted(items)) for o, items in sorted(found.items())]


def build_sources(db: dict, item_ids: set[int],
                  buy_prices: dict[int, tuple[int, int]] | None = None,
                  node_names: set[str] | None = None) -> dict:
    """`buy_prices`: item -> (BuyPrice, VendorStackCount) from the game's ItemSparse table; an item
    with vendors and a BuyPrice above 0 gets `vendorPrice`, the copper price of one unit.
    `node_names`: object names that are gathering nodes (content/gathering.json); only those
    objects become `nodes` and feed `zones`. Chests, crates and other objects are left out."""
    places = Places(db)
    buy_prices = buy_prices or {}
    node_names = node_names or set()
    sources: dict[int, dict] = {}
    for item in sorted(item_ids):
        src: dict = {}
        vendors = []
        for npc in db.get("vend", {}).get(item, [])[:MAX_VENDORS]:
            entry = {"npc": npc}
            price = _unit_price(db, npc, item)
            if price is not None:
                entry["price"] = price
            vendors.append(entry)
        if vendors:
            src["vendors"] = vendors
            buy, stack = buy_prices.get(item, (0, 1))
            if buy > 0:
                src["vendorPrice"] = math.ceil(buy / max(1, stack))
        for table, field, kind in (("drop", "drops", "npc"), ("skin", "skins", "npc")):
            flat = db.get(table, {}).get(item)
            if flat:
                src[field] = _best(flat, kind)
        node_flat = _node_pairs(db, item, node_names)
        if node_flat:
            src["nodes"] = _best(node_flat, "obj")
        node_objs = node_flat[0::2]
        counts: dict[int, int] = {}
        for obj in node_objs:
            for ui_map, _, _ in places.spw(f"o{obj}"):
                counts[ui_map] = counts.get(ui_map, 0) + 1
        if counts:
            ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:MAX_BEST]
            src["zones"] = [{"map": m, "n": n} for m, n in ranked]
        if db.get("world", {}).get(item) is not None:
            src["world"] = db["world"][item]
        if src:
            sources[item] = src

    trainers: dict[int, list[int]] = {}
    for npc, line in db.get("spf", {}).get("ProfessionTrainers", {}).items():
        if line in PROFESSIONS:
            trainers.setdefault(line, []).append(npc)
    trainers = {line: sorted(npcs) for line, npcs in sorted(trainers.items())}

    npc_ids = {e["npc"] for s in sources.values() for f in ("vendors", "drops", "skins")
               for e in s.get(f, [])} | {n for ns in trainers.values() for n in ns}
    obj_ids = {e["obj"] for s in sources.values() for e in s.get("nodes", [])}

    npcs: dict[int, dict] = {}
    for npc in sorted(npc_ids):
        row = db.get("npc", {}).get(npc)
        entry = {"name": row[0] if row else None, "spots": _spots(places, f"c{npc}")}
        npcs[npc] = {k: v for k, v in entry.items() if v}
    objs = {}
    for o in sorted(obj_ids):
        row = db.get("obj", {}).get(o)
        objs[o] = {"name": row[0]} if row and row[0] else {}

    used_maps = {s[0] for n in npcs.values() for s in n.get("spots", [])} | \
                {z["map"] for s in sources.values() for z in s.get("zones", [])}
    return {"sources": sources, "npcs": npcs, "objs": objs, "trainers": trainers,
            "maps": build_maps(db, used_maps)}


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
                 "low": zone.get("low") or None, "high": zone.get("high") or None}
        out[m] = {k: v for k, v in entry.items() if v is not None}
        if entry["parent"] is not None and entry["parent"] in umap:
            todo.append(entry["parent"])
    return dict(sorted(out.items()))
