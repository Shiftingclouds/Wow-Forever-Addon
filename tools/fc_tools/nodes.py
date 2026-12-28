"""Herbs, veins and other gathering nodes, by name: where each grows and what it gives.

ForeverDB numbers its objects, and many numbers share one name ("Copper Vein" has six). A player sees
the name, so places and loots are added up over every object that has it."""

ENOUGH = 10           # loots; fewer than this prove no chance (Core/Farms.lua says "Small sample")
WORTH_IT = 500        # hundredths of a percent: what a node gives less often is no reason to visit it
FEW_SPOTS = 5         # a zone with fewer places than this is not worth naming for the material


class Nodes:
    def __init__(self, db: dict, places, listed):
        """`places`: a sources.Places. `listed`: the names of the gathering nodes, best as
        {name: skill needed} (content/gathering.json)."""
        self.db, self.places = db, places
        self.skill = dict(listed) if isinstance(listed, dict) else dict.fromkeys(listed)
        self.objects: dict[str, list[int]] = {}
        for obj, row in sorted(db.get("obj", {}).items()):
            if row and row[0]:
                self.objects.setdefault(row[0], []).append(obj)
        self._spots: dict = {}
        self._main: dict[str, int | None] = {}
        self._denied: dict[int, bool] = {}
        self._gives: dict[int, list[int]] = {}
        for item, flat in db.get("odrop", {}).items():
            for obj in flat[::2]:
                self._gives.setdefault(obj, []).append(item)

    def main(self, name: str) -> int | None:
        """The herb or ore a node is named after: Copper Ore for a Copper Vein or a Poor Copper
        Vein, Heavy Thorium Ore (not Thorium Ore) for a Heavy Thorium Vein."""
        if name not in self._main:
            items = self.db.get("item", {})
            found = []
            for item in {i for o in self.objects.get(name, ()) for i in self._gives.get(o, ())}:
                called = ((items.get(item) or [None])[0] or "").removesuffix(" Ore")
                if called and called in name:
                    found.append((-len(called), item))
            self._main[name] = min(found)[1] if found else None
        return self._main[name]

    def spots(self, name: str, objects=None, skill: int | None = None) -> dict[int, set]:
        """uiMap -> the places of the nodes of this name (or of only these `objects`)."""
        objects = tuple(objects or self.objects.get(name, ()))
        if (name, objects) not in self._spots:
            spots = self.places.points([f"o{o}" for o in objects])
            self._spots[name, objects] = self._over_the_border(spots, self.skill.get(name) or skill)
        return self._spots[name, objects]

    def zones(self, name: str, objects=None) -> list[tuple[int, int]]:
        """(uiMap, number of places) of a node, most places first."""
        counts = {m: len(p) for m, p in self.spots(name, objects).items() if m in self.places.zones and p}
        return sorted(counts.items(), key=lambda z: (-z[1], z[0]))

    def _over_the_border(self, spots: dict[int, set], skill: int | None) -> dict[int, set]:
        """Move a spot or two of a high node out of a low zone, when the zone next to it is full of
        the same node. Borders are known to a few yards only, so such a spot lies just over one."""
        zones = self.places.zones
        out = {m: set(p) for m, p in spots.items()}
        for m, points in spots.items():
            z = zones.get(m)
            if not skill or not z or not z.get("high") or len(points) > 2 or skill / 5 <= z["high"] + 10:
                continue
            for x, y in points:
                wx, wy = z["maxX"] - y * (z["maxX"] - z["minX"]), z["maxY"] - x * (z["maxY"] - z["minY"])
                beside = [n for n, p in spots.items()
                          if n != m and n in zones and zones[n]["map"] == z["map"]
                          and zones[n]["minX"] <= wx <= zones[n]["maxX"]
                          and zones[n]["minY"] <= wy <= zones[n]["maxY"]
                          and len(p) >= max(FEW_SPOTS, 3 * len(points))]
                if beside:
                    n = max(beside, key=lambda n: (len(spots[n]), n))
                    to = zones[n]
                    out[m].discard((x, y))
                    out[n].add((round((to["maxY"] - wy) / (to["maxY"] - to["minY"]), 3),
                                round((to["maxX"] - wx) / (to["maxX"] - to["minX"]), 3)))
        return {m: p for m, p in out.items() if p}

    def loots(self, objects, item: int, table: str = "seen") -> tuple[int, int]:
        """(times the item came, loots) over these objects, from Forever's own loot counts."""
        came = of = 0
        for o in objects:
            seen = self.db.get(table, {}).get(f"o{o}", {})
            came += seen.get(item, (0,))[0]
            of += max((s[1] for s in seen.values()), default=0)
        return came, of

    def chance(self, item: int, chances: dict[int, float]) -> dict | None:
        """How often `item` comes from the objects in `chances` ({object: hundredths of a percent, 0
        for not known}): {rate, n, of, small}. The rate is what the loots show when there are enough
        of them, else ForeverDB's figure (from older databases). None when that figure is denied by
        the loots."""
        came, of = self.loots(chances, item)
        rate = max(chances.values())
        if of >= ENOUGH and came:
            rate = 10000 * came / of
        elif rate * of >= 30000 or self._never_seen(item):
            return None        # it would have come three times or more by now
        return {"rate": rate, "n": came, "of": of, "small": 0 < of < ENOUGH and came > 0}

    def _never_seen(self, item: int) -> bool:
        """Do the loots of all its nodes together deny the item? Quest things are listed at half of
        all veins, and no one without the quest has ever seen one."""
        if item not in self._denied:
            flat = self.db.get("odrop", {}).get(item, [])
            expected = came = 0
            for obj, rate in zip(flat[::2], flat[1::2]):
                n, of = self.loots([obj], item)
                came, expected = came + n, expected + rate * of
            self._denied[item] = came == 0 and expected >= 30000
        return self._denied[item]

    def giving(self, item: int, pairs: list) -> list[dict]:
        """The nodes that give `item`, best first. `pairs`: its flat (object, chance) list. A node
        with a recorded place comes before one without, one with enough loots before a lucky find.
        An ore's own veins come before others that hold some, those with the most places first:
        every one of them gives it, so their chances (some only taken for granted) say nothing."""
        by_name: dict[str, dict[int, float]] = {}
        for obj, chance in zip(pairs[::2], pairs[1::2]):
            by_name.setdefault(self.db["obj"][obj][0], {})[obj] = chance
        out = []
        for name, chances in by_name.items():
            named = self.main(name) == item
            objects = self.objects[name] if named else sorted(chances)
            found = self.chance(item, {**dict.fromkeys(objects, 0), **chances})
            if named:
                # the herb a node is named after needs no proof
                found = found if found and found["of"] >= ENOUGH else {
                    **(found or {"n": 0, "of": 0}), "rate": 10000, "small": False}
            if found:
                spots = {o: sum(map(len, self.places.points([f"o{o}"]).values())) for o in chances}
                out.append({**found, "name": name, "main": named, "objects": objects,
                            "obj": max(sorted(spots, reverse=True), key=spots.get),
                            "spots": sum(map(len, self.spots(name, objects).values()))})
        out.sort(key=lambda f: (not f["spots"], not f["rate"], f["small"], not f["main"],
                                -f["spots"] if f["main"] else -f["rate"], -f["spots"], f["name"]))
        return out


def fields(found: list[dict], nodes: Nodes, limit: int) -> dict:
    """The `nodes` and `zones` of an item's source record. The zones are those of the first node,
    the one the page names."""
    if not found:
        return {}
    rows = [{"obj": f["obj"], "pct": round(f["rate"] / 100, 2), **({"n": f["n"], "of": f["of"]} if f["n"] else {})}
            for f in found[:limit]]
    zones = [{"map": m, "n": n} for m, n in nodes.zones(found[0]["name"], found[0]["objects"])[:limit]]
    return {"nodes": rows, **({"zones": zones} if zones else {})}


def by_zone(nodes: Nodes, given: dict[int, list[dict]]) -> dict[int, list[int]]:
    """uiMap -> flat (item, places, ...) of what can be gathered there: the herbs and ores its nodes
    are named after, then what else they often give, the most places first in each part. `given`:
    item -> `Nodes.giving` of it."""
    places: dict[int, dict[int, tuple[bool, set]]] = {}
    for item, found in given.items():
        named = any(f["main"] for f in found)
        for f in found:
            if f["main"] if named else (f["rate"] >= WORTH_IT and not f["small"]):
                for m, points in nodes.spots(f["name"], f["objects"]).items():
                    if m in nodes.places.zones:
                        places.setdefault(m, {}).setdefault(item, (named, set()))[1].update(points)
    out = {}
    for m, items in sorted(places.items()):
        rows = sorted((not named, -len(points), item) for item, (named, points) in items.items()
                      if len(points) >= FEW_SPOTS)
        if rows:
            out[m] = [v for _, n, item in rows for v in (item, -n)]
    return out


def world_map(nodes: Nodes) -> dict:
    """Every place of every herb and vein, for the map in the game. `nodeKinds`: {name: {kind, skill,
    item (what it is named after)}}. `nodes`: {uiMap: {name: places}}, each place six digits, its x and
    y in thousandths of the map, so a zone is a few short strings and not thousands of tables."""
    kinds, places = {}, {}
    for name, skill in sorted(nodes.skill.items()):
        objects = [o for o in nodes.objects.get(name, ()) if o in nodes.db.get("gnode", {})]
        kind = next((nodes.db["gnode"][o].get("k") for o in objects), None)
        if kind not in ("h", "m"):
            continue
        row = {"kind": {"h": "herb", "m": "ore"}[kind], "skill": skill, "item": nodes.main(name)}
        kinds[name] = {k: v for k, v in row.items() if v}
        for ui_map, points in nodes.spots(name).items():
            inside = sorted({(round(1000 * x), round(1000 * y)) for x, y in points if 0 < x < 1 and 0 < y < 1})
            text = "".join(f"{x:03d}{y:03d}" for x, y in inside if 0 < x < 1000 and 0 < y < 1000)
            if ui_map in nodes.places.zones and text:
                places.setdefault(ui_map, {})[name] = text
    return {"nodeKinds": kinds, "nodes": places}
