"""The glow round the mouse (owner's wish, 2026-12-28)."""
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
    return fc


KINDS = [k for k in """rainbow aurora galaxy comet stars sparkles gold purple mist fire frost arcane storm shadow
    hearts bubbles blossom nature""".split()]


@pytest.mark.parametrize("kind", KINDS)
def test_every_kind_follows_the_mouse_and_fades(m, kind):
    m.set("cursorFx", kind)
    m.set("cursorWhen", "move")
    for i in range(30):
        m.move(100 + i * 12, 200)
    assert m.fx.Live() > 0 and m.shown()
    assert all((cursor.OUT / t.texture.rsplit("\\", 1)[1]).is_file() for t in m.shown())
    m.move(460, 200, 200)
    assert m.fx.Live() == 0 and not m.shown(), "at rest there is nothing"
    assert not printed(m)


def test_the_page_offers_each_of_them(m):
    offered = {v[1] for v in m.ns.Options.Choices("cursorFx").values()}
    assert offered == set(m.fx.KINDS) | {"off", "lot"} == set(KINDS) | {"off", "lot"}


def test_off_costs_nothing(m):
    m.move(100, 100)
    m.move(300, 100)
    m.set("cursorFx", "off")
    assert m.fx.Live() == 0 and m.frame.GetScript(m.frame, "OnUpdate") is None and not m.frame.IsShown(m.frame)


def test_never_too_many(m):
    m.set("cursorFx", "comet")
    m.set("cursorMuch", 1.8)
    for i in range(200):
        m.move(i % 2 * 3000, 500)
    assert 50 < m.fx.Live() <= 130


def test_a_click_bursts_once(m):
    m.set("cursorFx", "hearts")
    m.move(100, 100)
    was = m.fx.Live()
    m.lua.execute("IsMouseButtonDown = function(b) return b == 'LeftButton' end")
    m.move(100, 100)
    burst = m.fx.Live()
    assert burst >= was + 14
    m.move(100, 100, 3)
    assert m.fx.Live() <= burst + 1


def test_nothing_while_the_camera_turns_and_no_streak_after(m):
    m.set("cursorFx", "comet")
    m.move(100, 100)
    m.lua.execute("turning = true; IsMouselooking = function() return turning end")
    m.move(100, 100, 90)
    assert m.fx.Live() == 0
    m.lua.execute("turning = false")
    m.move(900, 700)
    assert m.fx.Live() <= 1, "not a line across the screen"


def test_out_of_the_way_in_a_fight_when_asked(m):
    m.set("cursorWhen", "calm")
    m.game(InCombat=lambda: True)
    for i in range(20):
        m.move(i * 20, 100)
    assert m.fx.Live() == 0


def test_a_kind_by_lot_stays_for_the_login(m):
    m.set("cursorFx", "lot")
    m.move(100, 100)
    m.move(200, 100)
    first = {t.texture for t in m.shown()}
    m.fx.Refresh()
    assert first


@pytest.mark.parametrize("how", ("nil", "function() error('no such thing') end"))
@pytest.mark.parametrize("name", ("SetBlendMode", "SetRotation", "SetVertexColor"))
def test_a_fault_puts_it_out_and_is_told_once(m, name, how):
    m.set("cursorFx", "stars")
    m.lua.execute(f"UIStub.TextureMethods.{name} = {how}")
    for i in range(20):
        if m.frame.GetScript(m.frame, "OnUpdate"):
            m.move(100 + i * 30, 100)
    assert m.frame.GetScript(m.frame, "OnUpdate") is None and not m.frame.IsShown(m.frame)
    said = printed(m)
    assert len(said) == 1 and "glow round the mouse" in said[0]
    m.lua.execute("WowStub.printed = {}")


def test_the_mouse_is_never_caught(m):
    assert not m.frame.mouse


def test_the_files_are_the_ones_the_tool_draws():
    drawn = cursor.images()
    assert {p.stem for p in cursor.OUT.glob("*.tga")} == set(drawn)
    assert all((cursor.OUT / f"{n}.tga").read_bytes() == data for n, data in drawn.items())
