"""Ground truth law: snell medium v1
return math.degrees(math.acos(n2 * math.sin(math.radians(angle1)) / n1))
"""
import math


def discovered_law(n1, n2, angle1):
    try:
        return math.degrees(math.acos(n2 * math.sin(math.radians(angle1)) / n1))
    except ValueError:
        return float('nan')
