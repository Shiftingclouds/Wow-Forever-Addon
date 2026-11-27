from fc_tools import whatstraining


def test_whatstraining_reads_the_vendored_files():
    wt = whatstraining.load()
    assert wt[2331] == {"skill": 25, "how": ["trainer"], "cost": 100}
    assert wt[2387]["skill"] == 1 and wt[2387]["how"] == []
    assert len(wt) > 2000
