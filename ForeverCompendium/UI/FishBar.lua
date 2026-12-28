local ADDON, ns = ...

-- The fishing bar: one button that does what comes next (the pole, a lure, the cast), what was caught,
-- and the gear back in its place. The button is one of the game's secure ones, so it is only set up and
-- shown outside a fight; when one begins the bar goes.
local UI, W, Fishing = ns.UI, ns.Widgets, ns.Fishing
local Bar = {}
UI.FishBar = Bar

local GEAR = { 16, 17 }     -- main hand and off hand: what the pole takes the place of
local WIDTH = 340


_G["BINDING_NAME_CLICK ForeverCompendiumFishButton:LeftButton"] = "Fish: pole, lure or cast"

local frame, button
local asked, closed         -- /fc fish; the x

local function kept() return ns.State.Mine("fishGear") end

-- What the button does now, as the game's own macro lines.
local function macro(what, item)
    if what == "pole" then return "/equip item:" .. item end
    if what == "lure" then return "/use item:" .. item .. "\n/use 16" end
    return "/cast " .. (ns.Game.SpellName(Fishing.SPELL) or "Fishing")
end
local LABEL = { pole = "Take your pole", lure = "Put on a lure", cast = "Cast" }

local function build()
    local S = ns.Theme.space
    frame = CreateFrame("Frame", "ForeverCompendiumFishBar", UIParent)
    frame.shape = W.Rounded(frame, "window", "bg")
    W.Rim(frame, 11)
    W.Shadow(frame)
    frame:SetSize(WIDTH, 96)
    frame:SetFrameStrata("MEDIUM")
    frame:SetClampedToScreen(true)
    frame:SetMovable(true)
    frame:SetDontSavePosition(true)
    frame:EnableMouse(true)
    frame:RegisterForDrag("LeftButton")
    frame:SetScript("OnDragStart", function(f) if not ns.Option("locked") and not ns.Game.InCombat() then f:StartMoving() end end)
    frame:SetScript("OnDragStop", function(f)
        f:StopMovingOrSizing()
        local scale = f:GetScale()
        ns.DB().fishPos = { x = f:GetLeft() * scale, y = f:GetTop() * scale }
    end)
    frame.icon = W.GlowIcon(frame, 24)
    frame.icon:SetPainted("fishing")
    frame.icon:SetPoint("TOPLEFT", frame, "TOPLEFT", S.s, -S.s)
    frame.close = W.Chip(frame, "x", function()
        closed, asked = true, nil
        Bar.Refresh()
    end)
    frame.close:SetPoint("TOPRIGHT", frame, "TOPRIGHT", -S.s, -S.s)
    frame.title = W.Text(frame, "")
    W.Font(frame.title, "strong", "body")
    frame.note = W.Text(frame, "", true)
    W.Font(frame.note, "body", "small")
    for fs, y in pairs({ [frame.title] = -7, [frame.note] = -24 }) do
        fs:SetWordWrap(false)
        fs:SetPoint("TOPLEFT", frame, "TOPLEFT", S.s + 32, y)
        fs:SetPoint("TOPRIGHT", frame, "TOPRIGHT", -S.s - 30, y)
    end
    button = CreateFrame("Button", "ForeverCompendiumFishButton", frame, "SecureActionButtonTemplate")
    button:SetSize(150, 34)
    button:SetPoint("BOTTOMLEFT", frame, "BOTTOMLEFT", S.s, S.s)
    button:RegisterForClicks("AnyUp")
    button:SetAttribute("type", "macro")
    button:SetAttribute("useOnKeyDown", false)
    button.shape = W.Rounded(button, "card", "selected", "accent")
    W.Rim(button, 8)
    button.label = W.Text(button, "")
    W.Font(button.label, "strong", "body")
    button.label:SetPoint("CENTER", button, "CENTER", 0, 0)
    button:SetScript("OnEnter", function() button.shape:Color("panelAlt", "accent") end)
    button:SetScript("OnLeave", function() button.shape:Color("selected", "accent") end)
    button:SetScript("PreClick", function()
        if button.does ~= "pole" or ns.Game.InCombat() then return end
        for _, slot in ipairs(GEAR) do kept()[slot] = ns.Game.Worn(slot) end
    end)
    button:SetScript("PostClick", function()
        if button.does == "lure" then Fishing.LurePut(GetTime and GetTime() or 0) end
    end)
    frame.back = W.Chip(frame, "Weapons back", function()
        for _, slot in ipairs(GEAR) do
            local item = kept()[slot]
            if item then ns.Game.Equip(item, slot) end
        end
    end)
    frame.back:SetPoint("LEFT", button, "RIGHT", S.s, 0)
    frame:Hide()
end

local function place()
    -- not one of UI.ScaleWith's: around a secure button nothing may be changed in a fight, and those are
    frame:SetScale(UI.SizeOf("townScale"))
    frame:ClearAllPoints()
    local pos, scale = ns.DB().fishPos, frame:GetScale()
    if type(pos) == "table" and tonumber(pos.x) and tonumber(pos.y) then
        local x, y = UI.ClampPosition(pos.x, pos.y, frame:GetWidth() * scale, frame:GetHeight() * scale, UIParent:GetWidth(), UIParent:GetHeight())
        frame:SetPoint("TOPLEFT", UIParent, "BOTTOMLEFT", x / scale, y / scale)
    else
        frame:SetPoint("BOTTOM", UIParent, "BOTTOM", 0, 260)
    end
end

local function words()
    local skill, most = Fishing.Skill()
    local today = Fishing.Session()
    local parts = { today.n == 1 and "1 catch" or today.n .. " catches" }
    if today.worth > 0 then parts[2] = "~" .. ns.Prices.Format(today.worth) end
    local lure = ns.Game.LureLeft()
    if lure then parts[#parts + 1] = "lure " .. math.ceil(lure / 60) .. " min" end
    return ("Fishing %d/%d"):format(skill, most), table.concat(parts, ", ")
end

local function wanted()
    if ns.Game.InCombat() or ns.Game.OnTaxi() then return false end
    if asked then return true end
    return ns.Option("fishBar") and not closed and ns.Game.PoleWorn()
end

function Bar.Refresh()
    if ns.Game.InCombat() then return end       -- a secure button may not be touched now
    if not ns.Game.PoleWorn() and not asked then closed = nil end       -- the next time the pole is taken it is back
    if not wanted() or not UI.EnsureData() then
        if frame then frame:Hide() end
        return
    end
    if not frame then build() end
    Fishing.LureSeen()
    local what, item = Fishing.Next()
    button.does = what
    button:SetAttribute("macrotext", what and macro(what, item) or "")
    button.label:SetText(LABEL[what] or "No pole in your bags")
    local title, note = words()
    frame.title:SetText(title)
    frame.note:SetText(note)
    frame.back:SetShown(ns.Game.PoleWorn() and next(kept()) ~= nil)
    place()
    frame:Show()
end

-- /fc fish: the bar without the pole in hand, and away again. Returns whether it shows.
function Bar.Toggle()
    if frame and frame:IsShown() then asked, closed = nil, true else asked, closed = true, nil end
    Bar.Refresh()
    return frame ~= nil and frame:IsShown()
end

ns.On("PLAYER_REGEN_DISABLED", function()       -- the last moment before the button is locked
    if frame then frame:Hide() end
end)
local queued
local function soon()
    if queued then return end
    queued = true
    C_Timer.After(.3, function()
        queued = false
        ns.Guarded("fishing bar", Bar.Refresh)
    end)
end
for _, event in ipairs({ "PLAYER_LOGIN", "PLAYER_REGEN_ENABLED", "PLAYER_EQUIPMENT_CHANGED", "PLAYER_CONTROL_GAINED" }) do ns.On(event, soon) end
for _, event in ipairs({ "BAG_UPDATE_DELAYED", "SKILL_LINES_CHANGED", "UNIT_INVENTORY_CHANGED" }) do
    ns.On(event, function() if frame and frame:IsShown() then soon() end end)
end
-- a lure that runs out says nothing: the next cast looks again
ns.On("UNIT_SPELLCAST_CHANNEL_STOP", function(unit)
    if ns.Game.Plain(unit) == "player" and frame and frame:IsShown() then soon() end
end)
