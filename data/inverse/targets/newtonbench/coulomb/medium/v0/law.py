"""Ground truth law: coulomb medium v0
return (CONSTANT * (q1 * q2) * (q1 + q2)) / (distance ** 2)
"""


def discovered_law(q1, q2, distance):
    CONSTANT = 2.0
    if q1 <= 0 or q2 <= 0 or distance <= 0:
        return 0.0
    return (CONSTANT * (q1 * q2) * (q1 + q2)) / (distance ** 2)
