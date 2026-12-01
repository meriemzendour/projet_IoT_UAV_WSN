"""
Module pso.py
Optimisation par Essaim Particulaire (Particle Swarm Optimization - PSO)
Adapté à l'optimisation combinatoire de tournées grâce au codage par Clés Aléatoires (Random Keys).
"""

from typing import List, Tuple, Dict, Any
import numpy as np
import time
from ..core.metrics import WSNMetrics
from ..core.decoder import TourResult, OrderRepairDecoder


class ParticleSwarmOptimization:
    """
    PSO avec encodage par Clés Aléatoires (Random Keys).
    Chaque particule est un vecteur continu dans R^N.
    Le tri des valeurs du vecteur produit une permutation discrète unique transmise au décodeur.
    """

    def __init__(
        self,
        metrics: WSNMetrics,
        swarm_size: int = 40,
        w: float = 0.729,        # Inertie
        c1: float = 1.494,       # Facteur cognitif (mémoire individuelle)
        c2: float = 1.494,       # Facteur social (influence du groupe)
        v_max: float = 2.0       # Vitesse maximale autorisée
    ):
        self.metrics = metrics
        self.instance = metrics.instance
        self.decoder = OrderRepairDecoder(metrics)
        self.N = metrics.N

        self.swarm_size = swarm_size
        self.w = w
        self.c1 = c1
        self.c2 = c2
        self.v_max = v_max

    def _fitness(self, result: TourResult) -> float:
        return result.total_data_collected - 1e-4 * result.total_distance

    def _vector_to_permutation(self, x: np.ndarray) -> np.ndarray:
        """Random Keys : la permutation est l'ordre des indices triés selon x."""
        # argsort donne des indices de 0 à N-1, on ajoute 1 pour avoir 1 à N
        return np.argsort(x) + 1

    def _permutation_to_vector(self, perm: List[int]) -> np.ndarray:
        """Génère un vecteur de clés ordonné correspondant à une permutation donnée."""
        vec = np.zeros(self.N, dtype=np.float64)
        for rank, node_id in enumerate(perm):
            vec[node_id - 1] = float(rank)
        return vec

    def solve(
        self,
        max_evaluations: int = 5000,
        initial_solution: List[int] = None,
        seed: int = 42
    ) -> Dict[str, Any]:
        """
        Exécute le PSO avec Clés Aléatoires jusqu'à max_evaluations.
        """
        rng = np.random.default_rng(seed)
        start_time = time.perf_counter()

        # Initialisation de l'essaim
        positions = rng.uniform(-5.0, 5.0, size=(self.swarm_size, self.N))
        velocities = rng.uniform(-self.v_max, self.v_max, size=(self.swarm_size, self.N))

        if initial_solution is not None:
            positions[0] = self._permutation_to_vector(initial_solution)

        p_best_positions = positions.copy()
        p_best_fitness = np.full(self.swarm_size, -np.inf)
        p_best_tours: List[TourResult] = [None] * self.swarm_size

        g_best_fitness = -np.inf
        g_best_position = positions[0].copy()
        g_best_tour: TourResult = None
        g_best_perm: List[int] = None

        eval_count = 0
        convergence_history: List[float] = []

        # Évaluation initiale de l'essaim
        for i in range(self.swarm_size):
            perm = self._vector_to_permutation(positions[i])
            res = self.decoder.decode(perm.tolist())
            eval_count += 1
            fit = self._fitness(res)

            p_best_fitness[i] = fit
            p_best_tours[i] = res

            if fit > g_best_fitness:
                g_best_fitness = fit
                g_best_position = positions[i].copy()
                g_best_tour = res
                g_best_perm = perm.tolist()

            convergence_history.append(g_best_tour.total_data_collected)
            if eval_count >= max_evaluations:
                break

        # Boucle d'itération de l'essaim
        while eval_count < max_evaluations:
            for i in range(self.swarm_size):
                if eval_count >= max_evaluations:
                    break

                # Mise à jour de la vitesse
                r1 = rng.random(self.N)
                r2 = rng.random(self.N)
                velocities[i] = (
                    self.w * velocities[i]
                    + self.c1 * r1 * (p_best_positions[i] - positions[i])
                    + self.c2 * r2 * (g_best_position - positions[i])
                )
                # Saturation de la vitesse [-v_max, v_max]
                velocities[i] = np.clip(velocities[i], -self.v_max, self.v_max)

                # Mise à jour de la position
                positions[i] += velocities[i]

                # Évaluation de la nouvelle permutation
                perm = self._vector_to_permutation(positions[i])
                res = self.decoder.decode(perm.tolist())
                eval_count += 1
                fit = self._fitness(res)

                if fit > p_best_fitness[i]:
                    p_best_fitness[i] = fit
                    p_best_positions[i] = positions[i].copy()
                    p_best_tours[i] = res

                if fit > g_best_fitness:
                    g_best_fitness = fit
                    g_best_position = positions[i].copy()
                    g_best_tour = res
                    g_best_perm = perm.tolist()

                convergence_history.append(g_best_tour.total_data_collected)

        elapsed = time.perf_counter() - start_time

        return {
            "best_tour": g_best_tour,
            "best_permutation": g_best_perm,
            "convergence_history": convergence_history,
            "computation_time": elapsed,
            "evaluations_used": eval_count
        }
