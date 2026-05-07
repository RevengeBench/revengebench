"""Ground truth law: coulomb medium v2
return (CONSTANT * q1 ** 3 * q2 ** 2) / (distance ** 2.5)
"""


def discovered_law(q1, q2, distance):
    CONSTANT = 2.0
    if q1 <= 0 or q2 <= 0 or distance <= 0:
        return 0.0
    return (CONSTANT * q1 ** 3 * q2 ** 2) / (distance ** 2.5)
