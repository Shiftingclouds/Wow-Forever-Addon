local ADDON, ns = ...
local Landmarks = {}
ns.Landmarks = Landmarks

-- Short recognition cues from the packaged route notes. Key by encounter name
-- so an inserted optional stop cannot move a cue onto a different boss.
local cues = {
    ruinsoflordaeron = {
        ["Witherfang"] = { "King's Alley", "Look for the broodlings on the patrol just past the entrance." },
        ["The Butcher"] = { "Lordamere Overlook", "Look for The Baron in the southeast by the overlook." },
        ["Viktor the Vile"] = { "Burned-out house", "Find the fireplace in Lordamere Overlook. Clicking the fire starts five waves." },
        ["The Abandoned"] = { "Red-eyed statue", "Look along Market Street. Approaching the statue starts three waves.", "Market Street" },
        ["Bjork"] = { "Market Street patrol", "From Market Street the patrol goes north, then west." },
        ["Rath'mael"] = { "Graveyard fence", "Follow the fence around to the summoning circle inside the graveyard.", "Lordaeron Graveyard" },
    },
    shadowfang = {
        ["Rethilgore"] = { "Prisoner's cell", "After Rethilgore, free the prisoner to open the way to the courtyard." },
        ["Razorclaw the Butcher"] = { "North end of the Dining Hall", "Razorclaw is the northern marker. Silverlaine is southwest of it." },
        ["Baron Silverlaine"] = { "South end of the Dining Hall", "Look for Silverlaine at the southwest end of the route." },
        ["Commander Springvale"] = { "Courtyard after the Dining Hall", "Springvale is on the west side of the courtyard near the stables." },
        ["Odo the Blindwatcher"] = { "South end of the Wall Walk", "Odo is south of the optional Deathsworn Captain." },
        ["Fenrus the Devourer"] = { "Lower Observatory", "Find Fenrus on the lower level. The Book of Ur is southwest of the marker." },
        ["Wolf Master Nandos"] = { "Wolf Master's room", "Nandos is southwest of Arugal on the same floor." },
        ["Archmage Arugal"] = { "Northeast chamber", "Arugal is northeast of Nandos at the end of the route." },
    },
    deadmines = {
        ["Gilnid"] = { "Goblin Foundry", "Use the foundry as your landmark before the route changes floors." },
        ["Mr. Smite"] = { "Ironclad Cove", "Look for the cannon at the cove door." },
    },
}

local function floorName(rec, map)
    return (ns.Dungeon.FloorName(rec, map)) or "Route map"
end

function Landmarks.Recognizes(key, rec, text)
    for _, floor in ipairs(rec.floors or {}) do
        if floor.name == text and text ~= rec.name then return true end
    end
    for _, cue in pairs(cues[key] or {}) do
        if (cue[3] or cue[1]) == text then return true end
    end
    return false
end

-- Give passage floors without bosses their own choice, including maps
-- whose data only provides floor names. Preserve the numbered boss indices:
-- the rares nobody has recorded a place for are the last stops, and have no
-- marker to look for.
local function options(key, rec)
    local rows, covered = {}, {}
    for i, stop in ipairs(rec.stops or {}) do
        if not stop.floor then break end
        local cue = cues[key] and cues[key][stop.name]
        local level = floorName(rec, stop.floor)
        rows[i] = { index = i, stop = i, floor = stop.floor, level = level,
            name = cue and cue[1] or stop.name, room = cue and (cue[3] or cue[1]),
            detail = cue and cue[2] or ("Look for marker " .. i .. " on " .. level .. ".") }
        covered[stop.floor] = true
    end
    for _, floor in ipairs(rec.floors or {}) do
        if not covered[floor.map] then
            local name = floorName(rec, floor.map)
            local detail = "This floor has no mapped boss. Compare the floor name with your map."
            if key == "shadowfang" and floor.map == 312 then
                detail = "The route crosses the den between the Wall Walk and the Lower Observatory."
            elseif key == "shadowfang" and floor.map == 314 then
                detail = "The upper level connects the Lower Observatory and Lord Godfrey's Chamber."
            end
            rows[#rows + 1] = { index = #rows + 1, floor = floor.map, level = name, name = name, detail = detail }
        end
    end
    return rows
end

function Landmarks.Get(key, rec, index)
    return options(key, rec)[index]
end

-- A main route may visit a floor twice. Match each boss to a recorded
-- vertex in the closest pass. Never draw a shortcut through a wall.
local function distance(pts, j, spot)
    local dx = pts[j] - spot.x
    local dy = (pts[j + 1] - spot.y) * 668 / 1002
    return dx * dx + dy * dy
end

local function onPath(paths, choice, step)
    local best, which, at = .10 ^ 2
    for i, path in ipairs(paths) do
        if path.floor == choice.floor then
            if not step then return i end
            for j = 1, #path.pts - 1, 2 do
                local d = distance(path.pts, j, step)
                if d < best then best, which, at = d, i, j end
            end
        end
    end
    return which, at
end

-- These routes have been checked for ordered, connected passes, though they
-- come back to a floor.
local ordered = { shadowfang = true, deadmines = true, ruinsoflordaeron = true }

-- In other dungeons the source can group paths by map number instead of
-- traversal. The way is certain where every floor is crossed in one go (its
-- pieces join end to start) and the bosses lie on the floors in that order.
local JOINED = .02
function Landmarks.Certain(rec, paths)
    if #paths == 0 then return false end
    local at, last = { [paths[1].floor] = 1 }, 1
    for i = 2, #paths do
        local before, path = paths[i - 1], paths[i]
        if path.floor ~= before.floor then
            if at[path.floor] then return false end
            last = last + 1
            at[path.floor] = last
        else
            local n = #before.pts
            if distance(path.pts, 1, { x = before.pts[n - 1], y = before.pts[n] }) > JOINED ^ 2 then return false end
        end
    end
    local floor = 1
    for _, stop in ipairs(rec.stops or {}) do
        local here = stop.floor and at[stop.floor]
        if here then
            if here < floor then return false end
            floor = here
        end
    end
    return true
end

-- Where a stop belongs on the main route. A boss at the end of a side path is
-- placed where that path leaves the route, not at the point nearest to the
-- boss, which can lie behind a wall and past other bosses.
local function joins(paths, sides, choice, step)
    if not step then return step end
    local i, at = onPath(sides, choice, step)
    if not i then return step end
    local m, n = onPath(paths, choice, step)
    if m and distance(paths[m].pts, n, step) <= distance(sides[i].pts, at, step) then return step end
    local pts, best, point = sides[i].pts, nil, step
    for _, k in ipairs({ 1, #pts - 1 }) do
        local spot = { x = pts[k], y = pts[k + 1] }
        local mi, ni = onPath(paths, choice, spot)
        local d = mi and distance(paths[mi].pts, ni, spot)
        if d and (not best or d < best) then best, point = d, spot end
    end
    return point
end

local function trail(view, rec, start, finish)
    if not finish or start == finish then return end
    local paths, sides = {}, {}
    for _, path in ipairs(view.paths) do
        local list = path.kind == "main" and paths or sides
        list[#list + 1] = path
    end
    if not ordered[view.key] and not Landmarks.Certain(rec, paths) then return end
    local first, a = onPath(paths, start, joins(paths, sides, start, view.steps[start.stop]))
    local last, b = onPath(paths, finish, joins(paths, sides, finish, view.step))
    if not first or not last or (first == last and a == b) then return end
    local pages = {}
    local direction = first <= last and 1 or -1
    for i = first, last, direction do
        local path = paths[i]
        local left = direction == 1 and 1 or #path.pts - 1
        local right = direction == 1 and #path.pts - 1 or 1
        if i == first and a then left = a end
        if i == last then right = b end
        pages[#pages + 1] = { path = path, floor = path.floor, name = floorName(rec, path.floor),
            first = math.min(left, right), last = math.max(left, right) }
    end
    return pages
end

function Landmarks.Build(view, selected)
    local rec = ns.Dungeon.Get(view.key)
    local rows = options(view.key, rec)
    if #rows == 0 then return end
    local start = rows[selected] or rows[view.landmark]
    if not start and view.roomCurrent then
        for _, row in ipairs(rows) do
            if row.room == view.room then start = row break end
            if row.level == view.room and (not start or row.index == view.target) then start = row end
        end
    end
    start = start or rows[view.confirmed] or rows[view.target] or rows[1]
    local goal = view.step
    local target
    if goal then
        target = "Goal  " .. goal.index .. ". " .. goal.name
        if start.floor ~= goal.floor then target = target .. "  /  " .. floorName(rec, goal.floor) end
    end
    local from = view.landmark == start.index
    return { choice = start, count = #rows, selected = start.index, matched = from,
        trail = from and trail(view, rec, start, rows[view.target]) or nil,
        previous = (start.index - 2) % #rows + 1, following = start.index % #rows + 1,
        goal = target, goalIndex = view.target, confirmed = view.steps[view.confirmed] }
end
