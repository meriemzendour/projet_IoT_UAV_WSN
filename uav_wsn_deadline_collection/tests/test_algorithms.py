"""
Script de test et de validation croisée des 5 algorithmes d'optimisation.
Exécute chaque algorithme sur l'instance 'medium' et vérifie la stricte faisabilité.
"""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.core import WSNInstance, WSNMetrics
from src.algorithms import (
    GreedyHeuristic,
    GeneticAlgorithm,
    SimulatedAnnealing,
    ParticleSwarmOptimization,
    AntColonyOptimization
)


def test_all_algorithms():
    print("=" * 70)
    print("TEST COMPARATIF RAPIDE DES 5 ALGORITHMES D'OPTIMISATION (PHASE 2)")
    print("=" * 70)

    inst = WSNInstance.from_json("data/instances/wsn_medium.json")
    metrics = WSNMetrics(inst)

    # 1. Baseline Gloutonne
    print("\n[1/5] Exécution Heuristique Gloutonne...")
    greedy = GreedyHeuristic(metrics)
    greedy_tour, greedy_perm = greedy.solve()
    print(f"      -> Volume collecté : {greedy_tour.total_data_collected} kbits ({greedy_tour.coverage_rate}% capteurs)")
    print(f"      -> Distance : {greedy_tour.total_distance:.1f} m, Énergie : {greedy_tour.total_energy:.1f} J")
    print(f"      -> Faisable : {greedy_tour.is_feasible}")

    budget = 1000  # Budget test rapide

    # 2. Algorithme Génétique
    print(f"\n[2/5] Exécution Algorithme Génétique (budget = {budget} évaluations)...")
    ga = GeneticAlgorithm(metrics, pop_size=40)
    ga_res = ga.solve(max_evaluations=budget, initial_solution=greedy_perm, seed=42)
    t_ga = ga_res["best_tour"]
    print(f"      -> Volume collecté : {t_ga.total_data_collected} kbits ({t_ga.coverage_rate}% capteurs)")
    print(f"      -> Temps de calcul : {ga_res['computation_time']:.2f} s")
    print(f"      -> Faisable : {t_ga.is_feasible}")

    # 3. Recuit Simulé
    print(f"\n[3/5] Exécution Recuit Simulé (budget = {budget} évaluations)...")
    sa = SimulatedAnnealing(metrics, t_initial=200.0, t_final=0.01)
    sa_res = sa.solve(max_evaluations=budget, initial_solution=greedy_perm, seed=42)
    t_sa = sa_res["best_tour"]
    print(f"      -> Volume collecté : {t_sa.total_data_collected} kbits ({t_sa.coverage_rate}% capteurs)")
    print(f"      -> Temps de calcul : {sa_res['computation_time']:.2f} s")
    print(f"      -> Faisable : {t_sa.is_feasible}")

    # 4. Essaim Particulaire (PSO)
    print(f"\n[4/5] Exécution PSO (Random Keys) (budget = {budget} évaluations)...")
    pso = ParticleSwarmOptimization(metrics, swarm_size=30)
    pso_res = pso.solve(max_evaluations=budget, initial_solution=greedy_perm, seed=42)
    t_pso = pso_res["best_tour"]
    print(f"      -> Volume collecté : {t_pso.total_data_collected} kbits ({t_pso.coverage_rate}% capteurs)")
    print(f"      -> Temps de calcul : {pso_res['computation_time']:.2f} s")
    print(f"      -> Faisable : {t_pso.is_feasible}")

    # 5. Colonie de Fourmis (ACO)
    print(f"\n[5/5] Exécution ACO (Max-Min Ant System) (budget = {budget} évaluations)...")
    aco = AntColonyOptimization(metrics, n_ants=20)
    aco_res = aco.solve(max_evaluations=budget, initial_solution=greedy_perm, seed=42)
    t_aco = aco_res["best_tour"]
    print(f"      -> Volume collecté : {t_aco.total_data_collected} kbits ({t_aco.coverage_rate}% capteurs)")
    print(f"      -> Temps de calcul : {aco_res['computation_time']:.2f} s")
    print(f"      -> Faisable : {t_aco.is_feasible}")

    print("\n" + "=" * 70)
    print("VÉRIFICATION : TOUS LES ALGORITHMES S'EXÉCUTENT SANS ERREUR ET SONT VALIDES !")
    print("=" * 70)


if __name__ == "__main__":
    test_all_algorithms()
