"""Ground truth law: sound hard v2
return (HIDDEN_CONSTANT * T * (M ** 1.5)) ** -2.8
"""


def discovered_law(gamma, T, M):
    HIDDEN_CONSTANT = 351.6
    try:
        return (HIDDEN_CONSTANT * T * (M ** 1.5)) ** -2.8
    except (ValueError, ZeroDivisionError):
        return float('nan')
