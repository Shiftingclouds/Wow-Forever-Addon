local ADDON, ns = ...

-- The chat box in our look (owner's wish, 2026-12-28): a dark panel with the thin edge in place of the
-- game's grey pictures, the same round the line you type in, and a line under the chosen tab. What is
-- said, its colours, its size and how it fades stay the game's own. Only pictures are touched, and only
-- hidden, never emptied, so "The game's own" brings them back at once. Hud.lua moves the colours.
local UI, W = ns.UI, ns.Widgets
local Chat = {}
UI.ChatLook = Chat

-- What the game calls the pictures of a chat window (CHAT_FRAME_TEXTURES in its own code).
local PARTS = { "Background", "TopLeftTexture", "BottomLeftTexture", "TopRightTexture", "BottomRightTexture", "LeftTexture", "RightTexture",
    "BottomTexture", "TopTexture" }
local TAB = { "Left", "Middle", "Right", "ActiveLeft", "ActiveMiddle", "ActiveRight" }
local TYPING = { "Left", "Mid", "Right", "FocusLeft", "FocusMid", "FocusRight" }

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

local function underline(tab)
    local p = panels[tab]
    if p then p.lines[1]:SetShown(on("chatTabs") and tab.ActiveLeft ~= nil and tab.ActiveLeft:IsShown()) end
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
    if type(tab) == "table" and tab.ActiveLeft then
        if not panels[tab] then
            local t = tab:CreateTexture(nil, "ARTWORK")
            t:SetTexture(ns.Theme.texture.flat)
            t:SetHeight(2)
            t:SetPoint("BOTTOMLEFT", tab, "BOTTOMLEFT", 6, 3)
            t:SetPoint("BOTTOMRIGHT", tab, "BOTTOMRIGHT", -6, 3)
            panels[tab] = setmetatable({ lines = { t } }, UI.Plate)
        end
        clear(tab, name .. "Tab", TAB, on("chatTabs"))
        underline(tab)
    end
end

-- one: a single colour, or nil for the rainbow, which is at `phase` now
function Chat.Paint(phase, one, moving)
    if not mine or moving and one then return end
    local strength, ground = ns.Option("chatEdge"), ns.Option("chatGround")
    for _, p in pairs(panels) do p:Paint(phase, one, ground, strength, moving) end
end

function Chat.Any() return next(panels) ~= nil end

local hooked
function Chat.Refresh()
    if type(CHAT_FRAMES) ~= "table" or not on() and not mine then return end
    for _, name in ipairs(CHAT_FRAMES) do
        if type(_G[name]) == "table" then dress(_G[name]) end
    end
    mine = on()
    if hooked then return end
    hooked = true
    if type(FCFTab_UpdateColors) == "function" then
        hooksecurefunc("FCFTab_UpdateColors", function(tab) ns.Guarded("chat", underline, tab) end)
    end
    if type(FCF_OpenTemporaryWindow) == "function" then     -- a whisper in a window of its own
        hooksecurefunc("FCF_OpenTemporaryWindow", function() ns.Guarded("chat", UI.Hud.Refresh) end)
    end
end
