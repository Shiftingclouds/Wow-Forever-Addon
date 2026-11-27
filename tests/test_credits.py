from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_adapted_minimap_button_is_credited():
    licence = ROOT / "ForeverCompendium" / "LICENSES" / "ForeverDungeonRoutes-MIT.txt"
    assert licence.is_file()
    text = licence.read_text(encoding="utf-8")
    assert "MIT" in text or "Permission is hereby granted" in text
    head = "\n".join((ROOT / "ForeverCompendium" / "UI" / "MinimapButton.lua")
                     .read_text(encoding="utf-8").splitlines()[:8])
    assert "Forever Dungeon Routes" in head and "Checkov23" in head and "MIT" in head
    assert "Forever Dungeon Routes" in (ROOT / "README.md").read_text(encoding="utf-8")


def test_addon_folder_ships_its_own_gpl_licence():
    """Final fix, small 10: ForeverCompendium/LICENSE.txt is the repository's LICENSE."""
    shipped = ROOT / "ForeverCompendium" / "LICENSE.txt"
    assert shipped.is_file()
    norm = lambda p: p.read_bytes().replace(b"\r\n", b"\n")
    assert norm(shipped) == norm(ROOT / "LICENSE")
