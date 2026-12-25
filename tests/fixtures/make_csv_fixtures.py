"""Regenerate tests/fixtures/csv/*.csv by filtering the real game tables.

Usage (from the repository root):
    .venv/Scripts/python.exe tests/fixtures/make_csv_fixtures.py [build]

Reads .cache/wago/<build>/<Table>.csv (downloaded by fc_tools.wago) and keeps the real
header row plus only the rows the test recipes need.
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUILD = sys.argv[1] if len(sys.argv) > 1 else "1.60.1.71542"
SRC = ROOT / ".cache" / "wago" / BUILD
OUT = ROOT / "tests" / "fixtures" / "csv"

# 2331 Minor Mana Potion, 2329 Elixir of Minor Strength, 2963 Bolt of Linen Cloth, 2387 Linen Cloak,
# 3275 Linen Bandage, 7418 Enchant Bracer - Inferior Stamina, 44950 (taught by item 34261).
SPELLS = {2331, 2329, 2963, 2387, 3275, 7418, 44950}


def load(name):
    with open(SRC / f"{name}.csv", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames, list(reader)


def write(name, header, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / f"{name}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=header, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"{name}: {len(rows)} rows")


def ids(rows, col):
    return {int(r[col]) for r in rows}


def main():
    h, sla = load("SkillLineAbility")
    sla = [r for r in sla if int(r["Spell"]) in SPELLS]
    write("SkillLineAbility", h, sla)
    lines = ids(sla, "SkillLine")

    h, rows = load("SkillLine")
    write("SkillLine", h, [r for r in rows if int(r["ID"]) in lines])

    h, reagents = load("SpellReagents")
    reagents = [r for r in reagents if int(r["SpellID"]) in SPELLS]
    write("SpellReagents", h, reagents)

    h, rows = load("SpellName")
    write("SpellName", h, [r for r in rows if int(r["ID"]) in SPELLS])

    h, effects = load("SpellEffect")
    own = [r for r in effects if int(r["SpellID"]) in SPELLS]
    teachers = [r for r in effects
                if r["Effect"] == "36" and int(r["EffectTriggerSpell"] or 0) in SPELLS]
    teacher_spells = ids(teachers, "SpellID")
    write("SpellEffect", h, own + [r for r in teachers if r not in own])

    h, rows = load("SpellCooldowns")
    write("SpellCooldowns", h, [r for r in rows if int(r["SpellID"]) in SPELLS])
    h, rows = load("SpellCastingRequirements")
    needs = [r for r in rows if int(r["SpellID"]) in SPELLS]
    write("SpellCastingRequirements", h, needs)
    places = ids(needs, "RequiresSpellFocus")
    h, rows = load("SpellFocusObject")
    write("SpellFocusObject", h, [r for r in rows if int(r["ID"]) in places])

    # teaching items: an item effect whose spell is the recipe, or a spell that teaches it
    h, ie = load("ItemEffect")
    wanted = SPELLS | teacher_spells
    ie = [r for r in ie if int(r["SpellID"]) in wanted]
    write("ItemEffect", h, ie)
    effect_ids = ids(ie, "ID")
    h, ixie = load("ItemXItemEffect")
    ixie = [r for r in ixie if int(r["ItemEffectID"]) in effect_ids]
    write("ItemXItemEffect", h, ixie)

    items = ids(ixie, "ItemID")
    for r in reagents:
        for i in range(8):
            if int(r[f"Reagent_{i}"]):
                items.add(int(r[f"Reagent_{i}"]))
    for r in own:
        if r["Effect"] == "24":
            items.add(int(r["EffectItemType"]))
    h, rows = load("ItemSparse")
    write("ItemSparse", h, [r for r in rows if int(r["ID"]) in items])


if __name__ == "__main__":
    main()
