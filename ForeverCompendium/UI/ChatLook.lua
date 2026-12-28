local ADDON, ns = ...

-- The chat box in our look (owner's wish, 2026-12-28): a dark panel with the thin edge in place of the
-- game's grey pictures, the same round the line you type in, tabs that can be seen, and our letters. What is
-- said, its colours, its size and how it fades stay the game's own. Pictures are only hidden, never emptied,
-- and the letters that were there are kept, so "The game's own" brings all back. Hud.lua moves the colours.
local UI, W = ns.UI, ns.Widgets
local Chat = {}
UI.ChatLook = Chat

-- What the game calls the pictures of a chat window (CHAT_FRAME_TEXTURES in its own code).
local PARTS = { "Background", "TopLeftTexture", "BottomLeftTexture", "TopRightTexture", "BottomRightTexture", "LeftTexture", "RightTexture",
    "BottomTexture", "TopTexture" }
local TAB = { "Left", "Middle", "Right", "ActiveLeft", "ActiveMiddle", "ActiveRight", "HighlightLeft", "HighlightMiddle", "HighlightRight" }
local TYPING = { "Left", "Mid", "Right", "FocusLeft", "FocusMid", "FocusRight" }

local LETTERS = "Interface\\AddOns\\ForeverCompendium\\Fonts\\Philosopher-"
local FILES = { story = LETTERS .. "Regular.ttf", bold = LETTERS .. "Bold.ttf" }
local REST = .8                         -- how much of its strength a tab has that is not chosen

local panels = {}                       -- a window, a typing line or a tab -> its pictures; none of ours is kept on theirs
local mine                              -- is our look on them now

local function on(option) return ns.Option("chatColour") ~= "game" and (not option or ns.Option(option)) end

local function panel(frame, room, dx, dy)
    panels[frame] = UI.Plate.New(frame, room, dx, dy)
    return panels[frame]
end

local function show(p, yes) p:Show(yes) end

-- The game sets how strong its window pictures are, but never whether they show; of the tab and the
-- typing line it is the other way round.
local function hide(name, parts, away)
    for _, part in ipairs(parts) do
        local t = _G[name .. part]
        if type(t) == "table" and t.SetShown then t:SetShown(not away) end
    end
end
local function clear(owner, name, parts, away)
    for _, part in ipairs(parts) do
        local t = owner[part] or _G[name .. part]
        if type(t) == "table" and t.SetAlpha then t:SetAlpha(away and 0 or 1) end
    end
end

-- The letters ------------------------------------------------------------------------------------------------

local theirs = {}                       -- what has letters -> the file and the flags the game gave them
-- Ours do not have the signs of these languages.
local function ownFile()
    local file = FILES[ns.Option("chatFont")]
    return file and not W.OtherScript() and file or nil
end

-- The size is the one the game has now: it is set by a right-click on the tab.
local function letters(t)
    if type(t) ~= "table" or not t.GetFont or not t.SetFont then return end
    local want, file, size, flags = ownFile(), t:GetFont()
    if type(file) ~= "string" or type(size) ~= "number" or size <= 0 then return end
    local line = ns.Option("chatOutline")
    local was = theirs[t]
    if not was then
        if not want and not line then return end
        was = { file, flags or "" }
        theirs[t] = was
    end
    t:SetFont(want or was[1], size, line and "OUTLINE" or was[2])
end

-- The tabs --------------------------------------------------------------------------------------------------

local tabFont
-- The small letters of the tabs, a little larger: ours are finer than the game's.
local function lettersOfTabs(font)
    tabFont = tabFont or CreateFont("ForeverCompendiumChatTabFont")
    tabFont:CopyFontObject(font)
    local file, size, flags = font:GetFont()
    if ownFile() and type(size) == "number" and size > 0 then tabFont:SetFont(ownFile() or file, size + 1, flags or "") end
    return tabFont
end

local function opened(tab) return tab.ActiveLeft:IsShown() end

-- A whisper's tab has a colour of its own, and keeps it.
local function words(tab)
    local p = panels[tab]
    local text = p and tab.GetFontString and tab:GetFontString()
    if type(text) ~= "table" then return end
    local own = tab.selectedColorTable
    if p.on and not own then W.TextColor(text, opened(tab) and "white" or "text")
    elseif p.words then
        local c = own or NORMAL_FONT_COLOR
        if c then W.TextColor(text, { c.r, c.g, c.b }) end
        W.Forget(text)
    end
    p.words = p.on
end

-- The game leaves two fifths of a tab, or one fifth, while the mouse is elsewhere. Unseen stays unseen.
local function lift(tab, alpha)
    local p = panels[tab]
    if not p or not p.on or p.lifting or alpha <= 0 then return end
    local least = ns.Option("chatTabSeen") * (opened(tab) and 1 or REST)
    if alpha >= least then return end
    p.lifting = true
    tab:SetAlpha(least)
    p.lifting = nil
end

local function wear(tab)
    local p = panels[tab]
    if not p then return end
    words(tab)
    lift(tab, tab:GetAlpha())
end

local function dressTab(tab, name)
    local p, want = panels[tab], on("chatTabs")
    if not p then
        if not want then return end
        p = UI.TabLook.New(tab, function() return opened(tab) end, 2, -9, -2, 2)
        panels[tab] = p
        hooksecurefunc(tab, "SetAlpha", function(_, alpha) ns.Guarded("chat", lift, tab, alpha) end)
    end
    local changed = want ~= (p.on or false)
    p:Show(want)
    clear(tab, name .. "Tab", TAB, want)
    if tab.GetNormalFontObject then
        p.font = p.font or tab:GetNormalFontObject()
        if type(p.font) == "table" and p.font.GetFont then tab:SetNormalFontObject(want and lettersOfTabs(p.font) or p.font) end
    end
    if changed and not want then tab:SetAlpha(tab.noMouseAlpha or .4) end
    wear(tab)
end

local function dress(f)
    local name = f:GetName()
    local ground = _G[name .. "Background"]
    if type(ground) ~= "table" then return end
    show(panels[f] or panel(f, ground, 0, 0), on())
    hide(name, PARTS, on())
    hide(name .. "ButtonFrame", PARTS, on())
    local box, tab = _G[name .. "EditBox"], _G[name .. "Tab"]
    if type(box) == "table" then
        show(panels[box] or panel(box, box, 5, 5), on("chatType"))
        clear(box, name .. "EditBox", TYPING, on("chatType"))
    end
    if type(tab) == "table" and tab.ActiveLeft then dressTab(tab, name) end
end

-- one: a single colour, or nil for the rainbow, which is at `phase` now
function Chat.Paint(phase, one, moving)
    if not mine or moving and one then return end
    local strength, ground = ns.Option("chatEdge"), ns.Option("chatGround")
    for _, p in pairs(panels) do p:Paint(phase, one, ground, strength, moving) end
end

-- The game has chosen another tab, and given its words their colour again.
function Chat.Chosen(tab)
    if not panels[tab] or not panels[tab].on then return end
    wear(tab)
    UI.Hud.Repaint()
end

function Chat.Any() return next(panels) ~= nil end

local hooked
function Chat.Refresh()
    if type(CHAT_FRAMES) ~= "table" then return end
    for _, name in ipairs(CHAT_FRAMES) do
        if type(_G[name]) == "table" then
            if on() or mine then dress(_G[name]) end
            local box = _G[name .. "EditBox"]
            letters(_G[name])
            letters(box)
            if type(box) == "table" then letters(box.header) end
        end
    end
    mine = on()
    if hooked then return end
    hooked = true
    if type(FCFTab_UpdateColors) == "function" then
        hooksecurefunc("FCFTab_UpdateColors", function(tab) ns.Guarded("chat", Chat.Chosen, tab) end)
    end
    if type(FCF_OpenTemporaryWindow) == "function" then     -- a whisper in a window of its own
        hooksecurefunc("FCF_OpenTemporaryWindow", function() ns.Guarded("chat", UI.Hud.Refresh) end)
    end
end
