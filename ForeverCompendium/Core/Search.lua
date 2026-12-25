local ADDON, ns = ...

-- Name search over recipes, items, professions, creatures, zones and dungeons.
-- Game-free; never raises when ns.Data is missing. The list of names is built
-- once per data table; a search then only scans that list.
local Search = {}
ns.Search = Search
Search._builds = 0

local KIND_ORDER = { profession = 1, recipe = 2, item = 3, npc = 4, zone = 5, dungeon = 6 }
local SPACE = 32
local find, byte, sort = string.find, string.byte, table.sort

-- A name or a typed text as it is compared: lower case, no apostrophes, and one
-- space for whatever else stands between words. "zulfarrak" is then Zul'Farrak
-- and "dire maul east" is Dire Maul: East.
local function plain(text)
  text = text:lower():gsub("['`]", ""):gsub("[^%w\128-\255]+", " ")
  return (text:gsub("^ ", ""):gsub(" $", ""))
end

-- One list per field instead of one table per name: with 40,000 names that is
-- half the memory, and a search reads just the lists it needs.
local function add(index, tbl, kind, needParent)
  if not tbl then return end
  local kinds, ids, texts = index.kind, index.id, index.text
  local n = #texts
  for id, rec in pairs(tbl) do
    local name = type(rec) == "table" and rec.name
    -- hidden: the game makers' own test and removed items (marked by the build)
    if type(name) == "string" and not rec.hidden and (not needParent or rec.parent ~= nil) then
      n = n + 1
      kinds[n], ids[n] = kind, id
      -- three names in four are only letters and spaces: spare them the rewriting
      local lower = name:lower()
      texts[n] = (find(lower, "[^%w ]") or find(lower, "  ", 1, true)) and plain(name) or lower
    end
  end
end

local cachedFor, cachedIndex

local function indexOf(data)
  if cachedFor ~= data then
    local index = { kind = {}, id = {}, text = {} }
    add(index, data.recipes, "recipe")
    add(index, data.items, "item")
    add(index, data.professions, "profession")
    add(index, data.npcs, "npc")
    add(index, data.maps, "zone", true)
    add(index, data.dungeons, "dungeon")
    index.tables = { recipe = data.recipes, item = data.items, profession = data.professions,
      npc = data.npcs, zone = data.maps, dungeon = data.dungeons }
    index.usedIn, index.byProduct, index.sources = data.usedIn or {}, data.byProduct or {}, data.sources or {}
    cachedFor, cachedIndex = data, index
    Search._builds = Search._builds + 1
  end
  return cachedIndex
end

-- Build the list of names ahead of the first search, so the first letters
-- typed do not wait for it.
function Search.Prepare()
  if ns.Data then indexOf(ns.Data) end
end

-- True when text holds enough to search for: two characters besides marks
-- ("e." is one letter, and one letter is in nearly every name).
function Search.Enough(text)
  return type(text) == "string" and #plain(text) >= 2
end

-- Where `word` stands in `text` as a whole word (or words), else nil.
local function whole(text, word)
  local from, to = find(text, word, 1, true)
  while from do
    if (from == 1 or byte(text, from - 1) == SPACE) and (to == #text or byte(text, to + 1) == SPACE) then
      return from
    end
    from, to = find(text, word, from + 1, true)
  end
  return nil
end

-- An item no recipe makes or needs and no source is recorded for: its page
-- says nothing.
local function isEmpty(index, i)
  local id = index.id[i]
  return index.kind[i] == "item" and not (index.usedIn[id] or index.byProduct[id] or index.sources[id])
end

-- The groups of results, best first. A material (an item some recipe uses)
-- comes under its own word ("ore": Iron Ore) before names that only begin with
-- the same letters (Orendil); words found apart ("bolt linen") come last.
local BEGINS, MATERIAL_WORD, LETTERS, WORD, INSIDE, APART, APART_INSIDE = 1, 2, 3, 4, 5, 6, 7

local function groupOf(index, i, phrase, from)
  local at = whole(index.text[i], phrase)
  if at == 1 then return BEGINS end
  if at and index.kind[i] == "item" and index.usedIn[index.id[i]] then return MATERIAL_WORD end
  if from == 1 then return LETTERS end
  return at and WORD or INSIDE
end

local function groupOfWords(text, words)
  for i = 1, #words do
    if not whole(text, words[i]) then return APART_INSIDE end
  end
  return APART
end

-- Order inside a group: by name; of equal names the item with something
-- recorded comes before the empty one.
local function orderOf(index)
  local text, kind, id = index.text, index.kind, index.id
  return function(a, b)
    if text[a] ~= text[b] then return text[a] < text[b] end
    if kind[a] ~= kind[b] then return KIND_ORDER[kind[a]] < KIND_ORDER[kind[b]] end
    local emptyA, emptyB = isEmpty(index, a), isEmpty(index, b)
    if emptyA ~= emptyB then return emptyB end
    return id[a] < id[b]
  end
end

local function cut(list, n)
  for i = #list, n + 1, -1 do list[i] = nil end
end

-- The first n of list in order. Two letters can match 15,000 names; sorting
-- them all would stop the game for a moment, so what cannot be among the
-- first n is dropped on the way.
local function firstOf(list, n, before)
  local kept, last = {}, nil
  for i = 1, #list do
    local entry = list[i]
    if not last or before(entry, last) then
      kept[#kept + 1] = entry
      if #kept >= 4 * n then
        sort(kept, before)
        cut(kept, n)
        last = kept[n]
      end
    end
  end
  sort(kept, before)
  cut(kept, n)
  return kept
end

-- The words to look for one by one. "the" is left out when there are others:
-- players say "the deadmines", the game says Deadmines.
local function wordsOf(phrase)
  local words = {}
  for word in phrase:gmatch("%S+") do
    if word ~= "the" then words[#words + 1] = word end
  end
  if #words == 0 then words[1] = phrase end
  -- the longest word is in the fewest names, so it is looked for first
  sort(words, function(a, b) return #a > #b end)
  return words
end

-- { kind, id, name } of the names that hold text, the best first, at most limit
-- (30). kind: only entries of that kind.
function Search.Find(text, limit, kind)
  local data = ns.Data
  if not data or not Search.Enough(text) then return {} end
  limit = limit or 30
  local phrase = plain(text)
  local index = indexOf(data)
  local texts, kinds = index.text, index.kind
  local groups, count = {}, 0
  for group = BEGINS, APART_INSIDE do groups[group] = {} end

  local function put(group, i)
    local list = groups[group]
    list[#list + 1] = i
    count = count + 1
  end

  for i = 1, #texts do
    if not kind or kinds[i] == kind then
      local from = find(texts[i], phrase, 1, true)
      if from then put(groupOf(index, i, phrase, from), i) end
    end
  end
  -- only when that leaves room: the names that hold every word somewhere
  local words = wordsOf(phrase)
  if count < limit and words[1] ~= phrase then
    for i = 1, #texts do
      if not kind or kinds[i] == kind then
        local every = true
        for w = 1, #words do
          if not find(texts[i], words[w], 1, true) then
            every = false
            break
          end
        end
        if every and not find(texts[i], phrase, 1, true) then put(groupOfWords(texts[i], words), i) end
      end
    end
  end

  local before = orderOf(index)
  local out = {}
  for group = BEGINS, APART_INSIDE do
    if #out >= limit then break end
    local best = firstOf(groups[group], limit - #out, before)
    for i = 1, #best do
      local hit, id = kinds[best[i]], index.id[best[i]]
      out[#out + 1] = { kind = hit, id = id, name = index.tables[hit][id].name }
    end
  end
  return out
end
