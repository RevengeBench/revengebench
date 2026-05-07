"""Ground truth law: fourier hard v0
return (k * (A ** 0.5) * (delta_T**1.3)) / (d ** 2)
"""


def discovered_law(k, A, delta_T, d):
    try:
        if delta_T <= 0 or d <= 0:
            return 0.0
        return (k * (A ** 0.5) * (delta_T**1.3)) / (d ** 2)
    except (ValueError, ZeroDivisionError):
        return float('nan')
