"""What the builder takes from the full edition of ForeverDB: what a quest asks for, and where towns end."""
import hashlib
import json
import os
import time

import pytest

from fc_tools import foreverdb

LUA = b"""ForeverDBFull = ForeverDBFull or {}
local D = ForeverDBFull
D.qtext = { [1] = { o = "Kill 8 Wolves." }, [2] = { ot = { "Bring 2 Hides", "and a Claw." } }, [3] = {} }
D.abord = { [12] = { c = 0, n = 4, w = { {1, 2, 3, 4, 5, 6} } }, [13] = { c = 1 } }
"""
WANT = {"objectives": {"1": "Kill 8 Wolves.", "2": "Bring 2 Hides and a Claw."}, "towns": [[12, 0, 4, [[1, 2, 3, 4, 5, 6]]]]}


@pytest.fixture
def online(monkeypatch):
    sha = hashlib.sha1(f"blob {len(LUA)}\0".encode() + LUA).hexdigest()
    asked = []

    def get(url):
        asked.append(url)
        return json.dumps([{"name": "ForeverDB_Full_1.lua", "sha": sha, "download_url": "file"},
                           {"name": "readme.txt", "sha": "", "download_url": "no"}]).encode() if url == foreverdb.FULL else LUA
    monkeypatch.setattr(foreverdb, "_get", get)
    return asked


def test_it_is_read_and_kept(tmp_path, online):
    path = tmp_path / "full.json"
    foreverdb.fetch_extra(path)
    assert json.loads(path.read_text(encoding="utf-8")) == WANT
    online.clear()
    assert foreverdb.fetch_extra(path, refresh=True) == WANT and online == [], "not again within a month"
    old = time.time() - foreverdb.EXTRA_AGE - 60
    os.utime(path, (old, old))
    foreverdb.fetch_extra(path, refresh=True)
    assert online


def test_without_a_connection_the_older_one_stays(tmp_path, monkeypatch):
    path = tmp_path / "full.json"
    path.write_text(json.dumps(WANT), encoding="utf-8")
    os.utime(path, (1, 1))

    def fail(url):
        raise OSError("no connection")
    monkeypatch.setattr(foreverdb, "_get", fail)
    assert foreverdb.fetch_extra(path, refresh=True) == WANT
    with pytest.raises(OSError):
        foreverdb.fetch_extra(tmp_path / "none.json")
