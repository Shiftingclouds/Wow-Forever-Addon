"""The ribbon behind the mouse (owner's wish, 2026-12-28): thin, unbroken, and nothing in it blinks."""
import math

import pytest

from test_settings import printed
from fc_tools import cursor


@pytest.fixture
def m(fc):
    fc.load_all()
    fc.G = fc.lua.globals()
    fc.G.WowStub.Fire("PLAYER_LOGIN")
    fc.fx, fc.frame = fc.ns.UI.CursorFx, fc.G.ForeverCompendiumCursor

    def set(key, value):
        fc.ns.Options.Set(key, value)
        fc.fx.Refresh()

    def move(x, y, frames=1):
        fc.G.UIStub.cursor[1], fc.G.UIStub.cursor[2] = x, y
        go = fc.frame.GetScript(fc.frame, "OnUpdate")
        for _ in range(frames):
            go(fc.frame, 1 / 60)
    fc.set, fc.move = set, move
    fc.shown = lambda: [t for t in fc.frame.stubChildren.values() if t.shown and t.layer == "ARTWORK"]
    ends = lambda l: (*list(getattr(l, "from").values())[2:4], *list(l.to.values())[2:4])
    fc.pieces = lambda: [(ends(l), l.thickness, list(l.color.values())) for l in fc.shown() if l.kind == "Line"]
    return fc


KINDS = """rainbow aurora galaxy comet stars sparkles gold purple mist fire frost arcane storm shadow
    hearts bubbles blossom nature""".split()


@pytest.mark.parametrize("kind", KINDS)
def test_every_kind_follows_the_mouse_and_goes_when_it_rests(m, kind):
    m.set("cursorFx", kind)
    m.set("cursorMuch", 2)
    for i in range(30):
        m.move(100 + i * 12, 200)
    assert m.pieces()
    pictures = {t.texture.rsplit("\\", 1)[1] for t in m.shown()}
    assert all((cursor.OUT / p).is_file() for p in pictures)
    m.move(460, 200, 200)
    assert m.fx.Live() == 0 and not m.shown(), "at rest there is nothing"
    assert not printed(m)


@pytest.mark.parametrize("step", (3, 40, 250))
def test_the_ribbon_has_no_gap_however_fast(m, step):
    """'the stream behind it isn't consistent ... when i move fast'"""
    m.set("cursorFx", "stars")
    x = 0
    for i in range(12):
        x += step
        m.move(x, 300 + 40 * math.sin(i))
    line = [p for p, _, _ in m.pieces()]
    assert line[0][:2] == pytest.approx((x, 300 + 40 * math.sin(11))), "it begins at the mouse"
    for a, b in zip(line, line[1:]):
        assert a[2:] == b[:2], "each piece begins where the one before it ends"
    assert sum(math.dist(p[:2], p[2:]) for p in line) <= 460 * 1.1


def test_it_is_thin_and_runs_out(m):
    for i in range(20):
        m.move(i * 20, 300)
    wide = [w for _, w, _ in m.pieces()]
    strong = [c[3] for _, _, c in m.pieces()]
    assert max(wide) < 4 and wide == sorted(wide, reverse=True) and strong == sorted(strong, reverse=True)
    assert strong[-1] < .05


@pytest.mark.parametrize("kind", KINDS)
def test_nothing_blinks(m, kind):
    """'the flicker is annoying', 'a flicker problem as the mouse sits still and moves'"""
    m.set("cursorFx", kind)
    m.set("cursorMuch", 0)
    x, before = 100, None
    for i in range(240):
        x += [9, 0, 2, 30, 0.2, 14][i // 9 % 6]          # goes, rests, creeps, flicks
        m.move(x, 300)
        light = sum(c[3] * w * math.dist(p[:2], p[2:]) for p, w, c in m.pieces())
        top = max([c[3] for _, _, c in m.pieces()], default=0)
        if before:
            assert abs(top - before[1]) < .2, f"picture {i}: the brightest place jumps"
            assert light - before[0] < .3 * max(light, before[0]) + 60, f"picture {i}: it flares up"
        before = light, top


def test_the_colours_run_into_each_other(m):
    for i in range(25):
        m.move(i * 25, 300)
    colours = [c[:3] for _, _, c in m.pieces()]
    assert len(colours) > 25
    assert max(abs(a - b) for p, q in zip(colours, colours[1:]) for a, b in zip(p, q)) < .2


def test_the_comet_is_pink_and_violet(m):
    m.set("cursorFx", "comet")
    for i in range(25):
        m.move(i * 25, 300)
    assert all(b > g for _, _, (r, g, b, a) in m.pieces())


def test_no_light_under_the_mouse_until_asked(m):
    lights = lambda: [t for t in m.frame.stubChildren.values() if t.kind == "Texture" and t.shown and t.layer in ("BACKGROUND", "BORDER")]
    m.move(100, 100)
    assert not lights()
    m.set("cursorGlow", True)
    m.move(100, 100)
    was = lights()[0].alpha, lights()[0].width, list(lights()[0].color.values())
    m.move(130, 100, 40)
    assert (lights()[0].alpha, lights()[0].width, list(lights()[0].color.values())) == was, "steady"
    m.set("cursorFx", "arcane")
    m.move(130, 100)
    assert len(lights()) == 2, "with its circle of signs"


def test_the_page_offers_each_of_them(m):
    offered = {v[1] for v in m.ns.Options.Choices("cursorFx").values()}
    assert offered == set(m.fx.KINDS) | {"off", "lot"} == set(KINDS) | {"off", "lot"}


def test_off_costs_nothing(m):
    m.move(100, 100)
    m.move(300, 100)
    m.set("cursorFx", "off")
    assert not m.shown() and m.frame.GetScript(m.frame, "OnUpdate") is None and not m.frame.IsShown(m.frame)


def test_never_too_many(m):
    m.set("cursorFx", "sparkles")
    m.set("cursorMuch", 2)
    m.set("cursorLong", 1.7)
    for i in range(200):
        m.move(i % 2 * 3000, 500)
    assert m.fx.Live() <= 60 and len(m.pieces()) <= 42


def test_a_click_only_when_asked(m):
    m.set("cursorFx", "hearts")
    m.move(100, 100)
    m.lua.execute("IsMouseButtonDown = function(b) return b == 'LeftButton' end")
    m.move(100, 100)
    assert m.fx.Live() == 0
    m.lua.execute("IsMouseButtonDown = function() return false end")
    m.set("cursorClick", True)
    m.move(100, 100)
    m.lua.execute("IsMouseButtonDown = function(b) return b == 'LeftButton' end")
    m.move(100, 100, 4)
    assert m.fx.Live() == 7, "once for each click"


def test_nothing_while_the_camera_turns_and_no_streak_after(m):
    m.set("cursorFx", "comet")
    m.move(100, 100)
    m.lua.execute("turning = true; IsMouselooking = function() return turning end")
    m.move(100, 100, 90)
    assert not m.shown()
    m.lua.execute("turning = false")
    m.move(900, 700)
    assert not m.pieces(), "not a line across the screen"


def test_out_of_the_way_in_a_fight_when_asked(m):
    m.set("cursorWhen", "calm")
    m.game(InCombat=lambda: True)
    for i in range(20):
        m.move(i * 20, 100)
    assert not m.shown()


@pytest.mark.parametrize("how", ("nil", "function() error('no such thing') end"))
@pytest.mark.parametrize("name", ("SetStartPoint", "SetThickness"))
def test_a_fault_puts_it_out_and_is_told_once(m, name, how):
    m.lua.execute(f"UIStub.LineMethods.{name} = {how}")
    for i in range(20):
        if m.frame.GetScript(m.frame, "OnUpdate"):
            m.move(100 + i * 30, 100)
    assert m.frame.GetScript(m.frame, "OnUpdate") is None and not m.frame.IsShown(m.frame)
    said = printed(m)
    assert len(said) == 1 and "ribbon behind the mouse" in said[0]
    m.lua.execute("WowStub.printed = {}")


def test_the_mouse_is_never_caught(m):
    assert not m.frame.mouse


def test_the_files_are_the_ones_the_tool_draws():
    drawn = cursor.images()
    assert {p.stem for p in cursor.OUT.glob("*.tga")} == set(drawn)
    assert all((cursor.OUT / f"{n}.tga").read_bytes() == data for n, data in drawn.items())
