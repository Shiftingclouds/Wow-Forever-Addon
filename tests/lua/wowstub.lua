-- Minimal WoW API stand-in: only what Core/ files touch at load time.
WowStub = { printed = {}, frames = {} }

function print(...)
    local parts = {}
    for i = 1, select("#", ...) do
        parts[i] = tostring((select(i, ...)))
    end
    WowStub.printed[#WowStub.printed + 1] = table.concat(parts, " ")
end

function CreateFrame(frameType, name)
    local frame = { events = {}, scripts = {} }
    function frame:RegisterEvent(event) self.events[event] = true end
    function frame:UnregisterEvent(event) self.events[event] = nil end
    function frame:SetScript(kind, fn) self.scripts[kind] = fn end
    function frame:GetScript(kind) return self.scripts[kind] end
    WowStub.frames[#WowStub.frames + 1] = frame
    return frame
end

function WowStub.Fire(event, ...)
    for _, frame in ipairs(WowStub.frames) do
        local handler = frame.scripts.OnEvent
        if frame.events[event] and handler then
            handler(frame, event, ...)
        end
    end
end

SlashCmdList = {}

C_Timer = { After = function(delay, fn) fn() end }

function GetBuildInfo()
    return "1.60.1", "71139"
end
