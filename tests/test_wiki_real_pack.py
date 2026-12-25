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
# continent: no error, and the sentence starts with the zone's title ("The
# Eastern Kingdoms" for that continent) or is "You are here.". Run in Lua: the
# pairs number in the tens of thousands.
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
      local name = v.title == "Eastern Kingdoms" and "The Eastern Kingdoms" or v.title
      if d ~= "You are here." and d:sub(1, #name) ~= name then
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


def _load_pack(fc):
    for line in (PACK / "ForeverCompendium_Data.toc").read_text(encoding="utf-8").splitlines():
        name = line.strip()
        if name.endswith(".lua"):
            fc._run(PACK / name, ("ForeverCompendium_Data", fc.lua.table()))
    fc.load_core()
    fc.ns.Data = fc.lua.globals().FCData


# Final fix, Critical 1. For a character who has trained everything a trainer offers at their
# skill (plus everything learned with the profession), no step names a recipe taught only by a
# drop, vendor or quest, and every step names a recipe they know or a trainer recipe within
# their skill, marked unknown at the first step that uses it (once told, it is known). Run in Lua: twelve skills for each of eight professions.
PATH_ON_THE_REAL_PACK = """
local ns = ...
local function has(list, kind)
  for i = 1, list and #list or 0 do if list[i] == kind then return true end end
  return false
end
local function teachable(r) return has(r.how, "auto") or has(r.how, "trainer") end
local one = function() return 1 end
local checked = 0
for _, line in ipairs({ 129, 164, 165, 171, 185, 197, 202, 333 }) do
  for skill = 1, 276, 25 do
    local known = {}
    for _, r in ipairs(ns.Recipes.ForProfession(line)) do
      if teachable(r) and r.learn and r.learn <= skill then known[r.spell] = true end
    end
    local steps = ns.Path.Build(line, skill, 300, known, one, 300)
    local told = {}
    for _, st in ipairs(steps) do
      if st.kind == "craft" then
        local r = ns.Recipes.Get(st.spell)
        if not teachable(r) then return checked, line .. "@" .. skill .. ": " .. st.spell .. " is not trainer-taught" end
        if known[st.spell] and st.unknown then return checked, "known step marked unknown " .. st.spell end
        if told[st.spell] and st.unknown then return checked, "told twice to learn " .. st.spell end
        if not known[st.spell] and not told[st.spell] and not (st.unknown and r.learn and r.learn <= st["from"]) then
          return checked, line .. "@" .. skill .. ": " .. st.spell .. " neither known nor learnable at " .. st["from"]
        end
        told[st.spell] = st.unknown or told[st.spell]
        checked = checked + 1
      end
    end
    -- the known set alone: no step outside it
    for _, st in ipairs(ns.Path.Build(line, skill, skill + 25, known, one, 300)) do
      if st.kind == "craft" and st["from"] == skill and not known[st.spell] and not st.unknown then
        return checked, "unmarked unknown " .. st.spell
      end
    end
  end
end
return checked, nil
"""


def test_levelling_paths_on_the_real_pack_name_only_trainable_recipes(fc):
    _load_pack(fc)
    checked, bad = fc.lua.execute(PATH_ON_THE_REAL_PACK, fc.ns)
    assert bad is None, bad
    assert checked > 100


def test_a_full_trainer_known_set_never_needs_an_unknown_step(fc):
    """The brief's case: known = every auto and trainer recipe at or below 300; the path 1-300
    names only recipes in that set and none is marked unknown."""
    _load_pack(fc)
    names = fc.lua.execute("""
        local ns = ...
        local function has(list, kind)
          for i = 1, list and #list or 0 do if list[i] == kind then return true end end
          return false
        end
        for _, line in ipairs({ 129, 164, 165, 171, 185, 197, 202, 333 }) do
          local known = {}
          for _, r in ipairs(ns.Recipes.ForProfession(line)) do
            if (has(r.how, "auto") or has(r.how, "trainer")) and r.learn and r.learn <= 300 then known[r.spell] = true end
          end
          for _, st in ipairs(ns.Path.Build(line, 1, 300, known, function() return 1 end, 300)) do
            if st.kind == "craft" and (not known[st.spell] or st.unknown) then return line .. ": " .. st.spell end
          end
        end
        return nil
    """, fc.ns)
    assert names is None, names


def test_vendor_sources_on_the_real_pack_respect_the_faction(fc):
    """Important 4: for each side, no vendor chosen for a recipe material serves only the other."""
    _load_pack(fc)
    bad = fc.lua.execute("""
        local ns = ...
        local mats = {}
        for _, r in pairs(ns.Data.recipes) do
          for i = 1, r.mats and #r.mats or 0, 2 do mats[r.mats[i]] = true end
        end
        local zones = { {}, { map = 1413, x = 0.5, y = 0.5 }, { map = 1429, x = 0.5, y = 0.5 } }
        local checked = 0
        for item in pairs(mats) do
          for _, side in ipairs({ "A", "H" }) do
            for _, zone in ipairs(zones) do
              for _, src in ipairs(ns.Sources.For(item, zone, side)) do
                if src.kind == "vendor" then
                  local npc = ns.Data.npcs[src.npc]
                  if npc and npc.side and npc.side ~= side then return item .. " " .. side .. " " .. src.npc end
                  checked = checked + 1
                end
              end
            end
          end
        end
        if checked == 0 then return "nothing checked" end
        local sided = 0
        for _, npc in pairs(ns.Data.npcs) do if npc.side then sided = sided + 1 end end
        if sided == 0 then return "no creature carries a side: rebuild the pack" end
        return nil
    """, fc.ns)
    assert bad is None, bad


# Repair of 2026-12: the learn line on the real pack ------------------------------------------------

@pytest.fixture
def real(fc):
    for line in (PACK / "ForeverCompendium_Data.toc").read_text(encoding="utf-8").splitlines():
        if line.strip().endswith(".lua"):
            fc._run(PACK / line.strip(), ("ForeverCompendium_Data", fc.lua.table()))
    fc.load_core()
    fc.ns.Data = fc.lua.globals().FCData
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    return fc


def _learn(fc, spell, st):
    v = fc.ns.RecipeView.Build(spell, st)
    return v.learn, list(v.needs.values())


def test_every_trainer_named_teaches_the_recipe(real, state):
    for side, zone in (("A", 1429), ("H", 1411)):
        st = state(zone_map=zone, zone_xy=(0.42, 0.65), faction=side)
        named = 0
        for spell, r in real.ns.Data.recipes.items():
            t = real.ns.RecipeView.LearnParts(spell, st)
            t = t[1] if isinstance(t, tuple) else None
            if t:
                named += 1
                assert t.npc in set(r.trainers.values()), (r.name, t.npc)
        assert named > 440


@pytest.mark.parametrize("side,zone", [("A", 1453), ("H", 1454)])
def test_two_transmutes_lead_to_the_recipe_and_not_to_a_miner(real, state, side, zone):
    st = state(zone_map=zone, zone_xy=(0.5, 0.5), faction=side)
    assert _learn(real, 11479, st) == ("Recipe: Transmute Iron to Gold sold by a vendor, skill 225", [])
    assert _learn(real, 11480, st) == ("Recipe: Transmute Mithril to Truesilver sold by a vendor, skill 225", [])


def test_two_cloak_enchants_name_both_factions_that_sell_them(real, state):
    st = state(zone_map=1453, zone_xy=(0.5, 0.5), faction="A")
    other = "or Honored with Thorium Brotherhood"
    assert _learn(real, 25081, st)[1] == [f"Needs Friendly with Cenarion Circle {other}"]
    assert _learn(real, 25082, st)[1] == [f"Needs Honored with Cenarion Circle {other}"]


def test_learn_lines_a_player_reads(real, state):
    st = state(zone_map=1453, zone_xy=(0.5, 0.5), faction="A")
    L = lambda spell: _learn(real, spell, st)
    assert L(9961) == ("Trainer, skill 205 · costs 1g 50s · nearest: Brikk Keencraft, Stranglethorn Vale", [])
    line, needs = L(10650)
    assert "nearest: Peter Galen, Azshara" in line and needs == ["Needs Dragonscale Leatherworking"]
    assert L(7153)[0] == "Pattern: Guardian Cloak drops from enemies, skill 160"
    assert L(22922)[0] == "Pattern: Mongoose Boots comes from Knot Thimblejack's Cache in Dire Maul, skill 290"
    assert L(22704)[0] == "Schematic: Field Repair Bot 74A is found lying in Blackrock Depths, skill 300"
    assert L(17632)[0].endswith("is reported as sold by a vendor (not confirmed), skill 275")
    assert L(9957)[1] == ["Horde only. Your character cannot learn it."]
    assert L(14891)[0] == "Skill 230 · source not recorded yet"
    line, needs = L(1292957)
    assert needs == ["Needs Friendly with Guardians of Hyjal", "Needs the quest Friendly Advice"]


def test_only_eight_vendor_recipes_are_not_confirmed(real, state):
    st = state(faction="A")
    unsure = [r.name for s, r in real.ns.Data.recipes.items()
              if "(not confirmed)" in real.ns.RecipeView.Build(s, st).learn]
    assert len(unsure) == 8 and "Flask of the Titans" in unsure
