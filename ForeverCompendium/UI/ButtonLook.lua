local ADDON, ns = ...

-- The game's red buttons with gold words, in our look (owner's wish, 2026-12-28: "can we change the red and
-- gold buttons of wow's design into our design concept"): a dark violet ground, the thin moving edge and light
-- words. They stay the game's own and do what they did; theirs is made unseen, never emptied, so all of it can
-- be taken off again. The names and parts are those of Blizzard's templates for this game
-- (UIPanelButtonTemplate, ThreeSliceButtonTemplate, UIPanelCloseButton), which most addons use too.
local UI, W = ns.UI, ns.Widgets
local Look = {}
UI.ButtonLook = Look

local PIECES = { "Left", "Middle", "Center", "Right" }
local FILES = { "Up", "Down", "Disabled", "Disabled-Down" }
local STATES = { "GetNormalTexture", "GetPushedTexture", "GetDisabledTexture", "GetHighlightTexture" }
local SMALL = { exit = "cross", minicondense = "minus", condense = "minus", expand = "square" }
local OFF = .3                          -- how much of the edge is left on a button that cannot be pressed
local SLICE, EVERY = 300, 2             -- frames looked at in one go; seconds between two looks for new ones

local dressed, seen = {}, {}            -- button -> what is ours on it; those that are in view now
local phase, flat = 0, function() return nil end
local later                             -- a button could not be touched in a fight

local function on() return UI.FrameLook.On("btn") end

-- What it is ----------------------------------------------------------------------------------------------

local red
local function isRed(t)
    if type(t) ~= "table" or not t.GetTexture then return false end
    local atlas = t.GetAtlas and t:GetAtlas()
    if atlas then return type(atlas) == "string" and atlas:lower():find("redbutton", 1, true) ~= nil end
    if not red then
        red = {}
        local probe = UIParent:CreateTexture()          -- the client answers with the number of a file, not its name
        probe:Hide()
        for _, name in ipairs(FILES) do
            probe:SetTexture("Interface\\Buttons\\UI-Panel-Button-" .. name)
            local id = probe:GetTexture()
            if id then red[id] = true end
        end
        probe:SetTexture(nil)
    end
    local id = t:GetTexture()
    return id ~= nil and red[id] == true
end

-- "wide" (a button with words), one of SMALL's signs, or nil for every other frame.
local function kindOf(b)
    if type(b) ~= "table" or b.IsForbidden and b:IsForbidden() or not b.IsObjectType or not b:IsObjectType("Button") then return nil end
    local name = rawget(b, "atlasName")
    if rawget(b, "Left") and rawget(b, "Right") and (rawget(b, "Middle") or rawget(b, "Center")) then
        if type(name) == "string" and name:find("RedButton", 1, true) or isRed(rawget(b, "Left")) then return "wide" end
        return nil
    end
    local normal = b:GetNormalTexture()
    local atlas = normal and normal.GetAtlas and normal:GetAtlas()
    return type(atlas) == "string" and SMALL[atlas:lower():match("^redbutton%-(%a+)")] or nil
end

-- What is ours on it ----------------------------------------------------------------------------------------

local fonts, made = {}, 0
-- The game's font of the words, in our colour.
local function light(font)
    local own = fonts[font]
    if not own then
        made = made + 1
        own = CreateFont("ForeverCompendiumButtonFont" .. made)
        own:CopyFontObject(font)
        fonts[font] = own
        fonts[own] = own
    end
    W.TextColor(own, "text")
    return own
end

-- Light words on a button or a tab, or its own again; own.font keeps theirs.
local function swap(b, own, want)
    if not b.GetNormalFontObject then return end
    local now = b:GetNormalFontObject()
    if want then
        if now and fonts[now] ~= now then own.font = now end
        if own.font then b:SetNormalFontObject(light(own.font)) end
    elseif own.font and now and fonts[now] == now then
        b:SetNormalFontObject(own.font)
    end
end
Look.Words = swap

local function words(b, own)
    if own.kind == "wide" then swap(b, own, on() and ns.Option("btnWords")) end
end

local function sign(b, own)
    local parts = {}
    local function line(x1, y1, x2, y2)
        local l = b:CreateLine(nil, "OVERLAY")
        l:SetTexture(ns.Theme.texture.flat)
        l:SetThickness(1.8)
        l:SetStartPoint("CENTER", b, x1, y1)
        l:SetEndPoint("CENTER", b, x2, y2)
        parts[#parts + 1] = l
    end
    if own.kind == "cross" then
        line(-4, -4, 4, 4)
        line(-4, 4, 4, -4)
    elseif own.kind == "minus" then line(-4, -3, 4, -3)
    else
        line(-4, 4, 4, 4)
        line(-4, -4, 4, -4)
        line(-4, -4, -4, 4)
        line(4, -4, 4, 4)
    end
    return parts
end

local function paint(b, own, moving)
    if not own.on then return end
    local able = b:IsEnabled()
    local hot = able and own.over
    local one = flat(ns.Option("btnColour"))
    if not moving then
        own.plate.tone = own.down and able and "bg" or hot and "btnHover" or "btn"
        for _, l in ipairs(own.sign or {}) do W.VertexColor(l, able and (hot and "white" or "text") or "textDim") end
    end
    own.plate:Paint(phase + own.at, one, ns.Option("btnGround"), hot and 1 or ns.Option("btnEdge") * (able and 1 or OFF), moving)
end

local function wants(own) return on() and (own.kind == "wide" or ns.Option("btnCross")) end

-- Ours on or off, as the settings have it.
local function wear(b, own)
    local want = wants(own)
    if want ~= own.on then
        own.on = want
        own.plate:Show(want)
        for _, l in ipairs(own.sign or {}) do l:SetShown(want) end
    end
    -- the game swaps the pictures of a button; what is unseen stays so, but some of them come late
    for _, t in ipairs(own.theirs) do UI.FrameLook.Hush(t, "btn", want) end
    words(b, own)
    paint(b, own)
end

local function theirs(b, kind)
    local list = {}
    if kind == "wide" then
        for _, key in ipairs(PIECES) do list[#list + 1] = rawget(b, key) end
        list[#list + 1] = b:GetHighlightTexture()
    else
        for _, method in ipairs(STATES) do list[#list + 1] = b[method](b) end
    end
    return list
end

function Look.Dress(b)
    local own = dressed[b]
    if not own then
        if not on() then return end
        local kind = kindOf(b)
        if not kind then return end
        if InCombatLockdown and InCombatLockdown() and b:IsProtected() then
            later = true
            return
        end
        local dx = kind == "wide" and 1 or 4
        own = { kind = kind, plate = UI.Plate.New(b, b, dx, dx), at = 0 }
        for _, t in ipairs({ own.plate.ground, unpack(own.plate.lines) }) do t.ignoreInLayout = true end      -- some rows measure themselves
        if kind ~= "wide" then own.sign = sign(b, own) end
        for _, l in ipairs(own.sign or {}) do l.ignoreInLayout = true end
        dressed[b] = own
        local function when(script, fn)
            b:HookScript(script, function() ns.Guarded("buttons", fn) end)
        end
        when("OnEnter", function() own.over = true; paint(b, own) end)
        when("OnLeave", function() own.over = nil; paint(b, own) end)
        when("OnMouseDown", function() own.down = true; paint(b, own) end)
        when("OnMouseUp", function() own.down = nil; paint(b, own) end)
        when("OnEnable", function() paint(b, own) end)
        when("OnDisable", function() paint(b, own) end)
        when("OnHide", function() own.over, own.down, seen[b] = nil, nil, nil end)
        when("OnShow", function()
            seen[b] = own
            own.theirs = theirs(b, own.kind)
            wear(b, own)
            UI.Hud.Wake()
        end)
    end
    own.theirs = theirs(b, own.kind)
    -- each begins at another place of the rainbow, by where it stands
    own.at = ((b:GetLeft() or 0) + (b:GetTop() or 0)) / 900 % 1
    if b:IsVisible() then seen[b] = own end
    wear(b, own)
end

-- Finding them -------------------------------------------------------------------------------------------------

local function branch(frame, deep)
    if type(frame) ~= "table" or frame.IsForbidden and frame:IsForbidden() or not frame.GetChildren then return end
    Look.Dress(frame)
    if deep > 0 then
        for _, child in ipairs({ frame:GetChildren() }) do branch(child, deep - 1) end
    end
end
-- A window that opens now, at once and when it has filled itself.
local function opened(frame)
    if not on() then return end
    ns.Guarded("buttons", branch, frame, 12)
    C_Timer.After(.1, function() ns.Guarded("buttons", branch, frame, 12) end)
end

-- Through all frames there are, a few at a time. The last one is remembered: later only those made since are
-- looked at. `turn`: a newer walk ends an older one.
local last, turn = nil, 0
local function walk(from, mine)
    if mine ~= turn or not on() or type(EnumerateFrames) ~= "function" then return end
    local f = from
    for _ = 1, SLICE do
        local following = EnumerateFrames(f)
        if not following then
            last = f
            C_Timer.After(EVERY, function() walk(last, mine) end)
            return
        end
        f = following
        ns.Guarded("buttons", Look.Dress, f)
    end
    C_Timer.After(0, function() walk(f, mine) end)
end
local function search()
    turn = turn + 1
    walk(nil, turn)
end

local queued
local function soon(seconds)
    if queued or not on() then return end
    queued = true
    C_Timer.After(seconds, function()
        queued = false
        search()
    end)
end

local hooked
local function hooks()
    if hooked then return end
    hooked = true
    if type(ThreeSliceButtonMixin) == "table" and ThreeSliceButtonMixin.UpdateButton then     -- buttons made from now on
        hooksecurefunc(ThreeSliceButtonMixin, "UpdateButton", function(b) if not dressed[b] then ns.Guarded("buttons", Look.Dress, b) end end)
    end
    if type(UIPanelButtonMixin) == "table" and UIPanelButtonMixin.OnEnter then
        hooksecurefunc(UIPanelButtonMixin, "OnEnter", function(b) if not dressed[b] then ns.Guarded("buttons", Look.Dress, b) end end)
    end
    if type(ShowUIPanel) == "function" then hooksecurefunc("ShowUIPanel", opened) end
    if type(StaticPopup_Show) == "function" then
        hooksecurefunc("StaticPopup_Show", function() for i = 1, 4 do opened(_G["StaticPopup" .. i]) end end)
    end
    if type(GameMenuFrame) == "table" and GameMenuFrame.HookScript then GameMenuFrame:HookScript("OnShow", opened) end
    ns.On("ADDON_LOADED", function() soon(1) end)
    ns.On("PLAYER_REGEN_ENABLED", function()
        if later then
            later = nil
            soon(.5)
        end
    end)
end

function Look.Refresh()
    if on() then
        hooks()
        if turn == 0 or not Look.searching then search() end
    end
    Look.searching = on()
    for b, own in pairs(dressed) do wear(b, own) end
end

function Look.Paint(now, colour, moving)
    phase, flat = now, colour
    if not on() then return end
    for b, own in pairs(moving and seen or dressed) do paint(b, own, moving) end
end

function Look.Moves() return next(seen) ~= nil and ns.Option("btnColour") == "rainbow" end
function Look.Count()
    local n = 0
    for _, own in pairs(dressed) do if own.on then n = n + 1 end end
    return n
end
