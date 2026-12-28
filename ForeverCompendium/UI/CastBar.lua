local ADDON, ns = ...

-- The player's own cast bar: a comet flies through a violet nebula, and shooting stars chase it and
-- burst into it (owner's request, 2026-12-28). In a fight the game may keep the times of a cast to itself, so the game moves the fill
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
local HEAD = .84                        -- where the comet's head is in its picture, and
local SMALL_HEAD = .86                  -- a meteor's
local FRAMES, PER_SECOND = 8, 18        -- pictures of each, two beside each other, and how fast they change
local EDGE = 2                          -- pixels of the rectangle's edge
local WHITE, GROUND, RED = { 1, 1, 1 }, { .04, .02, .1, .9 }, { 1, .16, .3 }
local LEAVE = { done = .6, broken = .9, gone = .25 }       -- seconds to fade away
local SPARKS, METEORS, FLYERS = 16, 6, 3   -- dust off the comet, stars that chase it, stars far ahead of it
-- the colours of the small ones, pale enough to stay light
local TINTS = { { 1, .72, .9 }, { 1, .88, .6 }, { .7, .9, 1 }, { .82, .7, 1 }, { .75, 1, .85 }, { 1, .78, .7 } }
local PLACE = { 0, -170 }               -- from the middle of the screen

local frame, status, lit, wake, rest, sky, top, words, icon
local cast                              -- what is being cast: what Game.Casting said, and its id
local state, left                       -- "cast", or one of LEAVE and the seconds until it is gone
local testing, broken
local drift, turn, age, beat = 0, 0, 0, 0     -- how far nebula and rainbow have come; seconds; the comet swells when it is hit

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
        parent.cut:SetAllPoints(frame)
        frame.cuts[#frame.cuts + 1] = parent.cut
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
    frame.cuts = {}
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
    frame.ground = over(frame, ns.Theme.texture.flat, "BLEND", 1, -2)
    W.VertexColor(frame.ground, GROUND)
    frame.far = over(frame, ART .. "nebula.tga", "BLEND", .32, -1)

    -- the game's own fill, unseen: only its end is wanted
    status = CreateFrame("StatusBar", nil, frame)
    status:SetAllPoints(frame)
    status:SetStatusBarTexture(ns.Theme.texture.flat)
    status:SetStatusBarColor(1, 1, 1, 0)
    local fill = status:GetStatusBarTexture()

    -- a window on what is filled, and one on what is not; the pictures behind them stay where they are
    lit = layer(frame, 2, true)
    lit:SetPoint("TOPLEFT", frame, "TOPLEFT", 0, 0)
    lit:SetPoint("BOTTOMRIGHT", fill, "BOTTOMRIGHT", 0, 0)
    local inside = layer(lit, 3)
    lit.nebula = over(inside, ART .. "nebula.tga", "BLEND", .62, 0)
    lit.cloud = over(inside, ART .. "nebula.tga", "ADD", .2, 1)     -- runs the other way through the first: it churns
    lit.rainbow = over(inside, RAINBOW, "ADD", .16, 2)
    lit.dust = over(inside, ART .. "dust.tga", "ADD", .6, 3)

    sky = layer(frame, 4, true)
    sky:SetAllPoints(frame)
    local air = layer(sky, 5)
    sky.dust = over(air, ART .. "dust.tga", "ADD", .45, 0)
    sky.flyers = {}
    for i = 1, FLYERS do
        local t = air:CreateTexture(nil, "ARTWORK", nil, 1)
        t:SetTexture(ART .. "meteor.tga")
        t:SetBlendMode("ADD")
        W.VertexColor(t, TINTS[i])
        sky.flyers[i] = { t = t, wait = .15 + .3 * i }
    end

    top = layer(frame, 6)
    top:SetAllPoints(frame)
    top.edgeCut = top:CreateMaskTexture()
    top.edgeCut:SetTexture(ART .. "edge.tga", CLAMP, CLAMP)
    top.edgeCut:SetAllPoints(frame)
    top.edge = top:CreateTexture(nil, "ARTWORK")
    top.edge:SetTexture(RAINBOW)
    top.edge:SetAllPoints(frame)
    top.edge:AddMaskTexture(top.edgeCut)
    top.sides = {}                                       -- the rectangle's edge: above, below, left, right
    for i, at in ipairs({ { "TOPLEFT", "TOPRIGHT" }, { "BOTTOMLEFT", "BOTTOMRIGHT" }, { "TOPLEFT", "BOTTOMLEFT" }, { "TOPRIGHT", "BOTTOMRIGHT" } }) do
        local t = top:CreateTexture(nil, "ARTWORK")
        t:SetTexture(RAINBOW)
        for _, point in ipairs(at) do t:SetPoint(point, frame, point, 0, 0) end
        if i < 3 then t:SetHeight(EDGE) else t:SetWidth(EDGE) end
        top.sides[i] = t
    end
    top.flash = over(top, ns.Theme.texture.flat, "ADD", 0, 2)

    -- What flies: over the bar's edge above and below, but never past its ends. For a cast it is behind
    -- the end of the fill, for a channel, which runs back, before it.
    wake, rest = layer(frame, 7, true), layer(frame, 7, true)
    wake.air, rest.air = layer(wake, 7), layer(rest, 7)
    top.comet = wake.air:CreateTexture(nil, "ARTWORK", nil, 2)
    top.comet:SetTexture(ART .. "comet.tga")
    top.head = wake.air:CreateTexture(nil, "OVERLAY", nil, 2)
    top.head:SetTexture(ART .. "head.tga")
    top.head:SetBlendMode("ADD")
    top.meteors, top.sparks = {}, {}
    for i = 1, METEORS do
        local t = wake.air:CreateTexture(nil, "ARTWORK", nil, 1)
        t:SetTexture(ART .. "meteor.tga")
        W.VertexColor(t, TINTS[i])
        top.meteors[i] = { t = t }
    end
    for i = 1, SPARKS do
        local t = wake.air:CreateTexture(nil, "OVERLAY", nil, 1)
        t:SetTexture(ART .. "head.tga")
        t:SetBlendMode("ADD")
        top.sparks[i] = { t = t }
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
    local box, fill = ns.Option("castShape") == "box", status:GetStatusBarTexture()
    for _, cut in ipairs(frame.cuts) do cut:SetTexture(box and ns.Theme.texture.flat or ART .. "shape.tga", CLAMP, CLAMP) end
    top.edge:SetShown(not box)
    for _, t in ipairs(top.sides) do t:SetShown(box) end
    wake:ClearAllPoints()
    wake:SetPoint("TOPLEFT", frame, "TOPLEFT", 0, h)
    wake:SetPoint("BOTTOMRIGHT", fill, "BOTTOMRIGHT", h * 2, -h)
    rest:ClearAllPoints()
    rest:SetPoint("TOPLEFT", fill, "TOPRIGHT", -h * 2, h)
    rest:SetPoint("BOTTOMRIGHT", frame, "BOTTOMRIGHT", 0, -h)
    top.comet:SetSize(h * 6.4, h * 1.6)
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

-- Which of the eight pictures of a comet or a meteor, a little ahead of its fellows; back: it flies left.
local function burn(t, ahead, back)
    local k = math.floor(age * PER_SECOND + ahead) % FRAMES
    local x, y = k % 2 / 2, math.floor(k / 2) / (FRAMES / 2)
    if back then t:SetTexCoord(x + .5, x, y, y + 2 / FRAMES) else t:SetTexCoord(x, x + .5, y, y + 2 / FRAMES) end
end

local function scroll()
    local function run(t, at) t:SetTexCoord(at % 1, at % 1 + SPAN, 0, 1) end
    local way = cast and cast.channel and -1 or 1          -- space rushes past the comet, the other way
    run(frame.far, way * drift)
    run(lit.nebula, way * drift * 2)
    lit.cloud:SetTexCoord((.4 - way * drift) % 1, (.4 - way * drift) % 1 + SPAN, 1, 0)
    run(lit.dust, way * drift * 6)
    run(sky.dust, way * drift * 4)
    local at = (1 - turn) * LAP                            -- the colours run to the right
    for _, t in ipairs({ lit.rainbow, top.edge, top.sides[1], top.sides[2] }) do t:SetTexCoord(at, at + LAP, 0, 1) end
    top.sides[3]:SetTexCoord(at, at + .004, 0, 1)
    top.sides[4]:SetTexCoord(at + LAP - .004, at + LAP, 0, 1)
    icon.edge:SetTexCoord(at, at + LAP / 2, 0, 1)
end

-- The comet hangs on the end of the fill. It swings, burns, and swells when a star has reached it.
local function comet(h, back)
    local fill, y = status:GetStatusBarTexture(), h * .13 * math.sin(age * 5.3)
    local size = 1 + .28 * beat
    top.comet:SetSize(h * 6.4 * size, h * 1.6 * size)
    local off = h * 6.4 * size * (HEAD - .5)
    top.comet:SetPoint("CENTER", fill, "RIGHT", back and off or -off, y)
    burn(top.comet, 0, back)
    local glint = h * (1.1 + .25 * math.sin(age * 11) + 1.3 * beat)
    top.head:SetSize(glint, glint)
    top.head:SetPoint("CENTER", fill, "RIGHT", 0, y)
end

-- The stars that chase it: each comes from behind, faster than the comet, and bursts into it.
local function chase(seconds, h, back)
    local fill = status:GetStatusBarTexture()
    for i, m in ipairs(top.meteors) do
        m.wait = m.wait - seconds
        if m.wait <= 0 then
            if not m.far then
                m.far = h * (5 + 3 * math.random())
                m.all, m.speed = m.far, h * (7 + 7 * math.random())
                m.y, m.size = h * (math.random() - .5) * 1.3, .85 + .6 * math.random()
                m.t:SetSize(h * 3 * m.size, h * .75 * m.size)
            end
            m.far = m.far - m.speed * seconds
            if m.far <= 0 then
                m.far, m.wait, beat = nil, .1 + .5 * math.random(), 1
            else
                local at = m.far + h * 3 * m.size * (SMALL_HEAD - .5)
                m.t:SetPoint("CENTER", fill, "RIGHT", back and at or -at, m.y * m.far / m.all)
                m.t:SetAlpha(math.min(1, (m.all - m.far) / h * 1.2))
                burn(m.t, i * 3, back)
            end
        end
        m.t:SetShown(m.far ~= nil)
    end
end

-- Those far ahead cross the whole bar.
local function fly(seconds, w, h)
    for i, f in ipairs(sky.flyers) do
        f.wait = f.wait - seconds
        if f.wait <= 0 then
            if not f.x then
                f.x, f.y, f.speed, f.size = 0, h * (math.random() - .5) * .8, w * (.9 + .8 * math.random()), .45 + .35 * math.random()
                f.t:SetSize(h * 3 * f.size, h * .75 * f.size)
            end
            f.x = f.x + f.speed * seconds
            if f.x > w + h * 3 then f.x, f.wait = nil, .2 + .9 * math.random() else
                f.t:SetPoint("RIGHT", frame, "LEFT", f.x, f.y - h * .2 * f.x / w)
                burn(f.t, i * 2)
            end
        end
        f.t:SetShown(f.x ~= nil)
    end
end

-- Stardust: it comes off the comet and stays behind; when the cast is done all of it bursts outward.
local function dust(seconds, h, back)
    local fill = status:GetStatusBarTexture()
    for _, s in ipairs(top.sparks) do
        s.age = s.age + seconds
        if s.age >= s.life and state == "cast" then
            s.age, s.life = 0, .35 + .5 * math.random()
            s.x, s.y = 0, h * (math.random() - .5) * .5
            s.dx, s.dy, s.size = h * (1 + 3 * math.random()) * (back and 1 or -1), h * (math.random() - .5) * 1.8, h * (.25 + .45 * math.random())
        end
        local t = math.min(1, s.age / s.life)
        s.t:SetShown(t < 1)
        if t < 1 then
            s.t:SetSize(s.size * (1 - .5 * t), s.size * (1 - .5 * t))
            s.t:SetPoint("CENTER", fill, "RIGHT", s.x + s.dx * s.age, s.y + s.dy * s.age)
            s.t:SetAlpha(1 - t)
        end
    end
end

local function burst(h)
    for i, s in ipairs(top.sparks) do
        local way = math.pi * 2 * i / SPARKS
        local fast = h * (2 + 2.5 * math.random())
        s.age, s.life, s.x, s.y, s.size = 0, .35 + .25 * math.random(), 0, 0, h * (.4 + .4 * math.random())
        s.dx, s.dy = fast * math.cos(way), fast * math.sin(way) * .6
    end
end

-- All that flies to its start, on the side where this cast wants it.
local function ready(channel)
    local air = channel and rest.air or wake.air
    top.comet:SetParent(air)
    top.head:SetParent(air)
    for i, m in ipairs(top.meteors) do
        m.t:SetParent(air)
        m.t:Hide()
        m.far, m.wait = nil, (i - 1) * .16                 -- the first is there at once: many casts are short
    end
    for i, s in ipairs(top.sparks) do
        s.t:SetParent(air)
        s.t:Hide()
        s.age, s.life = 0, i / SPARKS * .4
        s.dx, s.dy, s.x, s.y, s.size = 0, 0, 0, 0, .01
    end
    beat = 0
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
    top.comet:SetShown(on)
    top.head:SetShown(on)
end

local function calm()                                      -- none of the small ones
    for _, list in ipairs({ top.meteors, top.sparks, sky.flyers }) do
        for _, one in ipairs(list) do one.t:Hide() end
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
        top.comet:SetAlpha(t)
        top.head:SetAlpha(t)
    end
    if testing and state == "cast" and cast.example and clock() >= cast.to then Cast.End("done") end
    if not W.Motion() then return end
    local speed = seconds * ns.Option("speed")
    drift, turn, age = (drift + speed * .045) % 1, (turn + speed * .3) % 1, age + speed
    beat = math.max(0, beat - speed * 5)
    scroll()
    local back = cast and cast.channel or false
    comet(h, back)
    if ns.Option("castStars") then
        if state == "cast" then
            chase(speed, h, back)
            fly(speed, w, h)
        end
        if state ~= "broken" then dust(speed, h, back) end
    end
end

-- A cast begins and ends -------------------------------------------------------------------------------------

function begin(what)
    if not what then return end
    local again = state == "cast" and cast and cast.channel == what.channel and cast.id ~= nil and cast.id == what.id    -- pushed back
    cast, state = what, "cast"
    frame:SetAlpha(1)
    top.flash:SetAlpha(0)
    top.head:SetAlpha(1)
    top.comet:SetAlpha(1)
    if not again then ready(what.channel) end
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
    if not (ns.Option("castStars") and W.Motion()) then calm() end
    scroll()
    comet(ns.Option("castHeight"), what.channel)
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
    calm()
    if how == "done" then
        beat = 1
        burst(ns.Option("castHeight"))
    else show(false) end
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
