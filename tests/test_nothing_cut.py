"""No line of a page is cut off at the window's first size: the real pages on the real data
pack, with the true letter widths of the addon's own fonts (skipped when the pack is absent).

The stub draws every letter 7 wide, so no other test says what the player can read."""
import struct

import pytest

from conftest import FC, ROOT

PACK = ROOT / "ForeverCompendium_Data"
FONTS = ROOT / "ForeverCompendium" / "Fonts"
pytestmark = pytest.mark.skipif(not (PACK / "ForeverCompendium_Data.toc").exists(),
                                reason="ForeverCompendium_Data is absent")


def advances(path):
    """{character: its width at size 1} of a TrueType file, from its cmap (format 4) and hmtx."""
    d = path.read_bytes()

    def u16(at):
        return struct.unpack(">H", d[at:at + 2])[0]

    def u32(at):
        return struct.unpack(">I", d[at:at + 4])[0]

    table = {d[12 + 16 * i:16 + 16 * i].decode(): u32(20 + 16 * i) for i in range(u16(4))}
    cmap, hmtx = table["cmap"], table["hmtx"]
    count, em = u16(table["hhea"] + 34), u16(table["head"] + 18)
    sub = next(s for s in (cmap + u32(cmap + 8 + 8 * i) for i in range(u16(cmap + 2))) if u16(s) == 4)
    n, out = u16(sub + 6), {}
    for s in range(0, n, 2):
        end, start = u16(sub + 14 + s), u16(sub + 16 + n + s)
        delta, at = u16(sub + 16 + 2 * n + s), sub + 16 + 3 * n + s
        for ch in range(max(start, 32), min(end, 0x24FF) + 1):
            glyph = delta + (u16(at + u16(at) + 2 * (ch - start)) if u16(at) else ch) & 0xFFFF
            out[chr(ch)] = u16(hmtx + 4 * min(glyph, count - 1)) / em
    return out


# Every line of a page as it is drawn, wider than its room: the texts of the header, and every
# item of the list, each drawn in the list's first row.
CUT = r"""
local advances = ...
local known = {}
local function width(font, text)
    local file = font[1]:match("([^\\]+)$")
    local letters = advances[file] or advances["Philosopher-Regular.ttf"]   -- a button of the game's own
    known[file] = known[file] or {}
    local sum = known[file][text]
    if not sum then
        sum = 0
        for letter in text:gmatch("[%z\1-\127\194-\244][\128-\191]*") do sum = sum + (letters[letter] or 0.5) end
        known[file][text] = sum
    end
    return sum * font[2]
end
getmetatable(UIParent:CreateFontString()).__index.GetUnboundedStringWidth = function(self)
    return self.font and width(self.font, self.text or "") or 0
end

local function look(widget, out, skip)
    if widget == skip or not widget:IsShown() then return end
    local need, text
    if widget.kind == "FontString" then
        if widget.font and widget.wordWrap == false then need, text = widget:GetUnboundedStringWidth(), widget.text end
    elseif widget.pieces and widget.count and widget.NaturalWidth then
        need, text = widget:NaturalWidth(), ""
        for i = 1, widget.count do text = text .. (widget.pieces[i].label.text or "") end
    end
    if need then
        local over = need - widget:GetWidth()
        if text ~= "" and over > 0.5 then out[#out + 1] = ("%s (%d too wide)"):format(text, math.ceil(over)) end
        return
    end
    for _, child in ipairs(widget.stubChildren or {}) do look(child, out, skip) end
end
return function(page)
    local out, list = {}, page.list
    look(page, out, list)
    list:Refresh()
    local row = list.rows[1]
    for i, item in ipairs(list.items) do
        list.fillRow(row, item, i)
        row:Show()
        look(row, out)
    end
    return out, #list.items
end
"""

HOME = {"A": (1429, 0.42, 0.65), "H": (1411, 0.52, 0.43)}   # Goldshire, and Durotar


@pytest.fixture(scope="module", params=["A", "H"])
def pages(request):
    """cut(page, ids) for a level 30 character of one side who knows every profession at 150."""
    fc, side = FC(), request.param
    fc.load_all()

    def load():
        for line in (PACK / "ForeverCompendium_Data.toc").read_text(encoding="utf-8").splitlines():
            if line.strip().endswith(".lua"):
                fc._run(PACK / line.strip(), ("ForeverCompendium_Data", fc.lua.table()))
    fc.lua.globals().UIStub.onLoadData = load
    fc.ns.UI.EnsureData()
    data = fc.ns.Data
    lines = [(line, p.name) for line, p in sorted(data.professions.items())]
    uimap, x, y = HOME[side]
    fc.game(Professions=lambda: fc.lua.table(*[fc.lua.table(skillLine=n, name=name, skill=150, max=225) for n, name in lines]),
            KnowsSpell=lambda s: False, BagCount=lambda i: 0, TotalCount=lambda i: 0, AltCount=lambda i: 0,
            Level=lambda: 30, Faction=lambda: side, Class=lambda: "WARRIOR",
            Zone=lambda: fc.lua.table(map=uimap, x=x, y=y, name=data.maps[uimap].name, subzone="", inInstance=False))
    fc.ns.State.Refresh()
    widths = fc.lua.table()
    for path in FONTS.glob("*.ttf"):
        widths[path.name] = fc.lua.table_from(advances(path))
    look = fc.lua.execute(CUT, widths)

    def cut(page, ids):
        found, lines = {}, 0
        for i in ids:
            fc.ns.UI.Open(page, i)
            out, count = look(fc.ns.UI.PageFrame(page))
            lines += count
            if len(out):
                found[i] = list(out.values())
        assert lines > len(ids), "the pages are drawn at all"
        return found
    cut.data, cut.half, cut.fc = data, 0 if side == "A" else 1, fc
    return cut


def test_dungeon_pages(pages):
    assert pages("dungeon", sorted(pages.data.dungeons.keys())) == {}


def test_zone_pages(pages):
    assert pages("zone", sorted(pages.data.maps.keys())[pages.half::2]) == {}, "every zone, on one of the two sides"


@pytest.mark.parametrize("page, table, step", [("recipe", "recipes", 15), ("npc", "npcs", 100), ("item", "sources", 100)])
def test_a_sample_of_the_other_pages(pages, page, table, step):
    ids = sorted(i for i in pages.data[table].keys() if page != "item" or pages.data["items"][i])
    assert pages(page, ids[pages.half * step // 2::step]) == {}


# The Leveling page: the last line of a row ends in dots when there is much to say, the rest never does.
LEVELING = r"""
return function(page, mode)
    page.mode = mode
    page:Apply(true)
    local out, list = {}, page.list
    local function look(fs)
        if fs:IsShown() and (fs.text or "") ~= "" and fs:GetUnboundedStringWidth() - fs:GetWidth() > .5 then
            out[#out + 1] = fs.text
        end
    end
    look(page.status) look(page.note)
    local row = list.rows[1]
    for i, item in ipairs(list.items) do
        list.fillRow(row, item, i)
        look(row.name) look(row.details)
        -- the words left of the XP and the verdict end before those begin
        local left = row.xp:GetUnboundedStringWidth()
        if left > 108 then out[#out + 1] = "XP too wide: " .. row.xp.text end
    end
    return out, #list.items
end
"""


@pytest.mark.parametrize("level", [5, 20, 38, 55])
def test_the_leveling_page(pages, level):
    fc = pages.fc
    before = fc.ns.Game.Level
    fc.game(Level=lambda: level, ClassID=lambda: 1, RaceID=lambda: 1 if not pages.half else 2, WornLevel=lambda s: level,
            Experience=lambda: (12345, 98765, 45678), QuestLog=lambda: fc.lua.table(), QuestsDone=lambda: fc.lua.table())
    try:
        fc.ns.State.Refresh()
        fc.ns.UI.Leveling.Forget()
        fc.ns.UI.Open("leveling")
        look, found, lines = fc.lua.execute(LEVELING), {}, 0
        for mode in ("route", "prizes", "skips", "dungeons", "characters"):
            out, count = look(fc.ns.UI.PageFrame("leveling"), mode)
            lines += count
            if len(out):
                found[mode] = list(out.values())
        assert lines > 15
        assert found == {}
    finally:
        fc.game(Level=before)
        fc.ns.State.Refresh()
