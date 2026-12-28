local ADDON, ns = ...

-- Small building blocks every page uses. The look is "black glass": rounded
-- shapes on solid black, drawn from a few small images that stretch without
-- distorting their corners. Every colour, size, font and image comes from
-- ns.Theme. The pieces with stars and moving colours are in UI/Night.lua.
local Widgets = {}
ns.Widgets = Widgets

-- A theme colour by its name. With `at` the name is one of Theme.rainbow and
-- the colour is the one at that place in it: 0 to 1 is once round, and it goes
-- on round for any other number. `strength` is then how strong it is (1).
-- A colour no theme has (that of a class) is given as { r, g, b, a } in place of the name.
function Widgets.Color(name, at, strength)
    if type(name) == "table" then return name[1], name[2], name[3], name[4] or 1 end
    if at == nil then
        local c = ns.Theme.color[name]
        return c[1], c[2], c[3], c[4]
    end
    local list = ns.Theme.rainbow[name]
    local place = at % 1 * #list
    local i = math.floor(place)
    local a, b, f = list[i % #list + 1], list[(i + 1) % #list + 1], place - i
    return a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f, a[3] + (b[3] - a[3]) * f, strength or 1
end

-- Painting ------------------------------------------------------------------------

-- Every colour is set through one of the painters below, by the colour's
-- name (and its place, for a colour of the rainbow). The name is remembered with the text, image or line, so a
-- change of theme can paint everything again in the new theme's colours,
-- whatever state it is in (a button under the mouse stays a hovered button).
-- Never set a colour directly: it would keep the old theme's colour.
local painted = setmetatable({}, { __mode = "k" })   -- region -> { painter, colour name, at, ... }
local shaded = setmetatable({}, { __mode = "k" })    -- text -> the colour name of its shadow

local function remember(region, painter, name, at, more, strength)
    local rec = painted[region]
    if not rec then
        rec = {}
        painted[region] = rec
    end
    rec[1], rec[2], rec[3], rec[4], rec[5] = painter, name, at, more, strength
end

-- Someone else's text or picture, given back: a change of theme leaves it alone from now on.
function Widgets.Forget(region) painted[region] = nil end

function Widgets.TextColor(region, name)
    remember(region, Widgets.TextColor, name)
    region:SetTextColor(Widgets.Color(name))
end

function Widgets.VertexColor(region, name, at, strength)
    remember(region, Widgets.VertexColor, name, at, strength)
    region:SetVertexColor(Widgets.Color(name, at, strength))
end

-- The ground of a window, as see-through as Settings says. `under` is the second layer, which only a
-- solid window has: two half layers would show where they overlap.
function Widgets.Ground(region, name, under)
    remember(region, Widgets.Ground, name, under)
    local r, g, b, a = Widgets.Color(name)
    local solid = ns.Option("ground")
    region:SetVertexColor(r, g, b, under and solid < 1 and 0 or a * solid)
end

function Widgets.LineColor(region, name)
    remember(region, Widgets.LineColor, name)
    region:SetColorTexture(Widgets.Color(name))
end

-- A shadow one pixel under the letters, besides the colour of the letters.
function Widgets.ShadowColor(fontString, name)
    shaded[fontString] = name
    fontString:SetShadowOffset(0, -1)
    fontString:SetShadowColor(Widgets.Color(name))
end

-- From one place in a rainbow (left) to another (right), across a picture. False
-- on a client that cannot do that; the picture is then left as it was.
local ends
local function drawGradient(region, name, from, to, strength)
    ends = ends or { CreateColor(1, 1, 1, 1), CreateColor(1, 1, 1, 1) }
    ends[1]:SetRGBA(Widgets.Color(name, from, strength))
    ends[2]:SetRGBA(Widgets.Color(name, to, strength))
    region:SetGradient("HORIZONTAL", ends[1], ends[2])
end

function Widgets.Gradient(region, name, from, to, strength)
    if not (region.SetGradient and CreateColor) then return false end
    if not pcall(drawGradient, region, name, from, to, strength) then return false end
    remember(region, Widgets.Gradient, name, from, to, strength)
    return true
end

-- Things that draw with colour numbers of their own (the dots on the dungeon
-- map) ask to be told when the theme changes.
local repainters = {}
function Widgets.OnRepaint(fn)
    repainters[#repainters + 1] = fn
end

function Widgets.Repaint()
    local list = {}
    for region, rec in pairs(painted) do list[#list + 1] = { region, rec } end
    for i = 1, #list do
        local rec = list[i][2]
        rec[1](list[i][1], rec[2], rec[3], rec[4], rec[5])
    end
    for text, name in pairs(shaded) do text:SetShadowColor(Widgets.Color(name)) end
    for i = 1, #repainters do ns.Guarded("repaint", repainters[i]) end
end

-- Change theme now: the colours, everything already on screen, and the saved
-- setting. Returns the id of the theme in use (Night Sky for an unknown one).
function Widgets.SetTheme(id)
    local applied = ns.Themes.Apply(id)
    ns.DB().theme = applied
    Widgets.Repaint()
    return applied
end

local lettered = setmetatable({}, { __mode = "k" })     -- text -> { font, size, flags }, by their names
local buttons = setmetatable({}, { __mode = "k" })      -- as wide as their words

-- Settings changed the letters, the edges or the ground: everything is drawn again that way.
function Widgets.Restyle()
    ns.Themes.Tune()
    for text, was in pairs(lettered) do Widgets.Font(text, was[1], was[2], was[3]) end
    for b in pairs(buttons) do b:SetLabel(b.label:GetText()) end
    Widgets.SetTheme(ns.Theme.current)
end

-- Use the theme saved in the settings, if it is not the one in use. Settings
-- without one, or with one that does not exist, get Night Sky.
function Widgets.UseSavedTheme()
    local want = ns.DB().theme
    if want ~= ns.Theme.current then Widgets.SetTheme(want) end
end
-- the saved settings are there by login
ns.On("PLAYER_LOGIN", function()
    ns.Themes.Tune()
    Widgets.SetTheme(ns.DB().theme)
end)

-- Rounded shapes -----------------------------------------------------------------

-- Load an image as a nine-slice texture: `margin` pixels of each corner keep
-- their size, the rest stretches. False when the client cannot do that or the
-- image does not load; the caller then draws square corners instead.
function Widgets.Sliced(tex, path, margin)
    if not tex.SetTextureSliceMargins then return false end
    if tex:SetTexture(path) == false then return false end
    return (pcall(tex.SetTextureSliceMargins, tex, margin, margin, margin, margin))
end

local function unslice(tex)
    if tex.ClearTextureSlice then tex:ClearTextureSlice() end
    tex:SetTexture(ns.Theme.texture.flat)
end

-- One-pixel lines along a frame's edges, for when the outline image is not
-- there; `open` names a side to leave out. Not coloured yet.
function Widgets.FlatEdges(frame, open, inset)
    inset = inset or 0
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
        if self.plain then
            Widgets.Ground(self.fill, fillName)
            Widgets.Ground(self.backing, fillName, true)
        else
            Widgets.VertexColor(self.fill, fillName)
        end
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
        -- A window is only see-through when Settings says so: a plain rectangle in the same
        -- colour sits under the rounded fill, inset so it stays inside the
        -- rounded corners. If the image fails without saying so, text still
        -- has its black behind it.
        local back = BACKING_INSET
        s.backing = frame:CreateTexture(nil, "BACKGROUND", nil, -1)
        s.backing:SetTexture(T.texture.flat)
        s.backing:SetPoint("TOPLEFT", frame, "TOPLEFT", back, -inset - back)
        s.backing:SetPoint("BOTTOMRIGHT", frame, "BOTTOMRIGHT", -back, back)
        Widgets.Ground(s.backing, fillName or "clear", true)
    end
    s.fill = frame:CreateTexture(nil, "BACKGROUND")
    cover(s.fill)
    local ok = Widgets.Sliced(s.fill, T.texture[def.fill], def.slice)
    if lineName ~= nil or s.plain then
        s.line = frame:CreateTexture(nil, "BORDER")
        cover(s.line)
        ok = Widgets.Sliced(s.line, T.texture[def.line], def.slice) and ok
    end
    if not ok then
        s.rounded = false
        unslice(s.fill)
        if s.line then
            s.line:Hide()
            s.line = nil
            s.edges = Widgets.FlatEdges(frame, def.open, inset)
        end
    end
    Widgets.VertexColor(s.fill, fillName or "clear")
    if s.plain then
        Widgets.Ground(s.fill, fillName or "clear")
        if s.line then Widgets.VertexColor(s.line, "rim") end
        if s.edges then
            for _, e in pairs(s.edges) do Widgets.VertexColor(e, "rimFlat") end
        end
    else
        s:Color(nil, lineName)
    end
    return s
end

-- A pop-up over the game: a rounded frame of its own in the window's colour. It
-- must not be see-through by accident either, so it has the same plain rectangle under its
-- fill as a window.
function Widgets.PopUp(name)
    local frame = CreateFrame("Frame", name, UIParent)
    local back = frame:CreateTexture(nil, "BACKGROUND", nil, -1)
    back:SetTexture(ns.Theme.texture.flat)
    back:SetPoint("TOPLEFT", frame, "TOPLEFT", BACKING_INSET, -BACKING_INSET)
    back:SetPoint("BOTTOMRIGHT", frame, "BOTTOMRIGHT", -BACKING_INSET, BACKING_INSET)
    Widgets.Ground(back, "bg", true)
    frame.back = back
    frame.shape = Widgets.Rounded(frame, "card12", "bg", "listLine")
    Widgets.Ground(frame.shape.fill, "bg")
    Widgets.Rim(frame, 12)
    Widgets.Shadow(frame)
    return frame
end

-- A flat texture in a theme colour.
function Widgets.Fill(frame, colorName, layer)
    local tex = frame:CreateTexture(nil, layer or "BACKGROUND")
    tex:SetTexture(ns.Theme.texture.flat)
    Widgets.VertexColor(tex, colorName)
    return tex
end

-- Text -------------------------------------------------------------------------------

-- Every bundled font has the letters of the languages written in Latin script.
-- A language with letters of its own uses a bundled font only when ALSO_COVERS
-- names it for that font, and the game's font for everything else.
local OTHER_SCRIPTS = { ruRU = true, koKR = true, zhCN = true, zhTW = true }
local ALSO_COVERS = { calm = { ruRU = true }, calmStrong = { ruRU = true } }

-- Is this a language that our storybook letters do not have?
function Widgets.OtherScript() return OTHER_SCRIPTS[GetLocale and GetLocale()] == true end

local function gameFont()
    return STANDARD_TEXT_FONT or ns.Theme.font.fallback
end

-- The game loads a font file when it is first asked for, and until it is there the words are blank,
-- without an error; they stay blank until they are written again. The first thing with words after a fresh
-- start was the town checklist, and it had none (owner, 2026-12-28). So the files are asked for when the
-- addon is loaded, and what was written in the first seconds of a file is written again.
local AGAIN, MINUTE = { .3, 1, 2, 4, 8 }, 60
local fresh = setmetatable({}, { __mode = "k" })        -- a text -> how often it was written again
local settled, waits = false, false                     -- a minute after login every file is there

local function write(text)
    local was = lettered[text]
    text:SetFont(ns.Theme.font[was[1]], type(was[2]) == "number" and was[2] or ns.Theme.size[was[2]], was[3] or "")
    if text:GetObjectType() ~= "FontString" then return end
    local words = text:GetText()
    if type(words) ~= "string" then return end
    text:SetText("")
    text:SetText(words)
end

local function again()
    waits = false
    local least
    for text, times in pairs(fresh) do
        ns.Guarded("letters", write, text)
        times = times + 1
        fresh[text] = times < #AGAIN and times or nil
        if fresh[text] then least = math.min(least or times, times) end
    end
    if not least then return end
    waits = true
    C_Timer.After(AGAIN[least + 1], again)
end

local function isFresh(text)
    if settled then return end
    fresh[text] = 0
    if waits then return end
    waits = true
    C_Timer.After(AGAIN[1], again)
end
ns.On("PLAYER_LOGIN", function() C_Timer.After(MINUTE, function() settled = true end) end)

do
    local first = CreateFrame("Frame", nil, UIParent)
    first:SetSize(1, 1)
    first:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 0, 0)
    first:SetAlpha(.01)
    first.words = {}
    for _, path in pairs(ns.Theme.font) do
        if path ~= ns.Theme.font.fallback and not first.words[path] then
            local text = first:CreateFontString(nil, "BACKGROUND")
            text:SetPoint("TOPLEFT", first, "TOPLEFT", 0, 0)
            if text:SetFont(path, 8, "") then text:SetText("a") end
            first.words[path] = text
        end
    end
    C_Timer.After(30, function() first:Hide() end)
end

-- Set a theme font. The game font is used instead when that font does not cover
-- the client's language, or when it does not load.
-- sizeName may be a number: letters that have to fit something and stay out of the setting for text size.
-- flags: "OUTLINE" for a dark line round the letters.
function Widgets.Font(fontString, fontName, sizeName, flags)
    local size = type(sizeName) == "number" and sizeName or ns.Theme.size[sizeName]
    local was = lettered[fontString]
    if was then was[1], was[2], was[3] = fontName, sizeName, flags else lettered[fontString] = { fontName, sizeName, flags } end
    local locale = GetLocale and GetLocale()
    local covered = not OTHER_SCRIPTS[locale] or (ALSO_COVERS[fontName] and ALSO_COVERS[fontName][locale])
    if not covered or not fontString:SetFont(ns.Theme.font[fontName], size, flags or "") then
        fontString:SetFont(gameFont(), size, flags or "")
    elseif not was then isFresh(fontString) end
end

-- A card: a rounded panel with a brighter top edge.
function Widgets.Panel(parent, colorName)
    local frame = CreateFrame("Frame", nil, parent)
    frame.shape = Widgets.Rounded(frame, "card", colorName or "panel", "edgeTop")
    Widgets.Rim(frame, 8)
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
-- Text in any of the theme's fonts, sizes and colours, by their names.
Widgets.Label = label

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
local professionOf = {}   -- the name of a profession's picture -> its skill line
for line, art in pairs(professionArt) do professionOf[art] = line end
function Widgets.ProfessionArt(skillLine)
    return professionArt[skillLine] or "professions"
end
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
        file = artRoot .. "Symbols\\" .. (wide and "rose" or id) .. ".tga"
        self:SetTexture(file)
    end
    self.file, self.art = file, name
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

-- The same by the name of the painted picture ("tailoring", "gold").
local function setPainted(self, name)
    setSymbol(self, professionOf[name] and "professions" or name, professionOf[name])
end

function Widgets.Symbol(parent, name, size, color)
    local image = parent:CreateTexture(nil, "ARTWORK")
    image:SetSize(size, size)
    image.SetSymbol, image.SetPainted, image.Tint = setSymbol, setPainted, tintSymbol
    image.outlineColor = color or "textDim"
    symbolImages[image] = true
    image:SetSymbol(name)
    return image
end

function Widgets.Caption(parent, text, color)
    return label(parent, text, "strong", "small", color or "textDim")
end

local searchFields = {}

-- Give the keyboard back to the game. An edit box keeps it when something else
-- is clicked, and the next walking key would be typed into the box.
function Widgets.ReleaseKeyboard()
    for i = 1, #searchFields do
        if searchFields[i]:HasFocus() then searchFields[i]:ClearFocus() end
    end
end

-- One clear target and one focus treatment for all three search fields. large: the
-- one in the title bar, which is higher and has larger letters.
function Widgets.SearchField(box, hintText, clear, large)
    searchFields[#searchFields + 1] = box
    local left, room = large and 12 or 5, large and 38 or 26
    box:SetTextInsets(room, large and 32 or 25, 0, 0)
    box.icon = Widgets.Symbol(box, "search", large and 20 or 17)
    box.icon:SetPoint("LEFT", box, "LEFT", left, 0)
    box.hint = Widgets.Text(box, hintText, true)
    if large then Widgets.Font(box.hint, "calm", "popBody") end
    box.hint:SetPoint("LEFT", box, "LEFT", room, 0)
    box.hint:SetPoint("RIGHT", box, "RIGHT", -6, 0)
    box.hint:SetWordWrap(false)
    local b = CreateFrame("Button", nil, box)
    box.clear = b
    b:SetSize(22, 22)
    b:SetPoint("RIGHT", box, "RIGHT", large and -7 or -2, 0)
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
        self.shape:Color(focus and "panelAlt" or "well", focus and "accent" or large and "btnBorder" or "border")
        self.icon:Tint(focus and "accent" or "textDim")
        self.rim:Strong(focus)
    end
    Widgets.Rim(box, large and 17 or 9)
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

-- The first of these sizes (names in the theme, large to small) in which a line of
-- text fits the room; in the smallest a longer one is cut. Returns its width and size.
function Widgets.FitText(fontString, fontName, sizes, room)
    local width, size
    for _, name in ipairs(sizes) do
        size = name
        Widgets.Font(fontString, fontName, name)
        fontString:SetWidth(0)
        width = math.ceil(Widgets.TextWidth(fontString)) + 1
        if width <= room then break end
    end
    width = math.max(1, math.min(width, room))
    fontString:SetWidth(width)
    return width, size
end

-- Buttons ----------------------------------------------------------------------------

-- How each kind of button is drawn: at rest, under the mouse, and selected. One that is switched on
-- is filled with the bright accent and has dark letters: an outline alone was hard to see (owner, 2026-12-28).
local STYLE = {
    -- plain dark glass
    button = { shape = "button", size = "body", height = "button", text = "text",
        fill = "btn", line = "btnBorder", hoverFill = "btnHover", hoverLine = "btnBorderHover",
        selFill = "accent", selLine = "accent", selText = "bg" },
    -- small and fully rounded, for minor actions ("Show on map", "Favourite")
    chip = { shape = "tag", size = "small", height = "button", text = "textDim",
        fill = "clear", line = "border", hoverFill = "panelAlt", hoverLine = "btnBorderHover",
        hoverText = "text", selFill = "accent", selLine = "accent", selText = "bg" },
    -- a menu entry: no outline, a soft highlight when chosen
    nav = { shape = "button", size = "body", height = "navButton", text = "textDim",
        fill = "clear", hoverFill = "panelAlt", hoverText = "text",
        selFill = "selected", selText = "white" },
    -- in the pop-ups: beside the main button and as high as it,
    quiet = { shape = "card10", font = "calm", size = "popBody", height = "mainButton", text = "text",
        fill = "panel", line = "btnBorderHover", hoverFill = "btnHover", hoverLine = "accent" },
    -- a small round one ("Full path"),
    round = { shape = "round", font = "calm", size = "popSmall", height = "popClose", text = "textDim",
        fill = "clear", line = "border", hoverFill = "panelAlt", hoverLine = "btnBorderHover", hoverText = "text" },
    -- the same on the edge of a card, which must not show through it,
    handle = { shape = "round", font = "calm", size = "popSmall", height = "popClose", text = "text",
        fill = "bg", line = "btnBorderHover", hoverFill = "panelAlt", hoverLine = "accent", hoverText = "white" },
    -- the round one that closes,
    close = { shape = "round", font = "calm", size = "popSmall", height = "popClose", text = "textDim",
        fill = "clear", line = "btnBorder", hoverFill = "panelAlt", hoverLine = "btnBorderHover", hoverText = "text" },
    -- and a round one with ordinary letters ("Close")
    pill = { shape = "pill", font = "calm", size = "popBody", height = "popField", text = "text",
        fill = "btn", line = "btnBorder", hoverFill = "btnHover", hoverLine = "btnBorderHover" },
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
    b.label = label(b, "", style.font or "body", style.size, style.text)
    b.label:SetPoint("CENTER", b, "CENTER", 0, 0)
    b.label:SetJustifyH("CENTER")

    -- everything with an outline looks raised in Night Sky (UI/Night.lua)
    local raised = style.line and Widgets.Raise
    if raised then Widgets.Raise(b, ns.Theme.shape[style.shape].slice) end

    -- hover: under the mouse; a selected button keeps its selected colours
    local function paint(self, hover, down)
        if raised then
            self:Lift(hover, down)
            self.rim:Strong(self.selected)
        end
        local sel = self.selected
        self.shape:Color((sel and style.selFill) or (hover and style.hoverFill) or style.fill,
            (sel and style.selLine) or (hover and style.hoverLine) or style.line)
        Widgets.TextColor(self.label, (sel and style.selText) or (hover and style.hoverText) or style.text)
        if self.symbol then self.symbol:Tint(sel and "accent" or (hover and "text" or "textDim")) end
        if self.indicator then self.indicator:SetShown(sel) end
    end

    function b:SetLabel(newText)
        self.label:SetText(newText or "")
        local width = Widgets.TextWidth(self.label) + 2 * space.s + 2 * space.xs + (self.extra or 0)
        self:SetWidth(math.max(width, self.minWidth or 0))
    end

    function b:MarkSelected(on)
        self.selected = on and true or false
        paint(self, false)
    end

    b:SetScript("OnEnter", function(self) paint(self, true) end)
    b:SetScript("OnLeave", function(self) paint(self, false) end)
    b:SetScript("OnMouseDown", function(self) paint(self, true, true) end)
    b:SetScript("OnMouseUp", function(self) paint(self, self:IsMouseOver()) end)
    -- one that is hidden under the mouse is never told that the mouse left it
    b:SetScript("OnHide", function(self) paint(self, false) end)
    b:SetScript("OnClick", function(self, mouse)
        Widgets.ReleaseKeyboard()
        if onClick then onClick(self, mouse) end
    end)
    b:SetLabel(text)
    buttons[b] = true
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

-- A slider: a line, the part up to the knob in the accent colour, and the value in words behind it.
-- onSet(value, done) hears every step while it is dragged, and once more with done when it is let go.
-- Methods: SetValue(value). The mouse wheel goes one step.
function Widgets.Slider(parent, width, from, to, step, onSet)
    local s = CreateFrame("Frame", nil, parent)
    s:SetSize(width, 22)
    s:EnableMouse(true)
    s:EnableMouseWheel(true)
    local line = Widgets.Fill(s, "btnBorder", "BACKGROUND")
    line:SetHeight(3)
    line:SetPoint("LEFT", s, "LEFT", 0, 0)
    line:SetPoint("RIGHT", s, "RIGHT", 0, 0)
    local done = Widgets.Fill(s, "accent", "ARTWORK")
    done:SetHeight(3)
    done:SetPoint("LEFT", s, "LEFT", 0, 0)
    s.knob = Widgets.Fill(s, "text", "OVERLAY")
    s.knob:SetSize(7, 15)
    s.words = Widgets.Text(s, "", true)
    s.words:SetPoint("LEFT", s, "RIGHT", ns.Theme.space.s, 0)

    local function show(value)
        s.value = value
        local at = math.max(0, math.min(1, (value - from) / (to - from)))
        done:SetWidth(math.max(1, at * (width - 7)))
        s.knob:SetPoint("LEFT", s, "LEFT", at * (width - 7), 0)
        if value < from then return s.words:SetText("") end      -- "as the window" and the like
        s.words:SetText(to > 5 and ("%d"):format(value) or ("%d%%"):format(value * 100 + .5))
    end
    local function snap(value) return math.max(from, math.min(to, math.floor((value - from) / step + .5) * step + from)) end
    local function follow()
        local x = GetCursorPosition() / s:GetEffectiveScale() - (s:GetLeft() or 0) - 3.5
        local value = snap(from + x / (width - 7) * (to - from))
        if math.abs(value - s.value) < step / 2 then return end
        show(value)
        onSet(value, false)
    end
    local function stop()
        if not s.dragging then return end
        s.dragging = nil
        s:SetScript("OnUpdate", nil)
        onSet(s.value, true)
    end
    s:SetScript("OnMouseDown", function(_, mouse)
        if mouse ~= "LeftButton" then return end
        Widgets.ReleaseKeyboard()
        s.dragging = true
        follow()
        s:SetScript("OnUpdate", follow)
    end)
    s:SetScript("OnMouseUp", stop)
    s:SetScript("OnHide", stop)
    s:SetScript("OnMouseWheel", function(_, way)
        show(snap(s.value + way * step))
        onSet(s.value, true)
    end)
    function s:SetValue(value) if not self.dragging then show(value) end end
    show(from)
    return s
end

-- kind: "quiet", "round", "handle", "close" or "pill", see STYLE.
function Widgets.PopButton(parent, text, kind, onClick)
    return makeButton(parent, text, onClick, kind)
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
        b.extra = 10
        b:SetLabel(text)
    end
    b.indicator = Widgets.Fill(b, "accent", "OVERLAY")
    b.indicator:SetPoint("BOTTOMLEFT", b, "BOTTOMLEFT", 6, 0)
    b.indicator:SetPoint("BOTTOMRIGHT", b, "BOTTOMRIGHT", -6, 0)
    b.indicator:SetHeight(2)
    -- only the open one has the thin edge
    Widgets.Rim(b, 5)
    local mark = b.MarkSelected
    function b:MarkSelected(on)
        mark(self, on)
        self.rim:Put(on and true or false)
    end
    b:MarkSelected(false)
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

-- How hard something is to farm (ns.Reach): green when it is easy, yellow when it takes
-- effort or a skill, red when it cannot be done alone. The words say it too, so the
-- colour is never the only signal. As wide as its words; pop: with the larger letters of the
-- pop-ups. Method: Set(grade, lack).
local GRADES = { easy = { "good", "okFill", "okLine" }, effort = { "warn", "well", "btnBorder" },
    skill = { "warn", "well", "btnBorder" }, group = { "bad", "shortFill", "shortLine" } }
-- The colour for words that say it, or the dim one of ordinary notes.
function Widgets.GradeColor(grade)
    return GRADES[grade] and GRADES[grade][1] or "textDim"
end

function Widgets.Grade(parent, pop)
    local t = CreateFrame("Frame", nil, parent)
    t:SetSize(1, ns.Theme.layout[pop and "mini" or "tag"])
    t.shape = Widgets.Rounded(t, "tag", "okFill", "okLine")
    t.label = label(t, "", "strong", pop and "popSmall" or "small", "good")
    t.label:SetPoint("CENTER", t, "CENTER", 0, 0)
    t.label:SetJustifyH("CENTER")
    t.label:SetWordWrap(false)
    function t:Set(grade, lack)
        local colors = GRADES[grade]
        self:SetShown(colors ~= nil)
        if not colors then return end
        self.label:SetText(lack or ns.Reach.WORDS[grade])
        Widgets.TextColor(self.label, colors[1])
        self.shape:Color(colors[2], colors[3])
        self:SetWidth(math.ceil(Widgets.TextWidth(self.label)) + 2 * ns.Theme.space.s)
    end
    return t
end

-- A thin progress bar. Method: Set(fraction), 0 to 1.
function Widgets.Progress(parent)
    local bar = CreateFrame("Frame", nil, parent)
    bar:SetHeight(ns.Theme.layout.progress)
    bar.track = Widgets.Fill(bar, "track", "BACKGROUND")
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
-- as its range, its starting skill above it (the grey one in the colour of dim
-- text: grey is too dark for small numbers; side by side where the ranges are too
-- narrow for them, and none for a colour the recipe never has), and a white mark at the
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
        r.numbers[i] = label(r, "", "body", "small", name == "grey" and "textDim" or name)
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
        local x, shown, left = 0, {}, {}
        for i = 1, #RULER do
            local finish = i < #RULER and round((at[i + 1] - at[1]) * perPoint) or L.ruler
            local seg, num = self.segments[i], self.numbers[i]
            seg:ClearAllPoints()
            seg:SetPoint("LEFT", self.bar, "LEFT", x, 0)
            seg:SetWidth(math.max(finish - x, 0))
            num:SetText(tostring(math.max(at[i], at[1])))   -- some recipes are learned past their first colours
            num:SetShown(finish > x)
            if finish > x then
                shown[#shown + 1] = num
                left[#shown] = x
            end
            x = math.max(finish, x)
        end
        local function wide(num) return math.ceil(Widgets.TextWidth(num)) end
        for i = 2, #shown do left[i] = math.max(left[i], left[i - 1] + wide(shown[i - 1]) + space.xs) end
        local limit = L.ruler
        for i = #shown, 1, -1 do
            left[i] = math.max(0, math.min(left[i], limit - wide(shown[i])))
            limit = left[i] - space.xs
            shown[i]:ClearAllPoints()
            shown[i]:SetPoint("BOTTOMLEFT", self.bar, "TOPLEFT", left[i], 1)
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
    frame.iconFile = icon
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
        if frame.itemID == itemID then
            fill(frame)
            if frame.OnArrived then frame:OnArrived() end
        end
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

-- How a line of links looks unless it is told: `line` is the height of a row,
-- `underline` the colour of a line under each link.
local PLAIN_WORDS = { font = "body", size = "body", color = "text", link = "link" }

local function buildPiece(frame)
    local style = frame.style
    local p = CreateFrame("Button", nil, frame)
    p:SetHeight(style.height or ns.Theme.layout.line)
    p:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    p.label = label(p, "", style.font, style.size, style.color)
    p.label:SetWordWrap(false)
    p.label:SetPoint("LEFT", p, "LEFT", 0, 0)
    if not style.fits then p.label:SetPoint("RIGHT", p, "RIGHT", 0, 0) end
    if style.underline then
        p.line = Widgets.Fill(p, style.underline, "ARTWORK")
        p.line:SetHeight(ns.Theme.layout.border)
        p.line:SetPoint("BOTTOMLEFT", p, "BOTTOMLEFT", 0, 1)
        p.line:SetPoint("BOTTOMRIGHT", p, "BOTTOMRIGHT", 0, 1)
    end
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
        if self.page then Widgets.TextColor(self.label, style.over or "text") end
    end)
    p:SetScript("OnLeave", function(self)
        if self.page then Widgets.TextColor(self.label, style.link) end
    end)
    return p
end

-- Words that are known to fit (Widgets.Words) are not cut, so each piece is as
-- wide as its text and not a pixel more: a comma stands close to its name.
local function pieceWidth(self, p)
    return self.style.fits and Widgets.TextWidth(p.label) or fitWidth(p.label)
end

-- Place the pieces left to right; the piece that reaches the frame's right
-- edge is cut there and the rest are hidden. A width of 0 means not laid out
-- yet: nothing is cut, and OnSizeChanged lays the pieces out again.
local function layoutPieces(self)
    local avail = not self.style.fits and self:GetWidth() or 0
    local x = 0
    for i = 1, self.count do
        local p = self.pieces[i]
        local w = pieceWidth(self, p)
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
        Widgets.TextColor(p.label, part.page and self.style.link or self.color or self.style.color)
        p:EnableMouse(part.page ~= nil)
        if p.line then p.line:SetShown(part.page ~= nil) end
    end
    layoutPieces(self)
end

-- The width all pieces need, uncut.
local function naturalWidth(self)
    local w = 0
    for i = 1, self.count do w = w + pieceWidth(self, self.pieces[i]) end
    return w
end

-- One line of text pieces (Links.Parts); a piece with a page is a link.
-- Methods: SetParts(parts), NaturalWidth(). Pieces are kept and reused. style,
-- when it is not the ordinary text: see Widgets.Words.
function Widgets.LinkText(parent, parts, style)
    local frame = CreateFrame("Frame", nil, parent)
    frame.style = style or PLAIN_WORDS
    frame:SetHeight(frame.style.height or ns.Theme.layout.line)
    frame.pieces, frame.count = {}, 0
    frame.SetParts = setParts
    frame.NaturalWidth = naturalWidth
    frame:SetScript("OnSizeChanged", layoutPieces)
    frame:SetParts(parts)
    return frame
end

-- Words with links in them that wrap: as many rows as they need, so nothing is
-- cut off. style: font and size by their names in the theme, color of the plain
-- words, link the colour of the links, over (or nil: that of plain text) of one
-- that is pointed at, underline (or nil) of a line under them, height of a row,
-- and balance: rows about as long as each other, for a name. Methods: Set(parts,
-- width) returns how high they are; Color(name) for the plain ones. Give it one
-- point; its size is its own.
function Widgets.Words(parent, style)
    style.fits = true
    local w = CreateFrame("Frame", nil, parent)
    w:SetSize(1, style.height)
    w.rows = {}
    w.measure = label(w, "", style.font, style.size, style.color)     -- never shown
    w.measure:Hide()
    local function widthOf(text)
        w.measure:SetText(text)
        return Widgets.TextWidth(w.measure)
    end
    local function widest(rows)
        local most = 0
        for i = 1, #rows do
            local width = 0
            for p = 1, #rows[i] do width = width + widthOf(rows[i][p].text) end
            most = math.max(most, width)
        end
        return most
    end

    -- The same words in the same room are left alone: a bag change says most of
    -- them again.
    function w:Set(parts, width)
        local key = { width }
        for i = 1, #parts do
            local part = parts[i]
            key[#key + 1] = part.text
            if part.page then key[#key + 1] = part.page .. "\1" .. tostring(part.id) end
        end
        key = table.concat(key, "\2")
        if key == self.key then return self.high end
        self.key = key
        local rows = ns.HelperView.WrapParts(parts, width, widthOf)
        if style.balance and #rows > 1 then
            -- the narrowest that takes no more rows
            local low, high = 0, width
            while high - low > 4 do
                local middle = (low + high) / 2
                local tried = ns.HelperView.WrapParts(parts, middle, widthOf)
                if #tried > #rows or widest(tried) > width then
                    low = middle
                else
                    high, rows = middle, tried
                end
            end
        end
        self.wide = 0
        for i = 1, math.max(#rows, #self.rows) do
            local row = self.rows[i]
            if rows[i] then
                if not row then
                    row = Widgets.LinkText(self, nil, style)
                    row:SetPoint("TOPLEFT", self, "TOPLEFT", 0, -(i - 1) * style.height)
                    self.rows[i] = row
                end
                row.color = self.color
                row:SetWidth(width)
                row:SetParts(rows[i])
                row:Show()
                self.wide = math.max(self.wide, row:NaturalWidth())
            else
                row:Hide()
            end
        end
        self.high = math.max(#rows, 1) * style.height
        self.wide = math.ceil(self.wide)
        self:SetSize(math.max(self.wide, 1), self.high)
        return self.high
    end

    function w:Color(name)
        if name == self.color then return end
        self.color = name
        for _, row in ipairs(self.rows) do
            row.color = name
            for i = 1, row.count do
                if not row.pieces[i].page then Widgets.TextColor(row.pieces[i].label, name) end
            end
        end
    end
    return w
end

-- What pointing at an item and clicking it do, wherever it stands: the hover
-- card, its page, its Wowhead address (right-click) and its link in the chat box
-- (Shift-click). The button keeps its item in b.itemID; light(on) shows that it
-- is pointed at. Returns take(id): give the button another item.
local function itemScripts(b, light)
    b:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    b:SetScript("OnEnter", function(self)
        light(true)
        if self.itemID ~= nil then ns.UI.HoverCard.Show(self, self.itemID) end
    end)
    b:SetScript("OnLeave", function()
        light(false)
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
    -- A list scrolled under the mouse refills this same button with another
    -- item and the game sends no OnLeave/OnEnter, so a card it owns follows
    -- the new item (or goes when there is none).
    return function(id)
        local changed = id ~= b.itemID
        b.itemID = id
        if changed and ns.UI.HoverCard.Owner() == b then
            if id ~= nil then ns.UI.HoverCard.Show(b, id) else ns.UI.HoverCard.Hide() end
        end
    end
end

-- An item's picture (of this size) and its name, which wraps to a second row when
-- it is long. Methods: Set(itemID, room) returns the height of the name, room
-- being what the name may take; Spread(height, y) makes the button this high, with
-- the picture in the middle and the name y under its top.
function Widgets.ItemLink(parent, size)
    local gap = ns.Theme.space.s + 2
    local b = CreateFrame("Button", nil, parent)
    b:SetSize(size, size)
    b.icon = Widgets.GlowIcon(b, size)
    b.icon:SetPoint("TOPLEFT", b, "TOPLEFT", 0, 0)
    b.name = Widgets.Words(b, { font = "calmStrong", size = "popBody", color = "link", link = "link", height = 20 })
    b.name:SetPoint("TOPLEFT", b, "TOPLEFT", size + gap, 0)
    local take = itemScripts(b, function(on) b.name:Color(on and "text" or "link") end)
    b.icon:Follow(b)
    function b:Set(itemID, room)
        if itemID ~= self.itemID then self.icon:SetItem(itemID) end
        local high = self.name:Set({ { text = ns.Recipes.ItemName(itemID) } }, room)
        self:SetWidth(size + gap + self.name.wide)
        take(itemID)
        return high
    end
    function b:Spread(height, y)
        if height == self.high and y == self.nameAt then return end
        self.high, self.nameAt = height, y
        self:SetHeight(height)
        self.icon:ClearAllPoints()
        self.icon:SetPoint("TOPLEFT", self, "TOPLEFT", 0, -(height - size) / 2)
        self.name:ClearAllPoints()
        self.name:SetPoint("TOPLEFT", self, "TOPLEFT", size + gap, -y)
    end
    return b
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
    b.icon = Widgets.Icon(b, nil)
    b.icon:SetPoint("LEFT", b, "LEFT", 0, 0)
    b.name = label(b, "", "body", "body", "link")
    b.name:SetWordWrap(false)
    b.name:SetPoint("LEFT", b.icon, "RIGHT", S.xs, 0)
    b.name:SetPoint("RIGHT", b, "RIGHT", 0, 0)

    local take = itemScripts(b, function(on) Widgets.TextColor(b.name, on and "text" or "link") end)
    function b:SetItem(id)
        self.icon:SetItem(id)
        self.name:SetText(id ~= nil and ns.Recipes.ItemName(id) or "")
        sizeItemButton(self)
        take(id)
    end
    function b:SetMaxWidth(width)
        self.maxWidth = width
        sizeItemButton(self)
    end
    b:SetItem(itemID)
    return b
end

-- The name of the one item a card is about, in title letters. It answers to the
-- mouse like every item. Method: Set(itemID, room, sizes): the first of these text
-- sizes in which the name fits the room.
function Widgets.ItemName(parent)
    local b = CreateFrame("Button", nil, parent)
    b.name = label(b, "", "story", "popTitle", "missName")
    b.name:SetWordWrap(false)
    b.name:SetPoint("LEFT", b, "LEFT", 0, 0)
    local take = itemScripts(b, function(on) Widgets.TextColor(b.name, on and "white" or "missName") end)
    function b:Set(itemID, room, sizes)
        b.name:SetText(ns.Recipes.ItemName(itemID))
        local width, size = Widgets.FitText(b.name, "story", sizes, room)
        self:SetSize(width, ns.Theme.size[size] + ns.Theme.space.xs)
        take(itemID)
        return width
    end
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
