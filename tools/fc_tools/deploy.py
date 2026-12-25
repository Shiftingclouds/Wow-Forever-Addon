"""Copy the addon folders into the game's AddOns folder.

The new folders are copied beside the installed ones first and then take their places, so a run that
fails (a full disk, a file the game holds open) leaves the installed version as it was."""
import os
import shutil
import sys
from pathlib import Path

DEFAULT_DIR = r"C:\Program Files (x86)\World of Warcraft\_forever_\Interface\AddOns"
FOLDERS = ("ForeverCompendium", "ForeverCompendium_Data")
ROOT = Path(__file__).resolve().parents[2]
NEW, OLD = ".fc-new", ".fc-old"     # endings of the folders beside the installed ones, only while this runs


def install(target: Path, folders) -> None:
    """Put a fresh copy of every (name, source folder) into `target`; all of them or none."""
    done = []
    try:
        for name, src in folders:
            new = target / (name + NEW)
            if new.exists():
                shutil.rmtree(new)              # left by a run that was interrupted
            shutil.copytree(src, new)
        for name, _ in folders:
            dest, old = target / name, target / (name + OLD)
            if dest.exists():
                if old.exists():
                    shutil.rmtree(old)
                dest.rename(old)
            done.append(name)
            (target / (name + NEW)).rename(dest)
    except OSError:
        for name in reversed(done):             # the installed version goes back
            dest, old = target / name, target / (name + OLD)
            if old.exists():
                if dest.exists():
                    shutil.rmtree(dest, ignore_errors=True)
                old.rename(dest)
        for name, _ in folders:
            shutil.rmtree(target / (name + NEW), ignore_errors=True)
        raise
    for name, _ in folders:
        shutil.rmtree(target / (name + OLD), ignore_errors=True)


def main() -> int:
    target = Path(os.environ.get("FC_ADDONS_DIR", DEFAULT_DIR))
    if not target.is_dir():
        print(f"Cannot deploy: {target} does not exist.", file=sys.stderr)
        return 1
    folders = [(name, ROOT / name) for name in FOLDERS if (ROOT / name).is_dir()]
    try:
        install(target, folders)
    except OSError as err:
        print(f"Cannot deploy: {target} is not writable, or a file is in use. Close the game and try again. "
              f"The installed version was left as it was. ({err})", file=sys.stderr)
        return 1
    for name, _ in folders:
        print(f"Copied {name} -> {target / name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
