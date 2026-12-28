"""What follows the mouse (owner's wish, 2026-12-28): many kinds, each of a material of its own ("styles
should be distinct"), unbroken, and nothing in it blinks ("I just want them to flow without stutter")."""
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
    fc.strand = lambda s: [(ends(l), l.thickness, list(l.color.values())) for l in fc.shown() if l.kind == "Line" and l.sublevel == s]
    # pictures that lie behind the mouse: place, size, strength, file
    where = lambda t: list(t.points[len(t.points)].values())[-2:]
    fc.clouds = lambda: {id_: (*where(t), t.width, list(t.color.values())[3], t.texture.rsplit("\\", 1)[1][:-4])
                         for id_, t in enumerate(fc.frame.stubChildren.values()) if t.kind == "Texture" and t.layer == "ARTWORK" and t.shown and t.color and len(list(t.color.values())) > 3}
    return fc


KINDS = """rainbow aurora galaxy comet stars sparkles gold purple mist fire frost arcane storm shadow
    hearts bubbles blossom nature""".split()


MATERIAL = {"aurora": "curtain", "galaxy": "puff", "comet": "soft", "gold": "soft", "purple": "soft", "mist": "puff", "fire": "flame", "frost": "puff", "shadow": "puff"}
RIBBONS = {"rainbow", "arcane", "storm"}
STAYS = {"aurora", "galaxy", "comet", "stars", "purple", "mist", "fire", "arcane", "shadow"}


@pytest.mark.parametrize("kind", KINDS)
def test_every_kind_follows_the_mouse_and_calms_when_it_rests(m, kind):
    m.set("cursorFx", kind)
    for i in range(30):
        m.move(100 + i * 12, 200)
    assert m.shown()
    pictures = {t.texture.rsplit("\\", 1)[1] for t in m.shown()}
    assert all((cursor.OUT / p).is_file() for p in pictures)
    m.set("cursorMuch", 0)
    m.move(448, 200, 200)
    assert not m.pieces(), "the way is gone"
    rest = m.clouds().values()
    assert bool(rest) == (kind in STAYS)
    assert all(math.dist(c[:2], (448, 200)) < 90 for c in rest), "what stays is at the mouse"
    m.set("cursorWhen", "move")
    m.move(448, 200, 300)
    assert not m.shown() and m.fx.Live() == 0
    assert not printed(m)


def test_the_kinds_are_not_all_the_same(m):
    """'you made all of the mouse effects ribbons ... styles should be distinct'"""
    looks = {}
    for kind in KINDS:
        m.set("cursorFx", kind)
        for i in range(60):
            m.move(100 + i * 12, 200)
        assert bool(m.pieces()) == (kind in RIBBONS), kind
        if kind in MATERIAL:
            assert MATERIAL[kind] in {c[4] for c in m.clouds().values()}, kind
        k = m.fx.KINDS[kind]
        first = lambda e: e and (e[1].pic, *[round(v, 2) for v in (e[1].colours or e[1].fade or e[1].tints)[1].values()])
        looks[kind] = (len(m.pieces()), first(k.cloud), first(k.plume), first(k.halo), first(k.small))
        m.move(100, 200)
        m.set("cursorFx", "off")
    assert len(set(looks.values())) == len(KINDS)


@pytest.mark.parametrize("kind", sorted(MATERIAL))
@pytest.mark.parametrize("step", (2, 25, 60))
def test_a_cloud_has_no_gap_however_fast(m, kind, step):
    m.set("cursorFx", kind)
    m.set("cursorMuch", 0)
    for i in range(40):
        m.move(100 + i * step, 300)
    e = m.fx.KINDS[kind].cloud[1]
    head = 100 + 39 * step
    row = sorted((c[0], c[2]) for c in m.clouds().values() if c[4] == e.pic and head - e.gap * e.n * .6 < c[0] < head - 26)
    assert len(row) > 2
    strong = [b[0] - a[0] for a, b in zip(row, row[1:])]
    assert max(strong) < e.size[1] * .9, "each piece lies over the next"


@pytest.mark.parametrize("kind", KINDS)
def test_no_cloud_blinks(m, kind):
    """'still has a stutter or strobe issue ... as the mouse sits still and moves'"""
    m.set("cursorFx", kind)
    m.set("cursorMuch", 0)
    x, before = 100, {}
    for i in range(400):
        x += [9, 0, 2, 30, 0.2, 14][i // 9 % 6]
        m.move(x, 300)
        now = m.clouds()
        for k in before.keys() | now.keys():
            a, b = before.get(k), now.get(k)
            if a and not b:
                assert a[3] < .06, f"picture {i}: one goes out while it can be seen"
            elif a and b and math.dist(a[:2], b[:2]) < 45:
                assert a[3] - b[3] < .1, f"picture {i}: one drops in strength"
                assert b[3] - a[3] < .1 or abs(x - b[0]) < 75, f"picture {i}: one flares up away from the mouse"
        before = now


@pytest.mark.parametrize("kind", ("mist", "aurora", "purple", "galaxy", "shadow"))
def test_a_cloud_is_never_glaring(m, kind):
    """'the colors are too bright and thick'"""
    m.set("cursorFx", kind)
    m.set("cursorMuch", 0)
    for i in range(60):
        m.move(100 + i * 8, 300)
    assert all(c[3] < .5 for c in m.clouds().values() if c[4] in ("puff", "soft", "curtain"))


@pytest.mark.parametrize("step", (3, 40, 250))
def test_the_ribbon_has_no_gap_however_fast(m, step):
    """'the stream behind it isn't consistent ... when i move fast'"""
    m.set("cursorFx", "storm")
    x = 0
    for i in range(12):
        x += step
        m.move(x, 300 + 40 * math.sin(i))
    line = [p for p, _, _ in m.strand(1)]
    assert line[0][:2] == pytest.approx((x, 300 + 40 * math.sin(11))), "it begins at the mouse"
    for a, b in zip(line, line[1:]):
        assert a[2:] == b[:2], "each piece begins where the one before it ends"
    assert sum(math.dist(p[:2], p[2:]) for p in line) <= 460 * 1.1


def test_it_is_thin_and_runs_out(m):
    m.set("cursorFx", "storm")
    for i in range(20):
        m.move(i * 20, 300)
    half = m.strand(1)
    wide = [w for _, w, _ in half]
    strong = [c[3] for _, _, c in half]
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
    m.set("cursorFx", "arcane")
    m.set("cursorMuch", 0)
    for i in range(25):
        m.move(i * 25, 300)
    colours = [c[:3] for _, _, c in m.strand(1)]
    assert len(colours) > 25
    assert max(abs(a - b) for p, q in zip(colours, colours[1:]) for a, b in zip(p, q)) < .2


def test_the_rainbow_is_six_bands_side_by_side(m):
    for i in range(25):
        m.move(i * 25, 300)
    heads = [m.strand(k)[0] for k in range(1, 7)]
    high = [h[0][1] for h in heads]
    assert high == sorted(high, reverse=True), "red above, violet below"
    assert all(a - b < h[1] for a, b, h in zip(high, high[1:], heads)), "without a gap between them"
    assert len({tuple(c[:3]) for _, _, c in heads}) == 6


def test_the_comet_is_pink_and_violet(m):
    m.set("cursorFx", "comet")
    for i in range(25):
        m.move(i * 25, 300)
    for t in m.shown():
        r, g, b = list(t.color.values())[:3]
        assert b > g


def light(m):
    return next(t for t in m.frame.stubChildren.values() if t.kind == "Texture" and t.layer == "BACKGROUND")


def test_no_light_under_the_mouse_until_asked(m):
    m.move(100, 100, 60)
    assert not light(m).shown


SHAPES = ("soft", "ring", "rings", "sparkle", "rune", "flower", "heart", "moon")


@pytest.mark.parametrize("shape", SHAPES)
def test_the_light_has_many_shapes(m, shape):
    m.set("cursorLight", shape)
    m.move(300, 200, 60)
    l = light(m)
    assert l.shown and l.texture.endswith(f"{shape}.tga") and (cursor.OUT / f"{shape}.tga").is_file()
    was = l.alpha, l.width, list(l.color.values())
    m.move(300, 200, 60)
    assert (l.alpha, l.width, list(l.color.values())) == was, "steady"
    turns = l.rotation != 0
    m.set("cursorTurn", False)
    m.move(300, 200)
    assert l.rotation == 0 and turns == (shape not in ("soft", "ring", "heart", "moon"))


def test_the_light_has_colours_of_its_own(m):
    m.set("cursorLight", "ring")
    seen = set()
    for tint in ("ribbon", "purple", "pink", "red", "blue", "ice", "green", "gold", "white"):
        m.set("cursorTint", tint)
        m.move(300, 200)
        seen.add(tuple(light(m).color.values()))
    assert len(seen) == 9
    m.set("cursorTint", "rainbow")
    colours = []
    for _ in range(900):
        m.move(300, 200)
        colours.append(list(light(m).color.values())[:3])
    assert max(abs(a - b) for p, q in zip(colours, colours[1:]) for a, b in zip(p, q)) < .02, "no jumps"
    assert max(c[0] for c in colours) - min(c[0] for c in colours) > .4, "but it goes all the way round"


def test_the_light_while_the_mouse_moves_comes_and_goes_softly(m):
    m.set("cursorLight", "soft")
    m.set("cursorWhen", "move")
    seen = []
    for i in range(100):
        m.move(100 + min(i, 30) * 5, 100)
        seen.append(light(m).alpha if light(m).shown else 0)
    assert seen[30] > .3 and seen[-1] == 0
    assert max(abs(a - b) for a, b in zip(seen, seen[1:])) < .05


@pytest.mark.parametrize("when", ("always", "move"))
def test_not_in_a_fight_goes_with_either(m, when):
    m.set("cursorLight", "soft")
    m.set("cursorWhen", when)
    m.move(100, 100, 5)
    m.move(120, 100, 5)
    assert light(m).shown
    m.set("cursorCalm", True)
    m.game(InCombat=lambda: True)
    for i in range(40):
        m.move(120 + i * 20, 100)
    assert not m.shown() and not light(m).shown


def test_the_light_without_a_ribbon(m):
    m.set("cursorLight", "moon")
    m.set("cursorFx", "off")
    for i in range(30):
        m.move(100 + i * 10, 100)
    assert light(m).shown and not m.shown() and not printed(m)
    m.set("cursorLight", "off")
    assert m.frame.GetScript(m.frame, "OnUpdate") is None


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
    assert m.fx.Live() <= 90 and len(m.shown()) <= 90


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
    assert 5 <= m.fx.Live() <= 16, "once for each click"


def test_nothing_while_the_camera_turns_and_no_streak_after(m):
    m.set("cursorFx", "comet")
    m.move(100, 100)
    m.lua.execute("turning = true; IsMouselooking = function() return turning end")
    m.move(100, 100, 90)
    assert not m.shown()
    m.lua.execute("turning = false")
    m.move(900, 700)
    assert not m.pieces(), "not a line across the screen"


@pytest.mark.parametrize("how", ("nil", "function() error('no such thing') end"))
@pytest.mark.parametrize("name", ("SetStartPoint", "SetThickness"))
def test_a_fault_puts_it_out_and_is_told_once(m, name, how):
    m.lua.execute(f"UIStub.LineMethods.{name} = {how}")
    for i in range(20):
        if m.frame.GetScript(m.frame, "OnUpdate"):
            m.move(100 + i * 30, 100)
    assert m.frame.GetScript(m.frame, "OnUpdate") is None and not m.frame.IsShown(m.frame)
    said = printed(m)
    assert len(said) == 1 and "effect behind the mouse" in said[0]
    m.lua.execute("WowStub.printed = {}")


def test_the_mouse_is_never_caught(m):
    assert not m.frame.mouse


def test_the_files_are_the_ones_the_tool_draws():
    drawn = cursor.images()
    assert {p.stem for p in cursor.OUT.glob("*.tga")} == set(drawn)
    assert all((cursor.OUT / f"{n}.tga").read_bytes() == data for n, data in drawn.items())


def sign(m):
    return next(t for t in m.frame.stubChildren.values() if t.layer == "BACKGROUND" and t.sublevel == 1)


def test_the_arcane_symbol_is_apart_from_the_light(m):
    """'a separate option to turn off the arcane symbol or change its size ... separate from the light' (2026-12-28)"""
    m.set("cursorFx", "arcane")
    m.move(300, 300, 60)
    s = sign(m)
    assert s.shown and s.texture.endswith("rune.tga") and not light(m).shown
    was = s.GetWidth(s)
    m.set("cursorSignSize", 2.5)
    assert s.GetWidth(s) == pytest.approx(was * 2.5)
    m.set("cursorLight", "ring")
    m.set("cursorSign", False)
    m.move(300, 300, 60)
    assert not s.shown and light(m).shown, "the light stays"
    m.set("cursorSign", True)
    m.set("cursorFx", "fire")
    m.move(300, 300, 60)
    assert not s.shown, "it belongs to Arcane"
