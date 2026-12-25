"""The panel beside the profession window in its new look (2026-12-22): every situation it meets,
what each button does, long names, small screens, every size and theme, and nothing moving when
that is switched off. The words themselves are tested in test_helper_view.py."""
from pathlib import Path

import pytest

from letters import cut_off, overlaps, seen, unfold, use_real_widths, written
from test_levelling_advice import CRAFTS, PACK, Player

THEMES = ("night", "glass", "warcraft", "slate", "arcane", "contrast")


class Panel:
    """A tailor, or whoever `who` says, with the profession window open."""

    def __init__(self, fc, data_file=None):
        self.fc, self.lua = fc, fc.lua
        fc.load_all(**({"data_file": data_file} if data_file else {}))
        self.g, self.ns = fc.lua.globals(), fc.ns
        self.skills = {197: ("Tailoring", 1, 75)}
        self.bags, self.bank, self.known, self.level = {2589: 12}, {}, {2963, 2387}, 10
        fc.game(Level=lambda: self.level, KnowsSpell=lambda s: s in self.known, AltCount=lambda i: 0,
                BagCount=lambda i: self.bags.get(i, 0),
                TotalCount=lambda i: self.bags.get(i, 0) + self.bank.get(i, 0),
                Professions=lambda: self.lua.table(*[
                    self.lua.table(skillLine=n, name=nm, skill=s, max=m) for n, (nm, s, m) in self.skills.items()]))
        use_real_widths(self.lua)
        self.ns.Widgets.SetTheme("night")
        self.ns.UI.EnsureData()

    def fire(self, event):
        self.g.WowStub.HoldTimers()
        self.g.WowStub.Fire(event)
        self.g.WowStub.RunTimers()

    def open(self, line=197):
        self.g.UIStub.openProfession = line
        self.fire("TRADE_SKILL_SHOW")
        return unfold(self.frame)

    @property
    def frame(self):
        return self.g.ForeverCompendiumHelper

    def pin(self, spell, crafts):
        db = self.ns.DB()
        db.pinnedRecipe, db.pinnedCrafts = spell, crafts

    def reads(self):
        return [b.text for b in written(self.lua, self.frame)]

    @property
    def main(self):
        b = self.frame.card.main
        return b.label.text if b.IsVisible(b) else None

    def click(self):
        """Click the main button: what it crafted, showed on the map, or opened."""
        self.lua.execute("""
            local ns = ...
            Did = {}
            if not Open0 then Open0, Show0 = ns.UI.Open, ns.Waypoint.Show end
            ns.UI.Open = function(page, id) Did[#Did + 1] = { "open", page, id } end
            ns.Waypoint.Show = function(map, x, y, label) Did[#Did + 1] = { "map", map, x, y, label } end""", self.ns)
        before = len(self.calls)
        b = self.frame.card.main
        b.Click(b)
        self.lua.execute("local ns = ...; ns.UI.Open, ns.Waypoint.Show = Open0, Show0", self.ns)
        return [tuple(d.values()) for d in self.g.Did.values()] + self.calls[before:]

    @property
    def calls(self):
        return list(self.g.UIStub.tradeCalls.values())

    def fine(self):
        """Nothing cut off, nothing on top of something else, nothing outside, nothing tiny."""
        f = self.frame
        assert cut_off(self.lua, f) == []
        assert overlaps(self.lua, f) == []
        for b in seen(self.lua, f):
            if b.kind == "FontString" and b.text != "":
                assert b.size >= 14, b.text
            if b.kind in ("FontString", "Button"):
                assert b.left >= f.GetLeft(f) and b.right <= f.GetRight(f) + .01, b.text
                assert b.top <= f.GetTop(f) and b.bottom >= f.GetBottom(f) - .01, b.text


@pytest.fixture
def p(fc):
    fc.p = Panel(fc)
    yield fc.p
    assert list(fc.p.g.WowStub.printed.values()) == []


def link(p, text, root=None):
    """The clickable words with this text."""
    for b in written(p.lua, root or p.frame):
        if b.text == text and b.inside is not None:
            return b.inside
    raise AssertionError((text, p.reads()))


# The situations ------------------------------------------------------------------------------------

def test_ready_to_craft(p):
    p.bags = {2589: 999}
    f = p.open()
    said = p.reads()
    for t in ("Tailoring", "1 of 75", "Make 25", "Bolt of Linen Cloth", "Craft 25",
              "Materials", "1 of 1 ready", "Linen Cloth", "999 of 50", "You have all of it", "Then ", "Linen Cloak",
              "Full path"):
        assert t in said, (t, said)
    assert "Skill 1 to 26, orange: a point every time" in " ".join(said)
    assert f.card.star.IsShown(f.card.star) and list(f.card.star.color.values())[:3] == \
        list(p.ns.Theme.color.orange.values())[:3]
    assert not f.pinMode.IsShown(f.pinMode) and not f.card.plan.IsShown(f.card.plan)
    p.fine()
    assert p.click() == ["CraftRecipe 2963 25"]
    assert not any(t in said for t in ("?", "x")), "no question mark: the materials are always there"


def test_something_missing(p):
    p.bags = {}
    p.open()
    said = p.reads()
    for t in ("0 of 1 ready", "Need 50 more", "Find Linen Cloth", "Not enough for one yet."):
        assert t in said, (t, said)
    assert not p.frame.mats.coin.IsShown(p.frame.mats.coin), "no word of buying: nobody has a price for it"
    assert any(t.startswith("Dropped by ") for t in said)
    p.fine()
    assert p.click() == [("open", "item", 2589)]
    p.ns.Data.farms = p.lua.table_from({2589: p.lua.table()})
    p.fire("BAG_UPDATE_DELAYED")
    assert p.click() == [("open", "farms", 2589)]
    p.bags = {2589: 12}
    p.fire("BAG_UPDATE_DELAYED")
    assert p.main == "Craft 6" and "You have enough for 6." in p.reads()


def test_a_material_somebody_sells_is_shown_on_the_map(p):
    p.skills[197] = ("Tailoring", 30, 75)
    p.bags = {2996: 99}
    p.open()
    assert p.main == "Find Coarse Thread" and "10c each" in " ".join(p.reads())
    did = p.click()
    source = p.ns.Sources.For(2320, p.ns.State.Get().zone, p.ns.State.Get().faction)[1]
    assert did == [("map", source.map, source.x, source.y, p.ns.Links.To("npc", source.npc).text)]


def test_a_pinned_recipe(p):
    p.pin(2387, 4)
    p.bags = {2996: 99}
    f = p.open()
    said = p.reads()
    for t in ("Pinned recipe", "Raise my skill", "Make 4", "Linen Cloak", "Find Coarse Thread", "View plan",
              "0 of 4 crafts ready.", "1 of 2 ready", "Need 4 more"):
        assert t in said, (t, said)
    assert "Full path" not in said and not any(t.startswith(("Then", "Skill")) for t in said)
    p.fine()
    assert p.click()[0][0] == "map"
    plan = f.card.plan
    assert plan.GetTop(plan) == f.card.main.GetTop(f.card.main) and plan.GetHeight(plan) == 38, "side by side"
    plan.Click(plan)
    assert p.ns.UI.Current() == "home"
    p.bags = {2996: 99, 2320: 99}
    p.fire("BAG_UPDATE_DELAYED")
    assert p.main == "Craft 4" and "Ready in bags. Makes 4." in p.reads() and plan.IsShown(plan)
    p.fine()
    assert p.click() == ["CraftRecipe 2387 4"]
    skill, pinned = f.skillMode, f.pinMode
    assert pinned.selected and not skill.selected
    assert "Philosopher-Bold" in pinned.label.font[1] and "Philosopher-Regular" in skill.label.font[1], \
        "the switch that is on is known by more than its colour"
    skill.Click(skill)
    assert skill.selected and p.main != "Craft 4" and not plan.IsShown(plan) and "Full path" in p.reads()
    p.fine()


def test_what_lies_in_the_bank_is_said_on_the_card(p):
    p.pin(2963, 4)
    p.bags, p.bank = {2589: 3}, {2589: 2}
    p.open()
    said = " ".join(" ".join(p.reads()).split())
    assert "Take 2 Linen Cloth from your bank. You'll still need 3 more." in said
    p.fine()
    b = link(p, "Linen Cloth", p.frame.card)
    b.Click(b)
    assert p.ns.UI.Current() == ("item", 2589)


RANKS = """
FCData.npcs[61] = { name = "Shandrina", rank = 0, react = "AH", spots = { { 1429, 48.0, 62.0, 1 } } }
FCData.items[16072] = { name = "Expert Cookbook", src = {} }
FCData.prices = { [16072] = 10000 }
FCData.ranks = { [197] = { { name = "Apprentice", from = 1, cap = 75 },
    { name = "Journeyman", from = 50, cap = 150, level = 10, %s } } }"""


@pytest.mark.parametrize("how, lead, line", [
    ('how = "trainer", trainers = { 61 }, cost = 500', "Time to visit a trainer", "Nearest: Shandrina, "),
    ('how = "book", item = 16072, vendors = { 61 }', "Time to buy a book", "Buy Expert Cookbook.")])
def test_a_rank_to_learn(p, how, lead, line):
    p.lua.execute(RANKS % how)
    p.skills[197] = ("Tailoring", 75, 75)
    f = p.open()
    said = p.reads()
    assert lead in said and "Learn Journeyman" in said and p.main == "Show on map", said
    assert line in "".join(said) and "Shandrina" in said
    assert not f.mats.IsShown(f.mats) and any(t.startswith("Then ") for t in said) and "Full path" in said
    p.fine()
    assert p.click() == [("map", 1429, 48, 62, "Shandrina")]
    who = link(p, "Shandrina")
    who.Click(who)
    assert p.ns.UI.Current() == ("npc", 61)
    p.level = 5
    p.ns.State.Refresh()
    said = p.reads()
    assert "Reach level 10 first" in said and lead not in said and "Learn Journeyman" in said
    later = f.card.later
    assert p.main is None and later.IsVisible(later) and later.label.text == "Show on map", \
        "where to go is still there, but nothing calls the player to go now"
    p.fine()
    p.ns.UI.Open("home")
    later.Click(later)
    assert p.g.UIStub.mapCalls is None or list(p.g.UIStub.mapCalls.values())
    p.level = 10
    p.ns.State.Refresh()
    assert p.main == "Show on map" and not later.IsVisible(later)


def test_gathering_and_the_end(fc):
    p = Panel(fc, "tests/fixtures/data_gather.lua")
    p.skills = {186: ("Mining", 60, 75)}
    f = p.open(186)
    said = p.reads()
    for t in ("Mining", "Nothing to make here", "Go and gather", "Where to gather"):
        assert t in said, (t, said)
    assert "Ore you mine raises this skill, not crafting." in " ".join(said)
    assert not f.mats.IsShown(f.mats) and not f.after.IsShown(f.after)
    p.fine()
    assert p.click() == [("open", "profession", 186)]


def test_nothing_left_to_level(p):
    p.skills[197] = ("Tailoring", 300, 300)
    f = p.open()
    said = p.reads()
    assert "Skill 300" in said and "Nothing left to level" in said and p.main is None
    assert not f.mats.IsShown(f.mats) and not f.after.IsShown(f.after)
    p.fine()


def test_the_end_of_the_trainers_recipes_keeps_the_full_path(p):
    p.skills = {171: ("Alchemy", 10, 75)}
    p.known = set()
    f = p.open(171)
    said = " ".join(p.reads())
    assert "Your trainer has nothing more here." in said and "No better recipe yet" in said and p.main is None
    assert "Your trainer teaches" in said and f.after.full.IsVisible(f.after.full)
    p.fine()
    f.after.full.Click(f.after.full)
    assert p.ns.UI.Current() == ("profession", 171)


def test_a_recipe_to_learn_first(fc):
    p = Panel(fc, "tests/fixtures/data_learn.lua")
    p.skills, p.known = {171: ("Alchemy", 60, 75)}, {7183}
    p.open(171)
    said = p.reads()
    assert "Learn it first: " in "".join(said) and "Minor Mana Potion" in said and p.main == "Show on map"
    p.fine()
    assert p.click()[0][0] == "map" and p.calls == []


def test_an_enchantment_is_cast_from_the_games_window(p):
    p.skills = {333: ("Enchanting", 1, 75)}
    p.known = {7418}
    p.game = p.fc.game(BagCount=lambda i: 500)
    p.pin(7418, 1)
    f = p.open(333)
    assert "Cast it from the profession window." in " ".join(p.reads()) and p.main is None
    assert f.card.picture.picture.file.endswith("Painted\\enchanting.tga"), "it makes no item with a picture"
    p.fine()


# While a batch is made ----------------------------------------------------------------------------------

def batch(p, crafts, pinned=True):
    """Bolts of Linen Cloth, just started with exactly enough; done(n): so many are made, each in three seconds."""
    p.time = 100
    p.g.GetTime = lambda: p.time
    if pinned:
        p.pin(2963, crafts)
    p.bags = {2589: 2 * crafts}
    p.open()
    assert p.click() == [f"CraftRecipe 2963 {crafts}"]

    def done(made):
        p.time += 3
        p.bags = {2589: 2 * (crafts - made)}
        p.fire("BAG_UPDATE_DELAYED")
    return done


def off(p):
    """The main button is there, does nothing, and says what is being done."""
    b = p.frame.card.main
    return p.main == "Making 4" and not b.IsEnabled(b) and p.click() == []


def test_the_button_does_not_turn_into_another_one_while_the_batch_is_made(p):
    """It read "Find Linen Cloth" under the mouse after the first craft: a second click opened a page over the crafting."""
    done = batch(p, 4)
    for made in (1, 2, 3):
        done(made)
        assert off(p) and p.frame.view.now.action.kind == "find"
        p.fine()
    p.g.WowStub.HoldTimers()
    p.time += 3
    p.bags = {}
    p.g.WowStub.Fire("BAG_UPDATE_DELAYED")
    assert off(p), "and a moment longer"
    p.time += 1.6
    p.g.WowStub.RunTimers()
    b = p.frame.card.main
    assert p.main == "Find Linen Cloth" and b.IsEnabled(b), "then it draws itself again"
    assert p.click() == [("open", "item", 2589)]


def test_a_batch_that_stopped_halfway_gives_the_button_back(p):
    done = batch(p, 4)
    done(1)
    p.time += 7
    p.fire("BAG_UPDATE_DELAYED")
    assert off(p), "the next one may still come: the first took three seconds"
    p.time += 1
    p.fire("BAG_UPDATE_DELAYED")
    assert p.main == "Find Linen Cloth" and p.click() == [("open", "item", 2589)]


def test_a_batch_that_never_began_holds_nothing(p):
    batch(p, 4)
    p.time += 61
    p.bags = {}
    p.fire("BAG_UPDATE_DELAYED")
    assert p.main == "Find Linen Cloth"


def test_the_skill_path_goes_on_with_its_own_recipe_and_waits_with_the_rest(p):
    done = batch(p, 4, pinned=False)
    done(1)
    b = p.frame.card.main
    assert p.main == "Craft 3" and b.IsEnabled(b), "the same recipe: as before"
    done(3)
    assert p.main == "Craft 1"
    p.time += 3
    p.bags = {}
    p.fire("BAG_UPDATE_DELAYED")
    assert off(p)
    p.time += 60
    p.bags = {2589: 1}
    p.fire("BAG_UPDATE_DELAYED")
    assert p.main == "Find Linen Cloth" and b.IsEnabled(b), "long over"
    done = batch(p, 4, pinned=False)
    done(4)
    assert off(p)
    p.pin(2387, 4)
    p.ns.State.Refresh()
    assert p.main == "How to make Bolt of Linen Cloth" and b.IsEnabled(b), "the other switch is another card, which the player chose"


def test_closing_the_window_ends_the_waiting(p):
    done = batch(p, 4)
    done(1)
    assert off(p)
    p.fire("TRADE_SKILL_CLOSE")
    p.open()
    assert p.main == "Find Linen Cloth"


# Links and pictures ------------------------------------------------------------------------------------

def test_names_open_their_pages(p):
    f = p.open()
    for part, text, where in ((f.title, "Tailoring", ("profession", 197)),
                              (f.card, "Bolt of Linen Cloth", ("recipe", 2963)),
                              (f.mats, "Linen Cloth", ("item", 2589)), (f.after, "Linen Cloak", ("recipe", 2387)),
                              (f.after, "Full path", ("profession", 197))):
        b = link(p, text, part)
        b.Click(b)
        assert p.ns.UI.Current() == where, text


def test_the_pictures(p):
    f = p.open()
    art = "Interface\\AddOns\\ForeverCompendium\\Art\\"
    assert f.picture.picture.file == art + "Painted\\tailoring.tga"
    assert f.card.picture.itemID == p.ns.Recipes.Get(2963).makes and f.card.picture.GetWidth(f.card.picture) == 50
    assert f.mats.rows[1].item.icon.GetWidth(f.mats.rows[1].item.icon) == 36
    assert f.after.picture.itemID == p.ns.Recipes.Get(2387).makes
    p.ns.DB().paintedArt = False
    p.ns.Widgets.Repaint()
    assert f.picture.picture.file == art + "Symbols\\professions.tga", "painted artwork off: an outline"
    p.ns.DB().paintedArt = True
    p.ns.Widgets.SetTheme("contrast")
    assert f.picture.picture.file == art + "Symbols\\professions.tga"


# Every theme ----------------------------------------------------------------------------------------------

def lightness(c):
    lin = [v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4 for v in c[:3]]
    return .2126 * lin[0] + .7152 * lin[1] + .0722 * lin[2]


def contrast(a, b):
    a, b = sorted((lightness(a), lightness(b)), reverse=True)
    return (a + .05) / (b + .05)


@pytest.mark.parametrize("theme", THEMES)
def test_every_theme_has_the_same_layout_in_its_own_colours(p, theme):
    p.pin(2387, 4)
    p.bags = {2996: 99}
    f = p.open()
    before = [(b.kind, b.text, b.left, b.top) for b in seen(p.lua, f) if b.kind == "FontString"]
    p.ns.Widgets.SetTheme(theme)
    assert [(b.kind, b.text, b.left, b.top) for b in seen(p.lua, f) if b.kind == "FontString"] == before
    p.fine()
    night = theme == "night"
    for part in (f.card, f.mats, f.pinMode, f.skillMode):
        assert part.sky.picture.IsShown(part.sky.picture) is night, "a sky behind words only in Night Sky"
    assert f.card.trim.plain is not night
    color = p.ns.Theme.color
    assert list(f.shape.fill.color.values()) == list(color.bg.values()) and color.bg[4] == 1
    if not night:                                       # words on the sky: test_themes.py measures those
        bg = list(color.bg.values())
        over = lambda name: [c * color[name][4] + b * (1 - color[name][4]) for c, b in zip(color[name].values(), bg)]
        for b in written(p.lua, f):
            if b.text != p.main:                        # the main button has its own colours, measured there too
                ground = "missFill" if b.text.startswith("Need") else "panel"
                assert contrast(list(b.region.textColor.values()), over(ground)) >= 4.5, (b.text, ground)


# What moves --------------------------------------------------------------------------------------------------

def test_the_card_for_now_has_a_running_edge_and_it_rests_when_closed(p):
    clock = p.ns.Widgets.Clock
    f = p.open()
    assert clock.Count() == 1, "the edge of the card, always"
    phase = f.card.trim.phase
    p.g.UIStub.Tick(.1, 3)
    assert f.card.trim.phase != phase
    p.g.UIStub.openProfession = None
    p.fire("TRADE_SKILL_CLOSE")
    assert clock.Count() == 0, "nothing runs while the panel is closed"
    p.pin(2963, 4)
    p.open()
    assert clock.Count() == 1, "the card is the one thing that moves by itself, not the switch that is on"
    for on, off in ((f.pinMode, f.skillMode), (f.skillMode, f.pinMode)):
        on.Click(on)
        assert on.trim.frame.IsShown(on.trim.frame) and not off.trim.frame.IsShown(off.trim.frame)
        assert on.trim.Thick(on.trim) == 1 and f.card.trim.Thick(f.card.trim) == 2
        assert clock.Count() == 1
        on.scripts.OnEnter(on)
        assert clock.Count() == 2 and on.trim.Thick(on.trim) == 2
        on.scripts.OnLeave(on)
        assert clock.Count() == 1


def test_the_pictures_answer_when_they_are_pointed_at(p):
    f, clock = p.open(), p.ns.Widgets.Clock
    p.g.UIStub.icons[p.ns.Recipes.Get(2387).makes] = 132889
    p.fire("BAG_UPDATE_DELAYED")
    f.after.picture.SetItem(f.after.picture, p.ns.Recipes.Get(2387).makes)
    for picture in (f.picture, f.after.picture):
        p.g.UIStub.mouseOver = picture
        picture.scripts.OnEnter(picture)
        p.g.UIStub.Tick(.1, 3)
        assert picture.on and picture.strength == 1 and clock.Count() == 2
        assert picture.clicks is None and not picture.IsMouseClickEnabled(picture) \
            if picture.IsMouseClickEnabled else True, "the panel can still be dragged by it"
        p.g.UIStub.mouseOver = None
        picture.scripts.OnLeave(picture)
        p.g.UIStub.Tick(.1, 5)
        assert not picture.on and clock.Count() == 1


def test_moving_colours_off_stops_everything(p):
    p.pin(2963, 4)
    f = p.open()
    p.ns.Widgets.SetMotion(False)
    assert p.ns.Widgets.Clock.Count() == 0
    for b in (f.card.main, f.skillMode, f.card, f.mats.rows[1].item):
        if b.scripts.OnEnter:
            b.scripts.OnEnter(b)
    assert p.ns.Widgets.Clock.Count() == 0
    p.ns.UI.HoverCard.Hide()


# Where the rows break ------------------------------------------------------------------------------------------------

def rows_of(w):
    """What stands on each row of some words."""
    if not w.IsVisible(w):
        return []
    return ["".join(q.label.text for q in list(r.pieces.values())[:r.count]) for r in w.rows.values() if r.IsShown(r)]


def well_broken(p):
    """No row begins or ends with something that belongs between two others."""
    f, view = p.frame, p.frame.view
    card, after = f.card, f.after
    names = [r.item.name for r in f.mats.rows.values()]
    texts = [card.title, card.gain, after.name, after.sub, *card.lines.values(), *names,
             *[r.how for r in f.mats.rows.values()]]
    for rows in map(rows_of, texts):
        assert not any(r.startswith(("\u00b7", "-")) or r.endswith("\u00b7") for r in rows), rows
    assert len(rows_of(card.gain)) <= 1, rows_of(card.gain)
    then = rows_of(after.name)
    assert not then or then[0] not in ("Then", "Then learn"), then
    assert len(then) + len(rows_of(after.sub)) <= 3, (then, rows_of(after.sub))
    for r in f.mats.rows.values():
        assert r.under or len(rows_of(r.item.name)) <= 2, rows_of(r.item.name)
    if any(d.short > 0 for d in view.details.values()):
        shown = [r.item.itemID for r in f.mats.rows.values() if r.item.IsVisible(r.item)]
        assert any(d.short > 0 and d.item in shown for d in view.details.values()), "one that is missing is named"


def test_the_skill_line_is_one_row_with_large_numbers_too(p):
    p.lua.execute("local r = FCData.recipes[2387]; r.learn, r.yellow, r.green, r.grey = 150, 180, 290, 300;"
                  "FCData.ranks = nil")
    p.skills[197], p.bags = ("Tailoring", 155, 300), {}
    f = p.open()
    assert f.view.now.gain == "Skill 155 to 240, orange: a point every time"
    assert rows_of(f.card.gain) == ["To skill 240, orange: a point every time"], "that would take a second row"
    p.skills[197] = ("Tailoring", 36, 75)
    p.lua.execute("local r = FCData.recipes[2387]; r.learn, r.yellow, r.green, r.grey = 1, 35, 47, 60")
    p.ns.ProfessionView.NewPrices()
    p.ns.State.Refresh()
    assert rows_of(f.card.gain) == ["Skill 36 to 47, yellow: a point most times"], "where there is room, both ends"


def test_a_long_material_name_has_the_tag_under_it(p):
    use = "FCData.items[2589].name = %r"
    p.bags = {}
    f = p.open()
    row = f.mats.rows[1]
    tag, name = row.tag, row.item.name
    assert not row.under and tag.GetRight(tag) == pytest.approx(f.mats.GetRight(f.mats) - 11)
    for bags in ({}, {2589: 999}):
        p.bags = bags
        for text in ("Schematic: Tinker: Magnetic Displacement Generator", "Linen Cloth"):
            p.lua.execute(use % text)
            p.fire("BAG_UPDATE_DELAYED")
            p.fine()
            what = row.count if bags else tag
            if text == "Linen Cloth":
                assert not row.under and what.GetTop(what) > name.GetBottom(name)
            elif not bags:
                assert row.under and len(rows_of(name)) == 2, rows_of(name)
                assert tag.GetTop(tag) <= name.GetBottom(name) and tag.GetLeft(tag) == name.GetLeft(name)
                assert row.how.GetTop(row.how) <= tag.GetBottom(tag)


# Names as long as they come ---------------------------------------------------------------------------------------

pack = pytest.mark.skipif(not (PACK / "ForeverCompendium_Data.toc").exists(), reason="ForeverCompendium_Data is absent")
CAPS = (75, 150, 225, 300)


@pack
@pytest.mark.parametrize("faction", ["A", "H"])
@pytest.mark.parametrize("line", CRAFTS + (182, 186, 356, 393))
def test_nothing_is_cut_off_at_any_skill_with_empty_bags(fc, line, faction):
    """What was missed before: a bag with nothing in it, where every line says where to get it."""
    q = Player(fc, level=60, faction=faction)
    use_real_widths(q.lua)
    fine = Panel.fine
    for skill in (1, 40, 75, 110, 149, 150, 190, 225, 260, 290, 299, 300):
        cap = next(c for c in CAPS if skill <= c)
        if q.ns.Data.professions[line] is None:
            pytest.skip("not in the pack")
        q.skills[line] = (q.ns.Data.professions[line].name, skill, cap)
        for knows in (skill, max(1, skill - 20)):       # up to date with the trainer, and behind
            q.known = {r.spell for r in q.trainable(line, knows)}
            for bags in ({}, dict.fromkeys(q.ns.Data.usedIn, 7)):
                q.bags = bags
                q.open(line)
                q.frame = q.panel
                try:
                    fine(q)
                    well_broken(q)
                except AssertionError as e:
                    raise AssertionError(f"at {skill}, knows {knows}: {q.reads()}") from e
                q.fire("TRADE_SKILL_CLOSE")


@pack
@pytest.mark.parametrize("line", CRAFTS)
def test_the_longest_recipes_fit_when_they_are_pinned(fc, line):
    q = Player(fc, level=60)
    use_real_widths(q.lua)
    q.skills[line] = (q.ns.Data.professions[line].name, 150, 300)
    q.open(line)
    q.frame = q.panel
    recipes = list(q.ns.Recipes.ForProfession(line).values())
    names = lambda r: [q.ns.Recipes.ItemName(i) for i in (list(r.mats.values())[::2] if r.mats else [])]
    longest = sorted(recipes, key=lambda r: -len(r.name))[:12] + \
        sorted(recipes, key=lambda r: -max(map(len, names(r)), default=0))[:12] + \
        sorted(recipes, key=lambda r: -len(names(r)))[:6]
    db = q.ns.DB()
    for known in (True, False):
        q.known = {r.spell for r in recipes} if known else set()
        for r in longest:
            db.pinnedRecipe, db.pinnedCrafts = r.spell, 11
            q.ns.State.Refresh()
            assert q.now.pinned and q.now.title == r.name
            try:
                Panel.fine(q)
                well_broken(q)
            except AssertionError as e:
                raise AssertionError(f"{r.name}: {q.reads()}") from e


# Small screens and other sizes ----------------------------------------------------------------------------------------

def many(p, count):
    """Bolt of Linen Cloth now asks for this many materials nobody has heard of."""
    p.lua.execute("""
        local ns, count = ...
        local mats = {}
        for i = 1, count do mats[#mats + 1] = 90000 + i; mats[#mats + 1] = 2 end
        ns.Data.recipes[2963].mats = mats
        ns.Data.recipes[2387].learn = 50""", p.ns, count)
    p.known = {2963}


def screen(p, width, height):
    p.g.UIParent.SetSize(p.g.UIParent, width, height)


@pytest.mark.parametrize("pinned", [False, True])
def test_on_a_small_screen_the_least_needed_goes_first(p, pinned):
    screen(p, 1366, 768)
    many(p, 8)
    if pinned:
        p.pin(2963, 25)
    p.bags = {90002: 999, 90008: 999}
    p.g.UIStub.MakeProfessionFrame("ProfessionsFrame")          # its top is 100 from the top of the screen
    f = p.open()
    shown = [r.item.itemID for r in f.mats.rows.values() if r.item.IsVisible(r.item)]
    assert 1 <= len(shown) < 8 and f.GetBottom(f) >= 0
    assert 90001 in shown and 90002 not in shown and 90008 not in shown, "what is ready is needed least"
    assert "2 of 8 ready" in p.reads()
    p.fine()
    more = link(p, f"+{8 - len(shown)} more: open the recipe")
    more.Click(more)
    assert p.ns.UI.Current() == ("recipe", 2963)
    screen(p, 1366, 520)
    p.fire("BAG_UPDATE_DELAYED")
    assert f.GetBottom(f) >= 0 and f.card.main.IsVisible(f.card.main)
    assert not f.after.IsShown(f.after), "then what comes after"
    p.fine()
    screen(p, 1920, 1080)
    p.fire("BAG_UPDATE_DELAYED")
    assert len([r for r in f.mats.rows.values() if r.item.IsVisible(r.item)]) == 8 and not f.mats.more.IsShown(f.mats.more)


def at(p):
    """Where the panel stands, in the units of the screen: its left, right and top."""
    f = p.frame
    s = f.GetScale(f)
    point, rel, rel_point, x, y = f.GetPoint(f, 1)
    assert "TOP" in point
    k = rel.GetEffectiveScale(rel) / p.g.UIParent.GetEffectiveScale(p.g.UIParent)
    side = (rel.GetRight(rel) if "RIGHT" in rel_point else rel.GetLeft(rel)) * k + x * s
    top = (rel.GetTop(rel) if "TOP" in rel_point else rel.GetBottom(rel)) * k + y * s
    wide = f.GetWidth(f) * s
    return (side, side + wide, top) if "LEFT" in point else (side - wide, side, top)


def inside(p):
    """The whole panel is on the screen."""
    f = p.frame
    left, right, top = at(p)
    bottom = top - f.GetHeight(f) * f.GetScale(f)
    assert bottom >= -.01 and top <= p.g.UIParent.GetHeight(p.g.UIParent) + .01, (round(bottom), round(top), p.reads())
    return top


@pytest.mark.parametrize("size", [.9, 1, 1.1, 1.25])
def test_one_missing_material_is_always_named(p, size):
    """At 125 percent the list said only "+1 more: open the recipe"."""
    screen(p, 1366, 768)
    p.g.UIStub.MakeProfessionFrame("ProfessionsFrame")
    p.ns.UI.SetScale(size)
    for count in (1, 2, 8):
        many(p, count)
        for bags in ({}, {90001: 999}):
            for pinned in (False, True):
                p.pin(2963 if pinned else None, 25)
                p.bags = bags
                p.open()
                p.fine()
                inside(p)
                well_broken(p)
        p.fire("TRADE_SKILL_CLOSE")


@pack
def test_the_only_material_is_named_at_the_largest_size(fc):
    """First Aid at 246 on a 768 high screen: the list was the line "+1 more: open the recipe" and nothing else."""
    q = Player(fc, level=60, faction="A")
    use_real_widths(q.lua)
    q.g.UIStub.MakeProfessionFrame("ProfessionsFrame")
    screen(q, 1366, 768)
    q.learn(129, 226, 300)
    q.skills[129] = ("First Aid", 246, 300)
    q.open(129)
    q.ns.UI.SetScale(1.25)
    q.open(129)
    q.frame = q.panel
    assert q.now.unknown and [d.short > 0 for d in q.frame.view.details.values()] == [True]
    item = q.frame.mats.rows[1].item
    assert item.IsVisible(item) and not any("open the recipe" in t for t in q.reads()), q.reads()
    inside(q)
    well_broken(q)
    Panel.fine(q)


def test_a_list_with_no_room_for_a_name_does_not_say_more(p):
    screen(p, 1366, 300)
    p.g.UIStub.MakeProfessionFrame("ProfessionsFrame")
    many(p, 1)
    p.bags = {}
    p.open()
    assert "1 material: open the recipe" in p.reads() and not any("more:" in t for t in p.reads())
    many(p, 3)
    p.fire("BAG_UPDATE_DELAYED")
    assert "3 materials: open the recipe" in p.reads()
    p.fine()


def test_a_panel_too_high_for_its_place_moves_up_only_as_far_as_it_must(p):
    screen(p, 1366, 768)
    window = p.g.UIStub.MakeProfessionFrame("ProfessionsFrame")          # its top is 100 below that of the screen
    p.ns.UI.SetScale(1.25)
    p.open()
    assert inside(p) == pytest.approx(668)
    long = "Learn it first: " + "a trainer who lives far away and is hard to find, " * 6
    p.lua.execute("""
        local ns, long = ...
        local build = ns.HelperView.Build
        ns.HelperView.Build = function(...)
            local v = build(...)
            v.now.lines = Long and { { { text = long } } } or nil
            return v
        end""", p.ns, long)
    p.g.Long = True
    p.fire("BAG_UPDATE_DELAYED")
    top = inside(p)
    assert 668 < top <= 768
    f = p.frame
    assert top == 768 or top - f.GetHeight(f) * 1.25 == pytest.approx(8), "no further than it has to"
    assert at(p)[0] == pytest.approx(window.GetRight(window) + 8), "still beside the window"
    p.g.Long = None
    p.fire("BAG_UPDATE_DELAYED")
    assert inside(p) == pytest.approx(668), "and back"


@pack
@pytest.mark.parametrize("faction", ["A", "H"])
@pytest.mark.parametrize("wide", [1024, 1366])
def test_the_largest_size_fits_a_low_screen_with_any_recipe_pinned(fc, faction, wide):
    """1640 of 4436 pinned recipes ran below the screen: not known yet, and something in the bank."""
    q = Player(fc, level=60, faction=faction)
    use_real_widths(q.lua)
    q.g.UIStub.MakeProfessionFrame("ProfessionsFrame")
    screen(q, wide, 768)
    bank, alts = {}, {}
    fc.game(TotalCount=lambda i: bank.get(i, 0), AltCount=lambda i: alts.get(i, 0))
    q.skills[197] = ("Tailoring", 300, 300)
    q.open(197)
    q.ns.UI.SetScale(1.25)
    db = q.ns.DB()
    width = lambda r: sum(len(q.ns.Recipes.ItemName(i)) for i in r.recipeItems.values()) if r.recipeItems else 0
    for line in CRAFTS:
        q.skills = {line: (q.ns.Data.professions[line].name, 300, 300)}
        recipes = [r for r in q.ns.Recipes.ForProfession(line).values() if r.mats]
        hard = sorted(recipes, key=lambda r: -len(r.name) - width(r) - (60 if r.rep or r.quest or r.spec else 0))[:14]
        for r in hard:
            db.pinnedRecipe, db.pinnedCrafts = r.spell, 5
            first = r.mats[1]
            for bank, alts in (({first: 3}, {}), ({}, {first: 3}), ({}, {})):
                q.open(line)
                q.frame = q.panel
                assert q.now.pinned and q.now.unknown
                inside(q)
                well_broken(q)
                Panel.fine(q)


@pytest.mark.parametrize("size", [.9, 1, 1.1, 1.25])
@pytest.mark.parametrize("game", [1, .64, 1.2])
def test_every_size_keeps_the_panel_in_its_place(p, size, game):
    p.g.UIParent.SetScale(p.g.UIParent, game)
    window = p.g.UIStub.MakeProfessionFrame("ProfessionsFrame")          # 600 wide, 20 from the left
    p.ns.UI.SetScale(size)
    f = p.open()
    assert f.GetScale(f) == size
    assert at(p) == pytest.approx((628, 628 + 340 * size, 980)), "8 beside the window, at its top"
    window.SetScale(window, 1.5)                                         # the game's window at its own size
    p.fire("BAG_UPDATE_DELAYED")
    left, _, top = at(p)
    assert left == pytest.approx(window.GetRight(window) * 1.5 + 8) and top == pytest.approx(window.GetTop(window) * 1.5)
    window.SetScale(window, 1)
    # a place the player chose is kept in the units of the screen, whatever the size
    p.ns.DB().helperPos = p.lua.table_from({"x": 900, "y": 1000})
    p.fire("BAG_UPDATE_DELAYED")
    assert at(p)[0] == pytest.approx(900) and at(p)[2] == pytest.approx(1000)
    f.scripts.OnDragStart(f)
    f.ClearAllPoints(f)
    f.SetPoint(f, "TOPLEFT", p.g.UIParent, "BOTTOMLEFT", 500 / size, 990 / size)       # dropped at 500, 990
    f.scripts.OnDragStop(f)
    pos = p.ns.DB().helperPos
    assert (pos.x, pos.y) == pytest.approx((500, 990))


def test_the_size_changes_while_the_panel_is_open(p):
    p.g.UIStub.MakeProfessionFrame("ProfessionsFrame")
    f = p.open()
    p.ns.UI.SetScale(1.25)
    assert f.GetScale(f) == 1.25 and at(p) == pytest.approx((628, 628 + 425, 980))
    p.ns.DB().helperPos = p.lua.table_from({"x": 1900, "y": 200})
    p.ns.UI.SetScale(.9)
    left, right, top = at(p)
    assert right <= 1920 and top - f.GetHeight(f) * .9 >= -.01, "kept on the screen at its new size"


def test_with_a_larger_size_it_goes_left_before_it_would_leave_the_screen(p):
    p.lua.execute("""
        local w = CreateFrame("Frame", "ProfessionsFrame", UIParent)
        w:SetSize(600, 500)
        w:SetPoint("TOPRIGHT", UIParent, "TOPRIGHT", -360, -100)""")
    p.ns.UI.SetScale(1)
    p.open()
    assert at(p)[0] == pytest.approx(1568)
    p.ns.UI.SetScale(1.25)
    assert at(p)[1] == pytest.approx(960 - 8)


# How much work a bag change is ----------------------------------------------------------------------------------------------

def test_a_bag_change_that_changes_nothing_lays_out_no_words(p):
    p.pin(2387, 4)
    p.bags = {2996: 99}
    p.open()
    p.lua.execute("local ns = ...; Wraps = 0; local f = ns.HelperView.WrapParts;"
                  " ns.HelperView.WrapParts = function(...) Wraps = Wraps + 1; return f(...) end", p.ns)
    frames = len(p.g.WowStub.frames)
    for _ in range(3):
        p.fire("BAG_UPDATE_DELAYED")
    assert p.g.Wraps == 0 and len(p.g.WowStub.frames) == frames
    p.bags = {2996: 99, 2320: 1}
    p.fire("BAG_UPDATE_DELAYED")
    assert "Need 3 more" in p.reads() and p.g.Wraps <= 3 and len(p.g.WowStub.frames) == frames
