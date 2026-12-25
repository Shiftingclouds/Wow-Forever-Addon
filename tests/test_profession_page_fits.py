"""The profession pages with the real data and real letter widths: no line runs out of its row."""
import pytest

from letters import cut_off, use_real_widths
from test_levelling_advice import PACK, Player

pytestmark = pytest.mark.skipif(not (PACK / "ForeverCompendium_Data.toc").exists(),
                                reason="ForeverCompendium_Data is absent")

SKILLS = (60, 130, 185, 260)
HOME = {"A": (1453, .5, .5), "H": (1454, .5, .65)}


@pytest.mark.parametrize("side", ["A", "H"])
@pytest.mark.parametrize("part", [0, 1, 2])
def test_no_line_of_a_profession_page_is_cut_off(fc, side, part):
    """Was: "Learn it first: Trainer or Recipe: Barbecued Buzzard Wing ... nearest: Slagg, Arathi Highlands"."""
    p = Player(fc, faction=side)
    at = HOME[side]
    fc.game(Zone=lambda: p.lua.table(name="x", subzone="", inInstance=False, map=at[0], x=at[1], y=at[2]))
    use_real_widths(p.lua)
    ui, looked, cut = p.ns.UI, 0, set()
    names = {line: rec.name for line, rec in p.ns.Data.professions.items()}
    for line in sorted(names)[part::3]:
        for skill in SKILLS:
            p.skills = {line: (names[line], skill, (skill // 75 + 1) * 75)}
            p.ns.State.Refresh()
            ui.Profession.OpenFull(line)
            page = ui.PageFrame("profession")
            page.trainers = True
            ui.Refresh()
            rows = page.list
            rows.ScrollToTop(rows)
            while True:
                looked += 1
                cut.update((names[line], text) for text in cut_off(p.lua, page))
                before = rows.offset
                rows.Scroll(rows, rows.Visible(rows))
                if rows.offset == before:
                    break
    assert looked > 15 and sorted(cut) == []
