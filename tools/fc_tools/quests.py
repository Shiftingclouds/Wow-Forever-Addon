"""Quests for the Leveling page: what each gives, where it goes, and how long it takes.

How long is the point. Players' own times (ForeverDB `qwk`) are few, so the rest is worked out from what
the quest asks for: so many kills, so many items at their drop chance, so far to walk. Against the 190
quests with a measured time the order comes out about right (rank correlation .5 to .6), the minutes too
long: good for comparing quests, not for a clock."""
import math
import re
from collections import Counter

from fc_tools.itemsources import unreal
from fc_tools.sources import Places
from fc_tools.zones import Outline

ALLIANCE, HORDE = 4294967373, 8589934770       # every race of a side, as ForeverDB writes it
TOP = 60
PACE = 7            # yards a second on foot
DETOUR = 1.3        # nobody walks in a straight line
TALK = 12           # to find the person and read
KILL = 18           # one creature of the quest's level, the search for it and the rest after it
ELITE = 4           # an elite takes so much longer
OBJECT = 14         # one thing to click
FEWEST = 5          # per cent: a rarer item is rather a gap in the data than a week of killing
UNKNOWN = 35        # per cent, for an item whose chance nobody knows
NO_IDEA = 240       # what is to be done is not in the data
PATCH = 500         # yards walked about within a patch of creatures
FAR = 1500          # yards added when the two ends are on two continents: a boat
WORDS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve".split())}
WORDS.update(fifteen=15, twenty=20, thirty=30)
NUMBER = re.compile(r"\b(\d{1,3}|" + "|".join(WORDS) + r")\b", re.I)


def _at(row, i):
    """Field `i` (from 1) of a ForeverDB record, a list when dense and a dict when sparse."""
    if isinstance(row, dict):
        return row.get(i)
    return row[i - 1] if row and len(row) >= i else None


def _ids(value) -> list[int]:
    if isinstance(value, dict):
        value = [value[k] for k in sorted(value)]
    return [v for v in value or [] if isinstance(v, int) and v > 0]


def races(mask) -> tuple[str | None, list[int] | None]:
    """The side a race mask leaves ("A", "H" or None for both), and the races when not all of it."""
    if not mask:
        return None, None
    a, h = mask & ALLIANCE, mask & HORDE
    side = "A" if a and not h else "H" if h and not a else None
    whole = {"A": ALLIANCE, "H": HORDE, None: ALLIANCE | HORDE}[side]
    some = [bit + 1 for bit in range(40) if mask >> bit & 1]
    return side, None if mask & whole == whole else some


def counts(text: str, names: list[str]) -> list[int]:
    """How many of each of `names` a quest's own words ask for: "slay 15 Defias Trappers and 15 Defias
    Smugglers". The number that stands last before the name; 1 when there is none."""
    low, out, start = (text or "").lower(), [], 0
    marks = [(m.start(), int(m[1]) if m[1].isdigit() else WORDS[m[1].lower()]) for m in NUMBER.finditer(low)]
    for name in names:
        stem = (name or "").lower().rstrip("s")
        where = low.find(stem) if stem else -1
        if where < 0 and stem:              # "Tough Wolf Meats", "pieces of ...": by its last word
            where = low.find(stem.split()[-1][:6])
        before = [n for at, n in marks if where >= 0 and start <= at < where and where - at < 45]
        out.append(max(1, before[-1]) if before else 1)
    if names and len(marks) == len(names) and all(n == 1 for n in out):
        out = [max(1, n) for _, n in marks]
    return out


class Quests:
    def __init__(self, db: dict, places: Places | None = None, texts: dict | None = None):
        self.db, self.places, self.texts = db, places or Places(db), texts or {}
        self.givers: dict[int, list[tuple[str, float]]] = {}
        for table, letter in (("drop", "c"), ("odrop", "o")):
            for item, flat in db.get(table, {}).items():
                flat = flat if isinstance(flat, list) else []
                self.givers.setdefault(item, []).extend(
                    (f"{letter}{flat[i]}", flat[i + 1] / 100) for i in range(0, len(flat) - 1, 2)
                    if isinstance(flat[i], int) and isinstance(flat[i + 1], (int, float)))

    def name(self, key: str) -> str | None:
        row = self.db["npc" if key[0] == "c" else "obj"].get(int(key[1:])) if key[1:].isdigit() else None
        return row[0] if row else None

    def spots(self, keys) -> list[tuple[int, float, float]]:
        return [(m, x, y) for m, group in self.places.points(keys).items() if m in self.places.zones
                for x, y in group if 0 < x < 1 and 0 < y < 1]

    def yards(self, a, b) -> float:
        za, zb = self.places.zones[a[0]], self.places.zones[b[0]]
        if za["map"] != zb["map"]:
            return FAR * 2
        def world(z, p):
            return z["maxX"] - p[2] * (z["maxX"] - z["minX"]), z["maxY"] - p[1] * (z["maxY"] - z["minY"])
        return math.dist(world(za, a), world(zb, b))

    def end(self, keys, near=None) -> tuple | None:
        """The place of who gives or takes a quest: (key, map, x, y), the nearest one to `near`."""
        found = [(k, s) for k in keys or () for s in self.spots([k])]
        if not found:
            return None
        key, spot = min(found, key=lambda f: self.yards(f[1], near)) if near else found[0]
        return key, *spot

    def patch(self, keys, near) -> tuple | None:
        """Where to go for these creatures or objects: the thickest patch, the nearer the better."""
        points = self.spots(keys)
        if not points:
            return None
        cells = Counter((m, int(x * 10), int(y * 10)) for m, x, y in points)
        def worth(p):
            around = min(cells[p[0], int(p[1] * 10), int(p[2] * 10)], 8)
            return around / (400 + (self.yards(p, near) if near else 0)), p
        return max(points, key=worth)

    def elite(self, key: str) -> bool:
        row = self.db["npc"].get(int(key[1:])) if key[0] == "c" and key[1:].isdigit() else None
        return bool(row) and _at(row, 5) in (1, 2, 3)

    def tasks(self, quest: int) -> list[dict]:
        """What there is to do: {keys, seconds, elite, n, what} for each objective."""
        qx, text = self.db["qx"].get(quest), (self.texts.get(quest) or "")
        out = []
        npcs = _ids(_at(qx, 8))
        for npc, n in zip(npcs, counts(text, [self.name(f"c{i}") or "" for i in npcs])):
            key = f"c{npc}"
            row = self.db["npc"].get(npc)
            talk = bool(row) and (_at(row, 5) is None or key in self.db["qg"].get(quest, ()))
            hard = self.elite(key)
            out.append(dict(keys=[key], n=n, elite=hard, what=self.name(key), kills=0 if talk and n == 1 else n,
                            seconds=TALK if talk and n == 1 else n * KILL * (ELITE if hard else 1)))
        objs = _ids(_at(qx, 9))
        for obj, n in zip(objs, counts(text, [self.name(f"o{i}") or "" for i in objs])):
            out.append(dict(keys=[f"o{obj}"], n=n, elite=False, what=self.name(f"o{obj}"), seconds=n * OBJECT))
        given = _at(qx, 18)
        items = [i for i in _ids(_at(qx, 10)) if i != given]
        names = [_at(self.db["item"].get(i), 1) or "" for i in items]
        for item, name, n in zip(items, names, counts(text, names)):
            who = sorted(self.givers.get(item, ()), key=lambda g: -g[1])
            things = [k for k, _ in who if k[0] == "o"]
            if things:
                out.append(dict(keys=things[:20], n=n, elite=False, what=name, seconds=n * OBJECT))
                continue
            good = [(k, p) for k, p in who if p >= max(FEWEST, who[0][1] / 3)][:12]
            chance = max(FEWEST, sum(p for _, p in good) / len(good)) if good else UNKNOWN
            hard = bool(good) and all(self.elite(k) for k, _ in good)
            out.append(dict(keys=[k for k, _ in good], n=n, elite=hard, what=name, kills=n / min(1, chance / 100),
                            seconds=n / min(1, chance / 100) * KILL * (ELITE if hard else 1)))
        return out

    def work(self, quest: int, start, end) -> tuple[float, float, list, bool, float]:
        """(seconds of doing, seconds of walking, the places to go, an elite in it, creatures to kill)."""
        doing, here, walk, stops, hard, kills = TALK * 2, start, 0.0, [], False, 0.0
        for task in self.tasks(quest):
            doing += task["seconds"]
            hard = hard or task["elite"]
            kills += task.get("kills", 0)
            spot = self.patch(task["keys"], here) if task["keys"] else None
            if spot:
                walk += self.yards(here, spot) if here else 0
                walk += PATCH if task["n"] > 3 else 0
                stops.append((*spot, task["n"], task["what"]))
                here = spot
        qx = self.db["qx"].get(quest)
        for known in (_at(qx, 16), _at(qx, 22), self.db.get("qsp", {}).get(quest)):
            for m, flat in (known.items() if isinstance(known, dict) and not stops else ()):
                if m in self.places.zones and isinstance(flat, list) and len(flat) > 1:
                    stops.append((m, flat[0] / 1000, flat[1] / 1000, None, None))
                    walk += self.yards(here, stops[-1]) if here else 0
                    here = stops[-1]
                    break
        if here and end:
            walk += self.yards(here, end)
        return doing, walk * DETOUR / PACE, stops, hard, kills

    def live(self, quest: int) -> bool:
        """Can it be done in Forever, by somebody who is leveling?"""
        db, row = self.db, self.db["quest"].get(quest)
        if not row or unreal(row[0]) or row[0].startswith("<") or not isinstance(_at(row, 2), (int, float)):
            return False
        flags = set(db["qflag"].get(quest, ""))
        return (quest not in db["qgone"] and quest not in db["qnoclient"] and quest not in db.get("qreplaced", {})
                and not flags & set("uen") and 0 < row[1] <= TOP and bool(db["qrw"].get(quest)))




# The zone-or-sort numbers of quests that are not about a zone: a class's own quests (their class
# masks), a trade's, and what only happens on a holiday or has no end.
CLASS_SORTS = {-61: 256, -81: 1, -82: 64, -141: 2, -161: 128, -162: 8, -261: 4, -262: 16, -263: 1024}
BATTLEGROUNDS = {2597, 3277, 3358}      # Alterac Valley, Warsong Gulch, Arathi Basin
NO_LEVELING = BATTLEGROUNDS | {-22, -24, -101, -121, -181, -182, -201, -264, -284, -304, -324, -344, -366, -368, -369, -371, -666}
BAG = 18                            # inventory type of a bag
WORN = {*range(1, 18), *range(20, 24), 25, 26, 28} - {4}  # and of what one can wear, shirts and tabards aside
CAPITALS = {1453, 1454, 1455, 1456, 1457, 1458}
NEXT_DOOR = 260                     # yards: givers this close belong to one stop


class Towns:
    """The name of the town, camp or farm at a point, from the borders the game's terrain draws."""

    def __init__(self, borders):
        self.by_continent: dict[int, list[tuple[str, Outline]]] = {}
        for name, continent, size, polygons in sorted(borders, key=lambda b: (b[2], b[0])):
            self.by_continent.setdefault(continent, []).append((name, Outline(0, size, polygons)))

    def at(self, continent: int, x: float, y: float) -> str | None:
        return next((name for name, o in self.by_continent.get(continent, ()) if o.holds(x, y)), None)


def gear(items, sparse: dict, kinds: dict) -> dict[int, list[int]]:
    """Reward -> [inventory type, class, subclass, item level, quality, level to wear it, class mask,
    bag slots] for what can be worn, and for bags."""
    out = {}
    for item in items:
        row, kind = sparse.get(item), kinds.get(item)
        slot = int(row["InventoryType"]) if row else 0
        if not kind or slot not in WORN and slot != BAG:
            continue
        mask = int(row["AllowableClass"])
        out[item] = [slot, int(kind["ClassID"]), int(kind["SubclassID"]), int(row["ItemLevel"]),
                     int(row["OverallQualityID"]), int(row["RequiredLevel"]), mask if mask > 0 else 0,
                     int(row["ContainerSlots"]) if slot == BAG else 0]
    return out


def _hubs(starts: dict[int, tuple], places: Places, towns: Towns) -> tuple[dict, dict]:
    """Quest givers that stand together are one stop: ({number: stop}, {quest: number}). A stop is a
    whole capital, a named town or camp, or else whoever is within NEXT_DOOR of the first giver."""
    def world(p):
        z = places.zones[p[0]]
        return z["map"], z["maxX"] - p[2] * (z["maxX"] - z["minX"]), z["maxY"] - p[1] * (z["maxY"] - z["minY"])
    groups: dict[tuple, list[tuple]] = {}
    loose: dict[int, list[tuple]] = {}
    for spot in sorted(set(starts.values())):
        c, x, y = world(spot)
        town = None if spot[0] in CAPITALS else towns.at(c, x, y)
        if spot[0] in CAPITALS or town:
            groups.setdefault((spot[0], town or ""), []).append(spot)
        else:
            loose.setdefault(spot[0], []).append(spot)
    for zone, spots in loose.items():
        while spots:
            first = max(spots, key=lambda s: (sum(places_apart(world(s), world(o)) < NEXT_DOOR for o in spots), s))
            near = [s for s in spots if places_apart(world(s), world(first)) < NEXT_DOOR]
            groups[zone, f"~{first}"] = near
            spots = [s for s in spots if s not in near]
    hubs, of = {}, {}
    for number, ((zone, town), spots) in enumerate(sorted(groups.items()), 1):
        middle = [sum(s[i] for s in spots) / len(spots) for i in (1, 2)]
        spot = min(spots, key=lambda s: math.dist(s[1:], middle))
        hubs[number] = {"map": zone, "x": round(spot[1], 3), "y": round(spot[2], 3)}
        if town and not town.startswith("~"):
            hubs[number]["name"] = town
        of.update((s, number) for s in spots)
    return hubs, {quest: of[spot] for quest, spot in starts.items()}


def places_apart(a, b) -> float:
    return math.dist(a[1:], b[1:]) if a[0] == b[0] else math.inf


def build(db: dict, places: Places, extra: dict, sparse: dict, kinds: dict) -> dict:
    """`extra`: what comes from ForeverDB_Full, {"objectives": {quest: text}, "towns": [...]}.
    Gives {"quests", "questHubs", "questGear", "questPar"}."""
    q = Quests(db, places, {int(k): v for k, v in extra.get("objectives", {}).items()})
    dungeon_of, raids = {}, set()
    for record in db.get("inst", {}).values():
        areas = record.get("a") or []
        for area in areas:
            dungeon_of[area] = record["n"]
            if record.get("raid"):
                raids.add(area)
        for quest in record.get("q") or []:
            dungeon_of[f"q{quest}"] = record["n"]
            if record.get("raid"):
                raids.add(f"q{quest}")
    started_by = {quest: item for item, quest in db.get("start", {}).items()}
    out, starts, rewards = {}, {}, set()
    for quest in sorted(db["quest"]):
        qx, sort = db["qx"].get(quest), _at(db["qx"].get(quest), 11) or 0
        flags = set(db["qflag"].get(quest, ""))
        if not q.live(quest) or sort in NO_LEVELING or "p" in flags or {sort, f"q{quest}"} & raids:
            continue
        row, pay = db["quest"][quest], db["qrw"][quest]
        xp, copper = _at(pay, 2) or 0, _at(pay, 1) or 0
        choice, fixed = _ids(_at(pay, 3)), _ids(_at(pay, 4))
        start = q.end(db["qg"].get(quest))
        end = q.end(db["qe"].get(quest), start and start[1:])
        if not start and quest not in started_by or not end or not (xp or choice or fixed):
            continue
        doing, walking, stops, elite, kills = q.work(quest, start and start[1:], end[1:])
        text = q.texts.get(quest, "")
        if re.search(r"\b(escort|protect|defend|guide)\b", text, re.I):
            doing += NO_IDEA            # it goes at somebody else's pace
        idle = not stops and not kills and doing <= TALK * 2
        if idle and not (start and q.yards(start[1:], end[1:]) > 60) and not re.match(
                r"\s*(speak|talk|report|return|see|meet|go|take|deliver)\b", text, re.I):
            doing, idle = doing + NO_IDEA, None
        side, some = races(_at(qx, 1))
        skill = _at(qx, 14)
        measured = db.get("qwk", {}).get(quest)
        where = dungeon_of.get(sort) or dungeon_of.get(f"q{quest}")
        def place(e):
            return {"who": q.name(e[0]), "map": e[1], "x": round(e[2], 3), "y": round(e[3], 3)}
        record = {
            "name": row[0], "level": row[1], "min": max(1, row[2] if len(row) > 2 and row[2] else 1),
            "xp": xp, "copper": copper or None, "side": side, "races": some,
            "classes": _at(qx, 2) or CLASS_SORTS.get(sort) or db.get("qclass", {}).get(quest) or None,
            "own": True if sort in CLASS_SORTS or _at(qx, 2) else None,
            "any": _ids(_at(qx, 3)) or None, "all": _ids(_at(qx, 4)) or None, "not": _ids(_at(qx, 5)) or None,
            "crumb": True if "b" in flags else None,
            "start": place(start) if start else None, "item": started_by.get(quest) if not start else None,
            "stop": place(end),
            "go": [{k: v for k, v in dict(map=m, x=round(x, 3), y=round(y, 3), n=n, what=what).items() if v is not None}
                   for m, x, y, n, what in stops[:4]] or None,
            "work": round(doing), "walk": round(walking), "kills": round(kills) or None,
            "took": measured[0] if measured and measured[1] >= 2 else None,
            "guess": True if idle is None else None, "elite": elite or None, "dungeon": where,
            "choice": choice or None, "fixed": fixed or None,
            "skill": [skill[0], skill[1]] if isinstance(skill, list) and len(skill) > 1 and skill[0] else None,
        }
        out[quest] = {k: v for k, v in record.items() if v is not None}
        if start:
            starts[quest] = start[1:]
        rewards.update(choice + fixed)
    # a quest whose forerunner is not a quest anybody can do has none
    for record in out.values():
        for kind in ("any", "all", "not"):
            left = [i for i in record.get(kind, ()) if i in out]
            if left:
                record[kind] = left
            else:
                record.pop(kind, None)
    hubs, of = _hubs(starts, places, Towns([[db["area"][a][0], *rest] for a, *rest in extra.get("towns", ()) if db.get("area", {}).get(a)]))
    for quest, number in of.items():
        out[quest]["hub"] = number
    return {"quests": out, "questHubs": hubs, "questGear": gear(sorted(rewards), sparse, kinds), "questPar": _par(out)}


def pace(record: dict) -> float:
    """XP a minute, the kills counted, up to twice what the quest pays: more is only grinding. Of the walking only half: one goes there for several quests."""
    kill = 45 + 5 * record["level"]
    seconds = record["work"] + record["walk"] / 2
    return (record["xp"] + min(2 * record["xp"], record.get("kills", 0) * kill)) * 60 / max(30, seconds)


def _par(quests: dict) -> dict[int, int]:
    """Level -> what a quest around it usually brings a minute: the yardstick for the good and the bad."""
    out = {}
    for level in range(1, TOP + 1):
        near, reach = [], 1
        while len(near) < 25 and reach < TOP:
            near = sorted(pace(r) for r in quests.values() if abs(r["level"] - level) <= reach
                          and not r.get("dungeon") and not r.get("guess") and r["xp"])
            reach += 1
        out[level] = round(near[len(near) // 2]) if near else 0
    return out
