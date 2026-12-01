"""
Module aco.py (Optimisé)
Algorithme de Colonie de Fourmis (Ant Colony Optimization - ACO / Max-Min Ant System).
Optimisation vectorisée pour des exécutions ultra-rapides.
"""

from typing import List, Tuple, Dict, Any
import numpy as np
import time
from ..core.metrics import WSNMetrics
from ..core.decoder import TourResult, OrderRepairDecoder


class AntColonyOptimization:
    def __init__(
        self,
        metrics: WSNMetrics,
        n_ants: int = 20,
        alpha: float = 1.0,      # Poids des phéromones
        beta: float = 2.0,       # Poids de la visibilité heuristique
        rho: float = 0.1,        # Taux d'évaporation
        tau_min: float = 0.01,
        tau_max: float = 10.0
    ):
        self.metrics = metrics
        self.instance = metrics.instance
        self.decoder = OrderRepairDecoder(metrics)
        self.N = metrics.N

        self.n_ants = n_ants
        self.alpha = alpha
        self.beta = beta
        self.rho = rho
        self.tau_min = tau_min
        self.tau_max = tau_max

        # Matrice de visibilité statique eta_ij = Di / max(d_ij, 1.0)
        self.eta = np.zeros((self.N + 1, self.N + 1), dtype=np.float64)
        for i in range(self.N + 1):
            for j in range(1, self.N + 1):
                if i != j:
                    dist = max(float(metrics.dist_matrix[i, j]), 1.0)
                    vol = float(metrics.data_volumes[j])
                    self.eta[i, j] = vol / dist

        self.eta_beta = self.eta ** self.beta

    def _fitness(self, result: TourResult) -> float:
        return result.total_data_collected - 1e-4 * result.total_distance

    def _construct_ant_permutation(
        self,
        tau: np.ndarray,
        rng: np.random.Generator,
        max_active_steps: int = 60
    ) -> List[int]:
        """
        Une fourmi construit une permutation complète de {1, ..., N}.
        Pour les 60 premiers choix (où se concentre la tournée), la sélection probabiliste
        phéromone/visibilité s'applique. Les capteurs restants sont ensuite ajoutés rapidement.
        """
        unvisited = np.ones(self.N + 1, dtype=bool)
        unvisited[0] = False
        curr_node = 0
        permutation = []

        step = 0
        while step < max_active_steps and np.any(unvisited):
            cand_indices = np.flatnonzero(unvisited)
            tau_vals = tau[curr_node, cand_indices] ** self.alpha
            eta_vals = self.eta_beta[curr_node, cand_indices]
            weights = tau_vals * eta_vals
            w_sum = weights.sum()

            if w_sum > 0:
                probs = weights / w_sum
                cdf = np.cumsum(probs)
                chosen_idx = np.searchsorted(cdf, rng.random())
                next_node = cand_indices[min(chosen_idx, len(cand_indices) - 1)]
            else:
                next_node = rng.choice(cand_indices)

            permutation.append(int(next_node))
            unvisited[next_node] = False
            curr_node = next_node
            step += 1

        # Reste des nœuds (non visités) ajoutés en ordre aléatoire
        if np.any(unvisited):
            remaining = np.flatnonzero(unvisited)
            rng.shuffle(remaining)
            permutation.extend(remaining.tolist())

        return permutation

    def solve(
        self,
        max_evaluations: int = 3000,
        initial_solution: List[int] = None,
        seed: int = 42
    ) -> Dict[str, Any]:
        rng = np.random.default_rng(seed)
        start_time = time.perf_counter()

        tau = np.full((self.N + 1, self.N + 1), self.tau_max, dtype=np.float64)

        best_fit = -1.0
        best_tour: TourResult = None
        best_perm: List[int] = None

        eval_count = 0
        convergence_history: List[float] = []

        if initial_solution is not None:
            init_res = self.decoder.decode(initial_solution)
            eval_count += 1
            best_fit = self._fitness(init_res)
            best_tour = init_res
            best_perm = list(initial_solution)
            convergence_history.append(best_tour.total_data_collected)

        while eval_count < max_evaluations:
            for _ in range(self.n_ants):
                if eval_count >= max_evaluations:
                    break
                perm = self._construct_ant_permutation(tau, rng)
                res = self.decoder.decode(perm)
                eval_count += 1
                fit = self._fitness(res)

                if fit > best_fit:
                    best_fit = fit
                    best_tour = res
                    best_perm = perm

                convergence_history.append(best_tour.total_data_collected)

            # Évaporation
            tau *= (1.0 - self.rho)

            # Dépôt par la meilleure solution
            if best_tour is not None and len(best_tour.visited_nodes) > 0:
                path = best_tour.full_path
                deposit = best_tour.total_data_collected / max(self.instance.total_available_data, 1.0)
                for u, v in zip(path[:-1], path[1:]):
                    tau[u, v] += deposit

            tau = np.clip(tau, self.tau_min, self.tau_max)

        elapsed = time.perf_counter() - start_time

        return {
            "best_tour": best_tour,
            "best_permutation": best_perm,
            "convergence_history": convergence_history,
            "computation_time": elapsed,
            "evaluations_used": eval_count
        }
