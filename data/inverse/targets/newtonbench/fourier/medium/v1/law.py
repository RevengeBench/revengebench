"""Ground truth law: fourier medium v1
return (k * (A ** 0.5) * delta_T ** 2.7) / d
"""


def discovered_law(k, A, delta_T, d):
    try:
        if d <= 0 or delta_T <= 0:
            return 0.0
        return (k * (A ** 0.5) * delta_T ** 2.7) / d
    except (ValueError, ZeroDivisionError):
        return float('nan')
