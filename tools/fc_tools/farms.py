"""Build open-world material leads. Coordinates are actual observations, never centroids."""
from collections import defaultdict
from functools import lru_cache

from fc_tools.sources import Places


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


def build(db, places, materials):
    coords = Places(db)
    best, reported = {}, {}

    @lru_cache(maxsize=None)
    def zones(key):
        if key in db.get("ind", {}):
            return {}
        groups = defaultdict(set)
        for m, x, y in coords.spm(key) + coords.spw(key):
            x, y = round(x, 3), round(y, 3)
            zone = places["maps"].get(m, {})
            if zone.get("name") and zone.get("low") and 0 < x < 1 and 0 < y < 1:
                groups[m].add((x, y))
        return {m: (len(g), _starts(g)) for m, g in groups.items()}

    def offer(item, kind, key, rate, **fields):
        recent = db.get("seenr", {}).get(key, {}).get(item) if kind != "skin" else None
        sample = db.get("seen", {}).get(key, {}).get(item) if kind == "drop" else None
        if recent and recent[1] > 0:
            fields["recent"] = recent
        if sample and sample[1] > 0:
            fields["sample"] = sample[1]
        # Prefer repeat observations. A single lucky drop cannot outrank an established spot.
        weight = min(1, sample[1] / 20) if sample else 1
        for m, (count, points) in zones(key).items():
            k = (item, kind, m)
            score = (rate * weight * min(count, 12)**.5, count, key)
            row = dict(kind=kind, map=m, points=points, n=count,
                       pct=rate / 100 if rate else None, **fields)
            if k not in best or score > best[k][0]:
                best[k] = score, row
            if recent and recent[1] > 0 and kind == "drop":
                # Keep newly reported creatures even when an older source ranks higher.
                reported[k, key] = row

    for obj, node in sorted(db.get("gnode", {}).items()):
        kind = {"h": "herb", "m": "ore", "f": "fish"}.get(node["k"])
        row = db["obj"].get(obj)
        if not kind or not row or not row[0]:
            continue
        for i, item in enumerate(node.get("i", [])):
            if item not in materials:
                continue
            flat = db["odrop"].get(item, [])
            chance = dict(zip(flat[::2], flat[1::2])).get(obj, 0)
            if i and chance < 500:
                continue  # avoid presenting every vein as a gem farm
            offer(item, kind, f"o{obj}", chance, node=row[0], skill=node.get("sk"))

    for item in sorted(materials):
        for kind in ("drop", "skin"):
            flat = db[kind].get(item, [])
            for npc, rate in zip(flat[::2], flat[1::2]):
                rec = places["npcs"].get(npc)
                if (not rec or not rec.get("name") or rec.get("rank") or not rec.get("min")
                        or npc in db.get("nfac", {}) or not rate):
                    continue
                offer(item, kind, f"c{npc}", rate, npc=npc)

    out = {}
    for (item, _, _), (_, row) in sorted(best.items()):
        out.setdefault(item, []).append(row)
    for (k, _), row in sorted(reported.items()):
        if best[k][1] is not row:
            out[k[0]].append(row)
    return out
