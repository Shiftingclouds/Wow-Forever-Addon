local ADDON, ns = ...

-- Web addresses. The game cannot open a browser, so the address is shown in
-- a small box, selected, ready to copy.
local UI = ns.UI

local WOWHEAD = "https://www.wowhead.com/forever/"
local KINDS = { spell = true, item = true, npc = true }

-- kind is "spell", "item" or "npc"; nil for anything else.
function UI.WowheadURL(kind, id)
    if not KINDS[kind] or type(id) ~= "number" then return nil end
    return WOWHEAD .. kind .. "=" .. string.format("%d", id)
end

-- A page of the Compendium as a Wowhead address: recipes, items, creatures and
-- professions by their number; zones and dungeons by the game's area number
-- (Wowhead's zone pages use it; the data pack carries it as "area"), or by a
-- search for their name when the pack has no number for them. nil for pages
-- that are not about one thing.
local function searchFor(name)
    if type(name) ~= "string" or name == "" then return nil end
    local q = name:gsub("[^%w%-%._~ ]", function(c) return string.format("%%%02X", string.byte(c)) end):gsub(" ", "+")
    return WOWHEAD .. "search?q=" .. q
end

local function placeFor(rec)
    if not rec then return nil end
    if type(rec.area) == "number" then
        return WOWHEAD .. "zone=" .. string.format("%d", rec.area)
    end
    return searchFor(rec.name)
end

local BY_NUMBER = { recipe = "spell", item = "item", npc = "npc", profession = "skill" }

function UI.WowheadFor(page, id)
    local kind = BY_NUMBER[page]
    if kind then
        if type(id) ~= "number" then return nil end
        return WOWHEAD .. kind .. "=" .. string.format("%d", id)
    end
    local data = ns.Data
    if page == "zone" then
        return placeFor(data and data.maps and id ~= nil and data.maps[id] or nil)
    elseif page == "dungeon" then
        return placeFor(ns.Dungeon and ns.Dungeon.Get(id) or nil)
    end
    return nil
end

-- Copy an address straight to the clipboard, when the player has turned that
-- on (/fc copy) and this client has the function. True when it was asked to.
local function copied(url)
    if ns.DB().copyDirect ~= true then return false end
    local fn = _G.CopyToClipboard
    if type(fn) ~= "function" then return false end
    return (pcall(fn, url))
end

-- Hand an address to the player: copied at once and said so, or shown in the
-- box, ready to copy. (The game cannot open a web browser. With the helper in
-- tools/ running on the PC, copying an address opens it there.)
function UI.GiveAddress(url)
    if not url then return end
    if copied(url) then
        if UI.Notice then UI.Notice("Copied. Paste it into your browser.") end
    else
        UI.ShowLink(url)
    end
end

-- A Shift-click on an item: its link goes into the chat box being typed in.
-- True when Shift was down (the click is then used up, whatever came of it).
function UI.ShiftLink(itemID)
    if itemID == nil or not ns.Game.ShiftDown() then return false end
    local link = ns.Game.ItemLink(itemID)
    if not link then
        if UI.Notice then UI.Notice("The game has not loaded that item yet. Try again in a moment.", "warn") end
    elseif not ns.Game.InsertChatLink(link) then
        if UI.Notice then UI.Notice("Open the chat box first, then Shift-click the item.", "warn") end
    end
    return true
end

-- A right-click on a name: its Wowhead address.
function UI.ShowWowhead(page, id)
    UI.GiveAddress(UI.WowheadFor(page, id))
end

local box

local function selectAll()
    box.edit:SetFocus()
    box.edit:HighlightText()
end

local function build()
    local T, W = ns.Theme, ns.Widgets
    local L, S = T.layout, T.space
    box = CreateFrame("Frame", "ForeverCompendiumLinkBox", UIParent)
    box.shape = W.Rounded(box, "window", "bg")
    box:SetSize(L.linkWidth, L.linkHeight)
    box:SetPoint("CENTER", UIParent, "CENTER", 0, 0)
    box:SetFrameStrata("DIALOG")
    box:SetToplevel(true)
    box:SetClampedToScreen(true)
    box:EnableMouse(true)
    box:Hide()
    tinsert(UISpecialFrames, "ForeverCompendiumLinkBox")
    if UI.ScaleWith then UI.ScaleWith(box) end

    local heading = W.Heading(box, "Web address")
    heading:SetPoint("TOPLEFT", box, "TOPLEFT", S.m, -S.m)

    local edit = CreateFrame("EditBox", nil, box)
    edit.shape = W.Rounded(edit, "button", "well", "border")
    edit:SetPoint("TOPLEFT", heading, "BOTTOMLEFT", 0, -S.s)
    edit:SetPoint("RIGHT", box, "RIGHT", -S.m, 0)
    edit:SetHeight(L.button)
    W.Font(edit, "body", "body")
    W.TextColor(edit, "text")
    edit:SetTextInsets(S.s, S.s, 0, 0)
    edit:SetAutoFocus(false)
    edit:SetScript("OnEscapePressed", function() box:Hide() end)
    edit:SetScript("OnEnterPressed", function() box:Hide() end)
    -- the address cannot be edited: typing puts it back and selects it again
    edit:SetScript("OnTextChanged", function(self, userInput)
        if userInput then
            self:SetText(box.url or "")
            self:HighlightText()
        end
    end)
    edit:SetScript("OnEditFocusGained", function(self) self:HighlightText() end)
    edit:SetScript("OnMouseUp", function() selectAll() end)
    box.edit = edit

    -- the game cannot open a web browser; copying the address is the nearest thing
    box.hint = W.Text(box, "Press Ctrl+C, then paste it into your web browser. Escape closes this.", true)
    box.hint:SetPoint("TOPLEFT", edit, "BOTTOMLEFT", 0, -S.s)

    local close = W.Button(box, "Close", function() box:Hide() end)
    close:SetPoint("BOTTOMRIGHT", box, "BOTTOMRIGHT", -S.m, S.m)
    UI.linkBox = box
end

function UI.ShowLink(url)
    if not box then build() end
    box.url = url or ""
    box.edit:SetText(box.url)
    box:Show()
    selectAll()
end
