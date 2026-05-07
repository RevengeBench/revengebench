"""Ground truth law: radioactive hard v0
return float(value)
"""
import numpy as np


def discovered_law(N0, lambda_constant, t):
    try:
        with np.errstate(over='raise', divide='raise', invalid='raise', under='ignore'):
            value = N0 ** 1.2 * np.exp(-lambda_constant ** (np.exp(1)) * (t ** 1.5))
        if not np.isfinite(value):
            return float('nan')
        return float(value)
    except FloatingPointError:
        return float('nan')
