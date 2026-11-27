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
    pairs, bad = fc.lua.execute(DIRECTIONS_FROM_EVERY_ZONE, fc.ns)
    assert pairs > 0
    assert bad is None, bad
    print(f"real pack wiki check: {checked} sources, {pairs} zone pairs, {time.time() - t0:.1f}s")


# Every zone map, seen from the centre of every other zone map on the same
# continent: no error, and the sentence starts with the zone's title or is
# "You are here.". Run in Lua: the pairs number in the tens of thousands.
DIRECTIONS_FROM_EVERY_ZONE = """
local ns = ...
local byContinent = {}
for id, rec in pairs(ns.Data.maps) do
  if rec.parent ~= nil then
    local list = byContinent[rec.parent] or {}
    byContinent[rec.parent] = list
    list[#list + 1] = id
  end
end
local pairsChecked = 0
for _, list in pairs(byContinent) do
  for _, from in ipairs(list) do
    local st = { level = 1, professions = {}, zone = { map = from, x = 0.5, y = 0.5 } }
    for _, to in ipairs(list) do
      local ok, v = pcall(ns.EntityView.Zone, to, st)
      if not ok then return pairsChecked, "error " .. from .. " -> " .. to .. ": " .. tostring(v) end
      local d = v.directions
      if d ~= "You are here." and d:sub(1, #v.title) ~= v.title then
        return pairsChecked, from .. " -> " .. to .. ": " .. d
      end
      pairsChecked = pairsChecked + 1
    end
  end
end
return pairsChecked, nil
"""


def test_profession_pages_on_the_real_pack(fc, state):
    for line in (PACK / "ForeverCompendium_Data.toc").read_text(encoding="utf-8").splitlines():
        name = line.strip()
        if name.endswith(".lua"):
            fc._run(PACK / name, ("ForeverCompendium_Data", fc.lua.table()))
    fc.load_core()
    fc.ns.Data = fc.lua.globals().FCData
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    PV = fc.ns.ProfessionView
    t0 = time.time()
    v = PV.Build(197, state(professions=[(197, "Tailoring", 1, 75)]))
    assert v.steps[1].text.startswith("1")
    assert len(v.allSteps) >= 1
    mine = state(professions=[(186, "Mining", 1, 75)])
    v = PV.Build(186, mine)
    assert len(v.gather) > 0
    assert any(len(r.zones) > 0 for r in v.gather.values())
    for _ in range(5):
        PV.Build(186, mine)
    assert PV._indexBuilds == 1
    assert time.time() - t0 < 10
    for line in (129, 164, 165, 171, 185, 197, 202, 333):
        assert PV.Build(line, state(professions=[(line, "x", 1, 75)])) is not None
