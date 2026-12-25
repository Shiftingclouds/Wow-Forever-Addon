"""Which zone a point of the world is in, and the zones ForeverDB's own zone table lacks."""
from math import floor

ZONE = 3          # the kind of map a zone has, in ForeverDB's `umap` and the game's UiMap table
WHOLE = (1, 2)    # the kinds of the map of the world and of a continent
STRIP = 100.0     # yards; an outline's edges are kept by strip, so a test looks at a few of them


class Outline:
    """The border of one zone, as polygons in world yards. Polygons inside others are holes."""

    def __init__(self, ui_map: int, size: int, polygons: list[list[float]]):
        self.ui_map, self.size, self.edges = ui_map, size, {}
        for flat in polygons:
            corners = list(zip(flat[::2], flat[1::2]))
            for (x1, y1), (x2, y2) in zip(corners, corners[1:] + corners[:1]):
                for strip in range(floor(min(y1, y2) / STRIP), floor(max(y1, y2) / STRIP) + 1):
                    self.edges.setdefault(strip, []).append((x1, y1, x2, y2))

    def holds(self, x: float, y: float) -> bool:
        """Crossing the border an odd number of times on the way out means inside."""
        inside = False
        for x1, y1, x2, y2 in self.edges.get(floor(y / STRIP), ()):
            if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                inside = not inside
        return inside


class Outlines:
    """ForeverDB's zone borders (`zbord`), drawn from the terrain of the Forever client itself."""

    def __init__(self, zbord: dict, known):
        self.by_continent: dict[int, list[Outline]] = {}
        for area in zbord.values():
            if area.get("ui") in known:       # an area with no map of its own is not a place to name
                self.by_continent.setdefault(area["c"], []).append(
                    Outline(area["ui"], area.get("n", 0), area["w"]))
        for outlines in self.by_continent.values():
            outlines.sort(key=lambda o: (o.size, o.ui_map))

    def at(self, cont: int, x: float, y: float) -> list[int]:
        """The zones whose border holds the point, the smallest first. Two overlap here and there."""
        return [o.ui_map for o in self.by_continent.get(cont, ()) if o.holds(x, y)]


# Ironforge lies in its mountain and the Undercity under its ruins: the terrain above belongs to the
# land around, so neither has a border of its own. The height of a spawn point tells them apart: the
# halls of Ironforge lie at 484 to 528 and the mountain over them at 640 and more, the Undercity at
# -90 to -25 and everything above it at -12 and more. The forecourt of Ironforge is as high as the
# halls; its gate runs along the line x - y = -4186.
IRONFORGE, UNDERCITY = 1455, 1458


def capital(zones: dict, cont: int, x: float, y: float, height: float | None) -> int | None:
    """Ironforge or the Undercity when the point is inside one of them."""
    if height is None:
        return None
    for city, inside in ((IRONFORGE, 435 <= height <= 560 and x - y >= -4186), (UNDERCITY, height < -20)):
        z = zones.get(city)
        if (inside and z and z["map"] == cont and z["minX"] <= x <= z["maxX"]
                and z["minY"] <= y <= z["maxY"]):
            return city
    return None


def is_continent(db: dict, ui_map: int) -> bool:
    """Is this the map of a whole continent, or of the world?"""
    row = db.get("umap", {}).get(ui_map) or ()
    return len(row) > 2 and row[2] in WHOLE


def add_missing(db: dict, assigned: list[dict[str, str]], levels: dict) -> None:
    """Give ForeverDB's zone table the zones Forever added and it has no record of (Mount Hyjal,
    Zephras Isle, Shen'dralas). `assigned`: the game's UiMapAssignment table, which holds the
    rectangle of every map; `levels`: content/zone_levels.json."""
    zones, maps = db.setdefault("spf", {}).setdefault("Zones", {}), db.get("umap", {})
    for row in assigned:
        ui_map = int(row["UiMapID"])
        named = maps.get(ui_map)
        # a map with no parent is an unused copy
        if ui_map in zones or not named or len(named) < 3 or named[2] != ZONE or not named[1]:
            continue
        x0, y0, x1, y1 = (round(float(row[f"Region_{i}"]), 1) for i in (0, 1, 3, 4))
        zones[ui_map] = {"map": int(row["MapID"]), "minX": x0, "maxX": x1, "minY": y0, "maxY": y1,
                         "area": int(row["AreaID"]), "added": True}
        entered = levels.get(str(ui_map))
        if entered:
            zones[ui_map].update(low=entered["low"], high=entered["high"])
            if entered["from"] == "creatures":
                zones[ui_map]["byCreatures"] = True
