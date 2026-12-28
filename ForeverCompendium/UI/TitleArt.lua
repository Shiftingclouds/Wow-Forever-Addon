local ADDON, ns = ...

-- The name of the addon at the top of the window (owner's wish, 2026-12-28: "make the edges rainbow too, thin,
-- and make the inner part of the words a moving picture" of falling stars and nebula). The letters are a mask:
-- behind it a nebula drifts, stardust sinks and stars fall; the running rainbow shines through a second mask,
-- the thin line round them. It moves only while it is seen. The shapes are drawn by tools/title_picture.py.
local UI, W = ns.UI, ns.Widgets

local ART = "Interface\\AddOns\\ForeverCompendium\\Art\\"
local EDGE, STAR = ART .. "Title\\edge.tga", ART .. "Title\\star.tga"
local NEBULA, DUST, RAINBOW = ART .. "Cast\\nebula.tga", ART .. "Cast\\dust.tga", ART .. "Night\\rainbow.tga"
local CLAMP = "CLAMPTOBLACKADDITIVE"
local GROUND = { .36, .26, .75 }        -- under the nebula, so that no letter is lost in a dark part of it
local LAP, SHOWN = 1 / 8, .9            -- one rainbow of the eight on the strip; how much of one lies over the name
local STARS, DOWN = 6, .78              -- how many fall; how far down for each step to the right (38 degrees)
local TINTS = { { 1, 1, 1 }, { 1, .86, .97 }, { .86, .93, 1 } }

function UI.TitleArt(parent)
    local f = CreateFrame("Frame", nil, parent)
    local cut, line = f:CreateMaskTexture(), f:CreateMaskTexture()
    cut:SetAllPoints(f)
    line:SetAllPoints(f)
    local function layer(file, blend, alpha, sub, mask, down)
        local t = f:CreateTexture(nil, "ARTWORK", nil, sub)
        t:SetTexture(file, "REPEAT", down or "CLAMP")
        t:SetBlendMode(blend)
        t:SetAlpha(alpha)
        t:AddMaskTexture(mask)
        return t
    end
    f.ground = layer(ns.Theme.texture.flat, "BLEND", 1, -4, cut)
    f.nebula = layer(NEBULA, "BLEND", .62, -3, cut)
    f.cloud = layer(NEBULA, "ADD", .34, -2, cut)            -- runs the other way through the first: it churns
    f.dust = layer(DUST, "ADD", .85, -1, cut, "REPEAT")
    f.edge = layer(RAINBOW, "BLEND", .9, 3, line)
    for _, t in ipairs({ f.ground, f.nebula, f.cloud, f.dust, f.edge }) do t:SetAllPoints(f) end
    W.VertexColor(f.ground, GROUND)
    f.stars = {}
    for i = 1, STARS do
        local t = layer(STAR, "ADD", 1, 1, cut)
        W.VertexColor(t, TINTS[i % #TINTS + 1])
        t:Hide()
        f.stars[i] = { t = t, wait = (i - 1) * .6 }
    end

    local drift, sink, turn = 0, 0, 0
    local function place()
        f.nebula:SetTexCoord(drift, drift + .62, .12, .82)
        f.cloud:SetTexCoord(1.4 - drift * 2, 1.9 - drift * 2, .2, .8)
        f.dust:SetTexCoord(drift, drift + .7, 1 - sink, 1.7 - sink)
        local at = (1 - turn) * LAP                         -- the colours run to the right
        f.edge:SetTexCoord(at, at + LAP * SHOWN, .4, .6)
    end

    -- Each star falls across a part of the name, waits, and falls again somewhere else.
    local function fall(seconds)
        local w, h = f:GetWidth(), f:GetHeight()
        for _, s in ipairs(f.stars) do
            s.wait = s.wait - seconds
            if s.wait <= 0 then
                if not s.y then
                    s.size = h * (.7 + .6 * math.random())
                    s.x, s.y = (w + h) * math.random() - h, s.size / 2
                    s.speed = h * (1.1 + .9 * math.random())
                    s.t:SetSize(s.size, s.size)
                end
                s.x, s.y = s.x + s.speed * seconds, s.y - s.speed * DOWN * seconds
                if s.y < -h - s.size / 2 then
                    s.y, s.wait = nil, .2 + 1.6 * math.random()
                else s.t:SetPoint("CENTER", f, "TOPLEFT", s.x, s.y) end
            end
            s.t:SetShown(s.y ~= nil)
        end
    end

    -- Runs only while the window is open. Switched off, the picture stands still and no star is on it.
    local function step(_, seconds)
        if not (ns.Option("titleMove") and W.Motion()) then
            for _, s in ipairs(f.stars) do
                if s.y then
                    s.y, s.wait = nil, .6
                    s.t:Hide()
                end
            end
            return
        end
        seconds = math.min(seconds, .1) * ns.Option("speed")
        drift, sink, turn = (drift + seconds * .02) % 1, (sink + seconds * .16) % 1, (turn + seconds * .12) % 1
        place()
        fall(seconds)
    end

    -- False when the letters are not there: then the name is written.
    function f:Dress()
        if not self.probe then
            self.probe = self:CreateTexture()
            self.probe:Hide()
        end
        if self.probe:SetTexture(ns.Theme.texture.title) == false then return false end
        cut:SetTexture(ns.Theme.texture.title, CLAMP, CLAMP)
        line:SetTexture(EDGE, CLAMP, CLAMP)
        place()
        self:SetScript("OnUpdate", step)
        return true
    end
    return f
end
