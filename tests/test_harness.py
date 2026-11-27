import pytest


def test_lua_runtime_is_5_1(fc):
    assert fc.lua.eval("_VERSION") == "Lua 5.1"
    assert fc.lua.eval("unpack ~= nil")


def test_init_loads_and_registers_slash(fc):
    fc.load("ForeverCompendium/Core/Init.lua")
    assert fc.ns.VERSION is not None
    assert fc.lua.eval("SLASH_FOREVERCOMPENDIUM1") == "/fc"


def test_events_reach_handlers(fc):
    fc.load("ForeverCompendium/Core/Init.lua")
    seen = []
    fc.ns.On("PLAYER_LEVEL_UP", lambda *a: seen.append(a[0]))
    fc.lua.globals().WowStub.Fire("PLAYER_LEVEL_UP", 23)
    assert seen == [23]


def test_slash_without_arguments_prints_version(fc):
    fc.load("ForeverCompendium/Core/Init.lua")
    fc.lua.eval("SlashCmdList.FOREVERCOMPENDIUM")("")
    printed = list(fc.lua.globals().WowStub.printed.values())
    assert printed == ["Forever Compendium " + fc.ns.VERSION]


def test_load_core_loads_toc_core_files(fc):
    fc.load_core()
    assert fc.ns.VERSION is not None
    assert fc.ns.On is not None


def test_game_creates_ns_game_and_sets_functions(fc):
    assert fc.ns.Game is None
    fc.game(Build=lambda: "1.60.1.71139")
    assert fc.ns.Game.Build() == "1.60.1.71139"
    fc.game(Other=lambda: 5)
    assert fc.ns.Game.Build() == "1.60.1.71139"
    assert fc.ns.Game.Other() == 5


def test_db_creates_defaults_once(fc):
    fc.load("ForeverCompendium/Core/Init.lua")
    db = fc.ns.DB()
    assert db.version == 1
    assert list(db.favourites.keys()) == []
    assert list(db.recents.keys()) == []
    assert list(db.window.keys()) == []
    db.version = 7
    assert fc.ns.DB().version == 7
    assert fc.lua.globals().ForeverCompendiumDB.version == 7


def test_data_missing_file_raises_clear_error(fc):
    with pytest.raises(FileNotFoundError, match="data file"):
        fc.data("tests/fixtures/does_not_exist.lua")


def test_data_runs_file_and_sets_ns_data(fc, tmp_path):
    f = tmp_path / "d.lua"
    f.write_text('FCData = { meta = { build = "x" } }')
    fc.data(str(f))
    assert fc.ns.Data.meta.build == "x"
