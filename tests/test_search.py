import pytest


@pytest.fixture
def fc(fc):
    fc.load_core()
    fc.data()
    fc.game(Build=lambda: "1.60.1.71139")
    return fc


def test_search(fc):
    S = fc.ns.Search
    names = [x.name for x in S.Find("linen").values()]
    assert names[0].lower().startswith("linen") and "Bolt of Linen Cloth" in names
    assert len(S.Find("l")) == 0
    assert S.Find("TAILOR")[1].kind == "profession"


def test_search_orders_prefix_first_then_alphabetical(fc):
    names = [x.name for x in fc.ns.Search.Find("linen").values()]
    starts = [n for n in names if n.lower().startswith("linen")]
    assert names[:len(starts)] == starts == sorted(starts, key=str.lower)


def test_search_limit(fc):
    assert len(fc.ns.Search.Find("linen", 2)) == 2
