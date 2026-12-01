"""
Module plot_generator.py
Génère l'ensemble des visualisations graphiques de haute qualité pour le rapport :
1. Courbes d'évolution du volume au fil des évaluations (analyse de convergence).
2. Boxplots comparatifs de la distribution du volume collecté sur les 20 runs.
3. Carte 2D de la meilleure trajectoire du UAV avec mise en évidence des capteurs collectés vs ignorés.
4. Diagramme de compromis Énergie vs Volume de données collecté.
"""

import os
import sys
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.cm as cm

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from src.core import WSNInstance, WSNMetrics
from src.algorithms import AntColonyOptimization, GreedyHeuristic


def set_plot_style():
    plt.rcParams.update({
        "font.family": "serif",
        "font.size": 11,
        "axes.labelsize": 12,
        "axes.titlesize": 13,
        "xtick.labelsize": 10,
        "ytick.labelsize": 10,
        "legend.fontsize": 10,
        "figure.titlesize": 14,
        "figure.dpi": 300,
        "axes.grid": True,
        "grid.alpha": 0.3,
        "grid.linestyle": "--"
    })


def plot_convergence(results_dir: str = "results", output_dir: str = "results/plots"):
    """Trace les courbes moyennes de convergence des 4 métaheuristiques."""
    conv_file = os.path.join(results_dir, "convergence_history.json")
    if not os.path.exists(conv_file):
        print(f"[Avertissement] Fichier {conv_file} introuvable.")
        return

    with open(conv_file, "r") as f:
        conv_data = json.load(f)

    scenarios = ["tight", "medium", "wide"]
    fig, axes = plt.subplots(1, 3, figsize=(16, 5), sharey=False)

    colors = {
        "GA": "#1f77b4",
        "SA": "#d62728",
        "PSO": "#2ca02c",
        "ACO": "#ff7f0e"
    }

    for idx, sc in enumerate(scenarios):
        ax = axes[idx]
        if sc in conv_data:
            for algo, curve in conv_data[sc].items():
                x_vals = np.arange(len(curve)) * 20  # Échantillonné tous les 20 pas
                ax.plot(x_vals, curve, label=algo, color=colors.get(algo, "gray"), linewidth=2.0)

        ax.set_title(f"Scénario : {sc.capitalize()}", fontweight="bold")
        ax.set_xlabel("Nombre d'évaluations")
        ax.set_ylabel("Volume collecté (kbits)")
        ax.legend(loc="lower right")

    plt.tight_layout()
    os.makedirs(output_dir, exist_ok=True)
    out_path = os.path.join(output_dir, "convergence_comparison.png")
    plt.savefig(out_path)
    plt.close()
    print(f"[OK] Graphique de convergence sauvegardé dans : {out_path}")


def plot_boxplots(results_dir: str = "results", output_dir: str = "results/plots"):
    """Génère les boxplots de distribution du volume collecté sur les 20 exécutions."""
    csv_file = os.path.join(results_dir, "raw_experiment_results.csv")
    if not os.path.exists(csv_file):
        print(f"[Avertissement] Fichier {csv_file} introuvable.")
        return

    df = pd.read_csv(csv_file)
    # Exclure le glouton pour le boxplot (ou le laisser en référence horizontale)
    df_meta = df[df["algorithm"] != "Greedy"]

    scenarios = ["tight", "medium", "wide"]
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))

    algos = ["GA", "SA", "PSO", "ACO"]
    colors = ["#a1c9f4", "#ff9f9b", "#8de5a1", "#ffbb78"]

    for idx, sc in enumerate(scenarios):
        ax = axes[idx]
        sc_data = df_meta[df_meta["scenario"] == sc]
        greedy_val = df[(df["scenario"] == sc) & (df["algorithm"] == "Greedy")]["volume_collected"].values

        data_to_plot = [sc_data[sc_data["algorithm"] == alg]["volume_collected"].values for alg in algos]

        bp = ax.boxplot(data_to_plot, patch_artist=True, tick_labels=algos, showmeans=True)
        for patch, color in zip(bp["boxes"], colors):
            patch.set_facecolor(color)

        if len(greedy_val) > 0:
            ax.axhline(greedy_val[0], color="red", linestyle="--", linewidth=1.5, label=f"Glouton ({greedy_val[0]:.1f})")

        ax.set_title(f"Distribution — Scénario {sc.capitalize()}", fontweight="bold")
        ax.set_ylabel("Volume collecté (kbits)")
        ax.legend(loc="lower right")

    plt.tight_layout()
    out_path = os.path.join(output_dir, "boxplots_volume_collected.png")
    plt.savefig(out_path)
    plt.close()
    print(f"[OK] Boxplots comparatifs sauvegardés dans : {out_path}")


def plot_uav_trajectory(scenario: str = "medium", output_dir: str = "results/plots"):
    """Trace la trajectoire 2D optimale de l'UAV au-dessus de la zone 1000m x 1000m."""
    inst_path = f"data/instances/wsn_{scenario}.json"
    if not os.path.exists(inst_path):
        return

    instance = WSNInstance.from_json(inst_path)
    metrics = WSNMetrics(instance)

    # Meilleure tournée ACO (même graine/budget que scripts/export_best_for_ns3.py,
    # afin que la figure corresponde exactement à la trajectoire validée sous ns-3)
    greedy = GreedyHeuristic(metrics)
    _, greedy_perm = greedy.solve()
    aco = AntColonyOptimization(metrics, n_ants=20)
    res = aco.solve(max_evaluations=2500, initial_solution=greedy_perm, seed=42)
    best_tour = res["best_tour"]

    fig, ax = plt.subplots(figsize=(9, 9))

    # 1. Tous les capteurs
    all_x = [s.x for s in instance.sensors]
    all_y = [s.y for s in instance.sensors]
    visited_set = set(best_tour.visited_nodes)

    unvisited_x = [s.x for s in instance.sensors if s.id not in visited_set]
    unvisited_y = [s.y for s in instance.sensors if s.id not in visited_set]
    ax.scatter(unvisited_x, unvisited_y, c="#b0bec5", marker="o", s=40, alpha=0.6, label="Capteurs non collectés")

    # 2. Capteurs collectés (colorés selon la marge temporelle delta_i - Ci)
    vis_x = [instance.sensors[node_id - 1].x for node_id in best_tour.visited_nodes]
    vis_y = [instance.sensors[node_id - 1].y for node_id in best_tour.visited_nodes]
    margins = [best_tour.time_margins[node_id] for node_id in best_tour.visited_nodes]

    scatter = ax.scatter(
        vis_x, vis_y,
        c=margins,
        cmap="viridis",
        marker="o",
        s=90,
        edgecolors="black",
        zorder=5,
        label="Capteurs collectés à temps"
    )
    cbar = plt.colorbar(scatter, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label("Marge temporelle $\\delta_i - C_i$ (secondes)")

    # 3. Trajectoire de vol de l'UAV
    path_coords = [metrics.coords[node_id] for node_id in best_tour.full_path]
    path_coords = np.array(path_coords)
    ax.plot(path_coords[:, 0], path_coords[:, 1], color="#2b5c8f", linestyle="-", linewidth=1.8, alpha=0.8, zorder=3)

    # Flèches d'orientation sur quelques segments
    for idx in range(0, len(path_coords) - 1, 3):
        p0 = path_coords[idx]
        p1 = path_coords[idx + 1]
        mid = (p0 + p1) / 2
        direction = (p1 - p0)
        norm = np.linalg.norm(direction)
        if norm > 10:
            ax.annotate("", xy=mid + (direction / norm) * 8, xytext=mid,
                        arrowprops=dict(arrowstyle="->", color="#1a237e", lw=1.5), zorder=4)

    # 4. Station de base
    ax.scatter(0, 0, c="red", marker="s", s=150, edgecolors="black", zorder=6, label="Station de Base (0, 0)")

    ax.set_title(f"Tournée Optimale de l'UAV — Scénario {scenario.capitalize()}\n"
                 f"Volume : {best_tour.total_data_collected} kbits ({best_tour.coverage_rate}% collectés) | "
                 f"Énergie : {best_tour.total_energy/1000:.1f} kJ / 70 kJ", fontweight="bold")
    ax.set_xlabel("Coordonnée X (m)")
    ax.set_ylabel("Coordonnée Y (m)")
    ax.set_xlim(-50, 1050)
    ax.set_ylim(-50, 1050)
    ax.legend(loc="upper right", framealpha=0.9)

    out_path = os.path.join(output_dir, f"uav_trajectory_{scenario}.png")
    plt.savefig(out_path)
    plt.close()
    print(f"[OK] Carte de trajectoire sauvegardée dans : {out_path}")


if __name__ == "__main__":
    set_plot_style()
    plot_convergence()
    plot_boxplots()
    plot_uav_trajectory("medium")
