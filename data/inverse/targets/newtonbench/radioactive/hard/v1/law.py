"""Ground truth law: radioactive hard v1
return float(value)
"""
import numpy as np


def discovered_law(N0, lambda_constant, t):
    try:
        with np.errstate(over='raise', divide='raise', invalid='raise', under='ignore'):
            value = N0 ** 1.4 * np.exp(-lambda_constant ** 1.5 * (t ** (np.exp(1))))
        if not np.isfinite(value):
            return float('nan')
        return float(value)
    except FloatingPointError:
        return float('nan')
