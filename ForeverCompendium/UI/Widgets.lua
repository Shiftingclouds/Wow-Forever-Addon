local ADDON, ns = ...

-- Small building blocks every page uses. The look is "black glass": rounded
-- shapes on solid black, drawn from a few small images that stretch without
-- distorting their corners. Every colour, size, font and image comes from
-- ns.Theme.
local Widgets = {}
ns.Widgets = Widgets

function Widgets.Color(name)
    local c = ns.Theme.color[name]
    return c[1], c[2], c[3], c[4]
end

-- Painting ------------------------------------------------------------------------

-- Every colour is set through one of the three painters below, by the
-- colour's name. The name is remembered with the text, image or line, so a
-- change of theme can paint everything again in the new theme's colours,
-- whatever state it is in (a button under the mouse stays a hovered button).
-- Never set a colour directly: it would keep the old theme's colour.
local painted = setmetatable({}, { __mode = "k" })   -- region -> { painter, colour name }

local function remember(region, painter, name)
    local rec = painted[region]
    if not rec then
        rec = {}
        painted[region] = rec
    end
    rec[1], rec[2] = painter, name
end

function Widgets.TextColor(region, name)
    remember(region, Widgets.TextColor, name)
    region:SetTextColor(Widgets.Color(name))
end

function Widgets.VertexColor(region, name)
    remember(region, Widgets.VertexColor, name)
    region:SetVertexColor(Widgets.Color(name))
end

function Widgets.LineColor(region, name)
    remember(region, Widgets.LineColor, name)
    region:SetColorTexture(Widgets.Color(name))
end

-- Things that draw with colour numbers of their own (the dots on the dungeon
-- map) ask to be told when the theme changes.
local repainters = {}
function Widgets.OnRepaint(fn)
    repainters[#repainters + 1] = fn
end

function Widgets.Repaint()
    local list = {}
    for region, rec in pairs(painted) do list[#list + 1] = { region, rec[1], rec[2] } end
    for i = 1, #list do list[i][2](list[i][1], list[i][3]) end
    for i = 1, #repainters do ns.Guarded("repaint", repainters[i]) end
end

-- Change theme now: the colours, everything already on screen, and the saved
-- setting. Returns the id of the theme in use (Black Glass for an unknown one).
function Widgets.SetTheme(id)
    local applied = ns.Themes.Apply(id)
    ns.DB().theme = applied
    Widgets.Repaint()
    return applied
end

-- Use the theme saved in the settings, if it is not the one in use.
function Widgets.UseSavedTheme()
    local want = ns.DB().theme
    if want ~= nil and want ~= ns.Theme.current then Widgets.SetTheme(want) end
end
-- the saved settings are there by login
ns.On("PLAYER_LOGIN", Widgets.UseSavedTheme)

-- Rounded shapes -----------------------------------------------------------------

-- Load an image as a nine-slice texture: `margin` pixels of each corner keep
-- their size, the rest stretches. False when the client cannot do that or the
-- image does not load; the caller then draws square corners instead.
local function sliced(tex, path, margin)
    if not tex.SetTextureSliceMargins then return false end
    if tex:SetTexture(path) == false then return false end
    tex:SetTextureSliceMargins(margin, margin, margin, margin)
    return true
end

local function unslice(tex)
    if tex.ClearTextureSlice then tex:ClearTextureSlice() end
    tex:SetTexture(ns.Theme.texture.flat)
end

-- One-pixel lines along a frame's edges, for when the outline image is not
-- there; `open` names a side to leave out.
local function flatEdges(frame, open, inset)
    local flat, px = ns.Theme.texture.flat, ns.Theme.layout.border
    local edges = {}
    for _, side in ipairs({ "top", "bottom", "left", "right" }) do
        if side ~= open then
            local e = frame:CreateTexture(nil, "BORDER")
            e:SetTexture(flat)
            if side == "top" or side == "bottom" then
                local at = side == "top" and "TOP" or "BOTTOM"
                local y = side == "top" and -inset or 0
                e:SetPoint(at .. "LEFT", frame, at .. "LEFT", 0, y)
                e:SetPoint(at .. "RIGHT", frame, at .. "RIGHT", 0, y)
                e:SetHeight(px)
            else
                local at = side == "left" and "LEFT" or "RIGHT"
                e:SetPoint("TOP" .. at, frame, "TOP" .. at, 0, -inset)
                e:SetPoint("BOTTOM" .. at, frame, "BOTTOM" .. at, 0, 0)
                e:SetWidth(px)
            end
            edges[side] = e
        end
    end
    return edges
end

local BACKING_INSET = 4   -- inside the curve of an 11-pixel corner

local Shape = {}
Shape.__index = Shape

-- Tint the fill and the outline with theme colours; nil leaves one as it is.
-- An outline with its own colours (the window rim) keeps them: only the
-- theme's "rim" tint is laid over it, when the shape is made.
function Shape:Color(fillName, lineName)
    if fillName then
        Widgets.VertexColor(self.fill, fillName)
        if self.backing then Widgets.VertexColor(self.backing, fillName) end
    end
    if lineName and not self.plain then
        if self.line then Widgets.VertexColor(self.line, lineName) end
        if self.edges then
            for _, e in pairs(self.edges) do Widgets.VertexColor(e, lineName) end
        end
    end
end

function Shape:SetShown(on)
    self.fill:SetShown(on)
    if self.backing then self.backing:SetShown(on) end
    if self.line then self.line:SetShown(on) end
    if self.edges then
        for _, e in pairs(self.edges) do e:SetShown(on) end
    end
end

-- Draw one of Theme.shape on a frame, behind its content: a fill in
-- fillName and, when lineName is given (or the shape has its own outline),
-- an outline. Returns the shape: shape:Color(fillName, lineName),
-- shape:SetShown(on); shape.rounded is false when it fell back to square
-- corners (shape.edges are its one-pixel lines then). topInset starts the
-- shape that many pixels below the top of the frame.
function Widgets.Rounded(frame, shapeName, fillName, lineName, topInset)
    local T = ns.Theme
    local def = T.shape[shapeName]
    local s = setmetatable({ rounded = true, plain = def.plain and true or false }, Shape)
    local inset = topInset or 0
    local function cover(tex)
        tex:SetPoint("TOPLEFT", frame, "TOPLEFT", 0, -inset)
        tex:SetPoint("BOTTOMRIGHT", frame, "BOTTOMRIGHT", 0, 0)
    end
    if s.plain then
        -- A window must never be see-through: a plain rectangle in the same
        -- colour sits under the rounded fill, inset so it stays inside the
        -- rounded corners. If the image fails without saying so, text still
        -- has its black behind it.
        local back = BACKING_INSET
        s.backing = frame:CreateTexture(nil, "BACKGROUND", nil, -1)
        s.backing:SetTexture(T.texture.flat)
        s.backing:SetPoint("TOPLEFT", frame, "TOPLEFT", back, -inset - back)
        s.backing:SetPoint("BOTTOMRIGHT", frame, "BOTTOMRIGHT", -back, back)
        Widgets.VertexColor(s.backing, fillName or "clear")
    end
    s.fill = frame:CreateTexture(nil, "BACKGROUND")
    cover(s.fill)
    local ok = sliced(s.fill, T.texture[def.fill], def.slice)
    if lineName ~= nil or s.plain then
        s.line = frame:CreateTexture(nil, "BORDER")
        cover(s.line)
        ok = sliced(s.line, T.texture[def.line], def.slice) and ok
    end
    if not ok then
        s.rounded = false
        unslice(s.fill)
        if s.line then
            s.line:Hide()
            s.line = nil
            s.edges = flatEdges(frame, def.open, inset)
        end
    end
    Widgets.VertexColor(s.fill, fillName or "clear")
    if s.plain then
        if s.line then Widgets.VertexColor(s.line, "rim") end
        if s.edges then
            for _, e in pairs(s.edges) do Widgets.VertexColor(e, "rimFlat") end
        end
    else
        s:Color(nil, lineName)
    end
    return s
end

-- A flat texture in a theme colour.
function Widgets.Fill(frame, colorName, layer)
    local tex = frame:CreateTexture(nil, layer or "BACKGROUND")
    tex:SetTexture(ns.Theme.texture.flat)
    Widgets.VertexColor(tex, colorName)
    return tex
end

-- Text -------------------------------------------------------------------------------

-- The bundled fonts cover Latin-script languages only.
local OTHER_SCRIPTS = { ruRU = true, koKR = true, zhCN = true, zhTW = true }

local function gameFont()
    return STANDARD_TEXT_FONT or ns.Theme.font.fallback
end

-- Set a theme font. The game font is used instead when the client language
-- is one the bundled fonts do not cover, or when the bundled one does not load.
function Widgets.Font(fontString, fontName, sizeName)
    local size = ns.Theme.size[sizeName]
    local locale = GetLocale and GetLocale()
    if OTHER_SCRIPTS[locale] or not fontString:SetFont(ns.Theme.font[fontName], size, "") then
        fontString:SetFont(gameFont(), size, "")
    end
end

-- A card: a rounded panel with a brighter top edge.
function Widgets.Panel(parent, colorName)
    local frame = CreateFrame("Frame", nil, parent)
    frame.shape = Widgets.Rounded(frame, "card", colorName or "panel", "edgeTop")
    return frame
end

local function label(parent, text, fontName, sizeName, colorName)
    local fs = parent:CreateFontString(nil, "OVERLAY")
    Widgets.Font(fs, fontName, sizeName)
    Widgets.TextColor(fs, colorName)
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

-- Coloured illustrations keep their own pigments. Their outline alternatives
-- use the live theme, including the current hover or selection colour.
local symbols = { profession = "professions", dungeon = "dungeons" }
local professionArt = {
    [129] = "firstaid", [164] = "blacksmithing", [165] = "leatherworking",
    [171] = "alchemy", [182] = "herbalism", [185] = "cooking", [186] = "mining",
    [197] = "tailoring", [202] = "engineering", [333] = "enchanting",
    [356] = "fishing", [393] = "skinning",
}
local artRoot = "Interface\\AddOns\\ForeverCompendium\\Art\\"
local symbolImages = setmetatable({}, { __mode = "k" })

local function tintSymbol(self, color)
    self.outlineColor = color
    Widgets.VertexColor(self, self.illustrated and "white" or color)
end

local function paintSymbol(self)
    local id = self.symbol
    local wide = id == "valley" or id == "gate"
    local useArt = ns.Theme.current ~= "contrast" and ns.DB().paintedArt ~= false
        and id ~= "arrow" and id ~= "close" and id ~= "rose"
    local name = id == "professions" and professionArt[self.skillLine] or id
    local file = useArt and (name == "book" and ns.Theme.texture.minimapIcon
        or artRoot .. "Painted\\" .. name .. ".tga")
    self.illustrated = file and self:SetTexture(file) ~= false
    if not self.illustrated then
        self:SetTexture(artRoot .. "Symbols\\" .. (wide and "rose" or id) .. ".tga")
    end
    if wide then self:SetWidth(self:GetHeight() * (self.illustrated and 2 or 1)) end
    self:Tint(self.outlineColor)
end

Widgets.OnRepaint(function()
    for image in pairs(symbolImages) do paintSymbol(image) end
end)

local function setSymbol(self, id, skillLine)
    id = symbols[id] or id
    if id ~= "professions" then skillLine = nil end
    if id == self.symbol and skillLine == self.skillLine then return end
    self.symbol, self.skillLine = id, skillLine
    paintSymbol(self)
end

function Widgets.Symbol(parent, name, size, color)
    local image = parent:CreateTexture(nil, "ARTWORK")
    image:SetSize(size, size)
    image.SetSymbol, image.Tint = setSymbol, tintSymbol
    image.outlineColor = color or "textDim"
    symbolImages[image] = true
    image:SetSymbol(name)
    return image
end

function Widgets.Caption(parent, text, color)
    return label(parent, text, "strong", "small", color or "textDim")
end

-- One clear target and one focus treatment for all three search fields.
function Widgets.SearchField(box, hintText, clear)
    box:SetTextInsets(26, 25, 0, 0)
    box.icon = Widgets.Symbol(box, "search", 17)
    box.icon:SetPoint("LEFT", box, "LEFT", 5, 0)
    box.hint = Widgets.Text(box, hintText, true)
    box.hint:SetPoint("LEFT", box, "LEFT", 26, 0)
    box.hint:SetPoint("RIGHT", box, "RIGHT", -6, 0)
    box.hint:SetWordWrap(false)
    local b = CreateFrame("Button", nil, box)
    box.clear = b
    b:SetSize(22, 22)
    b:SetPoint("RIGHT", box, "RIGHT", -2, 0)
    b.icon = Widgets.Symbol(b, "close", 15)
    b.icon:SetPoint("CENTER", b, "CENTER", 0, 0)
    b:SetScript("OnClick", clear)
    b:SetScript("OnEnter", function() Widgets.VertexColor(b.icon, "text") end)
    b:SetScript("OnLeave", function() Widgets.VertexColor(b.icon, "textDim") end)
    function box:UpdateField()
        local focus = self:HasFocus()
        local hasText = self:GetText() ~= ""
        b:SetShown(hasText)
        self.hint:SetShown(not hasText and not focus)
        self.shape:Color(focus and "panelAlt" or "well", focus and "accent" or "border")
        self.icon:Tint(focus and "accent" or "textDim")
    end
    box:SetScript("OnEditFocusGained", box.UpdateField)
    box:SetScript("OnEditFocusLost", box.UpdateField)
    box:UpdateField()
end

-- Debounce typed searches across the crafting and farming lists.
function Widgets.FilterBox(f, placeholder)
    local T, W = ns.Theme, ns.Widgets
    local box = CreateFrame("EditBox", nil, f)
    box.shape = W.Rounded(box, "tag", "well", "border")
    box:SetSize(T.layout.search, T.layout.button)
    W.Font(box, "body", "body")
    W.TextColor(box, "text")
    box:SetAutoFocus(false)
    box:SetMaxLetters(60)
    local ticket, queued = 0, false   -- a queued filter runs only if no newer one replaced it
    local function apply()
        queued = false
        f:SetFilter(box:GetText())
    end
    W.SearchField(box, placeholder or "Filter by name", function()
        box:SetText("")
        box:ClearFocus()
        apply()
    end)
    box:SetScript("OnEscapePressed", function(self) self:ClearFocus() end)
    box:SetScript("OnEnterPressed", function(self)
        self:ClearFocus()
        ticket = ticket + 1
        apply()
    end)
    box:SetScript("OnTextChanged", function(self, userInput)
        self:UpdateField()
        if not userInput then
            if queued and self:GetText() == "" then ticket, queued = ticket + 1, false end
            return
        end
        if queued then return end
        queued = true
        local mine = ticket
        C_Timer.After(ns.UI.SEARCH_DELAY, function()
            if mine == ticket then apply() end
        end)
    end)
    return box
end

-- The full width of a font string, not cut to the region it is drawn in.
function Widgets.TextWidth(fontString)
    if fontString.GetUnboundedStringWidth then return fontString:GetUnboundedStringWidth() end
    return fontString:GetStringWidth()
end

-- Buttons ----------------------------------------------------------------------------

-- How each kind of button is drawn: at rest, under the mouse, and selected.
local STYLE = {
    -- plain dark glass
    button = { shape = "button", size = "body", height = "button", text = "text",
        fill = "btn", line = "btnBorder", hoverFill = "btnHover", hoverLine = "btnBorderHover",
        selLine = "accent", selText = "accent" },
    -- small and fully rounded, for minor actions ("Show on map", "Favourite")
    chip = { shape = "tag", size = "small", height = "button", text = "textDim",
        fill = "clear", line = "border", hoverFill = "panelAlt", hoverLine = "btnBorderHover",
        hoverText = "text", selLine = "accent", selText = "accent" },
    -- the main action, drawn by us when the red game button is not available
    main = { shape = "button", size = "body", height = "button", text = "warn",
        fill = "btn", line = "btnBorder", hoverFill = "btnHover", hoverLine = "btnBorderHover" },
    -- a menu entry: no outline, a soft highlight when chosen
    nav = { shape = "button", size = "body", height = "navButton", text = "textDim",
        fill = "clear", hoverFill = "panelAlt", hoverText = "text",
        selFill = "selected", selText = "white" },
}

-- A button with a text label. Methods: SetLabel(text), MarkSelected(on).
-- The label is anchored at one point only, so its width never depends on the
-- button width; the button is sized from the label (at least b.minWidth).
local function makeButton(parent, text, onClick, styleName)
    local space = ns.Theme.space
    local style = STYLE[styleName]
    local b = CreateFrame("Button", nil, parent)
    b.shape = Widgets.Rounded(b, style.shape, style.fill, style.line)
    b:SetHeight(ns.Theme.layout[style.height])
    b:RegisterForClicks("LeftButtonUp")
    b.label = label(b, "", "body", style.size, style.text)
    b.label:SetPoint("CENTER", b, "CENTER", 0, 0)
    b.label:SetJustifyH("CENTER")

    -- hover: under the mouse; a selected button keeps its selected colours
    local function paint(self, hover)
        local sel = self.selected
        self.shape:Color((sel and style.selFill) or (hover and style.hoverFill) or style.fill,
            (sel and style.selLine) or (hover and style.hoverLine) or style.line)
        Widgets.TextColor(self.label, (sel and style.selText) or (hover and style.hoverText) or style.text)
        if self.symbol then self.symbol:Tint(sel and "accent" or (hover and "text" or "textDim")) end
        if self.indicator then self.indicator:SetShown(sel) end
    end

    function b:SetLabel(newText)
        self.label:SetText(newText or "")
        local width = Widgets.TextWidth(self.label) + 2 * space.s + 2 * space.xs
        self:SetWidth(math.max(width, self.minWidth or 0))
    end

    function b:MarkSelected(on)
        self.selected = on and true or false
        paint(self, false)
    end

    b:SetScript("OnEnter", function(self) paint(self, true) end)
    b:SetScript("OnLeave", function(self) paint(self, false) end)
    b:SetScript("OnClick", function(self, mouse)
        if onClick then onClick(self, mouse) end
    end)
    b:SetLabel(text)
    return b
end

function Widgets.Button(parent, text, onClick)
    return makeButton(parent, text, onClick, "button")
end

function Widgets.Chip(parent, text, onClick)
    return makeButton(parent, text, onClick, "chip")
end

function Widgets.NavButton(parent, text, onClick)
    return makeButton(parent, text, onClick, "nav")
end

-- A flat tab has a persistent underline, even with a low-saturation theme.
function Widgets.Tab(parent, text, fn, icon)
    local b = Widgets.NavButton(parent, text, fn)
    Widgets.Font(b.label, "strong", "body")
    b:SetLabel(text)
    if icon then
        b.symbol = Widgets.Symbol(b, icon, 17)
        b.symbol:SetPoint("LEFT", b, "LEFT", 6, 0)
        b.label:ClearAllPoints()
        b.label:SetPoint("LEFT", b.symbol, "RIGHT", 4, 0)
        b:SetWidth(b:GetWidth() + 10)
    end
    b.indicator = Widgets.Fill(b, "accent", "OVERLAY")
    b.indicator:SetPoint("BOTTOMLEFT", b, "BOTTOMLEFT", 6, 0)
    b.indicator:SetPoint("BOTTOMRIGHT", b, "BOTTOMRIGHT", -6, 0)
    b.indicator:SetHeight(2)
    b:MarkSelected(false)
    return b
end

-- The one main action on a screen (Pin, Craft): the red raised button of the
-- game itself, with gold text. Methods: SetLabel(text); SetEnabled comes with
-- the game button, which also draws its own disabled look. On a client
-- without that button it is one of ours with gold text.
function Widgets.RedButton(parent, text, onClick)
    local space = ns.Theme.space
    local ok, b = pcall(CreateFrame, "Button", nil, parent, "UIPanelButtonTemplate")
    if not ok then
        -- a client without that template: a plain button with gold text instead
        return makeButton(parent, text, onClick, "main")
    end
    b:SetHeight(ns.Theme.layout.button)
    function b:SetLabel(newText)
        self:SetText(newText or "")
        self.label = self:GetFontString()
        local width = (self.label and Widgets.TextWidth(self.label) or 0) + 2 * space.m
        self:SetWidth(math.max(width, self.minWidth or 0))
    end
    b:SetScript("OnClick", function(self, mouse)
        if onClick then onClick(self, mouse) end
    end)
    b:SetLabel(text)
    return b
end

-- Tags --------------------------------------------------------------------------------

-- A rounded tag for a count ("0/2") or a short status ("2 materials short"):
-- green when there is enough, red when short. The text always carries the
-- numbers or words, so colour is never the only signal. Method: Set(text, enough).
-- It is at least a column wide (so tags line up) and grows for longer text.
function Widgets.Tag(parent)
    local L, space = ns.Theme.layout, ns.Theme.space
    local t = CreateFrame("Frame", nil, parent)
    t:SetSize(L.tagWidth, L.tag)
    t.shape = Widgets.Rounded(t, "tag", "okFill", "okLine")
    t.label = label(t, "", "strong", "small", "good")
    t.label:SetPoint("CENTER", t, "CENTER", 0, 0)
    t.label:SetJustifyH("CENTER")
    t.label:SetWordWrap(false)
    function t:Set(text, enough)
        local kind = enough and "ok" or "short"
        self.label:SetText(text or "")
        Widgets.TextColor(self.label, enough and "good" or "bad")
        self.shape:Color(kind .. "Fill", kind .. "Line")
        self:SetWidth(math.max(L.tagWidth, math.ceil(Widgets.TextWidth(self.label)) + 2 * space.s))
    end
    return t
end

-- A thin progress bar. Method: Set(fraction), 0 to 1.
function Widgets.Progress(parent)
    local bar = CreateFrame("Frame", nil, parent)
    bar:SetHeight(ns.Theme.layout.progress)
    bar.track = Widgets.Fill(bar, "panelAlt", "BACKGROUND")
    bar.track:SetAllPoints(bar)
    bar.fill = Widgets.Fill(bar, "accent", "ARTWORK")
    bar.fill:SetPoint("TOPLEFT", bar, "TOPLEFT", 0, 0)
    bar.fill:SetPoint("BOTTOMLEFT", bar, "BOTTOMLEFT", 0, 0)
    function bar:Set(fraction)
        self.fraction = math.min(math.max(fraction or 0, 0), 1)
        self.fill:SetWidth(math.max(self:GetWidth() * self.fraction, 0.001))
    end
    bar:SetScript("OnSizeChanged", function(self) self:Set(self.fraction) end)
    return bar
end

-- Skill ruler ---------------------------------------------------------------------------

local RULER = { "orange", "yellow", "green", "grey" }

local function round(n)
    return math.floor(n + 0.5)
end

-- The four skill numbers of a recipe as a coloured bar: each colour as wide
-- as its range, its starting skill above it, and a white mark at the
-- character skill. Method: Set(colours, skill), colours = { orange = n,
-- yellow = n, green = n, grey = n }; skill nil shows no mark. Hidden when a
-- number is not recorded.
function Widgets.SkillRuler(parent)
    local L, space = ns.Theme.layout, ns.Theme.space
    local r = CreateFrame("Frame", nil, parent)
    r:SetHeight(L.line)
    r.bar = CreateFrame("Frame", nil, r)
    r.bar:SetSize(L.ruler, L.rulerBar)
    r.bar:SetPoint("BOTTOMRIGHT", r, "BOTTOMRIGHT", 0, 0)
    r.caption = label(r, "", "body", "small", "textDim")
    r.caption:SetWordWrap(false)
    r.caption:SetPoint("BOTTOMRIGHT", r.bar, "BOTTOMLEFT", -space.s, -space.xs)
    r.segments, r.numbers = {}, {}
    for i, name in ipairs(RULER) do
        r.segments[i] = Widgets.Fill(r.bar, name, "ARTWORK")
        r.segments[i]:SetHeight(L.rulerBar)
        r.numbers[i] = label(r, "", "body", "small", name)
        r.numbers[i]:SetWordWrap(false)
    end
    r.marker = Widgets.Fill(r.bar, "white", "OVERLAY")
    r.marker:SetSize(L.rulerMark, L.rulerBar + 2 * space.xs)

    function r:Set(colours, skill)
        local at = {}
        for i, name in ipairs(RULER) do at[i] = colours and colours[name] end
        if not (at[1] and at[2] and at[3] and at[4]) or at[4] < at[1] then
            self:Hide()
            return
        end
        self:Show()
        local perPoint = L.ruler / (at[4] + L.rulerTail - at[1])
        local x = 0
        for i = 1, #RULER do
            local finish = i < #RULER and round((at[i + 1] - at[1]) * perPoint) or L.ruler
            local seg, num = self.segments[i], self.numbers[i]
            seg:ClearAllPoints()
            seg:SetPoint("LEFT", self.bar, "LEFT", x, 0)
            seg:SetWidth(math.max(finish - x, 0))
            num:SetText(tostring(at[i]))
            num:ClearAllPoints()
            num:SetPoint("BOTTOMLEFT", self.bar, "TOPLEFT", x, 1)
            x = math.max(finish, x)
        end
        self.caption:SetText(skill and ("your skill " .. skill) or "")
        self.marker:SetShown(skill ~= nil)
        if skill then
            local mark = math.min(math.max(round((skill - at[1]) * perPoint), 0), L.ruler - L.rulerMark)
            self.marker:ClearAllPoints()
            self.marker:SetPoint("LEFT", self.bar, "LEFT", mark, 0)
        end
        self:SetWidth(L.ruler + (skill and (space.s + math.ceil(Widgets.TextWidth(self.caption))) or 0))
    end
    return r
end

-- Use the item symbol until the client supplies the actual icon.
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
    frame.blank = Widgets.Symbol(frame, "item", size)
    frame.blank:SetAllPoints(frame)
    frame.texture = frame:CreateTexture(nil, "ARTWORK")
    frame.texture:SetAllPoints(frame)
    frame.SetItem = setItem
    frame:SetItem(itemID)
    return frame
end

-- Links ------------------------------------------------------------------------

-- The width a piece of text needs, rounded up so it is never cut by a fraction.
local function fitWidth(fontString)
    return math.ceil(Widgets.TextWidth(fontString)) + 1
end

local function buildPiece(frame)
    local p = CreateFrame("Button", nil, frame)
    p:SetHeight(ns.Theme.layout.line)
    p:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    p.label = label(p, "", "body", "body", "text")
    p.label:SetWordWrap(false)
    p.label:SetPoint("LEFT", p, "LEFT", 0, 0)
    p.label:SetPoint("RIGHT", p, "RIGHT", 0, 0)
    -- left: its page in the Compendium; right: its Wowhead address
    p:SetScript("OnClick", function(self, button)
        if not self.page then return end
        if button == "RightButton" then
            ns.UI.ShowWowhead(self.page, self.id)
        elseif not (self.page == "item" and ns.UI.ShiftLink(self.id)) then
            ns.UI.Open(self.page, self.id)
        end
    end)
    p:SetScript("OnEnter", function(self)
        if self.page then Widgets.TextColor(self.label, "text") end
    end)
    p:SetScript("OnLeave", function(self)
        if self.page then Widgets.TextColor(self.label, "accent") end
    end)
    return p
end

-- Place the pieces left to right; the piece that reaches the frame's right
-- edge is cut there and the rest are hidden. A width of 0 means not laid out
-- yet: nothing is cut, and OnSizeChanged lays the pieces out again.
local function layoutPieces(self)
    local avail = self:GetWidth()
    local x = 0
    for i = 1, self.count do
        local p = self.pieces[i]
        local w = fitWidth(p.label)
        if avail > 0 and x + w > avail then w = math.max(0, math.floor(avail - x)) end
        p:ClearAllPoints()
        p:SetPoint("LEFT", self, "LEFT", x, 0)
        p:SetWidth(w)
        p:SetShown(w > 0)
        x = x + w
    end
    for i = self.count + 1, #self.pieces do self.pieces[i]:Hide() end
end

local function setParts(self, parts)
    parts = parts or {}
    self.count = #parts
    for i = 1, #parts do
        local part = parts[i]
        local p = self.pieces[i]
        if not p then
            p = buildPiece(self)
            self.pieces[i] = p
        end
        p.page, p.id = part.page, part.id
        p.label:SetText(part.text or "")
        Widgets.TextColor(p.label, part.page and "accent" or "text")
        p:EnableMouse(part.page ~= nil)
    end
    layoutPieces(self)
end

-- The width all pieces need, uncut.
local function naturalWidth(self)
    local w = 0
    for i = 1, self.count do w = w + fitWidth(self.pieces[i].label) end
    return w
end

-- One line of text pieces (Links.Parts); a piece with a page is a link.
-- Methods: SetParts(parts), NaturalWidth(). Pieces are kept and reused.
function Widgets.LinkText(parent, parts)
    local frame = CreateFrame("Frame", nil, parent)
    frame:SetHeight(ns.Theme.layout.line)
    frame.pieces, frame.count = {}, 0
    frame.SetParts = setParts
    frame.NaturalWidth = naturalWidth
    frame:SetScript("OnSizeChanged", layoutPieces)
    frame:SetParts(parts)
    return frame
end

-- An item's icon and name. Hovering shows the hover card, clicking opens the
-- item page, a right-click gives its Wowhead address and a Shift-click puts
-- its link in the chat box. Methods: SetItem(itemID), SetMaxWidth(width) (0: no limit).
local function sizeItemButton(b)
    local L = ns.Theme.layout
    local width = L.icon + ns.Theme.space.xs + fitWidth(b.name)
    if b.maxWidth and b.maxWidth > 0 then width = math.min(width, b.maxWidth) end
    b:SetWidth(width)
end

function Widgets.ItemButton(parent, itemID)
    local L, S = ns.Theme.layout, ns.Theme.space
    local b = CreateFrame("Button", nil, parent)
    b:SetHeight(L.icon)
    b:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    b.icon = Widgets.Icon(b, nil)
    b.icon:SetPoint("LEFT", b, "LEFT", 0, 0)
    b.name = label(b, "", "body", "body", "accent")
    b.name:SetWordWrap(false)
    b.name:SetPoint("LEFT", b.icon, "RIGHT", S.xs, 0)
    b.name:SetPoint("RIGHT", b, "RIGHT", 0, 0)

    -- A list scrolled under the mouse refills this same button with another
    -- item and the game sends no OnLeave/OnEnter, so a card it owns follows
    -- the new item (or goes when there is none).
    function b:SetItem(id)
        local changed = id ~= self.itemID
        self.itemID = id
        self.icon:SetItem(id)
        self.name:SetText(id ~= nil and ns.Recipes.ItemName(id) or "")
        sizeItemButton(self)
        if changed and ns.UI.HoverCard.Owner() == self then
            if id ~= nil then ns.UI.HoverCard.Show(self, id) else ns.UI.HoverCard.Hide() end
        end
    end
    function b:SetMaxWidth(width)
        self.maxWidth = width
        sizeItemButton(self)
    end

    b:SetScript("OnEnter", function(self)
        Widgets.TextColor(self.name, "text")
        if self.itemID ~= nil then ns.UI.HoverCard.Show(self, self.itemID) end
    end)
    b:SetScript("OnLeave", function(self)
        Widgets.TextColor(self.name, "accent")
        ns.UI.HoverCard.Hide()
    end)
    -- a row scrolled away under the mouse gets no OnLeave
    b:SetScript("OnHide", function(self)
        if ns.UI.HoverCard.Owner() == self then ns.UI.HoverCard.Hide() end
    end)
    b:SetScript("OnClick", function(self, button)
        if self.itemID == nil then return end
        if button == "RightButton" then
            ns.UI.ShowWowhead("item", self.itemID)
        elseif not ns.UI.ShiftLink(self.itemID) then
            ns.UI.Open("item", self.itemID)
        end
    end)
    b:SetItem(itemID)
    return b
end

-- "Show on map": shown only while it holds a place. Methods: SetPlace(map, x,
-- y, label), with label the name of what is there; a click pins it
-- (Waypoint.Show). Keep the location name separate from the button's FontString.
function Widgets.MapButton(parent)
    local b = Widgets.Chip(parent, "Show on map", function(self)
        if self.map ~= nil then ns.Waypoint.Show(self.map, self.x, self.y, self.placeLabel) end
    end)
    b:Hide()
    function b:SetPlace(map, x, y, placeLabel)
        self.map, self.x, self.y, self.placeLabel = map, x, y, placeLabel
        self:SetShown(map ~= nil and x ~= nil and y ~= nil)
    end
    return b
end
