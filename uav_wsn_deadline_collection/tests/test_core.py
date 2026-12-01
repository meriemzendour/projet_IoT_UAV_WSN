"""
Script de test unitaire et de validation du socle Core.
Vérifie la génération des instances WSN (serré, moyen, large)
et le bon fonctionnement du décodeur de réparation.
"""

import os
import sys
import numpy as np

# Ajout du dossier parent au PATH pour permettre les imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.core import generate_wsn_instance, WSNMetrics, OrderRepairDecoder, WSNInstance


def test_core_pipeline():
    print("=" * 60)
    print("TEST DU MODULE CORE & DU DÉCODEUR DE RÉPARATION")
    print("=" * 60)

    os.makedirs("data/instances", exist_ok=True)

    scenarios = ["tight", "medium", "wide"]
    instances = {}

    for sc in scenarios:
        inst = generate_wsn_instance(scenario=sc, num_sensors=100, seed=42)
        save_path = f"data/instances/wsn_{sc}.json"
        inst.save_json(save_path)
        print(f"\n[OK] Instance '{sc}' générée et sauvegardée dans '{save_path}'")
        print(f"     - Nombre de capteurs : {inst.num_sensors}")
        print(f"     - Volume total disponible : {inst.total_available_data:.2f} kbits")
        print(f"     - T_max : {inst.T_max} s, E_max : {inst.E_max} J")
        print(f"     - Deadlines min/max : {min(s.deadline for s in inst.sensors):.1f} s / {max(s.deadline for s in inst.sensors):.1f} s")
        instances[sc] = inst

    # Test du décodeur sur le scénario moyen avec 5 permutations aléatoires
    med_inst = instances["medium"]
    metrics = WSNMetrics(med_inst)
    decoder = OrderRepairDecoder(metrics)

    print("\n" + "-" * 60)
    print("Test du décodeur sur le scénario 'medium' (5 permutations aléatoires) :")
    print("-" * 60)

    rng = np.random.default_rng(123)
    all_feasible = True

    for run_i in range(5):
        # Permutation aléatoire de 1 à 100
        perm = rng.permutation(np.arange(1, 101)).tolist()
        result = decoder.decode(perm)

        print(f"Run {run_i + 1} :")
        print(f"  - Capteurs collectés : {len(result.visited_nodes)} / 100 ({result.coverage_rate}%)")
        print(f"  - Volume collecté : {result.total_data_collected} kbits ({result.data_collection_rate}%)")
        print(f"  - Durée mission : {result.total_mission_time:.1f} s (max: {med_inst.T_max} s)")
        print(f"  - Énergie consommée : {result.total_energy:.1f} J (max: {med_inst.E_max} J)")
        print(f"  - Marge temporelle moyenne : {result.mean_time_margin:.1f} s")
        print(f"  - Faisabilité stricte : {'VALIDE' if result.is_feasible else 'INVALIDE'}")

        if not result.is_feasible:
            all_feasible = False

    assert all_feasible, "Erreur : une solution aléatoire décodée viole les contraintes !"
    print("\n" + "=" * 60)
    print("TOUS LES TESTS SONT PASSÉS AVEC SUCCÈS ! LE DÉCODEUR FONCTIONNE PARFAITEMENT.")
    print("=" * 60)


if __name__ == "__main__":
    test_core_pipeline()
