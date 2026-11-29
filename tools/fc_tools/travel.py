"""Travel data for the pack: flight points, which connect, and the sea, air and rail links.

    taxi[id] = {name, c = uiMap of the continent, x = world north, y = world west,
                side = "A" | "H" | "B" (both)}
    taxiPaths[from] = [to, ...]            (the game's TaxiPath table; one direction each)
    travelLinks[n] = {a, b, kind = "boat" | "zeppelin" | "tram", side}   (both directions)

Flight points come from the game's TaxiNodes table: only those a faction can use (Flags bit
1 Alliance, bit 2 Horde) on the two continents. Links come from content/travel_links.json,
which names flight points; a name the game does not have is left out and reported.
"""
CONTINENT_UIMAP = {0: 1415, 1: 1414}       # TaxiNodes.ContinentID -> the continent's uiMap
SIDE = {1: "A", 2: "H", 3: "B"}


def _both(a: str, b: str):
    """The side that can use two things together, or None when no side can."""
    if a == "B":
        return b
    if b == "B" or a == b:
        return a
    return None


def assemble(node_rows, path_rows, links):
    """-> ({"taxi", "taxiPaths", "travelLinks"}, [link names that matched no flight point])."""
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

    by_name = {}
    for node, rec in taxi.items():
        by_name.setdefault(rec["name"], []).append(node)
    out, missing = [], []
    for link in links:
        ends_a, ends_b = by_name.get(link["a"], []), by_name.get(link["b"], [])
        for name, ends in ((link["a"], ends_a), (link["b"], ends_b)):
            if not ends and name not in missing:
                missing.append(name)
        for a in sorted(ends_a):
            for b in sorted(ends_b):
                side = _both(taxi[a]["side"], taxi[b]["side"])
                if side:
                    out.append({"a": a, "b": b, "kind": link["kind"], "side": side})
    # numbered from 1, so the pack writer stores it as a Lua list
    return {"taxi": taxi, "taxiPaths": paths, "travelLinks": {i + 1: link for i, link in enumerate(out)}}, missing
