local ADDON, ns = ...

-- The look as values: "black glass", chosen by the owner on 2026-11-29.
-- Mirrors design/tokens.json; change both together (a test checks they match).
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
        rulerMark = 2, navButton = 26, progress = 6,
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
