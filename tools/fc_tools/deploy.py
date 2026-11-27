"""Copy the addon folders into the game's AddOns folder."""
import os
import shutil
import sys
from pathlib import Path

DEFAULT_DIR = r"C:\Program Files (x86)\World of Warcraft\_forever_\Interface\AddOns"
FOLDERS = ("ForeverCompendium", "ForeverCompendium_Data")
ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    target = Path(os.environ.get("FC_ADDONS_DIR", DEFAULT_DIR))
    if not target.is_dir():
        print(f"Cannot deploy: {target} does not exist.", file=sys.stderr)
        return 1
    for name in FOLDERS:
        src = ROOT / name
        if not src.is_dir():
            continue
        try:
            dest = target / name
            if dest.exists():
                shutil.rmtree(dest)
            shutil.copytree(src, dest)
        except OSError as err:
            print(f"Cannot deploy: {target} is not writable ({err}).", file=sys.stderr)
            return 1
        print(f"Copied {name} -> {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
