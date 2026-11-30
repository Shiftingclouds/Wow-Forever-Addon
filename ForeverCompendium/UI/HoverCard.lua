local ADDON, ns = ...

-- The hover card: a small panel beside an item's icon or name saying how many
-- the character has and where the item comes from. It never takes the mouse
-- (the player clicks the item, not the card), it sits to the right of the
-- item, or to its left when there is no room, and it is kept on screen.
local UI = ns.UI or {}
ns.UI = UI
local Card = {}
UI.HoverCard = Card

local MORE = "+%d more: click to see all"

local frame, owner

local function line(fontName, sizeName, colorName)
    local fs = frame:CreateFontString(nil, "OVERLAY")
    ns.Widgets.Font(fs, fontName, sizeName)
    ns.Widgets.TextColor(fs, colorName)
    fs:SetJustifyH("LEFT")
    fs:SetWordWrap(false)
    return fs
end

local function build()
    frame = CreateFrame("Frame", "ForeverCompendiumHoverCard", UIParent)
    frame.shape = ns.Widgets.Rounded(frame, "window", "bg")   -- solid, so it reads over anything
    frame:SetFrameStrata("TOOLTIP")
    frame:EnableMouse(false)
    frame:SetClampedToScreen(true)
    frame:Hide()
    frame.texts = {}   -- reused font strings, one per line, in order
    Card.frame = frame
    if ns.UI.ScaleWith then ns.UI.ScaleWith(frame) end
end

-- The i-th line, built the first time it is needed.
local STYLE = {
    title = { "body", "body", "text" },
    dim = { "body", "small", "textDim" },
    body = { "body", "body", "text" },
}

local function setLine(i, style, text)
    local fs = frame.texts[i]
    if not fs then
        fs = line("body", "body", "text")
        frame.texts[i] = fs
    end
    local s = STYLE[style]
    ns.Widgets.Font(fs, s[1], s[2])
    ns.Widgets.TextColor(fs, s[3])
    fs:SetText(text)
    fs:Show()
    return fs
end

local function place(anchor, width)
    local gap = ns.Theme.space.s
    frame:ClearAllPoints()
    local right = anchor:GetRight()
    local scale = anchor:GetEffectiveScale() / UIParent:GetEffectiveScale()
    if right and right * scale + gap + width > UIParent:GetWidth() then
        frame:SetPoint("TOPRIGHT", anchor, "TOPLEFT", -gap, 0)
    else
        frame:SetPoint("TOPLEFT", anchor, "TOPRIGHT", gap, 0)
    end
end

-- The game's own tooltip for the item (its stats and description), under our
-- card. The game knows these; nothing is copied into the addon.
local function showGameTooltip(itemID)
    local tip = _G.GameTooltip
    if type(tip) ~= "table" or not tip.SetItemByID then return end
    pcall(function()
        tip:SetOwner(frame, "ANCHOR_NONE")
        tip:ClearAllPoints()
        tip:SetPoint("TOPLEFT", frame, "BOTTOMLEFT", 0, -ns.Theme.space.xs)
        tip:SetItemByID(itemID)
        tip:Show()
    end)
end

-- Hide the game's tooltip, but only while it is still ours.
local function hideGameTooltip()
    local tip = _G.GameTooltip
    if type(tip) ~= "table" or not frame then return end
    pcall(function()
        if tip:IsOwned(frame) then tip:Hide() end
    end)
end

function Card.Show(anchor, itemID)
    if not frame then build() end
    local T = ns.Theme
    local pad, lineHeight = T.space.s, T.layout.line
    local view = ns.EntityView.Hover(itemID, ns.State.Get())
    local n = 0
    local function add(style, text)
        n = n + 1
        return setLine(n, style, text)
    end
    add("title", view.title)
    add("dim", view.haveText)
    for i = 1, #view.lines do add("body", view.lines[i]) end
    if view.more > 0 then add("dim", string.format(MORE, view.more)) end
    for i = n + 1, #frame.texts do frame.texts[i]:Hide() end

    local width = 0
    for i = 1, n do width = math.max(width, ns.Widgets.TextWidth(frame.texts[i])) end
    width = math.min(math.ceil(width) + 1 + 2 * pad, T.layout.hoverCard)
    for i = 1, n do
        local fs = frame.texts[i]
        fs:ClearAllPoints()
        fs:SetPoint("TOPLEFT", frame, "TOPLEFT", pad, -pad - (i - 1) * lineHeight)
        fs:SetPoint("RIGHT", frame, "RIGHT", -pad, 0)
    end
    frame:SetSize(width, 2 * pad + n * lineHeight)
    place(anchor, width)
    owner = anchor
    frame:Show()
    showGameTooltip(itemID)
end

function Card.Hide()
    owner = nil
    hideGameTooltip()
    if frame then frame:Hide() end
end

-- The frame the card is shown beside, or nil.
function Card.Owner()
    return owner
end
