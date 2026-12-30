"""Code 4: safe misses and recovery classes (exact fractions, no rounding slips)."""
import math
from fractions import Fraction


def check_counts(attended, total):
    if attended < 0 or total < 0 or attended > total:
        raise ValueError("Attended classes must be between 0 and classes held.")


def percent(attended, total):
    return None if total == 0 else attended * 100 / total


def can_miss(attended, total, limit=75):
    check_counts(attended, total)
    return max(0, math.floor(Fraction(attended * 100, limit) - total))


def must_attend(attended, total, limit=75):
    check_counts(attended, total)
    p = Fraction(limit, 100)
    return max(0, math.ceil((p * total - attended) / (1 - p)))


def is_below(attended, total, limit=75):
    return total > 0 and attended * 100 < limit * total
