"""Load the generated data pack in a Lua 5.1 runtime and measure it.

    python -m fc_tools.measure [data folder]

Reports the load time of the data files (in the data addon's .toc order), Lua memory before and
after the load, and the time of `ns.Search.Find("lin", 30)` against the full pack with the addon's
Core files loaded the way tests/conftest.py does.
"""
import sys
import time
from pathlib import Path

import lupa.lua51 as lupa51

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "ForeverCompendium_Data"
LIMIT_LOAD_SECONDS = 5.0
LIMIT_MEMORY_MB = 200.0


def toc_files(toc: Path, prefix: str = "") -> list[str]:
    files = []
    for line in toc.read_text(encoding="utf-8").splitlines():
        line = line.strip().replace("\\", "/")
        if line and not line.startswith("#") and line.startswith(prefix) and line.endswith(".lua"):
            files.append(line)
    return files


def _runner(lua):
    loadstring = lua.eval("loadstring")

    def run(path: Path, args=()):
        chunk = loadstring(path.read_text(encoding="utf-8"), "@" + path.name)
        if isinstance(chunk, tuple):
            raise RuntimeError(f"cannot compile {path}: {chunk[1]}")
        return chunk(*args)
    return run


def measure(data_dir: Path = DATA_DIR) -> dict:
    lua = lupa51.LuaRuntime(unpack_returned_tuples=True)
    run = _runner(lua)
    count = lua.eval('function() collectgarbage() collectgarbage() return collectgarbage("count") end')
    run(ROOT / "tests" / "lua" / "wowstub.lua")
    before = count()
    started = time.perf_counter()
    for name in toc_files(data_dir / "ForeverCompendium_Data.toc"):
        run(data_dir / name, ("ForeverCompendium_Data", lua.table()))
    load_s = time.perf_counter() - started
    after = count()

    ns = lua.table()
    for name in toc_files(ROOT / "ForeverCompendium" / "ForeverCompendium.toc", "Core/"):
        run(ROOT / "ForeverCompendium" / name, ("ForeverCompendium", ns))
    ns.Data = lua.globals().FCData
    started = time.perf_counter()
    found = ns.Search.Find("lin", 30)
    search_s = time.perf_counter() - started
    return {"load_s": load_s, "memory_before_mb": before / 1024, "memory_after_mb": after / 1024,
            "memory_mb": (after - before) / 1024, "search_s": search_s,
            "search_hits": len(found)}


def over_limits(m: dict) -> list[str]:
    out = []
    if m["load_s"] > LIMIT_LOAD_SECONDS:
        out.append(f"load time {m['load_s']:.2f} s is over {LIMIT_LOAD_SECONDS:g} s")
    if m["memory_mb"] > LIMIT_MEMORY_MB:
        out.append(f"memory {m['memory_mb']:.1f} MB is over {LIMIT_MEMORY_MB:g} MB")
    return out


def lines(m: dict) -> list[str]:
    return [f"- load time: {m['load_s']:.2f} s",
            f"- memory: {m['memory_mb']:.1f} MB (collectgarbage count {m['memory_before_mb']:.1f} MB "
            f"before, {m['memory_after_mb']:.1f} MB after)",
            f"- Search.Find(\"lin\", 30): {m['search_s'] * 1000:.1f} ms, {m['search_hits']} hits "
            "(before Task 18's cached index)"]


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    m = measure(Path(argv[0]) if argv else DATA_DIR)
    print("\n".join(lines(m)))
    problems = over_limits(m)
    for p in problems:
        print("OVER LIMIT: " + p, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
