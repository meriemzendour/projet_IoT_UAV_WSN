"""
Module ga.py
Algorithme Génétique (GA) pour le problème de collecte UAV sous contraintes de deadlines.
Utilise des permutations avec Order Crossover (OX) et Inversion/Swap Mutation.
Respecte un budget fixe d'évaluations de la fonction objectif.
"""

from typing import List, Tuple, Dict, Any
import numpy as np
import time
from ..core.metrics import WSNMetrics
from ..core.decoder import TourResult, OrderRepairDecoder


class GeneticAlgorithm:
    """
    Algorithme Génétique appliqué aux permutations de capteurs.
    Chaque individu est une permutation de {1, ..., N}.
    Le décodeur de réparation garantit la stricte faisabilité de chaque évaluation.
    """

    def __init__(
        self,
        metrics: WSNMetrics,
        pop_size: int = 50,
        crossover_rate: float = 0.85,
        mutation_rate: float = 0.20,
        tournament_size: int = 3,
        elitism_count: int = 2
    ):
        self.metrics = metrics
        self.instance = metrics.instance
        self.decoder = OrderRepairDecoder(metrics)
        self.N = metrics.N

        self.pop_size = pop_size
        self.crossover_rate = crossover_rate
        self.mutation_rate = mutation_rate
        self.tournament_size = tournament_size
        self.elitism_count = elitism_count

    def _fitness(self, result: TourResult) -> float:
        """
        Objectif principal : maximiser D_collecté.
        Objectif secondaire (à volume égal) : minimiser la distance (section 4.5).
        """
        return result.total_data_collected - 1e-4 * result.total_distance

    def _order_crossover(self, p1: np.ndarray, p2: np.ndarray, rng: np.random.Generator) -> Tuple[np.ndarray, np.ndarray]:
        """Order Crossover (OX1) pour préserver la validité de la permutation."""
        size = len(p1)
        a, b = sorted(rng.choice(size, size=2, replace=False))

        c1 = np.full(size, -1, dtype=int)
        c2 = np.full(size, -1, dtype=int)

        # Copier la tranche
        c1[a:b+1] = p1[a:b+1]
        c2[a:b+1] = p2[a:b+1]

        def fill_child(child, parent_donor):
            cur_idx = (b + 1) % size
            for item in np.concatenate((parent_donor[b+1:], parent_donor[:b+1])):
                if item not in child:
                    child[cur_idx] = item
                    cur_idx = (cur_idx + 1) % size

        fill_child(c1, p2)
        fill_child(c2, p1)
        return c1, c2

    def _mutate(self, ind: np.ndarray, rng: np.random.Generator) -> np.ndarray:
        """Mutation par inversion d'un sous-segment (2-opt local)."""
        mutated = ind.copy()
        if rng.random() < self.mutation_rate:
            a, b = sorted(rng.choice(len(ind), size=2, replace=False))
            mutated[a:b+1] = mutated[a:b+1][::-1]
        return mutated

    def solve(
        self,
        max_evaluations: int = 5000,
        initial_solution: List[int] = None,
        seed: int = 42
    ) -> Dict[str, Any]:
        """
        Exécute le GA jusqu'à épuisement du budget d'évaluations.
        Retourne :
          - best_tour : TourResult
          - best_permutation : List[int]
          - convergence_history : List[float] (meilleur volume au fil des évaluations)
          - computation_time : float (secondes)
          - evaluations_used : int
        """
        rng = np.random.default_rng(seed)
        start_time = time.perf_counter()

        # Initialisation de la population
        population: List[np.ndarray] = []
        base_indices = np.arange(1, self.N + 1)

        # Intégrer la solution gloutonne si fournie (initialisation seeded)
        if initial_solution is not None:
            population.append(np.array(initial_solution, dtype=int))

        while len(population) < self.pop_size:
            population.append(rng.permutation(base_indices))

        eval_count = 0
        convergence_history: List[float] = []

        # Évaluation initiale
        fitness_scores: List[float] = []
        tour_results: List[TourResult] = []

        best_fit = -1.0
        best_tour: TourResult = None
        best_ind: np.ndarray = None

        for ind in population:
            res = self.decoder.decode(ind.tolist())
            eval_count += 1
            fit = self._fitness(res)
            fitness_scores.append(fit)
            tour_results.append(res)

            if fit > best_fit:
                best_fit = fit
                best_tour = res
                best_ind = ind.copy()

            convergence_history.append(best_tour.total_data_collected)
            if eval_count >= max_evaluations:
                break

        # Boucle d'évolution générationnelle
        while eval_count < max_evaluations:
            # Trier par fitness décroissante pour l'élitisme
            sorted_indices = np.argsort(fitness_scores)[::-1]
            next_population = [population[i].copy() for i in sorted_indices[:self.elitism_count]]

            # Génération des descendants
            while len(next_population) < self.pop_size and eval_count < max_evaluations:
                # Sélection par tournoi
                t1 = rng.choice(len(population), size=self.tournament_size, replace=False)
                winner1 = max(t1, key=lambda idx: fitness_scores[idx])

                t2 = rng.choice(len(population), size=self.tournament_size, replace=False)
                winner2 = max(t2, key=lambda idx: fitness_scores[idx])

                p1, p2 = population[winner1], population[winner2]

                # Croisement
                if rng.random() < self.crossover_rate:
                    c1, c2 = self._order_crossover(p1, p2, rng)
                else:
                    c1, c2 = p1.copy(), p2.copy()

                # Mutation
                c1 = self._mutate(c1, rng)
                c2 = self._mutate(c2, rng)

                next_population.append(c1)
                if len(next_population) < self.pop_size:
                    next_population.append(c2)

            population = next_population
            fitness_scores = []
            tour_results = []

            for ind in population:
                res = self.decoder.decode(ind.tolist())
                eval_count += 1
                fit = self._fitness(res)
                fitness_scores.append(fit)
                tour_results.append(res)

                if fit > best_fit:
                    best_fit = fit
                    best_tour = res
                    best_ind = ind.copy()

                convergence_history.append(best_tour.total_data_collected)
                if eval_count >= max_evaluations:
                    break

        elapsed = time.perf_counter() - start_time

        return {
            "best_tour": best_tour,
            "best_permutation": best_ind.tolist(),
            "convergence_history": convergence_history,
            "computation_time": elapsed,
            "evaluations_used": eval_count
        }
