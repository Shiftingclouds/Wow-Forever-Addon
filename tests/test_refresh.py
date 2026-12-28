"""Fresh farm data by itself (owner, 2026-12-28: "optionally daily but weekly for sure"). The download and
the build are played here; everything around them is real."""
import datetime as dt
import shutil
import subprocess

import pytest

from fc_tools import refresh

NOW = dt.datetime(2026, 12, 28, 6, 0)
PACK = refresh.PACK


def pack(folder, date="2026-12-22", items=20, pct="50", place=".5", zone="1", npc="7", extra=""):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{PACK}.toc").write_text("## Version: 1\nData.lua\n")
    (folder / "Data.lua").write_text(f"""FCData = {{ meta = {{farmDate="{date}"}}, maps = {{ {{name="Zone"}} }},
        npcs = {{ [7] = {{name="Wolf"}} }}, items = {{}}, farms = {{}} }}
        for i = 1, {items} do
            FCData.items[i] = {{name="Thing"}}
            FCData.farms[i] = {{ {{kind="drop", npc={npc}, map={zone}, points={{.5, {place}}}, pct={pct}}} }}
        end {extra}""")
    return folder


# When ---------------------------------------------------------------------------------------------

@pytest.mark.parametrize("every, ago, is_due", [
    ("weekly", dt.timedelta(days=5, hours=23), False), ("weekly", dt.timedelta(days=6, hours=23, minutes=58), True),
    ("daily", dt.timedelta(hours=3), False), ("daily", dt.timedelta(hours=23, minutes=58), True),
    ("weekly", dt.timedelta(days=-2), True)])
def test_when_it_is_time(every, ago, is_due):
    assert refresh.due(every, NOW, NOW - ago) is is_due
    assert refresh.due(every, NOW, None)


# The check ----------------------------------------------------------------------------------------

def test_good_data_passes(tmp_path):
    old = pack(tmp_path / "old")
    assert refresh.check(old, pack(tmp_path / "new", items=19)) == []
    assert refresh.check(old, pack(tmp_path / "more", items=40)) == []


@pytest.mark.parametrize("broken", [
    {"items": 10}, {"extra": "FCData.npcs = nil"}, {"extra": "FCData.farms = 5"}, {"extra": "syntax error here"},
    {"pct": "140"}, {"place": "1.5"}, {"zone": "99"}, {"npc": "8"}, {"npc": "nil"}, {"extra": "FCData.farms[1][1].points = {.5}"}])
def test_broken_data_does_not(tmp_path, broken):
    assert refresh.check(pack(tmp_path / "old"), pack(tmp_path / "new", **broken))


def test_the_data_of_today_passes():
    assert refresh.check(refresh.ROOT / PACK, refresh.ROOT / PACK) == []


# A run --------------------------------------------------------------------------------------------

@pytest.fixture
def home(tmp_path, monkeypatch):
    root, game = tmp_path / "project", tmp_path / "AddOns"
    pack(root / PACK)
    pack(game / PACK)
    (root / "content").mkdir()
    (root / "content" / "sources.json").write_text("old")
    (root / ".gitignore").write_text("build/\n.cache/\n")
    (root / ".cache" / "foreverdb").mkdir(parents=True)
    (root / "build").mkdir()
    for args in (["init", "-q"], ["add", "-A"],
                 ["-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "x"]):
        subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
    monkeypatch.setattr(refresh, "ROOT", root)
    monkeypatch.setattr(refresh, "WORK", root / "build" / "refresh")
    monkeypatch.setattr(refresh, "STATE", tmp_path / "state")
    monkeypatch.setenv("FC_ADDONS_DIR", str(game))
    told = []
    monkeypatch.setattr(refresh, "tell", lambda title, text: told.append(text))

    class Home:
        pass
    h = Home()
    h.root, h.game, h.told, h.fresh = root, game, told, {"date": "2026-12-28", "items": 25}
    h.builds = 0

    def build():
        h.builds += 1
        copy = root / "build" / "refresh" / "project"
        shutil.rmtree(copy, ignore_errors=True)
        pack(copy / PACK, **h.fresh)
        for name in ("content/sources.json", "build/report.md", ".cache/foreverdb/ForeverDB.lua"):
            (copy / name).parent.mkdir(parents=True, exist_ok=True)
            (copy / name).write_text(h.fresh["date"])
        return copy
    monkeypatch.setattr(refresh, "build", build)
    h.dates = lambda: [refresh.farm_date(p / PACK) for p in (root, game)]
    return h


def test_fresh_data_goes_into_the_game_and_the_project(home):
    assert refresh.main([]) == 0
    assert home.dates() == ["2026-12-28"] * 2
    assert (home.root / "content" / "sources.json").read_text() == "2026-12-28"
    assert (home.root / ".cache" / "foreverdb" / "ForeverDB.lua").exists()
    assert "/reload" in home.told[0] and "2026-12-28" in home.told[0]
    assert not (home.root / "build" / "refresh" / "project").exists()


def test_it_waits_until_it_is_time_and_then_goes_on_without_a_commit(home, monkeypatch):
    assert refresh.main(["--due", "weekly"]) == 0 and home.builds == 1
    assert refresh.main(["--due", "weekly"]) == 0 and home.builds == 1, "not again this week"
    refresh.write_state(last=(dt.datetime.now() - dt.timedelta(days=7)).isoformat())
    home.fresh = {"date": "2027-01-04", "items": 26}
    assert refresh.main(["--due", "weekly"]) == 0
    assert home.dates() == ["2027-01-04"] * 2, "what the last run left is not somebody's work"


def test_data_that_fails_the_check_changes_nothing_and_is_tried_again(home):
    home.fresh = {"date": "2026-12-28", "items": 3}
    assert refresh.main(["--due", "weekly"]) == 1
    assert home.dates() == ["2026-12-22"] * 2 and home.told == []
    assert "went from 20 to 3" in (refresh.STATE / "farm-data.log").read_text()
    home.fresh = {"date": "2026-12-29", "items": 25}
    assert refresh.main(["--due", "weekly"]) == 0 and home.dates() == ["2026-12-29"] * 2


def test_work_on_the_data_is_never_overwritten(home):
    (home.root / PACK / "Data.lua").write_text("-- mine")
    assert refresh.main([]) == 1 and home.builds == 0
    assert (home.root / PACK / "Data.lua").read_text() == "-- mine"


def test_a_game_that_holds_its_files_leaves_the_project_alone_too(home, monkeypatch):
    def install(target, folders):
        raise PermissionError("in use")
    monkeypatch.setattr(refresh.deploy, "install", install)
    assert refresh.main([]) == 1 and home.dates() == ["2026-12-22"] * 2


def test_new_files_need_a_restart(home):
    home.fresh["extra"] = ""
    build = refresh.build

    def with_a_new_file():
        copy = build()
        (copy / PACK / "More.lua").write_text("")
        return copy
    refresh.build = with_a_new_file
    try:
        assert refresh.main([]) == 0 and "start it again" in home.told[0]
    finally:
        refresh.build = build


def test_after_two_weeks_of_trouble_there_is_a_message(home):
    home.fresh = {"date": "x", "items": 1}
    refresh.write_state(last=(dt.datetime.now() - dt.timedelta(days=8)).isoformat())
    assert refresh.main([]) == 1 and home.told == []
    refresh.write_state(last=(dt.datetime.now() - dt.timedelta(days=15)).isoformat())
    assert refresh.main([]) == 1 and "farm-data.log" in home.told[0]
