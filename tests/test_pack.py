from pathlib import Path

import lupa.lua51 as lupa51
import pytest

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "ForeverCompendium_Data"


def test_fixture_pack_loads_in_lua(fc):
    fc.data()
    d = fc.lua.globals().FCData
    assert d.meta.build == "1.60.1.71139"
    assert d.recipes[2387].yellow == 35 and d.recipes[2387].grey == 60
    assert d["items"][d.recipes[2331].makes].name == "Minor Mana Potion"
    assert d.byProfession[197][1] == 2963                    # Bolt of Linen Cloth sorts first


def test_fixture_carries_whats_training_learning_data(fc):
    fc.data()
    r = fc.lua.globals().FCData.recipes[2331]
    assert (r.learn, r.learnSrc, r.how[1], r.trainCost) == (25, "whatstraining", "trainer", 100)


def test_fixture_is_complete(fc):
    fc.data()
    d = fc.lua.globals().FCData
    count = fc.lua.eval("function(t) local n = 0 for _ in pairs(t) do n = n + 1 end return n end")
    assert count(d.professions) == 12 and count(d.recipes) == 6
    for spell, r in d.recipes.items():
        assert any(s == spell for s in d.byProfession[r.skillLine].values())
        for i in range(1, len(r.mats) + 1, 2):
            assert d["items"][r.mats[i]] is not None
            assert any(s == spell for s in d.usedIn[r.mats[i]].values())
    for _, src in d.sources.items():
        for key in ("vendors", "drops", "skins"):
            for e in (src[key] or {}).values():
                assert d.npcs[e.npc] is not None
        for e in (src.nodes or {}).values():
            assert d.objs[e.obj] is not None
    for _, npc in d.npcs.items():
        for spot in (npc.spots or {}).values():
            assert d.maps[spot[1]] is not None
    assert d.gather[186] is not None and d.pathOverrides is not None and d.trainers[197] is not None


@pytest.mark.skipif(not PACK.is_dir(), reason="ForeverCompendium_Data has not been built")
def test_real_pack_loads_in_lua_5_1():
    lua = lupa51.LuaRuntime(unpack_returned_tuples=True)
    loadstring = lua.eval("loadstring")
    toc = (PACK / "ForeverCompendium_Data.toc").read_text(encoding="utf-8").splitlines()
    files = [line.strip() for line in toc if line.strip().endswith(".lua")]
    assert files == ["Meta.lua", "Recipes.lua", "Items.lua", "Sources.lua", "Places.lua"]
    for name in files:
        chunk = loadstring((PACK / name).read_text(encoding="utf-8"), "@" + name)
        assert not isinstance(chunk, tuple), chunk
        chunk("ForeverCompendium_Data", lua.table())
    d = lua.globals().FCData
    count = lua.eval("function(t) local n = 0 for _ in pairs(t) do n = n + 1 end return n end")
    assert d.meta.build == "1.60.1.71139"
    assert count(d.professions) == 12
    assert 2000 < count(d.recipes) < 3500
    assert count(d["items"]) > count(d.recipes) / 2
    assert count(d.npcs) > 500 and count(d.maps) > 40
    assert count(d.trainers) >= 10
    assert d.recipes[2963].name == "Bolt of Linen Cloth"
    assert d.sources[2320].vendorPrice == 10 and d.sources[3371].vendorPrice == 4
    assert d.sources[2589].nodes is None and d.sources[2589].zones is None     # Linen Cloth
    peacebloom = d.sources[2447]
    assert [d.objs[n.obj].name for n in peacebloom.nodes.values()] ==         ["Peacebloom"] * len(peacebloom.nodes)
    assert len(peacebloom.zones) > 0


@pytest.mark.skipif(not PACK.is_dir(), reason="ForeverCompendium_Data has not been built")
def test_real_pack_creature_and_zone_tables_are_consistent():
    lua = lupa51.LuaRuntime(unpack_returned_tuples=True)
    loadstring = lua.eval("loadstring")
    for name in ("Meta.lua", "Recipes.lua", "Items.lua", "Sources.lua", "Places.lua"):
        loadstring((PACK / name).read_text(encoding="utf-8"), "@" + name)("x", lua.table())
    d = lua.globals().FCData
    for table in ("npcDrops", "npcSkins", "npcSells", "npcTrains"):
        assert all(d.npcs[k] is not None for k in d[table].keys()), table
    for table, step in (("npcDrops", 2), ("npcSkins", 2), ("npcSells", 1), ("mapGather", 2)):
        for _, row in d[table].items():
            assert all(d["items"][row[i]] is not None for i in range(1, len(row) + 1, step))
    for table in ("mapNpcs", "mapGather"):
        assert all(d.maps[k] is not None for k in d[table].keys()), table
    gathered = d.mapGather[1413]
    assert 2447 in [gathered[i] for i in range(1, len(gathered) + 1, 2)]
    ranged = [m for _, m in d.maps.items() if m.low and m.high]
    assert sum(1 for m in ranged if m.rect) >= 0.9 * len(ranged)
