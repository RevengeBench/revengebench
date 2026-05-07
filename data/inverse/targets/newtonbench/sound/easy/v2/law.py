"""Ground truth law: sound easy v2
return math.sqrt(HIDDEN_CONSTANT * T / M)
"""
import math


def discovered_law(gamma, T, M):
    HIDDEN_CONSTANT = 351.6
    try:
        return math.sqrt(HIDDEN_CONSTANT * T / M)
    except (ValueError, ZeroDivisionError):
        return float('nan')
