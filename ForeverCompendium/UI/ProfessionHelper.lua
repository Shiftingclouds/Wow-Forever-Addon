local ADDON, ns = ...

-- The profession helper: a small panel beside the game's profession window
-- saying what is best to make now, how many, and what comes next, with a
-- details block (where to get each material, what it costs) and a button that
-- crafts the right number. It is shown only while a profession window is open
-- (owner's request: the one exception, with the window, to "nothing appears
-- until the player opens it"); it never plays a sound or prints, and it starts
-- a craft only from the player's click on its button.
--
-- The panel is its own frame. It is anchored to the game's profession window
-- and never changes that window. Frames are built once and reused.
local UI = ns.UI or {}
ns.UI = UI
local Helper = {}
UI.Helper = Helper

local CRAFT_LABEL = "Craft %d"
local MISSING = "Missing materials"
local MORE = "+%d more: open the recipe"
local STATE_DELAY = 0.2   -- the state is refreshed this long after the window opens

local frame              -- built on first show
local dismissed = false  -- the x was pressed: hidden until the next window opens
local crafting           -- the spell the button last started, while it is still the best
local busy = false       -- a refresh is running (loading the data refreshes the state)
local skillMode, selectedPin = false, nil

-- Position ------------------------------------------------------------------------

local function savePosition()
    ns.DB().helperPos = { x = frame:GetLeft(), y = frame:GetTop() }
end

-- Beside the profession window (never over it), unless the player has moved
-- the panel; it keeps the saved place then (kept on screen).
local function place()
    if frame.dragging then return end
    frame:ClearAllPoints()
    local pos = ns.DB().helperPos
    local x, y = type(pos) == "table" and tonumber(pos.x), type(pos) == "table" and tonumber(pos.y)
    if x and y then
        x, y = UI.ClampPosition(x, y, frame:GetWidth(), frame:GetHeight(),
            UIParent:GetWidth(), UIParent:GetHeight())
        frame:SetPoint("TOPLEFT", UIParent, "BOTTOMLEFT", x, y)
        return
    end
    local S = ns.Theme.space
    local screen, width = UIParent:GetWidth(), frame:GetWidth()
    local window = ns.Game.ProfessionFrame()
    local ok, left, right, top
    if window then
        ok, left, right, top = pcall(function()
            -- the window may be scaled: turn its edges into screen units
            local scale = window:GetEffectiveScale() / UIParent:GetEffectiveScale()
            return window:GetLeft() * scale, window:GetRight() * scale, window:GetTop() * scale
        end)
    end
    if ok and left and right and top then
        -- to the right of the window; to its left when the right has no room;
        -- against the screen's right edge when neither side has
        local x = right + S.s
        if x + width > screen then
            x = left - S.s - width
            if x < 0 then x = screen - width end
        end
        frame:SetPoint("TOPLEFT", UIParent, "BOTTOMLEFT", x, top)
    else
        -- no window to sit beside: the right edge of the screen, out of the
        -- way of the game's windows (they open from the left); its top a
        -- quarter of the screen above the centre, so the details grow it downward
        frame:SetPoint("TOPRIGHT", UIParent, "BOTTOMRIGHT", -S.xl, UIParent:GetHeight() * 3 / 4)
    end
end

-- Building -------------------------------------------------------------------------

-- Called straight from the button's OnClick: the game starts a craft only
-- inside the player's click, so nothing here may wait for a timer.
-- The state can lag the game by a moment, so the click re-reads the open
-- profession and the live skill (both plain synchronous reads) before crafting:
-- a recipe of another profession is never sent, and the batch never runs past
-- the step's end. On a mismatch it refreshes the state and redraws the panel
-- instead of crafting (the state may see no change, so the redraw is its own).
local function liveSkill(skillLine)
    local ok, list = pcall(ns.Game.Professions)
    if not ok or type(list) ~= "table" then return nil end
    for i = 1, #list do
        if list[i].skillLine == skillLine then return list[i].skill end
    end
    return nil
end

local function craftClicked()
    local view = frame.view
    local now = view and view.now
    if not now or now.kind ~= "craft" or now.enchant or now.unknown or (now.craftCount or 0) <= 0 then return end
    if ns.Game.OpenProfession() ~= view.skillLine then
        ns.State.Refresh()
        Helper.Refresh()
        return
    end
    local count = now.craftCount
    if now.pinned then
        -- Recheck the exact batch and bags at the moment of the click. Never
        -- quietly substitute the skill recipe or send a smaller quantity.
        local state = ns.State.Get()
        local r = ns.Recipes.Get(now.spell)
        if not r or state.pinned ~= now.spell or state.pinnedCrafts ~= count
            or r.skillLine ~= view.skillLine or not ns.State.Knows(now.spell)
            or not ns.Game.CanCraft() or not liveSkill(view.skillLine) then
            Helper.Refresh()
            return
        end
        for _, mat in ipairs(ns.Counts.Missing(r, count)) do
            if mat.short > 0 then Helper.Refresh() return end
        end
        if ns.Game.Craft(now.spell, count) then crafting = nil end
        return
    end
    local skill = liveSkill(view.skillLine)
    if skill then count = math.min(count, now.to - skill) end
    if count < 1 then
        ns.State.Refresh()
        Helper.Refresh()
        return
    end
    if ns.Game.Craft(now.spell, count) then crafting = now.spell end
end

local function toggleDetails()
    local db = ns.DB()
    db.helperDetails = not db.helperDetails
    Helper.Refresh()
end

local function small(fs, colorName)
    ns.Widgets.Font(fs, "body", "small")
    ns.Widgets.TextColor(fs, colorName)
    fs:SetWordWrap(false)
    return fs
end

local function buildRow()
    local W = ns.Widgets
    local row = {}
    row.item = W.ItemButton(frame, nil)
    row.tag = W.Tag(frame)
    row.where = W.LinkText(frame, nil)
    row.price = small(W.Text(frame, "", true), "textDim")
    return row
end

local function build()
    local T, W = ns.Theme, ns.Widgets
    frame = CreateFrame("Frame", "ForeverCompendiumHelper", UIParent)
    frame.shape = W.Rounded(frame, "window", "bg")   -- solid black inside the metal rim
    frame:SetWidth(T.layout.helper)
    -- in front of the game's own windows: the profession window must never cover it
    frame:SetFrameStrata("HIGH")
    frame:SetToplevel(true)
    frame:SetClampedToScreen(true)
    frame:SetMovable(true)
    frame:SetDontSavePosition(true)
    frame:EnableMouse(true)
    frame:RegisterForDrag("LeftButton")
    frame:SetScript("OnDragStart", function(self)
        self.dragging = true
        self:StartMoving()
    end)
    frame:SetScript("OnDragStop", function(self)
        self:StopMovingOrSizing()
        self.dragging = false
        savePosition()
    end)
    frame:Hide()

    frame.title = W.LinkText(frame, nil)   -- the profession name links to its page
    frame.close = W.Chip(frame, "x", function()
        dismissed = true
        Helper.Hide()
    end)
    frame.help = W.Chip(frame, "?", toggleDetails)
    frame.progress = W.Progress(frame)
    frame.pinMode = W.Chip(frame, "Pinned batch", function()
        skillMode = false
        Helper.Refresh()
    end)
    frame.skillMode = W.Chip(frame, "Skill path", function()
        skillMode = true
        Helper.Refresh()
    end)
    frame.shortage = W.LinkText(frame, nil)
    frame.plan = W.Button(frame, "View plan", function() UI.Open("home") end)
    frame.farm = W.Chip(frame, "Farm sites", function()
        local nextMat = frame.view.pin and frame.view.pin.next
        if nextMat then UI.Open("farms", nextMat.item) end
    end)
    frame.now = W.LinkText(frame, nil)
    frame.sub = small(W.Text(frame, "", true), "textDim")
    frame.craft = W.RedButton(frame, "", craftClicked)   -- the one main action
    frame.craft.minWidth = T.layout.helper / 2
    frame.missing = small(W.Text(frame, MISSING, true), "bad")
    frame.next = W.LinkText(frame, nil)
    frame.full = W.LinkText(frame, nil)
    frame.rows = {}
    frame.more = W.LinkText(frame, nil)
    frame.total = W.Text(frame, "")
    frame.total:SetWordWrap(false)
end

-- Drawing ----------------------------------------------------------------------------

-- Anchor a full-width line at y (from the top); returns the y below it.
local function line(region, y, height)
    local pad = ns.Theme.space.s
    region:ClearAllPoints()
    region:SetPoint("TOPLEFT", frame, "TOPLEFT", pad, y)
    region:SetPoint("TOPRIGHT", frame, "TOPRIGHT", -pad, y)
    region:Show()
    return y - (height or ns.Theme.layout.line)
end

local function drawCraft(now, y)
    local T = ns.Theme
    local b, missing = frame.craft, frame.missing
    missing:Hide()
    if now.pinned and now.craftCount == 0 then b:Hide() return y end
    -- no button for an enchantment, or a recipe the character has not learned yet
    if now.kind ~= "craft" or now.enchant or now.unknown or not ns.Game.CanCraft() then
        b:Hide()
        return y
    end
    local count = now.craftCount or 0
    b:SetLabel(string.format(now.pinned and "Craft batch (%d)" or CRAFT_LABEL, count))
    b:SetEnabled(count > 0)   -- the game button draws its own disabled look
    b:ClearAllPoints()
    b:SetPoint("TOPLEFT", frame, "TOPLEFT", T.space.s, y - T.space.xs)
    b:Show()
    y = y - T.layout.button - 2 * T.space.xs
    if count <= 0 then y = line(missing, y) end
    return y
end

-- How many detail rows fit between y and the bottom of the screen, at most
-- the theme's cap. The panel's top is known once it is placed.
local function rowsThatFit(y)
    local L = ns.Theme.layout
    local cap = L.helperRows
    local top = frame:GetTop()
    if not top then return cap end
    local rowHeight = L.icon + 2 * L.line
    local room = top + y - 3 * L.line - ns.Theme.space.s    -- leave the more and total lines
    return math.max(1, math.min(cap, math.floor(room / rowHeight)))
end

local function drawDetails(view, y)
    local T, W = ns.Theme, ns.Widgets
    local L, pad = T.layout, T.space.s
    local details = view.details
    local visible = math.min(#details, rowsThatFit(y))
    local numbersWidth = L.tagWidth + T.space.s
    for i = 1, math.max(#details, #frame.rows) do
        local row = frame.rows[i]
        local d = details[i]
        if i <= visible then
            if not row then
                row = buildRow()
                frame.rows[i] = row
            end
            row.item:SetItem(d.item)
            row.item:SetMaxWidth(L.helper - 2 * pad - numbersWidth - T.space.xs)
            row.item:ClearAllPoints()
            row.item:SetPoint("TOPLEFT", frame, "TOPLEFT", pad, y)
            row.item:Show()
            row.tag:Set(d.have .. "/" .. d.need, d.short <= 0)
            row.tag:ClearAllPoints()
            row.tag:SetPoint("TOPRIGHT", frame, "TOPRIGHT", -pad, y - (L.icon - L.tag) / 2)
            row.tag:Show()
            y = y - L.icon
            row.where:SetParts(d.source and ns.Links.Parts(d.source) or { { text = d.where } })
            y = line(row.where, y)
            if d.price then
                row.price:SetText(d.price)
                y = line(row.price, y)
            else
                row.price:Hide()
            end
        elseif row then
            row.item:Hide()
            row.tag:Hide()
            row.where:Hide()
            row.price:Hide()
        end
    end
    if #details > visible then
        frame.more:SetParts({ { text = string.format(MORE, #details - visible),
            page = "recipe", id = view.now.spell } })
        y = line(frame.more, y)
    else
        frame.more:Hide()
    end
    if view.total then
        frame.total:SetText(view.total)
        y = line(frame.total, y)
    else
        frame.total:Hide()
    end
    return y
end

local function hideDetails()
    for _, row in ipairs(frame.rows) do
        row.item:Hide()
        row.tag:Hide()
        row.where:Hide()
        row.price:Hide()
    end
    frame.more:Hide()
    frame.total:Hide()
end

local function draw(view)
    local T = ns.Theme
    local S, L = T.space, T.layout
    frame.view = view
    local details = ns.DB().helperDetails and true or false

    -- header: title, ? and x
    frame.close:ClearAllPoints()
    frame.close:SetPoint("TOPRIGHT", frame, "TOPRIGHT", -S.s, -S.s)
    frame.help:ClearAllPoints()
    frame.help:SetPoint("RIGHT", frame.close, "LEFT", -S.xs, 0)
    frame.help:MarkSelected(details)
    frame.title:SetParts(view.titleParts)
    frame.title:ClearAllPoints()
    frame.title:SetPoint("LEFT", frame, "TOPLEFT", S.s, -S.s - L.button / 2)
    frame.title:SetPoint("RIGHT", frame.help, "LEFT", -S.s, 0)
    local y = -S.s - L.button - S.xs

    -- skill progress, when the view knows the skill and its cap
    local mine = ns.State.Profession(view.skillLine)
    if mine and (mine.max or 0) > 0 then
        y = line(frame.progress, y, L.progress + S.s)
        frame.progress:Set(mine.skill / mine.max)
    else
        frame.progress:Hide()
    end

    frame.pinMode:SetShown(view.pin ~= nil)
    frame.skillMode:SetShown(view.pin ~= nil)
    if view.pin then
        frame.pinMode:SetLabel("Pinned batch (" .. view.pin.crafts .. ")")
        frame.pinMode:MarkSelected(view.now.pinned)
        frame.skillMode:MarkSelected(not view.now.pinned)
        frame.pinMode:ClearAllPoints()
        frame.pinMode:SetPoint("TOPLEFT", frame, "TOPLEFT", S.s, y)
        frame.skillMode:ClearAllPoints()
        frame.skillMode:SetPoint("LEFT", frame.pinMode, "RIGHT", S.xs, 0)
        y = y - L.button - S.s
    end
    frame.now:SetParts(view.now.parts)
    y = line(frame.now, y)
    if view.now.sub then
        frame.sub:SetText(view.now.sub)
        y = line(frame.sub, y)
    else
        frame.sub:Hide()
    end
    frame.shortage:Hide()
    frame.plan:Hide()
    frame.farm:Hide()
    local need = view.now.pinned and view.pin.next
    if need then
        local from = need.bank > 0 and "Bank" or (need.alts > 0 and "Alts" or "Need")
        local take = math.min(need.count, need.bank > 0 and need.bank or (need.alts > 0 and need.alts or need.count))
        frame.shortage:SetParts({ { text = from .. " " .. take .. " x " },
            { text = ns.Recipes.ItemName(need.item), page = "item", id = need.item } })
        y = line(frame.shortage, y)
    end
    y = drawCraft(view.now, y)
    if view.now.pinned then
        frame.plan:ClearAllPoints()
        if frame.craft:IsShown() then
            frame.plan:SetPoint("LEFT", frame.craft, "RIGHT", S.xs, 0)
        else
            frame.plan:SetPoint("TOPLEFT", frame, "TOPLEFT", S.s, y - S.xs)
            y = y - L.button - 2 * S.xs
        end
        frame.plan:Show()
        if need and ns.Data.farms and ns.Data.farms[need.item] then
            frame.farm:ClearAllPoints()
            frame.farm:SetPoint("LEFT", frame.plan, "RIGHT", S.xs, 0)
            frame.farm:Show()
        end
    end
    if view["next"] then
        frame.next:SetParts(view["next"].parts)
        y = line(frame.next, y)
    else
        frame.next:Hide()
    end
    if view.now.pinned then
        frame.full:Hide()
    else
        frame.full:SetParts({ { text = view.kind == "gather" and "Where to gather" or "Full path",
            page = "profession", id = view.skillLine } })
        y = line(frame.full, y)
    end

    -- place first, so the details know how much room the screen leaves below
    frame:SetHeight(-y + S.s)
    place()
    if details then
        y = drawDetails(view, y - S.xs)
        frame:SetHeight(-y + S.s)
        place()   -- the saved place is kept on screen at the new height
    else
        hideDetails()
    end
end

-- Stop the repeating craft once its recipe is no longer the best one; the
-- player presses the button again for the next (the game allows a craft to
-- start only from a click).
local function moveOn(view)
    if crafting == nil then return end
    local now = view and view.now
    -- Inspecting a pin should not cancel the skill batch the player just
    -- started. Check against the skill path even when that tab is hidden.
    if now and now.pinned then
        local path = ns.HelperView.Build(view.skillLine, ns.State.Get(), true)
        now = path and path.now
    end
    if now and now.kind == "craft" and now.spell == crafting then return end
    crafting = nil
    ns.Game.StopCraft()
end

-- Showing ------------------------------------------------------------------------------

local function wanted()
    return ns.DB().helper and not dismissed and ns.State.Get().openProfession ~= nil
end

local function refresh()
    if not wanted() then
        Helper.Hide()
        return
    end
    if not UI.EnsureData() then   -- loading the data refreshes the state (nested refresh is skipped)
        Helper.Hide()
        return
    end
    if not wanted() then
        Helper.Hide()
        return
    end
    local state = ns.State.Get()
    if state.pinned ~= selectedPin then selectedPin, skillMode = state.pinned, false end
    local view = ns.HelperView.Build(state.openProfession, state, skillMode)
    moveOn(view)
    if not view then
        Helper.Hide()
        return
    end
    if not frame then build() end
    draw(view)
    frame:Show()
    frame:Raise()
end

function Helper.Refresh()
    if busy then return end
    busy = true
    local ok, err = pcall(refresh)
    busy = false
    if not ok then
        if frame then frame:Hide() end
        ns.ReportOnce("helper|" .. tostring(err),
            "Forever Compendium: error drawing the profession helper: " .. tostring(err))
    end
end

function Helper.Hide()
    if frame then frame:Hide() end
end

ns.State.OnChange(Helper.Refresh)

ns.On("TRADE_SKILL_SHOW", function()
    dismissed = false
    -- the state notices the open window a moment later; drawing again then
    -- also catches a window closed and reopened within that moment
    C_Timer.After(STATE_DELAY, Helper.Refresh)
end)

ns.On("TRADE_SKILL_CLOSE", function()
    crafting = nil
    skillMode = false
    Helper.Hide()
end)

-- Bag counts and known recipes are not part of the state's change check:
-- redraw the open panel when the bags change (the path is cached, so only the
-- counts are new) or a recipe is learned (the path's key holds the known set).
local function redrawIfShown()
    if frame and frame:IsShown() then Helper.Refresh() end
end
ns.On("BAG_UPDATE_DELAYED", redrawIfShown)
ns.On("NEW_RECIPE_LEARNED", redrawIfShown)
