"""Download and load ForeverDB's published Lua files."""
import hashlib
import json
import os
import re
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
          "nfac": 1, "gnode": 1, "seenr": 2, "seen": 2, "ind": 1,
          # factions, the side each serves
          "rfac": 1, "rfaci": 1,
          # zone borders, spawn points with their height, events (which creature, their names)
          "zbord": 1, "spwz": 1, "nevent": 1, "gevent": 1,
          # quests (rewards, names, flags, gone ones), what containers hold, and disenchanting
          # (item -> table, table -> results, brackets)
          "rew": 1, "quest": 1, "qflag": 1, "qgone": 1, "qnoclient": 1,
          "idrop": 1, "idis": 1, "dloot": 1, "drule": 1}
ROW_TABLES = ("item", "npc", "obj", "umap", "quest")  # positional records, sometimes with gaps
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


def _chunks(names):
    parts = {n for n in names if re.fullmatch(r"ForeverDB(?:_[0-9]+)?\.lua", n)}
    order = ["ForeverDB.lua"] + [f"ForeverDB_{i}.lua" for i in range(2, len(parts) + 1)]
    if len(parts) < len(FILES) or set(order) != parts:
        raise RuntimeError("Incomplete ForeverDB data chunks")
    return order


def fetch(cache_dir, refresh=False) -> Path:
    """Check every data chunk against its Git blob ID before updating the cache."""
    folder = Path(cache_dir)
    folder.mkdir(parents=True, exist_ok=True)
    manifest = folder / "snapshot.json"
    if not refresh and manifest.exists() and all(
            (folder / n).is_file() for n in json.loads(manifest.read_text())):
        return folder
    listing = {e["name"]: e["sha"] for e in json.loads(_get(LISTING))}
    names = _chunks(listing)
    licences = [n for n in listing if re.fullmatch(r"LICENSE-[\w.-]+\.txt", n)]
    if not licences:
        raise RuntimeError(f"no LICENSE-*.txt listed at {LISTING}")
    files = {}
    for name in names + sorted(licences):
        data = _get(RAW + name)
        if hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() != listing[name]:
            raise RuntimeError(f"ForeverDB changed during download: {name}. Retry the refresh.")
        files[name] = data
    for name, data in files.items():
        _save(folder / name, data)
    _save(manifest, json.dumps({n: listing[n] for n in files}).encode())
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
    """Load just the numbered data files in an isolated Lua 5.1 environment."""
    folder = Path(dir)
    lua = lupa51.LuaRuntime(unpack_returned_tuples=True)
    loadstring = lua.eval("loadstring")
    env, setenv = lua.table(), lua.eval("setfenv")
    manifest = folder / "snapshot.json"
    hashes = json.loads(manifest.read_text()) if manifest.exists() else {}
    for name in _chunks(hashes or [p.name for p in folder.iterdir()]):
        data = (folder / name).read_bytes()
        if hashes and hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() != hashes[name]:
            raise RuntimeError(f"Corrupt ForeverDB cache: {name}")
        chunk = loadstring(data.decode("utf-8-sig"), "@" + name)
        if isinstance(chunk, tuple):
            raise RuntimeError(f"cannot compile {folder / name}: {chunk[1]}")
        setenv(chunk, env)
        chunk("ForeverDB", lua.table())
    root = env.ForeverDB
    db = {name: _py(root[name], levels, name in ROW_TABLES) if root[name] is not None else {}
          for name, levels in TABLES.items()}
    spf = root.spf
    db["spf"] = {name: _py(spf[name], levels) if spf is not None and spf[name] is not None else {}
                 for name, levels in SPF_TABLES.items()}
    return db
