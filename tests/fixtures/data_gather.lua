-- Hand-written data pack for the gathering tests in tests/test_profession_view.py.
local ADDON, ns = ...
FCData = FCData or {}
local D = FCData
D.meta = { build = "1.60.1.71139", built = "2026-11-26", foreverdb = "test" }
D.professions = {
  [186] = { name = "Mining", kind = "gather" },
  [393] = { name = "Skinning", kind = "gather" },
  [356] = { name = "Fishing", kind = "gather" },
}
-- One smelting recipe, as the real pack carries for Mining (Classic thresholds).
D.recipes = {
  [2657] = { name = "Smelt Copper", skillLine = 186, yellow = 25, grey = 75, learn = 1, learnSrc = "auto",
    how = { "auto" }, makes = 2840, makesCount = 1, mats = { 100, 1 } },
}
D.byProfession = { [186] = { 2657 } }
D.byProduct = { [2840] = { 2657 } }
D.usedIn = { [100] = { 2657 } }
D.gather = {
  [186] = { { name = "Copper Vein", skill = 1 }, { name = "Tin Vein", skill = 65 }, { name = "Lost Vein", skill = 80 } },
}
D.items = { [100] = { name = "Copper Ore", quality = 1 }, [2840] = { name = "Copper Bar", quality = 1 }, [101] = { name = "Tin Ore", quality = 1 },
  [102] = { name = "Rose", quality = 1 } }
-- Copper Ore comes from Copper Vein in two zones; Tin Ore from Tin Vein in one; Rose comes from
-- a flower, which is no mining node, and must not show up under any vein.
D.sources = {
  [100] = { nodes = { { obj = 1, pct = 100 } }, zones = { { map = 1431, n = 12 }, { map = 1429, n = 41 } } },
  [101] = { nodes = { { obj = 2, pct = 100 } }, zones = { { map = 1431, n = 7 } } },
  [102] = { nodes = { { obj = 3, pct = 100 } }, zones = { { map = 1429, n = 99 } } },
}
D.objs = { [1] = { name = "Copper Vein" }, [2] = { name = "Tin Vein" }, [3] = { name = "Rose Bush" } }
D.maps = { [1429] = { name = "Elwynn Forest", parent = 1415 }, [1431] = { name = "Duskwood", parent = 1415 } }
D.npcs = {}
D.trainers = {}
D.pathOverrides = {}
