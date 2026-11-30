"""Travel data for the pack: flight points, which connect, and boats and zeppelins.

    taxi[id] = {name, c = uiMap of the continent, x = world north, y = world west,
                side = "A" | "H" | "B" (both)}
    taxiPaths[from] = [to, ...]            (the game's TaxiPath table; one direction each)
    travelLinks[n] = {kind = "boat" | "zeppelin", name = the route's name,
                      c, x, y = the dock it leaves from, tc, tx, ty = the dock it arrives at,
                      side}                (one direction each)

Flight points come from the game's TaxiNodes table: only those a faction can use (Flags bit
1 Alliance, bit 2 Horde) on the two continents.

Boats and zeppelins come from OpenMap's Data/Forever/Places.lua (MIT licence, kept
unchanged in vendor/openmap), which its authors generate from WoW: Forever's own tables:
they are the transports of this game, with their dock positions. That table does not say
which faction a transport serves, so SIDE_OF below does (a judgement, from where the docks
are): zeppelins are the Horde's, boats between Alliance harbours the Alliance's, and the
goblin boats anyone's. Transports to places off the two continents are left out.
"""
from pathlib import Path

import lupa.lua51 as lupa51

CONTINENT_UIMAP = {0: 1415, 1: 1414}       # continent ID -> the continent's uiMap
SIDE = {1: "A", 2: "H", 3: "B"}
NEUTRAL_BOATS = ("Booty Bay", "Steamwheedle")


def side_of(kind: str, route: str) -> str:
    if kind == "zeppelin":
        return "H"
    if any(port in route for port in NEUTRAL_BOATS):
        return "B"
    return "A"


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


def assemble(node_rows, path_rows, transports):
    """-> {"taxi", "taxiPaths", "travelLinks"}."""
    taxi = {}
    for r in node_rows:
        side = SIDE.get(int(r["Flags"] or 0) & 3)
        continent = CONTINENT_UIMAP.get(int(r["ContinentID"] or -1))
        if side and continent:
            taxi[int(r["ID"])] = {"name": r["Name_lang"], "c": continent, "x": round(float(r["Pos_0"]), 1),
                                  "y": round(float(r["Pos_1"]), 1), "side": side}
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
        if c and tc and t["kind"] in ("boat", "zeppelin"):
            # numbered from 1, so the pack writer stores it as a Lua list
            links[len(links) + 1] = {"kind": t["kind"], "name": t["name"], "c": c, "x": t["x"], "y": t["y"],
                                     "tc": tc, "tx": t["to_x"], "ty": t["to_y"],
                                     "side": side_of(t["kind"], t["name"])}
    return {"taxi": taxi, "taxiPaths": paths, "travelLinks": links}
