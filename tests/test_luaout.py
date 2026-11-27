import lupa.lua51 as lupa51

from fc_tools.luaout import dumps, write_pack


def test_dumps_is_deterministic_lua():
    assert dumps({"b": 1, "a": [1, 2.0, "x\"y"], 3: None}) == '{a={1,2,"x\\"y"},b=1}'


def test_dumps_number_keys_before_names_and_awkward_names_bracketed():
    assert dumps({"z": True, 10: "a", 2: False, "end": 1, "has space": 2}) == \
        '{[2]=false,[10]="a",["end"]=1,["has space"]=2,z=true}'


def test_dumps_escapes_control_characters_and_backslashes():
    lua = lupa51.LuaRuntime()
    text = 'a\\b\n"c"\r\x00\x7fé'
    assert lua.eval(dumps(text)) == text


def test_dumps_floats_round_trip():
    assert dumps([0.5, 0.125, -3.0, 1e-07]) == "{0.5,0.125,-3,1e-07}"


def test_write_pack_runs_as_many_small_statements(tmp_path):
    path = tmp_path / "Big.lua"
    big = {i: {"name": f"n{i}", "v": [i, i + 1]} for i in range(1, 30001)}
    write_pack(path, "1.60.1.71139", {"items": big, "meta": {"build": "1.60.1.71139"}})
    text = path.read_text(encoding="utf-8")
    assert text.startswith("-- Forever Compendium data, game build 1.60.1.71139")
    assert "t[30000]=" in text
    lua = lupa51.LuaRuntime()
    chunk = lua.eval("loadstring")(text, "@Big.lua")
    assert not isinstance(chunk, tuple), chunk
    chunk("ForeverCompendium_Data", lua.table())
    d = lua.globals().FCData
    assert d["items"][29999].name == "n29999" and d["items"][30000].v[2] == 30001
    assert d.meta.build == "1.60.1.71139"


def test_write_pack_splits_a_table_across_numbered_files(tmp_path):
    big = {i: {"name": f"n{i}", "v": [i, i + 1]} for i in range(1, 3001)}
    files = write_pack(tmp_path / "Big.lua", "1.60.1.71139", {"items": big}, max_bytes=20000)
    assert [f.name for f in files][:2] == ["Big.lua", "Big_2.lua"] and len(files) > 2
    assert all(f.stat().st_size < 20000 + 12000 for f in files)
    lua = lupa51.LuaRuntime()
    for f in files:
        chunk = lua.eval("loadstring")(f.read_text(encoding="utf-8"), "@" + f.name)
        assert not isinstance(chunk, tuple), chunk
        chunk("ForeverCompendium_Data", lua.table())
    d = lua.globals().FCData
    assert d["items"][1].name == "n1" and d["items"][3000].v[2] == 3001
    assert lua.eval("function(t) local n = 0 for _ in pairs(t) do n = n + 1 end return n end")(
        d["items"]) == 3000
