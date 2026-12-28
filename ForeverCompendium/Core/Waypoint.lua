local ADDON, ns = ...

-- Show on map: a pin at a place (TomTom's waypoint when TomTom is installed,
-- else the game's own user waypoint) and the world map opened on its map.
-- Plan is game-free. Show reads every game function at call time and calls
-- each one inside pcall; nothing is touched when this file loads.
local Waypoint = {}
ns.Waypoint = Waypoint

local FROM = "Forever Compendium"

-- "tomtom" | "blizzard" | "mapOnly"
function Waypoint.Plan(hasTomTom, canUserWaypoint)
    if hasTomTom then return "tomtom" end
    if canUserWaypoint then return "blizzard" end
    return "mapOnly"
end

-- pcall on a function that may be missing; a missing one counts as failed.
local function try(fn, ...)
    if fn == nil then return false end
    return pcall(fn, ...)
end

local function field(t, name)
    if type(t) ~= "table" then return nil end
    return t[name]
end

local function hasTomTom()
    return ns.Option("from_tomtom") and type(TomTom) == "table" and TomTom.AddWaypoint ~= nil
end

-- false when the game says no or the question itself fails
local function canUserWaypoint(map)
    local ok, can = try(field(C_Map, "CanSetUserWaypointOnMap"), map)
    return ok and can and true or false
end

-- TomTom options (core\waypoints.lua, TomTom:AddWaypoint): crazy, the arrow
-- follows this waypoint whatever the auto-queue setting; persistent = false,
-- not saved across sessions; silent, TomTom prints no chat line.
-- For a place it already has a waypoint at, TomTom hands that one back and
-- leaves the arrow where it was, so the arrow is turned to it here.
local function pinTomTom(map, x, y, label)
    local ok, uid = try(TomTom.AddWaypoint, TomTom, map, x, y,
        { title = label, from = FROM, crazy = true, persistent = false, silent = true })
    if ok and type(uid) == "table" then
        try(TomTom.SetCrazyArrow, TomTom, uid, uid.arrivaldistance or 15, label)
    end
    return ok, uid
end

local function pinBlizzard(map, x, y)
    local ok, point = try(field(UiMapPoint, "CreateFromCoordinates"), map, x, y)
    if not ok or point == nil then return false end
    local set, wasSet = try(field(C_Map, "SetUserWaypoint"), point)
    if not set or wasSet == false then return false end   -- the game answers whether it took the pin
    return (try(field(C_SuperTrack, "SetSuperTrackedUserWaypoint"), true))
end

-- The world map may be closed to addons in combat: leave it shut then.
-- C_Map.OpenWorldMap is preferred: opening the map through the global from
-- addon code can leave the map's state tainted for the session (noted by
-- Questie and ForeverLevelingBiS on this client).
local function openMap(map)
    local ok, inCombat = try(InCombatLockdown)
    if ok and inCombat then return false end
    local open = field(C_Map, "OpenWorldMap")
    if open ~= nil then return (try(open, map)) end
    return (try(OpenWorldMap, map))
end

local function sayMapShut(label)
    ns.Print("Open your map to see the pin for " .. label .. ".")
end

-- The game may refuse to open the map without an error. Look on the next
-- frame, when a map that did open is there; our windows make room for it.
local function checkMap(label)
    C_Timer.After(0, function()
        local ok, shown = try(field(WorldMapFrame, "IsShown"), WorldMapFrame)
        if ok and not shown then sayMapShut(label) end
        if ok and shown and ns.UI and ns.UI.StepBehindMap then ns.UI.StepBehindMap() end
    end)
end

-- The game's own pin, when this map allows one; true when it was placed.
local function gamePin(map, x, y)
    if Waypoint.Plan(false, canUserWaypoint(map)) ~= "blizzard" then return false end
    return pinBlizzard(map, x, y)
end

-- A pin without opening the map, for the leveling guide: it moves on by itself.
-- TomTom keeps every waypoint, so the guide's last one goes first.
local placed
function Waypoint.Place(map, x, y, label)
    if Waypoint.Plan(hasTomTom(), false) == "tomtom" then
        if type(placed) == "table" then try(TomTom.RemoveWaypoint, TomTom, placed) end
        local ok, uid = pinTomTom(map, x, y, label)
        placed = ok and uid or nil
        if ok then return true end
    end
    return gamePin(map, x, y)
end

-- A click on a Show on map button. TomTom's waypoint when TomTom is there,
-- else (or when TomTom raises) the game's own pin; then the map opens.
-- Answers in chat only when no pin could be placed, or the map stayed shut.
function Waypoint.Show(map, x, y, label)
    label = label or "this place"
    local pinned = false
    if Waypoint.Plan(hasTomTom(), false) == "tomtom" then
        pinned = pinTomTom(map, x, y, label)
    end
    if not pinned then pinned = gamePin(map, x, y) end
    local opened = openMap(map)
    if not pinned then
        ns.Print("Could not place a map pin for " .. label .. ".")
    elseif not opened then
        sayMapShut(label)
    else
        checkMap(label)
    end
    return pinned
end
