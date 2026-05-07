"""Ground truth law: hooke medium v0
return 2 * k * (x ** 2) + CONSTANT2 * x
"""


def discovered_law(x):
    CONSTANT = 231.141
    CONSTANT2 = 1241.9012
    try:
        if x < 0:
            return float('nan')
        k, x = float(CONSTANT), float(x)  # Ensure float conversion
        return 2 * k * (x ** 2) + CONSTANT2 * x
    except (ValueError, ZeroDivisionError):
        return float('nan')
