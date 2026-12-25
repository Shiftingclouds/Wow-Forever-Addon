local ADDON, ns = ...

-- Tiles: a page as a picture with its name and its kind, in a grid that fills its
-- frame. Favourites and Recent on the Suggested page are made of them. Folded, a
-- grid is one row of small pictures that say their name when they are pointed at.
local Widgets = ns.Widgets

local ACROSS = 3                           -- never fewer
local WIDE, HIGH = 118, 92                 -- a tile is about this large before there are more of them
local NAME_ROW, KIND_ROW = 16, 15

-- What stands for a page: an item for an item or for what a recipe makes, else one
-- of our painted pictures.
local PAINTED = { recipe = "recipe", item = "item", zone = "zone", npc = "npc", dungeon = "dungeons",
    crafting = "crafting", farms = "farms" }
function Widgets.DressIcon(icon, page, id)
    local made = page == "recipe" and ns.Recipes.Get(id)
    local item = page == "item" and id or made and made.makes
    if item then
        icon:SetItem(item)
    else
        icon:SetPainted(page == "profession" and Widgets.ProfessionArt(id) or PAINTED[page] or "book")
    end
    return item ~= nil and item ~= false
end

local function nameTip(tile)
    local tip = _G.GameTooltip
    if not (tip and tile.entry) then return end
    local r, g, b = Widgets.Color("text")
    tip:SetOwner(tile, "ANCHOR_TOP")
    tip:SetText(tile.entry.text .. "  \194\183  " .. (tile.entry.note or ""), r, g, b)
    tip:Show()
end

local function hideTip(tile)
    local tip = _G.GameTooltip
    if tip and tip:IsOwned(tile) then tip:Hide() end
end

-- One tile. Methods: SetEntry({ text, note, page, id }), Place(width, height, folded).
function Widgets.Tile(parent)
    local L = ns.Theme.layout
    local t = CreateFrame("Button", nil, parent)
    t:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    t.shape = Widgets.Rounded(t, "card", "clear", "tileLine")
    t.icon = Widgets.GlowIcon(t, L.tileIcon)
    t.name = Widgets.Label(t, "", "calm", "popSmall", "text")
    t.name:SetJustifyH("CENTER")
    t.name:SetWordWrap(true)
    t.name:SetMaxLines(2)
    t.kind_ = Widgets.Label(t, "", "calm", "body", "textDim")
    t.kind_:SetWordWrap(false)
    t:SetScript("OnEnter", function(self)
        self.shape:Color("panelAlt")
        if self.itemID then ns.UI.HoverCard.Show(self, self.itemID)
        elseif self.folded or self.short then nameTip(self) end
    end)
    local function leave(self)
        self.shape:Color("clear")
        hideTip(self)
        if ns.UI.HoverCard.Owner() == self then ns.UI.HoverCard.Hide() end
    end
    t:SetScript("OnLeave", leave)
    t:SetScript("OnHide", leave)
    t:SetScript("OnClick", function(self, button)
        if not self.page then return end
        if button == "RightButton" then
            ns.UI.ShowWowhead(self.page, self.id)
        elseif not (self.itemID and ns.UI.ShiftLink(self.itemID)) then
            ns.UI.Open(self.page, self.id)
        end
    end)
    t.trim = Widgets.Trim(t, 2.25, false, 8)
    Widgets.Rim(t, 8)
    t.icon:Follow(t)

    function t:SetEntry(entry)
        self.entry, self.page, self.id = entry, entry.page, entry.id
        self.itemID = entry.page == "item" and entry.id or nil
        self.framed = Widgets.DressIcon(self.icon, entry.page, entry.id)
        self.kind_:SetText(entry.note or "")
    end

    local function widthOf(text)
        t.name:SetText(text)
        return Widgets.TextWidth(t.name)
    end

    function t:Place(width, height, folded)
        self:SetSize(width, height)
        self.folded = folded
        self.name:SetShown(not folded)
        self.kind_:SetShown(not folded)
        self.icon:Resize(folded and L.foldIcon or self.framed and L.tileItem or L.tileIcon)
        self.icon:ClearAllPoints()
        if folded then
            self.icon:SetPoint("CENTER", self, "CENTER", 0, 0)
            return
        end
        local room = width - 2 * ns.Theme.space.xs
        local text = self.entry.text
        self.name:SetWidth(0)
        local rows = ns.List.WrapText(text, room, widthOf)
        self.short = #rows > 2                            -- cut: pointing at it says the rest
        if #rows == 2 then
            -- the narrowest that still takes two rows: both about as long
            local low, high = room / 2, room
            while high - low > 2 do
                local middle = (low + high) / 2
                local tried, fits = ns.List.WrapText(text, middle, widthOf), true
                for _, row in ipairs(tried) do fits = fits and widthOf(row) <= middle end
                if #tried > 2 or not fits then low = middle else high = middle end
            end
            room = math.ceil(high) + 1
        end
        self.name:SetText(text)
        self.name:SetWidth(room)
        local lines = math.min(#rows, 2)
        self.name:SetHeight(lines * NAME_ROW)
        local top = math.floor((height - L.tileIcon - lines * NAME_ROW - KIND_ROW - 2) / 2)
        self.icon:SetPoint("CENTER", self, "TOP", 0, -(top + L.tileIcon / 2))
        self.name:ClearAllPoints()
        self.name:SetPoint("TOP", self, "TOP", 0, -(top + L.tileIcon + 1))
        self.kind_:ClearAllPoints()
        self.kind_:SetPoint("TOP", self.name, "BOTTOM", 0, -1)
    end
    return t
end

local function layout(grid)
    local L = ns.Theme.layout
    local w, h, gap = grid:GetWidth(), grid:GetHeight(), L.tileGap
    if w <= 0 or h <= 0 then return end
    local across, down, wide, high
    if grid.folded then
        wide, high, down = L.foldTile, L.foldTile, 1
        across = math.max(1, math.floor((w + gap) / (wide + gap)))
    else
        across = math.max(ACROSS, math.floor((w + gap) / (WIDE + gap)))
        down = math.max(1, math.floor((h + gap) / (HIGH + gap)))
        wide, high = (w - (across - 1) * gap) / across, (h - (down - 1) * gap) / down
    end
    local count = math.min(#grid.items, across * down)
    for i = 1, math.max(count, #grid.tiles) do
        local tile = grid.tiles[i]
        if i <= count then
            if not tile then
                tile = Widgets.Tile(grid)
                grid.tiles[i] = tile
            end
            tile:SetEntry(grid.items[i])
            tile:Place(wide, high, grid.folded)
            tile:ClearAllPoints()
            local column, row = (i - 1) % across, math.floor((i - 1) / across)
            if grid.folded then     -- one row, up against the right
                tile:SetPoint("RIGHT", grid, "RIGHT", -(count - i) * (wide + gap), 0)
            else
                tile:SetPoint("TOPLEFT", grid, "TOPLEFT", column * (wide + gap), -row * (high + gap))
            end
            tile:Show()
        else
            tile:Hide()
        end
    end
end

-- A grid of tiles. Methods: SetItems(list of { text, note, page, id }), Fold(on). Its
-- tiles are grid.tiles; those that do not fit are left out.
function Widgets.Tiles(parent)
    local grid = CreateFrame("Frame", nil, parent)
    grid.tiles, grid.items, grid.folded = {}, {}, false
    grid.rows = grid.tiles
    function grid:SetItems(items)
        self.items = items
        layout(self)
    end
    function grid:Fold(on)
        self.folded = on and true or false
        layout(self)
    end
    grid:SetScript("OnSizeChanged", layout)
    return grid
end
