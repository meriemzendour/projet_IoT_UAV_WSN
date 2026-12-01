"""
Module sa.py
Recuit Simulé (Simulated Annealing - SA) pour la collecte par UAV sous contraintes de deadlines.
Explore l'espace des permutations via 3 voisinages (swap, insertion, inversion 2-opt)
avec critère d'acceptation de Metropolis et décroissance géométrique de la température.
"""

from typing import List, Tuple, Dict, Any
import numpy as np
import time
from ..core.metrics import WSNMetrics
from ..core.decoder import TourResult, OrderRepairDecoder


class SimulatedAnnealing:
    """
    Recuit Simulé sur l'espace des permutations de capteurs.
    Recherche locale stochastique évitant les optima locaux par acceptation
    de dégradations contrôlées par la température de Metropolis.
    """

    def __init__(
        self,
        metrics: WSNMetrics,
        t_initial: float = 500.0,
        t_final: float = 0.01,
        cooling_rate: float = 0.995
    ):
        self.metrics = metrics
        self.instance = metrics.instance
        self.decoder = OrderRepairDecoder(metrics)
        self.N = metrics.N

        self.t_initial = t_initial
        self.t_final = t_final
        self.cooling_rate = cooling_rate

    def _fitness(self, result: TourResult) -> float:
        return result.total_data_collected - 1e-4 * result.total_distance

    def _get_neighbor(self, perm: np.ndarray, rng: np.random.Generator) -> np.ndarray:
        """Génère un voisin selon l'un des 3 opérateurs classiques."""
        neighbor = perm.copy()
        move_type = rng.choice(["swap", "insert", "reverse"], p=[0.35, 0.35, 0.30])
        size = len(perm)
        i, j = sorted(rng.choice(size, size=2, replace=False))

        if move_type == "swap":
            neighbor[i], neighbor[j] = neighbor[j], neighbor[i]
        elif move_type == "insert":
            elem = neighbor[i]
            neighbor = np.delete(neighbor, i)
            neighbor = np.insert(neighbor, j, elem)
        else:  # reverse (2-opt)
            neighbor[i:j+1] = neighbor[i:j+1][::-1]

        return neighbor

    def solve(
        self,
        max_evaluations: int = 5000,
        initial_solution: List[int] = None,
        seed: int = 42
    ) -> Dict[str, Any]:
        """
        Exécute le Recuit Simulé jusqu'à max_evaluations.
        """
        rng = np.random.default_rng(seed)
        start_time = time.perf_counter()

        if initial_solution is not None:
            curr_ind = np.array(initial_solution, dtype=int)
        else:
            curr_ind = rng.permutation(np.arange(1, self.N + 1))

        curr_res = self.decoder.decode(curr_ind.tolist())
        curr_fit = self._fitness(curr_res)

        best_fit = curr_fit
        best_tour = curr_res
        best_ind = curr_ind.copy()

        eval_count = 1
        convergence_history = [best_tour.total_data_collected]

        # Déduire le taux de refroidissement exact pour atteindre T_final à la fin du budget
        cooling = (self.t_final / self.t_initial) ** (1.0 / max(max_evaluations, 1))
        temperature = self.t_initial

        while eval_count < max_evaluations:
            neighbor = self._get_neighbor(curr_ind, rng)
            neigh_res = self.decoder.decode(neighbor.tolist())
            eval_count += 1
            neigh_fit = self._fitness(neigh_res)

            delta = neigh_fit - curr_fit

            # Critère de Metropolis
            if delta > 0 or rng.random() < np.exp(delta / max(temperature, 1e-8)):
                curr_ind = neighbor
                curr_fit = neigh_fit
                curr_res = neigh_res

                if curr_fit > best_fit:
                    best_fit = curr_fit
                    best_tour = curr_res
                    best_ind = curr_ind.copy()

            temperature *= cooling
            convergence_history.append(best_tour.total_data_collected)

        elapsed = time.perf_counter() - start_time

        return {
            "best_tour": best_tour,
            "best_permutation": best_ind.tolist(),
            "convergence_history": convergence_history,
            "computation_time": elapsed,
            "evaluations_used": eval_count
        }
