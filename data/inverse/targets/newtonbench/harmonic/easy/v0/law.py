"""Ground truth law: harmonic easy v0
return math.sqrt(k/m - (b/(2*m)))
"""
import math


def discovered_law(k, m, b):
    try:
        return math.sqrt(k/m - (b/(2*m)))
    except ValueError:
        return float('nan')
