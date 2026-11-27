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
