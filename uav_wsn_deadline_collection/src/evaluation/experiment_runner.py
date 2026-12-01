"""
Module experiment_runner.py
Exécute le protocole expérimental complet défini dans le projet de recherche :
- 3 scénarios (tight, medium, wide)
- 5 algorithmes (Greedy, GA, SA, PSO, ACO)
- 20 exécutions indépendantes par métaheuristique (graines aléatoires différentes)
- Même budget d'évaluations de la fonction objectif
- Calcul rigoureux de toutes les métriques de la Table 2 du document
- Sauvegarde des résultats en CSV et JSON pour le rapport LaTeX
"""

import os
import sys
import time
import json
import numpy as np
import pandas as pd
from typing import Dict, List, Any

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from src.core import WSNInstance, WSNMetrics, TourResult
from src.algorithms import (
    GreedyHeuristic,
    GeneticAlgorithm,
    SimulatedAnnealing,
    ParticleSwarmOptimization,
    AntColonyOptimization
)


def compute_stagnation_iters(convergence_history: List[float], k_window: int = 500) -> int:
    """
    Calcule le nombre d'évaluations avant que la solution cesse de s'améliorer
    pendant k itérations consécutives (ou l'index de la dernière amélioration).
    """
    best_val = convergence_history[0]
    last_improvement = 0
    for idx, val in enumerate(convergence_history):
        if val > best_val + 1e-4:
            best_val = val
            last_improvement = idx
    return last_improvement


class ExperimentRunner:
    def __init__(
        self,
        instances_dir: str = "data/instances",
        output_dir: str = "results",
        n_runs: int = 20,
        eval_budget: int = 4000
    ):
        self.instances_dir = instances_dir
        self.output_dir = output_dir
        self.n_runs = n_runs
        self.eval_budget = eval_budget
        os.makedirs(output_dir, exist_ok=True)

    def run_all(self, scenarios: List[str] = ["tight", "medium", "wide"]) -> pd.DataFrame:
        all_records = []
        convergence_dict = {}

        for scenario in scenarios:
            inst_path = os.path.join(self.instances_dir, f"wsn_{scenario}.json")
            instance = WSNInstance.from_json(inst_path)
            metrics = WSNMetrics(instance)
            convergence_dict[scenario] = {}

            print("\n" + "=" * 70)
            print(f"EXPÉRIMENTATIONS SUR LE SCÉNARIO : {scenario.upper()}")
            print("=" * 70)

            # 1. Baseline Gloutonne (déterministe, 1 seul run nécessaire)
            print("  -> Exécution Baseline Gloutonne...")
            greedy = GreedyHeuristic(metrics)
            start_t = time.perf_counter()
            greedy_tour, greedy_perm = greedy.solve()
            greedy_time = time.perf_counter() - start_t
            d_ref = greedy_tour.total_data_collected

            record_greedy = {
                "scenario": scenario,
                "algorithm": "Greedy",
                "run_id": 0,
                "volume_collected": greedy_tour.total_data_collected,
                "collection_rate": greedy_tour.data_collection_rate,
                "coverage_rate": greedy_tour.coverage_rate,
                "mean_margin": greedy_tour.mean_time_margin,
                "distance": greedy_tour.total_distance,
                "energy": greedy_tour.total_energy,
                "mission_time": greedy_tour.total_mission_time,
                "cpu_time": greedy_time,
                "convergence_rate": 0.0,
                "stagnation_iters": 0,
                "relative_gain": 0.0,
                "is_feasible": greedy_tour.is_feasible
            }
            all_records.append(record_greedy)

            # Métaheuristiques
            meta_algos = {
                "GA": lambda m: GeneticAlgorithm(m, pop_size=40),
                "SA": lambda m: SimulatedAnnealing(m, t_initial=300.0, t_final=0.01),
                "PSO": lambda m: ParticleSwarmOptimization(m, swarm_size=30),
                "ACO": lambda m: AntColonyOptimization(m, n_ants=20)
            }

            for algo_name, algo_factory in meta_algos.items():
                print(f"  -> Exécution de {algo_name} ({self.n_runs} runs de {self.eval_budget} évaluations)...")
                algo_conv_histories = []

                for run_i in range(self.n_runs):
                    seed = 1000 + run_i * 37
                    optimizer = algo_factory(metrics)

                    # Initialisation avec graine fixée pour reproductibilité
                    res = optimizer.solve(
                        max_evaluations=self.eval_budget,
                        initial_solution=greedy_perm,  # Initialisation seeded par la gloutonne
                        seed=seed
                    )

                    tour: TourResult = res["best_tour"]
                    conv = res["convergence_history"]
                    algo_conv_histories.append(conv)

                    d_debut = conv[0]
                    d_fin = conv[-1]
                    conv_rate = ((d_fin - d_debut) / max(d_fin, 1e-6)) * 100.0
                    stag_iters = compute_stagnation_iters(conv)
                    rel_gain = ((tour.total_data_collected - d_ref) / max(d_ref, 1e-6)) * 100.0

                    rec = {
                        "scenario": scenario,
                        "algorithm": algo_name,
                        "run_id": run_i + 1,
                        "volume_collected": tour.total_data_collected,
                        "collection_rate": tour.data_collection_rate,
                        "coverage_rate": tour.coverage_rate,
                        "mean_margin": tour.mean_time_margin,
                        "distance": tour.total_distance,
                        "energy": tour.total_energy,
                        "mission_time": tour.total_mission_time,
                        "cpu_time": res["computation_time"],
                        "convergence_rate": conv_rate,
                        "stagnation_iters": stag_iters,
                        "relative_gain": rel_gain,
                        "is_feasible": tour.is_feasible
                    }
                    all_records.append(rec)

                # Moyenne des courbes de convergence
                mean_conv = np.mean(algo_conv_histories, axis=0).tolist()
                convergence_dict[scenario][algo_name] = mean_conv

        df_raw = pd.DataFrame(all_records)
        raw_csv_path = os.path.join(self.output_dir, "raw_experiment_results.csv")
        df_raw.to_csv(raw_csv_path, index=False)
        print(f"\n[OK] Résultats bruts sauvegardés dans : {raw_csv_path}")

        # Sauvegarde des historiques de convergence (échantillonnés tous les 20 pas pour alléger)
        sampled_conv = {}
        for sc in convergence_dict:
            sampled_conv[sc] = {}
            for alg, h in convergence_dict[sc].items():
                sampled_conv[sc][alg] = h[::20]
        with open(os.path.join(self.output_dir, "convergence_history.json"), "w") as f:
            json.dump(sampled_conv, f, indent=2)

        # Génération du tableau récapitulatif agrégé (Table 2 du document)
        summary = self._generate_table_2_summary(df_raw)
        summary_csv_path = os.path.join(self.output_dir, "table2_summary.csv")
        summary.to_csv(summary_csv_path)
        print(f"[OK] Tableau récapitulatif (Table 2) sauvegardé dans : {summary_csv_path}")

        return df_raw

    def _generate_table_2_summary(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calcule Moyenne +/- Écart-type pour chaque métrique par scénario et par algorithme."""
        metrics_to_agg = [
            "volume_collected",
            "collection_rate",
            "coverage_rate",
            "mean_margin",
            "distance",
            "energy",
            "mission_time",
            "cpu_time",
            "convergence_rate",
            "stagnation_iters",
            "relative_gain"
        ]

        grouped = df.groupby(["scenario", "algorithm"])
        agg_mean = grouped[metrics_to_agg].mean()
        agg_std = grouped[metrics_to_agg].std().fillna(0.0)

        # Mise en forme "Moyenne +/- Std"
        formatted = pd.DataFrame(index=agg_mean.index)
        for col in metrics_to_agg:
            formatted[f"{col}_mean"] = agg_mean[col].round(2)
            formatted[f"{col}_std"] = agg_std[col].round(2)
            formatted[col] = agg_mean[col].round(2).astype(str) + " ± " + agg_std[col].round(2).astype(str)

        return formatted


if __name__ == "__main__":
    # Exécution avec 20 runs par méthode et budget équitable de 2500 évaluations
    runner = ExperimentRunner(n_runs=20, eval_budget=2500)
    df = runner.run_all()
