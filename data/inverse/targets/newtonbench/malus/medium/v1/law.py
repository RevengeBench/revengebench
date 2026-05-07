"""Ground truth law: malus medium v1
return float(value)
"""
import numpy as np


def discovered_law(I_0, theta):
    try:
        with np.errstate(over='raise', divide='raise', invalid='raise', under='ignore'):
            value = I_0 * np.sin(theta) ** 2 / np.cos(theta) ** 3
        if not np.isfinite(value):
            return float('nan')
        return float(value)
    except FloatingPointError:
        return float('nan')
