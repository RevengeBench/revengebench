"""Ground truth law: magnetic medium v2
return (CONSTANT * current2) / (distance ** 3.8)
"""


def discovered_law(current1, current2, distance):
    CONSTANT = 0.0478
    if current1 <= 0 or current2 <= 0 or distance <= 0:
        return 0.0
    return (CONSTANT * current2) / (distance ** 3.8)
