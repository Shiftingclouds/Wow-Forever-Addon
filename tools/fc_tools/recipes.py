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
ACQUIRE_AUTO = 1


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
    recipe_items: list[int] = field(default_factory=list)


def _int(value) -> int:
    return int(value) if value not in ("", None) else 0


def build_recipes(tables: dict[str, list[dict]], wt: dict[int, dict], fixes: dict[int, int],
                  known_items: set[int]) -> tuple[dict[int, Recipe], list[str]]:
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

    effect_spell = {_int(r["ID"]): _int(r["SpellID"]) for r in tables["ItemEffect"]}
    items_of_spell: dict[int, set[int]] = {}
    for r in tables["ItemXItemEffect"]:
        spell = effect_spell.get(_int(r["ItemEffectID"]))
        if spell is not None:
            items_of_spell.setdefault(spell, set()).add(_int(r["ItemID"]))

    records: dict[int, Recipe] = {}
    seen: set[int] = set()
    report: list[str] = []
    for row in tables["SkillLineAbility"]:
        line, spell = _int(row["SkillLine"]), _int(row["Spell"])
        grey = _int(row["TrivialSkillLineRankHigh"])
        if line not in PROFESSIONS or grey <= 0 or spell in seen:
            continue
        reagent_row = reagents.get(spell)
        if reagent_row is None:
            continue
        mats = [(_int(reagent_row[f"Reagent_{i}"]), _int(reagent_row[f"ReagentCount_{i}"]))
                for i in range(8) if _int(reagent_row[f"Reagent_{i}"]) != 0]
        if not mats:
            continue
        seen.add(spell)

        rec = Recipe(spell=spell, name=names.get(spell, ""), skill_line=line,
                     yellow=_int(row["TrivialSkillLineRankLow"]), grey=grey, mats=mats)
        spell_effects = effects.get(spell, [])
        created = next((e for e in spell_effects if _int(e["Effect"]) == EFFECT_CREATE_ITEM), None)
        if created is not None:
            rec.makes = _int(created["EffectItemType"])
            rec.makes_count = max(1, round(float(created["EffectBasePointsF"] or 0)))
        elif any(_int(e["Effect"]) == EFFECT_ENCHANT for e in spell_effects):
            rec.enchant = True

        needed = [m for m, _ in mats] + ([rec.makes] if rec.makes else [])
        if any(i not in named for i in needed):
            report.append(f"unreleased: {spell} {rec.name}")
            continue

        taught_by = {spell, *teachers.get(spell, [])}
        rec.recipe_items = sorted(i for s in taught_by for i in items_of_spell.get(s, ())
                                  if i in sparse and i in named)

        acquire = _int(row["AcquireMethod"])
        info = wt.get(spell)
        item_ranks = [_int(sparse[i]["RequiredSkillRank"]) for i in rec.recipe_items
                      if _int(sparse[i]["RequiredSkillRank"]) > 0]
        if spell in fixes:
            rec.learn, rec.learn_src = fixes[spell], "fix"
        elif acquire == ACQUIRE_AUTO:
            rec.learn, rec.learn_src = 1, "auto"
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

        if info and info["skill"] > grey:
            report.append(f"skill above grey: {spell} {rec.name} "
                          f"(What's Training {info['skill']}, grey {grey})")
        records[spell] = rec
    return records, report
