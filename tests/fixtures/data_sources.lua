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

-- Task 18 additions (wiki links, creature and zone views, directions).
D.maps[13] = { name = "Eastern Kingdoms" }
D.maps[1429].rect = { -10000, -8000, -1000, 1000 }
D.maps[1429].low = 1
D.maps[1429].high = 10
D.maps[1431].rect = { -12000, -10000, -1000, 1000 }
D.maps[20] = { name = "Kalimdor" }
D.maps[1413] = { name = "The Barrens", parent = 20, low = 10, high = 25 }
D.npcs[1].min = 30
D.npcs[1].max = 30
D.npcs[1].sub = "Tailoring Supplies"
D.npcs[7] = { name = "Fel Interloper", min = 52, max = 54, rank = 1, spots = { { 1431, 0.4, 0.6 } } }
D.items[15] = { name = "Test Felcloth", quality = 2, req = 50 }
D.sources[15] = { drops = { { npc = 7, pct = 12.5 } } }
D.npcDrops = { [4] = { 12, 45 }, [5] = { 12, 8.25 }, [6] = { 12, 0 }, [7] = { 15, 12.5 } }
D.npcSkins = { [4] = { 13, 10 }, [5] = { 13, 9.5 } }
D.npcSells = { [1] = { 10 }, [2] = { 10 }, [3] = { 10 }, [6] = { 14 } }
D.npcTrains = { [2] = 197 }
D.mapGather = { [1429] = { 12, 41 }, [1431] = { 12, 12 } }
D.mapNpcs = { [1429] = { 1, 2 }, [1431] = { 7, 3 } }
