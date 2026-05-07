"""Ground truth law: hooke hard v2
return 2 * k * x ** 3.4 + CONSTANT2 * x ** 0.5 + CONSTANT3 / x ** (10/3)
"""


def discovered_law(x):
    CONSTANT = 231.141
    CONSTANT2 = 1241.9012
    CONSTANT3 = 12.578
    try:
        if x < 0:
            return float('nan')
        k, x = float(CONSTANT), float(x)  # Ensure float conversion
        return 2 * k * x ** 3.4 + CONSTANT2 * x ** 0.5 + CONSTANT3 / x ** (10/3)
    except (ValueError, ZeroDivisionError):
        return float('nan')
