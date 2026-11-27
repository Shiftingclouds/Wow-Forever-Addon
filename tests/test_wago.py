import pytest

from fc_tools import wago


def test_tables_are_the_eight_named():
    assert wago.TABLES == ["SkillLineAbility", "SkillLine", "SpellReagents", "SpellName",
                           "SpellEffect", "ItemSparse", "ItemEffect", "ItemXItemEffect"]


def test_fetch_table_uses_cache(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(wago, "_get", lambda url: calls.append(url) or b"ID\n1\n")
    p1 = wago.fetch_table("SkillLine", "1.60.1.71139", tmp_path)
    p2 = wago.fetch_table("SkillLine", "1.60.1.71139", tmp_path)
    assert p1 == p2 and calls == ["https://wago.tools/db2/SkillLine/csv?build=1.60.1.71139"]
    assert p1 == tmp_path / "1.60.1.71139" / "SkillLine.csv"


def test_latest_build_reads_first_entry(monkeypatch):
    seen = []
    body = b'{"wowf": [{"version": "1.60.1.71139"}, {"version": "1.60.0.1"}], "wow": [{"version": "9"}]}'
    monkeypatch.setattr(wago, "_get", lambda url: seen.append(url) or body)
    assert wago.latest_build() == "1.60.1.71139"
    assert seen == ["https://wago.tools/api/builds"]


def test_read_table_returns_dicts(tmp_path):
    p = tmp_path / "T.csv"
    p.write_text('ID,Name_lang\n1,"Bolt, Linen"\n2,Cloak\n', encoding="utf-8")
    assert wago.read_table(p) == [{"ID": "1", "Name_lang": "Bolt, Linen"},
                                  {"ID": "2", "Name_lang": "Cloak"}]


def test_get_reports_refusal_with_status(monkeypatch):
    import io
    import urllib.error
    import urllib.request

    def refuse(req, timeout=None):
        raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, io.BytesIO())

    monkeypatch.setattr(urllib.request, "urlopen", refuse)
    with pytest.raises(RuntimeError, match="403"):
        wago._get("https://wago.tools/api/builds")
