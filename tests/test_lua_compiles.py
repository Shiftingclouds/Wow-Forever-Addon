from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TOCS = ("ForeverCompendium/ForeverCompendium.toc", "ForeverCompendium_Data/ForeverCompendium_Data.toc")


@pytest.mark.parametrize("toc", TOCS)
def test_every_toc_file_exists_and_compiles(fc, toc):
    loadstring = fc.lua.eval("loadstring")
    files = fc.toc_files(toc)
    assert files
    for name in files:
        path = ROOT / name
        assert path.is_file(), f"{toc} names {name}, which does not exist"
        result = loadstring(path.read_text(encoding="utf-8"), "@" + name)
        assert not isinstance(result, tuple), f"{name}: {result[1]}"
