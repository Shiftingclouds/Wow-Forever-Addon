local ADDON, ns = ...

ns.VERSION = "0.1.0"

local handlers = {}
local frame = CreateFrame("Frame")
frame:SetScript("OnEvent", function(_, event, ...)
    local list = handlers[event]
    if not list then return end
    for i = 1, #list do
        list[i](...)
    end
end)

-- Register fn to run when the game fires event; fn gets the event's arguments only.
function ns.On(event, fn)
    if not handlers[event] then
        handlers[event] = {}
        frame:RegisterEvent(event)
    end
    handlers[event][#handlers[event] + 1] = fn
end

function ns.Print(msg)
    print(msg)
end

-- The account-wide saved variables, created on first use.
function ns.DB()
    if ForeverCompendiumDB == nil then
        ForeverCompendiumDB = { version = 1, favourites = {}, recents = {}, window = {} }
    end
    return ForeverCompendiumDB
end

SLASH_FOREVERCOMPENDIUM1 = "/fc"
SlashCmdList["FOREVERCOMPENDIUM"] = function(msg)
    ns.Print("Forever Compendium " .. ns.VERSION)
end
