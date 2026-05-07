"""Ground truth law: fourier easy v2
return (k * A * delta_T ** 2) / d
"""


def discovered_law(k, A, delta_T, d):
    try:
        if d <= 0 or delta_T <= 0:
            return 0.0
        return (k * A * delta_T ** 2) / d
    except (ValueError, ZeroDivisionError):
        return float('nan')
