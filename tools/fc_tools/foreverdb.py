"""Download and load ForeverDB's published Lua files."""
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

import lupa.lua51 as lupa51

RAW = "https://raw.githubusercontent.com/foreverfraddons/forever-db/main/ForeverDB/"
LISTING = "https://api.github.com/repos/foreverfraddons/forever-db/contents/ForeverDB"
FILES = ["ForeverDB.lua", "ForeverDB_2.lua", "ForeverDB_3.lua", "ForeverDB_4.lua"]

# table name -> how many levels are keyed maps (deeper levels become lists when positional)
TABLES = {"meta": 0, "item": 1, "npc": 1, "obj": 1, "vend": 1, "vp": 2, "vendx": 2,
          "drop": 1, "skin": 1, "odrop": 1, "world": 1, "spm": 2, "spw": 1, "umap": 1,
          "nfac": 1}
ROW_TABLES = ("item", "npc", "obj", "umap")  # positional records, sometimes with gaps
SPF_TABLES = {"Zones": 1, "ProfessionTrainers": 1, "ZoneCells": 3}


def _get(url: str) -> bytes:
    """Fetch a URL with the standard library's default client identification."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url), timeout=120) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"GitHub refused {url}: HTTP {e.code} {e.reason}") from e


def _save(path: Path, data: bytes) -> None:
    part = path.with_name(path.name + ".part")
    part.write_bytes(data)
    os.replace(part, path)


def licence_files(dir) -> list[Path]:
    return sorted(Path(dir).glob("LICENSE-*.txt"))


def fetch(cache_dir) -> Path:
    """Make sure the four data files and every LICENSE-*.txt are in cache_dir; return it."""
    folder = Path(cache_dir)
    folder.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        if not (folder / name).exists():
            _save(folder / name, _get(RAW + name))
    if not licence_files(folder):
        names = [e["name"] for e in json.loads(_get(LISTING))
                 if e["name"].startswith("LICENSE-") and e["name"].endswith(".txt")]
        if not names:
            raise RuntimeError(f"no LICENSE-*.txt listed at {LISTING}")
        for name in names:
            _save(folder / name, _get(RAW + name))
    return folder


def _int_keys(keys) -> bool:
    return all(isinstance(k, int) and not isinstance(k, bool) and k >= 1 for k in keys)


def _list(items) -> list:
    out = [None] * max((k for k, _ in items), default=0)
    for k, v in items:
        out[k - 1] = _py(v, 0)
    return out


def _py(value, map_levels: int, rows: bool = False):
    """Lua table -> Python. The first `map_levels` levels stay dicts; below them a table with
    keys 1..n (gaps allowed when dense enough) becomes a list. With `rows`, the level below the
    maps is a positional record and always becomes a list, however sparse."""
    if lupa51.lua_type(value) != "table":
        return value
    items = list(value.items())
    keys = [k for k, _ in items]
    if map_levels <= 0:
        if (rows and _int_keys(keys)) or (keys and _int_keys(keys) and max(keys) <= 2 * len(keys)):
            return _list(items)
        return {k: _py(v, 0) for k, v in items}
    return {k: _py(v, map_levels - 1, rows) for k, v in items}


def load(dir) -> dict:
    """Run the four files in Lua 5.1 and convert the tables the build uses to Python."""
    folder = Path(dir)
    lua = lupa51.LuaRuntime(unpack_returned_tuples=True)
    loadstring = lua.eval("loadstring")
    for name in FILES:
        chunk = loadstring((folder / name).read_text(encoding="utf-8"), "@" + name)
        if isinstance(chunk, tuple):
            raise RuntimeError(f"cannot compile {folder / name}: {chunk[1]}")
        chunk("ForeverDB", lua.table())
    root = lua.globals().ForeverDB
    db = {name: _py(root[name], levels, name in ROW_TABLES) if root[name] is not None else {}
          for name, levels in TABLES.items()}
    spf = root.spf
    db["spf"] = {name: _py(spf[name], levels) if spf is not None and spf[name] is not None else {}
                 for name, levels in SPF_TABLES.items()}
    return db
