local ADDON, ns = ...

-- Which of the player's characters can make what, what one of them could use from these bags, and what
-- the bank holds for the crafts at hand. Only characters of the same side and realm: the mail goes no
-- further.
local Crafters = {}
ns.Crafters = Crafters

local function split(key) return key:match("^(.-)%-([^%-]*)$") end

-- Remember the recipes this character knows, by profession.
function Crafters.Learn()
    if not ns.Data or not ns.Game.Character() then return end
    local known, state = ns.State.Mine("recipesKnown"), ns.State.Get()
    for _, p in ipairs(state.professions) do
        local list = {}
        for spell in pairs(ns.State.Known(p.skillLine)) do list[#list + 1] = spell end
        table.sort(list)
        -- an empty answer may only mean the game is not ready yet
        if #list > 0 or known[p.skillLine] == nil then known[p.skillLine] = list end
    end
    known.side = state.faction
end

-- { { key, name, known = { [spell] = true }, count } } of the others that can be written to.
function Crafters.Others()
    local me, side = ns.Game.Character(), ns.State.Get().faction
    local _, realm = split(me or "")
    local out = {}
    for key, lines in pairs(type(ns.DB().recipesKnown) == "table" and ns.DB().recipesKnown or {}) do
        local name, theirs = split(key)
        if type(lines) == "table" and key ~= me and name and theirs == realm and lines.side == side then
            local c = { key = key, name = name, known = {}, count = 0 }
            for line, list in pairs(lines) do
                for _, spell in ipairs(type(line) == "number" and type(list) == "table" and list or {}) do
                    c.known[spell], c.count = true, c.count + 1
                end
            end
            out[#out + 1] = c
        end
    end
    table.sort(out, function(a, b) return a.key < b.key end)
    return out
end

-- The names of the others who know one of these recipes.
function Crafters.Who(recipes)
    local names = {}
    if #recipes == 0 then return names end
    for _, c in ipairs(Crafters.Others()) do
        for _, r in ipairs(recipes) do
            if c.known[r.spell] then names[#names + 1] = c.name break end
        end
    end
    return names
end

-- The recipe an item teaches (a pattern, plans), or nil.
local teaches, teachesFor
function Crafters.Taught(item)
    if teachesFor ~= ns.Data then
        teachesFor, teaches = ns.Data, {}
        for spell, r in pairs(ns.Data and ns.Data.recipes or {}) do
            for _, id in ipairs(r.recipeItems or {}) do teaches[id] = spell end
        end
    end
    return teaches[item] and ns.Recipes.Get(teaches[item]) or nil
end

-- For a pattern: can this character learn it, and who else could or does: { mine = "know"|"now"|"later",
-- know = { names }, could = { names } }
function Crafters.Pattern(item)
    local r = Crafters.Taught(item)
    if not r then return nil end
    local out = { recipe = r, know = {}, could = {} }
    local mine = ns.State.Profession(r.skillLine)
    if ns.State.Knows(r.spell) then out.mine = "know"
    elseif mine and not ns.Recipes.OtherSide(r, ns.State.Get().faction) then
        out.mine = (r.learn or 1) <= mine.skill and "now" or "later"
    end
    local characters = type(ns.DB().characters) == "table" and ns.DB().characters or {}
    for _, c in ipairs(Crafters.Others()) do
        local skills = characters[c.key]
        local skill = type(skills) == "table" and type(skills.profs) == "table" and skills.profs[r.skillLine]
        if c.known[r.spell] then out.know[#out.know + 1] = c.name
        elseif type(skill) == "number" and not ns.Recipes.OtherSide(r, skills.side) then
            out.could[#out.could + 1] = { name = c.name, skill = skill, now = skill >= (r.learn or 1) }
        end
    end
    table.sort(out.could, function(a, b)
        if a.now ~= b.now then return a.now end
        if a.skill ~= b.skill then return a.skill > b.skill end
        return a.name < b.name
    end)
    return out
end

-- What in the bags is worth sending to another character: { { name, items = { { item, count } },
-- stacks = { { bag, slot, item, count } }, text } }, the one with the most first.
function Crafters.ToSend()
    local people, order = {}, {}
    for _, stack in ipairs(ns.Data and ns.Game.BagStacks() or {}) do
        if not stack.bound and not stack.locked then
            local advice = ns.Verdict.For(stack.item, stack.link, false)
            if advice and advice.kind == "send" and advice.to then
                local p = people[advice.to]
                if not p then
                    p = { name = advice.to, items = {}, stacks = {}, byItem = {} }
                    people[advice.to] = p
                    order[#order + 1] = p
                end
                if not p.byItem[stack.item] then
                    p.byItem[stack.item] = { item = stack.item, count = 0 }
                    p.items[#p.items + 1] = p.byItem[stack.item]
                end
                p.byItem[stack.item].count = p.byItem[stack.item].count + stack.count
                p.stacks[#p.stacks + 1] = stack
            end
        end
    end
    for _, p in ipairs(order) do
        local words = {}
        for i, it in ipairs(p.items) do words[i] = it.count .. " " .. ns.Recipes.ItemName(it.item) end
        p.text = table.concat(words, ", ")
    end
    table.sort(order, function(a, b)
        if #a.stacks ~= #b.stacks then return #a.stacks > #b.stacks end
        return a.name < b.name
    end)
    return order
end

-- What the bank has for the pinned batch and for the craft the guide of each profession is at:
-- { { item, count, why } }
function Crafters.FromBank()
    local rows, seen = {}, {}
    local function want(recipe, crafts, why)
        for _, m in ipairs(ns.Counts.Missing(recipe, crafts)) do
            local take = math.min(m.short, ns.Counts.Have(m.item).bank)
            if take > 0 and not seen[m.item] then
                seen[m.item] = true
                rows[#rows + 1] = { item = m.item, count = take, why = why }
            end
        end
    end
    if not ns.Data then return rows end
    local state = ns.State.Get()
    want(ns.Recipes.Get(state.pinned), state.pinnedCrafts, "For your pinned batch")
    for _, p in ipairs(state.professions) do
        for _, step in ipairs(ns.ProfessionView.Steps(p.skillLine, state) or {}) do
            if step.kind == "craft" then
                want(ns.Recipes.Get(step.spell), step.crafts, "For your " .. (ns.Data.professions[p.skillLine].name) .. " guide")
                break
            end
        end
    end
    return rows
end

-- At a trainer: what the guide of the player's professions wants learned now. services: { { index,
-- name, cost } } that can be learned. Returns rows { index, name, cost, from, to, spell }, and how
-- many others there are.
function Crafters.LearnNow(services)
    local rows, others, wanted = {}, 0, {}
    if not ns.Data then return rows, others end
    local state = ns.State.Get()
    for _, p in ipairs(state.professions) do
        for _, step in ipairs(ns.ProfessionView.Steps(p.skillLine, state) or {}) do
            local r = step.kind == "craft" and step.unknown and ns.Recipes.Get(step.spell)
            if r and not wanted[r.name] then wanted[r.name] = { step = step, spell = r.spell } end
        end
    end
    for _, s in ipairs(services) do
        local w = wanted[s.name]
        if w then
            rows[#rows + 1] = { index = s.index, name = s.name, cost = s.cost, from = w.step["from"], to = w.step.to, spell = w.spell }
        else others = others + 1 end
    end
    table.sort(rows, function(a, b) return a.from < b.from end)
    return rows, others
end

local queued
local function later()
    if queued then return end
    queued = true
    C_Timer.After(2, function()
        queued = false
        ns.Guarded("recipes of your characters", Crafters.Learn)
    end)
end
for _, event in ipairs({ "NEW_RECIPE_LEARNED", "TRADE_SKILL_LIST_UPDATE", "SKILL_LINES_CHANGED", "ZONE_CHANGED_NEW_AREA" }) do ns.On(event, later) end
ns.On("PLAYER_LOGOUT", Crafters.Learn)
