"""Ground truth law: bose_einstein medium v2
return value
"""
import numpy as np


def discovered_law(omega, T):
    HIDDEN_CONSTANT = 1.0513e-14
    try:
        with np.errstate(over='raise', divide='raise', invalid='raise', under='ignore'):
            value = 1 / (np.exp(HIDDEN_CONSTANT * (omega**1.5) / (T ** 3)) - 1)
        if value > 0 and np.isfinite(value):
            return value
        else:
            return float('nan')
    except (ValueError, ZeroDivisionError, OverflowError, FloatingPointError):
        return float('nan')
