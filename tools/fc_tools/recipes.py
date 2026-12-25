"""Turn the game's tables and What's Training's data into recipe records."""
from dataclasses import dataclass, field

PROFESSIONS: dict[int, tuple[str, str]] = {
    171: ("Alchemy", "craft"), 164: ("Blacksmithing", "craft"), 333: ("Enchanting", "craft"),
    202: ("Engineering", "craft"), 165: ("Leatherworking", "craft"), 197: ("Tailoring", "craft"),
    185: ("Cooking", "craft"), 129: ("First Aid", "craft"),
    182: ("Herbalism", "gather"), 186: ("Mining", "gather"), 393: ("Skinning", "gather"),
    356: ("Fishing", "gather"),
}

EFFECT_CREATE_ITEM = 24
EFFECT_ENCHANT = 53
EFFECT_LEARN_SPELL = 36
EFFECT_PROFESSION_RANK = 118    # base points x 75 = the highest skill of that rank
ACQUIRE_AUTO = 1
TRIGGER_USE = 0                 # ItemEffect.TriggerType: the item casts its spell when used
BIND_ON_PICKUP = 1
FRIENDLY, EXALTED = 5, 8        # standings on What's Training's scale; ItemSparse counts one lower
HOUR = 3600
COMMON_PLACES = {"Forge", "Anvil", "Cooking Fire"}   # found everywhere, so not worth a line
MAX_FOUND = 3                   # more names than this are ordinary chests, not one place to go
RECIPE_WORDS = ("Schematic: ", "Recipe: ", "Plans: ", "Pattern: ", "Formula: ")

# Spells that are still in the game tables although nothing teaches them: they would stand in
# the lists beside the real recipe, or belong to a game mode Forever does not have. Everything
# else without a known source stays and is marked `unlisted`.
_ZIRI = "Season of Discovery, sold only by Ziri Littlesprocket, who has no place in Forever"
LEFTOVERS: dict[int, str] = {
    818: "the old Basic Campfire, replaced by 1229737",
    1217203: "an old double of Enchant Bracer - Agility, 1248497",
    **dict.fromkeys((435481, 435819, 435827, 435903, 435910, 435956, 435964, 435966, 439156), _ZIRI),
}


@dataclass
class Recipe:
    spell: int
    name: str
    skill_line: int
    yellow: int
    grey: int
    learn: int | None = None
    learn_src: str | None = None
    how: list[str] | None = None
    train_cost: int | None = None
    makes: int | None = None
    makes_count: int = 1
    enchant: bool = False
    mats: list[tuple[int, int]] = field(default_factory=list)
    recipe_items: list[int] = field(default_factory=list)   # the one that teaches it comes first
    trainers: list[int] = field(default_factory=list)       # creatures that teach this recipe
    spec: int | None = None                 # spell ID of the specialisation it needs
    rep: list[tuple[int, int]] = field(default_factory=list)    # (faction, standing 5..8), any one
    favor: int | None = None                # price in Merchant's Favor
    side: str | None = None                 # "A" or "H" when the other side cannot learn it
    from_side: dict[str, str] = field(default_factory=dict)     # quest/vendor -> side it serves
    no_skill: bool = False                  # making it never gives a skill point
    unlisted: bool = False                  # no way to learn it in Forever is known
    low: int | None = None                  # fewest and most made, when the number varies
    high: int | None = None
    place: str | None = None                # where it is made, unless that is common
    cooldown: int | None = None             # seconds between two uses, from one hour up
    found: list[str] = field(default_factory=list)          # named chest, package or object
    found_area: int | None = None
    needs_quest: int | None = None          # quest its vendor asks for


def _int(value) -> int:
    return int(value) if value not in ("", None) else 0


def _range(effect: dict) -> tuple[int, int] | None:
    """The fewest and most items made when the number varies: base points plus or minus half the
    variance. None when it does not vary or the ends are not whole numbers."""
    base, variance = float(effect["EffectBasePointsF"] or 0), float(effect.get("Variance") or 0)
    ends = base - base * variance / 2, base + base * variance / 2
    if variance <= 0 or any(abs(e - round(e)) > 0.01 for e in ends):
        return None
    return round(ends[0]), round(ends[1])


def _reputation(items: list[dict], info: dict) -> list[tuple[int, int]]:
    """The standing a recipe asks for: the item's own record first, else What's Training's.
    More than one pair means any one of them will do. A list of What's Training's that has the
    item's own pair is right, so a second faction in it (which sells a formula of its own) stays."""
    told = [(f, s) for f, s in info.get("rep", ()) if FRIENDLY <= s <= EXALTED]
    for row in items:
        faction, standing = _int(row["MinFactionID"]), _int(row["MinReputation"]) + 1
        if faction and FRIENDLY <= standing <= EXALTED:
            own = (faction, standing)
            return [own] + [pair for pair in told if own in told and pair != own]
    return told


def _sides(info: dict) -> dict[str, str]:
    """Which side the quests and the vendors of a recipe serve, where that is one side only."""
    told, how = info.get("sides", {}), info["how"]
    return {kind: told.get(kind) or told["source"] for kind in ("quest", "vendor")
            if kind in how and (told.get(kind) or told.get("source"))}


def _fill_requirements(rec: Recipe, info: dict | None, items: list[dict], taught: dict) -> None:
    """Everything a recipe asks for besides skill, and who has it. `items`: the game's records
    of its recipe items, the one that teaches it first."""
    info = info or {"how": []}
    needs = (_int(row["RequiredAbility"]) for row in items)
    rec.spec = next((n for n in needs if n), None) or info.get("spec")
    rec.rep = _reputation(items[:1], info)
    rec.favor, rec.needs_quest = info.get("favor"), taught.get("needs_quest")
    rec.side, rec.from_side = info.get("faction"), _sides(info)
    # a plan nobody can trade, from quests or vendors of one side only
    if not rec.side and items and _int(items[0]["Bonding"]) == BIND_ON_PICKUP:
        rec.side = info.get("sides", {}).get("source")
    if rec.side:
        rec.from_side = {}      # "Alliance only" says it already
    if "trainer" in (rec.how or ()):
        rec.trainers = list(dict.fromkeys(taught.get("trainers", ())))
    found = taught.get("found", [])
    names = list(dict.fromkeys(name for name, _ in found))
    if len(names) <= MAX_FOUND:
        # an object called "Schematic: ..." is the recipe itself, lying there
        rec.found = [n for n in names if not n.startswith(RECIPE_WORDS)]
        areas = {area for _, area in found}
        rec.found_area = areas.pop() if len(areas) == 1 else None


def build_recipes(tables: dict[str, list[dict]], wt: dict[int, dict], fixes: dict[int, int],
                  known_items: set[int], taught: dict[int, dict] | None = None,
                  ) -> tuple[dict[int, Recipe], list[str]]:
    """`wt`: whatstraining.load(); `taught`: the recipes of whatstraining.load_sources()."""
    taught = taught or {}
    names = {_int(r["ID"]): r["Name_lang"] for r in tables["SpellName"]}
    reagents = {_int(r["SpellID"]): r for r in tables["SpellReagents"]}
    sparse = {_int(r["ID"]): r for r in tables["ItemSparse"]}
    # `known_items`: ForeverDB item ids that have a name; an item with no name anywhere is "not released"
    named = {i for i, r in sparse.items() if r["Display_lang"]} | known_items

    effects: dict[int, list[dict]] = {}
    teachers: dict[int, list[int]] = {}  # recipe spell -> spells that teach it
    for r in tables["SpellEffect"]:
        effects.setdefault(_int(r["SpellID"]), []).append(r)
        if _int(r["Effect"]) == EFFECT_LEARN_SPELL:
            teachers.setdefault(_int(r["EffectTriggerSpell"]), []).append(_int(r["SpellID"]))

    item_effects = {_int(r["ID"]): (_int(r["SpellID"]), _int(r["TriggerType"]))
                    for r in tables["ItemEffect"]}
    items_of_spell: dict[int, set[tuple[int, int]]] = {}     # spell -> (item, trigger)
    for r in tables["ItemXItemEffect"]:
        spell, trigger = item_effects.get(_int(r["ItemEffectID"]), (None, None))
        if spell is not None:
            items_of_spell.setdefault(spell, set()).add((_int(r["ItemID"]), trigger))

    place_names = {_int(r["ID"]): r["Name_lang"] for r in tables["SpellFocusObject"]}
    made_at = {_int(r["SpellID"]): place_names.get(_int(r["RequiresSpellFocus"]))
               for r in tables["SpellCastingRequirements"] if _int(r["RequiresSpellFocus"])}
    waits = {_int(r["SpellID"]): max(_int(r["RecoveryTime"]), _int(r["CategoryRecoveryTime"])) // 1000
             for r in tables["SpellCooldowns"]}

    records: dict[int, Recipe] = {}
    seen: set[int] = set()
    report: list[str] = []
    for row in tables["SkillLineAbility"]:
        line, spell = _int(row["SkillLine"]), _int(row["Spell"])
        grey = _int(row["TrivialSkillLineRankHigh"])
        if line not in PROFESSIONS or spell in seen:
            continue
        reagent_row = reagents.get(spell)
        if reagent_row is None:
            continue
        mats = [(_int(reagent_row[f"Reagent_{i}"]), _int(reagent_row[f"ReagentCount_{i}"]))
                for i in range(8) if _int(reagent_row[f"Reagent_{i}"]) != 0]
        if not mats:
            continue
        spell_effects = effects.get(spell, [])
        created = next((e for e in spell_effects if _int(e["Effect"]) == EFFECT_CREATE_ITEM), None)
        if grey <= 0 and created is None:
            continue        # no colours and no product: not a recipe a player makes
        seen.add(spell)
        if spell in LEFTOVERS:
            report.append(f"leftover: {spell} {names.get(spell, '')} ({LEFTOVERS[spell]})")
            continue

        rec = Recipe(spell=spell, name=names.get(spell, ""), skill_line=line,
                     yellow=_int(row["TrivialSkillLineRankLow"]), grey=grey, mats=mats)
        rec.no_skill = grey <= 0 or row["NumSkillUps"] == "0"
        if created is not None:
            rec.makes = _int(created["EffectItemType"])
            rec.makes_count = max(1, round(float(created["EffectBasePointsF"] or 0)))
            rec.low, rec.high = _range(created) or (None, None)
        elif any(_int(e["Effect"]) == EFFECT_ENCHANT for e in spell_effects):
            rec.enchant = True

        needed = [m for m, _ in mats] + ([rec.makes] if rec.makes else [])
        if any(i not in named for i in needed):
            report.append(f"unreleased: {spell} {rec.name}")
            continue

        # An item that casts the recipe spell itself when used is the finished enchant on a
        # scroll, not the formula. What's Training names the item that really teaches a recipe;
        # old unused doubles of it can have a lower number, so it goes first.
        acquire = _int(row["AcquireMethod"])
        info = wt.get(spell)
        teach = info.get("teach") if info else None
        items = {i for s in {spell, *teachers.get(spell, [])} for i, trigger in items_of_spell.get(s, ())
                 if not (s == spell and trigger == TRIGGER_USE)} | ({teach} if teach else set())
        rec.recipe_items = sorted((i for i in items if i in sparse and i in named),
                                  key=lambda i: (i != teach, i))
        item_ranks = [_int(sparse[i]["RequiredSkillRank"]) for i in rec.recipe_items
                      if _int(sparse[i]["RequiredSkillRank"]) > 0]
        # the skill the game checks when the player reads the plan
        plan_rank = (_int(sparse[teach]["RequiredSkillRank"]) if teach in rec.recipe_items else 0) \
            or min(item_ranks, default=0)
        if spell in fixes:
            rec.learn, rec.learn_src = fixes[spell], "fix"
        elif acquire == ACQUIRE_AUTO:
            rec.learn, rec.learn_src = 1, "auto"
        elif info and "trainer" not in info["how"] and plan_rank not in (0, info["skill"]):
            # no trainer teaches it, so the plan decides; What's Training still has Classic's number
            rec.learn, rec.learn_src = plan_rank, "item"
        elif info and info["skill"]:
            rec.learn, rec.learn_src = info["skill"], "whatstraining"
        elif item_ranks:
            rec.learn, rec.learn_src = min(item_ranks), "item"
        elif _int(row["MinSkillLineRank"]) > 1:
            rec.learn, rec.learn_src = _int(row["MinSkillLineRank"]), "table"

        if acquire == ACQUIRE_AUTO:
            rec.how = ["auto"]
        elif info:
            rec.how = list(info["how"])
            rec.train_cost = info["cost"]
        else:
            rec.unlisted = True
        _fill_requirements(rec, info, [sparse[i] for i in rec.recipe_items], taught.get(spell, {}))
        place, wait = made_at.get(spell), waits.get(spell, 0)
        rec.place = place if place not in COMMON_PLACES else None
        rec.cooldown = wait if wait >= HOUR else None

        if info and 0 < grey < info["skill"]:
            report.append(f"skill above grey: {spell} {rec.name} "
                          f"(What's Training {info['skill']}, grey {grey})")
        records[spell] = rec
    return records, report


def _teaches(npc: int, line: int, listed: dict[int, int]) -> bool:
    """False for a creature ForeverDB lists under another profession: What's Training gives the
    ranks of Herbalism to Tel'Athir, whom ForeverDB and her own title call an alchemist."""
    return listed.get(npc, line) == line


def build_ranks(tables: dict[str, list[dict]], wt: dict[int, dict], taught: dict[int, dict],
                listed: dict[int, int]) -> dict[int, list[dict]]:
    """Profession -> its rank steps in order: name, `from` (the skill at which it can be
    learned), cap, how, and level, cost, item, quest, trainers and vendors where recorded.
    `listed`: ForeverDB's trainers {creature: profession}."""
    caps = {_int(r["SpellID"]): round(float(r["EffectBasePointsF"] or 0)) * 75
            for r in tables["SpellEffect"] if _int(r["Effect"]) == EFFECT_PROFESSION_RANK}
    line_of = {_int(r["Spell"]): _int(r["SkillLine"]) for r in tables["SkillLineAbility"]}
    out: dict[int, list[dict]] = {}
    for spell, row in wt.items():
        line, cap = line_of.get(spell), caps.get(spell)
        if "rank" not in row or line not in PROFESSIONS or not cap:
            continue
        who = taught.get(spell, {})
        how = "book" if row.get("teach") else row["how"][0]
        step = {"name": row["rank"], "from": row["skill"], "cap": cap, "how": how,
                "level": row.get("level"), "cost": row["cost"], "item": row.get("teach"),
                "quest": who["quests"][0]["name"] if who.get("quests") else None,
                "trainers": [n for n in who.get("trainers", ()) if _teaches(n, line, listed)],
                "vendors": who.get("vendors")}
        out.setdefault(line, []).append({k: v for k, v in step.items() if v})
    # What's Training has no row for the first rank; every trainer of the profession teaches it
    first = {"name": "Apprentice", "from": 1, "cap": 75, "how": "trainer"}
    return {line: [dict(first)] + sorted(steps, key=lambda s: s["cap"])
            for line, steps in sorted(out.items())}


def build_trainers(listed: dict[int, int], line_of: dict[int, int], wt: dict[int, dict],
                   taught: dict[int, dict], by_hand: dict) -> tuple[
                       dict[int, list[int]], dict[int, list[int]], dict[int, int]]:
    """(ordinary, special, train_of). ordinary: profession -> creatures any player can learn it
    from: ForeverDB's `listed` {creature: profession}, whoever teaches one of its ranks, and the
    ones entered `by_hand` (content/trainers.json). special: specialisation -> the creatures that
    teach its recipes, and nobody else's. train_of: creature -> the one profession its page names."""
    special: dict[int, set[int]] = {}
    ordinary: dict[int, set[int]] = {}
    train_of = {npc: line for npc, line in listed.items() if line in PROFESSIONS}
    ranks: list[tuple[int, int]] = []
    for spell, who in taught.items():
        row, line = wt.get(spell, {}), line_of.get(spell)
        if line not in PROFESSIONS:
            continue
        for npc in who.get("trainers", ()):
            if row.get("spec"):
                special.setdefault(row["spec"], set()).add(npc)
                train_of.setdefault(npc, line)
            elif "rank" in row and _teaches(npc, line, listed):
                ranks.append((npc, line))
    ranks += [(npc, int(line)) for line, npcs in by_hand.items() if line.isdigit() for npc in npcs]
    for npc, line in ranks:
        train_of.setdefault(npc, line)
    for line, npcs in by_hand.get("someRecipes", {}).items():
        for npc in npcs:
            train_of.setdefault(npc, int(line))
    specialists = set().union(*special.values()) - {npc for npc, _ in ranks}
    for npc, line in [(n, l) for n, l in listed.items() if l in PROFESSIONS] + ranks:
        if npc not in specialists:
            ordinary.setdefault(line, set()).add(npc)
    return ({line: sorted(npcs) for line, npcs in sorted(ordinary.items())},
            {spell: sorted(npcs) for spell, npcs in sorted(special.items())}, train_of)
