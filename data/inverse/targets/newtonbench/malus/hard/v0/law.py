"""Ground truth law: malus hard v0
return float(value)
"""
import numpy as np


def discovered_law(I_0, theta):
    try:
        with np.errstate(over='raise', divide='raise', invalid='raise', under='ignore'):
            value = I_0 * (2 * np.sin(theta) + 1.5 * np.cos(theta)) ** 2
        if not np.isfinite(value):
            return float('nan')
        return float(value)
    except FloatingPointError:
        return float('nan')
