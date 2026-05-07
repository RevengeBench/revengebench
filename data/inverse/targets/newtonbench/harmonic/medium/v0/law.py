"""Ground truth law: harmonic medium v0
return math.sqrt(k/m - (b/(2*m**2)))
"""
import math


def discovered_law(k, m, b):
    try:
        return math.sqrt(k/m - (b/(2*m**2)))
    except ValueError:
        return float('nan')
