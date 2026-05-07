"""Ground truth law: hooke easy v2
return 2 * k * x ** 3.4
"""


def discovered_law(x):
    CONSTANT = 231.141
    try:
        if x < 0:
            return float('nan')
        k, x = float(CONSTANT), float(x)  # Ensure float conversion
        return 2 * k * x ** 3.4
    except (ValueError, ZeroDivisionError):
        return float('nan')
