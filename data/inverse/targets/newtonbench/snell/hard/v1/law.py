"""Ground truth law: snell hard v1
return math.degrees(math.acos(n2 * math.sin(math.radians(angle1)) / (n1 ** 2.5))
"""
import math


def discovered_law(n1, n2, angle1):
    try:
        return math.degrees(math.acos(n2 * math.sin(math.radians(angle1)) / (n1 ** 2.5)))
    except ValueError:
        return float('nan')
