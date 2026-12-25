"""Judge ForeverDB's raw rows about one item: which sellers are always there and take gold, which
creatures are worth naming first, and what else is known (quests, containers, disenchanting).
`sources.build_sources` puts the answers into the pack; `farms.build` shares `contradicted` and `Skins`."""
import math
import re
from collections import Counter

# Sellers in the game's tables that stand nowhere in the world: Bow Guy, Temp Poisoning Vendor
# Dwarf, Temp Reagent Vendor Dwarf, Wazza, World Guild Tabbard Vendor, World Reagent Vendor,
# World Mount Vendor, World Horse Vendor, Ziri Littlesprocket. Other sellers without a map spot
# are real people inside dungeons, so having no spot is not enough to leave one out.
# The Beast and Ras Frostwhisper (the last two) are bosses who sell nothing: each has a piece of
# himself among his goods. Other bosses do sell (Stomper Kreeg's drinks), so no rule fits them all.
PLACEHOLDERS = {2286, 3559, 3564, 4443, 5061, 5062, 7747, 7748, 217689, 10430, 10508}

# Occasions a creature can be tied to in ForeverDB (`nevent`, named by `gevent`): the start of the
# name there -> the words of the pages. Only real occasions are listed: the table also holds
# ordinary things such as "Night" and the hourly bells.
OCCASIONS = (
    ("Darkmoon Faire", "the Darkmoon Faire"), ("Feast of Winter Veil", "the Feast of Winter Veil"),
    ("Lunar Festival", "the Lunar Festival"), ("Children's Week", "Children's Week"),
    ("Harvest Festival", "the Harvest Festival"), ("Hallow's End", "Hallow's End"),
    ("Midsummer Fire Festival", "the Midsummer Fire Festival"),
    ("Stranglethorn Fishing Extravaganza", "the Stranglethorn Fishing Extravaganza"),
    ("July 4th Fireworks", "the fireworks holidays"), ("September 30th", "the fireworks holidays"),
    ("Elemental Invasion", "the Elemental Invasion"), ("Scourge Invasion", "the Scourge Invasion"))
# The same by a creature's title. The Abyssal Council of Silithus comes only when players summon
# one of them at a Wind Stone.
TITLES = (("Darkmoon Faire", "the Darkmoon Faire"), ("Abyssal", "a summoning at a Wind Stone"))
BLACK_MARKET = "Agent of the Black Market"

# A recorded price a little under the game's own is a buyer's reputation discount, so the game's
# price stands. One this many times above it is a price the seller sets himself.
DEARER = 1.2

ENOUGH_LOOTS = 20     # as in farms.py: a chance from fewer loots than this says little
UNCOUNTED = 0.25      # weight of a chance from old databases, with no Forever loots behind it
MAX_SPAWNS = 12       # as in farms.py: more spawns than this do not make a creature easier to find
SURELY_SEEN = 4.6     # expected this often and never seen: the old chance is wrong (99 in 100)

QUEST_CLASS = 12      # ForeverDB item class of quest items
MAX_NAMES = 3         # quests or containers named for one item

CAPITALS = {1453: "A", 1455: "A", 1457: "A", 1454: "H", 1456: "H", 1458: "H"}
# The officers' halls in Stormwind and Orgrimmar: worlds of their own (Map.csv calls them "Alliance
# PVP Barracks" and "Horde PVP Barracks"), so who stands there has no place on a zone's map.
HALLS = {449: "A", 450: "H"}


# ------------------------------------------------------------------------------------- sellers

def recorded_price(db: dict, npc: int, item: int) -> float | None:
    """What one of the item cost at this seller, in copper, not rounded; None when not recorded."""
    x = db.get("vendx", {}).get(npc, {}).get(item)
    if x and x.get("p") is not None:
        return x["p"] / (x.get("s") or 1)
    v = db.get("vp", {}).get(npc, {}).get(item)
    if not v or v[0] is None:
        return None
    return v[0] / (v[1] if len(v) > 1 and v[1] else 1)


def occasions(db: dict) -> dict[int, str]:
    """Creature -> the occasion it is there for ("the Darkmoon Faire"), for those not always there."""
    names = db.get("gevent", {})
    out = {}
    for npc, events in db.get("nevent", {}).items():
        for event in events if isinstance(events, list) else [events]:
            phrase = next((p for start, p in OCCASIONS if (names.get(event) or "").startswith(start)), None)
            if phrase:
                out[npc] = phrase
                break
    for npc, row in db.get("npc", {}).items():
        title = row[1] or "" if row and len(row) > 1 else ""
        out.update({npc: phrase for part, phrase in TITLES if part in title})
    return out


def _shut(db: dict, raids: list[dict], key: str) -> str | None:
    """The closed raid the creature or object `key` stands in, when it was met nowhere else."""
    raid_of = {r["map"]: r["raid"] for r in raids}
    maps = {group[0] for group in db.get("spw", {}).get(key, ())}
    if maps and maps <= raid_of.keys() and not db.get("spm", {}).get(key) and not db.get("ind", {}).get(key):
        return raid_of[min(maps)]
    return None


def closed_objects(db: dict, raids: list[dict]) -> dict[int, str]:
    """Object (chest, herb, vein) -> the raid that is not open yet it stands in."""
    found = {obj: _shut(db, raids, f"o{obj}") for obj in db.get("obj", {})} if raids else {}
    return {obj: raid for obj, raid in found.items() if raid}


def closed(db: dict, raids: list[dict]) -> dict[int, str]:
    """Creature -> the raid it stands in, for raids that are not open yet. `raids`: [{map, raid,
    creatures}] from content/corrections.json, `creatures` being those of the raid that ForeverDB
    has no place for. Whoever was also met anywhere else can be reached and is left out; a second
    number of the same creature without any place belongs to the raid as well."""
    if not raids:
        return {}
    by_hand = {npc: r["raid"] for r in raids for npc in r.get("creatures", ())}
    out, copies, elsewhere = {}, [], set()
    for npc, row in db.get("npc", {}).items():
        name, key = row[0] if row else None, f"c{npc}"
        raid = by_hand.get(npc) or _shut(db, raids, key)
        if raid:
            out[npc] = raid
        elif any(db.get(table, {}).get(key) for table in ("spw", "spm", "ind")):
            elsewhere.add(name)
        elif name:
            copies.append((npc, name))
    raid_of_name = {db["npc"][npc][0]: raid for npc, raid in out.items() if db["npc"][npc]}
    out.update({npc: raid_of_name[name] for npc, name in copies
                if name in raid_of_name and name not in elsewhere})
    return out


def not_open(raid: str) -> str:
    return f"in {raid}, not open yet"


def only(phrase: str) -> str:
    """"the Darkmoon Faire" -> "Darkmoon Faire only"."""
    return re.sub("^the ", "", phrase) + " only"


class Sellers:
    """Sorts an item's sellers. `currencies`: name of a currency -> the sellers known to take it
    (content/corrections.json); `by_hand`: item -> sellers entered by hand, whose price is not
    recorded; `favor`: item -> its price in Merchant's Favor; `raids`: the closed raids, as
    `closed` takes them."""

    def __init__(self, db: dict, currencies: dict | None = None, by_hand: dict | None = None,
                 favor: dict[int, int] | None = None, raids: list[dict] | None = None):
        self.db, self.by_hand, self.favor = db, by_hand or {}, favor or {}
        self.closed = closed(db, raids or [])
        self.takes = {npc: name for name, npcs in (currencies or {}).items() for npc in npcs}
        self.occasion = occasions(db)
        self.black_market = {n for n, r in db.get("npc", {}).items()
                             if r and len(r) > 1 and r[1] == BLACK_MARKET}
        goods, gold = Counter(), set()
        for table in ("vp", "vendx"):
            for npc, sold in db.get(table, {}).items():
                for item in sold:
                    price = recorded_price(db, npc, item)
                    if price is not None:
                        goods[npc] += 1
                        if price > 0:
                            gold.add(npc)
        # sellers with several goods and not one of them for gold
        self.never_gold = {n for n, count in goods.items() if count > 1 and n not in gold}

    def currency(self, item: int, npcs: list[int], buy: int) -> str | None:
        """What the item is bought with when not with gold, else None. A price of 0 at every seller
        means another currency; the game table still holds a copper price for such items."""
        prices = [p for p in (recorded_price(self.db, n, item) for n in npcs) if p is not None]
        if not npcs or any(p > 0 for p in prices):
            return None
        if item in self.favor:
            return "Merchant's Favor"
        named = [self.takes[n] for n in npcs if n in self.takes]
        if prices:
            if named:
                return named[0]
            # with no price in the game table either, one seller's lone 0 may as well mean free
            return "a special currency" if buy > 0 or any(n in self.never_gold for n in npcs) else None
        if len(named) == len(npcs) and all(n in self.never_gold for n in npcs):
            return named[0]
        return None

    def fields(self, item: int, npcs: list[int], buy: int, per: int) -> dict:
        """The seller fields of the item's record. `buy` and `per`: the game's price for `per` of
        the item. `vendors` holds only sellers who are always there and take gold; the others are
        in `special`, each with the reason."""
        if not npcs:
            return {}
        out: dict = {}
        currency = self.currency(item, npcs, buy)
        if currency:
            out["currency"] = currency
            if self.favor.get(item):
                out["favor"] = self.favor[item]
        per = max(1, per)
        unit = buy / per if buy > 0 and any(n not in self.by_hand.get(item, ()) for n in npcs) else None

        def price(npc):
            own = recorded_price(self.db, npc, item)
            return own if own and (unit is None or own > DEARER * unit) else unit

        vendors, special, prices = [], [], []
        for npc in npcs:
            why = []
            if currency:
                why.append(f"for {out['favor']} {currency}" if "favor" in out else f"for {currency}")
            shut = self.closed.get(npc)
            occasional = shut or npc in self.occasion or npc in self.black_market
            if shut:
                why.append(not_open(shut))
            elif npc in self.black_market:
                why.append("black market")
            elif npc in self.occasion:
                why.append(only(self.occasion[npc]))
            if why:
                entry = {"npc": npc, "why": ", ".join(why)}
                if occasional:
                    entry["occasional"] = True
                if not currency and not shut and price(npc):
                    entry["price"] = _whole(price(npc))
                special.append(entry)
                continue
            entry = {"npc": npc}
            own = recorded_price(self.db, npc, item)
            if own:
                entry["price"] = math.ceil(own)
            vendors.append(entry)
            if unit is not None:
                prices.append(price(npc))
        if vendors:
            out["vendors"] = vendors
        if special:
            out["special"] = special
        if prices:
            out["vendorPrice"] = _whole(min(prices))
            if min(prices) == unit and buy % per:
                # a whole number of copper only buys a stack (arrows): keep what the stack costs
                out["stack"], out["stackPrice"] = per, buy
        return out


def _whole(price: float) -> int | float:
    return int(price) if price == int(price) else round(price, 4)


def side_of(faction: str | None, spots: list, serves: bool, worlds=()) -> str | None:
    """The one side ("A" or "H") a creature serves. Someone who sells or teaches and stands only in
    the capitals of one side, or without a place on a map in its officers' hall, serves that side,
    whatever the faction table says: the other side cannot walk in. `worlds`: the world maps of the
    creature's spawn points."""
    if faction in ("A", "H"):
        return faction
    sides = {CAPITALS.get(s[0]) for s in spots} or {HALLS.get(w) for w in worlds}
    return sides.pop() if serves and len(sides) == 1 else None


# --------------------------------------------------------------------------------------- drops

def loots(db: dict, key: str) -> int:
    """How many loots of a creature ("c<npc>") or object ("o<obj>") were recorded in Forever."""
    seen = db.get("seen", {}).get(key)
    return next(iter(seen.values()))[1] if seen else 0


def contradicted(db: dict, npc: int, item: int, rate: float) -> bool:
    """True when Forever's own loots show the chance (in hundredths of a percent, from an old
    database) to be wrong: the item was to be expected several times and never came. Quest items
    drop only during their quest, so callers leave those out."""
    key = f"c{npc}"
    if item in db.get("seen", {}).get(key, ()):
        return False
    return loots(db, key) * rate / 10000 >= SURELY_SEEN


def is_quest_item(db: dict, item: int) -> bool:
    row = db.get("item", {}).get(item) or ()
    return len(row) > 4 and row[4] == QUEST_CLASS


def creature_rows(db: dict, item: int, named, item_sellers=(), quest: bool = False,
                  name: str = "") -> list[dict]:
    """The creatures that drop an item: [{npc, pct, n, of}], in ForeverDB's order. `n` of `of`
    recorded loots held the item (only when it was seen). Left out: creatures not in `named`,
    shopkeepers listed as dropping their own goods, chances that Forever's loots contradict, and
    the drops of the Season of Discovery's "Waylaid Supplies", which Forever does not have."""
    if name.startswith("Waylaid Supplies:"):
        return []
    flat = db.get("drop", {}).get(item, ())
    quest = quest or is_quest_item(db, item)
    out = []
    for i in range(0, len(flat) - 1, 2):
        npc, rate = flat[i], flat[i + 1]
        if npc not in named or (rate == 0 and npc in item_sellers):
            continue
        if not quest and contradicted(db, npc, item, rate):
            continue
        row = {"npc": npc, "pct": rate / 100}
        seen = db.get("seen", {}).get(f"c{npc}", {}).get(item)
        if seen and seen[0] > 0 and seen[1] > 0:
            row["n"], row["of"] = seen[0], seen[1]
            if seen[1] >= ENOUGH_LOOTS:
                row["pct"] = max(0.01, round(100 * seen[0] / seen[1], 2))
        out.append(row)
    return out


def skinned(db: dict, item: int) -> bool:
    """False for food, weapons, armour, cloth (7, 5) and meat and eggs (7, 8): ForeverDB lists a few
    as skinned from a creature because someone skinned the corpse he had just looted them from."""
    row = db.get("item", {}).get(item) or ()
    kind = row[4] if len(row) > 4 else None
    return kind not in (0, 2, 4) and not (kind == 7 and len(row) > 5 and row[5] in (5, 8))


class Skins:
    """What the creatures are skinned for, with the chances that can be right. ForeverDB gives no
    counts here, only a chance (in hundredths of a percent), but the chances give some away:
    a skinned animal yields one thing, so those of one creature cannot add up to much over 100%;
    and 1/1, 1/2 ... 1/6, or a creature all of whose chances are parts of six or fewer, come from
    that many animals."""
    TOO_MUCH = 13000
    FEW = 6

    def __init__(self, db: dict):
        self.db = db
        self.chances: dict[int, list[int]] = {}
        for item, flat in db.get("skin", {}).items():
            if skinned(db, item):
                for npc, rate in zip(flat[::2], flat[1::2]):
                    self.chances.setdefault(npc, []).append(rate)

    def _doubtful(self, npc: int, rate: int) -> bool:
        def part(rate, of):                  # is it a whole number of that many animals?
            return any(abs(rate - 10000 * n / of) < 1 for n in range(1, of + 1))
        chances = self.chances[npc]
        return (sum(chances) > self.TOO_MUCH
                or any(abs(rate - 10000 / of) < 1 for of in range(1, self.FEW + 1))
                or any(all(part(c, of) for c in chances) for of in range(1, self.FEW + 1)))

    def rows(self, item: int, named) -> list[dict]:
        """The creatures an item is skinned from: [{npc, pct}], in ForeverDB's order. A chance not
        to be believed is 0 (not recorded); `listed` keeps it, for the order among such rows."""
        flat = self.db.get("skin", {}).get(item, ()) if skinned(self.db, item) else ()
        return [{"npc": npc, "pct": 0, "listed": rate / 100} if self._doubtful(npc, rate)
                else {"npc": npc, "pct": rate / 100}
                for npc, rate in zip(flat[::2], flat[1::2]) if npc in named]


def spawns(db: dict, npc: int) -> int:
    """How many places the creature was recorded at."""
    marked = sum(len(flat) // 2 for flat in db.get("spm", {}).get(f"c{npc}", {}).values())
    stored = sum((len(group) - 1) // 2 for group in db.get("spw", {}).get(f"c{npc}", ()))
    return max(marked, stored)


def _weight(row: dict) -> float:
    """How far a chance is to be believed. Squared, so that one lucky kill (100%) falls behind a
    counted 5%, while 10 loots still say something."""
    return min(1, row["of"] / ENOUGH_LOOTS) ** 2 if "of" in row else UNCOUNTED


def _chance(row: dict) -> float:
    return row["pct"] or row.get("listed", 0)


def best_creatures(db: dict, rows: list[dict], limit: int, occasion=(), closed=()) -> list[dict]:
    """The creatures to name for an item, the most useful first: a good chance, well counted, and
    many of them about, as the Farms page ranks its places. A chance that is not recorded comes
    after those that are; guards, townsfolk and others with a side come after creatures unless
    their loots were counted, and a creature of some occasion (`occasion`) after all others.
    Last are those of raids that are not open (`closed`): nobody can get there.
    An elite or boss with only an old chance is hard to find and to kill, so it counts for less."""
    people = db.get("nfac", {})

    def key(row):
        npc = db.get("npc", {}).get(row["npc"]) or ()
        hard = "of" not in row and len(npc) > 4 and npc[4]
        about = max(1, min(MAX_SPAWNS, spawns(db, row["npc"])))
        return (row["npc"] in closed, row["npc"] in occasion, "of" not in row and row["npc"] in people,
                row["pct"] == 0, -_chance(row) * _weight(row) * (0.4 if hard else 1) * math.sqrt(about), row["npc"])
    return [{k: v for k, v in row.items() if k != "listed"} for row in sorted(rows, key=key)[:limit]]


def best_items(rows: list[dict], limit: int) -> list[dict]:
    """The same for one creature's page: its drops ({item, pct, n, of}), most certain first."""
    return sorted(rows, key=lambda r: (r["pct"] == 0, -_chance(r) * _weight(r), r["item"]))[:limit]


def clams(db: dict, item: int, drops: list[dict], names: dict[int, str], named) -> list[str]:
    """The clams that are the better way to a pearl or to clam meat than the creatures in `drops`,
    likeliest first. The sea creatures drop the clams far more often than they are said to drop
    the pearl itself. Only a counted chance is a match for that: those that are merely listed come
    from players who had opened the clam they had just looted."""
    flat = db.get("idrop", {}).get(item, ())
    found: dict[str, tuple] = {}
    for clam, rate in zip(flat[::2], flat[1::2]):
        name = names.get(clam) or ""
        if name.endswith(" Clam"):
            dropped = [r["pct"] * _weight(r) for r in creature_rows(db, clam, named)]
            if dropped:                      # else no one knows where to find that clam
                found[name] = rate, rate / 10000 * max(dropped)
    counted = max((r["pct"] for r in drops if r.get("of", 0) >= ENOUGH_LOOTS), default=0)
    if max((pct for _, pct in found.values()), default=0) <= counted:
        return []
    return sorted(found, key=lambda n: (-found[n][0], n))[:MAX_NAMES]


# ------------------------------------------------------------------------------ gathering nodes

class NodeLoots:
    """How often the gathering nodes of one name were looted, and which items came."""
    MIN_LOOTS, MIN_RATE = 9, 2000     # hundredths of a percent

    def __init__(self, db: dict, node_names: set[str]):
        self.count: Counter = Counter()
        self.items: dict[str, set[int]] = {}
        for obj, row in db.get("obj", {}).items():
            if row and row[0] in node_names:
                self.count[row[0]] += loots(db, f"o{obj}")
                self.items.setdefault(row[0], set()).update(db.get("seen", {}).get(f"o{obj}", ()))

    def rules_out(self, name: str, item: int, rate: float) -> bool:
        """True when an old high chance is not borne out by a fair number of Forever loots."""
        return (rate >= self.MIN_RATE and self.count[name] >= self.MIN_LOOTS
                and item not in self.items.get(name, ()))


def wearable(db: dict, item: int) -> bool:
    """Armour, a weapon or jewellery (ForeverDB's inventory type): never grows on a herb."""
    row = db.get("item", {}).get(item) or ()
    return len(row) > 6 and bool(row[6])


# ------------------------------------------------------------- quests, containers and the rest

FISHED_FROM = re.compile(r"^(School of |Floating (Wreckage|Debris)$|Fishing Bobber$|Oil Spill$"
                         r"|Patch of Elemental Water$)|(School|Swarm)$")
# names of things that are not in the game
UNREAL = re.compile(r"\bdeprecated\b|\bunused\b|\[ph\]|^monster - |\bplaceholder\b|\bdnd\b|^<"
                    r"|(?-i:\bOLD\b)", re.I)
TEST = re.compile(r"\btest\b", re.I)
# creatures the game's makers named for themselves: "<TXT>...", "GONG BOY DND DNR" (do not delete)
MAKERS = re.compile(r"^<|\bDND\b")


def unreal(name: str | None) -> bool:
    """A test, retired or placeholder item or object, judged by its name."""
    return not name or bool(UNREAL.search(name) or TEST.search(name))


def quest_fields(db: dict, item: int) -> dict:
    """`quests`: names of the quests that give the item, and `questSide` when only one side can do
    them. Quests that are unused, gone, or missing from the Forever client are left out."""
    names, sides = [], set()
    for quest in db.get("rew", {}).get(item, ()):
        row, flags = db.get("quest", {}).get(quest), db.get("qflag", {}).get(quest) or ""
        # "Test of Faith" and the like are real quests, so "test" says nothing here
        if (not isinstance(row, list) or not row or not row[0] or UNREAL.search(row[0]) or "u" in flags
                or quest in db.get("qgone", {}) or quest in db.get("qnoclient", {})):
            continue
        if row[0] not in names:
            names.append(row[0])
        sides.add("A" if "A" in flags else "H" if "H" in flags else None)
    if not names:
        return {}
    out = {"quests": names[:MAX_NAMES]}
    if len(sides) == 1 and None not in sides:
        out["questSide"] = sides.pop()
    return out


SEASON = range(190000, 245000)     # item numbers of the Season of Discovery


def _left_over(db: dict, item: int) -> bool:
    """A Season of Discovery bag that nothing in ForeverDB gives: very likely not in Forever."""
    return item in SEASON and not any(item in db.get(t, {}) for t in ("vend", "drop", "odrop", "idrop", "rew"))


def container_fields(db: dict, item: int, name: str, item_names: dict[int, str], node_names=(),
                     shut: dict[int, str] | None = None) -> dict:
    """`inside`: names of the chests, bags and other things the item is found in, likeliest first;
    `fished`: it comes up on a fishing line; `ground`: the item itself lies in the world, with the
    zones it lies in, most places first. Objects never recorded anywhere are left out, and so are
    gathering nodes: what they really give is in `nodes`. `shut`: the objects of closed raids; they
    come last and say so. An item that lies only in such a raid has a `note` in place of `ground`."""
    shut, last, away = shut or {}, set(), None
    found: dict[str, int] = {}
    ground: Counter | None = None
    fished = False
    flat = db.get("odrop", {}).get(item, ())
    for i in range(0, len(flat) - 1, 2):
        row = db.get("obj", {}).get(flat[i])
        label = row[0] if row else None
        key = f"o{flat[i]}"
        if label and FISHED_FROM.search(label):
            fished = True
        elif (label not in node_names and not unreal(label)
              and any(db.get(t, {}).get(key) for t in ("spm", "spw", "seen"))):
            if label != name:
                if flat[i] in shut:
                    label = f"{label} ({not_open(shut[flat[i]])})"
                    last.add(label)
                found[label] = max(found.get(label, 0), flat[i + 1])
            elif flat[i] in shut:
                away = shut[flat[i]]
            elif item not in SEASON:
                ground = Counter() if ground is None else ground
                ground.update({m: len(xy) // 2 for m, xy in db.get("spm", {}).get(key, {}).items()})
    flat = db.get("idrop", {}).get(item, ())
    for i in range(0, len(flat) - 1, 2):
        label = item_names.get(flat[i])
        if label != name and not unreal(label) and not _left_over(db, flat[i]):
            found[label] = max(found.get(label, 0), flat[i + 1])
    out: dict = {"fished": True} if fished else {}
    if found:
        out["inside"] = sorted(found, key=lambda n: (n in last, -found[n], n))[:MAX_NAMES]
    if ground is not None:
        out["ground"] = sorted(ground, key=lambda m: (-ground[m], m))[:MAX_NAMES]
    elif away:
        out["note"] = "Picked up from the ground " + not_open(away)
    return out


def disenchanting(db: dict) -> dict[int, dict]:
    """Enchanting material -> {quality, low, high}: the quality and the item levels of the armour
    and weapons that give it. `drule` holds the client's brackets of item levels, `idis` which
    table each item uses and `dloot` what the table gives. A bracket counts when the material is
    one of its ordinary results (a shard's 5% from uncommon items is luck, not a source), and only
    the quality that gives it most often is named. No `high` means "and up"."""
    rules = db.get("drule", [])
    rules = rules.values() if isinstance(rules, dict) else rules
    brackets = sorted({(r[2], r[3], r[4]) for r in rules})
    uses: dict[tuple, Counter] = {}
    for item, table in db.get("idis", {}).items():
        row = db.get("item", {}).get(item)
        if not row or len(row) < 4 or not row[3]:
            continue
        for quality, low, high in brackets:
            if row[1] == quality and low <= row[3] <= high:
                uses.setdefault((table, quality), Counter())[low, high] += 1
    results: dict[int, dict[int, list]] = {}
    for (table, quality), counted in uses.items():
        if sum(counted.values()) < 10:
            continue            # a few odd items of another quality share the table
        low, high = counted.most_common(1)[0][0]
        for material, chance, *_ in db.get("dloot", {}).get(table, ()):
            if chance >= 1500:
                results.setdefault(material, {}).setdefault(quality, []).append((chance, low, high))
    out = {}
    for material, by_quality in results.items():
        quality = min(by_quality, key=lambda q: (-max(r[0] for r in by_quality[q]), q))
        rows = by_quality[quality]
        out[material] = {"quality": quality, "low": min(r[1] for r in rows)}
        if max(r[2] for r in rows) < 99:
            out[material]["high"] = max(r[2] for r in rows)
    return out
