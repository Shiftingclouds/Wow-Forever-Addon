"""A font file the game has not loaded yet leaves words blank, without an error, until they are written
again. "Before you leave is broken, it has icons and borders but its black inside and no content on the
screen" (owner, 2026-12-28): the town checklist is the first thing after a fresh start that has words."""
import pytest

import test_town
from conftest import FC

SLOW_DISK = """
    Loaded = {}
    local m = getmetatable(UIParent:CreateFontString()).__index
    local font, text = m.SetFont, m.SetText
    function m:SetFont(path, size, flags)
        local ok = font(self, path, size, flags)
        self.refused = path:find("ForeverCompendium") and not Loaded[path] or nil
        Asked = Asked or {} Asked[path] = true
        return ok
    end
    function m:SetText(t) text(self, t) if t ~= "" then self.seen = not self.refused end end
    function LoadThem() for path in pairs(Asked) do Loaded[path] = true end end
"""


class Slow(FC):
    """A game in which no font file is loaded until LoadThem()."""
    def _run(self, path, args):
        out = super()._run(path, args)
        if str(path).endswith("uistub.lua"):
            self.lua.execute(SLOW_DISK)
            self.lua.execute("WowStub.HoldTimers()")
        return out


@pytest.fixture
def town(monkeypatch):
    monkeypatch.setattr(test_town, "FC", Slow)
    return test_town.card.__wrapped__() if hasattr(test_town.card, "__wrapped__") else test_town.card.__pytest_wrapped__.obj()


def words(frame):
    out = []
    for c in (frame.stubChildren.values() if frame.stubChildren is not None else ()):
        if c.kind == "FontString" and (c.text or "") != "" and c.IsVisible(c):
            out.append(c)
        out += words(c)
    return out


def test_the_words_of_the_checklist_come_as_soon_as_the_font_is_there(town):
    G = town.lua.globals()
    town.ns.UI.TownCard.Show()
    card = G.ForeverCompendiumTownCard
    assert len(words(card)) > 4 and not any(w.seen for w in words(card)), "as the owner saw it"
    was = [w.text for w in words(card)]
    G.LoadThem()
    G.WowStub.RunTimers()
    assert all(w.seen for w in words(card))
    assert [w.text for w in words(card)] == was


def test_the_fonts_are_asked_for_when_the_addon_is_loaded():
    fc = Slow()
    fc.load_all()
    asked = set(fc.lua.globals().Asked.keys())
    ours = {p for p in fc.ns.Theme.font.values() if "ForeverCompendium" in p}
    assert ours and ours <= asked
