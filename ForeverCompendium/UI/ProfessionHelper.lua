local ADDON, ns = ...

-- The profession helper: a small panel beside the game's profession window
-- saying what is best to make now, how many, where to get what is missing, and
-- what comes next, with one main button for the step in hand. It is shown only
-- while a profession window is open (owner's request: the one exception, with the
-- window, to "nothing appears until the player opens it"), and then as a tiny square
-- at the corner of that window that opens with a click (owner's request); it never plays a sound
-- or prints, and it starts a craft only from the player's click on its button.
--
-- What it says comes from Core/HelperView; how it looks from the draft in
-- design/mockups/profession-popup. It is its own frame, anchored to the game's
-- profession window, and never changes that window. Frames are built once and
-- reused, and what did not change is not drawn again.
local UI = ns.UI or {}
ns.UI = UI
local Helper = {}
UI.Helper = Helper

local MORE = "+%d more: open the recipe"
local NONE_SHOWN = { "1 material: open the recipe", "%d materials: open the recipe" }
local STATE_DELAY = 0.2   -- the state is refreshed this long after the window opens
local PRICE_DELAY = 0.5   -- a burst of new auction prices redraws once, this long after its first

-- The measures of the draft: from an outline to what is inside it (the panel and
-- its cards; the materials, a little closer), between two blocks, and the height
-- of a row of each size of letters.
local EDGE, LIST, GAP = 13, 11, 10
local SMALL, BODY, NAME, TITLE = 18, 20, 26, 32
local SIGN = 12         -- the minus on the button that folds the panel

local frame              -- built on first show
local square             -- the panel folded: a tiny square at the corner of the profession window
local folded = true      -- the square until the player opens it (owner's request), with each new window
local crafting           -- the spell the button last started, while it is still the best
local making             -- the batch the button last started, until it is over (see resting)
local busy = false       -- a refresh is running (loading the data refreshes the state)
local skillMode, selectedPin = false, nil

-- Position ------------------------------------------------------------------------

-- Kept in the units of the screen, so that it is the same place at every size.
local function savePosition()
    local scale = frame:GetScale()
    ns.DB().helperPos = { x = frame:GetLeft() * scale, y = frame:GetTop() * scale }
end

-- How far the tabs of the game's window stick out past its right edge, in
-- screen units. On this client the Overview tab and one tab for each other
-- profession hang there (Blizzard_Professions: ProfessionsOverviewTab and
-- rightProfessionTabs); the player switches profession with them. Read afresh
-- each time: a tab appears when a profession is learned.
local function tabsBeyond(window, right, screenScale)
    local tabs = { window.ProfessionsOverviewTab }
    if type(window.rightProfessionTabs) == "table" then
        for _, tab in ipairs(window.rightProfessionTabs) do tabs[#tabs + 1] = tab end
    end
    local furthest = right
    for _, tab in ipairs(tabs) do
        local edge = tab:IsShown() and tab:GetRight()
        if edge then furthest = math.max(furthest, edge * tab:GetEffectiveScale() / screenScale) end
    end
    return furthest - right
end

-- The game's profession window and its left, right and top edges in the units of the
-- screen, and how far its tabs stick out; nil when there is none to be measured.
local function windowEdges()
    local window = ns.Game.ProfessionFrame()
    if not window then return nil end
    local ok, left, right, top, beyond = pcall(function()
        -- the window may be scaled: turn its edges into screen units
        local screenScale = UIParent:GetEffectiveScale()
        local own = window:GetEffectiveScale() / screenScale
        local rightEdge = window:GetRight() * own
        return window:GetLeft() * own, rightEdge, window:GetTop() * own,
            tabsBeyond(window, rightEdge, screenScale)
    end)
    if ok and left and right and top then return window, left, right, top, beyond end
    return nil
end

-- Where the panel goes: beside the profession window (never over it or its tabs),
-- unless the player has moved the panel; it keeps the saved place then (kept on
-- screen). Beside the window it is anchored to it, so it follows when the window
-- moves. Everything here is in the units of the screen; the panel has a size of
-- its own (Settings), so its lengths are turned into them. `room` is how high it
-- can be there, in its own units, and `most` how high when it moves up for it.
local function findSpot()
    local S, scale = ns.Theme.space, frame:GetScale()
    local screen, high = UIParent:GetWidth(), UIParent:GetHeight()
    local pos = ns.DB().helperPos
    local x, y = type(pos) == "table" and tonumber(pos.x), type(pos) == "table" and tonumber(pos.y)
    if x and y then return { x = x, y = y, room = high / scale, most = high / scale } end    -- it moves up when it grows
    local width = ns.Theme.layout.helper * scale
    local window, left, right, top, beyond = windowEdges()
    local spot
    if window then
        -- to the right of the window and its tabs; to its left when the right
        -- has no room; against the screen's right edge when neither side has
        local gap = beyond + S.s
        spot = { top = top }
        if right + gap + width <= screen then
            spot.window, spot.right = window, gap
        elseif left - S.s - width >= 0 then
            spot.window, spot.left = window, S.s
        end
    else
        -- no window to sit beside: the right edge of the screen, out of the
        -- way of the game's windows (they open from the left); its top a
        -- quarter of the screen above the centre, so it grows downward
        spot = { top = high * 3 / 4, edge = S.xl }
    end
    spot.room, spot.most = (spot.top - S.s) / scale, high / scale
    return spot
end

-- Put the panel there. Lengths go into its own units again.
local function place(spot)
    if frame.dragging then return end
    local scale = frame:GetScale()
    -- higher than the room there: as far up as it has to go, and no further than the top
    local up = 0
    if spot.top then
        up = math.max(0, math.min((frame:GetHeight() - spot.room) * scale, UIParent:GetHeight() - spot.top))
    end
    frame:ClearAllPoints()
    if spot.x then
        local x, y = UI.ClampPosition(spot.x, spot.y, frame:GetWidth() * scale, frame:GetHeight() * scale,
            UIParent:GetWidth(), UIParent:GetHeight())
        frame:SetPoint("TOPLEFT", UIParent, "BOTTOMLEFT", x / scale, y / scale)
    elseif spot.right then
        frame:SetPoint("TOPLEFT", spot.window, "TOPRIGHT", spot.right / scale, up / scale)
    elseif spot.left then
        frame:SetPoint("TOPRIGHT", spot.window, "TOPLEFT", -spot.left / scale, up / scale)
    else
        frame:SetPoint("TOPRIGHT", UIParent, "BOTTOMRIGHT", -(spot.edge or 0) / scale, (spot.top + up) / scale)
    end
end

-- The square stands on the upper right corner of the profession window, outside it, so
-- that it covers neither the window's own buttons nor its tabs; beside that corner when
-- the window reaches the top of the screen. It is anchored to the window and goes with it.
-- The place the open panel was dragged to is not the square's.
local function placeSquare()
    local window, _, _, top, beyond = windowEdges()
    local scale = square:GetScale()
    square:ClearAllPoints()
    if not window then
        square:SetPoint("TOPRIGHT", UIParent, "BOTTOMRIGHT", -ns.Theme.space.xl / scale, UIParent:GetHeight() * 3 / 4 / scale)
    elseif top + 2 + square:GetHeight() * scale <= UIParent:GetHeight() then
        square:SetPoint("BOTTOMRIGHT", window, "TOPRIGHT", 0, 2 / scale)
    else
        square:SetPoint("TOPLEFT", window, "TOPRIGHT", (beyond + 2) / scale, 0)
    end
end

-- The batch being made --------------------------------------------------------------

-- Each craft takes its materials out of the bags, so while a batch runs the card
-- soon has something else to offer: "Find Linen Cloth". Its button would become that
-- under the mouse, and a second click would open a page or the map over the
-- crafting. So the button is off from the first craft that changes it until the
-- batch is over. The game does not say when that is: the crafts are counted by what
-- is gone from the bags, and one that stopped halfway (the player walked away) is
-- given up after twice the time a craft took.
local MOMENT = 1.5      -- seconds the button stays off after the last craft
local SLOWEST = 60      -- no craft takes longer than this

local function startBatch(now, count)
    if not GetTime then return end
    making = { spell = now.spell, pinned = now.pinned, count = count, made = 0, at = GetTime(), took = 0, bags = {} }
    local mats = ns.Recipes.Get(now.spell).mats or {}
    for i = 1, #mats, 2 do making.bags[mats[i]] = { ns.Counts.Have(mats[i]).bags, mats[i + 1] or 1 } end
end

-- Does the batch still keep the button of this card? Asked at every refresh; the last
-- one is a timer's.
local function resting(now)
    if not making then return false end
    local time, made = GetTime(), 0
    if time >= (making.till or making.at + SLOWEST) then      -- given up: what is gone now went another way
        making = nil
        return false
    end
    for item, was in pairs(making.bags) do
        made = math.max(made, math.floor((was[1] - ns.Counts.Have(item).bags) / was[2]))
    end
    if made > making.made then
        making.took = math.min((time - making.at) / (made - making.made), SLOWEST)
        making.made, making.at = made, time
    end
    local over = making.stopped or making.made >= making.count
    local till = making.at + (making.made == 0 and SLOWEST or MOMENT + (over and 0 or 2 * making.took))
    if making.made == 0 or time >= till or (now.pinned or false) ~= (making.pinned or false) then return false end
    if now.action and now.action.kind == "craft" and now.spell == making.spell then return false end
    if making.till ~= till then
        making.till = till
        C_Timer.After(till - time + 0.05, function()
            if making and frame:IsShown() then Helper.Refresh() end
        end)
    end
    return true
end

-- The buttons ----------------------------------------------------------------------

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
        if ns.Game.Craft(now.spell, count) then
            crafting = nil
            startBatch(now, count)
        end
        return
    end
    local skill = liveSkill(view.skillLine)
    if skill then count = math.min(count, now.to - skill) end
    if count < 1 then
        ns.State.Refresh()
        Helper.Refresh()
        return
    end
    if ns.Game.Craft(now.spell, count) then
        crafting = now.spell
        startBatch(now, count)
    end
end

-- Go where one of HelperView's actions leads: a place on the map or a page.
local function follow(action)
    if action.place then
        ns.Waypoint.Show(action.place.map, action.place.x, action.place.y, action.place.label)
    elseif action.farms then
        UI.Farms.Open("farm", nil, nil, action.farms)
    elseif action.full then
        UI.Profession.OpenFull(action.id)
    else
        UI.Open(action.page, action.id)
    end
end

-- The main button does what its label says.
local function mainClicked()
    local view = frame.view
    local action = view and view.now.action
    if not action then return end
    if action.kind == "craft" then craftClicked() else follow(action) end
end

-- Building -------------------------------------------------------------------------

-- Text of the pop-ups in rows that wrap, with links in it.
local function words(parent, fontName, sizeName, color, height, more)
    local style = { font = fontName, size = sizeName, color = color, link = "link", height = height }
    for k, v in pairs(more or {}) do style[k] = v end
    return ns.Widgets.Words(parent, style)
end

-- One of the two switches, "Pinned recipe" and "Raise my skill". The one that is
-- on has strong letters, the brighter edge and a soft light; its sky is lit.
local function modeButton(text, path)
    local W, L = ns.Widgets, ns.Theme.layout
    local b = CreateFrame("Button", nil, frame)
    b:SetSize((L.helper - 2 * EDGE - ns.Theme.layout.cardGap) / 2, L.popMode)
    b:RegisterForClicks("LeftButtonUp")
    W.Sky(b, "dim", 300, 120, 460)
    b.label = W.Label(b, text, "calm", "popBody", "text")
    b.label:SetPoint("CENTER", b, "CENTER", 0, 0)
    b.label:SetJustifyH("CENTER")
    b:SetScript("OnClick", function()
        W.ReleaseKeyboard()
        skillMode = path
        Helper.Refresh()
    end)
    b.trim = W.Trim(b, 2, false, 10)
    W.Rim(b, 10)
    function b:MarkSelected(on)
        if on == self.selected then return end
        self.selected = on
        W.Font(self.label, on and "calmStrong" or "calm", "popBody")
        self.sky:Set(on and "lit" or "dim", on and 118 or 300, on and 84 or 120, 460)
        self.sky.shape:Color(on and "selected" or "panel", on and "accent" or "border")
        self.rim:Strong(on)
    end
    b:MarkSelected(false)
    return b
end

-- The one thing to do now, on the lit sky.
local function buildCard()
    local W, L = ns.Widgets, ns.Theme.layout
    local card = CreateFrame("Frame", nil, frame)
    card:SetSize(L.helper - 2 * EDGE, 2 * EDGE + L.nowIcon)
    W.Sky(card, "lit", 210, 150)
    card.trim = W.Trim(card, 2, true)
    card.picture = W.GlowIcon(card, L.nowIcon)
    card.picture:Follow(card)
    card.lead = words(card, "calm", "popBody", "text", BODY)
    card.title = words(card, "story", "popName", "text", NAME, { link = "missName", balance = true })
    card.star = W.Star(card, 18)
    card.gain = words(card, "calm", "popBody", "text", BODY)
    card.lines = {}     -- where to learn a recipe, who sells a rank's book, ...
    card.main = W.MainButton(card, "", mainClicked)
    card.later = W.PopButton(card, "", "quiet", mainClicked)     -- in its place when it is no use yet
    card.plan = W.PopButton(card, "View plan", "quiet", function() UI.Open("home") end)
    card.why = words(card, "calm", "popSmall", "textDim", SMALL)
    return card
end

local function buildMaterials()
    local W, L = ns.Widgets, ns.Theme.layout
    local mats = CreateFrame("Frame", nil, frame)
    mats:SetSize(L.helper - 2 * EDGE, 2 * LIST + L.matIcon)
    W.Sky(mats, "dim", 40, 60)
    W.Rim(mats, 10)
    mats.heading = W.Label(mats, "Materials", "story", "popHead", "text")
    mats.heading:SetPoint("LEFT", mats, "TOPLEFT", LIST, -22)
    mats.ready = W.Label(mats, "", "calm", "popSmall", "textDim")
    mats.ready:SetPoint("RIGHT", mats, "TOPRIGHT", -LIST, -23)
    mats.rows = {}
    mats.more = words(mats, "calm", "popBody", "text", BODY)
    mats.rule = W.Fill(mats, "border", "ARTWORK")
    mats.rule:SetHeight(L.border)
    mats.coin = W.GlowIcon(mats, 20)
    mats.coin:SetPainted("gold")
    mats.total = words(mats, "calm", "popBody", "text", BODY)
    return mats
end

local function buildRow(mats)
    local W, L = ns.Widgets, ns.Theme.layout
    local row = {}
    row.item = W.ItemLink(mats, L.matIcon)
    row.tag = W.NeedTag(mats, true)
    row.count = W.Label(mats, "", "calmStrong", "popBody", "starHave")
    row.star = W.Star(mats, L.star)
    row.star:Set("have")
    row.star:SetPoint("RIGHT", row.count, "LEFT", -ns.Theme.space.xs, 0)
    row.how = words(mats, "calm", "popSmall", "textDim", SMALL)
    row.how:SetFrameLevel(row.item:GetFrameLevel() + 4)   -- its links are over the row's own button
    return row
end

local function buildAfter()
    local W, L = ns.Widgets, ns.Theme.layout
    local after = CreateFrame("Frame", nil, frame)
    after:SetSize(L.helper - 2 * EDGE, L.nextIcon)
    after.picture = W.GlowIcon(after, L.nextIcon)
    after.picture:Follow(after.picture)
    after.name = words(after, "calm", "popBody", "text", BODY)
    after.sub = words(after, "calm", "popSmall", "textDim", SMALL)
    after.full = W.PopButton(after, "Full path", "round", function()
        follow(frame.view.path)
    end)
    after.full:SetPoint("RIGHT", after, "RIGHT", -4, 0)
    return after
end

-- The tiny square that opens the panel: the profession's picture and nothing else. What it
-- is, and how far the skill is, it says when it is pointed at.
local function buildSquare()
    local W, L = ns.Widgets, ns.Theme.layout
    local b = CreateFrame("Button", "ForeverCompendiumHelperSquare", UIParent)
    b:SetSize(L.knob, L.knob)
    b:SetFrameStrata("HIGH")
    if UI.KeepInFront then UI.KeepInFront(b) end
    b:SetClampedToScreen(true)
    b:RegisterForClicks("LeftButtonUp")
    b.shape = W.Rounded(b, "button", "bg", "btnBorderHover")
    b.icon = W.GlowIcon(b, L.knobIcon)
    b.icon:SetPoint("CENTER", b, "CENTER", 0, 0)
    b.label = b.icon                            -- what goes down when it is pressed
    W.Raise(b, 5)
    local function paint(over, down)
        b.shape:Color("bg", over and "accent" or "btnBorderHover")
        b:Lift(over, down)
    end
    b:SetScript("OnEnter", function(self)
        paint(true)
        local tip = _G.GameTooltip
        if not tip then return end
        local r, g, c = W.Color("text")
        tip:SetOwner(self, "ANCHOR_RIGHT")
        tip:SetText(self.words, r, g, c)
        tip:AddLine("Click to see what to make next.", W.Color("textDim"))
        tip:Show()
    end)
    local function leave(self)
        paint(false)
        local tip = _G.GameTooltip
        if tip and tip:IsOwned(self) then tip:Hide() end
    end
    b:SetScript("OnLeave", leave)
    b:SetScript("OnHide", leave)
    b:SetScript("OnMouseDown", function() paint(true, true) end)
    b:SetScript("OnMouseUp", function(self) paint(self:IsMouseOver()) end)
    b:SetScript("OnClick", function()
        W.ReleaseKeyboard()
        folded = false
        Helper.Refresh()
    end)
    b.icon:Follow(b)
    b:Hide()
    if UI.ScaleWith then UI.ScaleWith(b) end
    return b
end

-- The round button that folds the open panel to the square.
local function buildFold()
    local W, L = ns.Widgets, ns.Theme.layout
    local b = W.PopButton(frame, "", "close", function()
        folded = true
        Helper.Refresh()
    end)
    b:SetWidth(L.popClose)
    b.across = W.Fill(b, "textDim", "ARTWORK")
    b.across:SetSize(SIGN, 2)
    b.across:SetPoint("CENTER", b, "CENTER", 0, 0)
    b:HookScript("OnEnter", function() W.VertexColor(b.across, "text") end)
    b:HookScript("OnLeave", function() W.VertexColor(b.across, "textDim") end)
    return b
end

local function build()
    local L, W = ns.Theme.layout, ns.Widgets
    frame = W.PopUp("ForeverCompendiumHelper")
    frame:SetWidth(L.helper)
    -- in front of the game's own windows: the profession window must never cover it
    frame:SetFrameStrata("HIGH")
    if UI.KeepInFront then UI.KeepInFront(frame) end    -- but the map may, after Show on map
    frame:SetToplevel(true)
    frame:SetClampedToScreen(true)
    frame:SetMovable(true)
    frame:SetDontSavePosition(true)
    frame:EnableMouse(true)
    frame:RegisterForDrag("LeftButton")
    frame:SetScript("OnDragStart", function(self)
        if ns.Option("locked") then return end
        self.dragging = true
        self:StartMoving()
    end)
    frame:SetScript("OnDragStop", function(self)
        self:StopMovingOrSizing()
        self.dragging = false
        savePosition()
    end)
    frame:Hide()
    if UI.ScaleWith then UI.ScaleWith(frame) end

    frame.picture = W.GlowIcon(frame, L.popIcon)
    frame.picture:Follow(frame.picture)
    -- the profession's name opens its page
    frame.title = words(frame, "story", "popTitle", "text", TITLE, { link = "text", over = "link" })
    frame.progress = W.Progress(frame)
    frame.far = W.Label(frame, "", "calm", "popSmall", "textDim")
    -- the cross folds the panel too: the square stays while the profession window is
    -- open, so that the panel is always one click away (owner's request)
    frame.close = W.PopButton(frame, "", "close", function()
        folded = true
        Helper.Refresh()
    end)
    frame.close.symbol = W.Symbol(frame.close, "close", 15, "textDim")
    frame.close.symbol:SetPoint("CENTER", frame.close, "CENTER", 0, 0)
    frame.close:SetWidth(L.popClose)
    frame.close:SetPoint("TOPRIGHT", frame, "TOPRIGHT", -EDGE, -EDGE)
    frame.fold = buildFold()
    frame.fold:SetPoint("RIGHT", frame.close, "LEFT", -ns.Theme.space.xs, 0)
    frame.pinMode = modeButton("Pinned recipe", false)
    frame.skillMode = modeButton("Raise my skill", true)
    frame.card = buildCard()
    frame.mats = buildMaterials()
    frame.after = buildAfter()
    square = buildSquare()
    frame.square = square
end

-- Drawing ----------------------------------------------------------------------------

-- Put something at x, y (down from the top) in what it is on. Most of it stays
-- where it was at a bag change.
local function put(region, parent, x, y)
    if region.putX == x and region.putY == y then return end
    region.putX, region.putY = x, y
    region:ClearAllPoints()
    region:SetPoint("TOPLEFT", parent, "TOPLEFT", x, -y)
end

-- Most of what is shown stays shown at a bag change, and most of the rest hidden.
local function show(region, on)
    if region:IsShown() ~= on then region:SetShown(on) end
end

-- An item's picture, or one of our painted ones: that of the profession for what
-- makes no item (an enchantment).
local function picture(icon, item, art)
    art = art or ns.Widgets.ProfessionArt(frame.view.skillLine)
    local key = item or art
    if icon.shows == key then return end
    icon.shows = key
    if item then icon:SetItem(item) else icon:SetPainted(art) end
end

local function one(text)
    return { { text = text } }
end

-- The words that go into this many rows: the full ones, or the short ones where those
-- take more and the short ones save a row. The answer is kept, so that a bag change
-- does not measure again.
local function fitting(w, parts, short, room, rows, height)
    local full = parts[1].text
    if not short then return parts end
    if w.full ~= full or w.short ~= short or w.room ~= room or w.most ~= rows then
        w.full, w.short, w.room, w.most = full, short, room, rows
        local high = w:Set(parts, room)
        w.cut = high > rows * height and w:Set(one(short), room) < high
    end
    return w.cut and one(short) or parts
end

-- Which profession, and how far. Returns the height so far.
local function drawHeading(view)
    local L, S = ns.Theme.layout, ns.Theme.space
    local left = EDGE + L.popIcon + GAP
    local name = frame.title:Set({ { text = view.name, page = "profession", id = view.skillLine } },
        L.helper - left - EDGE - 2 * L.popClose - S.xs - S.s)
    local high = math.max(L.popIcon, name + 3 + SMALL)
    picture(frame.picture, nil, ns.Widgets.ProfessionArt(view.skillLine))
    put(frame.picture, frame, EDGE, EDGE + math.floor((high - L.popIcon) / 2))
    put(frame.title, frame, left, EDGE - 1)
    local middle = EDGE + name + 3 + SMALL / 2
    if frame.far.middle ~= middle then
        frame.far.middle = middle
        frame.far:ClearAllPoints()
        frame.far:SetPoint("RIGHT", frame, "TOPRIGHT", -EDGE, -middle)
    end
    frame.far:SetText(view.far)
    frame.progress:SetWidth(L.helper - left - EDGE - GAP - math.ceil(ns.Widgets.TextWidth(frame.far)))
    put(frame.progress, frame, left, middle - L.progress / 2)
    frame.progress:Set(view.max > 0 and view.skill / view.max or 0)
    return EDGE + high
end

local function drawModes(view, y)
    local L = ns.Theme.layout
    show(frame.pinMode, view.pin ~= nil)
    show(frame.skillMode, view.pin ~= nil)
    if not view.pin then return y end
    frame.pinMode:MarkSelected(view.now.pinned and true or false)
    frame.skillMode:MarkSelected(not view.now.pinned)
    put(frame.pinMode, frame, EDGE, y + GAP)
    put(frame.skillMode, frame, L.helper - EDGE - frame.skillMode:GetWidth(), y + GAP)
    return y + GAP + L.popMode
end

-- The main button, as wide as the card; with a pin the plan beside it: half and
-- half, or the plan as narrow as its label, or under it when the main button's
-- label is that long. Returns the height with them. A button that is for later is a
-- quiet one, and while a batch is being made (`rest`) the main one is off.
local function drawButtons(card, now, y, rest)
    local W, S = ns.Widgets, ns.Theme.space
    local inner = card:GetWidth() - 2 * EDGE
    local main, plan, action = card.main, card.plan, now.action
    local later = action and action.later
    show(main, action ~= nil and not later)
    show(card.later, later and true or false)
    show(plan, now.pinned and true or false)
    if not action and not now.pinned then return y end
    y = y + 11
    if later then
        card.later:SetLabel(action.label)
        card.later:SetWidth(inner)
        put(card.later, card, EDGE, y)
        return y + card.later:GetHeight()
    end
    local pair, half = false, (inner - S.s) / 2
    local size = now.pinned and "popPair" or "popButton"
    if action then
        if main.size ~= size then
            main.size = size
            W.Font(main.label, "calmStrong", size)
        end
        main:SetLabel(rest and "Making " .. making.count or action.label)
        main:SetEnabled(not rest)
        put(main, card, EDGE, y)
    end
    if action and now.pinned then
        local want = W.TextWidth(main.label) + 2 * S.s
        local narrow = math.ceil(W.TextWidth(plan.label)) + 2 * S.m
        local width = want <= half and half or inner - S.s - narrow
        pair = want <= width
        if pair then
            local high = main:Fit(width)
            plan:SetWidth(inner - S.s - width)
            put(plan, card, EDGE + width + S.s, y)
            return y + high
        end
    end
    if action then y = y + main:Fit(inner) + (now.pinned and S.s or 0) end
    if now.pinned then
        plan:SetWidth(inner)
        put(plan, card, EDGE, y)
        y = y + plan:GetHeight()
    end
    return y
end

-- The card for now; returns its height, and how much of that is the line under the
-- button.
local function drawCard(now)
    local L, S = ns.Theme.layout, ns.Theme.space
    local card = frame.card
    local inner, left = card:GetWidth() - 2 * EDGE, EDGE + L.nowIcon + S.m
    local room = card:GetWidth() - left - EDGE
    picture(card.picture, now.item, now.art)
    local lead = card.lead:Set(one(now.lead), room)
    local title = card.title:Set({ { text = now.title, page = now.page, id = now.id } }, room)
    local high = math.max(L.nowIcon, lead + title)
    put(card.picture, card, EDGE, EDGE + math.floor((high - L.nowIcon) / 2))
    local top = EDGE - 1 + math.floor((high - lead - title) / 2)
    put(card.lead, card, left, top)
    put(card.title, card, left, top + lead)
    local y = EDGE + high

    -- what a craft gives: a star in the recipe's colour, and the same in words
    show(card.star, now.gain ~= nil)
    show(card.gain, now.gain ~= nil)
    if now.gain then
        card.star:Set(now.colour)
        put(card.star, card, EDGE, y + 10)
        put(card.gain, card, EDGE + 24, y + 9)
        y = y + 9 + card.gain:Set(fitting(card.gain, one(now.gain), now.gainShort, inner - 24, 1, BODY), inner - 24)
    end
    local lines = now.lines or {}
    for i = 1, math.max(#lines, #card.lines) do
        local line = card.lines[i]
        if lines[i] and not line then
            line = words(card, "calm", "popBody", "text", BODY, { underline = "btnBorderHover" })
            card.lines[i] = line
        end
        show(line, lines[i] ~= nil)
        if lines[i] then
            y = y + (i == 1 and 9 or S.xs)
            put(line, card, EDGE, y)
            y = y + line:Set(lines[i], inner)
        end
    end
    y = drawButtons(card, now, y, resting(now))
    local why = 0
    if now.why then
        put(card.why, card, EDGE, y + 7)
        why = 7 + card.why:Set(one(now.why), inner)
    end
    return y + why + EDGE, why
end

-- One material: its words, and how high it is with them. A name that would take more
-- than two rows beside the tag gets the whole width, and the tag a row under it.
local function fillRow(row, d)
    local L, S = ns.Theme.layout, ns.Theme.space
    local have = d.short <= 0
    row.tag:Set(d.short)
    show(row.star, have)
    show(row.count, have)
    if have then row.count:SetText(d.have .. " of " .. d.need) end
    local right = have and L.star + S.xs + math.ceil(ns.Widgets.TextWidth(row.count)) or row.tag:GetWidth()
    local text = frame.mats:GetWidth() - 2 * LIST - L.matIcon - GAP
    local beside, tag = text - right - GAP, have and BODY or L.needTagSmall
    local key = ns.Recipes.ItemName(d.item) .. ":" .. beside
    if row.key ~= key then
        row.key, row.under = key, row.item:Set(d.item, beside) > 2 * BODY
    end
    row.nameHigh = row.item:Set(d.item, row.under and text or beside)
    row.first = row.under and row.nameHigh + 2 + tag or math.max(row.nameHigh, tag)       -- the name, and what is missing
    row.howHigh = row.how:Set(d.how, text)
end

-- How high a row is, with or without where to get it.
local function rowHigh(row, brief)
    return math.max(ns.Theme.layout.matIcon, row.first + (brief and 0 or row.howHigh))
end

local function showRow(row, on, brief)
    show(row.item, on)
    show(row.how, on and not brief)
    if on then return end
    show(row.tag, false)
    show(row.star, false)
    show(row.count, false)
end

local function putRow(row, y, brief)
    local L, mats = ns.Theme.layout, frame.mats
    local high, left = rowHigh(row, brief), LIST + L.matIcon + GAP
    local top = math.floor((high - row.first - (brief and 0 or row.howHigh)) / 2)     -- less text than picture
    put(row.item, mats, LIST, y)
    row.item:Spread(high, top + (row.under and 0 or math.floor((row.first - row.nameHigh) / 2)))
    put(row.how, mats, left, y + top + row.first)
    -- the tag, or the count: at the right of the name, or under it
    local from = row.under and row.nameHigh + 2 or 0
    local middle = y + top + (from + row.first) / 2
    if row.putAt == middle and row.putUnder == row.under then return end
    row.putAt, row.putUnder = middle, row.under
    for region, star in pairs({ [row.tag] = 0, [row.count] = L.star + ns.Theme.space.xs }) do
        region:ClearAllPoints()
        if row.under then
            region:SetPoint("LEFT", mats, "TOPLEFT", left + star, -middle)
        else
            region:SetPoint("RIGHT", mats, "TOPRIGHT", -LIST, -middle)
        end
    end
end

-- Which of the materials are shown when only `count` fit: what is ready is needed
-- least, then the last ones.
local function chosen(details, count)
    local picked, left = {}, #details
    for i = 1, #details do picked[i] = true end
    for _, ready in ipairs({ true, false }) do
        for i = #details, 1, -1 do
            if left > count and picked[i] and (details[i].short <= 0) == ready then
                picked[i], left = false, left - 1
            end
        end
    end
    return picked
end

-- The height of the materials with this many shown; with `lay` they are put there
-- too. `lean` is what they do without: 1 the total, 2 where to get them as well.
local function materials(view, count, lean, lay)
    local mats, details = frame.mats, view.details
    local picked = chosen(details, count)
    local total, brief = lean < 1 and view.total or nil, lean > 1
    local y = LIST - 2 + 26
    for i = 1, math.max(#details, lay and #mats.rows or 0) do
        local row = mats.rows[i]
        if lay then showRow(row, picked[i] or false, brief) end
        if picked[i] then
            if lay then putRow(row, y + 9, brief) end
            y = y + 9 + rowHigh(row, brief)
        end
    end
    local hidden = #details - count
    if lay then show(mats.more, hidden > 0) end
    if hidden > 0 then
        if lay then
            local words = count > 0 and MORE or NONE_SHOWN[hidden] or NONE_SHOWN[2]
            mats.more:Set({ { text = string.format(words, hidden), page = "recipe", id = view.now.spell } },
                mats:GetWidth() - 2 * LIST)
            put(mats.more, mats, LIST, y + 9)
        end
        y = y + 9 + BODY
    end
    if lay then
        for _, region in ipairs({ mats.rule, mats.coin, mats.total }) do show(region, total ~= nil) end
    end
    if total then
        local high = mats.total:Set(one(total), mats:GetWidth() - 2 * LIST - 26)
        if lay then
            put(mats.rule, mats, LIST, y + 9)
            mats.rule:SetWidth(mats:GetWidth() - 2 * LIST)
            put(mats.coin, mats, LIST, y + 18)
            put(mats.total, mats, LIST + 26, y + 18)
        end
        y = y + 18 + high
    end
    return y + LIST - 1
end

-- What comes after; returns its height, or nil when there is nothing to say. The
-- whole path is one click away wherever there is a path.
local function fillAfter(view)
    local L, after = ns.Theme.layout, frame.after
    local step, kind = view["next"], view.now.kind
    if view.now.pinned or kind == "gather" or kind == "done" then return nil end
    after.full:SetLabel(view.path.label)
    for _, region in ipairs({ after.picture, after.name }) do show(region, step ~= nil) end
    show(after.sub, step ~= nil and step.sub ~= nil)
    local high = L.popClose
    if step then
        local left = 4 + L.nextIcon + GAP
        local room = after:GetWidth() - left - GAP - after.full:GetWidth() - 4
        picture(after.picture, step.item, step.art)
        local name = after.name:Set(step.parts, room)
        local sub = 0
        if step.sub then      -- three rows in all
            local rows = math.max(1, 3 - math.floor(name / BODY + 0.5))
            sub = after.sub:Set(fitting(after.sub, one(step.sub), step.brief, room, rows, SMALL), room)
        end
        high = math.max(L.nextIcon, name + sub)
        put(after.picture, after, 4, math.floor((high - L.nextIcon) / 2))
        put(after.name, after, left, math.floor((high - name - sub) / 2))
        put(after.sub, after, left, math.floor((high - name - sub) / 2) + name)
    end
    after:SetHeight(high)
    return high
end

-- What to leave out so that the panel fits: the best plan there is room for. First
-- fewer materials (one that is missing is still named), then what comes after, then
-- the total. When that is not enough the panel moves up, as little as it has to; and
-- on a screen that is too low for that too, it does without where to get the material,
-- then without the line under the button, and last without any material. `top` is where the card ends, `why` how high
-- that line is, `after` the height of what comes after or nil.
local function plan(view, top, why, after)
    local details, spot = view.details, findSpot()
    local all, least = #details, 0
    for i = 1, all do
        if details[i].short > 0 then least = 1 end
    end
    local function try(room, count, with, lean)
        local high = all > 0 and materials(view, count, lean) or 0
        local card = lean > 2 and top - why or top
        local whole = card + (high > 0 and GAP + high or 0) + (with and GAP + with or 0) + EDGE
        if room and whole > room then return nil end
        return { count = count, high = high, after = with, lean = lean, top = card, whole = whole, spot = spot }
    end
    for _, with in ipairs(after and { after, false } or { false }) do
        for count = all, least, -1 do
            local found = try(spot.room, count, with, 0)
            if found then return found end
        end
    end
    return try(spot.room, least, false, 1) or try(spot.most, least, false, 0) or try(spot.most, least, false, 1)
        or try(spot.most, least, false, 2) or try(spot.most, least, false, 3) or try(nil, 0, false, 3)
end

-- Folded: which profession, as a picture.
local function drawSquare(view)
    frame.view = view
    square.words = view.name .. "  \194\183  " .. view.far
    picture(square.icon, nil, ns.Widgets.ProfessionArt(view.skillLine))
    placeSquare()
end

local function draw(view)
    frame.view = view
    local card, mats, details = frame.card, frame.mats, view.details
    local start = drawModes(view, drawHeading(view)) + GAP
    local high, why = drawCard(view.now)
    mats.ready:SetText(view.readyText)
    for i = 1, #details do
        mats.rows[i] = mats.rows[i] or buildRow(mats)
        fillRow(mats.rows[i], details[i])
    end
    local best = plan(view, start + high, why, fillAfter(view))

    put(card, frame, EDGE, start)
    card:SetHeight(best.top - start)
    show(card.why, why > 0 and best.lean < 3)
    local top = best.top
    show(mats, #details > 0)
    if #details > 0 then
        mats:SetHeight(best.high)
        materials(view, best.count, best.lean, true)
        put(mats, frame, EDGE, top + GAP)
        top = top + GAP + best.high
    end
    show(frame.after, best.after and true or false)
    if best.after then put(frame.after, frame, EDGE, top + GAP) end
    frame:SetHeight(best.whole)
    place(best.spot)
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
    if making then making.stopped, making.at = true, GetTime() end
    ns.Game.StopCraft()
end

-- Showing ------------------------------------------------------------------------------

local function wanted()
    return ns.DB().helper and ns.State.Get().openProfession ~= nil
        and not (ns.Option("fightHide") and ns.Game.InCombat())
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
    if folded then
        frame:Hide()
        drawSquare(view)
        show(square, true)
        return
    end
    square:Hide()
    draw(view)
    -- in front when it appears, and left where it is after that: a bag update
    -- must not put it back on top of the window the player is reading
    if frame:IsShown() then return end
    frame:Show()
    frame:Raise()
end

function Helper.Refresh()
    if busy then return end
    busy = true
    local ok, err = pcall(refresh)
    busy = false
    if not ok then
        Helper.Hide()
        ns.ReportOnce("helper|" .. tostring(err),
            "Forever Compendium: error drawing the profession helper: " .. tostring(err))
    end
end

function Helper.Hide()
    if frame then frame:Hide() end
    if square then square:Hide() end
end

ns.State.OnChange(Helper.Refresh)

ns.On("TRADE_SKILL_SHOW", function()
    if ns.Option("helperOpen") then folded = false end
    -- the state notices the open window a moment later; drawing again then
    -- also catches a window closed and reopened within that moment
    C_Timer.After(STATE_DELAY, Helper.Refresh)
end)

ns.On("TRADE_SKILL_CLOSE", function()
    crafting, making = nil, nil
    skillMode, folded = false, true
    Helper.Hide()
end)

-- Bag counts and known recipes are not part of the state's change check:
-- redraw the open panel when the bags change (the path is cached, so only the
-- counts are new) or a recipe is learned (the path's key holds the known set).
local function redrawIfShown()
    if frame and (frame:IsShown() or square:IsShown()) then Helper.Refresh() end
end
ns.On("BAG_UPDATE_DELAYED", redrawIfShown)
ns.On("NEW_RECIPE_LEARNED", redrawIfShown)

-- New auction prices (a finished scan) can make another recipe the cheapest:
-- the paths are worked out again, and the open panel and profession page show it.
local pricesPending = false
local function pricesChanged()
    ns.ProfessionView.NewPrices()
    if pricesPending then return end
    pricesPending = true
    C_Timer.After(PRICE_DELAY, function()
        pricesPending = false
        redrawIfShown()
        if ns.Nav.Current() == "profession" then ns.Guarded("new prices", UI.Refresh) end
    end)
end
ns.On("PLAYER_LOGIN", function() ns.Prices.Watch(pricesChanged) end)
