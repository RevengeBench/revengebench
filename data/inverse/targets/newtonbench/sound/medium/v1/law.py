"""Ground truth law: sound medium v1
return gamma * T * HIDDEN_CONSTANT / (M ** (1/3))
"""


def discovered_law(gamma, T, M):
    HIDDEN_CONSTANT = 351.6
    try:
        return gamma * T * HIDDEN_CONSTANT / (M ** (1/3))
    except (ValueError, ZeroDivisionError):
        return float('nan')
