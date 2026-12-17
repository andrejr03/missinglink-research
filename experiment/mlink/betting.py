"""Exact betting bound for the mean of values in [0, 1] (rational arithmetic, no approximation). Used descriptively."""

from collections import Counter
from fractions import Fraction
from math import lcm


ALPHA = Fraction(1, 40)
BETS = (Fraction(1, 10), Fraction(1, 5), Fraction(2, 5), Fraction(3, 5), Fraction(4, 5), Fraction(19, 20))
GRID_BITS = 40
GRID = 1 << GRID_BITS


class Sample:
    """The multiset of Y values in [0, 1], held as integer counts of distinct Y."""

    __slots__ = ("counts", "n", "_den", "_nums")

    def __init__(self, values):
        counts = Counter()
        for value in values:
            if isinstance(value, bool) or not isinstance(value, (int, Fraction)):
                raise TypeError("Y values must be exact rationals")
            y = Fraction(value)
            if not 0 <= y <= 1:
                raise ValueError("Y outside [0, 1]")
            counts[y] += 1
        if not counts:
            raise ValueError("empty sample")
        self.counts = dict(sorted(counts.items()))
        self.n = sum(counts.values())
        self._den = lcm(*(y.denominator for y in self.counts))
        self._nums = [(y.numerator * (self._den // y.denominator), k) for y, k in self.counts.items()]

    @classmethod
    def from_counts(cls, counts):
        values = []
        for y, k in counts.items():
            if isinstance(k, bool) or not isinstance(k, int) or k < 1:
                raise ValueError("multiplicities must be positive integers")
            values.extend([y] * k)
        return cls(values)

    def mean(self) -> Fraction:
        return sum((y * k for y, k in self.counts.items()), Fraction(0)) / self.n

    def max(self) -> Fraction:
        return max(self.counts)

    def reflected(self) -> "Sample":
        return Sample.from_counts({1 - y: k for y, k in self.counts.items()})

    # Exact evaluation with integers. With c = a/b, Y = y/D, m = p/q:
    # 1 - c + c*Y/m = ((b - a)*D*p + a*y*q) / (b*D*p).
    def _terms(self, m: Fraction):
        p, q = m.numerator, m.denominator
        for c in BETS:
            a, b = c.numerator, c.denominator
            num = 1
            for y, k in self._nums:
                num *= ((b - a) * self._den * p + a * y * q) ** k
            yield num, (b * self._den * p) ** self.n

    def e_value(self, m) -> Fraction:
        m = Fraction(m)
        if not 0 < m <= 1:
            raise ValueError("m must lie in (0, 1]")
        return sum((Fraction(num, den) for num, den in self._terms(m)), Fraction(0)) / len(BETS)

    def rejects(self, m, alpha: Fraction = ALPHA) -> bool:
        """Reject "mean <= m" iff E(m) >= 1/alpha exactly; equality rejects."""
        return self.e_value(m) >= 1 / Fraction(alpha)

    def lower_grid(self, alpha: Fraction = ALPHA) -> Fraction:
        """Largest j/2^40 with E >= 1/alpha, by integer bisection; 0 if none."""
        if self.max() == 0:
            return Fraction(0)
        lo, hi = 0, GRID  # lo is 0 or rejected; hi is not rejected (E(1) <= 1)
        if self.rejects(Fraction(1), alpha):  # cannot happen for alpha < 1
            raise AssertionError("E(1) > 1/alpha")
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if self.rejects(Fraction(mid, GRID), alpha):
                lo = mid
            else:
                hi = mid
        return Fraction(lo, GRID)

    def upper_grid(self, alpha: Fraction = ALPHA) -> Fraction:
        """U = 1 - L(1 - Y)."""
        return 1 - self.reflected().lower_grid(alpha)
