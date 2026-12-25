"""Download and read the game's data tables from wago.tools."""
import csv
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

TABLES = ["SkillLineAbility", "SkillLine", "SpellReagents", "SpellName",
          "SpellEffect", "ItemSparse", "ItemEffect", "ItemXItemEffect",
          "SpellCooldowns", "SpellCastingRequirements", "SpellFocusObject", "UiMapAssignment"]


def _get(url: str) -> bytes:
    """Fetch a URL with the standard library's default client identification."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url), timeout=120) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"wago.tools refused {url}: HTTP {e.code} {e.reason}") from e


def latest_build(product: str = "wowf") -> str:
    builds = json.loads(_get("https://wago.tools/api/builds"))
    return builds[product][0]["version"]


def fetch_table(name: str, build: str, cache_dir) -> Path:
    path = Path(cache_dir) / build / f"{name}.csv"
    if not path.exists():
        data = _get(f"https://wago.tools/db2/{name}/csv?version={build}")
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_name(path.name + ".part")
        part.write_bytes(data)
        os.replace(part, path)
    return path


def read_table(path) -> list[dict[str, str]]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))
