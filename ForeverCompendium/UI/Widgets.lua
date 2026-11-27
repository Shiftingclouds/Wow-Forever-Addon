local ADDON, ns = ...

-- Small building blocks every page uses. Flat panels and 1-pixel borders;
-- every colour, size and font comes from ns.Theme.
local Widgets = {}
ns.Widgets = Widgets

function Widgets.Color(name)
    local c = ns.Theme.color[name]
    return c[1], c[2], c[3], c[4]
end

-- Fill a BackdropTemplate frame with a theme colour and a 1-pixel border.
function Widgets.Backdrop(frame, colorName, borderName)
    local flat = ns.Theme.texture.flat
    frame:SetBackdrop({ bgFile = flat, edgeFile = flat, edgeSize = ns.Theme.layout.border })
    frame:SetBackdropColor(Widgets.Color(colorName or "panel"))
    frame:SetBackdropBorderColor(Widgets.Color(borderName or "border"))
end

-- A flat texture in a theme colour.
function Widgets.Fill(frame, colorName, layer)
    local tex = frame:CreateTexture(nil, layer or "BACKGROUND")
    tex:SetTexture(ns.Theme.texture.flat)
    tex:SetVertexColor(Widgets.Color(colorName))
    return tex
end

function Widgets.Font(fontString, fontName, sizeName)
    fontString:SetFont(ns.Theme.font[fontName], ns.Theme.size[sizeName], "")
end

function Widgets.Panel(parent, colorName)
    local frame = CreateFrame("Frame", nil, parent, "BackdropTemplate")
    Widgets.Backdrop(frame, colorName or "panel")
    return frame
end

local function label(parent, text, fontName, sizeName, colorName)
    local fs = parent:CreateFontString(nil, "OVERLAY")
    Widgets.Font(fs, fontName, sizeName)
    fs:SetTextColor(Widgets.Color(colorName))
    fs:SetJustifyH("LEFT")
    fs:SetText(text or "")
    return fs
end

function Widgets.Heading(parent, text)
    return label(parent, text, "heading", "heading", "text")
end

function Widgets.Text(parent, text, dim)
    return label(parent, text, "body", "body", dim and "textDim" or "text")
end

-- The full width of a font string's text, not cut to the region it is drawn in.
function Widgets.TextWidth(fontString)
    if fontString.GetUnboundedStringWidth then return fontString:GetUnboundedStringWidth() end
    return fontString:GetStringWidth()
end

-- A flat button with a text label. Methods: SetLabel(text), MarkSelected(on).
-- The label is anchored at one point only, so its width never depends on the
-- button's; the button is sized from the label (at least b.minWidth).
local function makeButton(parent, text, onClick, sizeName, colorName)
    local space = ns.Theme.space
    local b = CreateFrame("Button", nil, parent, "BackdropTemplate")
    b.colorName = colorName
    Widgets.Backdrop(b, colorName)
    b:SetHeight(ns.Theme.layout.button)
    b:RegisterForClicks("LeftButtonUp")
    b.label = label(b, "", "body", sizeName, "text")
    b.label:SetPoint("CENTER", b, "CENTER", 0, 0)
    b.label:SetJustifyH("CENTER")

    function b:SetLabel(newText)
        self.label:SetText(newText or "")
        local width = Widgets.TextWidth(self.label) + 2 * space.s + 2 * space.xs
        self:SetWidth(math.max(width, self.minWidth or 0))
    end

    function b:MarkSelected(on)
        self.selected = on and true or false
        self:SetBackdropBorderColor(Widgets.Color(on and "accent" or "border"))
        self.label:SetTextColor(Widgets.Color(on and "accent" or "text"))
    end

    b:SetScript("OnEnter", function(self)
        self:SetBackdropColor(Widgets.Color("panelAlt"))
        self:SetBackdropBorderColor(Widgets.Color("accent"))
    end)
    b:SetScript("OnLeave", function(self)
        self:SetBackdropColor(Widgets.Color(self.colorName))
        self:SetBackdropBorderColor(Widgets.Color(self.selected and "accent" or "border"))
    end)
    b:SetScript("OnClick", function(self, mouse)
        if onClick then onClick(self, mouse) end
    end)
    b:SetLabel(text)
    return b
end

function Widgets.Button(parent, text, onClick)
    return makeButton(parent, text, onClick, "body", "panel")
end

function Widgets.Chip(parent, text, onClick)
    return makeButton(parent, text, onClick, "small", "panelAlt")
end

-- Item icons: a blank square until the game has the item, then its icon.
local waiting = {}   -- itemID -> { [iconFrame] = true }

local function iconOf(itemID)
    if not (C_Item and C_Item.GetItemIconByID) then return nil end
    local ok, icon = pcall(C_Item.GetItemIconByID, itemID)
    if ok then return icon end
    return nil
end

local function fill(frame)
    local icon = frame.itemID and iconOf(frame.itemID)
    if icon then
        frame.texture:SetTexture(icon)
        frame.texture:Show()
        frame.blank:Hide()
        return true
    end
    frame.texture:Hide()
    frame.blank:Show()
    return false
end

local function setItem(frame, itemID)
    frame.itemID = itemID
    if itemID == nil or fill(frame) then return end
    local list = waiting[itemID]
    if not list then
        list = setmetatable({}, { __mode = "k" })
        waiting[itemID] = list
    end
    list[frame] = true
    if C_Item and C_Item.RequestLoadItemDataByID then
        pcall(C_Item.RequestLoadItemDataByID, itemID)
    end
end

local function itemArrived(itemID)
    local list = itemID and waiting[itemID]
    if not list then return end
    waiting[itemID] = nil
    for frame in pairs(list) do
        if frame.itemID == itemID then fill(frame) end
    end
end
ns.On("GET_ITEM_INFO_RECEIVED", itemArrived)
ns.On("ITEM_DATA_LOAD_RESULT", itemArrived)

function Widgets.Icon(parent, itemID)
    local frame = CreateFrame("Frame", nil, parent)
    local size = ns.Theme.layout.icon
    frame:SetSize(size, size)
    frame.blank = Widgets.Fill(frame, "panelAlt", "BACKGROUND")
    frame.blank:SetAllPoints(frame)
    frame.texture = frame:CreateTexture(nil, "ARTWORK")
    frame.texture:SetAllPoints(frame)
    frame.SetItem = setItem
    frame:SetItem(itemID)
    return frame
end
