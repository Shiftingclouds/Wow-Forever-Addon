"""The wiki links hold on the real data pack (skipped when the pack is absent)."""
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "ForeverCompendium_Data"

pytestmark = pytest.mark.skipif(not (PACK / "ForeverCompendium_Data.toc").exists(),
                                reason="ForeverCompendium_Data is absent")


def test_links_and_views_on_the_real_pack(fc, state):
    t0 = time.time()
    for line in (PACK / "ForeverCompendium_Data.toc").read_text(encoding="utf-8").splitlines():
        name = line.strip()
        if name.endswith(".lua"):
            fc._run(PACK / name, ("ForeverCompendium_Data", fc.lua.table()))
    fc.load_core()
    fc.ns.Data = fc.lua.globals().FCData
    d = fc.ns.Data
    zone = fc.lua.table()
    checked = 0
    for item, _ in d.sources.items():
        for entry in fc.ns.Sources.For(item, zone).values():
            parts = fc.ns.Links.Parts(entry)
            assert "".join(p.text for p in parts.values()) == entry.text, (item, entry.text)
            checked += 1
    assert checked > 0
    st = state()
    for npc, _ in d.npcs.items():
        v = fc.ns.EntityView.Npc(npc, st)
        assert v is not None and v.title, npc
    for uimap, rec in d.maps.items():
        if rec.parent is not None:
            v = fc.ns.EntityView.Zone(uimap, st)
            assert v is not None and v.title, uimap
    assert "Peacebloom" in [x.name for x in fc.ns.Search.Find("peace", 30).values()
                            if x.kind == "item"]
    print(f"real pack wiki check: {checked} sources, {time.time() - t0:.1f}s")
