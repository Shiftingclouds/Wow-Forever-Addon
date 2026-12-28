"""The version number: one number in both places, and it has to go up with every upload."""
import shutil

import pytest

from fc_tools import release


@pytest.fixture
def root(tmp_path):
    for place in release.PLACES:
        (tmp_path / place).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(release.ROOT / place, tmp_path / place)
    return tmp_path


def test_the_toc_and_the_code_say_the_same():
    assert release.number(release.current()) >= (0, 2, 0)


def test_a_new_number_is_written_in_both_places_and_nothing_else_changes(root):
    before = {p: (root / p).read_bytes() for p in release.PLACES}
    old = release.current(root)
    release.write("9.10.0", root)
    assert release.current(root) == "9.10.0"
    for p, was in before.items():
        assert (root / p).read_bytes() == was.replace(old.encode(), b"9.10.0", 1)


@pytest.mark.parametrize("bad", ["0.0.1", "new", "9", ""])
def test_a_number_that_is_not_higher_is_refused(root, bad):
    with pytest.raises(ValueError):
        release.write(bad, root)


def test_a_change_without_a_higher_number_is_caught():
    assert release.verdict("0.2.0", "0.2.0", True) and release.verdict("0.9.0", "0.10.0", True)
    assert release.verdict("0.10.0", "0.9.0", True) is None and release.verdict("0.2.0", "0.2.0", False) is None
