"""Dungeon data for the pack, built from Forever Dungeon Routes' data files.

Forever Dungeon Routes is by Checkov23, GPL-3.0-or-later; seven Data/*.lua files of its
release 1.7.3 are kept unchanged in vendor/forever-dungeon-routes with the licence. This module
reads them and keeps what the dungeon guide needs, in English only. What the source lacks or
gets wrong for this addon is entered by hand in content/dungeons.json.

    dungeons[key] = {
      name, instance (GetInstanceInfo's ID), levels = [low, high] (the source's own figures),
      suggested = [low, high] (the levels the game's Group Finder suggests, table
                 GroupFinderActivity of the build the pack is made for),
      floors = [{map (uiMapID), name, yards = [width, height], picture = True when the game
                 has no map of it,
                 minimap = the game's own minimap pictures of the floor, each
                   [file number, x, y, width, height (fractions of the floor map, y downward),
                    eight texture coordinates (upper left, lower left, upper right, lower right),
                    draw level]; from Minimaps.lua, which names the game's files and holds no
                    picture itself}],
      entrance = {map, x, y (on the zone map), note},
      stops = bosses in route order: {kind "boss" | "optional" | "rare", name, floor, x, y,
              encounters = [ids], note, go = which way it is from the stop before}; the last
              ones may have no floor, x and y: a rare whose place nobody has recorded,
      paths = route lines: {kind "main" | "side", floor, pts = [x1, y1, x2, y2, ...], title},
      hints = [{floor, x, y, text}],
      rooms = [{name, boxes = [[floor, u, v, width, height, angle], ...],
                passage = True when another wing of the instance has it too}],
    }

Raids are left out for now. Map positions are 0..1 on the floor's map, y downward.
"""
import json
import math
from pathlib import Path

import lupa.lua51 as lupa51

FILES = ("Dungeons.lua", "DefaultRoutes.lua", "Encounters.lua", "Floors.lua", "Rooms.lua", "Entrances.lua")
OPTIONAL_FILES = ("Minimaps.lua",)   # the pack is built without the minimap pictures when it is absent
MAP_WIDTH, MAP_HEIGHT = 1002, 668    # the floor map the minimap pictures are placed on, in pixels
PICTURE_FLOOR = 1_000_000          # floor ids from here up are pictures, not maps of the game
ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "content" / "dungeons.json"
PLACES = ROOT / "vendor" / "openmap" / "Places.lua"   # OpenMap's instance entrances, MIT

# The source holds a list of routes for these: the one that visits every boss is taken.
ROUTES = {"maraudon": "default:both", "diremaul_north": "default:full"}
# Two sides with a door each, one route per side: (key, route, name) for each side.
SIDES = {"stratholme": (("stratholme", "default:living", "Stratholme: Living Side"),
                        ("stratholme_undead", "default:undead", "Stratholme: Undead Side"))}
# The Group Finder lists the wings of one instance apart; these are its activity numbers. The
# other dungeons have the only row of their instance.
GROUP_FINDER_DUNGEONS = 2            # GroupFinderCategoryID; 114 has raid versions with other levels
ACTIVITIES = {"sm_graveyard": 805, "sm_library": 829, "sm_armory": 827, "sm_cathedral": 828,
              "diremaul_east": 813, "diremaul_west": 814, "diremaul_north": 815,
              "lowerblackrock": 812, "upperblackrock": 837,
              "stratholme": 816, "stratholme_undead": 1603}
WINDS = ("north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west")


def _load(vendor_dir):
    lua = lupa51.LuaRuntime(unpack_returned_tuples=True)
    loadstring = lua.eval("loadstring")
    root = lua.table()
    for name in FILES + OPTIONAL_FILES:
        if name in OPTIONAL_FILES and not (Path(vendor_dir) / name).exists():
            continue
        chunk = loadstring((Path(vendor_dir) / name).read_text(encoding="utf-8"), "@" + name)
        if isinstance(chunk, tuple):
            raise RuntimeError(f"cannot compile {name}: {chunk[1]}")
        chunk("ForeverDungeonRoutes", root)
    return root


def _seq(table):
    """A Lua array as a list ([] for nil)."""
    return [table[i] for i in range(1, len(table) + 1)] if table is not None else []


def _yards(floor_info):
    """[width, height] of a floor's map in yards, from its world rectangle
    (min north, min west, max north, max west), or None when it has none."""
    world = floor_info.world if floor_info is not None else None
    if world is None:
        return None
    return [round(world[4] - world[2]), round(world[3] - world[1])]


def _minimap(parts):
    """The minimap pictures of one floor, placed by fractions of the floor map."""
    out = []
    for part in _seq(parts):
        v = _seq(part)
        if len(v) != 14:
            continue
        out.append([int(v[0]),
                    round(v[1] / MAP_WIDTH, 4), round(v[2] / MAP_HEIGHT, 4),
                    round(v[3] / MAP_WIDTH, 4), round(v[4] / MAP_HEIGHT, 4),
                    *[int(c) if float(c).is_integer() else round(c, 4) for c in v[5:13]],
                    int(v[13])])
    return out


def _floor_name(floors, dungeon, map_id):
    """How a direction names a floor: its own name, or "floor 2" (numbered as on the dungeon's
    page) when that name is shared with another floor or is the dungeon's."""
    names = [f["name"] for f in floors]
    for number, floor in enumerate(floors, 1):
        if floor["map"] == map_id:
            own = floor["name"] and names.count(floor["name"]) == 1 and floor["name"] != dungeon
            return floor["name"] if own else f"floor {number}"
    return "the next level"


def _go(prev, stop, floors, dungeon):
    """Which way a stop is from the one before: a compass word and a distance on the same
    floor, or the name of the floor to go on to."""
    if prev is None or "floor" not in prev or "floor" not in stop:
        return None
    if prev["floor"] != stop["floor"]:
        return "on to " + _floor_name(floors, dungeon, stop["floor"])
    yards = next((f.get("yards") for f in floors if f["map"] == stop["floor"]), None)
    if not yards:
        return None
    east = (stop["x"] - prev["x"]) * yards[0]
    north = (prev["y"] - stop["y"]) * yards[1]
    distance = math.hypot(east, north)
    if distance < 5:
        return "right here"
    wind = WINDS[round(math.degrees(math.atan2(east, north)) / 45) % 8]
    return f"{wind}, about {max(10, round(distance / 10) * 10)} yards"


def read_entrances(places_lua):
    """{instance ID: {map, x, y}} from OpenMap's instances table. Only its entries with a zone
    map are used: the others are world yards, not fractions of a map."""
    lua = lupa51.LuaRuntime(unpack_returned_tuples=True)
    chunk = lua.eval("loadstring")(Path(places_lua).read_text(encoding="utf-8"), "@Places.lua")
    if isinstance(chunk, tuple):
        raise RuntimeError(f"cannot compile {places_lua}: {chunk[1]}")
    ns = lua.table()
    chunk("OpenMap", ns)
    out = {}
    for entry in _seq(ns.MapPlaces.instances):
        if entry.map is None:
            continue
        for place in _seq(entry[4]):
            out[place[1]] = {"map": entry.map, "x": entry[2], "y": entry[3]}
    return out


def suggested_levels(rows, key, instance):
    """[low, high] the game's Group Finder suggests for a dungeon, or None. `rows` is its table
    GroupFinderActivity."""
    rows = [r for r in rows if int(r["GroupFinderCategoryID"] or 0) == GROUP_FINDER_DUNGEONS
            and int(r["MapID"] or 0) == instance]
    if key in ACTIVITIES:
        rows = [r for r in rows if int(r["ID"]) == ACTIVITIES[key]]
    if len(rows) != 1:
        return None
    low, high = int(rows[0]["MinLevel"] or 0), int(rows[0]["MaxLevelSuggestion"] or 0)
    return [low, high] if 0 < low <= high else None


def _routes(key, name, source):
    """[(key, name, route)]: a dungeon has one route, or one record per side."""
    if source is None or source.stops is not None:
        return [(key, name, source)]
    by_id = {route.id: route for route in _seq(source)}
    sides = SIDES.get(key) or ((key, ROUTES.get(key), name),)
    missing = [route for _, route, _ in sides if route not in by_id]
    if missing:
        raise RuntimeError(f"{key}: the source has the routes {sorted(by_id)}, none is {missing}")
    return [(side, label, by_id[route]) for side, route, label in sides]


def _stops(route, own, texts):
    """The route's stops as records, with the hand-entered ones: `own` lists them, "at" puts one
    beside the stop of that name, "before" moves a stop of the source, and one without either
    comes last, with no place on the map."""
    stops = []
    for s in _seq(route.stops if route is not None else None):
        stop = {"kind": s.kind, "name": s.name, "floor": s.floor, "x": s.x, "y": s.y,
                "encounters": [int(e) for e in _seq(s.encounters)]}
        note = texts(s.note)
        if note:
            stop["note"] = note
        stops.append(stop)

    def index(name):
        found = [i for i, s in enumerate(stops) if s["name"] == name]
        if len(found) != 1:
            raise RuntimeError(f"content/dungeons.json names {name}, which the route has {len(found)} times")
        return found[0]

    for entry in own:
        entry = dict(entry)
        host, before = entry.pop("at", None), entry.pop("before", None)
        if before:
            moved = stops.pop(index(entry["name"]))
            stops.insert(index(before), {**moved, **entry})
        elif host:
            at = index(host)
            place = {k: stops[at][k] for k in ("floor", "x", "y")}
            stops.insert(at + 1, {"encounters": [], **place, **entry})
        else:
            stops.append({"encounters": [], **entry})
    return stops


def assemble(vendor_dir, only=None, activities=(), content=CONTENT, places=PLACES):
    """{key: dungeon record} for every dungeon (not raid) in the vendored files; `only`
    limits it to those keys (the test fixture). `activities` is the game's table
    GroupFinderActivity."""
    root = _load(vendor_dir)
    own = json.loads(Path(content).read_text(encoding="utf-8"))
    entrances = read_entrances(places)
    unused = set(own["texts"])

    def texts(text):
        """A text of the source, reworded where content/dungeons.json says so (None: left out)."""
        if text in own["texts"]:
            unused.discard(text)
            return own["texts"][text]
        return text

    out = {}
    for d in _seq(root.Dungeons):
        if d.raid or (only is not None and d.key not in only):
            continue
        for key, name, route in _routes(d.key, d.name, root.DefaultRoutes[d.key]):
            stops = _stops(route, own["stops"].get(key, ()), texts)
            if not stops:
                raise RuntimeError(f"{key} has no bosses: look at its route in DefaultRoutes.lua")
            paths = []
            for p in _seq(route.paths):
                path = {"kind": p.kind, "floor": p.floor, "pts": [round(v, 4) for v in _seq(p.pts)]}
                if p.title:
                    path["title"] = p.title
                paths.append(path)
            paths += own["paths"].get(key, ())
            hints = [{"floor": n.floor, "x": n.x, "y": n.y, "text": texts(n.text)}
                     for n in _seq(route.notes) if n.text]
            hints = [h for h in hints if h["text"]] + own["hints"].get(key, [])
            # a side of a dungeon keeps the floors and rooms its route is on
            walked = {p["floor"] for p in paths} | {s.get("floor") for s in stops}
            split = len(SIDES.get(d.key, ())) > 1
            floors = []
            for fid in _seq(d.floors):
                if split and fid not in walked:
                    continue
                info = root.Floors[fid]
                floor = {"map": fid, "name": (info.name if info is not None else None) or d.name}
                yards = _yards(info)
                if yards:
                    floor["yards"] = yards
                if fid >= PICTURE_FLOOR:
                    floor["picture"] = True
                minimap = _minimap(root.MinimapArt[fid]) if root.MinimapArt is not None else []
                if minimap:
                    floor["minimap"] = minimap
                floors.append(floor)
            rooms = [{"name": r.name, "boxes": [[round(v, 4) if isinstance(v, float) else v for v in _seq(b)]
                                                  for b in _seq(r.boxes)]}
                     for r in _seq(root.Rooms[d.key])]
            if split:
                rooms = [r for r in rooms if any(b[0] in walked for b in r["boxes"])]
            for room in rooms:
                if room["name"] in own["passages"].get(key, ()):
                    room["passage"] = True
            prev = None
            for stop in stops:
                go = _go(prev, stop, floors, d.name)
                if go:
                    stop["go"] = go
                prev = stop
            record = {"name": name, "instance": d.instanceID, "levels": _seq(d.levels), "floors": floors,
                      "stops": stops, "paths": paths, "hints": hints, "rooms": rooms}
            suggested = suggested_levels(activities, key, d.instanceID)
            if suggested:
                record["suggested"] = suggested
            entry = dict(own["entrances"].get(key, {}))
            known = root.Entrances[key]
            place = {"map": known.map, "x": known.x, "y": known.y} if known is not None \
                else entrances.get(d.instanceID)
            if place or "map" in entry:
                record["entrance"] = {**(place or {}), **entry}
            out[key] = record
    if only is None and unused:
        raise RuntimeError("content/dungeons.json rewords texts the source no longer has: " + "; ".join(sorted(unused)))
    return out


def by_instance(built):
    """{instance ID: [dungeon keys]}; wings of one instance share an ID."""
    index = {}
    for key, record in built.items():
        index.setdefault(record["instance"], []).append(key)
    return index
