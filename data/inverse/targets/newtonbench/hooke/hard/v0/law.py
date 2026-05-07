"""Ground truth law: hooke hard v0
return 2 * k * (x ** 2) + CONSTANT2 * x + CONSTANT3 / (np.sqrt(x))
"""
import numpy as np


def discovered_law(x):
    CONSTANT = 231.141
    CONSTANT2 = 1241.9012
    CONSTANT3 = 12.578
    try:
        if x < 0:
            return float('nan')
        k, x = float(CONSTANT), float(x)  # Ensure float conversion
        return 2 * k * (x ** 2) + CONSTANT2 * x + CONSTANT3 / (np.sqrt(x))
    except (ValueError, ZeroDivisionError):
        return float('nan')
