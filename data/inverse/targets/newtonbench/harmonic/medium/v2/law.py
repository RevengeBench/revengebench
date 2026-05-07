"""Ground truth law: harmonic medium v2
return (k/(m ** 1.3) - (b/(2*m)) ** 2)
"""


def discovered_law(k, m, b):
    try:
        return (k/(m ** 1.3) - (b/(2*m)) ** 2)
    except ValueError:
        return float('nan')
