"""
Module export_waypoints.py
Exporte la trajectoire optimale du UAV et la configuration des capteurs
vers des fichiers compatibles avec le simulateur réseau ns-3 :
1. waypoints.txt : points de passage 4D (temps, x, y, z) pour le WaypointMobilityModel de ns-3.
2. sensors_config.csv : positions fixes 3D et fenêtres d'émission pour chaque capteur.
3. simulation_params.json : paramètres globaux pour le script de simulation ns-3.
"""

import os
import json
import numpy as np
from typing import List, Dict, Any
from ..core.wsn_instance import WSNInstance
from ..core.metrics import WSNMetrics
from ..core.decoder import TourResult


def export_tour_to_ns3(
    instance: WSNInstance,
    tour: TourResult,
    output_dir: str = "ns3_sim/data"
) -> Dict[str, str]:
    """
    Exporte la tournée dans le dossier ns3_sim/data.
    Retourne les chemins des fichiers créés.
    """
    os.makedirs(output_dir, exist_ok=True)
    v = instance.v
    h = instance.h  # 20.0 m

    # 1. Génération des waypoints
    # Format: time, x, y, z
    waypoints: List[str] = []

    # Point initial à la station de base (0, 0, h) à t = 0
    waypoints.append(f"0.0000 0.0000 0.0000 {h:.2f}")

    # Pour chaque capteur visité :
    # - Point d'arrivée à t_arrival
    # - Point de départ à t_completion (même position -> vol stationnaire / hovering)
    for node_id in tour.visited_nodes:
        sensor = instance.sensors[node_id - 1]
        t_arr = tour.arrival_times[node_id]
        t_comp = tour.completion_times[node_id]

        waypoints.append(f"{t_arr:.4f} {sensor.x:.4f} {sensor.y:.4f} {h:.2f}")
        waypoints.append(f"{t_comp:.4f} {sensor.x:.4f} {sensor.y:.4f} {h:.2f}")

    # Point final : retour à la base (0, 0, h) à t_mission
    waypoints.append(f"{tour.total_mission_time:.4f} 0.0000 0.0000 {h:.2f}")

    waypoints_path = os.path.join(output_dir, "uav_waypoints.txt")
    with open(waypoints_path, "w", encoding="utf-8") as f:
        f.write("\n".join(waypoints) + "\n")

    # 2. Configuration des capteurs pour ns-3
    # Format: node_id,x,y,z,data_kbits,deadline_s,is_visited,tx_start_s,tx_stop_s
    sensor_lines: List[str] = ["node_id,x,y,z,data_kbits,deadline_s,is_visited,tx_start_s,tx_stop_s"]

    visited_set = set(tour.visited_nodes)
    for s in instance.sensors:
        if s.id in visited_set:
            is_vis = 1
            tx_start = tour.arrival_times[s.id]
            tx_stop = tour.completion_times[s.id]
        else:
            is_vis = 0
            tx_start = -1.0
            tx_stop = -1.0

        line = f"{s.id},{s.x:.2f},{s.y:.2f},0.00,{s.data_volume:.2f},{s.deadline:.2f},{is_vis},{tx_start:.4f},{tx_stop:.4f}"
        sensor_lines.append(line)

    sensors_cfg_path = os.path.join(output_dir, "sensors_config.csv")
    with open(sensors_cfg_path, "w", encoding="utf-8") as f:
        f.write("\n".join(sensor_lines) + "\n")

    # 3. Paramètres globaux
    sim_params = {
        "num_sensors": instance.num_sensors,
        "uav_altitude": h,
        "uav_speed": v,
        "transmission_rate_kbps": instance.R,
        "total_mission_time_s": tour.total_mission_time,
        "total_data_collected_kbits": tour.total_data_collected,
        "visited_sensors_count": len(tour.visited_nodes),
        "waypoints_count": len(waypoints)
    }

    params_path = os.path.join(output_dir, "simulation_params.json")
    with open(params_path, "w", encoding="utf-8") as f:
        json.dump(sim_params, f, indent=2)

    print(f"[OK] Fichiers d'interface ns-3 exportés dans '{output_dir}' :")
    print(f"     - Waypoints : {waypoints_path} ({len(waypoints)} points)")
    print(f"     - Configuration capteurs : {sensors_cfg_path}")
    print(f"     - Paramètres : {params_path}")

    return {
        "waypoints": waypoints_path,
        "sensors": sensors_cfg_path,
        "params": params_path
    }
