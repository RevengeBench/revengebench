"""Ground truth law: fourier hard v2
return (k * delta_T ** 2) / (np.sqrt(d) * (A ** 3.4))
"""
import numpy as np


def discovered_law(k, A, delta_T, d):
    try:
        if delta_T <= 0 or d <= 0:
            return 0.0
        return (k * delta_T ** 2) / (np.sqrt(d) * (A ** 3.4))
    except (ValueError, ZeroDivisionError):
        return float('nan')
