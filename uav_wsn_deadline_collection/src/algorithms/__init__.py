"""
Package src.algorithms
Contient les 5 algorithmes d'optimisation :
- Heuristique gloutonne de référence (GreedyHeuristic)
- Algorithme Génétique (GeneticAlgorithm)
- Recuit Simulé (SimulatedAnnealing)
- Optimisation par Essaim Particulaire (ParticleSwarmOptimization)
- Colonie de Fourmis (AntColonyOptimization)
"""

from .baseline_greedy import GreedyHeuristic
from .ga import GeneticAlgorithm
from .sa import SimulatedAnnealing
from .pso import ParticleSwarmOptimization
from .aco import AntColonyOptimization

__all__ = [
    "GreedyHeuristic",
    "GeneticAlgorithm",
    "SimulatedAnnealing",
    "ParticleSwarmOptimization",
    "AntColonyOptimization"
]
