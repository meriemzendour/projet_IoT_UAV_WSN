"""
Module metrics.py
Calculateur des distances, durées, consommations énergétiques et métriques associées.
"""

import numpy as np
from typing import Dict, List, Tuple
from .wsn_instance import WSNInstance, SensorNode


class WSNMetrics:
    """
    Classe utilitaire pré-calculant les matrices de distances et de temps
    pour accélérer les évaluations des métaheuristiques.
    """

    def __init__(self, instance: WSNInstance):
        self.instance = instance
        self.N = instance.num_sensors

        # Coordonnées : index 0 = station de base, index 1..N = capteurs 1..N
        self.coords = np.zeros((self.N + 1, 2), dtype=np.float64)
        self.coords[0] = instance.base_station

        self.data_volumes = np.zeros(self.N + 1, dtype=np.float64)
        self.deadlines = np.zeros(self.N + 1, dtype=np.float64)
        self.t_col = np.zeros(self.N + 1, dtype=np.float64)  # Tcol,i = Di / R

        for sensor in instance.sensors:
            idx = sensor.id
            self.coords[idx] = [sensor.x, sensor.y]
            self.data_volumes[idx] = sensor.data_volume
            self.deadlines[idx] = sensor.deadline
            self.t_col[idx] = sensor.data_volume / instance.R

        # Matrice des distances euclidiennes 2D
        # shape : (N+1, N+1)
        diff = self.coords[:, np.newaxis, :] - self.coords[np.newaxis, :, :]
        self.dist_matrix = np.sqrt(np.sum(diff ** 2, axis=-1))

        # Matrice des temps de vol : dist / v
        self.flight_time_matrix = self.dist_matrix / instance.v

    def distance(self, i: int, j: int) -> float:
        """Distance euclidienne entre nœud i et j."""
        return float(self.dist_matrix[i, j])

    def flight_time(self, i: int, j: int) -> float:
        """Temps de vol (s) entre nœud i et j à vitesse constante v."""
        return float(self.flight_time_matrix[i, j])

    def collection_time(self, node: int) -> float:
        """Temps de collecte Tcol,i = Di / R."""
        return float(self.t_col[node])

    def flight_energy(self, distance: float) -> float:
        """Énergie de vol consommée = e_fly * distance (J)."""
        return float(self.instance.e_fly * distance)

    def collection_energy(self, data_volume: float) -> float:
        """Énergie de collecte consommée = e_data * Di (J)."""
        return float(self.instance.e_data * data_volume)
