"""Ground truth law: sound hard v1
return math.log(gamma) * T * HIDDEN_CONSTANT / (M ** (1/3))
"""
import math


def discovered_law(gamma, T, M):
    HIDDEN_CONSTANT = 351.6
    try:
        return math.log(gamma) * T * HIDDEN_CONSTANT / (M ** (1/3))
    except (ValueError, ZeroDivisionError):
        return float('nan')
