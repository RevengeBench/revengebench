"""Ground truth law: sound medium v0
return math.sqrt(gamma * HIDDEN_CONSTANT * T**2 / M**1.5)
"""
import math


def discovered_law(gamma, T, M):
    HIDDEN_CONSTANT = 351.6
    try:
        return math.sqrt(gamma * HIDDEN_CONSTANT * T**2 / M**1.5)
    except (ValueError, ZeroDivisionError):
        return float('nan')
