local ADDON, ns = ...

-- The look as values: "black glass", chosen by the owner on 2026-11-29.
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
    },
    font = {
        -- bundled (SIL Open Font Licence); "fallback" is the game's own font, used when one does not load
        body = "Interface\\AddOns\\ForeverCompendium\\Fonts\\EncodeSansSemiCondensed-Regular.ttf",
        strong = "Interface\\AddOns\\ForeverCompendium\\Fonts\\EncodeSansSemiCondensed-SemiBold.ttf",
        heading = "Interface\\AddOns\\ForeverCompendium\\Fonts\\EncodeSansCondensed-SemiBold.ttf",
        fallback = "Fonts\\FRIZQT__.TTF",
    },
    size = { small = 12, body = 13, heading = 15, title = 22 },
    space = { xs = 4, s = 8, m = 12, l = 16, xl = 24 },
    rowHeight = 26,
    window = { width = 880, height = 580 },
    layout = {
        border = 1, titleBar = 32, nav = 160, search = 220, header = 36, footer = 28,
        button = 22, scrollBar = 4, icon = 20, linkWidth = 460, linkHeight = 108, minimapButton = 31,
        minimapIcon = 18, minimapBack = 24, minimapRing = 50, minimapOutside = 5, line = 18, pageHeader = 56,
        hoverCard = 320, itemCol = 200, numbersCol = 130, professionCol = 110, numberCell = 36, strip = 20,
        divider = 1, card = 52, helper = 300, helperRows = 6, tag = 18, tagWidth = 54,
        cardGap = 6, cardPad = 6, missEdge = 2, ruler = 150, rulerTail = 15, rulerBar = 4,
        rulerMark = 2, navButton = 26, progress = 6, grip = 14,
    },
    texture = {
        -- the images under Art\ are drawn by tools/fc_tools/art.py; the minimap ones are Blizzard art by file ID
        flat = "Interface\\Buttons\\WHITE8x8",
        minimapIcon = "Interface\\Icons\\INV_Misc_Book_09",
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
    },
}

-- Themes: the same look in other colours. Each lists only the colours it
-- changes from Black Glass. The colours that carry meaning (the skill colours,
-- enough and short) are the same in every theme. Themes.Apply(id) writes a
-- theme into ns.Theme.color in place and returns the id it applied; an id
-- that is not a theme is Black Glass. Widgets.SetTheme also repaints.
local base = {}
for name, c in pairs(ns.Theme.color) do base[name] = { c[1], c[2], c[3], c[4] } end
ns.Theme.current = "glass"

ns.Themes = {
    order = { "glass", "warcraft", "slate", "arcane", "contrast" },
    base = base,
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
            border = { 1.0, 0.86, 0.62, 0.14 },
            edgeTop = { 1.0, 0.86, 0.62, 0.3 },
            btn = { 1.0, 0.9, 0.75, 0.08 },
            btnBorder = { 1.0, 0.86, 0.62, 0.22 },
            btnHover = { 1.0, 0.9, 0.75, 0.16 },
            btnBorderHover = { 1.0, 0.86, 0.62, 0.4 },
            hairline = { 1.0, 0.82, 0.45, 0.5 },
            rim = { 1.0, 0.86, 0.62, 1.0 },
            rimFlat = { 0.42, 0.34, 0.22, 1.0 },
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
            border = { 1.0, 1.0, 1.0, 0.13 },
            rim = { 0.78, 0.86, 0.95, 1.0 },
            rimFlat = { 0.33, 0.38, 0.44, 1.0 },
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
            border = { 0.85, 0.8, 1.0, 0.14 },
            edgeTop = { 0.85, 0.8, 1.0, 0.3 },
            btn = { 0.85, 0.8, 1.0, 0.08 },
            btnBorder = { 0.85, 0.8, 1.0, 0.2 },
            btnHover = { 0.85, 0.8, 1.0, 0.16 },
            btnBorderHover = { 0.85, 0.8, 1.0, 0.38 },
            hairline = { 0.8, 0.7, 1.0, 0.5 },
            rim = { 0.82, 0.76, 1.0, 1.0 },
            rimFlat = { 0.34, 0.3, 0.45, 1.0 },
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
            border = { 1.0, 1.0, 1.0, 0.34 },
            edgeTop = { 1.0, 1.0, 1.0, 0.55 },
            btn = { 1.0, 1.0, 1.0, 0.12 },
            btnBorder = { 1.0, 1.0, 1.0, 0.45 },
            btnHover = { 1.0, 1.0, 1.0, 0.22 },
            btnBorderHover = { 1.0, 1.0, 1.0, 0.8 },
            hairline = { 1.0, 1.0, 1.0, 0.8 },
        },
    },
}

function ns.Themes.Apply(id)
    local theme
    for _, known in ipairs(ns.Themes.order) do
        if known == id then theme = ns.Themes[known] end
    end
    if not theme then id, theme = "glass", ns.Themes.glass end
    for name, c in pairs(base) do
        local over = theme.color[name] or c
        local into = ns.Theme.color[name]
        into[1], into[2], into[3], into[4] = over[1], over[2], over[3], over[4]
    end
    ns.Theme.current = id
    return id
end
