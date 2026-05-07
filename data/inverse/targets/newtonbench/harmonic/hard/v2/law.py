"""Ground truth law: harmonic hard v2
return (k/(m ** 1.3) - (b/(2*m)) ** 0.7)
"""


def discovered_law(k, m, b):
    try:
        return (k/(m ** 1.3) - (b/(2*m)) ** 0.7)
    except ValueError:
        return float('nan')
