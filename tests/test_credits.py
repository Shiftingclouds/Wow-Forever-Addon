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


def test_bundled_fonts_are_credited_with_their_licence():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "Encode Sans" in readme and "SIL Open Font Licence" in readme
    assert "ForeverCompendium/Fonts/OFL.txt" in readme
    licence = (ROOT / "ForeverCompendium" / "Fonts" / "OFL.txt").read_text(encoding="utf-8")
    assert "SIL Open Font License" in licence and "Encode" in licence


def test_the_night_sky_fonts_are_credited_with_their_licences():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    fonts = ROOT / "ForeverCompendium" / "Fonts"
    for family, author in (("Almendra", "Ana Sanfelippo"), ("Philosopher", "The Philosopher Project Authors")):
        name = f"{family}-OFL.txt"
        assert f"ForeverCompendium/Fonts/{name}" in readme and author in readme
        licence = (fonts / name).read_text(encoding="utf-8")
        assert "SIL Open Font License" in licence and author in licence
        assert list(fonts.glob(f"{family}-*.ttf")), family
        # shipped as they came with the design
        for shipped in fonts.glob(f"{family}-*.ttf"):
            assert shipped.read_bytes() == (ROOT / "design/mockups/suggested/fonts" / shipped.name).read_bytes()


def test_readme_says_how_the_images_are_made():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "fc_tools.art" in readme and "ForeverCompendium/Art" in readme
    assert "fc_tools.night" in readme and "ForeverCompendium/Art/Night" in readme
