"""The true width of a line of text in the addon's own fonts, a stand-in that uses it, and what
can be seen of a frame with where it stands.

The stand-in for the game counts 7 pixels a letter. Whether a line fits is only known from the
font files, so this reads their cmap and hmtx tables."""
import struct
from functools import lru_cache
from pathlib import Path

FONTS = Path(__file__).resolve().parent.parent / "ForeverCompendium" / "Fonts"
PLAIN = "Philosopher-Regular.ttf"


@lru_cache(maxsize=None)
def _tables(font):
    d = (FONTS / font).read_bytes()
    u16 = lambda at: struct.unpack(">H", d[at:at + 2])[0]
    table = {d[12 + 16 * i:16 + 16 * i].decode(): struct.unpack(">I", d[20 + 16 * i:24 + 16 * i])[0]
             for i in range(u16(4))}
    return u16, table, u16(table["hhea"] + 34), u16(table["head"] + 18)


@lru_cache(maxsize=None)
def _glyph(font, code):
    """The number of a letter's picture in the font; 0: the font has none, an empty box is drawn."""
    u16, table, _, _ = _tables(font)
    glyph, cmap = 0, table["cmap"]
    for i in range(u16(cmap + 2)):
        sub = cmap + (u16(cmap + 8 + 8 * i) << 16 | u16(cmap + 10 + 8 * i))
        if u16(sub) != 4:
            continue
        n = u16(sub + 6)                                # twice the number of segments
        for s in range(0, n, 2):
            end, start = u16(sub + 14 + s), u16(sub + 16 + n + s)
            if start <= code <= end:
                delta, at = u16(sub + 16 + 2 * n + s), sub + 16 + 3 * n + s
                offset = u16(at)
                glyph = (delta + (u16(at + offset + 2 * (code - start)) if offset else code)) & 0xFFFF
                break
    return glyph


def has_letter(font, ch):
    return _glyph(font, ord(ch)) != 0


@lru_cache(maxsize=None)
def _letter(font, code):
    """How far a letter moves the pen, in the font's own units."""
    u16, table, count, _ = _tables(font)
    return u16(table["hmtx"] + 4 * min(_glyph(font, code), count - 1))


@lru_cache(maxsize=None)
def text_width(size, text, font=PLAIN):
    """Pixels a line of text takes in one of the addon's own fonts."""
    return sum(_letter(font, ord(ch)) for ch in text) * size / _tables(font)[3]


def font_file(path):
    """The file behind a font path of the theme; the game's own font is measured as ours."""
    name = str(path).rsplit("\\", 1)[-1]
    return name if (FONTS / name).is_file() else PLAIN


def use_real_widths(lua):
    """From now on the stand-in's text is as wide as in the game."""
    g = lua.globals()
    g.RealWidth = lambda path, size, text: text_width(size, text, font_file(path))
    lua.execute("""
        local probe = UIParent:CreateFontString()
        local known = {}
        getmetatable(probe).__index.GetUnboundedStringWidth = function(self)
            if not self.font or (self.text or "") == "" then return 0 end
            local key = self.font[1] .. "|" .. self.font[2] .. "|" .. self.text
            local width = known[key]
            if not width then
                width = RealWidth(self.font[1], self.font[2], self.text)
                known[key] = width
            end
            return width
        end""")


WALK = """
    local root = ...
    Boxes = {}
    local function walk(w, inside, window)
        window = w.kind == "ScrollFrame" and w or window
        for _, c in ipairs(w.stubChildren or {}) do
            if c:IsVisible() and (c.alpha or 1) > 0 then
                local at = { kind = c.kind, region = c, inside = inside, left = c:GetLeft(), right = c:GetRight(),
                    top = c:GetTop(), bottom = c:GetBottom() }
                if c.kind == "FontString" then at.text, at.size, at.font = c.text or "", c.font[2], c.font[1] end
                -- a scroll area hides what is outside of it
                if not window or at.bottom >= window:GetBottom() - 1 and at.top <= window:GetTop() + 1 then Boxes[#Boxes + 1] = at end
                walk(c, c.kind == "Button" and c.mouse ~= false and c or inside, window)
            end
        end
    end
    walk(root, nil)
    return Boxes"""


def unfold(panel):
    """Open the panel beside the profession window, which starts as a tiny square, with a click."""
    if panel is not None and panel.square.IsShown(panel.square):
        panel.square.Click(panel.square)
    return panel


def seen(lua, frame):
    """Everything visible in a frame, in the order it was made: its kind, its place, its words."""
    return list(lua.execute(WALK, frame).values())


def written(lua, frame):
    """The words that can be seen, without the empty ones."""
    return [b for b in seen(lua, frame) if b.kind == "FontString" and b.text != ""]


def cut_off(lua, frame):
    """The words that need more room than they have. A text that may wrap has room for two rows:
    one inside a button, or one that was told to wrap."""
    out = []
    for b in written(lua, frame):
        rows = 1 if b.region.wordWrap is False or (b.inside is None and not b.region.wordWrap) else 2
        if text_width(b.size, b.text, font_file(b.font)) > rows * (b.right - b.left) + .01:
            out.append(b.text)
    return out


def overlaps(lua, frame):
    """Pairs of words that stand on each other, with their true widths."""
    words, out = [], []
    for b in written(lua, frame):
        middle = (b.top + b.bottom) / 2
        width = min(text_width(b.size, b.text, font_file(b.font)), b.right - b.left)
        left = b.left if b.region.justifyH != "CENTER" else (b.left + b.right - width) / 2
        words.append((b.text, left, left + width, middle - b.size / 2, middle + b.size / 2))
    for i, (a, l, r, lo, hi) in enumerate(words):
        for b, l2, r2, lo2, hi2 in words[i + 1:]:
            if min(r, r2) - max(l, l2) > .5 and min(hi, hi2) - max(lo, lo2) > .5:
                out.append((a, b))
    return out
