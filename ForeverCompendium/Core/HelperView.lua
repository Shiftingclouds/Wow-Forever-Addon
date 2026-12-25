local ADDON, ns = ...

-- Content of the profession helper, the small panel beside the game's
-- profession window: what to make now, how many, what comes next, and where
-- each material comes from. Every word, number and place on the panel is made
-- here; the panel only lays them out. Game-free; reads ns.Data and ns.Game at
-- call time and never raises when either is missing. The levelling path is the
-- profession page's cached one (ProfessionView.Steps), and places are looked up
-- once for where the character stands, so a bag change only counts again.
local HelperView = {}
ns.HelperView = HelperView

local NO_SOURCE = "No source recorded yet"

local function stateProfession(state, skillLine)
  local list = state and state.professions
  for i = 1, list and #list or 0 do
    if list[i].skillLine == skillLine then return list[i] end
  end
  return nil
end

local function recipeName(spell)
  local r = ns.Recipes.Get(spell)
  return (r and r.name) or ("Recipe " .. tostring(spell))
end

local function joined(parts)
  local out = {}
  for i = 1, #parts do out[i] = parts[i].text end
  return table.concat(out)
end

local DOT = "\194\183"     -- ".", between two facts

-- Link parts as rows that fit `room`, broken between words. A name that is a
-- link stays whole when a row has room for it, unless its part is `loose`, and so
-- does a part marked `whole`; a name broken over two rows is a link on both. A
-- hyphen between two words stays with the first ("Enchant Boots -"), and where a
-- row breaks at the dot between two facts the dot goes. widthOf(text) is the
-- width one piece of a row takes. A word wider than a row gets a row to itself;
-- room 0 (a panel not laid out yet) leaves the parts in one row.
function HelperView.WrapParts(parts, room, widthOf)
  if room <= 0 then return { parts } end
  -- the words, each with the pieces it is made of ("Argus," is a name and a comma)
  local words, word, gap = {}, nil, nil
  for i = 1, #parts do
    for space, text in parts[i].text:gmatch("(%s*)(%S*)") do
      if text == "-" and space ~= "" and word then
        text = space .. text
      elseif space ~= "" then
        word, gap = nil, { text = space, part = i }
      end
      if text ~= "" then
        if not word then
          word = { gap = gap }
          words[#words + 1] = word
        end
        word[#word + 1] = { text = text, part = i }
      end
    end
  end
  local function with(row, word)
    local out = {}
    for i = 1, #row do out[i] = { text = row[i].text, part = row[i].part, page = row[i].page, id = row[i].id } end
    local function add(piece)
      local last = out[#out]
      if last and last.part == piece.part then
        last.text = last.text .. piece.text
      else
        local from = parts[piece.part]
        out[#out + 1] = { text = piece.text, part = piece.part, page = from.page, id = from.id }
      end
    end
    if #row > 0 and word.gap then add(word.gap) end
    for i = 1, #word do add(word[i]) end
    return out
  end
  local function fits(row)
    local width = 0
    for p = 1, #row do width = width + widthOf(row[p].text) end
    return width <= room
  end
  -- the last word of the name (or price) this word starts, or nil when it starts none
  local function nameEnd(i)
    local part = words[i][1].part
    if not (parts[part].page or parts[part].whole) or parts[part].loose or (i > 1 and words[i - 1][#words[i - 1]].part == part) then return nil end
    local last = i
    while words[last + 1] and words[last + 1][1].part == part do last = last + 1 end
    return last > i and last or nil
  end
  local rows, row = {}, {}
  local function isDot(i)
    return #words[i] == 1 and words[i][1].text == DOT
  end
  -- the row is full: the next word starts another; `i` is that word
  local function close(i)
    if i > 1 and isDot(i - 1) then
      local last = row[#row]
      last.text = last.text:gsub("%s*" .. DOT .. "$", "")
      if last.text == "" then row[#row] = nil end
    end
    if #row > 0 then rows[#rows + 1] = row end
    row = {}
  end
  for i = 1, #words do
    local last = #row > 0 and nameEnd(i)
    if last then
      local here, alone = row, {}
      for n = i, last do here, alone = with(here, words[n]), with(alone, words[n]) end
      if not fits(here) and fits(alone) then close(i) end
    end
    local longer = with(row, words[i])
    if #row > 0 and not fits(longer) then
      close(i)
      longer = isDot(i) and row or with(row, words[i])
    end
    row = longer
  end
  if #row > 0 then rows[#rows + 1] = row end
  return rows
end

-- How many crafts the bags allow; a recipe with no materials is never short.
local function canMake(r, crafts)
  local mats = r and r.mats
  if not mats or #mats == 0 then return crafts end
  local times
  for i = 1, #mats, 2 do
    local n = math.floor(ns.Counts.Have(mats[i]).bags / (mats[i + 1] or 1))
    if times == nil or n < times then times = n end
  end
  return times or 0
end

-- Where things come from ----------------------------------------------------------

-- The first source of each item, kept until the character stands somewhere else
-- (as exactly as the state notices it) or another data pack is there.
local found, foundAt, foundIn = {}, nil, nil

local function sourceOf(item, state)
  local zone, faction = state and state.zone or {}, state and state.faction
  local at = table.concat({ zone.map or "", zone.x and math.floor(zone.x * 100) or "",
    zone.y and math.floor(zone.y * 100) or "", faction or "" }, ",")
  if at ~= foundAt or ns.Data ~= foundIn then found, foundAt, foundIn = {}, at, ns.Data end
  if found[item] == nil then found[item] = ns.Sources.For(item, zone, faction)[1] or false end
  return found[item] or nil
end

-- A person and a spot as a place on the map, or nil when either is not recorded.
local function placeOf(npc, map, x, y)
  if not (npc and map and x and y) then return nil end
  return { map = map, x = x, y = y, label = ns.Links.To("npc", npc).text }
end

-- What the main button of the card does: its kind and label, and either a place
-- to show on the map or a page of the Compendium to open.
local function mapAction(place)
  return place and { kind = "map", label = "Show on map", place = place } or nil
end

-- An item the game no longer has (the build marks it).
local function isGone(item)
  local rec = ns.Data.items and ns.Data.items[item]
  return rec and rec.gone or false
end

-- Finding an item, the way its row names: a seller who stands somewhere, the recipe
-- that makes it, its farm sites, else its own page. Nil for an item that is gone.
local function findAction(item, state)
  if isGone(item) then return nil end
  local source, name = sourceOf(item, state), ns.Recipes.ItemName(item)
  if source and source.recipe then
    return { kind = "find", label = "How to make " .. name, item = item, page = "recipe", id = source.recipe }
  end
  local action = { kind = "find", label = "Find " .. name, item = item }
  if source and source.kind == "vendor" then action.place = placeOf(source.npc, source.map, source.x, source.y) end
  if not action.place then action.page, action.id = ns.Sources.Farmed(item, source) and "farms" or "item", item end
  return action
end

-- Something to buy and read (a book, a recipe): its seller, or how to find it.
-- Its name is on the card already and can be long.
local function buyAction(item, state, label)
  local action = findAction(item, state)
  if not action then return nil end
  action.label = label
  return mapAction(action.place) or action
end

-- The item that teaches a recipe, or nil.
local function teaches(spell)
  local r = ns.Recipes.Get(spell)
  return r and r.recipeItems and r.recipeItems[1] or nil
end

-- Learning a recipe: from the nearest trainer, or with the item that teaches it.
-- Nobody is sent anywhere for a recipe that may not be in the game yet.
local function learnAction(spell, state)
  local item, r = teaches(spell), ns.Recipes.Get(spell)
  if r and r.unlisted then
    return { kind = "open", label = "Look up the recipe", page = item and "item" or "recipe", id = item or spell }
  end
  local _, trainer = ns.RecipeView.LearnParts(spell, state)
  if trainer then return mapAction(placeOf(trainer.npc, trainer.map, trainer.x, trainer.y)) end
  return item and buyAction(item, state, "Find the recipe") or nil
end

-- How to learn a recipe, for its card: "Learn it first: ...", and for one that
-- somebody sells who and where, what it costs and when he is there. The button
-- leads to him.
local function learnLines(spell, state)
  local first = ns.ProfessionView.LearnFirst(spell, state)
  local item, r = teaches(spell), ns.Recipes.Get(spell)
  local _, trainer = ns.RecipeView.LearnParts(spell, state)
  local source = item and not trainer and not r.unlisted and sourceOf(item, state)
  if not source or source.kind ~= "vendor" then return { first } end
  local sold = ns.Links.Parts(source)
  -- "needs Friendly with Timbermaw Hold" stands above: the seller need not ask for it again
  local above = joined(first)
  for i = 1, #sold do
    local who = not sold[i].page and sold[i].text:match("needs ([^,()]+) reputation")
    if who and above:find("with " .. who, 1, true) then
      local text = sold[i].text
      for _, ask in ipairs({ " (needs %s reputation)", ", needs %s reputation", "needs %s reputation, " }) do
        local from, to = text:find(ask:format(who), 1, true)
        if from then text = text:sub(1, from - 1) .. text:sub(to + 1) break end
      end
      sold[i].text = text
    end
  end
  local price = source.price and ns.Prices.Format(source.price)
  if price and not source.text:find(price, 1, true) then
    sold[#sold + 1] = { text = " " .. DOT .. " " }
    sold[#sold + 1] = { text = "costs " .. price, whole = true }
  end
  -- the seller has a line of his own: the first need not say "sold by a vendor" too,
  -- nor ask for the same favor
  local favor = r.favor and r.favor .. " Merchant's Favor"
  local parts = {}
  for i = 1, #first do
    local part = first[i]
    local only = not (first[i + 1] and first[i + 1].text:find("^ or"))
    if favor and source.text:find(favor, 1, true) and not part.page then
      part = { text = part.text:gsub(" " .. DOT .. " costs " .. favor, "", 1) }
    end
    if not (only and part.text:find("^ sold by an? %a* ?vendor$")) and part.text ~= "" then
      parts[#parts + 1] = part
    end
  end
  return { parts, sold }
end

-- The card for now ------------------------------------------------------------------

-- What a craft gives, by the colour of the recipe at this skill. (n.gain; and
-- n.gainShort, where that would take a second row: the skill now stands at the top.)
local GAIN = { orange = "a point every time", yellow = "a point most times", green = "a point now and then" }
local CAST = "Cast it from the profession window."
local NOT_ONE = "Not enough for one yet."

-- Does the path end at this step (see Path.Build)?
local function ends(step)
  return step.kind == "learn" or step.kind == "trainer"
end

local function canCraft()
  local game = ns.Game
  return game and game.CanCraft and game.CanCraft() and true or false
end

-- A card about a recipe: "Make 11", its name and its picture.
local function recipeCard(kind, spell, crafts)
  local r = ns.Recipes.Get(spell)
  local n = { kind = kind, spell = spell, name = recipeName(spell), page = "recipe", id = spell,
    item = r and r.makes, crafts = crafts, enchant = r and r.enchant and true or false }
  n.lead, n.title = "Make " .. crafts, n.name
  return n, r
end

-- A skill rank to learn. RankWords (which the profession page uses too) knows
-- the level still to reach, the nearest person and the cost.
local function rankCard(step, state)
  local rank = step.rank or {}
  local _, lines, tooLow, who = ns.ProfessionView.RankWords(step, state)
  local there = who and mapAction(placeOf(who.npc, who.map, who.x, who.y))
  local n = { kind = "rank", lines = lines, title = "Learn " .. step.name, art = "professions" }
  local how
  if tooLow then table.remove(lines, 1) end      -- "You need to be level 10 first.": the lead says it
  if rank.how == "trainer" then
    n.lead, n.action = "Time to visit a trainer", there
  elseif rank.how == "book" and rank.item and ns.Data.items and ns.Data.items[rank.item] then
    n.lead, n.item, n.art = "Time to buy a book", rank.item, nil
    how = { { text = "Buy " }, ns.Links.To("item", rank.item), { text = "." } }
    n.action = there or buyAction(rank.item, state, "Find the book")
  elseif rank.how == "book" then
    n.lead, how = "Time for a book", { { text = "It comes from a book." } }
  elseif rank.how == "quest" then
    n.lead = "Time for a quest"
    how = { { text = rank.quest and ("Do the quest " .. rank.quest .. ".") or "It comes from a quest." } }
  else
    n.lead = "To go past skill " .. step.at
    how = tooLow and { { text = n.lead .. "." } } or nil
  end
  if how then table.insert(lines, 1, how) end
  if tooLow then
    -- where to go is worth knowing, but it is no use going yet
    n.lead = "Reach level " .. tooLow .. " first"
    if n.action then n.action.later = true end
  end
  return n
end

-- Where the path ends: the recipe to get next, or that there is none, with every
-- line EndWords has for it.
local function endCard(step, state)
  local parts, lines = ns.ProfessionView.EndWords(step, state)
  local n
  if step.spell then
    n = recipeCard(step.kind, step.spell, 1)
    n.title, n.crafts = "Learn " .. n.name, nil
    n.action = learnAction(step.spell, state)
  else
    n = { kind = step.kind, title = "No better recipe yet", art = "professions" }
  end
  n.lead = step.kind == "trainer" and "Time to visit a trainer" or joined(parts)
  -- the card's title already names the recipe the first line starts with
  local first = lines[1]
  if step.spell and first and first[1] and first[1].text == "Next: " and first[2].id == step.spell then
    lines[1] = {}
    for i = 4, #first do lines[1][i - 3] = first[i] end
    if #lines[1] == 0 then table.remove(lines, 1) end
  end
  n.lines = lines
  return n
end

local GATHERS = { [182] = "Herbs you pick raise", [186] = "Ore you mine raises", [356] = "Fish you catch raise",
  [393] = "Beasts you skin raise" }

-- What stands behind the profession: its whole path, or where it gathers. Fishing
-- has no nodes on its page; its waters are on Farms & gold (`farms`: the kind of site).
local FISHING = 356
local function pathAction(skillLine, kind)
  if skillLine == FISHING then return { kind = "open", label = "Where to fish", page = "farms", farms = "fish" } end
  if kind == "gather" then return { kind = "open", label = "Where to gather", page = "profession", id = skillLine } end
  return { kind = "open", label = "Full path", page = "profession", id = skillLine, full = true }
end

local function gatherCard(skillLine)
  return { kind = "gather", lead = "Nothing to make here", title = "Go and gather", art = "farms",
    lines = { { { text = (GATHERS[skillLine] or "What you gather raises") .. " this skill, not crafting." } } },
    action = pathAction(skillLine, "gather") }
end

-- What the character has of an item outside the bags: in the bank, with others.
local function elsewhere(item)
  local own = ns.Counts.Have(item)
  return own.bank, own.alts
end

-- The first material that has to be found: the bags are short of it, and what lies in
-- the bank or with another character is not enough. first: an item to look at before the
-- others. Nil when everything is owned.
local function firstToFind(r, crafts, first)
  local missing = ns.Counts.Missing(r, crafts)
  local found
  for i = 1, #missing do
    local m = missing[i]
    if m.short > 0 then
      local bank, alts = elsewhere(m.item)
      if m.short > bank + alts and (found == nil or m.item == first) then found = m.item end
    end
  end
  return found
end

-- A line for the first material of the step that lies in the bank, else with another
-- character: { item, source } as in Suggest.Plan; nil when none does.
local function stockNeed(r, crafts)
  local missing, best = ns.Counts.Missing(r, crafts), nil
  for i = 1, #missing do
    local m = missing[i]
    if m.short > 0 then
      local bank, alts = elsewhere(m.item)
      if bank > 0 or (alts > 0 and best == nil) then
        best = { item = m.item, source = { kind = "stock", text = ns.Suggest.Stock(m.short, bank, alts) } }
        if bank > 0 then return best end
      end
    end
  end
  return best
end

-- What lies in the bank or with another character, with the item's name as a link:
-- "Take 2 Coarse Thread from your bank." (Suggest.Plan's words, which stand beside
-- the name elsewhere).
local function stockParts(need)
  local before, after = need.source.text:match("^(%D*%d+)(.*)$")
  if not before then return { { text = need.source.text } } end
  return { { text = before .. " " }, { text = ns.Recipes.ItemName(need.item), page = "item", id = need.item },
    { text = after } }
end

local function craftCard(step, skill, state)
  local n, r = recipeCard("craft", step.spell, step.crafts)
  n["from"], n.to = step["from"], step.to
  n.colour = r and ns.Recipes.Colour(r, step["from"]) or "orange"
  local gives = GAIN[n.colour] and (", " .. n.colour .. ": " .. GAIN[n.colour]) or ""
  n.gain = "Skill " .. n["from"] .. " to " .. n.to .. gives
  n.gainShort = "To skill " .. n.to .. gives
  if step.unknown then
    -- the character does not know it yet: nothing to craft, say how to learn it
    n.unknown = true
    n.canMake, n.craftCount = 0, 0
    n.lines = learnLines(step.spell, state)
    n.action = learnAction(step.spell, state)
    return n
  end
  n.canMake = canMake(r, step.crafts)
  -- Each craft gives at most one skill point, so a batch of (to - skill)
  -- can never run past the skill where this recipe stops being the best:
  -- no stop function is needed (the game may not have one).
  n.craftCount = n.enchant and 0 or math.max(0, math.min(n.canMake, step.to - skill))
  if n.enchant and n.canMake > 0 then n.lines = { { { text = CAST } } } end
  local why = {}
  if n.canMake < step.crafts then
    local need = stockNeed(r, step.crafts)
    if need then
      n.lines = n.lines or {}
      n.lines[#n.lines + 1] = stockParts(need)
    end
  end
  if n.canMake == 0 then
    local item = firstToFind(r, 1) or firstToFind(r, step.crafts)
    n.action = item and findAction(item, state) or nil
    why[1] = NOT_ONE
  else
    local button = not n.enchant and canCraft()
    if button and n.craftCount > 0 then n.action = { kind = "craft", label = "Craft " .. n.craftCount } end
    if n.canMake < step.crafts or not (button or n.enchant) then
      why[1] = "You have enough for " .. n.canMake .. "."
    end
    if button and n.craftCount < math.min(step.crafts, n.canMake) then
      why[#why + 1] = n.craftCount .. " at a time, so none are wasted."
    end
  end
  n.why = #why > 0 and table.concat(why, " ") or nil
  return n
end

-- The same fixed batch the player sees on Suggested. Keep it independent
-- of the next skill breakpoint, even when both goals use the same recipe.
local function pinnedCard(plan, state)
  local n, r = recipeCard("craft", plan.spell, plan.crafts)
  n.pinned, n.unknown = true, not plan.known
  n.canMake, n.craftCount = math.min(plan.crafts, canMake(r, plan.crafts)), 0
  local lines, need = {}, plan.next
  if n.unknown then lines = learnLines(plan.spell, state) end
  if need then
    -- what lies in the bank or with another character comes before buying more
    if need.source and need.source.kind == "stock" then lines[#lines + 1] = stockParts(need) end
    n.why = n.canMake .. " of " .. plan.crafts .. (plan.crafts == 1 and " craft ready." or " crafts ready.")
  end
  if n.unknown then n.action = learnAction(plan.spell, state) end
  if not n.action and need then
    local item = firstToFind(r, plan.crafts, need.item)
    n.action = item and findAction(item, state) or nil
  end
  if not n.unknown and not need then
    if n.enchant then
      lines[1] = { { text = CAST } }
    else
      n.craftCount = plan.crafts
      n.why = "Ready in bags. Makes " .. (r.makesCount or 1) * plan.crafts .. "."
      if canCraft() then n.action = { kind = "craft", label = "Craft " .. n.craftCount } end
    end
  end
  n.lines = #lines > 0 and lines or nil
  return n
end

local function nowCard(step, skill, state)
  if step == nil then
    return { kind = "done", lead = "Skill " .. skill, title = "Nothing left to level", art = "favourites" }
  end
  if step.kind == "rank" then return rankCard(step, state) end
  if ends(step) then return endCard(step, state) end
  return craftCard(step, skill, state)
end

-- What comes after --------------------------------------------------------------------

-- parts: "Then <what>", with links; sub: a small plain line under it, or nil; brief:
-- what is left of that line when the name takes two rows (the rest is on the card
-- when this step's turn comes).
local function afterCard(step, gather, state)
  if step == nil then return nil end
  local r = step.spell and ns.Recipes.Get(step.spell)
  local recipe = step.spell and { text = recipeName(step.spell), page = "recipe", id = step.spell, loose = true }
  local after = { kind = step.kind, spell = step.spell, item = r and r.makes, art = not r and "professions" or nil }
  local at = "At skill " .. tostring(step.at)
  if step.kind == "craft" then
    after.parts = { { text = step.unknown and "Then learn " or "Then " }, recipe }
    after.sub = "Make " .. step.crafts .. ", skill " .. step["from"] .. " to " .. step.to
  elseif step.kind == "rank" then
    local rank = step.rank or {}
    local words, _, tooLow = ns.ProfessionView.RankWords(step, state)
    at = at .. (tooLow and ", level " .. tooLow or "")
    after.sub = at
    if rank.how == "book" and words[2] then
      after.parts = { { text = "Then buy the " }, { text = step.name .. " book", page = "item", id = rank.item } }
      after.item = rank.item
    elseif rank.how == "quest" and rank.quest then
      after.parts = { { text = "Then do the quest " .. rank.quest } }
      after.sub, after.brief = "For " .. step.name .. ", at" .. at:sub(3), at
    else
      -- the same instruction, without its capital
      after.parts = words
      words[1].text = "Then " .. words[1].text:sub(1, 1):lower() .. words[1].text:sub(2)
    end
  elseif gather then
    -- a gathering skill rises from nodes: never send a gatherer to a trainer for recipes
    after.parts, after.art = { { text = "Then gather to raise your skill" } }, "farms"
  elseif step.kind == "trainer" then
    after.parts = { { text = "Then learn " }, recipe }
    after.sub = at .. ", from a trainer"
  else
    local why = "your trainer has " .. (step.teach and "only green recipes" or "nothing more")
    after.parts = recipe and { { text = "Then learn " }, recipe } or { { text = "Then " .. why } }
    after.sub = at .. (recipe and " " .. why or "")
    after.brief = recipe and at or nil
  end
  after.text = joined(after.parts)
  return after
end

-- The materials -------------------------------------------------------------------------

-- What one of an item costs: "50c each" ("3s for 200" for arrows) when it is what this
-- seller asks (true then), else with who asks it, "Auctionator: 1s 20c each"; and the
-- copper. nil when nobody who deals with this side has a price.
local function priceText(item, source, faction)
  local cost, kind = ns.Prices.Cost(item, faction)
  if not cost then return nil end
  local stack = kind == "vendor" and ns.Prices.Stack(item)
  if kind == "vendor" and source and source.kind == "vendor" then
    local own = source.price or cost
    return own == cost and stack or ns.Prices.Format(own) .. " each", true, own
  end
  return (kind == "vendor" and "Vendor: " or "Auctionator: ") .. (stack or ns.Prices.Format(cost) .. " each"), false, cost
end

-- "12 in your bank", "5 in your bank, 7 with other characters".
local function storedText(bank, alts)
  local out = {}
  if bank > 0 then out[1] = bank .. " in your bank" end
  if alts > 0 then out[#out + 1] = alts .. " with other characters" end
  return table.concat(out, ", ")
end

-- "Sold by ..., Westfall, 50c each": where to get it, with what one costs.
local function howParts(row, source, sellers)
  if row.short <= 0 then return { { text = "You have all of it" } } end
  if row.toFind <= 0 then return { { text = row.stored } } end
  local parts = source and ns.Links.Parts(source) or { { text = NO_SOURCE } }
  if row.stored then table.insert(parts, 1, { text = row.stored .. ". " }) end
  if row.price then
    parts[#parts + 1] = { text = sellers and ", " or ". " }
    parts[#parts + 1] = { text = row.price, whole = true }
  end
  return parts
end

local function detailRows(now, state)
  local rows = {}
  local r = ns.Recipes.Get(now.spell)
  local missing = ns.Counts.Missing(r, now.crafts)
  for i = 1, #missing do
    local m = missing[i]
    local source = sourceOf(m.item, state)
    local row = { item = m.item, name = ns.Recipes.ItemName(m.item), need = m.need, have = m.have,
      short = m.short, toFind = m.short, source = source, where = source and source.text or NO_SOURCE }
    if m.short > 0 then
      local bank, alts = elsewhere(m.item)
      if bank + alts > 0 then
        row.stored, row.toFind = storedText(bank, alts), math.max(0, m.short - bank - alts)
      end
    end
    local sellers
    row.price, sellers, row.cost = priceText(m.item, source, state and state.faction)
    row.how = howParts(row, source, sellers)
    rows[#rows + 1] = row
  end
  return rows
end

-- What the missing materials cost together, as far as they have a price; nil when
-- none has. What lies in the bank or with another character is not bought.
local function totalLine(rows)
  local sum, more = 0, ""
  for i = 1, #rows do
    local row = rows[i]
    if row.toFind > 0 then
      if row.cost then sum = sum + row.toFind * row.cost else more = " and more" end
    end
  end
  return sum > 0 and ns.Prices.Format(sum) .. more .. " still to buy" or nil
end

-- The card beside an item ---------------------------------------------------------------------

local HOVER_ROWS = 3
-- The painted picture beside each kind of source; what a profession makes has its own.
local SOURCE_ART = { vendor = "gold", gather = "farms", skin = "skinning", disenchant = "enchanting", drop = "npc",
  world = "npc", quest = "book" }

-- An item in a few words: title, have ("6 in bags, 12 in the bank"), rows { text,
-- art or skillLine }: the first places it comes from and what one costs, three in
-- all, and more ("3 more places: click to see all") or nil.
function HelperView.Hover(itemID, state)
  local have = ns.Counts.Have(itemID)
  local sources = ns.Sources.For(itemID, state and state.zone, state and state.faction)
  local view = { title = ns.Recipes.ItemName(itemID), rows = {},
    have = have.bags .. " in bags, " .. have.bank .. " in the bank" }
  view.grade, view.lack = ns.Reach.Item(itemID, state)
  local rows = view.rows
  local price, sellers = priceText(itemID, sources[1], state and state.faction)
  local places = math.min(#sources, price and not sellers and HOVER_ROWS - 1 or HOVER_ROWS)
  for i = 1, places do
    local source = sources[i]
    local r = source.kind == "craft" and ns.Recipes.Get(source.recipe)
    rows[i] = { text = source.text, art = not r and (SOURCE_ART[source.kind] or "item") or nil,
      skillLine = r and r.skillLine or nil }
  end
  if #sources == 0 then rows[1] = { text = NO_SOURCE, art = "item" } end
  if sellers then
    rows[1].text = rows[1].text .. ", " .. price
  elseif price then
    rows[#rows + 1] = { text = price, art = "gold" }
  end
  local more = #sources - places
  if more > 0 then view.more = more .. (more == 1 and " more place" or " more places") .. ": click to see all" end
  return view
end

-- All of it --------------------------------------------------------------------------------

-- The view of a profession at the character's skill, or nil when they do not
-- have it:
--   name, far ("62 of 150"), skill, max
--   pin: the plan of the pinned recipe when it is one of this profession's
--   now: the card for now: lead, title (page and id when it is a link), item or
--     art (its picture), gain (the skill line, in the colour `colour`; gainShort
--     where there is no room for it), lines (link parts each), action (the main
--     button, a quiet one when it is for `later`), why (under it)
--   next: what comes after, or nil; path: the small button beside it, as an action
--   details, readyText, total: the materials
-- skillMode: the player asked for the skill path although a recipe is pinned.
function HelperView.Build(skillLine, state, skillMode)
  local data = ns.Data
  if not data then return nil end
  local prof = data.professions and data.professions[skillLine]
  local mine = stateProfession(state, skillLine)
  if not prof or not mine then return nil end
  local kind = prof.kind or "craft"
  local view = { skillLine = skillLine, kind = kind, name = prof.name or ("Profession " .. tostring(skillLine)),
    skill = mine.skill, max = mine.max, far = mine.skill .. " of " .. mine.max }
  local pinned = state.pinned and ns.Recipes.Get(state.pinned)
  if pinned and pinned.skillLine == skillLine then view.pin = ns.Suggest.Plan(state) end
  if view.pin and not skillMode then
    view.now = pinnedCard(view.pin, state)
  else
    local steps, costMode = ns.ProfessionView.Steps(skillLine, state)
    if not steps then return nil end
    view.costMode = costMode
    local gather = kind == "gather"
    if gather and steps[1] and ends(steps[1]) then
      view.now = gatherCard(skillLine)
    else
      view.now = nowCard(steps[1], mine.skill, state)
      view["next"] = afterCard(steps[2], gather, state)
    end
  end
  view.path = pathAction(skillLine, kind)
  view.now.text = view.now.lead .. " " .. view.now.title
  view.details = view.now.kind == "craft" and detailRows(view.now, state) or {}
  local ready = 0
  for i = 1, #view.details do
    if view.details[i].short <= 0 then ready = ready + 1 end
  end
  view.readyText = ready .. " of " .. #view.details .. " ready"
  view.total = totalLine(view.details)
  return view
end
