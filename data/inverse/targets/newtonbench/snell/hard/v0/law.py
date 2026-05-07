"""Ground truth law: snell hard v0
return math.degrees(math.acos((n1 ** 2) * math.cos(math.radians(angle1)) / n2))
"""
import math


def discovered_law(n1, n2, angle1):
    try:
        return math.degrees(math.acos((n1 ** 2) * math.cos(math.radians(angle1)) / n2))
    except ValueError:
        return float('nan')
