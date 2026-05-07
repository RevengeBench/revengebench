"""Ground truth law: harmonic medium v1
return ((k/(m ** 2)) - (b/(2*m)) ** 2) ** 2
"""


def discovered_law(k, m, b):
    try:
        return ((k/(m ** 2)) - (b/(2*m)) ** 2) ** 2
    except ValueError:
        return float('nan')
