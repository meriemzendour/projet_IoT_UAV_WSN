# Optimisation de la collecte de données sensibles au temps dans un WSN à l'aide d'un UAV
**Deadline-Aware UAV Data Collection in Wireless Sensor Networks** - Projet IoT, Master SDSI 2026 – 2027

**Auteure :** ZENDOUR Meriem 
**Encadrant :** Pr. ZANNOU Abderrahim
Faculté des Sciences Appliquées de Nador, Université Mohammed Premier

Un UAV part de la station de base (0,0), collecte un sous-ensemble de 100 capteurs puis revient, en respectant
**échéances individuelles δi**, **durée Tmax** et **énergie ≤ 70 kJ**. Comparaison de **ACO, GA, PSO, SA** et d'un
**glouton** de référence (décodeur de réparation commun, 20 runs, budget égal de 2500 évaluations),
puis validation de la meilleure trajectoire sous **ns-3.43**.

## Organisation
```text
uav_wsn_deadline_collection/
├── environment.yml / requirements.txt   # environnement Anaconda
├── notebooks/                           # Jupyter (Anaconda) : un notebook par étape
│   ├── 00_environnement_et_tests.ipynb
│   ├── 01_instances_et_decodeur.ipynb
│   ├── 02_algorithmes_demo.ipynb
│   ├── 03_experimentation_complete.ipynb
│   ├── 04_visualisation_resultats.ipynb
│   ├── 05_export_ns3_et_validation.ipynb
│   └── 06_analyse_resultats_ns3.ipynb
├── data/instances/                      # wsn_tight / wsn_medium / wsn_wide (.json, graine 42)
├── src/
│   ├── core/            # wsn_instance, metrics, decoder (réparation)
│   ├── algorithms/      # baseline_greedy, ga, sa, pso, aco
│   ├── evaluation/      # experiment_runner, plot_generator
│   └── ns3_interface/   # export_waypoints, network_validator, ns3_results
├── scripts/export_best_for_ns3.py
├── tests/               # test_core, test_greedy, test_algorithms
├── results/             # raw_experiment_results.csv, table2_summary.csv, convergence_history.json,
│                        # validation_network_vs_analytic.csv, plots/
├── ns3_sim/             # À copier dans la VM Ubuntu
│   ├── uav_collection_sim.cc, run_on_ubuntu.sh, README_UBUNTU.md
│   ├── data/            # waypoints, capteurs, paramètres (générés par le notebook 05)
│   └── results/         # sorties ns-3 (CSV, XML NetAnim, PCAP) à rapatrier
├── ns3_sim_ubuntu.zip   # archive autonome de ns3_sim
└── docs/                # proposition, plan de travail, rapport , guide .
                         # 
## Utilisation

### A - Windows : Anaconda + Jupyter
```
conda env create -f environment.yml
conda activate uav-wsn
cd uav_wsn_deadline_collection
jupyter lab            # ouvrir notebooks/, exécuter 00 → 05
```
Le notebook 03 relit les résultats existants (`RERUN = True` pour relancer les 20 runs, ≈ 3–5 min).
Les scripts restent utilisables en ligne de commande depuis la racine : `python src/evaluation/experiment_runner.py`, etc.

### B - VirtualBox : Ubuntu 24.04 + ns-3.43
1. Notebook **05** → régénère `ns3_sim/data/`.
2. Copier `ns3_sim/` dans Ubuntu ; `chmod +x run_on_ubuntu.sh && ./run_on_ubuntu.sh`
   (détecte ns-3.43 automatiquement ; sinon `./run_on_ubuntu.sh /chemin/ns-3.43`).
3. Visualiser : NetAnim (`uav_collection_anim.xml`) et Wireshark (`uav-wsn-0-0.pcap`). Détails : `ns3_sim/README_UBUNTU.md`.
4. Rapatrier `ns3_sim/results/` vers Windows, puis notebook **06** → compare modèle analytique / ns-3 **mesuré**
   et régénère `docs/report_latex/tables/ns3_comparison.tex`.


## Validation ns-3.43 (mesurée)
44 capteurs collectés, 44/44 échéances respectées, volume reçu 14 753.79 kbits (charge utile), écart moyen ΔCi = −0.044 s, marge minimale 1.78 s (capteur 96). Fichiers bruts dans `ns3_sim/results/` (CSV, XML NetAnim, PCAP).

## Résultats principaux (20 runs, scénario medium, μ ± σ)
| Algo | Volume (kbits) | Gain vs glouton | Couverture |
|---|---|---|---|
| Greedy | 14598.33 | — | 43.0 % |
| GA / SA | 14598.33 | 0 % | 43.0 % |
| PSO | 14688.70 ± 32.31 | +0.62 % | 44.15 % |
| **ACO** | **14830.10 ± 105.30** | **+1.59 %** | **44.55 %** |

Gain ACO : +4.14 % (tight), +1.59 % (medium), +2.15 % (wide). Meilleure tournée ACO exportée vers ns-3 :
44 capteurs, 14852.58 kbits, 919.21 s, 69.64 kJ.
