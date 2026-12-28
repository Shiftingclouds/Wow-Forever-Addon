"""Fresh drops and farm spots from ForeverDB, by itself: every week, or every day.

  python -m fc_tools.refresh                  now
  python -m fc_tools.refresh --on weekly      from now on, every week (or: daily)
  python -m fc_tools.refresh --off            stop that
  python -m fc_tools.refresh --due weekly     what Windows starts every day: only when it is time

It downloads and builds in a copy of the project's last saved state (build/refresh), so work in
progress is never mixed in and a run that fails touches nothing. The new data has to pass `check`.
Then it takes the place of the old in the game and in the project, where it waits to be committed.
It never uploads anything. A run that fails is tried again the next day."""
import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import lupa.lua51 as lupa51

from fc_tools import deploy, measure

ROOT = Path(__file__).resolve().parents[2]
PACK = "ForeverCompendium_Data"
WORK = ROOT / "build" / "refresh"
STATE = Path(os.environ.get("LOCALAPPDATA", ROOT / "build")) / "ForeverCompendium"
TASK = "Forever Compendium Farm Data"
# a little less than a week or a day: the task starts at about the same time each day, not at the same second
EVERY = {"weekly": dt.timedelta(days=6, hours=12), "daily": dt.timedelta(hours=12)}
LATE = dt.timedelta(days=14)        # older than this, trouble is worth a message on the screen
KEEP = .9                           # a table that lost more than a tenth of its rows is a broken download
QUIET = {"creationflags": subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS} \
    if sys.platform == "win32" else {}


class Trouble(Exception):
    """Nothing was changed, and why."""


# What a run leaves behind -------------------------------------------------------------------------

def read_state() -> dict:
    try:
        return json.loads((STATE / "farm-data.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def write_state(**changes) -> None:
    STATE.mkdir(parents=True, exist_ok=True)
    (STATE / "farm-data.json").write_text(json.dumps({**read_state(), **changes}, indent=1), encoding="utf-8")


def say(text: str) -> None:
    print(text)
    STATE.mkdir(parents=True, exist_ok=True)
    log = STATE / "farm-data.log"
    old = log.read_text(encoding="utf-8").splitlines()[-200:] if log.exists() else []
    log.write_text("\n".join([*old, f"{dt.datetime.now():%Y-%m-%d %H:%M}  {text}"]) + "\n", encoding="utf-8")


def last_good() -> dt.datetime | None:
    try:
        return dt.datetime.fromisoformat(read_state()["last"])
    except (KeyError, ValueError, TypeError):
        return None


def due(every: str, now: dt.datetime, last: dt.datetime | None) -> bool:
    # a last time in the future is a clock that was wrong
    return last is None or last > now or now - last >= EVERY[every]


# The check ----------------------------------------------------------------------------------------

def load(pack: Path):
    lua = lupa51.LuaRuntime(unpack_returned_tuples=True)
    run = measure._runner(lua)
    for name in measure.toc_files(pack / f"{PACK}.toc"):
        run(pack / name, (PACK, lua.table()))
    return lua.globals().FCData


def is_table(value) -> bool:
    return lupa51.lua_type(value) == "table"


def size(table) -> int:
    return sum(1 for _ in table.keys())


def bad_site(data, site) -> str | None:
    """What is wrong with a farm site, or None."""
    points = list(site.points.values()) if is_table(site.points) else []
    if not points or len(points) % 2 or not all(isinstance(p, (int, float)) and 0 <= p <= 1 for p in points):
        return "its places"
    if data.maps[site.map] is None:
        return "its zone"
    if (data.npcs[site.npc] is None) if site.npc else not site.node:
        return "who gives it"
    if site.pct is not None and not 0 <= site.pct <= 100:
        return "its chance"
    return None


def check(old: Path, new: Path) -> list[str]:
    """Why the new pack cannot take the place of the old one; empty when it can."""
    try:
        was, now = load(old), load(new)
    except Exception as err:        # whatever Lua makes of a broken file
        return [f"it does not load: {err}"]
    wrong = []
    for name, table in was.items():
        if not is_table(table):
            continue
        have = size(now[name]) if is_table(now[name]) else 0
        if have < KEEP * size(table):
            wrong.append(f"{name} went from {size(table)} to {have}")
    if wrong:
        return wrong
    sites = [(item, site) for item, rows in now.farms.items() for site in rows.values()]
    before = sum(size(rows) for rows in was.farms.values())
    if len(sites) < KEEP * before:
        wrong.append(f"farm sites went from {before} to {len(sites)}")
    for item, site in sites:
        why = bad_site(now, site)
        if why:
            wrong.append(f"a farm site of item {item} is wrong: {why}")
            break
    return wrong


# One run ------------------------------------------------------------------------------------------

def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, **QUIET)


def fingerprint(folder: Path) -> str:
    sha = hashlib.sha256()
    for path in sorted(p for p in folder.rglob("*") if p.is_file()):
        # git may change the line ends when it writes a file out again
        sha.update(path.relative_to(folder).as_posix().encode() + path.read_bytes().replace(b"\r\n", b"\n"))
    return sha.hexdigest()


def project_is_ours() -> bool:
    """Is the project's data as it was committed, or as the last run left it? If not, somebody is working on it."""
    status = git("status", "--porcelain", "--", PACK, "content/sources.json")
    if status.returncode:
        raise Trouble("git could not say whether the project's data was changed.")
    return not status.stdout.strip() or fingerprint(ROOT / PACK) == read_state().get("written")


def build() -> Path:
    """The project's last commit, unpacked beside it, with fresh farm data built into it."""
    copy = WORK / "project"
    if copy.exists():
        shutil.rmtree(copy)
    copy.mkdir(parents=True)
    packed = WORK / "project.zip"
    made = git("archive", "--format=zip", f"--output={packed}", "HEAD")
    if made.returncode:
        raise Trouble("git could not copy the project: " + made.stderr.decode(errors="replace").strip())
    shutil.unpack_archive(packed, copy)
    packed.unlink()
    shutil.copytree(ROOT / ".cache", copy / ".cache")
    done = subprocess.run([sys.executable, "-m", "fc_tools.build", "--refresh-foreverdb"], cwd=copy,
                          env={**os.environ, "PYTHONPATH": str(copy / "tools"), "PYTHONIOENCODING": "utf-8"},
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800, **QUIET)
    if done.returncode:
        last = [line for line in (done.stderr or done.stdout).splitlines() if line.strip()][-1:]
        raise Trouble("The new data could not be built: " + (last[0] if last else "no reason given"))
    return copy


def farm_date(pack: Path) -> str:
    return str(load(pack).meta.farmDate)


def names(folder: Path) -> set:
    return {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()}


def tell(title: str, text: str) -> None:
    """A message on top of the game, when it runs: the updater's. Not worth failing for."""
    if sys.platform != "win32":
        return
    try:
        subprocess.Popen(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
                          str(ROOT / "updater" / "updater.ps1"), "-Mode", "Message", "-Title", title, "-Text", text],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **QUIET)
    except OSError:
        pass


def refresh() -> str:
    """Do it all; says what happened. Raises Trouble with nothing changed."""
    if not project_is_ours():
        raise Trouble("The project's data has changes of its own that are not committed.")
    copy = build()
    new = copy / PACK
    wrong = check(ROOT / PACK, new)
    if wrong:
        raise Trouble("The new data did not pass the check: " + "; ".join(wrong[:5]))
    game = Path(os.environ.get("FC_ADDONS_DIR", deploy.DEFAULT_DIR))
    restart = False
    if (game / PACK).is_dir():
        restart = bool(names(new) - names(game / PACK))     # /reload does not find new files
        try:
            deploy.install(game, [(PACK, new)])
        except OSError as err:
            raise Trouble(f"The game's folder could not be changed: {err}") from err
    deploy.install(ROOT, [(PACK, new)])
    shutil.copy2(copy / "content" / "sources.json", ROOT / "content" / "sources.json")
    shutil.copytree(copy / ".cache" / "foreverdb", ROOT / ".cache" / "foreverdb", dirs_exist_ok=True)
    if (copy / ".cache" / "foreverdb_full.json").exists():
        shutil.copy2(copy / ".cache" / "foreverdb_full.json", ROOT / ".cache" / "foreverdb_full.json")
    shutil.copy2(copy / "build" / "report.md", ROOT / "build" / "report.md")
    write_state(written=fingerprint(ROOT / PACK))
    shutil.rmtree(copy, ignore_errors=True)
    date = farm_date(ROOT / PACK)
    tell("Forever Compendium: fresh farm data is in",
         ("Close the game and start it again" if restart else "Type /reload in the chat") + f" to use the farm spots of {date}.")
    return f"Farm data of {date} is in."


def run() -> int:
    try:
        done = refresh()
    except (Trouble, OSError, subprocess.SubprocessError) as err:
        say(f"Not refreshed, the old data stays: {err}")
        last = last_good()
        if last and dt.datetime.now() - last > LATE:
            tell("Forever Compendium: the farm data is getting old",
                 f"It could not be refreshed since {last:%d %B}. The reason is in farm-data.log; ask Claude to look at it.")
        return 1
    write_state(last=dt.datetime.now().isoformat(timespec="seconds"))
    say(done)
    return 0


# The switch ---------------------------------------------------------------------------------------

ON = r"""
$ErrorActionPreference = 'Stop'
$line = '--headless "{0}" -m fc_tools.refresh --due {1}' -f $env:FC_PYTHON, $env:FC_EVERY
$action = New-ScheduledTaskAction -Execute (Join-Path $env:SystemRoot 'System32\conhost.exe') -Argument $line -WorkingDirectory $env:FC_ROOT
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 1)
Register-ScheduledTask -TaskName $env:FC_TASK -Action $action -Trigger (New-ScheduledTaskTrigger -Daily -At '06:00') `
    -Settings $settings -Force -Description "Fetches fresh farm spots and drops for Forever Compendium ($env:FC_EVERY)." | Out-Null
"""
OFF = r"""
$ErrorActionPreference = 'Stop'
if (Get-ScheduledTask -TaskName $env:FC_TASK -ErrorAction SilentlyContinue) {
    Unregister-ScheduledTask -TaskName $env:FC_TASK -Confirm:$false
}
"""


def switch(every: str | None) -> int:
    env = {**os.environ, "FC_TASK": TASK, "FC_ROOT": str(ROOT), "FC_PYTHON": sys.executable, "FC_EVERY": every or ""}
    done = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ON if every else OFF],
                          env=env, capture_output=True, text=True, errors="replace", **QUIET)
    if done.returncode:
        print("Windows refused: " + done.stderr.strip(), file=sys.stderr)
        return 1
    say(f"The farm data is refreshed {every} from now on." if every else "The farm data is no longer refreshed by itself.")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m fc_tools.refresh")
    what = ap.add_mutually_exclusive_group()
    what.add_argument("--on", choices=sorted(EVERY), help="refresh by itself from now on")
    what.add_argument("--off", action="store_true", help="stop refreshing by itself")
    what.add_argument("--due", choices=sorted(EVERY), help="refresh only when it is time")
    args = ap.parse_args(argv)
    if args.on or args.off:
        return switch(args.on)
    if args.due and not due(args.due, dt.datetime.now(), last_good()):
        return 0
    return run()


if __name__ == "__main__":
    sys.exit(main())
