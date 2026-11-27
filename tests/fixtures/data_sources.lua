-- Hand-written data pack for tests/test_sources.py.
local ADDON, ns = ...
FCData = FCData or {}
local D = FCData
D.meta = { build = "1.60.1.71139", built = "2026-11-26", foreverdb = "test" }
D.professions = { [197] = { name = "Tailoring", kind = "craft" } }
D.recipes = {
  [500] = { name = "Test Bolt", skillLine = 197, yellow = 1, grey = 20, makes = 11, makesCount = 1, mats = {} },
}
D.byProduct = { [11] = { 500 } }
D.items = {
  [10] = { name = "Test Thread", quality = 1 },
  [11] = { name = "Test Bolt Item", quality = 1 },
  [12] = { name = "Test Ore", quality = 1 },
  [13] = { name = "Test Hide", quality = 1 },
  [14] = { name = "Test Trinket", quality = 1 },
}
D.sources = {
  [10] = { vendorPrice = 25, vendors = { { npc = 1 }, { npc = 2 }, { npc = 3 } } },
  [12] = {
    nodes = { { obj = 1, pct = 100 } },
    zones = { { map = 1429, n = 41 }, { map = 1431, n = 12 } },
    drops = { { npc = 4, pct = 45 }, { npc = 5, pct = 8.25 }, { npc = 6 } },
    world = 23,
  },
  [13] = { skins = { { npc = 4, pct = 10 }, { npc = 5, pct = 9.5 } } },
  [14] = { vendors = { { npc = 6, price = 77 } } },
}
D.npcs = {
  [1] = { name = "Vendor One", spots = { { 1429, 0.2, 0.2 } } },
  [2] = { name = "Vendor Two", spots = { { 1429, 0.8, 0.8 } } },
  [3] = { name = "Vendor Three", spots = { { 1431, 0.5, 0.5 } } },
  [4] = { name = "Kobold Miner", spots = {} },
  [5] = { name = "Kobold Digger", spots = {} },
  [6] = { name = "Rockjaw" },
}
D.objs = { [1] = { name = "Copper Vein" } }
D.maps = {
  [1429] = { name = "Elwynn Forest", parent = 13 },
  [1431] = { name = "Duskwood", parent = 13 },
}
