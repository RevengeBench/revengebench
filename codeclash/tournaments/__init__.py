"""Tournament implementations for CodeClash."""

from codeclash.tournaments.tournament import AbstractTournament
from codeclash.tournaments.pvp import PvpTournament

# Lazy import to avoid circular dependency with agents module
def __getattr__(name):
    if name == "InverseStrategyTournament":
        from codeclash.tournaments.inverse_strategy import InverseStrategyTournament
        return InverseStrategyTournament
    if name == "InverseStrategyInterventionistTournament":
        from codeclash.tournaments.inverse_strategy_interventionist import InverseStrategyInterventionistTournament
        return InverseStrategyInterventionistTournament
    if name == "BayesianProgramInferenceTournament":
        from codeclash.tournaments.bayesian_program_inference import BayesianProgramInferenceTournament
        return BayesianProgramInferenceTournament
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

__all__ = [
    "AbstractTournament",
    "PvpTournament",
    "InverseStrategyTournament",
    "InverseStrategyInterventionistTournament",
    "BayesianProgramInferenceTournament",
]
