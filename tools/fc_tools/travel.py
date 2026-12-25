"""Travel data for the pack: flight points, which connect, and the ways between lands.

    taxi[id] = {name, c = uiMap of the continent, x = world north, y = world west,
                side = "A" | "H" | "B" (both),
                map, mx, my = the zone's own map and the place on it (0..1),
                class = "DRUID" when only that class may fly from it}
    taxiPaths[from] = [to, ...]            (the game's TaxiPath table; one direction each)
    travelLinks[n] = {kind = "boat" | "zeppelin" | "airship" | "tram" | "portal",
                      name = the route's name in the source, to = the place it goes to,
                      c, x, y = the dock it leaves from, tc, tx, ty = the dock it arrives at,
                      map, mx, my = the first dock on its zone's map, tmap = the second's zone,
                      side}                (one direction each)

Flight points come from the game's TaxiNodes table: only those a faction can use (Flags bit
1 Alliance, bit 2 Horde) on the two continents, and that a flight leaves or reaches.

Boats, zeppelins and skyships ("airship") come from OpenMap's Data/Forever/Places.lua (MIT
licence, kept unchanged in vendor/openmap), which its authors generate from WoW: Forever's own
tables: they are the transports of this game, with their dock positions. That table does not
say which faction a transport serves, so side_of below does (a judgement, from where the docks
are): zeppelins are the Horde's, boats between Alliance harbours the Alliance's, and the goblin
boats and the skyships to Zephras Isle anyone's. Its route names do not say where a ride goes
("Orgrimmar Zepplins" is also the one from Grom'gol to Undercity), so PORTS names each dock.
The Deeprun Tram and the portal to Darnassus are not in it and stand in BY_HAND.
"""
import math
from pathlib import Path

import lupa.lua51 as lupa51

from fc_tools.sources import world_to_map

# continent ID -> the continent's uiMap (Zephras Isle is a world of its own with one map)
CONTINENT_UIMAP = {0: 1415, 1: 1414, 2991: 2521}
SIDE = {1: "A", 2: "H", 3: "B"}
NEUTRAL_BOATS = ("Booty Bay", "Steamwheedle")

# The four towers of the Eastern Plaguelands: flights for whoever holds them, not flight points.
TOWERS = {84, 85, 86, 87}
# Nighthaven's two flight masters fly druids only. The game table does not say so; it does show
# that nobody learns these points (no character bit), the towers' neither.
DRUIDS_ONLY = {62, 63}
# Thalanaar stands on the border: the zone grid counts its cell to Thousand Needles, the game's
# area table and the flight point's own name to Feralas.
OWN_ZONE = {31: 1444}

# What a player calls the place each dock is at: continent ID, world north, world west, name.
# A dock takes the name of the nearest one, up to PORT_REACH yards away.
PORT_REACH = 300
PORTS = (
    (0, -14278, 583, "Booty Bay"),
    (0, -12464, 232, "Grom'gol"),
    (0, -8655, 1344, "Stormwind"),
    (0, -8232, -5801, "Powderfuse Port"),
    (0, -3905, -586, "Menethil Harbor"),
    (0, -1103, -555, "Southshore"),
    (0, 545, 424, "Dalaran, Alterac Mountains"),
    (0, 2063, 235, "Undercity"),
    (1, -6933, -4951, "Steamwheedle Port"),
    (1, -4348, 2444, "the Forgotten Coast"),
    (1, -4197, 3287, "Feathermoon Stronghold"),
    (1, -4016, -4741, "Theramore"),
    (1, -1006, -3842, "Ratchet"),
    (1, -802, 367, "Skywatcher Plateau, Mulgore"),
    (1, 1361, -4631, "Orgrimmar"),
    (1, 6594, 760, "Auberdine"),
    (1, 8532, 1024, "Rut'theran Village"),
    (2991, 1848, 569, "Valanaar, Zephras Isle"),
    (2991, 1953, 1019, "Valanaar, Zephras Isle"),
)


def _there_and_back(kind: str, name: str, side: str, a: tuple, b: tuple) -> list[dict]:
    """Two transports, one each way, between (continent, north, west, place name) and another."""
    return [{"kind": kind, "name": name, "side": side, "to": q[3],
             "continent": p[0], "x": p[1], "y": p[2], "to_continent": q[0], "to_x": q[1], "to_y": q[2]}
            for p, q in ((a, b), (b, a))]


# The two public ways the transports table lacks, entered by hand. No table we have gives all four
# places, so they are read off our own data, good to some 30 yards:
#   Stormwind: where the game's Map table puts someone who leaves the tram's map (369) as a ghost.
#   Ironforge: between ForeverDB's two easternmost pairs of braziers in Tinker Town, at the doorway.
#   Rut'theran Village: amid the four Darnassus Sentinels ForeverDB has at the village's north tip.
#   Darnassus: between the two Darnassus Sentinels it has at the city's west end.
# The tram joins two Alliance cities; the portal takes whoever stands at it.
BY_HAND = (
    _there_and_back("tram", "Deeprun Tram", "A",
                    (0, -8349, 517, "Stormwind"), (0, -4837, -1304, "Ironforge"))
    + _there_and_back("portal", "Rut'theran - Darnassus", "B",
                      (1, 8796, 968, "Rut'theran Village"), (1, 9947, 2616, "Darnassus")))


def side_of(kind: str, route: str) -> str:
    if kind == "zeppelin":
        return "H"
    if kind == "airship" or any(port in route for port in NEUTRAL_BOATS):
        return "B"
    return "A"


def port_at(continent: int, x: float, y: float) -> str | None:
    """The name of the port a dock belongs to, or None when no port is near."""
    near = [(math.hypot(px - x, py - y), name) for c, px, py, name in PORTS if c == continent]
    distance, name = min(near, default=(math.inf, None))
    return name if distance <= PORT_REACH else None


class Zones:
    """Which zone a place in the world lies in, and where on that zone's map.

    `places` is sources.Places: ForeverDB's zone rectangles, and its grid that names the zone of
    each cell. Rectangles overlap, so the smallest one around a flight point is often a
    neighbour's; the grid settles it. ForeverDB has no rectangle for the zones that are new in
    Forever; those come from the game's UiMapAssignment table (`assignments`)."""

    def __init__(self, places, assignments):
        self.grid = places.grid
        self.umap = places.db.get("umap", {})
        self.zones = dict(places.zones)
        for row in assignments:
            m = int(row["UiMapID"])
            known = self.umap.get(m)
            is_zone = known and len(known) > 2 and known[1] and known[2] == 3   # map type 3
            if is_zone and m not in self.zones and int(row["MapID"]) in CONTINENT_UIMAP:
                self.zones[m] = {"map": int(row["MapID"]),
                                 "minX": float(row["Region_0"]), "maxX": float(row["Region_3"]),
                                 "minY": float(row["Region_1"]), "maxY": float(row["Region_4"])}

    def at(self, continent: int, x: float, y: float, zone: int | None = None) -> dict:
        """{map, mx, my}, on the map of `zone` when that is given; {} where no zone is known."""
        zones = {zone: self.zones[zone]} if zone in self.zones else self.zones
        found = world_to_map(zones, continent, x, y, self.grid)
        if found is None:
            return {}
        return {"map": found[0], "mx": round(found[1], 3), "my": round(found[2], 3)}

    def name(self, ui_map: int | None) -> str | None:
        known = self.umap.get(ui_map)
        return known[0] if known else None


def _both(a: str, b: str):
    """The side that can use two things together, or None when no side can."""
    if a == "B":
        return b
    if b == "B" or a == b:
        return a
    return None


def read_transports(places_lua) -> list[dict]:
    """OpenMap's transports table as [{kind, name, continent, x, y, to_continent, to_x, to_y}]."""
    lua = lupa51.LuaRuntime(unpack_returned_tuples=True)
    chunk = lua.eval("loadstring")(Path(places_lua).read_text(encoding="utf-8"), "@Places.lua")
    if isinstance(chunk, tuple):
        raise RuntimeError(f"cannot compile {places_lua}: {chunk[1]}")
    ns = lua.table()
    chunk("OpenMap", ns)
    table = ns.MapPlaces.transports
    out = []
    for i in range(1, len(table) + 1):
        t = table[i]
        out.append({"kind": t[1], "name": t[2], "continent": t[3], "x": t[4], "y": t[5],
                    "to_continent": t[6], "to_x": t[7], "to_y": t[8]})
    return out


def assemble(node_rows, path_rows, transports, zones: Zones | None = None):
    """-> {"taxi", "taxiPaths", "travelLinks"}. `transports`: read_transports' list, BY_HAND, or
    both. Without `zones` the flight points and docks do not say which map they are on."""
    flown = {int(r[end]) for r in path_rows for end in ("FromTaxiNode", "ToTaxiNode")}
    taxi = {}
    for r in node_rows:
        node, world = int(r["ID"]), int(r["ContinentID"] or -1)
        side = SIDE.get(int(r["Flags"] or 0) & 3)
        continent = CONTINENT_UIMAP.get(world)
        # a point no flight leaves or reaches is a leftover ("zzOLDBolder'ok, Riverglades")
        if side and continent and node in flown and node not in TOWERS:
            x, y = float(r["Pos_0"]), float(r["Pos_1"])
            taxi[node] = {"name": r["Name_lang"], "c": continent, "x": round(x, 1), "y": round(y, 1),
                          "side": side, **(zones.at(world, x, y, OWN_ZONE.get(node)) if zones else {})}
            if node in DRUIDS_ONLY:
                taxi[node]["class"] = "DRUID"
    paths = {}
    for r in path_rows:
        a, b = int(r["FromTaxiNode"]), int(r["ToTaxiNode"])
        if a in taxi and b in taxi and a != b and _both(taxi[a]["side"], taxi[b]["side"]):
            if b not in paths.setdefault(a, []):
                paths[a].append(b)
    for a in paths:
        paths[a].sort()

    links = {}
    for t in transports:
        c, tc = CONTINENT_UIMAP.get(t["continent"]), CONTINENT_UIMAP.get(t["to_continent"])
        if c and tc:
            link = {"kind": t["kind"], "name": t["name"], "c": c, "x": t["x"], "y": t["y"],
                    "tc": tc, "tx": t["to_x"], "ty": t["to_y"],
                    "side": t.get("side") or side_of(t["kind"], t["name"])}
            far = {}
            if zones:
                link.update(zones.at(t["continent"], t["x"], t["y"]))
                far = zones.at(t["to_continent"], t["to_x"], t["to_y"])
                if far:
                    link["tmap"] = far["map"]
            # a dock no one has named yet goes by its zone
            to = (t.get("to") or port_at(t["to_continent"], t["to_x"], t["to_y"])
                  or (zones.name(far.get("map")) if zones else None))
            if to:
                link["to"] = to
            # numbered from 1, so the pack writer stores it as a Lua list
            links[len(links) + 1] = link
    return {"taxi": taxi, "taxiPaths": paths, "travelLinks": links}
