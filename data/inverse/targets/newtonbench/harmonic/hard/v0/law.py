"""Ground truth law: harmonic hard v0
return (k/m - (b/(2*m**2)))**1.5
"""


def discovered_law(k, m, b):
    try:
        base = k/m - (b/(2*m**2))
        if base < 0:
            return float('nan')
        return (k/m - (b/(2*m**2)))**1.5
    except ValueError:
        return float('nan')
