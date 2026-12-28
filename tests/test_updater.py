"""The updater, run for real by Windows PowerShell against a pretend GitHub and a pretend game folder."""
import io
import shutil
import subprocess
import sys
import threading
import time
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="the updater is for Windows")
SCRIPT = Path(__file__).resolve().parents[1] / "updater" / "updater.ps1"
MAIN, DATA = "ForeverCompendium", "ForeverCompendium_Data"


def addon(version, mark):
    return {f"{MAIN}/{MAIN}.toc": f"## Title: x\r\n## Version: {version}\r\n\r\nCore\\a.lua\r\n",
            f"{MAIN}/Core/a.lua": mark,
            f"{DATA}/{DATA}.toc": "## Version: 1.60.1.1\n\nb.lua\n", f"{DATA}/b.lua": mark}


class World:
    def __init__(self, tmp):
        self.game = tmp / "World of Warcraft" / "_forever_"
        self.addons = self.game / "Interface" / "AddOns"
        self.addons.mkdir(parents=True)
        self.state = tmp / "state"
        self.asked, self.pages = [], {}
        world = self

        class Page(BaseHTTPRequestHandler):
            def do_GET(self):
                world.asked.append(self.path)
                body = world.pages.get(self.path)
                self.send_response(404 if body is None else 200)
                self.send_header("Content-Length", str(len(body or b"")))
                self.end_headers()
                self.wfile.write(body or b"")

            def log_message(self, *_):
                pass
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Page)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def install(self, files):
        for name, text in files.items():
            path = self.addons / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, newline="")

    def publish(self, files, toc=None):
        box = io.BytesIO()
        with zipfile.ZipFile(box, "w") as z:
            for name, text in {"README.md": "hello", "tools/evil.exe": "no", **files}.items():
                z.writestr("Wow-Forever-Addon-main/" + name, text)
        self.pages = {"/toc": (toc or files[f"{MAIN}/{MAIN}.toc"]).encode(), "/zip": box.getvalue()}

    def command(self, mode, *more):
        at = f"http://127.0.0.1:{self.server.server_port}"
        return ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(SCRIPT),
                "-Mode", mode, "-AddOns", str(self.addons), "-TocUrl", at + "/toc", "-ZipUrl", at + "/zip",
                "-StateDir", str(self.state), "-PollSeconds", "1", "-NoMessage", *more]

    def run(self, mode="Now", *more):
        done = subprocess.run(self.command(mode, *more), capture_output=True, text=True, timeout=60,
                              stdin=subprocess.DEVNULL)
        assert not list(self.state.glob("download-*")), "nothing is left of the download"
        return done

    def log(self):
        path = self.state / "update.log"
        return path.read_text(encoding="utf-8-sig", errors="replace") if path.exists() else ""

    def files(self):
        return {p.relative_to(self.addons).as_posix(): p.read_bytes().decode()
                for p in self.addons.rglob("*") if p.is_file()}

    def start_game(self, seconds):
        """A harmless Windows program under the game's name, in the game's folder."""
        exe = self.game / "Wow.exe"
        shutil.copy(r"C:\Windows\System32\PING.EXE", exe)
        return subprocess.Popen([str(exe), "-n", str(seconds + 1), "127.0.0.1"], stdout=subprocess.DEVNULL)


OLD, NEW = addon("0.1.0", "old"), addon("0.2.0", "new")


@pytest.fixture
def world(tmp_path):
    w = World(tmp_path)
    yield w
    w.server.shutdown()


def test_a_newer_version_takes_the_place_of_the_old(world):
    world.install({**OLD, f"{MAIN}/gone.lua": "old", "Other/o.lua": "theirs"})
    world.publish(NEW)
    done = world.run()
    assert done.returncode == 0, done.stdout + done.stderr
    assert world.files() == {**NEW, "Other/o.lua": "theirs"}
    assert sorted(p.name for p in world.addons.iterdir()) == [MAIN, DATA, "Other"]
    assert "Updated from version 0.1.0 to 0.2.0" in done.stdout and "Updated" in world.log()
    assert "/reload" not in done.stdout, "the game is not running"


@pytest.mark.parametrize("installed", ["0.2.0", "0.10.0", "1.0"])
def test_the_same_or_a_higher_version_is_left_alone(world, installed):
    """0.10 is higher than 0.2; and a copy newer than GitHub's is never replaced by an older one."""
    world.install(addon(installed, "mine"))
    world.publish(NEW)
    assert world.run().returncode == 0
    assert world.files() == addon(installed, "mine") and world.asked == ["/toc"]


def test_by_hand_it_installs_an_addon_that_is_not_there(world):
    world.publish(NEW)
    assert world.run().returncode == 0 and world.files() == NEW


def without(name):
    return {k: v for k, v in NEW.items() if k != name}


@pytest.mark.parametrize("files", [
    without(f"{MAIN}/Core/a.lua"), without(f"{DATA}/{DATA}.toc"),
    {**NEW, f"{MAIN}/run.exe": "x"}, {**NEW, f"{MAIN}/run.ps1": "x"}, {**NEW, f"{MAIN}/../../../out.lua": "x"}])
def test_a_download_that_is_not_right_changes_nothing(world, files):
    world.install(OLD)
    world.publish(files)
    done = world.run()
    assert done.returncode == 1 and "left as it was" in done.stdout
    assert world.files() == OLD
    assert not list(world.addons.parent.parent.parent.rglob("out.lua"))


def test_a_broken_download_or_no_internet_changes_nothing(world):
    world.install(OLD)
    world.publish(NEW)
    world.pages["/zip"] = world.pages["/zip"][:300]
    assert world.run().returncode == 1 and world.files() == OLD
    world.pages = {}
    assert world.run().returncode == 1 and world.files() == OLD


def test_a_file_in_use_puts_the_old_version_back(world):
    world.install(OLD)
    world.publish(NEW)
    with open(world.addons / MAIN / "Core" / "a.lua"):      # the last folder to be moved
        assert world.run().returncode == 1
    assert world.files() == OLD
    assert world.run().returncode == 0 and world.files() == NEW


def test_a_run_that_was_cut_off_is_made_good(world):
    world.install({**OLD, f"{DATA}/b.lua": "new"})
    (world.addons / MAIN).rename(world.addons / (MAIN + ".fc-old"))
    world.install({f"{MAIN}.fc-new/half.lua": "half"})
    world.publish(NEW)
    assert world.run().returncode == 0
    assert world.files() == NEW


def test_a_working_copy_is_left_alone(world):
    world.install({**OLD, f"{MAIN}/.git/HEAD": "x"})
    world.publish(NEW)
    done = world.run()
    assert done.returncode == 1 and "working copy" in done.stdout
    assert world.files() == {**OLD, f"{MAIN}/.git/HEAD": "x"}


# While the game runs ------------------------------------------------------------------------

@pytest.fixture
def playing(world):
    """The game runs, with the old version in it, and the updater has been started by Windows."""
    world.install({**OLD, f"{MAIN}/Art/p.tga": "picture"})
    game = world.start_game(60)
    started = []

    def updater(*more):
        started.append(subprocess.Popen(world.command("Auto", *more), stdin=subprocess.DEVNULL))
        return started[-1]

    def close():
        game.kill()
        game.wait()
    world.updater, world.close = updater, close
    yield world
    close()
    for p in started:
        p.kill()
        p.wait()


def until(true, seconds=25):
    end = time.time() + seconds
    while not true():
        assert time.time() < end, "it did not happen"
        time.sleep(.1)


PICTURE = {f"{MAIN}/Art/p.tga": "picture"}


def test_without_the_game_it_does_nothing_at_all(world):
    world.install(OLD)
    world.publish(NEW)
    assert world.run("Auto").returncode == 0
    assert world.files() == OLD and world.asked == [] and not world.state.exists()


def test_changed_code_goes_in_while_the_game_runs(playing):
    playing.publish({**NEW, **PICTURE})
    u = playing.updater()
    until(lambda: "Updated from version 0.1.0 to 0.2.0" in playing.log())
    assert playing.files() == {**NEW, **PICTURE}
    assert u.poll() is None, "it stays for the next version"
    playing.close()
    assert u.wait(20) == 0 and not list(playing.state.glob("download-*"))


def test_a_version_that_comes_out_while_playing_is_found(playing):
    playing.publish({**OLD, **PICTURE})
    playing.updater("-CheckSeconds", "2")
    until(lambda: playing.asked.count("/toc") >= 2)
    playing.publish({**NEW, **PICTURE})
    until(lambda: "to 0.2.0" in playing.log())
    playing.publish({**addon("0.3.0", "newer"), **PICTURE})
    until(lambda: "to 0.3.0" in playing.log())
    assert playing.files() == {**addon("0.3.0", "newer"), **PICTURE}


LIST = {f"{MAIN}/{MAIN}.toc": "## Version: 0.2.0\nCore\\a.lua\nCore\\a.lua\n"}


@pytest.mark.parametrize("more", [{f"{MAIN}/Art/p.tga": "another"}, {**PICTURE, f"{MAIN}/Core/c.lua": "added"},
                                  {**PICTURE, **LIST}], ids=["picture", "new file", "file list"])
def test_what_reload_would_not_find_waits_until_the_game_is_closed(playing, more):
    playing.publish({**NEW, **more})
    u = playing.updater("-CheckSeconds", "2")
    until(lambda: playing.asked.count("/toc") >= 3)
    assert playing.files() == {**OLD, **PICTURE}
    assert playing.asked.count("/zip") == 1 and playing.log().count("is ready") == 1, "said once, not every hour"
    playing.close()
    assert u.wait(20) == 0
    assert playing.files() == {**NEW, **more} and not list(playing.state.glob("download-*"))


def test_trouble_is_written_down_once_and_tried_again(playing):
    playing.updater("-CheckSeconds", "1")
    until(lambda: playing.asked.count("/toc") >= 3)
    assert playing.log().count("Not updated") == 1
    playing.publish({**NEW, **PICTURE})
    until(lambda: "to 0.2.0" in playing.log())


def test_an_addon_that_was_removed_is_not_brought_back(playing):
    shutil.rmtree(playing.addons / MAIN)
    playing.publish(NEW)
    assert playing.updater().wait(20) == 0 and playing.asked == []


@pytest.mark.parametrize("more, says", [(PICTURE, "Type /reload"), ({f"{MAIN}/Art/p.tga": "x"}, "Close the game")])
def test_by_hand_while_the_game_runs_it_says_what_to_do(playing, more, says):
    playing.publish({**NEW, **more})
    done = playing.run()
    assert done.returncode == 0 and says in done.stdout
    assert (playing.files() == {**NEW, **more}) == (says == "Type /reload")
