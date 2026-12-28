local ADDON, ns = ...

-- Every read of live game state. Each wrapper is guarded: a missing function,
-- a nil return, or an error gives the wrapper's empty value.
local Game = {}
ns.Game = Game

-- In some places (restricted dungeons, some fights) the game hands an addon a
-- "secret" value: it can be passed on, but any sum, comparison or joining with
-- it raises an error. The addon does without it: a secret value reads as nil.
function Game.Plain(value)
    local secret = _G.issecretvalue
    if type(secret) == "function" and secret(value) then return nil end
    return value
end

-- A game function's answer (ok, results...) with every secret value taken out.
local function plain(ok, ...)
    if type(_G.issecretvalue) ~= "function" then return ok, ... end
    local n, results = select("#", ...), { ... }
    for i = 1, n do results[i] = Game.Plain(results[i]) end
    return ok, unpack(results, 1, n)
end

-- Call a global game function by its dotted name; returns ok, results...
local function call(name, ...)
    local fn = _G
    for part in string.gmatch(name, "[^%.]+") do
        if type(fn) ~= "table" then return false end
        fn = fn[part]
    end
    if fn == nil then return false end
    return plain(pcall(fn, ...))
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

-- "DRUID", "WARRIOR", ...: the class's name in the game's own data, the same
-- in every language, or nil.
function Game.Class()
    local ok, _, class = call("UnitClass", "player")
    if ok and type(class) == "string" and class ~= "" then return class end
    return nil
end

-- The character's first name and surname. On WoW: Forever a character has a
-- surname, and UnitName gives it second, where other clients give the realm
-- (and nothing for the player's own character). Nil until the game knows.
local function playerName()
    local ok, first, second = call("UnitName", "player")
    if not ok or type(first) ~= "string" or first == "" or first == _G.UNKNOWNOBJECT then return nil end
    return first, type(second) == "string" and second or ""
end

local function realmName()
    local ok, realm = call("GetRealmName")
    return ok and type(realm) == "string" and realm or ""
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

-- A check for "this entry is the character being played". Syndicator lists it
-- among the others, under the name it built itself, so it is asked who that
-- is. Without an answer the name is compared, in each way it can be written.
local function isMe(api)
    local ok, key = false, nil
    if type(api.GetCurrentCharacter) == "function" then ok, key = pcall(api.GetCurrentCharacter) end
    if ok and type(key) == "string" then
        local details
        if type(api.GetByCharacterFullName) == "function" then
            local ok2, rec = pcall(api.GetByCharacterFullName, key)
            details = ok2 and type(rec) == "table" and rec.details
        end
        return function(c)
            if type(details) == "table" and c.character == details.character
                and c.realmNormalized == details.realmNormalized then
                return true
            end
            return c.character == key or tostring(c.character) .. "-" .. tostring(c.realmNormalized) == key
        end
    end
    local first, surname = playerName()
    local consts = type(_G.Constants) == "table" and _G.Constants.CharacterNameSeparatorConsts
    local between = type(consts) == "table" and consts.CHARACTERNAME_SURNAME_SEPARATOR or " "
    return function(c)
        return first ~= nil and (c.character == first or c.character == first .. between .. surname)
    end
end

-- { { name, count } }, the one with the most first.
function Game.AltCounts(itemID)
    local out, syndicator = {}, _G.Syndicator
    local api = ns.Option("from_syndicator") and type(syndicator) == "table" and syndicator.API
    local fn = type(api) == "table" and api.GetInventoryInfoByItemID
    if type(fn) ~= "function" then return out end
    local ok, info = pcall(fn, itemID, true, true)   -- same realm, same faction: what can be mailed over
    if not ok or type(info) ~= "table" or type(info.characters) ~= "table" then return out end
    local me = isMe(api)
    for _, c in ipairs(info.characters) do
        if type(c) == "table" and not me(c) then
            local total = 0
            for _, field in ipairs(ALT_FIELDS) do
                if type(c[field]) == "number" then total = total + c[field] end
            end
            if total > 0 then out[#out + 1] = { name = tostring(c.character), count = total } end
        end
    end
    table.sort(out, function(a, b)
        if a.count ~= b.count then return a.count > b.count end
        return a.name < b.name
    end)
    return out
end

function Game.AltCount(itemID)
    local total = 0
    for _, c in ipairs(Game.AltCounts(itemID)) do total = total + c.count end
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
            local ok3, x, y = plain(pcall(pos.GetXY, pos))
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

-- The key this character's own data is saved under: "Name Surname-Realm". A
-- Forever realm has no name, so the server's number in the character's GUID
-- ("Player-6941-0A1B2C3D") stands for it. Nil while the game has not named the
-- character yet; a name it once gave is kept, should it hide it later on.
local character
function Game.Character()
    local name, surname = playerName()
    if not name then return character end
    local realm = realmName()
    if surname ~= "" and surname ~= realm then name = name .. " " .. surname end
    if realm == "" and _G.UnitGUID ~= nil then
        local ok, guid = call("UnitGUID", "player")
        if not ok or type(guid) ~= "string" then return character end
        realm = guid:match("^Player%-(%d+)%-") or ""
    end
    character = name .. "-" .. realm
    return character
end

-- The key versions before the surname was read used: "Name-Realm", the same
-- for two characters with one first name.
function Game.FormerCharacter()
    local name = playerName()
    return name and name .. "-" .. realmName() or nil
end

-- Has the character learned this point of the open flight map? The game lists
-- every point of the continent, and calls them all reachable; what tells them
-- apart is TaxiNodeGetType, asked with the point's place in that list. The
-- state is used only on a client without that function (2 is "unreachable").
local function learned(node)
    if type(node) ~= "table" or type(node.nodeID) ~= "number" then return false end
    if type(_G.TaxiNodeGetType) ~= "function" then return node.state ~= 2 end
    local ok, kind = call("TaxiNodeGetType", node.slotIndex)
    return ok and (kind == "CURRENT" or kind == "REACHABLE")
end

-- The ids of the flight points the open flight map shows as learned (where the
-- character is, and what can be flown to from there). Empty when no flight
-- map is open or the client does not say.
function Game.TaxiNodes()
    local ids = {}
    -- a flight master's map has its own map: the continent, not the zone
    local ok, map = call("GetTaxiMapID")
    if not ok or not map or map == 0 then ok, map = call("C_Map.GetBestMapForUnit", "player") end
    if not ok or not map then return ids end
    local ok2, nodes = call("C_TaxiMap.GetAllTaxiNodes", map)
    if not ok2 or type(nodes) ~= "table" then return ids end
    for i = 1, #nodes do
        if learned(nodes[i]) then ids[#ids + 1] = nodes[i].nodeID end
    end
    return ids
end

-- The profession window is open between these two events.
local windowOpen = false
ns.On("TRADE_SKILL_SHOW", function() windowOpen = true end)
ns.On("TRADE_SKILL_CLOSE", function() windowOpen = false end)

-- The same window shows other people's recipes too: from a link in chat, from
-- the guild's list, or from someone who crafts for the player. Their crafts
-- are not the character's to make.
local NOT_MINE = { "IsTradeSkillLinked", "IsTradeSkillGuild", "IsTradeSkillGuildMember", "IsNPCCrafting" }

-- The skill line of the character's own profession whose window is open, or nil.
function Game.OpenProfession()
    if not windowOpen then return nil end
    for i = 1, #NOT_MINE do
        local asked, yes = call("C_TradeSkillUI." .. NOT_MINE[i])
        if asked and yes then return nil end
    end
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

-- For the Leveling page ------------------------------------------------------------------------

-- XP into this level, what the level takes, and the rested XP waiting; zeros at the top level.
function Game.Experience()
    local ok, xp = call("UnitXP", "player")
    local ok2, most = call("UnitXPMax", "player")
    local ok3, rested = call("GetXPExhaustion")
    return ok and tonumber(xp) or 0, ok2 and tonumber(most) or 0, ok3 and tonumber(rested) or 0
end

function Game.Resting()
    local ok, resting = call("IsResting")
    return ok and resting and true or false
end

-- The game's number of the character's race and class (1 Human ... 11 Draenei; 1 Warrior ... 11 Druid).
function Game.RaceID()
    local ok, _, _, id = call("UnitRace", "player")
    return ok and type(id) == "number" and id or nil
end

function Game.ClassID()
    local ok, _, _, id = call("UnitClass", "player")
    return ok and type(id) == "number" and id or nil
end

-- Every quest the character has ever finished, as a set.
function Game.QuestsDone()
    local set = {}
    local ok, list = call("C_QuestLog.GetAllCompletedQuestIDs")
    if ok and type(list) == "table" then
        for _, id in ipairs(list) do set[id] = true end
    end
    return set
end

-- The quest log: { [quest] = "ready" to hand in, or "active" }.
function Game.QuestLog()
    local log = {}
    local ok, count = call("C_QuestLog.GetNumQuestLogEntries")
    for i = 1, ok and tonumber(count) or 0 do
        local ok2, info = call("C_QuestLog.GetInfo", i)
        local id = ok2 and type(info) == "table" and not info.isHeader and Game.Plain(info.questID)
        if id then
            local ok3, done = call("C_QuestLog.IsComplete", id)
            log[id] = ok3 and done and "ready" or "active"
        end
    end
    return log
end

-- The item level worn in an equipment slot; 0 for an empty one, nil when the game does not say.
function Game.WornLevel(slot)
    local ok, link = call("GetInventoryItemLink", "player", slot)
    if not ok then return nil end
    if not link then return 0 end
    for _, name in ipairs({ "C_Item.GetDetailedItemLevelInfo", "GetDetailedItemLevelInfo" }) do
        local ok2, level = call(name, link)
        if ok2 and type(level) == "number" then return level end
    end
    return nil
end

-- How much better an item is for this character by Forever Leveling BiS, through the table that
-- addon offers to others (its API.md): .12 is 12% better. Nil without it, or while the item loads.
function Game.UpgradeGain(itemID, link)
    local api = _G.ForeverLevelingBiS_API
    if not ns.Option("from_bis") or type(api) ~= "table" or type(api.GetGain) ~= "function" then return nil end
    link = link or Game.ItemLink(itemID)
    if not link then return nil end
    local ok, gain, loading = plain(pcall(api.GetGain, link))
    if ok and not loading and type(gain) == "number" then return gain end
    return nil
end

-- From how much better on that addon calls it an upgrade.
function Game.UpgradeLeast()
    local api = _G.ForeverLevelingBiS_API
    return type(api) == "table" and tonumber(api.UPGRADE_GAIN) or .05
end

-- Pawn's answer: true, false, or nil when it is no gear or Pawn is not there.
function Game.PawnUpgrade(itemID, link)
    if not ns.Option("from_pawn") or type(_G.PawnIsItemDefinitivelyAnUpgrade) ~= "function" then return nil end
    if type(_G.PawnIsReady) == "function" then
        local ok, ready = pcall(_G.PawnIsReady)
        if not ok or not ready then return nil end
    end
    link = link or Game.ItemLink(itemID)
    if not link then return nil end
    local ok, better = plain(pcall(_G.PawnIsItemDefinitivelyAnUpgrade, link, true))
    if ok and type(better) == "boolean" then return better end
    return nil
end

-- What the game says about an item: { quality, class, bind }, each nil while it is not loaded.
function Game.ItemFacts(item)
    local res = { pcall(function() return _G.C_Item.GetItemInfo(item) end) }
    if not res[1] then return {} end
    return { quality = tonumber(Game.Plain(res[4])), level = tonumber(Game.Plain(res[5])), class = tonumber(Game.Plain(res[13])), bind = tonumber(Game.Plain(res[15])) }
end

function Game.AddonLoaded(name)
    local ok, loaded = call("C_AddOns.IsAddOnLoaded", name)
    return ok and loaded and true or false
end

-- For the town checklist and what is learned from play -------------------------------------------

-- { [quest] = how much of its objectives is done } for every quest in the log.
function Game.QuestProgress()
    local out = {}
    for id, state in pairs(Game.QuestLog()) do
        local ok, list = call("C_QuestLog.GetQuestObjectives", id)
        local done = state == "ready" and 1 or 0
        for _, o in ipairs(ok and type(list) == "table" and list or {}) do
            done = done + (tonumber(Game.Plain(o.numFulfilled)) or 0)
        end
        out[id] = done
    end
    return out
end

local function yes(name, ...)
    local ok, answer = call(name, ...)
    return ok and answer and true or false
end
function Game.InGroup() return yes("IsInGroup") end
function Game.Away() return yes("UnitIsAFK", "player") end
function Game.OnTaxi() return yes("UnitOnTaxi", "player") end
function Game.InCombat() return yes("InCombatLockdown") end

function Game.SpellName(id)
    if type(id) ~= "number" then return nil end
    local ok, name = call("C_Spell.GetSpellName", id)
    return ok and type(name) == "string" and name or nil
end

-- What a vendor pays for one, as far as the game has the item at hand.
function Game.SellPrice(item)
    local known = ns.Data and ns.Data.items and ns.Data.items[item]
    if known and known.sell then return known.sell end
    local ok, price = plain(pcall(function() return (select(11, _G.C_Item.GetItemInfo(item))) end))
    return ok and tonumber(price) or nil
end

-- Free places in the ordinary bags, or nil.
function Game.FreeSlots()
    local free
    for bag = 0, 4 do
        local ok, n, family = call("C_Container.GetContainerNumFreeSlots", bag)
        if ok and type(n) == "number" and (family or 0) == 0 then free = (free or 0) + n end
    end
    return free
end

-- The most worn piece of what is worn: 1 is whole, 0 broken; nil when nothing wears out.
function Game.Durability()
    local least
    for slot = 1, 18 do
        local ok, now, most = call("GetInventoryItemDurability", slot)
        if ok and type(now) == "number" and type(most) == "number" and most > 0 then
            least = math.min(least or 1, now / most)
        end
    end
    return least
end

-- "3 Silver\n40 Copper" in the game's own language -> 340
local COINS = { { "GOLD_AMOUNT", 10000 }, { "SILVER_AMOUNT", 100 }, { "COPPER_AMOUNT", 1 } }
local function coins(text)
    local sum = 0
    for _, coin in ipairs(COINS) do
        local form = _G[coin[1]]
        if type(form) == "string" then
            local pattern = form:gsub("[%(%)%.%+%-%*%?%[%]%^%$]", "%%%0"):gsub("%%d", "(%%d+)")
            sum = sum + (tonumber(text:match(pattern)) or 0) * coin[2]
        end
    end
    return sum
end

-- What lies in the open loot window, by the corpse it comes from: { { guid, npc, item, count } or
-- { guid, npc, copper } }. Not what is stolen from somebody alive.
function Game.Loot()
    local out = {}
    local ok, count = call("GetNumLootItems")
    local _, target = call("UnitGUID", "target")
    local victim = target and not yes("UnitIsDead", "target") and target or nil
    for slot = 1, ok and tonumber(count) or 0 do
        local _, guid = call("GetLootSourceInfo", slot)
        local kind, npc
        if type(guid) == "string" then kind, npc = guid:match("^(%a+)%-%d+%-%d+%-%d+%-%d+%-(%d+)") end
        if kind == "Creature" and guid ~= victim then
            local _, _, name, n = call("GetLootSlotInfo", slot)
            local _, link = call("GetLootSlotLink", slot)
            local item = type(link) == "string" and tonumber(link:match("item:(%d+)"))
            if item then out[#out + 1] = { guid = guid, npc = tonumber(npc), item = item, count = tonumber(n) or 1 }
            elseif type(name) == "string" and coins(name) > 0 then
                out[#out + 1] = { guid = guid, npc = tonumber(npc), copper = coins(name) }
            end
        end
    end
    return out
end

function Game.TrackedQuestTitle()
    local ok, id = call("C_SuperTrack.GetSuperTrackedQuestID")
    if not ok or not id or id == 0 then return nil end
    local ok2, title = call("C_QuestLog.GetTitleForQuestID", id)
    if ok2 and type(title) == "string" and title ~= "" then return title end
    return nil
end

-- For what took Mastercraft's place (2026-12-28) -------------------------------------------------------

-- Seconds until a recipe can be used again: 0 when it can, nil when the game does not say.
function Game.RecipeCooldown(spell)
    local ok, left = call("C_TradeSkillUI.GetRecipeCooldown", spell)
    if ok and type(left) == "number" and left > 0 then return left end
    local ok2, info = call("C_Spell.GetSpellCooldown", spell)
    local start = ok2 and type(info) == "table" and Game.Plain(info.startTime)
    local lasts = start and Game.Plain(info.duration)
    if type(start) == "number" and type(lasts) == "number" and lasts > 0 and GetTime then
        -- a cooldown from before the computer was started has a start that wrapped round
        if start > GetTime() then start = start - 2 ^ 32 / 1000 end
        return math.max(0, start + lasts - GetTime())
    end
    return (ok or type(start) == "number") and 0 or nil
end

-- The number of the herb or vein whose loot is open, or nil.
function Game.LootedObject()
    if yes("IsFishingLoot") then return nil end
    local ok, count = call("GetNumLootItems")
    for slot = 1, ok and tonumber(count) or 0 do
        local _, guid = call("GetLootSourceInfo", slot)
        local id = type(guid) == "string" and guid:match("^GameObject%-%d+%-%d+%-%d+%-%d+%-(%d+)")
        if id then return tonumber(id) end
    end
    return nil
end

-- What is on the line: { { item, count } }, or nil when the open loot is no catch.
function Game.Caught()
    if not yes("IsFishingLoot") then return nil end
    local out, ok, count = {}, call("GetNumLootItems")
    for slot = 1, ok and tonumber(count) or 0 do
        local _, link = call("GetLootSlotLink", slot)
        local _, _, _, n = call("GetLootSlotInfo", slot)
        local item = type(link) == "string" and tonumber(link:match("item:(%d+)"))
        if item then out[#out + 1] = { item = item, count = tonumber(n) or 1 } end
    end
    return out
end

local function inEquipmentSet(bag, slot)
    local ok, there = call("C_Container.GetContainerItemEquipmentSetInfo", bag, slot)
    return ok and there == true
end

local function stacksIn(bags)
    local out = {}
    for _, bag in ipairs(bags) do
        local ok, slots = call("C_Container.GetContainerNumSlots", bag)
        for slot = 1, ok and tonumber(slots) or 0 do
            local ok2, info = call("C_Container.GetContainerItemInfo", bag, slot)
            local item = ok2 and type(info) == "table" and Game.Plain(info.itemID)
            if type(item) == "number" then
                out[#out + 1] = { bag = bag, slot = slot, item = item, count = tonumber(Game.Plain(info.stackCount)) or 1,
                    quality = tonumber(Game.Plain(info.quality)), noValue = info.hasNoValue and true or false,
                    inSet = inEquipmentSet(bag, slot), bound = info.isBound and true or false, locked = info.isLocked and true or false, link = Game.Plain(info.hyperlink) }
            end
        end
    end
    return out
end

-- Every stack in the bags: { { bag, slot, item, count, bound, locked, link } }
function Game.BagStacks() return stacksIn({ 0, 1, 2, 3, 4, 5 }) end

local function bankBags()
    local index, bags = type(Enum) == "table" and Enum.BagIndex or {}, {}
    for i = 1, 9 do bags[#bags + 1] = index["CharacterBankTab_" .. i] end
    if #bags == 0 then bags = { -1, 5, 6, 7, 8, 9, 10, 11 } end
    return bags
end

-- At the bank: whole stacks of an item into the bags until there are `count`. How many came.
function Game.TakeFromBank(item, count)
    local taken = 0
    if Game.InCombat() then return taken end
    for _, stack in ipairs(stacksIn(bankBags())) do
        if taken >= count then break end
        if stack.item == item and not stack.locked and call("C_Container.UseContainerItem", stack.bag, stack.slot) then
            taken = taken + stack.count
        end
    end
    return taken
end

-- Write a letter as far as the Send button: to whom, about what, and the stacks. How many went in.
function Game.FillMail(name, subject, stacks)
    if Game.InCombat() or not _G.SendMailNameEditBox or type(_G.ClickSendMailItemButton) ~= "function" then return 0 end
    if type(_G.MailFrameTab_OnClick) == "function" then call("MailFrameTab_OnClick", nil, 2) end
    pcall(_G.SendMailNameEditBox.SetText, _G.SendMailNameEditBox, name)
    if _G.SendMailSubjectEditBox then pcall(_G.SendMailSubjectEditBox.SetText, _G.SendMailSubjectEditBox, subject) end
    local most, place, sent = tonumber(_G.ATTACHMENTS_MAX_SEND) or 12, 1, 0
    for _, stack in ipairs(stacks) do
        while place <= most and select(2, call("GetSendMailItem", place)) do place = place + 1 end
        if place > most then break end
        call("ClearCursor")
        call("C_Container.PickupContainerItem", stack.bag, stack.slot)
        if call("ClickSendMailItemButton", place) then sent = sent + 1 end
        call("ClearCursor")
        place = place + 1
    end
    return sent
end

local POLE = { class = 2, sub = 20 }
function Game.IsPole(item)
    local res = { call("C_Item.GetItemInfoInstant", item) }
    return res[1] and res[7] == POLE.class and res[8] == POLE.sub or false
end

-- The item in an equipment slot, or nil.
function Game.Worn(slot)
    local ok, item = call("GetInventoryItemID", "player", slot)
    return ok and tonumber(item) or nil
end

function Game.PoleWorn()
    local item = Game.Worn(16)
    return item ~= nil and Game.IsPole(item)
end

-- Seconds a lure on the pole still holds, or nil.
function Game.LureLeft()
    local ok, has, left = call("GetWeaponEnchantInfo")
    return ok and has and (tonumber(left) or 0) / 1000 or nil
end

function Game.Equip(item, slot)
    if Game.InCombat() then return false end
    return (call("C_Item.EquipItemByName", item, slot)) or (call("EquipItemByName", item, slot))
end

function Game.CVar(name)
    local ok, value = call("C_CVar.GetCVar", name)
    return ok and value ~= nil and tostring(value) or nil
end
function Game.SetCVar(name, value) return (call("C_CVar.SetCVar", name, value)) end

-- Is one of these tracking spells on? nil when the game does not say, or another one is on by choice.
function Game.Tracking(spells)
    local ok, count = call("C_Minimap.GetNumTrackingTypes")
    if not ok or type(count) ~= "number" or count == 0 then return nil end
    for i = 1, count do
        local ok2, info = call("C_Minimap.GetTrackingInfo", i)
        if ok2 and type(info) == "table" and info.active then
            if spells[Game.Plain(info.spellID) or 0] then return true end
            if info.type == "spell" then return nil end
        end
    end
    return false
end

-- What the open trainer can teach now: { { index, name, cost } }
function Game.TrainerServices()
    local out, ok, count = {}, call("GetNumTrainerServices")
    for i = 1, ok and tonumber(count) or 0 do
        local res = { call("GetTrainerServiceInfo", i) }
        -- the order of the answers differs between clients: the state is the word among them
        local free = res[1] and (res[3] == "available" or res[4] == "available")
        if free and type(res[2]) == "string" then
            local ok2, cost = call("GetTrainerServiceCost", i)
            out[#out + 1] = { index = i, name = res[2], cost = ok2 and tonumber(cost) or 0 }
        end
    end
    return out
end
function Game.SelectService(index) return (call("SelectTrainerService", index)) end

-- Where the character is in the world, in yards north and west; nil where the game hides it.
function Game.Position()
    local ok, north, west = call("UnitPosition", "player")
    if ok and type(north) == "number" and type(west) == "number" then return north, west end
    local zone = Game.Zone()
    if not zone.map or zone.inInstance or not zone.x then return nil end
    local _, n, w = ns.Travel.World(zone.map, zone.x, zone.y)
    return n, w
end

-- The minimap: yards from its middle to its edge, and which way is up (0 is north, else in radians).
function Game.MinimapView()
    local ok, radius = call("C_Minimap.GetViewRadius")
    if not ok or type(radius) ~= "number" or radius <= 0 then return nil end
    if Game.CVar("rotateMinimap") ~= "1" then return radius, 0 end
    local ok2, facing = call("GetPlayerFacing")
    return radius, ok2 and tonumber(facing) or 0
end

-- At a vendor -----------------------------------------------------------------------------------------

-- Is the vendor's window really there? (nil in a client without that frame: the events have to do)
function Game.AtVendor()
    local f = _G.MerchantFrame
    if type(f) ~= "table" or type(f.IsShown) ~= "function" then return true end
    return f:IsShown() and true or false
end

-- Hand one stack to the vendor, if it is still the one that was looked at.
function Game.SellStack(stack)
    if Game.InCombat() then return false end
    local ok, info = call("C_Container.GetContainerItemInfo", stack.bag, stack.slot)
    if not ok or type(info) ~= "table" or info.isLocked or Game.Plain(info.itemID) ~= stack.item then return false end
    return (call("C_Container.UseContainerItem", stack.bag, stack.slot))
end

-- Repair everything with the player's own money. What it cost, or nil.
function Game.Repair()
    if not yes("CanMerchantRepair") then return nil end
    local ok, cost, needed = call("GetRepairAllCost")
    local ok2, money = call("GetMoney")
    if not ok or not needed or type(cost) ~= "number" or cost <= 0 or not ok2 or type(money) ~= "number" or money < cost then return nil end
    return call("RepairAllItems") and cost or nil
end

function Game.ShiftDown() return yes("IsShiftKeyDown") end

-- What the player is casting: { channel, name, icon, length, from, to }, or nil. Unlike all else here
-- the name, the icon and the length (an object of the game's) are handed on as they are, secret or not:
-- they are only ever shown. from and to are seconds, there only when the game gives them openly.
function Game.Casting()
    for _, way in ipairs({ { "UnitCastingInfo", "UnitCastingDuration" }, { "UnitChannelInfo", "UnitChannelDuration" } }) do
        local info, length = _G[way[1]], _G[way[2]]
        if type(info) == "function" then
            local ok, name, _, icon, from, to = pcall(info, "player")
            local secret = ok and type(_G.issecretvalue) == "function" and _G.issecretvalue(name)
            if ok and (secret or name ~= nil) then
                from, to = tonumber(Game.Plain(from)), tonumber(Game.Plain(to))
                local ok2, object = false, nil
                if type(length) == "function" then ok2, object = pcall(length, "player") end
                return { channel = way[1] == "UnitChannelInfo", name = name, icon = icon, length = ok2 and object or nil,
                    from = from and to and from / 1000, to = from and to and to / 1000 }
            end
        end
    end
    return nil
end
