"""Build open-world material leads. Coordinates are actual observations, never centroids."""
from collections import defaultdict
from functools import lru_cache

from fc_tools.itemsources import Skins, contradicted, is_quest_item
from fc_tools.sources import Places
from fc_tools.nodes import ENOUGH, WORTH_IT, Nodes


def _starts(points):
    """Pick a point in the busiest patch, then up to two distinct patches nearby."""
    cells = defaultdict(list)
    for x, y in sorted(points):
        cells[int(x * 12), int(y * 12)].append((x, y))
    choices = []
    for cell, group in cells.items():
        # A recorded point nearest the middle of the group.
        mx, my = [sum(axis) / len(group) for axis in zip(*group)]
        point = min(group, key=lambda p: (p[0] - mx)**2 + (p[1] - my)**2)
        choices.append((-len(group), point))
    out = []
    for _, (x, y) in sorted(choices):
        if all((x - a)**2 + (y - b)**2 > .045**2 for a, b in out):
            out.append((x, y))
            if len(out) == 3:
                break
    return [v for pair in out for v in pair]


def occasions(db):
    """Creature -> the occasion it is there for, for those that are there at no other time. Only
    these two bring creatures worth farming; the same table also names the night, the day and such."""
    names, out = db.get("gevent", {}), {}
    for npc, events in db.get("nevent", {}).items():
        for start in ("Elemental Invasion", "Feast of Winter Veil"):
            if events and all((names.get(e) or "").startswith(start) for e in events):
                out[npc] = "the " + start
    return out


# A placeholder of the server databases: its whole catch is one Peacebloom.
NOT_A_POOL = {180184}


def build(db, places, materials, node_names=()):
    """`node_names`: the gathering nodes of content/gathering.json, {name: skill needed}."""
    coords = Places(db)
    nodes = Nodes(db, coords, node_names)
    occasion = occasions(db)
    hides = Skins(db)
    # `ind` names the places inside others: dungeons, but Shen'dralas too, which is open country
    open_country = {z["area"] for z in coords.zones.values() if "area" in z}
    best, reported = {}, {}

    def sites(spots):
        """uiMap -> (number of places, points to pin), for the zones worth sending a player to."""
        out = {}
        for m, points in spots.items():
            zone = places["maps"].get(m, {})
            points = {(x, y) for x, y in points if 0 < x < 1 and 0 < y < 1}
            if zone.get("name") and zone.get("low") and points:
                out[m] = len(points), _starts(points)
        return out

    @lru_cache(maxsize=None)
    def zones(key):
        if set(db.get("ind", {}).get(key, ())) - open_country:
            return {}
        return sites(coords.points([key]))

    def put(item, kind, key, where, chance, rank, weight=1, **fields):
        for m, (count, points) in where.items():
            k = (item, kind, m)
            score = (rank, chance * weight * min(count, 12)**.5, count, key)
            row = dict(kind=kind, map=m, points=points, n=count,
                       pct=round(chance / 100, 2) if chance else None, **fields)
            if k not in best or score > best[k][0]:
                best[k] = score, row
            if fields.get("recent") and kind == "drop":
                # Keep newly reported creatures even when an older source ranks higher.
                reported[k, key] = row

    def offer(item, kind, key, rate, **fields):
        recent = db.get("seenr", {}).get(key, {}).get(item) if kind == "drop" else None
        seen = db.get("seen", {}).get(key, {}).get(item) if kind == "drop" else None
        if recent and recent[1] > 0:
            fields["recent"] = recent
        if seen and seen[1] > 0:
            fields["got"], fields["sample"] = seen
        if fields["npc"] in occasion:
            fields["event"] = occasion[fields["npc"]]
        # Prefer repeat observations. A single lucky drop cannot outrank an established spot, and a
        # creature that is there on some occasion only stands behind all others.
        weight = min(1, seen[1] / 20) if seen else 1
        put(item, kind, key, zones(key), rate, "event" not in fields, weight, **fields)

    given = defaultdict(lambda: defaultdict(list))     # item -> kind -> [(object, chance, listed first)]
    for obj, node in sorted(db.get("gnode", {}).items()):
        kind = {"h": "herb", "m": "ore", "f": "fish"}.get(node["k"])
        row = db["obj"].get(obj)
        if not kind or not row or not row[0] or obj in NOT_A_POOL:
            continue
        for i, item in enumerate(node.get("i", [])):
            if item in materials:
                flat = db["odrop"].get(item, [])
                chance = dict(zip(flat[::2], flat[1::2])).get(obj, 0)
                given[item][kind].append((obj, chance, i == 0))

    for item, kinds in sorted(given.items()):
        # Next to nothing else gives it: then a small chance is worth a trip, and so is a node
        # whose chance no one has counted yet.
        scarce = len(db["drop"].get(item, [])) <= 4 and not db["skin"].get(item)
        for kind, found in kinds.items():
            catch = {o for o, _, first in found if first and kind == "fish"}
            looked = nodes.giving(item, [v for o, chance, _ in found for v in (o, chance)])
            scarce_here = scarce and not any(f["main"] for f in looked)
            known = any(f["rate"] for f in looked)
            for f in looked:
                rare = f["rate"] < WORTH_IT       # avoid presenting every vein as a gem farm
                if rare and not (f["main"] or catch & set(f["objects"])
                                 or scarce_here and (f["rate"] or not known and f["of"] < ENOUGH)):
                    continue
                skill = db["gnode"][f["obj"]].get("sk") or nodes.skill.get(f["name"])
                fields = {"node": f["name"], "skill": skill}
                if f["of"] >= (ENOUGH if f["main"] else 1):
                    fields.update(got=f["n"], sample=f["of"])
                recent = nodes.loots(f["objects"], item, "seenr")
                if recent[0]:
                    fields["recent"] = list(recent)
                # many loots before a chance that is only listed, and that before a lucky find
                rank = 0 if f["small"] else 2 if f["of"] >= ENOUGH else 1
                put(item, kind, f["name"], sites(nodes.spots(f["name"], f["objects"], skill)), f["rate"],
                    rank, **fields)

    for item in sorted(materials):
        for kind in ("drop", "skin"):
            if kind == "drop":
                flat = db["drop"].get(item, [])
                rows = [(npc, rate) for npc, rate in zip(flat[::2], flat[1::2]) if rate]
            else:
                # a chance of 0 is one not to be believed: the site stands, behind all with a chance
                rows = [(r["npc"], round(100 * r["pct"])) for r in hides.rows(item, places["npcs"])]
            for npc, rate in rows:
                rec = places["npcs"].get(npc)
                if (not rec or not rec.get("name") or rec.get("rank") or not rec.get("min")
                        or npc in db.get("nfac", {})):
                    continue
                if kind == "drop" and not is_quest_item(db, item) and contradicted(db, npc, item, rate):
                    continue  # Forever's own loots show this old chance to be wrong
                offer(item, kind, f"c{npc}", rate, npc=npc)

    out = {}
    for (item, _, _), (_, row) in sorted(best.items()):
        out.setdefault(item, []).append(row)
    for (k, _), row in sorted(reported.items()):
        if best[k][1] is not row:
            out[k[0]].append(row)
    return out
