"""Fewer steps to a Wowhead page, and less need to go there.

Owner (2026-11-29): "Can you streamline the wowhead process or build a base of
information you can pull from?"

- /fc copy: a right-click copies the address straight to the clipboard, with no box.
  With the helper script in tools/ running, the browser then opens by itself.
- Hovering an item also shows the game's own tooltip (its stats and description)."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://www.wowhead.com/forever/"
CLOAK = 2387


@pytest.fixture
def ui(fc):
    fc.load_all()
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, AltCount=lambda i: 0, KnowsSpell=lambda s: True,
            Professions=lambda: fc.lua.table(fc.lua.table(skillLine=197, name="Tailoring", skill=40, max=75)))
    fc.G = fc.lua.globals()
    fc.ns.UI.Toggle()
    yield fc


def printed(fc):
    out = list(fc.G.WowStub.printed.values())
    fc.lua.execute("WowStub.printed = {}")
    return out


def right_click_profession(ui):
    ui.ns.UI.Open("recipe", CLOAK)
    piece = ui.ns.UI.PageFrame("recipe").subLine.pieces[1]
    piece.Click(piece, "RightButton")


def test_by_default_a_right_click_still_shows_the_box(ui):
    right_click_profession(ui)
    assert ui.ns.UI.linkBox.IsShown(ui.ns.UI.linkBox) and ui.G.UIStub.clipboard is None
    assert printed(ui) == []


def test_slash_fc_copy_turns_on_copying_without_the_box(ui):
    ui.G.SlashCmdList["FOREVERCOMPENDIUM"]("copy")
    said = printed(ui)
    assert len(said) == 1 and said[0].startswith("Wowhead addresses now go straight to your clipboard")
    ui.G.WowStub.HoldTimers()            # the notice is taken down again after a few seconds
    right_click_profession(ui)
    assert ui.G.UIStub.clipboard == BASE + "skill=197"
    box = ui.ns.UI.linkBox
    assert box is None or not box.IsShown(box), "no box to dismiss"
    assert ui.ns.UI.wowheadHint.GetText(ui.ns.UI.wowheadHint) == "Copied. Paste it into your browser."


def test_the_notice_goes_back_to_the_hint(ui):
    ui.G.SlashCmdList["FOREVERCOMPENDIUM"]("copy")
    printed(ui)
    ui.G.WowStub.HoldTimers()
    right_click_profession(ui)
    assert ui.ns.UI.wowheadHint.GetText(ui.ns.UI.wowheadHint) == "Copied. Paste it into your browser."
    ui.G.WowStub.RunTimers()
    assert ui.ns.UI.wowheadHint.GetText(ui.ns.UI.wowheadHint) == "Right-click any name for its Wowhead page."


def test_the_wowhead_button_copies_too(ui):
    ui.G.SlashCmdList["FOREVERCOMPENDIUM"]("copy")
    printed(ui)
    UI = ui.ns.UI
    UI.Open("recipe", CLOAK)
    UI.wowheadButton.Click(UI.wowheadButton)
    assert ui.G.UIStub.clipboard == BASE + "spell=" + str(CLOAK)


def test_slash_fc_copy_again_goes_back_to_the_box(ui):
    slash = ui.G.SlashCmdList["FOREVERCOMPENDIUM"]
    slash("copy")
    slash("copy")
    assert printed(ui)[1] == "Wowhead addresses are shown in a box again."
    right_click_profession(ui)
    assert ui.ns.UI.linkBox.IsShown(ui.ns.UI.linkBox) and ui.G.UIStub.clipboard is None


def test_a_client_without_the_copy_function_falls_back_to_the_box(ui):
    ui.G.SlashCmdList["FOREVERCOMPENDIUM"]("copy")
    printed(ui)
    ui.lua.execute("CopyToClipboard = nil")
    right_click_profession(ui)
    assert ui.ns.UI.linkBox.IsShown(ui.ns.UI.linkBox)


@pytest.mark.parametrize("answer", ["", "return 0"])
def test_a_copy_the_game_refuses_shows_the_box(ui, answer):
    """The game refuses quietly: no error, and not the length of the copied text."""
    ui.G.SlashCmdList["FOREVERCOMPENDIUM"]("copy")
    printed(ui)
    ui.lua.execute("function CopyToClipboard() %s end" % answer)
    right_click_profession(ui)
    assert ui.ns.UI.linkBox.IsShown(ui.ns.UI.linkBox)
    assert ui.ns.UI.wowheadHint.GetText(ui.ns.UI.wowheadHint) != "Copied. Paste it into your browser."


# The game's own tooltip beside our hover card ---------------------------------------------------

def material_button(ui):
    ui.ns.UI.Open("recipe", CLOAK)
    row = next(r for r in ui.ns.UI.PageFrame("recipe").list.rows.values() if r.IsShown(r) and r.tag.IsShown(r.tag))
    return row.matItem


def test_hovering_an_item_also_shows_the_games_tooltip_under_our_card(ui):
    b = material_button(ui)
    b.GetScript(b, "OnEnter")(b)
    card, tip = ui.ns.UI.HoverCard.frame, ui.G.GameTooltip
    assert card.IsShown(card) and tip.IsShown(tip)
    assert tip.item == b.itemID, "the game's tooltip for that item: its stats and description"
    assert ui.lua.eval("GameTooltip.owner == ForeverCompendiumHoverCard") is True
    assert tip.GetTop(tip) < card.GetBottom(card) and tip.GetLeft(tip) == card.GetLeft(card)


def test_leaving_the_item_hides_both(ui):
    b = material_button(ui)
    b.GetScript(b, "OnEnter")(b)
    b.GetScript(b, "OnLeave")(b)
    assert not ui.ns.UI.HoverCard.frame.IsShown(ui.ns.UI.HoverCard.frame)
    assert not ui.G.GameTooltip.IsShown(ui.G.GameTooltip)


def test_someone_elses_tooltip_is_left_alone(ui):
    b = material_button(ui)
    b.GetScript(b, "OnEnter")(b)
    ui.lua.execute("GameTooltip:SetOwner(UIParent, 'ANCHOR_NONE'); GameTooltip:Show()")
    b.GetScript(b, "OnLeave")(b)
    assert ui.G.GameTooltip.IsShown(ui.G.GameTooltip), "another addon took the tooltip: not ours to hide"


def test_a_client_whose_tooltip_cannot_show_items_still_shows_our_card(ui):
    ui.lua.execute("UIStub.GameTooltipMethods.SetItemByID = nil")
    b = material_button(ui)
    b.GetScript(b, "OnEnter")(b)
    assert ui.ns.UI.HoverCard.frame.IsShown(ui.ns.UI.HoverCard.frame)
    assert printed(ui) == []


# The helper that opens the browser -----------------------------------------------------------------

def test_the_pc_helper_only_opens_wowhead_forever_addresses():
    script = (ROOT / "tools" / "wowhead-opener.ps1").read_text(encoding="utf-8")
    assert "^https://www\\.wowhead\\.com/forever/[A-Za-z0-9=?&%+._~/-]+$" in script, "nothing else on the clipboard is ever opened"
    assert "Start-Process" in script and "Get-Clipboard" in script
    launcher = (ROOT / "tools" / "Start Wowhead Opener.cmd").read_text(encoding="utf-8")
    assert "wowhead-opener.ps1" in launcher
