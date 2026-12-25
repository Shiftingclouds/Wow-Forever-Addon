import hashlib
import json

import pytest

from fc_tools import foreverdb

PART1 = """ForeverDB = ForeverDB or {}
local D = ForeverDB
D.meta = {hash = "abc", build = "2026-11-26"}
D.npc = D.npc or {}
;(function() local t = D.npc
t[100]={"Gruff Swiftbite",nil,12,12,4}
t[238321]={"Dream Icon 1",[5]=0}
end)()
D.item = {[3371]={"Empty Vial",1,0}, [20765]={}}
"""
PART2 = """local D = ForeverDB
D.vendx = {[100]={[3371]={p=18,s=5,u=false}}}
D.vp = {[101]={[2320]={10,1}}}
D.drop = {[2589]={201,5000,202,0}}
D.nfac = {[100]="A",[101]="AH"}
"""
PART3 = """local D = ForeverDB
D.spm = {c100={[1454]={500,250}}}
D.spw = {o1731={{0,-9800,0,-9700,100}}}
"""
PART4 = """local D = ForeverDB
D.spf = {Zones={[1431]={map=0,minX=-1,maxX=1,minY=-1,maxY=1,low=18,high=30}},
         ProfessionTrainers={[300]=197},
         ZoneCells={[0]={i0=-5,j0=-6,columns={[1]="1429 3",[2]="1431 2"}}}}
D.zbord = {[10]={c=0,n=9,ui=1431,w={{0,0,5,0,5,5}}}}
D.spwz = {c100={{0,-9800,0,33.5}}}
D.nevent = {[100]={72}}
D.gevent = {[72]="Elemental Invasion: Baron Charr"}
"""


def _write(folder):
    for name, text in zip(foreverdb.FILES, (PART1, PART2, PART3, PART4)):
        (folder / name).write_text(text, encoding="utf-8")


def test_load_converts_tables(tmp_path):
    _write(tmp_path)
    db = foreverdb.load(tmp_path)
    assert db["meta"]["hash"] == "abc"
    assert db["npc"][100] == ["Gruff Swiftbite", None, 12, 12, 4]
    assert db["npc"][238321] == ["Dream Icon 1", None, None, None, 0]
    assert db["item"][20765] == [] and db["item"][3371] == ["Empty Vial", 1, 0]
    assert db["vendx"][100][3371] == {"p": 18, "s": 5, "u": False}
    assert db["vp"][101][2320] == [10, 1]
    assert db["drop"][2589] == [201, 5000, 202, 0]
    assert db["spm"]["c100"] == {1454: [500, 250]}
    assert db["spw"]["o1731"] == [[0, -9800, 0, -9700, 100]]
    assert db["spf"]["Zones"][1431]["low"] == 18
    assert db["spf"]["ProfessionTrainers"] == {300: 197}
    assert db["spf"]["ZoneCells"][0]["columns"] == {1: "1429 3", 2: "1431 2"}
    assert db["skin"] == {} and db["world"] == {}
    assert db["nfac"] == {100: "A", 101: "AH"}
    assert db["zbord"] == {10: {"c": 0, "n": 9, "ui": 1431, "w": [[0, 0, 5, 0, 5, 5]]}}
    assert db["spwz"] == {"c100": [[0, -9800, 0, 33.5]]}
    assert db["nevent"] == {100: [72]} and db["gevent"][72].startswith("Elemental Invasion")


def test_load_reads_events_quests_containers_and_disenchanting(tmp_path):
    _write(tmp_path)
    with (tmp_path / foreverdb.FILES[3]).open("a", encoding="utf-8") as f:
        f.write("""D.nevent = {[14461]={72}}
D.gevent = {[72]="Elemental Invasion: Baron Charr"}
D.rew, D.quest = {[2905]={310}}, {[310]={"The Perfect Stout",[3]=5}}
D.qflag, D.qgone, D.qnoclient = {[310]="A"}, {[9]=1}, {[8]=1}
D.idrop = {[2840]={17727,1667}}
D.idis, D.dloot, D.drule = {[7933]=8}, {[8]={{11176,7500,2,5}}}, {{2,-1,2,5,15,3,0}}
""")
    db = foreverdb.load(tmp_path)
    assert db["nevent"] == {14461: [72]} and db["gevent"][72].startswith("Elemental Invasion")
    assert db["rew"] == {2905: [310]} and db["quest"][310] == ["The Perfect Stout", None, 5]
    assert (db["qflag"], db["qgone"], db["qnoclient"]) == ({310: "A"}, {9: 1}, {8: 1})
    assert db["idrop"] == {2840: [17727, 1667]}
    assert db["idis"] == {7933: 8} and db["dloot"][8] == [[11176, 7500, 2, 5]]
    assert list(db["drule"].values()) == [[2, -1, 2, 5, 15, 3, 0]]


def test_fetch_uses_cache_and_lists_licences_once(tmp_path, monkeypatch):
    calls = []
    names = foreverdb.FILES + ["ForeverDB_5.lua", "ForeverDB_6.lua", "LICENSE-DATA.txt", "LICENSE-GPL.txt"]
    def entry(n):
        data = b"-- " + (foreverdb.RAW + n).encode()
        return {"name": n, "sha": hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()}
    listing = json.dumps([entry(n) for n in names + ["ForeverDB_API.lua"]]).encode()

    def get(url):
        calls.append(url)
        return listing if url == foreverdb.LISTING else b"-- " + url.encode()

    monkeypatch.setattr(foreverdb, "_get", get)
    assert foreverdb.fetch(tmp_path) == tmp_path
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(names + ["snapshot.json"])
    assert foreverdb.RAW + "LICENSE-GPL.txt" in calls
    calls.clear()
    foreverdb.fetch(tmp_path)
    assert calls == []
    previous = {p: p.read_bytes() for p in tmp_path.iterdir()}
    monkeypatch.setattr(foreverdb, "_get", lambda url: b"mismatch" if "_6.lua" in url else get(url))
    with pytest.raises(RuntimeError, match="changed during download"):
        foreverdb.fetch(tmp_path, refresh=True)
    assert previous == {p: p.read_bytes() for p in tmp_path.iterdir()}
