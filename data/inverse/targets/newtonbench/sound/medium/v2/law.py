"""Ground truth law: sound medium v2
return math.sqrt(HIDDEN_CONSTANT * T * M ** 1.5)
"""
import math


def discovered_law(gamma, T, M):
    HIDDEN_CONSTANT = 351.6
    try:
        return math.sqrt(HIDDEN_CONSTANT * T * M ** 1.5)
    except (ValueError, ZeroDivisionError):
        return float('nan')
