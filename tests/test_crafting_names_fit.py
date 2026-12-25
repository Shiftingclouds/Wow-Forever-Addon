"""The Crafting page with the real data and real letter widths: a recipe is told from its neighbours by its name."""
import pytest

from letters import cut_off, use_real_widths
from test_levelling_advice import PACK, Player

pytestmark = pytest.mark.skipif(not (PACK / "ForeverCompendium_Data.toc").exists(),
                                reason="ForeverCompendium_Data is absent")


def test_every_recipe_name_fits_with_all_professions_listed(fc):
    """Was: 1632 of 2244 names cut, eleven rows in a row reading "Enchant Shield ..."."""
    p = Player(fc)
    use_real_widths(p.lua)
    p.skills = {197: ("Tailoring", 226, 300), 202: ("Engineering", 226, 300)}
    p.ns.State.Refresh()
    p.ns.UI.Open("crafting")
    f = p.ns.UI.PageFrame("crafting")
    for profession in (None, 202, 333):
        f.profession = profession
        f.SetMode(f, "all")
        rows, cut = f.list, []
        row = rows.rows[1]
        for i, e in rows["items"].items():
            rows.fillRow(row, e, i)
            if row.name.NaturalWidth(row.name) > row.name.GetWidth(row.name) + .5:
                cut.append(e.name)
        assert len(rows["items"]) > 200 and cut == [], (profession, len(cut))
        assert cut_off(p.lua, f.captions) == []
