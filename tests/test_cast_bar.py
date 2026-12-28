"""The nebula cast bar (owner's request, 2026-12-28). What it must do whatever it looks like: show the
right cast, end the right way, work when the game keeps the times secret, and give the game's own bar
back when it is off or fails."""
import pytest

from test_art import read_tga
from test_settings import printed
from fc_tools import castbar

GAME = """
    now, casting, channelling, length = 100, nil, nil, nil
    GetTime = function() return now end
    UnitCastingInfo = function() if casting then return unpack(casting, 1, 7) end end
    UnitChannelInfo = function() if channelling then return unpack(channelling, 1, 7) end end
    UnitCastingDuration = function() return length end
    UnitChannelDuration = function() return length end
    PlayerCastingBarFrame = CreateFrame("Frame", "PlayerCastingBarFrame", UIParent)
    PlayerCastingBarFrame:Hide()
"""


@pytest.fixture
def bar(fc):
    fc.load_all()
    fc.lua.execute(GAME)
    G = fc.lua.globals()
    G.WowStub.Fire("PLAYER_LOGIN")
    fc.G, fc.cast = G, fc.ns.UI.CastBar
    fc.frame = G.ForeverCompendiumCastBar
    fc.status = next(c for c in fc.frame.stubChildren.values() if c.kind == "StatusBar")
    fc.up = lambda: bool(fc.frame.IsShown(fc.frame))
    fc.words = lambda: [t for t in G.UIStub.Texts(fc.frame).values() if t]

    def tell(event, id="a", unit="player"):
        G.WowStub.Fire("UNIT_SPELLCAST_" + event, unit, id, 1)

    def start(name="Frostbolt", id="a", secs=2.5):
        G.casting = fc.lua.table(name, name, 135846, G.now * 1000, (G.now + secs) * 1000, False, id)
        tell("START", id)

    def wait(seconds):
        for _ in range(round(seconds / .05)):
            G.now += .05
            G.UIStub.Tick(.05, 1)
    fc.tell, fc.start, fc.wait = tell, start, wait
    fc.set = lambda k, v: (fc.ns.Options.Set(k, v), fc.cast.Refresh())
    return fc


def test_nothing_moves_while_nothing_is_cast(bar):
    assert not bar.up() and bar.frame.GetScript(bar.frame, "OnUpdate") is None


def test_a_cast_fills_the_bar(bar):
    bar.start()
    assert bar.up() and "Frostbolt" in bar.words() and "2.5" in bar.words()
    bar.wait(1)
    assert "1.5" in bar.words() and bar.status.value == pytest.approx(1)
    assert bar.status.max == 2.5


@pytest.mark.parametrize("order", (("SUCCEEDED", "STOP"), ("STOP", "SUCCEEDED")))
def test_it_ends_well(bar, order):
    bar.start()
    bar.G.casting = None
    for event in order:
        bar.tell(event)
    assert bar.cast.State() == "done"
    bar.wait(.8)
    assert not bar.up() and bar.frame.GetScript(bar.frame, "OnUpdate") is None


@pytest.mark.parametrize("order", (("INTERRUPTED", "STOP"), ("STOP", "INTERRUPTED"), ("FAILED", "STOP", "INTERRUPTED")))
def test_it_is_interrupted(bar, order):
    bar.start()
    bar.G.casting = None
    for event in order:
        bar.tell(event)
    assert bar.cast.State() == "broken" and "Interrupted" in bar.words()
    bar.wait(1)
    assert not bar.up()


def test_another_spell_pressed_meanwhile_changes_nothing(bar):
    bar.start()
    for event in ("FAILED", "SUCCEEDED", "INTERRUPTED"):
        bar.tell(event, "b")
    assert bar.cast.State() == "cast"


def test_the_next_cast_takes_over_from_one_that_fades(bar):
    bar.start()
    bar.tell("SUCCEEDED")
    bar.wait(.2)
    bar.start("Fireball", "b")
    assert bar.cast.State() == "cast" and bar.frame.alpha == 1 and "Fireball" in bar.words()
    bar.tell("STOP", "a")
    assert bar.cast.State() == "cast"


def test_pushed_back(bar):
    bar.start()
    bar.wait(1)
    bar.G.casting[4], bar.G.casting[5] = 100500, 103000
    bar.tell("DELAYED")
    assert "2.0" in bar.words()


def test_a_channel_runs_back(bar):
    bar.G.channelling = bar.lua.table("Fishing", "Channeling", 136245, 100000, 130000, False)
    bar.tell("CHANNEL_START", None)
    assert "Fishing" in bar.words() and "30.0" in bar.words()
    bar.wait(10)
    assert bar.status.value == pytest.approx(20)
    bar.G.channelling = None
    bar.tell("CHANNEL_STOP", None)
    bar.wait(.4)
    assert not bar.up()


def test_the_game_moves_the_fill_when_it_can(bar):
    """And nothing here reckons with a value that is secret."""
    bar.lua.execute("""
        Enum = Enum or {}
        Enum.StatusBarTimerDirection = {ElapsedTime = 0, RemainingTime = 1}
        local hidden = {}
        issecretvalue = function(v) return hidden[v] or false end
        local function secret() local t = setmetatable({}, {__lt = error, __le = error, __sub = error, __div = error, __concat = error}); hidden[t] = true; return t end
        casting = {secret(), secret(), secret(), secret(), secret(), secret(), secret()}
        length = {GetRemainingDuration = function() return 1.25 end}
        guid = secret()""")
    bar.G.WowStub.Fire("UNIT_SPELLCAST_START", "player", bar.G.guid, bar.G.guid)
    driven = lambda: bar.lua.eval("function(s) return rawequal(s.duration, length) end")(bar.status)
    assert bar.up() and driven() and bar.status.direction == 0
    assert "1.2" in bar.words() or "1.3" in bar.words()
    bar.wait(1)
    assert driven(), "left alone"
    bar.G.WowStub.Fire("UNIT_SPELLCAST_STOP", "player", bar.G.guid, bar.G.guid)
    bar.G.WowStub.Fire("UNIT_SPELLCAST_SUCCEEDED", "player", bar.G.guid, bar.G.guid)
    assert bar.cast.State() == "done"
    assert not printed(bar)


def test_the_games_own_bar_makes_room_and_comes_back(bar):
    theirs = bar.G.PlayerCastingBarFrame
    theirs.Show(theirs)
    assert not theirs.IsShown(theirs)
    theirs.isInEditMode = True
    theirs.Show(theirs)
    assert theirs.IsShown(theirs), "in Edit Mode it can be moved"
    theirs.isInEditMode = None
    bar.set("castBar", False)
    theirs.Hide(theirs)
    theirs.Show(theirs)
    assert theirs.IsShown(theirs)
    bar.start()
    assert not bar.up()


def test_a_fault_gives_the_games_bar_back(bar):
    bar.start()
    bar.status.SetValue = bar.lua.eval("function() error('boom') end")
    bar.G.UIStub.Tick(.05, 1)
    assert not bar.up() and "the game's own is back" in printed(bar)[-1]
    theirs = bar.G.PlayerCastingBarFrame
    theirs.Show(theirs)
    assert theirs.IsShown(theirs)


def test_it_is_shown_to_be_moved(bar):
    slash = bar.G.SlashCmdList.FOREVERCOMPENDIUM
    slash("cast")
    assert bar.up() and bar.frame.mouse
    bar.wait(8)
    assert bar.up(), "over and over"
    bar.start()
    assert "Frostbolt" in bar.words(), "a real cast comes first"
    bar.G.casting = None
    bar.tell("SUCCEEDED")
    bar.wait(1)
    assert any("Drag me" in w for w in bar.words())
    bar.frame.GetScript(bar.frame, "OnMouseUp")(bar.frame, "RightButton")
    bar.wait(1)
    assert not bar.up() and not bar.frame.mouse


def test_where_it_was_dragged_is_kept(bar):
    bar.ns.DB().castPos = bar.lua.table(x=40, y=-200)
    bar.cast.Refresh()
    point = bar.frame.points[1]
    assert (point[1], point[4], point[5]) == ("CENTER", 40, -200)


def test_what_is_on_it(bar):
    for key in ("castIcon", "castName", "castTime", "castStars"):
        bar.set(key, False)
    bar.set("castWidth", 480)
    bar.set("castHeight", 18)
    assert (bar.frame.GetWidth(bar.frame), bar.frame.GetHeight(bar.frame)) == (480, 18)
    bar.start()
    bar.wait(.5)
    seen = bar.lua.eval("""function(root)
        local n = 0
        local function look(f)
            for _, c in ipairs(f.stubChildren or {}) do
                if c.kind == "FontString" and c:IsVisible() and (c.text or "") ~= "" then n = n + 1 end
                look(c)
            end
        end
        look(root)
        return n
    end""")
    assert seen(bar.frame) == 0
    bar.set("castName", True)
    assert seen(bar.frame) == 1


def flying(bar):
    """The stars there are now: where each hangs from the end of the fill."""
    out = []
    for f in (c for layer in bar.frame.stubChildren.values() if layer.stubChildren for c in layer.stubChildren.values() if c.stubChildren):
        out += [t.points[1][4] for t in f.stubChildren.values() if t.kind == "Texture" and "meteor" in str(t.texture) and t.shown and t.points[1][3] == "RIGHT"]
    return out


def test_shooting_stars_chase_the_comet(bar):
    bar.start(secs=5)
    bar.wait(.1)
    first = flying(bar)
    assert first and all(x < 0 for x in first), "from behind"
    bar.wait(.1)
    assert max(flying(bar)) > max(first), "and they come nearer"
    bar.wait(1)
    assert len(flying(bar)) >= 2, "several at a time"


def test_none_with_the_switch_off_but_the_comet_stays(bar):
    bar.set("castStars", False)
    bar.start(secs=5)
    bar.wait(1)
    assert not flying(bar)
    comet = [t for layer in bar.frame.stubChildren.values() if layer.stubChildren for c in layer.stubChildren.values() if c.stubChildren
             for t in c.stubChildren.values() if "comet" in str(t.texture)]
    assert len(comet) == 1 and comet[0].shown
    look = lambda: list(comet[0].texCoord.values())
    was = look()
    bar.wait(.1)
    assert look() != was, "it burns"


def test_a_rectangle_or_round_ends(bar):
    masks = lambda: {m.texture.rsplit("\\", 1)[1] for m in bar.frame.cuts.values()}
    assert masks() == {"WHITE8x8"}
    bar.set("castShape", "round")
    assert masks() == {"shape.tga"}


def test_still_when_moving_colours_are_off(bar):
    bar.ns.Widgets.SetMotion(False)
    bar.start()
    far = lambda: list(bar.frame.far.texCoord.values())
    was = far()
    bar.wait(1)
    assert far() == was and "1.5" in bar.words(), "only the time goes on"


def test_the_files_are_the_ones_the_tool_draws():
    drawn = castbar.images()
    assert {p.stem for p in castbar.OUT.glob("*.tga")} == set(drawn)
    assert all((castbar.OUT / f"{n}.tga").read_bytes() == data for n, data in drawn.items())


def test_the_nebula_has_no_seam_and_the_shape_ends_in_nothing():
    w, h, px = read_tga((castbar.OUT / "nebula.tga").read_bytes())
    step = lambda a, b: sum(abs(px(a, y)[c] - px(b, y)[c]) for y in range(h) for c in range(3)) / h
    assert step(w - 1, 0) < 3 * max(step(x, x + 1) for x in range(0, w - 1, 16))
    for name in ("shape", "edge"):
        w, h, px = read_tga((castbar.OUT / f"{name}.tga").read_bytes())
        assert all(px(x, y)[3] == 0 for x in range(w) for y in (0, h - 1)) and all(px(x, y)[3] == 0 for y in range(h) for x in (0, w - 1))
