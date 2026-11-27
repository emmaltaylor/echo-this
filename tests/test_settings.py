import pytest

from backend.settings import DEFAULT_RESULT_LIMIT, MAX_RESULT_LIMIT, ResultSettings


def test_defaults_are_20_and_80():
    assert DEFAULT_RESULT_LIMIT == 20 and MAX_RESULT_LIMIT == 80
    assert ResultSettings().limit == 20


def test_none_gives_default():
    assert ResultSettings.from_value(None).limit == 20


@pytest.mark.parametrize("value", [1, 20, 50, 80])
def test_valid_values_kept(value):
    assert ResultSettings.from_value(value).limit == value


def test_above_max_is_capped():
    assert ResultSettings.from_value(500).limit == 80


@pytest.mark.parametrize("bad", [0, -3, 2.5, "20", True])
def test_invalid_values_rejected(bad):
    with pytest.raises(ValueError):
        ResultSettings.from_value(bad)


def test_direct_construction_validates():
    with pytest.raises(ValueError):
        ResultSettings(81)
    with pytest.raises(ValueError):
        ResultSettings(0)


def test_apply_keeps_first_n():
    assert ResultSettings(3).apply([1, 2, 3, 4, 5]) == [1, 2, 3]
    assert ResultSettings(3).apply([1]) == [1]


@pytest.mark.parametrize("bad", ["20", 2.5, True, None])
def test_direct_construction_rejects_non_integers(bad):
    with pytest.raises(ValueError):
        ResultSettings(bad)
