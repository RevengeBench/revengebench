"""Ground truth law: coulomb hard v1
return (CONSTANT * q2 ** 2 * (q1 + q2) ** 3) / (distance ** 2)
"""


def discovered_law(q1, q2, distance):
    CONSTANT = 2.0
    if q1 <= 0 or q2 <= 0 or distance <= 0:
        return 0.0
    return (CONSTANT * q2 ** 2 * (q1 + q2) ** 3) / (distance ** 2)
