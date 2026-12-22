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
    return type(TomTom) == "table" and TomTom.AddWaypoint ~= nil
end

-- false when the game says no or the question itself fails
local function canUserWaypoint(map)
    local ok, can = try(field(C_Map, "CanSetUserWaypointOnMap"), map)
    return ok and can and true or false
end

-- TomTom options (core\waypoints.lua, TomTom:AddWaypoint): crazy, the arrow
-- follows this waypoint whatever the auto-queue setting; persistent = false,
-- not saved across sessions; silent, TomTom prints no chat line.
local function pinTomTom(map, x, y, label)
    return (try(TomTom.AddWaypoint, TomTom, map, x, y,
        { title = label, from = FROM, crazy = true, persistent = false, silent = true }))
end

local function pinBlizzard(map, x, y)
    local ok, point = try(field(UiMapPoint, "CreateFromCoordinates"), map, x, y)
    if not ok or point == nil then return false end
    if not try(field(C_Map, "SetUserWaypoint"), point) then return false end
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

-- The game's own pin, when this map allows one; true when it was placed.
local function gamePin(map, x, y)
    if Waypoint.Plan(false, canUserWaypoint(map)) ~= "blizzard" then return false end
    return pinBlizzard(map, x, y)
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
        ns.Print("Open your map to see the pin for " .. label .. ".")
    end
    return pinned
end
