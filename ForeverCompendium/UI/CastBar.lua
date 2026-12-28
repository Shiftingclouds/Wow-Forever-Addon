local ADDON, ns = ...

-- The player's own cast bar: a violet nebula that fills up behind a shooting star (owner's request,
-- 2026-12-28). In a fight the game may keep the times of a cast to itself, so the game moves the fill
-- (SetTimerDuration) and all that follows the star hangs on the end of the fill; no time is ever
-- reckoned with here unless the game gives it openly. The pictures are drawn by tools/fc_tools/castbar.py.
local UI, W = ns.UI, ns.Widgets
local Cast = {}
UI.CastBar = Cast

local ART = "Interface\\AddOns\\ForeverCompendium\\Art\\Cast\\"
local SHAPES = "Interface\\AddOns\\ForeverCompendium\\Art\\Bars\\"
local RAINBOW = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\rainbow.tga"
local CLAMP = "CLAMPTOBLACKADDITIVE"
local LAP = 1 / 8                       -- one rainbow of the eight on the strip
local SPAN = .6                         -- how much of the nebula's picture the bar shows
local WHITE, GROUND, RED = { 1, 1, 1 }, { .04, .02, .1, .9 }, { 1, .16, .3 }
local LEAVE = { done = .45, broken = .9, gone = .25 }       -- seconds to fade away
local SPARKS = 7
local PLACE = { 0, -170 }               -- from the middle of the screen

local frame, status, lit, rest, sky, top, words, icon
local cast                              -- what is being cast: what Game.Casting said, and its id
local state, left                       -- "cast", or one of LEAVE and the seconds until it is gone
local testing, broken
local drift, turn = 0, 0                -- how far the nebula and the rainbow have come

-- Building it -----------------------------------------------------------------------------------------------

local function layer(parent, level, clips)
    local f = CreateFrame("Frame", nil, parent)
    f:SetFrameLevel(frame:GetFrameLevel() + level)
    if clips then f:SetClipsChildren(true) end
    return f
end

-- A picture over the whole bar, cut to its shape.
local function over(parent, file, blend, alpha, sub)
    if not parent.cut then
        parent.cut = parent:CreateMaskTexture()
        parent.cut:SetTexture(ART .. "shape.tga", CLAMP, CLAMP)
        parent.cut:SetAllPoints(frame)
    end
    local t = parent:CreateTexture(nil, "ARTWORK", nil, sub or 0)
    t:SetTexture(file, "REPEAT", "CLAMP")
    t:SetAllPoints(frame)
    t:SetBlendMode(blend)
    t:SetAlpha(alpha)
    t:AddMaskTexture(parent.cut)
    return t
end

local function build()
    frame = CreateFrame("Frame", "ForeverCompendiumCastBar", UIParent)
    frame:SetFrameStrata("MEDIUM")
    frame:SetClampedToScreen(true)
    frame:SetMovable(true)
    frame:SetDontSavePosition(true)
    frame:RegisterForDrag("LeftButton")
    frame:SetScript("OnDragStart", function(f) f:StartMoving() end)
    frame:SetScript("OnDragStop", function(f)
        f:StopMovingOrSizing()
        local x, y = f:GetCenter()
        local mx, my = UIParent:GetCenter()
        ns.DB().castPos = { x = x - mx, y = y - my }
    end)
    frame:SetScript("OnMouseUp", function(_, button) if button == "RightButton" then Cast.Test(false) end end)
    frame.ground = over(frame, ART .. "shape.tga", "BLEND", 1, -2)
    W.VertexColor(frame.ground, GROUND)
    frame.far = over(frame, ART .. "nebula.tga", "BLEND", .32, -1)

    -- the game's own fill, unseen: only its end is wanted
    status = CreateFrame("StatusBar", nil, frame)
    status:SetAllPoints(frame)
    status:SetStatusBarTexture(ns.Theme.texture.flat)
    status:SetStatusBarColor(1, 1, 1, 0)
    local fill = status:GetStatusBarTexture()

    -- a window on what is filled, and one on what is not; the pictures behind them stay where they are
    lit, rest = layer(frame, 2, true), layer(frame, 2, true)
    lit:SetPoint("TOPLEFT", frame, "TOPLEFT", 0, 0)
    lit:SetPoint("BOTTOMRIGHT", fill, "BOTTOMRIGHT", 0, 0)
    rest:SetPoint("TOPLEFT", fill, "TOPRIGHT", 0, 0)
    rest:SetPoint("BOTTOMRIGHT", frame, "BOTTOMRIGHT", 0, 0)
    local inside, behind = layer(lit, 3), layer(rest, 3)
    lit.nebula = over(inside, ART .. "nebula.tga", "BLEND", 1, 0)
    lit.rainbow = over(inside, RAINBOW, "ADD", .16, 1)
    lit.dust = over(inside, ART .. "dust.tga", "ADD", .6, 2)
    for part, f in pairs({ [lit] = inside, [rest] = behind }) do
        part.tail = over(f, ART .. "tail.tga", "ADD", 1, 3)
        part.tail:ClearAllPoints()
    end
    lit.tail:SetPoint("RIGHT", fill, "RIGHT", 0, 0)
    rest.tail:SetPoint("LEFT", fill, "RIGHT", 0, 0)
    rest.tail:SetTexCoord(1, 0, 0, 1)                    -- a channel runs back: the star flies the other way

    sky = layer(frame, 4, true)
    sky:SetAllPoints(frame)
    local air = layer(sky, 5)
    sky.dust = over(air, ART .. "dust.tga", "ADD", .45, 0)
    sky.streak = over(air, ART .. "streak.tga", "ADD", 1, 1)

    top = layer(frame, 6)
    top:SetAllPoints(frame)
    top.edgeCut = top:CreateMaskTexture()
    top.edgeCut:SetTexture(ART .. "edge.tga", CLAMP, CLAMP)
    top.edgeCut:SetAllPoints(frame)
    top.edge = top:CreateTexture(nil, "ARTWORK")
    top.edge:SetTexture(RAINBOW)
    top.edge:SetAllPoints(frame)
    top.edge:AddMaskTexture(top.edgeCut)
    top.flash = over(top, ART .. "shape.tga", "ADD", 0, 2)
    top.head = top:CreateTexture(nil, "OVERLAY", nil, 2)
    top.head:SetTexture(ART .. "head.tga")
    top.head:SetBlendMode("ADD")
    top.head:SetPoint("CENTER", fill, "RIGHT", 0, 0)
    top.sparks = {}
    for i = 1, SPARKS do
        local t = top:CreateTexture(nil, "OVERLAY", nil, 1)
        t:SetTexture(ART .. "head.tga")
        t:SetBlendMode("ADD")
        t:SetAlpha(0)
        top.sparks[i] = { t = t, age = 0, life = i / SPARKS, x = 0, y = 0, dy = 0, size = 1 }
    end

    words = layer(frame, 8)
    words:SetAllPoints(frame)
    words.name, words.time = W.Text(words, ""), W.Text(words, "")
    for _, t in pairs({ words.name, words.time }) do W.TextColor(t, WHITE) end
    words.time:SetPoint("RIGHT", frame, "RIGHT", -10, 0)
    words.time:SetJustifyH("RIGHT")
    words.name:SetPoint("LEFT", frame, "LEFT", 10, 0)
    words.name:SetPoint("RIGHT", words.time, "LEFT", -8, 0)
    words.name:SetJustifyH("LEFT")
    words.name:SetWordWrap(false)

    icon = layer(frame, 8)
    icon.cut, icon.edgeCut = icon:CreateMaskTexture(), icon:CreateMaskTexture()
    icon.ground, icon.t, icon.edge = icon:CreateTexture(nil, "BACKGROUND"), icon:CreateTexture(nil, "ARTWORK"), icon:CreateTexture(nil, "OVERLAY")
    for _, t in ipairs({ icon.cut, icon.edgeCut, icon.ground, icon.t, icon.edge }) do t:SetAllPoints(icon) end
    icon.t:AddMaskTexture(icon.cut)
    icon.edge:SetTexture(RAINBOW)
    icon.edge:AddMaskTexture(icon.edgeCut)
    frame:Hide()
end

-- Size, place and what is on it, as chosen in Settings.
local function dress()
    local w, h = ns.Option("castWidth"), ns.Option("castHeight")
    frame:SetSize(w, h)
    frame:ClearAllPoints()
    local pos = ns.DB().castPos
    local mine = type(pos) == "table" and tonumber(pos.x) and tonumber(pos.y)
    frame:SetPoint("CENTER", UIParent, "CENTER", mine and pos.x or PLACE[1], mine and pos.y or PLACE[2])
    lit.tail:SetSize(h * 5, h)
    rest.tail:SetSize(h * 5, h)
    top.head:SetSize(h * 2.1, h * 2.1)
    sky.streak:ClearAllPoints()
    sky.streak:SetSize(h * 2.6, h * .3)
    lit.rainbow:SetAlpha(ns.Option("castColour") == "rainbow" and .5 or .16)
    for _, t in pairs({ words.name, words.time }) do W.Font(t, "strong", h < 22 and "small" or "body") end
    words.name:SetShown(ns.Option("castName"))
    words.time:SetShown(ns.Option("castTime"))
    local shape = ns.Option("barShape")
    icon:SetSize(h * 1.6, h * 1.6)
    icon:ClearAllPoints()
    icon:SetPoint("RIGHT", frame, "LEFT", -4, 0)
    icon.cut:SetTexture(SHAPES .. shape .. "-fill.tga", CLAMP, CLAMP)
    icon.edgeCut:SetTexture(SHAPES .. shape .. "-" .. ns.Option("barEdge") .. ".tga", CLAMP, CLAMP)
    icon.ground:SetTexture(SHAPES .. shape .. "-fill.tga")
    W.VertexColor(icon.ground, GROUND)
    icon:SetShown(ns.Option("castIcon"))
end

-- Moving it ------------------------------------------------------------------------------------------------

local function scroll()
    lit.nebula:SetTexCoord(drift, drift + SPAN, 0, 1)
    frame.far:SetTexCoord(drift, drift + SPAN, 0, 1)
    local near = drift * 2 % 1                             -- the stars are nearer, so they pass faster
    lit.dust:SetTexCoord(near, near + SPAN, 0, 1)
    sky.dust:SetTexCoord(near, near + SPAN, 0, 1)
    local at = (1 - turn) * LAP                            -- the colours run to the right
    for _, t in ipairs({ lit.rainbow, top.edge }) do t:SetTexCoord(at, at + LAP, 0, 1) end
    icon.edge:SetTexCoord(at, at + LAP / 2, 0, 1)
end

local streak = { wait = .3 }
local function shoot(seconds, w, h)
    if streak.wait then
        streak.wait = streak.wait - seconds
        if streak.wait <= 0 then
            streak.wait, streak.x, streak.y, streak.speed = nil, 0, h * (.38 - .5 * math.random()), w * (1.1 + .7 * math.random())
        end
    else
        streak.x = streak.x + streak.speed * seconds
        if streak.x > w * 1.3 then streak.wait = .4 + 1.2 * math.random() end
    end
    sky.streak:SetShown(not streak.wait)
    if streak.wait then return end
    sky.streak:SetPoint("RIGHT", frame, "LEFT", streak.x, streak.y - h * .25 * streak.x / w)
end

-- Stardust that comes off the star and stays behind it, a little outside of the bar too.
local function trail(seconds, h, back)
    local fill = status:GetStatusBarTexture()
    for _, s in ipairs(top.sparks) do
        s.age = s.age + seconds
        if s.age >= s.life then
            s.age, s.life = 0, .45 + .6 * math.random()
            s.y, s.dy, s.size = h * (math.random() - .5) * .5, h * (math.random() - .5) * 1.1, h * (.3 + .4 * math.random())
            s.speed = h * (.8 + 1.6 * math.random())
        end
        local t = s.age / s.life
        s.t:SetSize(s.size, s.size)
        s.t:SetPoint("CENTER", fill, "RIGHT", back * (s.speed or 0) * s.age, s.y + s.dy * t)
        s.t:SetAlpha(state == "cast" and (1 - t) * .9 or 0)
    end
end

local function clock() return GetTime and GetTime() or 0 end

local function count()
    local length = cast.length
    if length and length.GetRemainingDuration then
        local ok, seconds = pcall(length.GetRemainingDuration, length)
        if ok then pcall(words.time.SetFormattedText, words.time, "%.1f", seconds) end
    elseif cast.to then
        words.time:SetFormattedText("%.1f", math.max(0, cast.to - clock()))
    end
    if not cast.timed and cast.to then status:SetValue(cast.channel and cast.to - clock() or clock() - cast.from) end
end

local function show(on)
    for _, t in ipairs({ top.head, lit.tail, rest.tail }) do t:SetShown(on) end
    if on then
        lit.tail:SetShown(not cast.channel)
        rest.tail:SetShown(cast.channel)
    end
end

local begin
local function step(_, seconds)
    local h, w = ns.Option("castHeight"), ns.Option("castWidth")
    if state == "cast" then count() else
        left = left - seconds
        if left <= 0 then
            state, cast = nil, nil
            frame:Hide()
            frame:SetScript("OnUpdate", nil)
            if testing then begin(Cast.Example()) end
            return
        end
        local t = left / LEAVE[state]                      -- 1 to 0
        frame:SetAlpha(math.min(1, t * 1.6))
        top.flash:SetAlpha(state == "done" and t * t * .85 or state == "broken" and .35 + .3 * t or 0)
        if state == "done" then
            top.head:SetSize(h * (2.1 + 3 * (1 - t)), h * (2.1 + 3 * (1 - t)))
            top.head:SetAlpha(t)
        end
    end
    if testing and state == "cast" and cast.example and clock() >= cast.to then Cast.End("done") end
    if not W.Motion() then return end
    local speed = seconds * ns.Option("speed")
    drift, turn = (drift + speed * .035) % 1, (turn + speed * .22) % 1
    scroll()
    if ns.Option("castStars") then
        shoot(speed, w, h)
        trail(speed, h, cast and cast.channel and 1 or -1)
    end
end

-- A cast begins and ends -------------------------------------------------------------------------------------

function begin(what)
    if not what then return end
    cast, state = what, "cast"
    frame:SetAlpha(1)
    top.flash:SetAlpha(0)
    top.head:SetAlpha(1)
    local h = ns.Option("castHeight")
    top.head:SetSize(h * 2.1, h * 2.1)
    pcall(words.name.SetText, words.name, what.name)       -- the game may let us show a name but not read it
    pcall(icon.t.SetTexture, icon.t, what.icon)
    words.time:SetText("")
    cast.timed = false
    if what.length and status.SetTimerDuration then
        local way = Enum and Enum.StatusBarTimerDirection
        cast.timed = pcall(status.SetTimerDuration, status, what.length, nil, way and (what.channel and way.RemainingTime or way.ElapsedTime) or nil)
    end
    if not cast.timed then
        if not (what.from and what.to and what.to > what.from) then return Cast.End("gone") end
        status:SetMinMaxValues(0, what.to - what.from)
    end
    show(true)
    local stars = ns.Option("castStars") and W.Motion()
    if not stars then
        sky.streak:Hide()
        for _, s in ipairs(top.sparks) do s.t:SetAlpha(0) end
    end
    scroll()
    count()
    frame:Show()
    frame:SetScript("OnUpdate", function(f, seconds)
        local ok, err = pcall(step, f, seconds)
        if not ok then Cast.Fail(err) end
    end)
end

function Cast.End(how)
    if not cast then return end
    if how ~= "gone" then                                  -- the whole bar flashes, white or red
        status:SetMinMaxValues(0, 1)
        status:SetValue(1)
        W.VertexColor(top.flash, how == "broken" and RED or WHITE)
    end
    for _, s in ipairs(top.sparks) do s.t:SetAlpha(0) end
    if how ~= "done" then show(false) end
    if how == "broken" then words.name:SetText(_G.INTERRUPTED or "Interrupted") end
    words.time:SetText("")
    state, left = how, LEAVE[how]
end

-- Something in here went wrong: the game's own bar comes back.
function Cast.Fail(err)
    broken, testing, state, cast = true, nil, nil, nil
    if frame then
        frame:SetScript("OnUpdate", nil)
        frame:Hide()
    end
    ns.ReportOnce("cast bar|" .. tostring(err), "Forever Compendium: error in the cast bar, so the game's own is back: " .. tostring(err))
end

local function active() return ns.Option("castBar") and not broken end
Cast.Active = active

-- Is the end that is told of that of the cast on the bar? nil: the game does not say.
local function same(id)
    id = ns.Game.Plain(id)
    if id == nil or not cast or cast.id == nil then return nil end
    return id == cast.id
end

local START = { UNIT_SPELLCAST_START = true, UNIT_SPELLCAST_CHANNEL_START = true, UNIT_SPELLCAST_DELAYED = true, UNIT_SPELLCAST_CHANNEL_UPDATE = true }
local STOP = { UNIT_SPELLCAST_STOP = true, UNIT_SPELLCAST_CHANNEL_STOP = true }

local function heard(event, id)
    if START[event] then
        local now = ns.Game.Casting()
        if now then now.id = ns.Game.Plain(id) end
        return begin(now)
    end
    if not cast or cast.example then return end
    local mine = same(id)
    if mine == false then return end                       -- another spell, pressed during this one
    if STOP[event] then
        if state == "cast" then Cast.End("gone") end       -- how it ended is told just before or after
    elseif event == "UNIT_SPELLCAST_SUCCEEDED" then
        if not cast.channel and (state == "gone" or state == "cast" and mine) then Cast.End("done") end
    elseif state == "cast" or state == "gone" then
        if event == "UNIT_SPELLCAST_INTERRUPTED" or mine then Cast.End("broken") end
    end
end

local ears = CreateFrame("Frame")
ears:SetScript("OnEvent", function(_, event, _, id)
    if not active() or not frame then return end
    local ok, err = pcall(heard, event, id)
    if not ok then Cast.Fail(err) end
end)
for _, event in ipairs({ "UNIT_SPELLCAST_START", "UNIT_SPELLCAST_CHANNEL_START", "UNIT_SPELLCAST_DELAYED", "UNIT_SPELLCAST_CHANNEL_UPDATE",
    "UNIT_SPELLCAST_STOP", "UNIT_SPELLCAST_CHANNEL_STOP", "UNIT_SPELLCAST_SUCCEEDED", "UNIT_SPELLCAST_INTERRUPTED", "UNIT_SPELLCAST_FAILED" }) do
    pcall(ears.RegisterUnitEvent, ears, event, "player")
end

-- The game's own bar -----------------------------------------------------------------------------------------

-- It goes as soon as it shows, while ours is there; in the game's Edit Mode it stays, to be moved.
local hooked
local function quiet()
    local theirs = _G.PlayerCastingBarFrame or _G.CastingBarFrame
    if type(theirs) ~= "table" or not theirs.HookScript then return end
    local function away(f)
        if not active() or f.isInEditMode then return end
        if f:IsProtected() and ns.Game.InCombat() then f:SetAlpha(0) else f:Hide() end
    end
    if not hooked then
        hooked = true
        theirs:HookScript("OnShow", function(f) ns.Guarded("cast bar", away, f) end)
    end
    if theirs:IsShown() then away(theirs) end
end

-- Trying it out ----------------------------------------------------------------------------------------------

function Cast.Example()
    local now = clock()
    return { name = "Drag me; right-click when done", icon = "Interface\\Icons\\Spell_Arcane_StarFire", from = now, to = now + 3, example = true }
end

-- On and on with an example, to be dragged where it should be; on: nil turns it round.
function Cast.Test(on)
    if on == nil then on = not testing end
    if on and not active() then return ns.Print("The cast bar is off: Settings, Cast bar.") end
    testing = on or nil
    if not frame then Cast.Refresh() end
    if not frame then return end
    frame:EnableMouse(on)
    frame:SetFrameStrata(on and "DIALOG" or "MEDIUM")      -- over the Settings window meanwhile
    if on and not cast then begin(Cast.Example()) elseif not on and cast and cast.example then Cast.End("gone") end
end
function Cast.Testing() return testing or false end

function Cast.State() return state end

-- A setting changed.
function Cast.Refresh()
    if not active() then
        testing = nil
        if frame then
            state, cast = nil, nil
            frame:SetScript("OnUpdate", nil)
            frame:EnableMouse(false)
            frame:Hide()
        end
        return
    end
    if not frame then
        build()
        frame:EnableMouse(false)
    end
    dress()
    quiet()
    local now = not cast and ns.Game.Casting()
    if now then begin(now) end
end

ns.On("PLAYER_LOGIN", function()
    local ok, err = pcall(Cast.Refresh)
    if not ok then Cast.Fail(err) end
end)
