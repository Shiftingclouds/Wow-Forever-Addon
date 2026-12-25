"""The build tool writes only into the project folder it belongs to."""
from pathlib import Path

import pytest

from fc_tools import build


def _copy(tmp_path: Path) -> Path:
    tools = tmp_path / "copy" / "tools" / "fc_tools"
    tools.mkdir(parents=True)
    (tools / "build.py").write_text("", encoding="utf-8")
    return tmp_path / "copy"


def test_a_build_started_in_another_copy_is_refused(tmp_path, monkeypatch):
    copy = _copy(tmp_path)
    monkeypatch.setattr(build, "load_inputs", lambda *a, **k: pytest.fail("the build went ahead"))
    for here in (copy, copy / "tools" / "fc_tools"):
        monkeypatch.chdir(here)
        with pytest.raises(SystemExit) as stop:
            build.main(["--offline"])
        assert "PYTHONPATH" in str(stop.value) and str(copy) in str(stop.value)


def test_a_build_started_at_home_or_outside_any_project_goes_on(tmp_path):
    assert build.other_checkout(build.ROOT) is None
    assert build.other_checkout(build.ROOT / "tests") is None
    assert build.other_checkout(tmp_path) is None
