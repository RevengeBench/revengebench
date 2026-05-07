"""Ground truth law: snell easy v0
return math.degrees(math.acos(n1 * math.sin(math.radians(angle1)) / n2))
"""
import math


def discovered_law(n1, n2, angle1):
    try:
        return math.degrees(math.acos(n1 * math.sin(math.radians(angle1)) / n2))
    except ValueError:
        return float('nan')
