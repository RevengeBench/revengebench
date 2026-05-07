"""Ground truth law: fourier medium v2
return (k * delta_T ** 2) / (d * (A ** 3.4))
"""


def discovered_law(k, A, delta_T, d):
    try:
        if d <= 0 or delta_T <= 0:
            return 0.0
        return (k * delta_T ** 2) / (d * (A ** 3.4))
    except (ValueError, ZeroDivisionError):
        return float('nan')
