"""Statistics for comparing strategies: intervals, paired tests, multiple-comparison correction.

Outcomes are win shares in [0, 1] (1/k for each of k tied winners). With many games
per comparison the normal approximation used by the tests is accurate.
"""
from __future__ import annotations

import math
import statistics
from dataclasses import dataclass
from typing import List, Sequence, Tuple

_NORMAL = statistics.NormalDist()


def wilson_interval(successes: float, n: int, z: float = 1.96) -> Tuple[float, float]:
    """Wilson score interval for a binomial proportion (fractional successes allowed)."""
    if n <= 0:
        return (0.0, 1.0)
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(max(0.0, p * (1 - p)) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def mean_interval(values: Sequence[float], z: float = 1.96) -> Tuple[float, float, float]:
    """(mean, low, high): normal-approximation interval for the mean."""
    n = len(values)
    if n == 0:
        raise ValueError("no values")
    m = statistics.fmean(values)
    se = statistics.stdev(values) / math.sqrt(n) if n > 1 else 0.0
    return m, m - z * se, m + z * se


def two_sided_p(z_stat: float) -> float:
    return 2.0 * (1.0 - _NORMAL.cdf(abs(z_stat)))


@dataclass(frozen=True)
class Comparison:
    """Mean difference a - b with a 95% interval and a two-sided p-value."""
    diff: float
    low: float
    high: float
    p_value: float
    n: int


def paired_comparison(a: Sequence[float], b: Sequence[float], z: float = 1.96) -> Comparison:
    """Compare two strategies measured on the same games (same seeds, seats and opponents).

    Pairing removes most of the luck that the two measurements share, so differences
    are detected with far fewer games than independent samples need."""
    if len(a) != len(b) or not a:
        raise ValueError("need two non-empty samples of equal length")
    d = [x - y for x, y in zip(a, b)]
    n = len(d)
    mean = statistics.fmean(d)
    se = statistics.stdev(d) / math.sqrt(n) if n > 1 else 0.0
    if se == 0.0:
        p = 1.0 if mean == 0.0 else 0.0
    else:
        p = two_sided_p(mean / se)
    return Comparison(mean, mean - z * se, mean + z * se, p, n)


def two_proportion_test(s1: float, n1: int, s2: float, n2: int) -> float:
    """Two-sided p-value of the pooled z-test for independent proportions s1/n1 and s2/n2."""
    if n1 <= 0 or n2 <= 0:
        raise ValueError("sample sizes must be positive")
    p1, p2 = s1 / n1, s2 / n2
    pooled = (s1 + s2) / (n1 + n2)
    se = math.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
    if se == 0.0:
        return 1.0 if p1 == p2 else 0.0
    return two_sided_p((p1 - p2) / se)


def holm(p_values: Sequence[float]) -> List[float]:
    """Holm step-down adjusted p-values (controls the family-wise error rate)."""
    m = len(p_values)
    order = sorted(range(m), key=lambda i: p_values[i])
    adjusted = [0.0] * m
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * p_values[i]))
        adjusted[i] = running
    return adjusted


def percentile(values: Sequence[float], q: float) -> float:
    """Linear-interpolated percentile, q in [0, 100]."""
    if not values:
        raise ValueError("no values")
    xs = sorted(values)
    pos = (len(xs) - 1) * q / 100.0
    lo = math.floor(pos)
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)
