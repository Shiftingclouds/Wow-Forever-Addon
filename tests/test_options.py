"""Settings for everything: features on and off, size, looks, text, behaviour (owner's request, 2026-12-28)."""
import pytest

from test_settings import button, g, settings, tab, texts, ui  # noqa: F401  (fixture)


def click(fc, page, text):
    b = button(fc, page, text)
    b.Click(b)


def set_(fc, key, value):
    fc.ns.Options.Set(key, value)


def test_every_option_is_on_the_page(ui):
    from conftest import ROOT
    page = (ROOT / "ForeverCompendium/UI/Pages/Settings.lua").read_text(encoding="utf-8")
    code = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "ForeverCompendium").rglob("*.lua") if p.name != "Settings.lua" and p.name != "Options.lua")
    for key in ui.ns.Options.Keys().values():
        assert f'"{key}"' in page, key
        assert key.startswith("menu_") or f'"{key}"' in code, f"{key} does nothing"


def test_every_switch_works_both_ways_and_no_tab_runs_off_the_page(ui):
    page = settings(ui)
    ui.ns.UI.EnsureData()
    for name in [b.tab for b in page.tabs.values()]:
        tab(ui, name)
        shown = next(p for p in page.pages.values() if p.IsShown(p))
        assert shown.high <= shown.GetHeight(shown), (name, shown.high, shown.GetHeight(shown))
        for made in shown.lines.values():
            if made.switch:
                before = made.switch.label.text
                made.switch.Click(made.switch)
                assert made.switch.label.text != before
                made.switch.Click(made.switch)
                assert made.switch.label.text == before
            for b in (made["values"].values() if made["values"] else ()):
                b.Click(b)
                assert b.selected, (name, b.label.text)


def test_only_known_values_are_used_and_defaults_are_not_saved(ui):
    O = ui.ns.Options
    ui.ns.DB().options = ui.lua.table(textSize=50, font="wingdings", locked="yes", speed=2)
    assert (O.Get("textSize"), O.Get("font"), O.Get("locked"), O.Get("speed")) == (0, "story", False, 2)
    O.Set("speed", 1)
    assert ui.ns.DB().options.speed is None
    ui.ns.DB().options = 7
    assert O.Get("itemCard") is True


def test_text_size_and_letters_change_what_is_on_screen(ui):
    page = settings(ui)
    label = ui.ns.UI.wowheadHint
    path, size, _ = label.GetFont(label)
    b = button(ui, page, "Largest")
    wide = page.tabs[1].GetWidth(page.tabs[1])
    b.Click(b)
    assert label.GetFont(label)[1] == size + 2
    click(ui, page, "Narrow")
    assert label.GetFont(label)[0].endswith("ARIALN.TTF")
    click(ui, page, "Normal")
    click(ui, page, "Storybook")
    assert tuple(label.GetFont(label))[:2] == (path, size)
    assert page.tabs[1].GetWidth(page.tabs[1]) == wide


def test_a_see_through_window_keeps_its_letters_solid(ui):
    settings(ui)
    shape = ui.ns.UI.frame.shape
    assert (shape.fill.color[4], shape.backing.color[4]) == (1, 1)
    set_(ui, "ground", .8)
    ui.ns.Widgets.Restyle()
    assert (shape.fill.color[4], shape.backing.color[4]) == (pytest.approx(.8), 0)
    assert ui.ns.Theme.color.bg[4] == 1, "dark letters on a bright button use this colour"


def test_looks_are_there_again_after_a_reload(fc):
    fc.load_all()
    fc.ns.DB().options = fc.lua.table(textSize=1, speed=2, brightText=True, edges=0)
    dim = fc.ns.Theme.color.textDim[1]
    size, thin = fc.ns.Theme.size.body, fc.ns.Theme.motion.thin
    g(fc).WowStub.Fire("PLAYER_LOGIN")
    T = fc.ns.Theme
    assert (T.size.body, T.motion.thin, T.motion.soft) == (size + 1, 2 * thin, 0)
    assert T.color.textDim[1] > dim


def test_each_panel_has_its_own_size(ui):
    ui.ns.UI.Open("settings")
    ui.ns.UI.HoverCard.Show(ui.ns.UI.frame, 2589)
    card = ui.ns.UI.HoverCard.frame
    ui.ns.UI.SetScale(1.25)
    assert card.scale == 1.25
    set_(ui, "popScale", .9)
    ui.ns.UI.Rescale()
    ui.ns.UI.SetScale(1.1)
    assert card.scale == .9 and ui.ns.UI.frame.scale == 1.1


def test_the_menu_closes_up_and_headings_go_with_their_pages(ui):
    page = settings(ui)
    U = ui.ns.UI
    by = {b.page: b for b in U.navButtons.values()}
    top = by["settings"].points[1][5]
    for name in ("Favourites", "Recent"):
        click(ui, page, name + ": on")
    assert not by["favourites"].IsShown(by["favourites"])
    assert not U.navHeads[2].IsShown(U.navHeads[2]) and U.navHeads[1].IsShown(U.navHeads[1])
    assert by["settings"].IsShown(by["settings"]) and by["settings"].points[1][5] > top
    click(ui, page, "Favourites: off")
    click(ui, page, "Recent: off")
    assert by["settings"].points[1][5] == top


def test_it_opens_on_the_page_you_chose(ui):
    U = ui.ns.UI
    set_(ui, "startPage", "crafting")
    U.Open("settings")
    U.Toggle()
    U.Toggle()
    assert U.title.text == "Crafting"


def test_escape_can_be_left_to_the_game(ui):
    page = settings(ui)
    special = g(ui).UISpecialFrames
    assert list(special.values()).count("ForeverCompendiumFrame") == 1
    click(ui, page, "Escape closes the window: on")
    assert "ForeverCompendiumFrame" not in list(special.values())
    click(ui, page, "Escape closes the window: off")
    assert list(special.values()).count("ForeverCompendiumFrame") == 1


def test_out_of_the_way_in_a_fight_and_back(ui):
    U, fire = ui.ns.UI, g(ui).WowStub.Fire
    U.Open("settings")
    fire("PLAYER_REGEN_DISABLED")
    assert U.frame.IsShown(U.frame), "only when asked for"
    set_(ui, "fightHide", True)
    fire("PLAYER_REGEN_DISABLED")
    assert not U.frame.IsShown(U.frame)
    fire("PLAYER_REGEN_ENABLED")
    assert U.frame.IsShown(U.frame) and U.title.text == "Settings"
    U.Toggle()
    fire("PLAYER_REGEN_DISABLED")
    fire("PLAYER_REGEN_ENABLED")
    assert not U.frame.IsShown(U.frame), "it was closed before the fight"


def test_item_cards_links_and_the_bottom_line_can_go(ui):
    U = ui.ns.UI
    U.Open("item", 2589)
    assert U.wowheadButton.IsShown(U.wowheadButton) and U.strip.IsShown(U.strip)
    for key in ("itemCard", "wowhead", "strip"):
        set_(ui, key, False)
    U.Refresh()
    U.ShowHint()
    assert not U.wowheadButton.IsShown(U.wowheadButton) and not U.strip.IsShown(U.strip)
    assert U.wowheadHint.text == ""
    U.HoverCard.Show(U.frame, 2589)
    assert U.HoverCard.frame is None or not U.HoverCard.frame.IsShown(U.HoverCard.frame)
    U.HoverCard.Hide()


def test_everything_back_takes_two_clicks_and_keeps_what_is_no_setting(ui):
    g(ui).GetTime = lambda: 100
    db = ui.ns.DB()
    db.learnedQuests = ui.lua.table_from({1: ui.lua.table(n=1, s=60)})
    db.tipOff, db.minimapHidden = True, True
    set_(ui, "textSize", 2)
    ui.ns.Widgets.Restyle()
    page = settings(ui)
    click(ui, page, "All settings as they came")
    assert db.tipOff and ui.ns.Option("textSize") == 2, "one click only asks"
    click(ui, page, "Click again to do it")
    assert db.tipOff is None and db.minimapHidden is None and ui.ns.Option("textSize") == 0
    assert ui.ns.Theme.size.body == 14 and db.learnedQuests[1] is not None
    assert g(ui).ForeverCompendiumMinimapButton.IsShown(g(ui).ForeverCompendiumMinimapButton)
    click(ui, page, "Forget what was learned from my play")
    click(ui, page, "Click again to do it")
    assert db.learnedQuests is None


@pytest.mark.parametrize("size", [0, 1, 2])
def test_no_line_of_the_page_is_cut_or_covered(ui, size):
    from letters import cut_off, overlaps, use_real_widths
    use_real_widths(ui.lua)
    page = settings(ui)
    set_(ui, "textSize", size)
    ui.ns.Widgets.Restyle()
    for name in [b.tab for b in page.tabs.values()]:
        tab(ui, name)
        assert not overlaps(ui.lua, page), name
        assert not cut_off(ui.lua, page), name


def test_the_town_checklist_costs_nothing_when_it_is_off(ui):
    watching = lambda: [f for f in g(ui).WowStub.frames.values() if f.scripts and f.scripts.OnUpdate]
    before = len(watching())
    ui.ns.UI.TownCard.Toggle()
    assert len(watching()) == before - 1


def test_a_slider_beside_the_presets(ui):
    """'maybe having both options, presets and sliders is better' (owner, 2026-12-28)"""
    page = (settings(ui), tab(ui, "mouse"))[1]
    shown = next(p for p in page.pages.values() if p.IsShown(p))
    line = next(m for m in shown.lines.values() if m.line.name == "Width")
    s = line.slider
    g(ui).UIStub.cursor[1] = s.GetLeft(s) + s.GetWidth(s) / 2
    s.GetScript(s, "OnMouseDown")(s, "LeftButton")
    half = ui.ns.Option("cursorSize")
    assert 1.9 < half < 2.4 and s.words.text == f"{round(half * 100)}%", "halfway, at once"
    g(ui).UIStub.cursor[1] = s.GetLeft(s) + 5000
    s.GetScript(s, "OnUpdate")(s, .1)
    assert ui.ns.Option("cursorSize") == 4, "never past the end"
    s.GetScript(s, "OnMouseUp")(s, "LeftButton")
    assert s.GetScript(s, "OnUpdate") is None
    s.GetScript(s, "OnMouseWheel")(s, -1)
    assert abs(ui.ns.Option("cursorSize") - 3.9) < 1e-6
    preset = next(b for b in line["values"].values() if b.value == 1)
    assert not preset.selected
    preset.Click(preset)
    assert preset.selected and s.words.text == "100%"


def test_the_size_of_the_window_waits_until_the_slider_is_let_go(ui):
    page = (settings(ui), tab(ui, "look"))[1]
    shown = next(p for p in page.pages.values() if p.IsShown(p))
    s = next(m for m in shown.lines.values() if m.line.name == "The window").slider
    was = ui.ns.UI.Scale()
    g(ui).UIStub.cursor[1] = s.GetLeft(s)
    s.GetScript(s, "OnMouseDown")(s, "LeftButton")
    assert ui.ns.UI.Scale() == was
    s.GetScript(s, "OnMouseUp")(s, "LeftButton")
    assert ui.ns.UI.Scale() < was


def test_every_slider_reaches_its_presets_and_refuses_nonsense(ui):
    O = ui.ns.Options
    for key in O.Keys().values():
        r = O.Range(key)
        if r is None:
            continue
        values = [c[1] for c in O.Choices(key).values()]
        assert all(r[1] <= v <= r[2] for v in values if v or key != "popScale"), key
        for bad in (r[2] + 1, -5, "much"):
            O.Set(key, bad)
            assert O.Get(key) == O.Default(key), key
        O.Set(key, None)
