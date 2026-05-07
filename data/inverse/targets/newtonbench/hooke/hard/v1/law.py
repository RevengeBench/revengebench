"""Ground truth law: hooke hard v1
return 2 * k * x ** 0.5 + CONSTANT2 * x ** 3 + CONSTANT3 / (x ** 0.3)
"""


def discovered_law(x):
    CONSTANT = 231.141
    CONSTANT2 = 1241.9012
    CONSTANT3 = 12.578
    try:
        if x < 0:
            return float('nan')
        k, x = float(CONSTANT), float(x)  # Ensure float conversion
        return 2 * k * x ** 0.5 + CONSTANT2 * x ** 3 + CONSTANT3 / (x ** 0.3)
    except (ValueError, ZeroDivisionError):
        return float('nan')
