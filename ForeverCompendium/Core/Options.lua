local ADDON, ns = ...

-- The settings with a value of their own (owner's request, 2026-12-28: switch anything off, and adjust
-- size, looks, text and behaviour). Only what differs from the default is saved, in db.options, and
-- only a value from the list here is ever used. Older settings keep the places they had in ns.DB().
local Options = {}
ns.Options = Options

local function sizes(first)
    local list = { { .8, "80%" }, { .9, "90%" }, { 1, "100%" }, { 1.1, "110%" }, { 1.25, "125%" }, { 1.5, "150%" } }
    if first then table.insert(list, 1, first) end
    return list
end

local function hud(default)
    return { default, { { "game", "The game's own" }, { "rainbow", "Rainbow" }, { "purple", "Purple" }, { "pink", "Pink" }, { "blue", "Blue" },
        { "ice", "Ice" }, { "green", "Green" }, { "gold", "Gold" }, { "silver", "Silver" }, { "class", "My class" } } }
end

-- key -> its default, and the values there are with what to call them; true and false have no list
local KNOWN = {
    -- looks
    popScale = { 0, sizes({ 0, "As the window" }) },
    guideScale = { 1, sizes() },
    townScale = { 1, sizes() },
    ground = { 1, { { 1, "Solid" }, { .9, "90%" }, { .8, "80%" }, { .65, "65%" }, { .5, "50%" } } },
    edges = { .85, { { 0, "Only under the mouse" }, { .5, "Soft" }, { .85, "Normal" }, { 1, "Bright" } } },
    speed = { 1, { { .4, "Slow" }, { 1, "Normal" }, { 2, "Fast" } } },
    -- text
    textSize = { 0, { { -1, "Small" }, { 0, "Normal" }, { 1, "Large" }, { 2, "Largest" } } },
    font = { "story", { { "story", "Storybook" }, { "bold", "Storybook bold" }, { "game", "The game's own" }, { "narrow", "Narrow" } } },
    brightText = { false },
    titleMove = { true }, lagWatch = { true },
    -- features
    tipAdvice = { true }, cardAdvice = { true },
    -- herbs and veins on the maps
    nodesMap = { true }, nodesMini = { true }, nodesKnown = { true }, nodesEasy = { true }, nodesLearn = { true },
    nodesFor = { "mine", { { "mine", "My professions" }, { "all", "All herbs and veins" } } },
    nodeSize = { 14, { { 10, "Small" }, { 14, "Normal" }, { 18, "Large" }, { 24, "Largest" } } },
    -- the small helpers
    fishBar = { true }, fishLure = { true }, fishLoud = { false },
    cooldownAlert = { true }, mailCard = { true }, bankCard = { true }, trainerCard = { true }, trackHint = { true },
    goalCard = { true }, paid = { true }, dustAdvice = { true },
    -- the action bars, and selling
    -- the game's menu buttons, bags, bar trim and minimap
    hudMenu = hud("rainbow"), hudBags = hud("rainbow"), hudTrim = hud("purple"), hudMap = hud("rainbow"),
    mapShape = { "round", { { "round", "Round" }, { "square", "Square" } } }, mapTrim = hud("purple"), mapIcons = hud("purple"), barBags = { true },
    chatColour = hud("rainbow"), chatType = { true }, chatTabs = { true },
    chatTabSeen = { .85, { { 0, "As the game" }, { .6, "Half" }, { .85, "Clear" }, { 1, "Always full" } } },
    chatFont = { "bold", { { "bold", "Storybook bold" }, { "story", "Storybook" }, { "game", "The game's own" } } }, chatOutline = { false },
    chatGround = { .55, { { 0, "None" }, { .3, "Light" }, { .55, "Normal" }, { .8, "Dark" } } },
    chatEdge = { .7, { { 0, "None" }, { .4, "Faint" }, { .7, "Normal" }, { 1, "Bright" } } },
    -- buff icons, tooltips, the quest list, the bag windows
    buffColour = hud("rainbow"), buffGlow = { .85, { { .35, "Faint" }, { .6, "Soft" }, { .85, "Normal" }, { 1, "Bright" } } },
    buffShape = { "bars", { { "bars", "As my action buttons" }, { "soft", "Soft square" }, { "round", "Round" }, { "hexagon", "Hexagon" }, { "octagon", "Octagon" }, { "diamond", "Diamond" } } },
    tipColour = hud("rainbow"), tipGround = { .9, { { .6, "Light" }, { .75, "Medium" }, { .9, "Dark" }, { 1, "Solid" } } },
    tipEdge = { .7, { { 0, "None" }, { .4, "Faint" }, { .7, "Normal" }, { 1, "Bright" } } },
    trackColour = hud("rainbow"), trackGround = { .45, { { 0, "None" }, { .25, "Light" }, { .45, "Normal" }, { .75, "Dark" } } },
    trackEdge = { .6, { { 0, "None" }, { .35, "Faint" }, { .6, "Normal" }, { 1, "Bright" } } },
    bagColour = hud("rainbow"), bagTabs = { true }, bagGround = { .95, { { .6, "Light" }, { .8, "Medium" }, { .95, "Dark" }, { 1, "Solid" } } },
    bagEdge = { .8, { { 0, "None" }, { .4, "Faint" }, { .8, "Normal" }, { 1, "Bright" } } },
    bagSky = { .8, { { 0, "None" }, { .4, "Faint" }, { .8, "Normal" }, { 1, "Bright" } } },
    hudDeep = { 1, { { .5, "Light" }, { .75, "Medium" }, { 1, "Full" } } },
    hudLift = { .85, { { .3, "Dim" }, { .6, "Soft" }, { .85, "Normal" }, { 1, "Bright" } } },
    hudRing = { .75, { { .4, "Faint" }, { .75, "Normal" }, { 1, "Bright" } } },
    barGlow = { 1, { { .35, "Faint" }, { .65, "Soft" }, { 1, "Bright" } } }, xpGlow = { 1, { { .35, "Faint" }, { .65, "Soft" }, { 1, "Bright" } } },
    btnColour = hud("rainbow"), btnGround = { 1, { { .6, "Light" }, { .8, "Medium" }, { 1, "Solid" } } },
    btnEdge = { .75, { { 0, "None" }, { .4, "Faint" }, { .75, "Normal" }, { 1, "Bright" } } }, btnWords = { true }, btnCross = { true },
    barLook = { true }, barSmall = { true }, barShine = { true },
    barShape = { "diamond", { { "diamond", "Diamond" }, { "round", "Round" }, { "hexagon", "Hexagon" }, { "octagon", "Octagon" }, { "soft", "Soft square" } } },
    barEdge = { "thin", { { "thin", "Thin" }, { "bold", "Bold" } } },
    barColour = { "rainbow", { { "rainbow", "Rainbow" }, { "class", "My class" }, { "silver", "Silver" } } },
    -- the experience bar
    xpLook = { "rainbow", { { "rainbow", "Rainbow" }, { "nebula", "Nebula" }, { "aurora", "Aurora" }, { "fire", "Fire" }, { "frost", "Frost" }, { "gold", "Gold" },
        { "purple", "Purple" }, { "pink", "Pink" }, { "forest", "Forest" }, { "class", "My class" }, { "game", "The game's own" } } },
    xpSpeed = { 1, { { 0, "Still" }, { .5, "Slow" }, { 1, "Normal" }, { 2, "Fast" } } },
    xpDust = { true }, xpStar = { true }, xpStarSize = { 1, { { .6, "Small" }, { 1, "Normal" }, { 1.6, "Large" } } }, xpRest = { false },
    xpTextSize = { 1, { { .8, "Small" }, { 1, "Fits the bar" }, { 1.3, "Large" } } }, xpShade = { .6, { { 0, "None" }, { .35, "Light" }, { .6, "Normal" }, { .85, "Dark" } } },
    xpText = { "off", { { "off", "None" }, { "percent", "Percent" }, { "left", "Still to go" }, { "all", "All of it" } } },
    -- your own frame, your target's and the others, with their bars
    unitColour = hud("rainbow"), unitPlayer = { true }, unitTarget = { true }, unitOthers = { true },
    healthLook = { "aurora", { { "rainbow", "Rainbow" }, { "nebula", "Nebula" }, { "aurora", "Aurora" }, { "fire", "Fire" }, { "frost", "Frost" }, { "gold", "Gold" },
        { "purple", "Purple" }, { "pink", "Pink" }, { "forest", "Forest" }, { "class", "Who it is" }, { "game", "The game's own" } } },
    manaLook = { "nebula", { { "rainbow", "Rainbow" }, { "nebula", "Nebula" }, { "aurora", "Aurora" }, { "fire", "Fire" }, { "frost", "Frost" }, { "gold", "Gold" },
        { "purple", "Purple" }, { "pink", "Pink" }, { "forest", "Forest" }, { "kind", "Mana, rage, energy" }, { "game", "The game's own" } } },
    healthFx = { "meteor", { { "none", "None" }, { "meteor", "Shooting stars" }, { "dust", "Star dust" }, { "shimmer", "Shimmer" } } },
    manaFx = { "dust", { { "none", "None" }, { "meteor", "Shooting stars" }, { "dust", "Star dust" }, { "shimmer", "Shimmer" } } },
    unitStar = { true }, unitGlow = { .85, { { .5, "Soft" }, { .85, "Normal" }, { 1, "Bright" } } },
    unitSpeed = { 1, { { 0, "Still" }, { .5, "Slow" }, { 1, "Normal" }, { 2, "Fast" } } },
    -- the effect behind the mouse
    cursorFx = { "rainbow", { { "off", "Off" }, { "lot", "Surprise me" }, { "rainbow", "Rainbow" }, { "aurora", "Aurora" }, { "galaxy", "Galaxy" }, { "comet", "Comet" },
        { "stars", "Stars" }, { "sparkles", "Sparkles" }, { "gold", "Gold dust" }, { "purple", "Purple" }, { "mist", "Mist" },
        { "fire", "Fire" }, { "frost", "Frost" }, { "arcane", "Arcane" }, { "storm", "Storm" }, { "shadow", "Shadow" },
        { "hearts", "Hearts" }, { "bubbles", "Bubbles" }, { "blossom", "Blossom" }, { "nature", "Leaves" } } },
    cursorSize = { 1, { { .6, "Small" }, { 1, "Normal" }, { 1.7, "Large" }, { 2.8, "Largest" } } },
    cursorLong = { 1, { { .6, "Short" }, { 1, "Normal" }, { 1.7, "Long" } } },
    cursorSoft = { .75, { { .4, "Faint" }, { .75, "Soft" }, { 1, "Bright" } } },
    cursorMuch = { 1, { { 0, "None" }, { .5, "A few" }, { 1, "Normal" }, { 2, "Lots" } } },
    cursorCalm = { false }, cursorClick = { false },
    -- the light under the mouse
    cursorLight = { "off", { { "off", "Off" }, { "soft", "Glow" }, { "ring", "Ring" }, { "rings", "Two rings" }, { "sparkle", "Star" },
        { "rune", "Rune circle" }, { "flower", "Flower" }, { "heart", "Heart" }, { "moon", "Moon" } } },
    cursorTint = { "ribbon", { { "ribbon", "As the effect" }, { "rainbow", "Rainbow" }, { "purple", "Purple" }, { "pink", "Pink" }, { "red", "Red" },
        { "blue", "Blue" }, { "ice", "Ice" }, { "green", "Green" }, { "gold", "Gold" }, { "white", "White" } } },
    cursorLightSize = { 1, { { .6, "Small" }, { 1, "Normal" }, { 1.5, "Large" }, { 2.2, "Largest" } } },
    cursorLightSoft = { .5, { { .25, "Faint" }, { .5, "Soft" }, { .85, "Bright" } } },
    cursorWhen = { "always", { { "always", "Always" }, { "move", "While it moves" } } },
    cursorTurn = { true },
    -- the symbol of Arcane, apart from that light
    cursorSign = { true },
    cursorSignSize = { 1, { { .6, "Small" }, { 1, "Normal" }, { 1.5, "Large" }, { 2.2, "Largest" } } },
    cursorSignSoft = { .5, { { .25, "Faint" }, { .5, "Soft" }, { .85, "Bright" } } },
    -- the cast bar
    castBar = { true }, castIcon = { true }, castName = { true }, castTime = { true }, castStars = { true },
    castWidth = { 400, { { 240, "Narrow" }, { 320, "Slim" }, { 400, "Normal" }, { 480, "Wide" }, { 600, "Widest" } } },
    castHeight = { 32, { { 18, "Low" }, { 24, "Less" }, { 32, "Normal" }, { 40, "High" }, { 50, "Highest" } } },
    castShape = { "box", { { "box", "Rectangle" }, { "round", "Round ends" } } },
    castColour = { "nebula", { { "nebula", "Purple nebula" }, { "rainbow", "Full rainbow" } } },
    sellGrey = { true }, sellList = { true }, sellCard = { true }, sellLog = { true }, autoRepair = { false },
    -- the other addons that are asked
    from_tsm = { true }, from_auctionator = { true }, from_bis = { true }, from_pawn = { true }, from_syndicator = { true },
    from_tomtom = { true },
    itemCard = { true }, gameTip = { true }, strip = { true }, wowhead = { true }, newsLine = { true },
    -- the menu
    startPage = { "last", { { "last", "Where you left" }, { "home", "Suggested" }, { "leveling", "Leveling" }, { "crafting", "Crafting" },
        { "professions", "Professions" }, { "dungeons", "Dungeons" }, { "farms", "Farms & gold" },
        { "tracker", "Tracker" } } },
    menuFold = { "auto", { { "auto", "When it is narrow" }, { "always", "Always" }, { "never", "Never" } } },
    menu_home = { true }, menu_leveling = { true }, menu_crafting = { true }, menu_professions = { true },
    menu_dungeons = { true }, menu_farms = { true }, menu_favourites = { true }, menu_recent = { true }, menu_tracker = { true },
    -- the town checklist
    town_handin = { false },     -- the map shows those well enough (owner, 2026-12-28)
    town_take = { true }, town_train = { true }, town_recipe = { true }, town_batch = { true },
    town_repair = { true }, town_sell = { true }, town_tool = { true },
    townRows = { 7, { { 3, "3" }, { 5, "5" }, { 7, "7" }, { 10, "10" } } },
    townWorn = { .5, { { .25, "25%" }, { .5, "50%" }, { .75, "75%" }, { .9, "90%" } } },
    townFree = { 3, { { 1, "1" }, { 3, "3" }, { 6, "6" }, { 10, "10" } } },
    -- behaviour
    locked = { false }, escape = { true }, fightHide = { false }, mapFront = { true }, helperOpen = { false },
}

-- Those with a slider beside their buttons (owner's wish, 2026-12-28): the least, the most, one step.
local SCALE, PART = { .6, 1.8, .05 }, { 0, 1, .05 }
local SLIDE = {
    popScale = SCALE, guideScale = SCALE, townScale = SCALE, ground = { .2, 1, .05 }, edges = PART, speed = { .1, 3, .1 }, nodeSize = { 6, 36, 1 },
    cursorSize = { .3, 4, .1 }, cursorLong = { .3, 3, .1 }, cursorSoft = { .1, 1, .05 }, cursorMuch = { 0, 4, .1 },
    cursorSignSize = { .3, 4, .1 }, cursorSignSoft = { .05, 1, .05 }, cursorLightSize = { .3, 4, .1 }, cursorLightSoft = { .05, 1, .05 }, castWidth = { 160, 900, 10 }, castHeight = { 12, 80, 1 },
    buffGlow = PART, tipGround = PART, tipEdge = PART, btnGround = PART, btnEdge = PART, trackGround = PART, trackEdge = PART, bagGround = PART, bagEdge = PART, bagSky = PART,
    unitGlow = PART, unitSpeed = { 0, 4, .1 }, chatTabSeen = PART, chatGround = PART, chatEdge = PART, hudDeep = PART, hudLift = PART, hudRing = PART, barGlow = PART, xpGlow = PART, xpSpeed = { 0, 4, .1 }, xpTextSize = { .6, 2, .05 }, xpShade = PART, xpStarSize = { .3, 3, .1 }, townWorn = { .05, 1, .05 },
}

local function saved()
    local db = ns.DB()
    if type(db.options) ~= "table" then db.options = {} end
    -- until 2026-12-28 the edges round the minimap went with the metal of the bars; they keep what they had
    if not db.mapEdges then
        db.mapEdges = true
        local o = db.options
        if o.mapTrim == nil then o.mapTrim = o.hudTrim end
        if o.mapIcons == nil then o.mapIcons = o.mapButtons == false and "game" or o.hudTrim end
        o.mapButtons = nil
    end
    return db.options
end

function Options.Choices(key) return KNOWN[key][2] end
function Options.Range(key) return SLIDE[key] end
function Options.Default(key) return KNOWN[key][1] end

function Options.Get(key)
    local known, value = KNOWN[key], saved()[key]
    local range = SLIDE[key]
    if range and type(value) == "number" and value >= range[1] and value <= range[2] then return value end
    if known[2] then
        for _, choice in ipairs(known[2]) do if choice[1] == value then return value end end
    elseif type(value) == "boolean" then
        return value
    end
    return known[1]
end
ns.Option = Options.Get

function Options.Set(key, value)
    if value == KNOWN[key][1] then value = nil end
    saved()[key] = value
end

function Options.Keys()
    local keys = {}
    for key in pairs(KNOWN) do keys[#keys + 1] = key end
    table.sort(keys)
    return keys
end

-- Every setting as it came. Where windows stand, favourites, notes about characters and what was
-- learned are no settings: they stay.
function Options.Reset()
    local db = ns.DB()
    db.options = nil
    db.theme, db.helper = "night", true
    for _, key in ipairs({ "motion", "paintedArt", "dungeonGuide", "tipOff", "townOff", "learnOff", "questHintOff",
        "minimapHidden", "copyDirect", "levelOff", "bigMap" }) do db[key] = nil end
end
