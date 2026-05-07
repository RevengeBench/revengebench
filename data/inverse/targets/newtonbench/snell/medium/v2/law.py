"""Ground truth law: snell medium v2
return math.degrees(math.atan(n1 * math.tan(math.radians(angle1)) / n2))
"""
import math


def discovered_law(n1, n2, angle1):
    try:
        return math.degrees(math.atan(n1 * math.tan(math.radians(angle1)) / n2))
    except ValueError:
        return float('nan')
