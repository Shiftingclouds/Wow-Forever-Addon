local ADDON, ns = ...

-- The look as values: "black glass", chosen by the owner on 2026-11-29, and
-- "night sky", chosen on 2026-12-21, which is the theme a player gets.
-- Mirrors design/tokens.json; change both together (a test checks they match).
-- The colours here are the Black Glass theme; ns.Themes (below) holds the
-- other themes as the colours they change.
-- Colours are {r, g, b, a} in 0..1; many are white at low strength, drawn over
-- the solid black background. Sizes and spacing are numbers.
ns.Theme = {
    color = {
        bg             = { 0.004, 0.004, 0.008, 1.0 },
        panel          = { 1.0, 1.0, 1.0, 0.022 },
        panelAlt       = { 1.0, 1.0, 1.0, 0.06 },
        track          = { 1.0, 1.0, 1.0, 0.06 },   -- the empty part of a progress bar; it shows on both panels
        border         = { 1.0, 1.0, 1.0, 0.11 },
        edgeTop        = { 1.0, 1.0, 1.0, 0.26 },
        well           = { 1.0, 1.0, 1.0, 0.04 },
        text           = { 0.949, 0.957, 0.969, 1.0 },
        textDim        = { 0.604, 0.639, 0.69, 1.0 },
        accent         = { 0.498, 0.784, 1.0, 1.0 },
        selected       = { 0.498, 0.784, 1.0, 0.15 },
        good           = { 0.435, 0.816, 0.549, 1.0 },
        warn           = { 1.0, 0.706, 0.329, 1.0 },
        bad            = { 1.0, 0.49, 0.42, 1.0 },
        btn            = { 1.0, 1.0, 1.0, 0.07 },
        btnBorder      = { 1.0, 1.0, 1.0, 0.17 },
        btnHover       = { 1.0, 1.0, 1.0, 0.14 },
        btnBorderHover = { 1.0, 1.0, 1.0, 0.32 },
        okFill         = { 0.435, 0.816, 0.549, 0.08 },
        okLine         = { 0.435, 0.816, 0.549, 0.4 },
        shortFill      = { 1.0, 0.49, 0.42, 0.1 },
        shortLine      = { 1.0, 0.49, 0.42, 0.5 },
        missFill       = { 1.0, 0.49, 0.42, 0.07 },
        rim            = { 1.0, 1.0, 1.0, 1.0 },   -- tints the window's metal rim; white leaves it as drawn
        rimFlat        = { 0.3, 0.33, 0.37, 1.0 },
        hairline       = { 1.0, 1.0, 1.0, 0.42 },
        white          = { 1.0, 1.0, 1.0, 1.0 },
        clear          = { 0.0, 0.0, 0.0, 0.0 },
        orange         = { 1.0, 0.502, 0.251, 1.0 },
        yellow         = { 1.0, 0.882, 0.29, 1.0 },
        green          = { 0.251, 0.749, 0.251, 1.0 },
        grey           = { 0.478, 0.498, 0.525, 1.0 },
        link           = { 0.498, 0.784, 1.0, 1.0 },   -- names that open a page
        missText       = { 1.0, 0.49, 0.42, 1.0 },   -- "Need 2 more"
        missLine       = { 1.0, 0.49, 0.42, 0.5 },
        missName       = { 0.498, 0.784, 1.0, 1.0 },   -- the one name a card is about
        starHave       = { 0.435, 0.816, 0.549, 1.0 },
        starLack       = { 1.0, 0.49, 0.42, 1.0 },
        listLine       = { 1.0, 1.0, 1.0, 0.14 },   -- around a card
        tileLine       = { 1.0, 1.0, 1.0, 0.2 },   -- around something in a card
        iconLine       = { 1.0, 1.0, 1.0, 0.2 },   -- around an item's picture
        mainTop        = { 0.647, 0.141, 0.11, 1.0 },   -- the main button, top to bottom
        mainBottom     = { 0.392, 0.063, 0.035, 1.0 },
        mainTopHover   = { 0.71, 0.157, 0.122, 1.0 },
        mainBottomHover = { 0.486, 0.086, 0.051, 1.0 },
        mainDown       = { 0.392, 0.063, 0.035, 1.0 },   -- pressed
        mainShade      = { 0.0, 0.0, 0.0, 0.0 },   -- the shadow of its letters: none
        mainEdge       = { 0.851, 0.639, 0.286, 1.0 },
        mainText       = { 1.0, 0.875, 0.549, 1.0 },
        skyLit         = { 0.85, 0.85, 0.85, 1.0 },   -- dims the bright sky, so that text on it stays readable
        -- the strip along the bottom: the place, the level, and the professions in turn
        huePlace       = { 1.0, 0.878, 0.541, 1.0 },
        hueLevel       = { 1.0, 0.616, 0.733, 1.0 },
        hueMint        = { 0.525, 0.918, 0.816, 1.0 },
        hueLilac       = { 0.812, 0.678, 1.0, 1.0 },
    },
    -- The colours that run along an edge and roll over an icon, evenly spaced and
    -- round again (Widgets.Color takes one of these names and a place, 0 to 1).
    -- The icon's are stronger: they are laid over a grey copy of the picture.
    rainbow = {
        edge = { { 1.0, 0.435, 0.612 }, { 1.0, 0.671, 0.369 }, { 1.0, 0.886, 0.478 }, { 0.498, 0.902, 0.643 }, { 0.424, 0.753, 1.0 }, { 0.706, 0.545, 1.0 } },
        icon = { { 1.0, 0.373, 0.573 }, { 1.0, 0.616, 0.271 }, { 1.0, 0.894, 0.369 }, { 0.384, 0.91, 0.576 }, { 0.31, 0.706, 1.0 }, { 0.647, 0.471, 1.0 } },
    },
    -- How they move: steps a second at most, pixels to one rainbow on an edge, how
    -- many of them the strip picture holds, pixels a second of an edge pointed at
    -- and of one that always runs, seconds a wave takes to cross an icon, the
    -- length of that wave in icons, seconds to fade in, and seconds for a whole
    -- icon (or the light behind the painting) to go through the colours, and for the
    -- colours to pass through a heading of the menu; and the thin edges that run everywhere: pixels
    -- and steps a second, and how strong they are beside a chosen one.
    motion = { steps = 30, lap = 450, laps = 8, run = 330, slow = 137.5, beat = 1.5, roll = 1.65, fade = 0.15,
        tint = 2.4, shimmer = 5, thin = 45, rims = 20, soft = 0.85 },
    font = {
        -- bundled (SIL Open Font Licence); "fallback" is the game's own font, used when one does not load
        body = "Interface\\AddOns\\ForeverCompendium\\Fonts\\Philosopher-Regular.ttf",
        strong = "Interface\\AddOns\\ForeverCompendium\\Fonts\\Philosopher-Bold.ttf",
        heading = "Interface\\AddOns\\ForeverCompendium\\Fonts\\Almendra-Bold.ttf",
        -- Night Sky: titles, plain text, and strong text (SIL Open Font Licence too)
        story = "Interface\\AddOns\\ForeverCompendium\\Fonts\\Almendra-Bold.ttf",
        calm = "Interface\\AddOns\\ForeverCompendium\\Fonts\\Philosopher-Regular.ttf",
        calmStrong = "Interface\\AddOns\\ForeverCompendium\\Fonts\\Philosopher-Bold.ttf",
        fallback = "Fonts\\FRIZQT__.TTF",
    },
    size = { small = 13, body = 14, heading = 18, title = 22,
        popSmall = 14, popBody = 15, popPair = 16, popButton = 17, popHead = 22, popItem = 21, popName = 23,
        popBox = 24, popTitle = 26,
        navHead = 20, stripName = 19, pageTitle = 29, heroTitle = 36, pinTitle = 28, mapTitle = 31, brand = 33 },
    space = { xs = 4, s = 8, m = 12, l = 16, xl = 24 },
    rowHeight = 26,
    window = { width = 960, height = 680 },
    layout = {
        border = 1, titleBar = 50, nav = 188, search = 220, header = 36, footer = 46,
        button = 22, scrollBar = 4, icon = 20, linkWidth = 440, minimapButton = 31,
        minimapIcon = 22, minimapBack = 24, minimapRing = 50, minimapOutside = 5, line = 18, pageHeader = 56,
        hoverCard = 300, itemCol = 200, numbersCol = 130, professionCol = 110, numberCell = 36, strip = 30,
        divider = 1, card = 80, plan = 160, helper = 340, tag = 18, tagWidth = 54,
        cardGap = 6, cardPad = 6, missEdge = 2, ruler = 150, rulerTail = 15, rulerBar = 4,
        rulerMark = 2, navButton = 26, progress = 6, grip = 14,
        -- the window: its title picture and book, the search box, the menu; gap: between the cards of a page
        brandWidth = 320, brandHeight = 40, book = 38, searchTop = 300, menuBar = 41, menuIcon = 32, gap = 9,
        -- the Suggested page: the painting, how far it stands above its card and its light around it; the
        -- pictures on the cards; and the same sections folded to make room for a dungeon map
        scene = 192, sceneUp = 37, sceneGlow = 24, profIcon = 56, stepIcon = 50, tileIcon = 46, tileItem = 40,
        mini = 20, tileGap = 5, foldRow = 48, foldTile = 37, foldIcon = 27,
        mainButton = 38, mainSmall = 26, needTag = 25, needTagSmall = 24, star = 16, iconGlow = 1.4, cornerArt = 16, trimBand = 4,
        -- the light round a button and the shadow of a pop-up: how far they reach out, and how much of each
        -- corner of their pictures is not stretched; the square at the corner of the profession window
        haloOut = 8, haloCut = 18, shadowOut = 18, shadowCut = 30, knob = 26, knobIcon = 20,
        -- the profession pop-ups: pictures, the round close button, a switch, the address field
        popIcon = 48, nowIcon = 50, matIcon = 36, nextIcon = 30, cardIcon = 40, popClose = 26, popMode = 32,
        popField = 34, mainRow = 20,
    },
    texture = {
        -- The minimap frame uses the client artwork around our own book.
        flat = "Interface\\Buttons\\WHITE8x8",
        minimapIcon = "Interface\\AddOns\\ForeverCompendium\\Art\\Painted\\book.tga",
        minimapRing = 136430,
        minimapBack = 136467,
        minimapHighlight = 136477,
        fill11 = "Interface\\AddOns\\ForeverCompendium\\Art\\fill11.tga",
        rim11 = "Interface\\AddOns\\ForeverCompendium\\Art\\rim11.tga",
        fill8 = "Interface\\AddOns\\ForeverCompendium\\Art\\fill8.tga",
        line8 = "Interface\\AddOns\\ForeverCompendium\\Art\\line8.tga",
        top8fill = "Interface\\AddOns\\ForeverCompendium\\Art\\top8fill.tga",
        top8line = "Interface\\AddOns\\ForeverCompendium\\Art\\top8line.tga",
        bottom8fill = "Interface\\AddOns\\ForeverCompendium\\Art\\bottom8fill.tga",
        bottom8line = "Interface\\AddOns\\ForeverCompendium\\Art\\bottom8line.tga",
        fill9 = "Interface\\AddOns\\ForeverCompendium\\Art\\fill9.tga",
        line9 = "Interface\\AddOns\\ForeverCompendium\\Art\\line9.tga",
        fill5 = "Interface\\AddOns\\ForeverCompendium\\Art\\fill5.tga",
        line5 = "Interface\\AddOns\\ForeverCompendium\\Art\\line5.tga",
        hairline = "Interface\\AddOns\\ForeverCompendium\\Art\\hairline.tga",
        title = "Interface\\AddOns\\ForeverCompendium\\Art\\Title\\letters.tga",   -- drawn by tools/title_picture.py
        -- the Night Sky pictures, drawn by fc_tools.night
        skyLit = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\sky-lit.tga",
        skyDim = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\sky-dim.tga",
        rainbow = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\rainbow.tga",
        rainbow225 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\rainbow225.tga",
        star = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\star.tga",
        starHollow = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\star-hollow.tga",
        shine = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\button.tga",
        glow = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\glow.tga",
        fill10 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\fill10.tga",
        line10 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\line10.tga",
        cut10 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\cut10.tga",
        fill12 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\fill12.tga",
        line12 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\line12.tga",
        cut12 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\cut12.tga",
        fill13 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\fill13.tga",
        line13 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\line13.tga",
        fill17 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\fill17.tga",
        line17 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\line17.tga",
        arc8x1 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\arc8x1.tga",
        arc8x2 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\arc8x2.tga",
        arc8x225 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\arc8x225.tga",
        arc10x1 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\arc10x1.tga",
        arc10x2 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\arc10x2.tga",
        arc10x225 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\arc10x225.tga",
        arc12x1 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\arc12x1.tga",
        arc12x2 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\arc12x2.tga",
        arc12x225 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\arc12x225.tga",
        arc5x1 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\arc5x1.tga",
        arc9x1 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\arc9x1.tga",
        arc11x1 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\arc11x1.tga",
        arc13x1 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\arc13x1.tga",
        arc17x1 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\arc17x1.tga",
        halo = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\halo.tga",
        shadow = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\shadow.tga",
        bevel5 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\bevel5.tga",
        bevel9 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\bevel9.tga",
        bevel10 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\bevel10.tga",
        bevel13 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\bevel13.tga",
        bevel17 = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\bevel17.tga",
    },
    -- A rounded shape: the image that fills it, the image that outlines it, and how
    -- many pixels of each corner keep their size when the image is stretched.
    -- "open" is the side a half-card has no line on; "plain" outlines are not tinted.
    shape = {
        window = { fill = "fill11", line = "rim11", slice = 11, plain = true },
        card = { fill = "fill8", line = "line8", slice = 8 },
        cardTop = { fill = "top8fill", line = "top8line", slice = 8, open = "bottom" },
        cardBottom = { fill = "bottom8fill", line = "bottom8line", slice = 8, open = "top" },
        tag = { fill = "fill9", line = "line9", slice = 9 },
        button = { fill = "fill5", line = "line5", slice = 5 },
        card10 = { fill = "fill10", line = "line10", slice = 10 },
        card12 = { fill = "fill12", line = "line12", slice = 12 },
        round = { fill = "fill13", line = "line13", slice = 13 },   -- 26 high, with round ends
        pill = { fill = "fill17", line = "line17", slice = 17 },    -- 34 high
    },
}

-- Themes: the same look in other colours. Each lists only the colours it
-- changes from Black Glass, the base. Night Sky is the one a player gets
-- (Themes.default); it is put on at login, with the saved settings. The colours
-- that carry meaning (the skill colours, enough and short) are the same in every
-- theme. Themes.Apply(id) writes a theme into ns.Theme.color in place and
-- returns the id it applied; an id that is not a theme is Night Sky.
-- Widgets.SetTheme also repaints.
local base = {}
for name, c in pairs(ns.Theme.color) do base[name] = { c[1], c[2], c[3], c[4] } end
ns.Theme.current = "glass"

ns.Themes = {
    order = { "night", "glass", "warcraft", "slate", "arcane", "contrast" },
    default = "night",
    base = base,
    night = {
        name = "Night Sky",
        note = "Violet night with stars, and rainbow edges that move.",
        sky = true,   -- star pictures and moving rainbows: this theme only
        color = {
            bg = { 0.02, 0.016, 0.039, 1.0 },
            panel = { 0.043, 0.039, 0.075, 1.0 },
            panelAlt = { 0.102, 0.09, 0.2, 1.0 },
            track = { 0.141, 0.122, 0.271, 1.0 },
            border = { 0.165, 0.149, 0.314, 1.0 },
            edgeTop = { 0.294, 0.271, 0.565, 1.0 },
            well = { 0.067, 0.059, 0.11, 1.0 },
            text = { 0.961, 0.953, 0.988, 1.0 },
            textDim = { 0.725, 0.71, 0.827, 1.0 },
            accent = { 0.702, 0.671, 1.0, 1.0 },
            selected = { 0.165, 0.129, 0.376, 1.0 },
            link = { 0.765, 0.788, 1.0, 1.0 },
            btn = { 0.102, 0.09, 0.2, 1.0 },
            btnBorder = { 0.294, 0.271, 0.565, 1.0 },
            btnHover = { 0.165, 0.129, 0.376, 1.0 },
            btnBorderHover = { 0.541, 0.506, 0.933, 1.0 },
            missText = { 1.0, 0.702, 0.784, 1.0 },
            missLine = { 1.0, 0.498, 0.639, 1.0 },
            missFill = { 0.22, 0.063, 0.165, 1.0 },
            missName = { 1.0, 0.914, 0.69, 1.0 },
            starHave = { 1.0, 0.878, 0.541, 1.0 },
            starLack = { 1.0, 0.561, 0.682, 1.0 },
            listLine = { 0.216, 0.192, 0.478, 1.0 },
            tileLine = { 0.231, 0.208, 0.502, 1.0 },
            iconLine = { 0.29, 0.267, 0.439, 1.0 },
            mainTop = { 0.502, 0.329, 0.941, 1.0 },
            mainBottom = { 0.322, 0.153, 0.769, 1.0 },
            mainTopHover = { 0.49, 0.322, 0.933, 1.0 },
            mainBottomHover = { 0.361, 0.188, 0.824, 1.0 },
            mainDown = { 0.29, 0.133, 0.706, 1.0 },
            mainShade = { 0.114, 0.039, 0.369, 1.0 },
            mainEdge = { 0.835, 0.776, 1.0, 1.0 },
            mainText = { 1.0, 1.0, 1.0, 1.0 },
            hairline = { 0.541, 0.506, 0.933, 0.6 },
            rim = { 0.702, 0.671, 1.0, 1.0 },
            rimFlat = { 0.216, 0.192, 0.478, 1.0 },
        },
    },
    glass = {
        name = "Black Glass",
        note = "Near-black glass with cool blue names. The look you chose first.",
        color = {
        },
    },
    warcraft = {
        name = "Warcraft Dark",
        note = "Warm black with gold names, after the game's own windows.",
        color = {
            bg = { 0.043, 0.031, 0.024, 1.0 },
            text = { 0.965, 0.937, 0.878, 1.0 },
            textDim = { 0.706, 0.647, 0.553, 1.0 },
            accent = { 1.0, 0.82, 0.2, 1.0 },
            selected = { 1.0, 0.82, 0.2, 0.14 },
            panel = { 1.0, 0.9, 0.75, 0.03 },
            panelAlt = { 1.0, 0.9, 0.75, 0.07 },
            track = { 1.0, 0.9, 0.75, 0.07 },
            border = { 1.0, 0.86, 0.62, 0.14 },
            edgeTop = { 1.0, 0.86, 0.62, 0.3 },
            btn = { 1.0, 0.9, 0.75, 0.08 },
            btnBorder = { 1.0, 0.86, 0.62, 0.22 },
            btnHover = { 1.0, 0.9, 0.75, 0.16 },
            btnBorderHover = { 1.0, 0.86, 0.62, 0.4 },
            hairline = { 1.0, 0.82, 0.45, 0.5 },
            rim = { 1.0, 0.86, 0.62, 1.0 },
            rimFlat = { 0.42, 0.34, 0.22, 1.0 },
            link = { 1.0, 0.82, 0.2, 1.0 },
            missName = { 1.0, 0.82, 0.2, 1.0 },
            listLine = { 1.0, 0.86, 0.62, 0.17 },
            tileLine = { 1.0, 0.86, 0.62, 0.24 },
            iconLine = { 1.0, 0.86, 0.62, 0.24 },
        },
    },
    slate = {
        name = "Slate",
        note = "Blue-grey, a little lighter and softer than black glass.",
        color = {
            bg = { 0.059, 0.073, 0.092, 1.0 },
            text = { 0.925, 0.941, 0.957, 1.0 },
            textDim = { 0.62, 0.667, 0.722, 1.0 },
            accent = { 0.435, 0.816, 0.855, 1.0 },
            selected = { 0.435, 0.816, 0.855, 0.16 },
            panel = { 1.0, 1.0, 1.0, 0.035 },
            panelAlt = { 1.0, 1.0, 1.0, 0.075 },
            track = { 1.0, 1.0, 1.0, 0.075 },
            border = { 1.0, 1.0, 1.0, 0.13 },
            rim = { 0.78, 0.86, 0.95, 1.0 },
            rimFlat = { 0.33, 0.38, 0.44, 1.0 },
            link = { 0.435, 0.816, 0.855, 1.0 },
            missName = { 0.435, 0.816, 0.855, 1.0 },
            mainTop = { 0.122, 0.392, 0.439, 1.0 },
            mainBottom = { 0.071, 0.247, 0.286, 1.0 },
            mainTopHover = { 0.149, 0.439, 0.49, 1.0 },
            mainBottomHover = { 0.094, 0.306, 0.353, 1.0 },
            mainDown = { 0.071, 0.247, 0.286, 1.0 },
            mainEdge = { 0.435, 0.816, 0.855, 1.0 },
            mainText = { 1.0, 1.0, 1.0, 1.0 },
        },
    },
    arcane = {
        name = "Arcane",
        note = "Deep violet-black with lilac names.",
        color = {
            bg = { 0.035, 0.024, 0.059, 1.0 },
            text = { 0.953, 0.941, 0.976, 1.0 },
            textDim = { 0.667, 0.631, 0.741, 1.0 },
            accent = { 0.757, 0.616, 1.0, 1.0 },
            selected = { 0.757, 0.616, 1.0, 0.16 },
            panel = { 0.85, 0.8, 1.0, 0.035 },
            panelAlt = { 0.85, 0.8, 1.0, 0.075 },
            track = { 0.85, 0.8, 1.0, 0.075 },
            border = { 0.85, 0.8, 1.0, 0.14 },
            edgeTop = { 0.85, 0.8, 1.0, 0.3 },
            btn = { 0.85, 0.8, 1.0, 0.08 },
            btnBorder = { 0.85, 0.8, 1.0, 0.2 },
            btnHover = { 0.85, 0.8, 1.0, 0.16 },
            btnBorderHover = { 0.85, 0.8, 1.0, 0.38 },
            hairline = { 0.8, 0.7, 1.0, 0.5 },
            rim = { 0.82, 0.76, 1.0, 1.0 },
            rimFlat = { 0.34, 0.3, 0.45, 1.0 },
            link = { 0.757, 0.616, 1.0, 1.0 },
            missName = { 0.757, 0.616, 1.0, 1.0 },
            listLine = { 0.85, 0.8, 1.0, 0.17 },
            tileLine = { 0.85, 0.8, 1.0, 0.24 },
            iconLine = { 0.85, 0.8, 1.0, 0.24 },
            mainTop = { 0.42, 0.271, 0.722, 1.0 },
            mainBottom = { 0.271, 0.165, 0.525, 1.0 },
            mainTopHover = { 0.463, 0.314, 0.769, 1.0 },
            mainBottomHover = { 0.322, 0.2, 0.6, 1.0 },
            mainDown = { 0.271, 0.165, 0.525, 1.0 },
            mainEdge = { 0.757, 0.616, 1.0, 1.0 },
            mainText = { 1.0, 1.0, 1.0, 1.0 },
        },
    },
    contrast = {
        name = "High Contrast",
        note = "Pure black, white text and stronger lines, for easier reading.",
        color = {
            bg = { 0.0, 0.0, 0.0, 1.0 },
            text = { 1.0, 1.0, 1.0, 1.0 },
            textDim = { 0.82, 0.84, 0.87, 1.0 },
            accent = { 0.55, 0.85, 1.0, 1.0 },
            selected = { 0.55, 0.85, 1.0, 0.28 },
            panel = { 1.0, 1.0, 1.0, 0.05 },
            panelAlt = { 1.0, 1.0, 1.0, 0.12 },
            track = { 1.0, 1.0, 1.0, 0.12 },
            border = { 1.0, 1.0, 1.0, 0.34 },
            edgeTop = { 1.0, 1.0, 1.0, 0.55 },
            btn = { 1.0, 1.0, 1.0, 0.12 },
            btnBorder = { 1.0, 1.0, 1.0, 0.45 },
            btnHover = { 1.0, 1.0, 1.0, 0.22 },
            btnBorderHover = { 1.0, 1.0, 1.0, 0.8 },
            hairline = { 1.0, 1.0, 1.0, 0.8 },
            link = { 0.55, 0.85, 1.0, 1.0 },
            missName = { 0.55, 0.85, 1.0, 1.0 },
            missText = { 1.0, 0.72, 0.66, 1.0 },
            missLine = { 1.0, 0.72, 0.66, 1.0 },
            starLack = { 1.0, 0.72, 0.66, 1.0 },
            listLine = { 1.0, 1.0, 1.0, 0.45 },
            tileLine = { 1.0, 1.0, 1.0, 0.55 },
            iconLine = { 1.0, 1.0, 1.0, 0.55 },
            mainTop = { 1.0, 1.0, 1.0, 1.0 },
            mainBottom = { 1.0, 1.0, 1.0, 1.0 },
            mainTopHover = { 0.82, 0.92, 1.0, 1.0 },
            mainBottomHover = { 0.82, 0.92, 1.0, 1.0 },
            mainDown = { 0.64, 0.8, 0.94, 1.0 },
            mainEdge = { 1.0, 1.0, 1.0, 1.0 },
            mainText = { 0.0, 0.0, 0.0, 1.0 },
        },
    },
}

function ns.Themes.Apply(id)
    local theme
    for _, known in ipairs(ns.Themes.order) do
        if known == id then theme = ns.Themes[known] end
    end
    if not theme then
        id = ns.Themes.default
        theme = ns.Themes[id]
    end
    for name, c in pairs(base) do
        local over = theme.color[name] or c
        local into = ns.Theme.color[name]
        into[1], into[2], into[3], into[4] = over[1], over[2], over[3], over[4]
    end
    if ns.Option("brightText") then
        local dim, text = ns.Theme.color.textDim, ns.Theme.color.text
        for i = 1, 3 do dim[i] = dim[i] + (text[i] - dim[i]) * .65 end
    end
    ns.Theme.current = id
    return id
end

-- The letters and the moving edges as chosen in Settings, laid over the numbers above.
local sizes, fonts, motion = {}, {}, {}
for name, n in pairs(ns.Theme.size) do sizes[name] = n end
for name, path in pairs(ns.Theme.font) do fonts[name] = path end
for name, n in pairs(ns.Theme.motion) do motion[name] = n end

function ns.Themes.Tune()
    local T, letters, speed = ns.Theme, ns.Option("font"), ns.Option("speed")
    for name, n in pairs(sizes) do T.size[name] = n + ns.Option("textSize") end
    for name, path in pairs(fonts) do
        if letters == "bold" and (name == "body" or name == "calm") then path = fonts.strong
        elseif letters == "game" then path = STANDARD_TEXT_FONT or fonts.fallback
        elseif letters == "narrow" then path = "Fonts\\ARIALN.TTF" end
        T.font[name] = path
    end
    for _, name in ipairs({ "run", "slow", "thin" }) do T.motion[name] = motion[name] * speed end
    for _, name in ipairs({ "tint", "shimmer" }) do T.motion[name] = motion[name] / speed end
    T.motion.soft = ns.Option("edges")
end
