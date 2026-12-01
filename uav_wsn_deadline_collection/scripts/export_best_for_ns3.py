"""
Script d'export de la meilleure solution vers les fichiers de simulation ns-3.
"""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.core import WSNInstance, WSNMetrics
from src.algorithms import AntColonyOptimization, GreedyHeuristic
from src.ns3_interface.export_waypoints import export_tour_to_ns3


def export_best():
    print("=" * 60)
    print("EXPORTATION DE LA TOURNEE OPTIMALE VERS ns-3 (PHASE 4)")
    print("=" * 60)

    scenario = "medium"
    inst = WSNInstance.from_json(f"data/instances/wsn_{scenario}.json")
    metrics = WSNMetrics(inst)

    # Récupération de la meilleure solution via ACO
    print("Recherche de la meilleure tournée via ACO...")
    greedy = GreedyHeuristic(metrics)
    _, greedy_perm = greedy.solve()

    aco = AntColonyOptimization(metrics, n_ants=20)
    res = aco.solve(max_evaluations=2500, initial_solution=greedy_perm, seed=42)
    best_tour = res["best_tour"]

    print(f"Meilleure tournée trouvée :")
    print(f"  - Capteurs collectés : {len(best_tour.visited_nodes)} / 100")
    print(f"  - Volume collecté : {best_tour.total_data_collected} kbits")
    print(f"  - Durée mission : {best_tour.total_mission_time:.2f} s")
    print(f"  - Énergie totale : {best_tour.total_energy:.2f} J")
    print(f"  - Marge temporelle moyenne : {best_tour.mean_time_margin:.2f} s")

    # Exportation vers ns-3
    files = export_tour_to_ns3(inst, best_tour, output_dir="ns3_sim/data")
    print("\nExport ns-3 terminé avec succès !")


if __name__ == "__main__":
    export_best()
