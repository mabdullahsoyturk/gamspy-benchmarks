import pytest

from common.reference import Bounded, Proven, Published


@pytest.mark.parametrize("kind", [Published, Proven])
def test_integer_objectives_must_match_exactly(kind):
    reference = kind(1_000_000, "test", integer=True)
    assert reference.matches(1_000_000.0000001)
    assert not reference.matches(1_000_001)
    assert not reference.matches(1_000_000.4)


@pytest.mark.parametrize("kind", [Published, Proven])
def test_other_objectives_match_within_a_relative_tolerance(kind):
    reference = kind(-5.06862, "test")
    assert reference.matches(-5.0689)
    assert not reference.matches(-5.0723)
    assert not reference.matches(5.06862)


def test_bounded_accepts_the_range_and_rejects_the_rest():
    reference = Bounded(0.783333, 0.784106, "test")
    assert reference.matches(0.784015)
    assert reference.matches(0.783333)
    assert not reference.matches(0.766297)
    assert not reference.matches(0.79)
