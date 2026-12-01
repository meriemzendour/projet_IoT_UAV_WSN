"""
Module decoder.py
Décodeur de réparation commun pour transformer une permutation de capteurs
en une tournée admissible respectant strictement les deadlines, le temps de mission
et le budget énergétique du UAV.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional
import numpy as np
from .wsn_instance import WSNInstance
from .metrics import WSNMetrics


@dataclass
class TourResult:
    """Résultat détaillé de l'évaluation d'une tournée décodée."""
    visited_nodes: List[int]                     # Liste ordonnée des capteurs collectés [pi_1, ..., pi_k]
    full_path: List[int]                         # Chemin complet [0, pi_1, ..., pi_k, 0]
    arrival_times: Dict[int, float]              # Instants d'arrivée t_i
    completion_times: Dict[int, float]           # Instants de fin de collecte C_i
    deadlines: Dict[int, float]                  # Deadlines delta_i
    time_margins: Dict[int, float]               # Marge delta_i - C_i (>= 0 pour être faisable)
    
    total_data_collected: float                  # Somme Di * zi (kbits)
    total_distance: float                        # Longueur totale L (m)
    total_flight_time: float                     # Temps passé en vol (s)
    total_collection_time: float                 # Temps passé en survol/collecte (s)
    total_mission_time: float                    # Durée totale T_mission = C_pi_k + d(pi_k, 0)/v
    total_energy: float                          # Énergie totale Etot = efly*L + edata*Dcollecte (J)
    
    is_feasible: bool                            # True si toutes les contraintes sont respectées
    coverage_rate: float                         # |S| / N * 100 (%)
    data_collection_rate: float                  # D_collecte / D_total * 100 (%)
    mean_time_margin: float                      # Moyenne de (delta_i - C_i) sur les capteurs collectés


class OrderRepairDecoder:
    """
    Décodeur commun partagé par toutes les métaheuristiques.
    Parcourt une permutation de capteurs et n'insère un capteur que si sa collecte
    et le retour garanti à la base (0, 0) respectent les 3 contraintes :
      1. Ci <= delta_i (deadline du capteur)
      2. Tmission <= Tmax (durée de mission)
      3. Etot <= Emax (budget énergétique)
    """

    def __init__(self, metrics: WSNMetrics):
        self.metrics = metrics
        self.instance = metrics.instance

    def decode(self, permutation: List[int]) -> TourResult:
        """
        Décode une permutation de capteurs en une tournée faisable.
        permutation : liste ou tableau 1D d'indices de capteurs dans {1, ..., N}
        """
        curr_node = 0
        curr_time = 0.0
        curr_distance = 0.0
        curr_data = 0.0
        curr_collection_time = 0.0
        curr_flight_time = 0.0

        visited_nodes: List[int] = []
        arrival_times: Dict[int, float] = {}
        completion_times: Dict[int, float] = {}
        deadlines: Dict[int, float] = {}
        margins: Dict[int, float] = {}

        v = self.instance.v
        T_max = self.instance.T_max
        E_max = self.instance.E_max
        e_fly = self.instance.e_fly
        e_data = self.instance.e_data

        for cand in permutation:
            cand = int(cand)
            if cand == 0:
                continue

            dist_to_cand = self.metrics.distance(curr_node, cand)
            dist_cand_to_base = self.metrics.distance(cand, 0)
            flight_time_to_cand = dist_to_cand / v
            t_col_cand = self.metrics.collection_time(cand)
            d_cand = self.metrics.data_volumes[cand]
            deadline_cand = self.metrics.deadlines[cand]

            # 1. Instant d'arrivée et fin de collecte prévus
            arr_cand = curr_time + flight_time_to_cand
            comp_cand = arr_cand + t_col_cand

            # Contrainte 1 : Deadline respectée ?
            if comp_cand > deadline_cand:
                continue

            # Contrainte 2 : Retour à la base possible avant T_max ?
            ret_flight_time = dist_cand_to_base / v
            mission_time_cand = comp_cand + ret_flight_time
            if mission_time_cand > T_max:
                continue

            # Contrainte 3 : Énergie totale respectée en incluant le retour à la base ?
            new_distance = curr_distance + dist_to_cand
            new_data = curr_data + d_cand
            energy_if_accepted = (
                e_fly * (new_distance + dist_cand_to_base)
                + e_data * new_data
            )
            if energy_if_accepted > E_max:
                continue

            # Tout est valide -> Le capteur est collecté !
            visited_nodes.append(cand)
            arrival_times[cand] = arr_cand
            completion_times[cand] = comp_cand
            deadlines[cand] = deadline_cand
            margins[cand] = deadline_cand - comp_cand

            curr_node = cand
            curr_time = comp_cand
            curr_distance = new_distance
            curr_data = new_data
            curr_collection_time += t_col_cand
            curr_flight_time += flight_time_to_cand

        # Retour final à la station de base (0, 0)
        final_dist_to_base = self.metrics.distance(curr_node, 0)
        final_flight_time = final_dist_to_base / v
        total_distance = curr_distance + final_dist_to_base
        total_flight_time = curr_flight_time + final_flight_time
        total_mission_time = curr_time + final_flight_time
        total_energy = e_fly * total_distance + e_data * curr_data

        full_path = [0] + visited_nodes + [0]
        mean_margin = float(np.mean(list(margins.values()))) if margins else 0.0
        coverage_rate = (len(visited_nodes) / self.instance.num_sensors) * 100.0
        data_rate = (curr_data / self.instance.total_available_data) * 100.0 if self.instance.total_available_data > 0 else 0.0

        # Vérification formelle d'admissibilité
        is_feasible = (
            total_mission_time <= T_max + 1e-6
            and total_energy <= E_max + 1e-6
            and all(comp <= dl + 1e-6 for comp, dl in zip(completion_times.values(), deadlines.values()))
        )

        return TourResult(
            visited_nodes=visited_nodes,
            full_path=full_path,
            arrival_times=arrival_times,
            completion_times=completion_times,
            deadlines=deadlines,
            time_margins=margins,
            total_data_collected=round(curr_data, 2),
            total_distance=round(total_distance, 2),
            total_flight_time=round(total_flight_time, 2),
            total_collection_time=round(curr_collection_time, 2),
            total_mission_time=round(total_mission_time, 2),
            total_energy=round(total_energy, 2),
            is_feasible=is_feasible,
            coverage_rate=round(coverage_rate, 2),
            data_collection_rate=round(data_rate, 2),
            mean_time_margin=round(mean_margin, 2)
        )
