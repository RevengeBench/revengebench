"""Ground truth law: fourier medium v0
return (k * (A ** 0.5) * delta_T) / (d ** 2)
"""


def discovered_law(k, A, delta_T, d):
    try:
        if d <= 0 or delta_T <= 0:
            return 0.0
        return (k * (A ** 0.5) * delta_T) / (d ** 2)
    except (ValueError, ZeroDivisionError):
        return float('nan')
