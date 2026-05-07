"""Ground truth law: sound easy v0
return math.sqrt(gamma * HIDDEN_CONSTANT * T**2 / M)
"""
import math


def discovered_law(gamma, T, M):
    HIDDEN_CONSTANT = 351.6
    try:
        return math.sqrt(gamma * HIDDEN_CONSTANT * T**2 / M)
    except (ValueError, ZeroDivisionError):
        return float('nan')
