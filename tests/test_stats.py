import math

from qbench.stats import mean, percentile, stdev, wilson_interval


def test_mean_and_stdev():
    assert mean([1, 2, 3, 4]) == 2.5
    assert math.isclose(stdev([2, 4, 4, 4, 5, 5, 7, 9]), 2.13809, rel_tol=1e-4)
    assert stdev([5]) == 0.0


def test_percentile_interpolates():
    xs = [1, 2, 3, 4, 5]
    assert percentile(xs, 50) == 3
    assert percentile(xs, 0) == 1
    assert percentile(xs, 100) == 5
    assert math.isclose(percentile([10, 20], 95), 19.5)


def test_percentile_empty_is_nan():
    assert math.isnan(percentile([], 95))


def test_wilson_interval_bounds():
    low, high = wilson_interval(30, 40)
    assert 0 < low < 0.75 < high < 1
    assert wilson_interval(0, 0) == (0.0, 0.0)
    low, high = wilson_interval(40, 40)
    assert high == 1.0 and low > 0.85
