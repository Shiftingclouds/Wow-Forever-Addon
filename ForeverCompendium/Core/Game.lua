local ADDON, ns = ...

-- Every read of live game state. Each wrapper is guarded: a missing function,
-- a nil return, or an error gives the wrapper's empty value.
local Game = {}
ns.Game = Game

-- Call a global game function by its dotted name; returns ok, results...
local function call(name, ...)
    local fn = _G
    for part in string.gmatch(name, "[^%.]+") do
        if type(fn) ~= "table" then return false end
        fn = fn[part]
    end
    if fn == nil then return false end
    return pcall(fn, ...)
end

function Game.Build()
    local ok, version, build = call("GetBuildInfo")
    if ok and version and build then return tostring(version) .. "." .. tostring(build) end
    return ""
end

function Game.Level()
    local ok, level = call("UnitLevel", "player")
    if ok and type(level) == "number" then return level end
    return 0
end

local function professionsByIndex(known)
    local list = {}
    local ok, a, b, c, d, e = call("GetProfessions")
    if not ok then return list end
    local indexes = { a, b, c, d, e }
    for slot = 1, 5 do
        local index = indexes[slot]
        if index then
            local ok2, name, _, skill, max, _, _, skillLine = call("GetProfessionInfo", index)
            if ok2 and skillLine and known[skillLine] then
                list[#list + 1] = { skillLine = skillLine, name = name, skill = skill or 0, max = max or 0 }
            end
        end
    end
    return list
end

local function professionsBySkillLines(known)
    local list = {}
    local byName = {}
    for line, info in pairs(known) do
        if info.name then byName[info.name] = line end
    end
    local ok, count = call("GetNumSkillLines")
    if not ok or type(count) ~= "number" then return list end
    for i = 1, count do
        local ok2, name, isHeader, _, rank, _, _, maxRank = call("GetSkillLineInfo", i)
        if ok2 and not isHeader and byName[name] then
            list[#list + 1] = { skillLine = byName[name], name = name, skill = rank or 0, max = maxRank or 0 }
        end
    end
    return list
end

-- C_SkillInfo.GetSkillLineInfoByID(id) gives { name, rank, maxRank } for a
-- skill line the character has and nil otherwise (What's Training reads every
-- profession on this client this way: Crafting/RecipeModel.lua). It reaches
-- First Aid, which has no GetProfessions slot.
local function professionBySkillLineID(skillLine)
    local ok, info = call("C_SkillInfo.GetSkillLineInfoByID", skillLine)
    if not ok or type(info) ~= "table" then return nil end
    local rank, maxRank = tonumber(info.rank) or 0, tonumber(info.maxRank) or 0
    if rank <= 0 and maxRank <= 0 then return nil end
    return { skillLine = skillLine, name = info.name, skill = rank, max = maxRank }
end

function Game.Professions()
    local data = ns.Data
    local known = data and data.professions
    if not known then return {} end
    local list = professionsByIndex(known)
    if #list == 0 then list = professionsBySkillLines(known) end
    local found = {}
    for i = 1, #list do found[list[i].skillLine] = true end
    local rest = {}
    for skillLine in pairs(known) do
        if not found[skillLine] then rest[#rest + 1] = skillLine end
    end
    table.sort(rest)
    for i = 1, #rest do
        local p = professionBySkillLineID(rest[i])
        if p then list[#list + 1] = p end
    end
    return list
end

-- Known when any of these says so, asked in order: C_SpellBook.IsSpellKnown
-- (the call What's Training uses on this client, Crafting/RecipeModel.lua:206,
-- with Enum.SpellBookSpellBank.Player), then IsPlayerSpell, then IsSpellKnown.
-- A missing function or an error counts as "does not say so".
function Game.KnowsSpell(spellID)
    local bank = type(Enum) == "table" and type(Enum.SpellBookSpellBank) == "table"
        and Enum.SpellBookSpellBank.Player or nil
    local ok, known = call("C_SpellBook.IsSpellKnown", spellID, bank)
    if ok and known then return true end
    ok, known = call("IsPlayerSpell", spellID)
    if ok and known then return true end
    ok, known = call("IsSpellKnown", spellID)
    if ok and known then return true end
    return false
end

-- "A", "H" or nil, from UnitFactionGroup("player") ("Alliance" / "Horde").
local FACTIONS = { Alliance = "A", Horde = "H" }

function Game.Faction()
    local ok, group = call("UnitFactionGroup", "player")
    if ok and type(group) == "string" then return FACTIONS[group] end
    return nil
end

local function itemCount(itemID, includeBank)
    local ok, n = call("C_Item.GetItemCount", itemID, includeBank)
    if ok and type(n) == "number" then return n end
    return 0
end

function Game.BagCount(itemID) return itemCount(itemID, false) end

-- How many of an item the player's other characters hold (bags, bank and
-- mail). The game does not say; Syndicator (the inventory tracker that comes
-- with Baganator) does, through its public API. 0 without it.
local ALT_FIELDS = { "bags", "bank", "mail" }
function Game.AltCount(itemID)
    local syndicator = _G.Syndicator
    local api = type(syndicator) == "table" and syndicator.API
    local fn = type(api) == "table" and api.GetInventoryInfoByItemID
    if type(fn) ~= "function" then return 0 end
    local ok, info = pcall(fn, itemID, true, true)   -- same realm, same faction: what can be mailed over
    if not ok or type(info) ~= "table" or type(info.characters) ~= "table" then return 0 end
    local _, me = call("UnitName", "player")
    local total = 0
    for _, c in ipairs(info.characters) do
        if type(c) == "table" and c.character ~= me then
            for _, field in ipairs(ALT_FIELDS) do
                if type(c[field]) == "number" then total = total + c[field] end
            end
        end
    end
    return total
end
function Game.TotalCount(itemID) return itemCount(itemID, true) end

function Game.Zone()
    local zone = { inInstance = false }
    local ok, map = call("C_Map.GetBestMapForUnit", "player")
    if ok and map then
        zone.map = map
        local ok2, pos = call("C_Map.GetPlayerMapPosition", map, "player")
        if ok2 and type(pos) == "table" and pos.GetXY then
            local ok3, x, y = pcall(pos.GetXY, pos)
            if ok3 then zone.x, zone.y = x, y end
        end
    end
    local ok4, name = call("GetRealZoneText")
    if ok4 and name and name ~= "" then zone.name = name end
    local ok5, sub = call("GetSubZoneText")
    if ok5 and sub and sub ~= "" then zone.subzone = sub end
    local ok6, inInstance = call("IsInInstance")
    if ok6 and inInstance then
        zone.inInstance = true
        local ok7, instanceName = call("GetInstanceInfo")
        if ok7 and instanceName then zone.instanceName = instanceName end
    end
    return zone
end

-- The ID of the instance the character is inside (GetInstanceInfo's eighth
-- value), or nil outside one.
function Game.Instance()
    local ok, inside = call("IsInInstance")
    if not ok or not inside then return nil end
    local res = { call("GetInstanceInfo") }
    if res[1] and type(res[9]) == "number" then return res[9] end
    return nil
end

-- The room or area name the game shows under the minimap, or "".
function Game.SubZone()
    local ok, text = call("GetSubZoneText")
    if ok and type(text) == "string" and text ~= "" then return text end
    ok, text = call("GetMinimapZoneText")
    if ok and type(text) == "string" then return text end
    return ""
end

-- Is a Shift key held down?
function Game.ShiftDown()
    local ok, down = call("IsShiftKeyDown")
    return ok and down and true or false
end

-- The game's own link for an item (what Shift-click puts in chat), or nil
-- while the game has not loaded the item.
function Game.ItemLink(itemID)
    local fn = _G.C_Item and _G.C_Item.GetItemInfo or _G.GetItemInfo
    if type(fn) ~= "function" then return nil end
    local ok, _, link = pcall(fn, itemID)
    if ok and type(link) == "string" and link ~= "" then return link end
    return nil
end

-- Put a link into the chat box the player is typing in. False when no chat
-- box is open (or this client has no way to do it).
function Game.InsertChatLink(link)
    local util = _G.ChatFrameUtil
    local fn = (type(util) == "table" and util.InsertLink) or _G.ChatEdit_InsertLink
    if type(fn) ~= "function" then return false end
    local ok, inserted = pcall(fn, link)
    return ok and inserted and true or false
end

function Game.UnitExists(unit)
    local ok, exists = call("UnitExists", unit)
    return ok and exists and true or false
end

-- The game's own map picture of a map level, as tiles in rows:
-- { tiles = { file IDs }, cols, rows, tileWidth, tileHeight, width, height },
-- or nil when the game has no art for it.
function Game.MapArt(uiMap)
    local ok, layers = call("C_Map.GetMapArtLayers", uiMap)
    local layer = ok and type(layers) == "table" and layers[1]
    if type(layer) ~= "table" then return nil end
    local w, h, tw, th = layer.layerWidth, layer.layerHeight, layer.tileWidth, layer.tileHeight
    if not (type(w) == "number" and type(h) == "number" and type(tw) == "number" and type(th) == "number")
        or w <= 0 or tw <= 0 or th <= 0 then
        return nil
    end
    local ok2, tiles = call("C_Map.GetMapArtLayerTextures", uiMap, 1)
    if not ok2 or type(tiles) ~= "table" or #tiles == 0 then return nil end
    return { tiles = tiles, cols = math.ceil(w / tw), rows = math.ceil(h / th),
        tileWidth = tw, tileHeight = th, width = w, height = h }
end

-- "Name-Realm" of the character, or nil.
function Game.Character()
    local ok, name = call("UnitName", "player")
    if not ok or type(name) ~= "string" or name == "" then return nil end
    local ok2, realm = call("GetRealmName")
    return name .. "-" .. ((ok2 and type(realm) == "string") and realm or "")
end

-- The ids of the flight points the open flight map shows as known (where the
-- character is, and everywhere reachable from there). Empty when no flight
-- map is open or the client does not say.
function Game.TaxiNodes()
    local ids = {}
    local ok, map = call("C_Map.GetBestMapForUnit", "player")
    if not ok or not map then return ids end
    local ok2, nodes = call("C_TaxiMap.GetAllTaxiNodes", map)
    if not ok2 or type(nodes) ~= "table" then return ids end
    for i = 1, #nodes do
        local n = nodes[i]
        -- state 2 is "unreachable": not learned, or no known way there
        if type(n) == "table" and type(n.nodeID) == "number" and n.state ~= 2 then ids[#ids + 1] = n.nodeID end
    end
    return ids
end

-- The profession window is open between these two events.
local windowOpen = false
ns.On("TRADE_SKILL_SHOW", function() windowOpen = true end)
ns.On("TRADE_SKILL_CLOSE", function() windowOpen = false end)

function Game.OpenProfession()
    if not windowOpen then return nil end
    local ok, info = call("C_TradeSkillUI.GetBaseProfessionInfo")
    if ok and type(info) == "table" and info.professionID then return info.professionID end
    return nil
end

-- Crafting from the profession helper. CraftRecipe(recipeSpellID, numCasts) is
-- the Mainline call; the game only accepts it inside a hardware event (a click),
-- so the helper calls Game.Craft straight from its button's OnClick.
local function tradeSkillFn(name)
    local api = _G.C_TradeSkillUI
    if type(api) ~= "table" then return nil end
    return api[name]
end

function Game.CanCraft()
    return tradeSkillFn("CraftRecipe") ~= nil
end

function Game.Craft(spellID, count)
    local ok = call("C_TradeSkillUI.CraftRecipe", spellID, count)
    return ok and true or false
end

-- StopRecipeRepeat is not in the Mainline API documentation (checked 2026-11-26);
-- when the client has no such function this does nothing and returns false.
function Game.StopCraft()
    if tradeSkillFn("StopRecipeRepeat") == nil then return false end
    local ok = call("C_TradeSkillUI.StopRecipeRepeat")
    return ok and true or false
end

-- The game's profession window, when one is shown. Only read, never changed.
local PROFESSION_FRAMES = { "ProfessionsFrame", "TradeSkillFrame", "CraftFrame" }

local PANEL_SLOTS = { "doublewide", "left", "center", "right", "fullscreen" }

-- The game's own windows that are open in its panel slots (a character sheet,
-- a spellbook, a profession window of whatever name), as frames.
function Game.OpenPanels()
    local list = {}
    for i = 1, #PANEL_SLOTS do
        local ok, f = call("GetUIPanel", PANEL_SLOTS[i])
        if ok and type(f) == "table" and f.IsShown then
            local ok2, shown = pcall(f.IsShown, f)
            if ok2 and shown then list[#list + 1] = f end
        end
    end
    return list
end

-- The profession window: one of the names it is known by, else (the game
-- may call it something else) the open panel that reaches furthest right,
-- so a panel placed beside it is beside everything.
function Game.ProfessionFrame()
    for i = 1, #PROFESSION_FRAMES do
        local f = _G[PROFESSION_FRAMES[i]]
        if type(f) == "table" and f.IsShown then
            local ok, shown = pcall(f.IsShown, f)
            if ok and shown then return f end
        end
    end
    local best, bestRight
    for _, f in ipairs(Game.OpenPanels()) do
        local ok, right = pcall(f.GetRight, f)
        if ok and type(right) == "number" and (bestRight == nil or right > bestRight) then
            best, bestRight = f, right
        end
    end
    return best
end

function Game.TrackedQuestTitle()
    local ok, id = call("C_SuperTrack.GetSuperTrackedQuestID")
    if not ok or not id or id == 0 then return nil end
    local ok2, title = call("C_QuestLog.GetTitleForQuestID", id)
    if ok2 and type(title) == "string" and title ~= "" then return title end
    return nil
end
