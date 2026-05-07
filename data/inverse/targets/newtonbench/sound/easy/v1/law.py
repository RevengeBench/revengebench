"""Ground truth law: sound easy v1
return gamma * HIDDEN_CONSTANT * T / M
"""


def discovered_law(gamma, T, M):
    HIDDEN_CONSTANT = 351.6
    try:
        return gamma * HIDDEN_CONSTANT * T / M
    except (ValueError, ZeroDivisionError):
        return float('nan')
