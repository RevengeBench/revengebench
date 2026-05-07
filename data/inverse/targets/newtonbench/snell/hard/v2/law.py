"""Ground truth law: snell hard v2
return math.degrees(math.atan((n1 / n2) ** 2 * math.tan(math.radians(angle1))))
"""
import math


def discovered_law(n1, n2, angle1):
    try:
        return math.degrees(math.atan((n1 / n2) ** 2 * math.tan(math.radians(angle1))))
    except ValueError:
        return float('nan')
