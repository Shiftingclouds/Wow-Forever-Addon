import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _tokens():
    with open(ROOT / "design" / "tokens.json", encoding="utf-8") as f:
        return json.load(f)


def test_theme_matches_tokens(fc):
    fc.load("ForeverCompendium/UI/Theme.lua")
    tokens = _tokens()
    for name, rgba in tokens["color"].items():
        got = fc.ns.Theme.color[name]
        assert [round(got[i], 3) for i in (1, 2, 3, 4)] == [round(v, 3) for v in rgba], name
    for group in ("size", "space", "layout", "texture"):
        for name, value in tokens[group].items():
            assert fc.ns.Theme[group][name] == value, f"{group}.{name}"
    for name, path in tokens["font"].items():
        assert fc.ns.Theme.font[name] == path, f"font.{name}"
    assert fc.ns.Theme.rowHeight == tokens["rowHeight"]
    assert fc.ns.Theme.window.width == tokens["window"]["width"]
    assert fc.ns.Theme.window.height == tokens["window"]["height"]


def test_the_chosen_look_is_black_glass(fc):
    tokens = _tokens()
    assert tokens["chosen"].startswith("black glass")
    assert tokens["color"]["bg"] == [0.004, 0.004, 0.008, 1.0], "solid, near-pure black"
    assert tokens["rowHeight"] == 26


def test_theme_shapes_match_tokens_and_name_real_images(fc):
    fc.load("ForeverCompendium/UI/Theme.lua")
    tokens = _tokens()
    theme = fc.ns.Theme
    assert set(tokens["shape"]) == {"window", "card", "cardTop", "cardBottom", "tag", "button"}
    for name, shape in tokens["shape"].items():
        got = theme.shape[name]
        assert {k: got[k] for k in shape} == shape, name
        assert len(list(got.keys())) == len(shape), name
        for part in ("fill", "line"):
            path = tokens["texture"][shape[part]]
            assert path.startswith("Interface\\AddOns\\ForeverCompendium\\Art\\"), path
            assert (ROOT / "ForeverCompendium" / "Art" / path.rsplit("\\", 1)[1]).is_file(), path


def test_bundled_fonts_exist_with_their_licence(fc):
    tokens = _tokens()
    assert tokens["font"]["fallback"] == "Fonts\\FRIZQT__.TTF", "the game's own font"
    for name in ("body", "strong", "heading"):
        path = tokens["font"][name]
        assert path.startswith("Interface\\AddOns\\ForeverCompendium\\Fonts\\"), path
        assert (ROOT / "ForeverCompendium" / "Fonts" / path.rsplit("\\", 1)[1]).is_file(), path
    assert (ROOT / "ForeverCompendium" / "Fonts" / "OFL.txt").is_file()
