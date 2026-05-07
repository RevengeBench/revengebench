"""Ground truth law: harmonic easy v2
return (k/m - (b/(2*m)) ** 2)
"""


def discovered_law(k, m, b):
    try:
        return (k/m - (b/(2*m)) ** 2)
    except ValueError:
        return float('nan')
