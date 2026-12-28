-- Minimal WoW API stand-in: only what Core/ files touch at load time.
WowStub = { printed = {}, frames = {}, UnknownEvents = {} }

function print(...)
    local parts = {}
    for i = 1, select("#", ...) do
        parts[i] = tostring((select(i, ...)))
    end
    WowStub.printed[#WowStub.printed + 1] = table.concat(parts, " ")
end

function CreateFrame(frameType, name)
    local frame = { events = {}, scripts = {} }
    function frame:RegisterEvent(event)
        if WowStub.UnknownEvents[event] then error("unknown event " .. event) end
        self.events[event] = true
    end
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

-- Timers run immediately unless held; HoldTimers queues them, RunTimers runs the queue.
local held, queue = false, {}
C_Timer = { After = function(delay, fn)
    if held then queue[#queue + 1] = fn else fn() end
end }
function WowStub.HoldTimers() held = true end
function WowStub.PendingTimers() return #queue end
-- one round, and what it starts waits for the next
function WowStub.StepTimers()
    local q = queue
    held, queue = true, {}
    for i = 1, #q do q[i]() end
end
function WowStub.RunTimers()
    held = false
    local q = queue
    queue = {}
    for i = 1, #q do q[i]() end
end

function GetBuildInfo()
    return "1.60.1", "71139"
end
