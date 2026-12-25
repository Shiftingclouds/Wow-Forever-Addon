"""Installing into the game's folder: a run that fails leaves the installed version working."""
import shutil

import pytest

from fc_tools import deploy


@pytest.fixture
def game(tmp_path, monkeypatch):
    root, target = tmp_path / "project", tmp_path / "AddOns"
    for name in deploy.FOLDERS:
        (root / name).mkdir(parents=True)
        (root / name / "a.lua").write_text("new")
        (target / name).mkdir(parents=True)
        (target / name / "a.lua").write_text("old")
        (target / name / "gone.lua").write_text("old")
    (target / "Other").mkdir()
    monkeypatch.setattr(deploy, "ROOT", root)
    monkeypatch.setenv("FC_ADDONS_DIR", str(target))
    return target


def installed(target):
    return {str(p.relative_to(target)).replace("\\", "/"): p.read_text() for p in target.rglob("*") if p.is_file()}


OLD = {f"{n}/{f}": "old" for n in deploy.FOLDERS for f in ("a.lua", "gone.lua")}


def test_the_new_version_takes_the_place_of_the_old(game):
    assert deploy.main() == 0
    assert installed(game) == {f"{n}/a.lua": "new" for n in deploy.FOLDERS}
    assert sorted(p.name for p in game.iterdir()) == sorted([*deploy.FOLDERS, "Other"])


def test_a_first_install(game):
    for name in deploy.FOLDERS:
        shutil.rmtree(game / name)
    assert deploy.main() == 0 and len(installed(game)) == 2


@pytest.mark.parametrize("nth", [1, 2])
def test_a_copy_that_fails_changes_nothing(game, monkeypatch, capsys, nth):
    real, calls = shutil.copytree, []

    def copytree(src, dest, *more, **options):
        calls.append(dest)
        if len(calls) == nth:
            raise OSError("disk full")
        return real(src, dest, *more, **options)
    monkeypatch.setattr(deploy.shutil, "copytree", copytree)
    assert deploy.main() == 1 and "left as it was" in capsys.readouterr().err
    assert installed(game) == OLD
    assert sorted(p.name for p in game.iterdir()) == sorted([*deploy.FOLDERS, "Other"])


@pytest.mark.parametrize("nth", [1, 2, 3, 4])
def test_a_folder_that_is_in_use_changes_nothing(game, monkeypatch, nth):
    path = type(game)
    real, calls = path.rename, []

    def rename(self, dest):
        calls.append(dest)
        if len(calls) == nth:
            raise PermissionError("in use")
        return real(self, dest)
    monkeypatch.setattr(path, "rename", rename)
    assert deploy.main() == 1
    assert installed(game) == OLD


def test_what_an_interrupted_run_left_is_cleared(game):
    (game / (deploy.FOLDERS[0] + deploy.NEW)).mkdir()
    (game / (deploy.FOLDERS[0] + deploy.NEW) / "half.lua").write_text("half")
    assert deploy.main() == 0
    assert "half" not in installed(game).values()
