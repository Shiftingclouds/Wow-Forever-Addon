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

-- true, false (the game says no) or nil (the question itself failed)
local function canUserWaypoint(map)
    local ok, can = try(field(C_Map, "CanSetUserWaypointOnMap"), map)
    if not ok then return nil end
    return can and true or false
end

local function pinTomTom(map, x, y, label)
    return (try(TomTom.AddWaypoint, TomTom, map, x, y, { title = label, from = FROM }))
end

local function pinBlizzard(map, x, y)
    local ok, point = try(field(UiMapPoint, "CreateFromCoordinates"), map, x, y)
    if not ok or point == nil then return false end
    if not try(field(C_Map, "SetUserWaypoint"), point) then return false end
    return (try(field(C_SuperTrack, "SetSuperTrackedUserWaypoint"), true))
end

-- The world map may be closed to addons in combat: leave it shut then.
local function openMap(map)
    local ok, inCombat = try(InCombatLockdown)
    if ok and inCombat then return false end
    return (try(OpenWorldMap, map))
end

-- A click on a Show on map button. Answers in chat only when the pin could
-- not be placed or the map could not be opened.
function Waypoint.Show(map, x, y, label)
    label = label or "this place"
    local pinned, failed = false, false
    local tomtom = hasTomTom()
    local can = false
    if not tomtom then
        can = canUserWaypoint(map)
        if can == nil then failed, can = true, false end
    end
    local plan = Waypoint.Plan(tomtom, can)
    if plan == "tomtom" then
        pinned = pinTomTom(map, x, y, label)
    elseif plan == "blizzard" then
        pinned = pinBlizzard(map, x, y)
    end
    if plan ~= "mapOnly" and not pinned then failed = true end
    local opened = openMap(map)
    if failed or (not pinned and not opened) then
        ns.Print("Could not place a map pin for " .. label .. ".")
    elseif pinned and not opened then
        ns.Print("Open your map to see the pin for " .. label .. ".")
    end
end
