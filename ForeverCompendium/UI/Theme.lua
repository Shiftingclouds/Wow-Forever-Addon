local ADDON, ns = ...

-- The look as values. Mirrors design/tokens.json; change both together.
-- Colours are {r, g, b, a} in 0..1. Sizes and spacing are numbers.
ns.Theme = {
    color = {
        bg       = { 0.07, 0.07, 0.08, 0.97 },
        panel    = { 0.11, 0.11, 0.13, 1.0 },
        panelAlt = { 0.14, 0.14, 0.17, 1.0 },
        border   = { 0.24, 0.24, 0.28, 1.0 },
        text     = { 0.92, 0.90, 0.85, 1.0 },
        textDim  = { 0.62, 0.60, 0.56, 1.0 },
        accent   = { 0.90, 0.72, 0.36, 1.0 },
        good     = { 0.45, 0.80, 0.45, 1.0 },
        warn     = { 0.95, 0.75, 0.30, 1.0 },
        bad      = { 0.90, 0.40, 0.35, 1.0 },
        orange   = { 1.00, 0.50, 0.25, 1.0 },
        yellow   = { 1.00, 1.00, 0.00, 1.0 },
        green    = { 0.25, 0.75, 0.25, 1.0 },
        grey     = { 0.50, 0.50, 0.50, 1.0 },
    },
    font = {
        body    = "Fonts\\FRIZQT__.TTF",
        heading = "Fonts\\FRIZQT__.TTF",
    },
    size = { small = 11, body = 13, heading = 16, title = 20 },
    space = { xs = 4, s = 8, m = 12, l = 16, xl = 24 },
    rowHeight = 24,
    window = { width = 880, height = 580 },
    layout = {
        border = 1, titleBar = 32, nav = 160, search = 220, header = 36, footer = 28,
        button = 22, scrollBar = 4, icon = 20, linkWidth = 460, linkHeight = 108,
        minimapButton = 31, minimapIcon = 18, minimapBack = 24, minimapRing = 50, minimapOutside = 5,
        line = 18, pageHeader = 48, hoverCard = 320,
        needCol = 36, itemCol = 200, haveCol = 140, numbersCol = 130, professionCol = 110, numberCell = 36,
        strip = 20, divider = 1, card = 52, helper = 300, helperRows = 6,
    },
    texture = {
        flat = "Interface\\Buttons\\WHITE8x8",
        minimapIcon = "Interface\\Icons\\INV_Misc_Book_09",
        -- ring, backdrop and hover glow of a minimap button: Blizzard art, given by file ID
        minimapRing = 136430, minimapBack = 136467, minimapHighlight = 136477,
    },
}
