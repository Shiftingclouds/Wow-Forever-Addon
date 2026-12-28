local ADDON, ns = ...

-- Freezes, and whose they were (owner, 2026-12-28: changing the page of the action bar stops the game for
-- seconds). A frame that took long is noted with what each addon used of it, by the game's own measuring
-- (C_AddOnProfiler, always on). /fc lag shows the last ones; they are saved, so they can be read later.
local Lag = {}
ns.Lag = Lag

local LONG = .4                         -- seconds of one picture that count as a freeze
local QUIET = 15                        -- after a loading screen the game is busy, and nothing is noted
local KEEP, SHOWN, MOST = 20, 5, 4      -- freezes kept, freezes shown, addons noted for each
local WORTH = 5                         -- milliseconds below which an addon is not worth a word
local METRIC = type(Enum) == "table" and Enum.AddOnProfilerMetric or {}

local frame = CreateFrame("Frame")
local quietFor, paged, after = QUIET, 9, nil

local function metric(fn, which)
    local ok, value = pcall(fn, which)
    return ok and tonumber(value) or nil
end

-- What the addons used of the last frame: { { name, milliseconds }, ... }, the most first; and all together.
local function used()
    local P = C_AddOnProfiler
    if type(P) ~= "table" or not METRIC.LastTime then return nil end
    local ok, top = pcall(P.GetTopKAddOnsForMetric, METRIC.LastTime, MOST)
    if not ok or type(top) ~= "table" then return nil end
    local list = {}
    for _, one in ipairs(top) do
        if one.metricValue >= WORTH then list[#list + 1] = { one.addOnName, math.floor(one.metricValue + .5) } end
    end
    return list, metric(P.GetOverallMetric, METRIC.LastTime)
end

local function note(seconds)
    local db = ns.DB()
    db.lag = type(db.lag) == "table" and db.lag or {}
    local addons, all = used()
    local one = { at = date and date("%H:%M:%S") or "", seconds = math.floor(seconds * 10 + .5) / 10, addons = addons, all = all and math.floor(all + .5),
        page = paged < 2 + seconds or nil, fight = ns.Game.InCombat() or nil }
    table.insert(db.lag, 1, one)
    db.lag[KEEP + 1] = nil
    return one
end

function Lag.Step(seconds)
    paged = paged + seconds
    if quietFor > 0 then quietFor = quietFor - math.min(seconds, 1) return end
    if after then                       -- the game may close its account of a frame only in the next one
        local addons, all = used()
        local had, now = after.addons and after.addons[1], addons and addons[1]
        if now and now[2] > (had and had[2] or 0) then after.addons, after.all = addons, all and math.floor(all + .5) end
        after = nil
    end
    if seconds >= LONG then after = note(seconds) end
end

local function said(one)
    local parts = {}
    for _, a in ipairs(one.addons or {}) do parts[#parts + 1] = ("%s %.1f s"):format(a[1], a[2] / 1000) end
    local by = not one.addons and "the game did not say by whom"
        or #parts == 0 and "no addon, the game itself"
        or table.concat(parts, ", ")
    return ("%s  %.1f s%s: %s"):format(one.at, one.seconds, one.page and " (bar page changed)" or "", by)
end

function Lag.Print()
    local list = ns.DB().lag
    if ns.Option("lagWatch") == false then return ns.Print("The freeze watch is off. Settings, Features turns it on.") end
    if type(list) ~= "table" or #list == 0 then return ns.Print("No freeze noted yet. Do what makes the game stop, then type /fc lag again.") end
    ns.Print("The last freezes, and the addons that took the time:")
    for i = 1, math.min(SHOWN, #list) do ns.Print(said(list[i])) end
end

function Lag.Refresh()
    after = nil
    frame:SetScript("OnUpdate", ns.Option("lagWatch") and function(_, seconds) ns.Guarded("freeze watch", Lag.Step, seconds) end or nil)
end

ns.On("PLAYER_LOGIN", Lag.Refresh)
for _, event in ipairs({ "PLAYER_ENTERING_WORLD", "LOADING_SCREEN_DISABLED" }) do ns.On(event, function() quietFor = QUIET end) end
ns.On("ACTIONBAR_PAGE_CHANGED", function() paged = 0 end)
