"""Ground truth law: gravity medium v2
return (HIDDEN_CONSTANT * (mass1 ** 2 * mass2 ** 2)) * (distance ** 2)
"""


def discovered_law(mass1, mass2, distance):
    HIDDEN_CONSTANT = 6.674e-05
    if mass1 <= 0 or mass2 <= 0 or distance <= 0:
        return 0.0
    return (HIDDEN_CONSTANT * (mass1 ** 2 * mass2 ** 2)) * (distance ** 2)
