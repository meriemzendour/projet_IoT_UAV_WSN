"""
Module baseline_greedy.py
Implémentation de l'heuristique gloutonne de référence :
Sélectionne itérativement le capteur réalisable offrant le meilleur rapport volume/coût.
"""

from typing import List, Tuple
import numpy as np
from ..core.metrics import WSNMetrics
from ..core.decoder import TourResult, OrderRepairDecoder


class GreedyHeuristic:
    """
    Heuristique gloutonne de référence (Baseline).
    À chaque étape, depuis la position actuelle de l'UAV, on examine tous les capteurs
    non encore collectés. On choisit celui qui est admissible (deadline, temps max, énergie max)
    et qui maximise le ratio Volume / Distance (ou coût incrémental).
    """

    def __init__(self, metrics: WSNMetrics):
        self.metrics = metrics
        self.instance = metrics.instance
        self.decoder = OrderRepairDecoder(metrics)

    def solve(self, cost_type: str = "distance") -> Tuple[TourResult, List[int]]:
        """
        Exécute la sélection gloutonne pas à pas.
        Retourne :
          - le TourResult final
          - la permutation complète (les capteurs choisis en premier, suivis des autres)
        """
        unvisited = set(range(1, self.instance.num_sensors + 1))
        chosen_order: List[int] = []

        curr_node = 0
        curr_time = 0.0
        curr_distance = 0.0
        curr_data = 0.0

        v = self.instance.v
        T_max = self.instance.T_max
        E_max = self.instance.E_max
        e_fly = self.instance.e_fly
        e_data = self.instance.e_data

        while unvisited:
            best_cand = None
            best_ratio = -1.0

            for cand in unvisited:
                dist = self.metrics.distance(curr_node, cand)
                dist_to_base = self.metrics.distance(cand, 0)
                flight_time = dist / v
                t_col = self.metrics.collection_time(cand)
                data_vol = self.metrics.data_volumes[cand]
                dl = self.metrics.deadlines[cand]

                arr_time = curr_time + flight_time
                comp_time = arr_time + t_col

                # Vérification des 3 contraintes
                if comp_time > dl:
                    continue
                if comp_time + (dist_to_base / v) > T_max:
                    continue
                new_dist = curr_distance + dist
                new_data = curr_data + data_vol
                energy_needed = e_fly * (new_dist + dist_to_base) + e_data * new_data
                if energy_needed > E_max:
                    continue

                # Calcul du ratio bénéfice / coût
                if cost_type == "distance":
                    cost = max(dist, 1.0)
                elif cost_type == "time":
                    cost = flight_time + t_col
                else:
                    cost = e_fly * dist + e_data * data_vol

                ratio = data_vol / cost

                if ratio > best_ratio:
                    best_ratio = ratio
                    best_cand = cand

            if best_cand is None:
                # Aucun capteur supplémentaire ne peut être collecté de manière admissible
                break

            # Ajouter le meilleur capteur
            dist = self.metrics.distance(curr_node, best_cand)
            flight_time = dist / v
            t_col = self.metrics.collection_time(best_cand)

            curr_distance += dist
            curr_data += self.metrics.data_volumes[best_cand]
            curr_time = curr_time + flight_time + t_col
            curr_node = best_cand

            chosen_order.append(best_cand)
            unvisited.remove(best_cand)

        # Compléter avec les capteurs non choisis pour former une permutation complète de taille N
        full_permutation = chosen_order + list(unvisited)

        # Décodage via le décodeur officiel pour garantir la cohérence absolue des métriques
        tour_result = self.decoder.decode(full_permutation)
        return tour_result, full_permutation
