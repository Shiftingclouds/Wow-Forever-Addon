"""Read the What's Training recipe files vendored under vendor/whats-training."""
from pathlib import Path

import lupa.lua51 as lupa51

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DIR = "vendor/whats-training/Camelot"


def load(dir: str | Path = DEFAULT_DIR) -> dict[int, dict]:
    """Spell ID -> {"skill": int, "how": [str], "cost": int | None}."""
    folder = Path(dir)
    if not folder.is_absolute():
        folder = ROOT / folder
    out: dict[int, dict] = {}
    for path in sorted(folder.glob("*.lua")):
        lua = lupa51.LuaRuntime(unpack_returned_tuples=True)
        ns = lua.eval("function() return {Recipes = {}, "
                      "L = setmetatable({}, {__index = function(_, k) return k end})} end")()
        chunk = lua.eval("loadstring")(path.read_text(encoding="utf-8"), "@" + path.name)
        if isinstance(chunk, tuple):
            raise RuntimeError(f"cannot compile {path}: {chunk[1]}")
        chunk("WhatsTraining", ns)
        for _line, rows in ns.Recipes.items():
            for row in rows.values():
                if row["spell"] is None or row["skill"] is None:
                    continue
                source = row["source"]
                out[int(row["spell"])] = {
                    "skill": int(row["skill"]),
                    "how": [str(v) for v in source.values()] if source is not None else [],
                    "cost": int(row["cost"]) if row["cost"] is not None else None,
                }
    return out
