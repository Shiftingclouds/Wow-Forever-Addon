"""Dungeon data for the pack, built from Forever Dungeon Routes' data files.

Forever Dungeon Routes is by Checkov23, MIT licence; its Data/*.lua files are kept
unchanged in vendor/forever-dungeon-routes with the licence. This module reads them and
keeps what the dungeon guide needs, in English only:

    dungeons[key] = {
      name, instance (GetInstanceInfo's ID), levels = [low, high],
      floors = [{map (uiMapID), name, yards = [width, height], picture = True when the game
                 has no map of it,
                 minimap = the game's own minimap pictures of the floor, each
                   [file number, x, y, width, height (fractions of the floor map, y downward),
                    eight texture coordinates (upper left, lower left, upper right, lower right),
                    draw level]; from Minimaps.lua, which names the game's files and holds no
                    picture itself}],
      entrance = {map, x, y} (on the zone map),
      stops = bosses in route order: {kind "boss" | "optional" | "rare", name, floor, x, y,
              encounters = [ids], note, go = which way it is from the stop before},
      paths = route lines: {kind "main" | "side", floor, pts = [x1, y1, x2, y2, ...], title},
      hints = [{floor, x, y, text}],
      rooms = [{name, boxes = [[floor, u, v, width, height, angle], ...]}],
    }

Raids are left out for now. Map positions are 0..1 on the floor's map, y downward.
"""
import math
from pathlib import Path

import lupa.lua51 as lupa51

FILES = ("Dungeons.lua", "DefaultRoutes.lua", "Encounters.lua", "Floors.lua", "Rooms.lua", "Entrances.lua")
OPTIONAL_FILES = ("Minimaps.lua",)   # the pack is built without the minimap pictures when it is absent
MAP_WIDTH, MAP_HEIGHT = 1002, 668    # the floor map the minimap pictures are placed on, in pixels
PICTURE_FLOOR = 1_000_000          # floor ids from here up are pictures, not maps of the game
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


def _go(prev, stop, floors):
    """Which way a stop is from the one before: a compass word and a distance on the same
    floor, or the name of the floor to go on to."""
    if prev is None:
        return None
    if prev["floor"] != stop["floor"]:
        name = floors.get(stop["floor"], {}).get("name")
        return f"on to {name}" if name else "on to the next level"
    yards = floors.get(stop["floor"], {}).get("yards")
    if not yards:
        return None
    east = (stop["x"] - prev["x"]) * yards[0]
    north = (prev["y"] - stop["y"]) * yards[1]
    distance = math.hypot(east, north)
    if distance < 5:
        return "right here"
    wind = WINDS[round(math.degrees(math.atan2(east, north)) / 45) % 8]
    return f"{wind}, about {max(10, round(distance / 10) * 10)} yards"


def assemble(vendor_dir, only=None):
    """{key: dungeon record} for every dungeon (not raid) in the vendored files; `only`
    limits it to those keys (the test fixture)."""
    root = _load(vendor_dir)
    out = {}
    for d in _seq(root.Dungeons):
        key = d.key
        if d.raid or (only is not None and key not in only):
            continue
        floors, by_id = [], {}
        for fid in _seq(d.floors):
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
            by_id[fid] = floor
        route = root.DefaultRoutes[key]
        stops, prev = [], None
        for s in _seq(route.stops if route is not None else None):
            stop = {"kind": s.kind, "name": s.name, "floor": s.floor, "x": s.x, "y": s.y,
                    "encounters": [int(e) for e in _seq(s.encounters)]}
            if s.note:
                stop["note"] = s.note
            go = _go(prev, stop, by_id)
            if go:
                stop["go"] = go
            stops.append(stop)
            prev = stop
        paths = []
        for p in _seq(route.paths if route is not None else None):
            path = {"kind": p.kind, "floor": p.floor, "pts": [round(v, 4) for v in _seq(p.pts)]}
            if p.title:
                path["title"] = p.title
            paths.append(path)
        hints = [{"floor": n.floor, "x": n.x, "y": n.y, "text": n.text}
                 for n in _seq(route.notes if route is not None else None) if n.text]
        rooms = [{"name": r.name, "boxes": [[round(v, 4) if isinstance(v, float) else v for v in _seq(b)]
                                              for b in _seq(r.boxes)]}
                 for r in _seq(root.Rooms[key])]
        record = {"name": d.name, "instance": d.instanceID, "levels": _seq(d.levels), "floors": floors,
                  "stops": stops, "paths": paths, "hints": hints, "rooms": rooms}
        entrance = root.Entrances[key]
        if entrance is not None:
            record["entrance"] = {"map": entrance.map, "x": entrance.x, "y": entrance.y}
        out[key] = record
    return out


def by_instance(built):
    """{instance ID: [dungeon keys]}; wings of one instance share an ID."""
    index = {}
    for key, record in built.items():
        index.setdefault(record["instance"], []).append(key)
    return index
