"""The addon's version number: what tells the updater on a player's PC that there is something new.

  python -m fc_tools.release          is the number higher than GitHub's, if the addon changed?
  python -m fc_tools.release 0.3.0    write a new number where it stands (the .toc and Init.lua)

Run the check before every upload: with the old number, no PC would fetch the new version."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOC = "ForeverCompendium/ForeverCompendium.toc"
PLACES = {TOC: r"(?m)^(## Version: )(\S+)", "ForeverCompendium/Core/Init.lua": r'(?m)^(ns\.VERSION = ")([^"]+)'}
FOLDERS = ("ForeverCompendium", "ForeverCompendium_Data")


def number(text: str) -> tuple:
    return tuple(int(n) for n in text.split("."))


def read(text: str, pattern: str = PLACES[TOC]) -> str:
    return re.search(pattern, text)[2]


def current(root: Path = ROOT) -> str:
    found = {read((root / p).read_text(encoding="utf-8"), pattern) for p, pattern in PLACES.items()}
    if len(found) != 1:
        raise ValueError(f"The version numbers differ: {sorted(found)}")
    return found.pop()


def write(version: str, root: Path = ROOT) -> None:
    if not re.fullmatch(r"\d+(\.\d+){1,3}", version) or number(version) <= number(current(root)):
        raise ValueError(f"{version} is not a number above {current(root)}")
    for place, pattern in PLACES.items():
        path = root / place
        with open(path, encoding="utf-8", newline="") as f:
            text = f.read()
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(re.sub(pattern, lambda m: m[1] + version, text, count=1))


def verdict(mine: str, theirs: str, changed: bool) -> str | None:
    """What is wrong with uploading now, or None."""
    if changed and number(mine) <= number(theirs):
        return f"The addon changed, but its version is {mine} and GitHub has {theirs}. No PC would fetch it."
    return None


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")


def main(args: list[str]) -> int:
    try:
        if args:
            write(args[0])
            print(f"The version is now {current()}.")
            return 0
        git("fetch", "origin", "main").check_returncode()
        changed = git("diff", "--quiet", "FETCH_HEAD", "--", *FOLDERS).returncode != 0
        theirs = git("show", f"FETCH_HEAD:{TOC}")
        theirs.check_returncode()
        wrong = verdict(current(), read(theirs.stdout), changed)
    except (ValueError, subprocess.CalledProcessError) as err:
        print(err, file=sys.stderr)
        return 1
    print(wrong or f"Good to upload: version {current()}.", file=sys.stderr if wrong else sys.stdout)
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
