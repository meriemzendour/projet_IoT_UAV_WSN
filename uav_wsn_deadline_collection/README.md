# Deadline-Aware UAV Data Collection in Wireless Sensor Networks

**Projet IoT  Master SDSI (2026 – 2027)**  
**Auteure :** ZENDOUR Meriem  
**Encadrant :** Pr. ZANNOU Abderrahim  
**Établissement :** Faculté des Sciences Appliquées de Nador, Université Mohammed Premier  

---

## Présentation du Projet

Dans les réseaux de capteurs sans fil (WSN), l'utilisation d'un véhicule aérien sans pilote (UAV) comme collecteur mobile permet d'éviter l'épuisement prématuré des batteries des nœuds lié aux transmissions multi-sauts. Dans les applications critiques de surveillance (feux de forêt, alertes industrielles, surveillance sismique), la valeur des données décroît rapidement avec le temps : chaque capteur possède une échéance stricte (δᵢ) au-delà de laquelle l'information devient obsolète.

Ce projet modélise et résout ce problème d'optimisation combinatoire NP-difficile sous la forme d'un **Problème d'Orientation avec Échéances (Orienteering Problem with Deadlines - OPD)** :

* Un UAV part de la station de base (0,0) à une altitude fixe h = 20 m et une vitesse v = 10 m/s, collecte un sous-ensemble parmi N = 100 capteurs fixes (débit applicatif en vol stationnaire R = 50 kbit/s), puis retourne à la base.
* La trajectoire doit respecter simultanément les échéances individuelles (δᵢ), la durée maximale de mission (Tmax) et le budget énergétique maximal embarqué (Emax = 70 kJ, avec e_fly = 10 J/m et e_data = 0.5 J/kbit).
* Cinq approches sont comparées équitablement via un **décodeur de réparation commun (`OrderRepairDecoder`)** garantissant 100 % de solutions admissibles, sur **20 exécutions indépendantes** et un budget fixe de **2 500 évaluations** : **ACO** (MMAS), **GA**, **PSO** (Random Keys), **SA** et une heuristique **Gloutonne (Greedy)** de référence.
* La meilleure trajectoire obtenue par l'ACO sur le scénario moyen est exportée et validée sous le simulateur réseau **ns-3.43** (Wi-Fi IEEE 802.11b Ad-hoc, `WaypointMobilityModel`, UDP, NetAnim et Wireshark).

---

## Organisation du Dépôt

```text
uav_wsn_deadline_collection/
├── environment.yml / requirements.txt   # Environnement Anaconda et dépendances Python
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
│   ├── core/                            # wsn_instance, metrics, decoder (réparation)
│   ├── algorithms/                      # baseline_greedy, ga, sa, pso, aco
│   ├── evaluation/                      # experiment_runner, plot_generator
│   └── ns3_interface/                   # export_waypoints, network_validator, ns3_results
├── scripts/export_best_for_ns3.py       # Export automatisé de la meilleure tournée ACO
├── tests/                               # Tests unitaires (test_core, test_greedy, test_algorithms)
├── results/                             # raw_experiment_results.csv, table2_summary.csv,
│                                        # convergence_history.json, validation_network_vs_analytic.csv, plots/
├── ns3_sim/                             # Dossier à copier dans la VM Ubuntu
│   ├── uav_collection_sim.cc            # Script principal de simulation C++ ns-3.43
│   ├── run_on_ubuntu.sh                 # Script d'automatisation de compilation/exécution
│   ├── README_UBUNTU.md                 # Guide détaillé pour l'environnement Ubuntu / ns-3
│   ├── data/                            # Waypoints, capteurs, paramètres (générés par le notebook 05)
│   └── results/                         # Sorties ns-3 (CSV, XML NetAnim, PCAP) à rapatrier
├── ns3_sim_ubuntu.zip                   # Archive autonome de ns3_sim
└── docs/                                # Proposition, plan de travail, rapport final, guide
```

---

## Utilisation

### A - Windows : Optimisation et Analyse (Anaconda + Jupyter)

```bash
conda env create -f environment.yml
conda activate uav-wsn
cd uav_wsn_deadline_collection
jupyter lab            # Ouvrir notebooks/, exécuter 00 -> 05
```

* Le notebook `03_experimentation_complete.ipynb` relit par défaut les résultats existants (passer `RERUN = True` pour relancer intégralement les 20 exécutions sur les 3 scénarios, durée approximative : 3 à 5 minutes).
* Les modules restent exécutables directement en ligne de commande depuis la racine du projet :

```bash
python src/evaluation/experiment_runner.py
pytest tests/
```

### B - VirtualBox : Validation Réseau (Ubuntu 24.04 LTS + ns-3.43)

1. Exécuter le notebook `05_export_ns3_et_validation.ipynb` sous Windows pour régénérer les fichiers d'entrée dans `ns3_sim/data/`.
2. Copier le dossier `ns3_sim/` (ou extraire `ns3_sim_ubuntu.zip`) dans la machine virtuelle Ubuntu, puis lancer :

```bash
chmod +x run_on_ubuntu.sh && ./run_on_ubuntu.sh
```

*(Le script détecte automatiquement l'installation `ns-3.43` ; en cas de chemin personnalisé, exécuter `./run_on_ubuntu.sh /chemin/vers/ns-3.43`.)*

3. **Visualisation et inspection protocolaire :**
   * **NetAnim (v3.109) :** charger `ns3_sim/results/uav_collection_anim.xml` pour visualiser la trajectoire 4D du drone et la collecte des 44 capteurs.
   * **Wireshark :** ouvrir `ns3_sim/results/uav-wsn-0-0.pcap` pour inspecter l'encapsulation IEEE 802.11b / IPv4 / UDP (port 9, datagrammes de 512 octets émis toutes les ~82 ms).
   * Consulter `ns3_sim/README_UBUNTU.md` pour les détails de configuration.
4. Rapatrier le dossier `ns3_sim/results/` vers Windows, puis exécuter le notebook `06_analyse_resultats_ns3.ipynb` pour comparer les métriques du modèle analytique Python et les mesures ns-3 (et régénérer `docs/report_latex/tables/ns3_comparison.tex`).

---

## Résultats Expérimentaux

### 1. Comparaison des Algorithmes (20 runs, budget de 2 500 évaluations)

Trois régimes de contraintes sont évalués :

* **Tight (Serré) :** δᵢ ∈ [100, 500] s, Tmax = 1000 s
* **Medium (Moyen) :** δᵢ ∈ [100, 1000] s, Tmax = 1000 s
* **Wide (Large) :** δᵢ ∈ [300, 1500] s, Tmax = 1500 s

| Scénario | Algorithme | Volume Collecté (kbits) | Taux (%) | Couverture (%) | Énergie (kJ) | CPU (s) | Gain vs Glouton |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Tight** | Greedy | 8139.35 ± 0.00 | 31.01 % | 23.00 % | 40.94 | 0.01 | — |
| | GA | 8139.77 ± 1.88 | 31.01 % | 23.00 % | 41.07 ± 0.61 | 1.39 | +0.01 % |
| | SA | 8139.35 ± 0.00 | 31.01 % | 23.00 % | 40.94 | 0.76 | 0.00 % |
| | PSO | 8384.50 ± 35.00 | 31.94 % | 24.05 % | 42.97 ± 0.30 | 0.69 | +3.01 % |
| | **ACO** | **8476.28 ± 184.69** | **32.29 %** | **24.95 %** | 42.07 ± 0.74 | 5.41 | **+4.14 %** |
| **Medium** | Greedy | 14598.33 ± 0.00 | 55.61 % | 43.00 % | 69.18 | 0.01 | — |
| | GA / SA | 14598.33 ± 0.00 | 55.61 % | 43.00 % | 68.95–69.18 | 0.83–1.50 | 0.00 % |
| | PSO | 14688.70 ± 32.31 | 55.96 % | 44.15 % | 68.99 ± 0.75 | 0.71 | +0.62 % |
| | **ACO** | **14830.10 ± 105.30** | **56.50 %** | **44.55 %** | 69.52 ± 0.40 | 5.45 | **+1.59 %** |
| **Wide** | Greedy | 17456.64 ± 0.00 | 66.50 % | 51.00 % | 69.93 | 0.01 | — |
| | GA | 17580.00 ± 86.44 | 66.97 % | 51.95 % | 69.09 ± 0.47 | 1.47 | +0.71 % |
| | SA | 17456.64 ± 0.00 | 66.50 % | 51.00 % | 69.83 ± 0.32 | 0.82 | 0.00 % |
| | PSO | 17526.79 ± 62.97 | 66.77 % | 51.80 % | 69.09 ± 0.65 | 0.72 | +0.40 % |
| | **ACO** | **17831.59 ± 206.39** | **67.93 %** | **53.05 %** | 69.59 ± 0.51 | 5.23 | **+2.15 %** |

**Synthèse :** L'**ACO** obtient le meilleur volume moyen dans les trois scénarios avec un gain relatif par rapport au glouton de **+4.14 %** (*tight*), **+1.59 %** (*medium*) et **+2.15 %** (*wide*). La meilleure tournée ACO du scénario *medium* exportée vers ns-3 collecte **44 capteurs** pour un volume théorique de **14 852.58 kbits**, une durée de **919.21 s** et une énergie de **69.64 kJ**.

### 2. Validation Réseau sous ns-3.43 (Scénario Medium)

| Indicateur | Modèle Analytique (Python) | Simulation ns-3.43 (Mesurée) |
| :--- | :---: | :---: |
| **Capteurs collectés** | 44 | 44 |
| **Échéances respectées** | 44 / 44 | 44 / 44 |
| **Volume total reçu (kbits)** | 14 852.58 | 14 934.02 (14 753.79 charge utile) |
| **Écart temporel moyen ΔCᵢ** | Réf. (0) | -0.044 s |
| **Écart temporel max |ΔCᵢ|** | Réf. (0) | 0.081 s |
| **Marge temporelle minimale** | 1.78 s (capteur 96) | 1.78 s (capteur 96) |
| **Débit applicatif moyen par liaison** | 50.00 kbit/s | 50.73 kbit/s |
````[cite: 1, 10, 11, 14, 15, 16, 17, 18, 20, 21, 22, 24, 25]
