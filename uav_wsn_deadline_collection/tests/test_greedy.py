"""
Test de l'heuristique gloutonne sur les 3 scénarios.
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.core import WSNInstance, WSNMetrics
from src.algorithms.baseline_greedy import GreedyHeuristic

def test_greedy():
    scenarios = ["tight", "medium", "wide"]
    print("=" * 65)
    print("RÉSULTATS DE L'HEURISTIQUE GLOUTONNE (BASELINE)")
    print("=" * 65)
    for sc in scenarios:
        inst = WSNInstance.from_json(f"data/instances/wsn_{sc}.json")
        metrics = WSNMetrics(inst)
        greedy = GreedyHeuristic(metrics)
        result, perm = greedy.solve()

        print(f"\nScénario [{sc.upper()}]:")
        print(f"  - Capteurs collectés : {len(result.visited_nodes)} / {inst.num_sensors} ({result.coverage_rate}%)")
        print(f"  - Volume collecté : {result.total_data_collected:.2f} kbits ({result.data_collection_rate:.2f}%)")
        print(f"  - Distance totale : {result.total_distance:.2f} m")
        print(f"  - Durée mission : {result.total_mission_time:.2f} s / {inst.T_max} s")
        print(f"  - Énergie totale : {result.total_energy:.2f} J / {inst.E_max} J")
        print(f"  - Marge temporelle moy. : {result.mean_time_margin:.2f} s")
        print(f"  - Faisable : {result.is_feasible}")

if __name__ == "__main__":
    test_greedy()
