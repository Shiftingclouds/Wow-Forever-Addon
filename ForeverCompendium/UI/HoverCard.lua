local ADDON, ns = ...

-- The hover card: a small panel beside an item's icon or name saying how many
-- the character has and where the item comes from (HelperView.Hover). It never
-- takes the mouse (the player clicks the item, not the card), it sits to the
-- right of the item, or to its left when there is no room, and it is kept on
-- screen.
local UI = ns.UI or {}
ns.UI = UI
local Card = {}
UI.HoverCard = Card

-- From the outline to what is inside it, at the sides and at the top; the height
-- of a row of each size of letters.
local SIDE, TOP = 13, 11
local SMALL, BODY, NAME = 18, 20, 22
local MINI = 20          -- the picture beside a place

local frame, owner

local function words(fontName, sizeName, color, height, balance)
    return ns.Widgets.Words(frame, { font = fontName, size = sizeName, color = color, link = "link",
        height = height, balance = balance })
end

local function build()
    local W = ns.Widgets
    frame = W.PopUp("ForeverCompendiumHoverCard")
    frame:SetWidth(ns.Theme.layout.hoverCard)
    frame:SetFrameStrata("TOOLTIP")
    frame:EnableMouse(false)
    frame:SetClampedToScreen(true)
    frame:Hide()
    frame.icon = W.GlowIcon(frame, ns.Theme.layout.cardIcon)
    frame.title = words("story", "popItem", "text", NAME, true)
    frame.have = words("calm", "popSmall", "textDim", SMALL)
    frame.level = W.Label(frame, "At your level", "calm", "popSmall", "textDim")
    frame.grade = W.Grade(frame, true)
    frame.grade:SetPoint("LEFT", frame.level, "RIGHT", ns.Theme.space.s, 0)
    frame.advice = words("calmStrong", "popBody", "accent", BODY)
    frame.rows = {}      -- reused, one per place, in order
    frame.more = words("calm", "popSmall", "textDim", SMALL)
    Card.frame = frame
    if UI.ScaleWith then UI.ScaleWith(frame) end
end

local function put(region, x, y)
    region:ClearAllPoints()
    region:SetPoint("TOPLEFT", frame, "TOPLEFT", x, -y)
end

local function place(anchor, width)
    local gap = ns.Theme.space.s
    frame:ClearAllPoints()
    -- compared in the screen's own units: the item and the card each have a scale
    local right = anchor:GetRight()
    local scale = anchor:GetEffectiveScale() / UIParent:GetEffectiveScale()
    if right and right * scale + (gap + width) * frame:GetScale() > UIParent:GetWidth() then
        frame:SetPoint("TOPRIGHT", anchor, "TOPLEFT", -gap, 0)
    else
        frame:SetPoint("TOPLEFT", anchor, "TOPRIGHT", gap, 0)
    end
end

-- The game's own tooltip for the item (its stats and description), under our
-- card. The game knows these; nothing is copied into the addon.
-- With the card switched off it hangs from what the mouse is on.
local tipOwner
local function showGameTooltip(itemID, anchor)
    local tip = _G.GameTooltip
    if type(tip) ~= "table" or not tip.SetItemByID or not ns.Option("gameTip") then return end
    tipOwner = anchor or frame
    pcall(function()
        tip:SetOwner(tipOwner, anchor and "ANCHOR_RIGHT" or "ANCHOR_NONE")
        if not anchor then
            tip:ClearAllPoints()
            tip:SetPoint("TOPLEFT", frame, "BOTTOMLEFT", 0, -ns.Theme.space.xs)
        end
        tip:SetItemByID(itemID)
        tip:Show()
    end)
end

-- Hide the game's tooltip, but only while it is still ours.
local function hideGameTooltip()
    local tip = _G.GameTooltip
    if type(tip) ~= "table" or not tipOwner then return end
    pcall(function()
        if tip:IsOwned(tipOwner) then tip:Hide() end
    end)
end

function Card.Show(anchor, itemID)
    if not ns.Option("itemCard") then
        owner = anchor
        showGameTooltip(itemID, anchor)
        return
    end
    if not frame then build() end
    local W, L, gap = ns.Widgets, ns.Theme.layout, ns.Theme.space.s + 2
    local view = ns.HelperView.Hover(itemID, ns.State.Get())
    local inner = L.hoverCard - 2 * SIDE

    -- the picture, and beside it the name and how many there are
    local left = SIDE + L.cardIcon + gap
    if frame.icon.itemID ~= itemID then frame.icon:SetItem(itemID) end
    local name = frame.title:Set({ { text = view.title } }, L.hoverCard - left - SIDE)
    local have = frame.have:Set({ { text = view.have } }, L.hoverCard - left - SIDE)
    local high = math.max(L.cardIcon, name + have)
    put(frame.icon, SIDE, TOP + math.floor((high - L.cardIcon) / 2))
    local top = TOP + math.floor((high - name - have) / 2)
    put(frame.title, left, top)
    put(frame.have, left, top + name)

    local y = TOP + high + 10
    frame.level:SetShown(view.grade ~= nil)
    frame.grade:Set(view.grade, view.lack)
    if view.grade then
        put(frame.level, SIDE, y)
        y = y + BODY + ns.Theme.space.xs + 2
    end
    -- for what the player has, or should wear: "vendor it" is no help beside something still to be found
    local advice, has = ns.Option("cardAdvice") and ns.Verdict.For(itemID), ns.Counts.Have(itemID)
    if advice and advice.kind ~= "wear" and has.bags + has.bank == 0 then advice = nil end
    frame.advice:SetShown(advice and true or false)
    if advice then
        put(frame.advice, SIDE, y)
        y = y + frame.advice:Set({ { text = advice.text } }, inner) + ns.Theme.space.xs + 2
    end
    for i = 1, math.max(#view.rows, #frame.rows) do
        local row, source = frame.rows[i], view.rows[i]
        if source and not row then
            row = { art = W.Symbol(frame, "item", MINI, "textDim"), text = words("calm", "popBody", "text", BODY) }
            frame.rows[i] = row
        end
        row.art:SetShown(source ~= nil)
        row.text:SetShown(source ~= nil)
        if source then
            row.art:SetPainted(source.art or W.ProfessionArt(source.skillLine))
            put(row.art, SIDE, y)
            put(row.text, SIDE + MINI + 6, y)
            y = y + row.text:Set({ { text = source.text } }, inner - MINI - 6) + ns.Theme.space.xs
        end
    end
    y = y - ns.Theme.space.xs
    frame.more:SetShown(view.more ~= nil)
    if view.more then
        put(frame.more, SIDE, y + 7)
        y = y + 7 + frame.more:Set({ { text = view.more } }, inner)
    end
    frame:SetHeight(y + TOP)
    place(anchor, L.hoverCard)
    owner = anchor
    frame:Show()
    showGameTooltip(itemID)
end

function Card.Hide()
    owner = nil
    hideGameTooltip()
    if frame then frame:Hide() end
end

function Card.Shown() return frame ~= nil and frame:IsShown() end

-- The frame the card is shown beside, or nil.
function Card.Owner()
    return owner
end
