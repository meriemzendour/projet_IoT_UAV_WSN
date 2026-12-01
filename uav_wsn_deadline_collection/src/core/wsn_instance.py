"""
Module wsn_instance.py
Définit les structures de données pour les nœuds capteurs et l'instance du réseau WSN.
Génère des instances reproductibles selon les spécifications du projet.
"""

from dataclasses import dataclass, asdict
import json
import numpy as np
from typing import Dict, List, Optional


@dataclass
class SensorNode:
    id: int
    x: float
    y: float
    data_volume: float  # Di en kbits
    deadline: float     # delta_i en secondes


@dataclass
class WSNInstance:
    name: str
    scenario: str           # 'tight', 'medium', 'wide'
    area_size: float        # 1000 m
    base_station: tuple     # (0.0, 0.0)
    sensors: List[SensorNode]
    
    # Paramètres physiques de mission
    T_max: float            # Temps max de mission (s)
    v: float = 10.0         # Vitesse du UAV (m/s)
    R: float = 50.0         # Débit de transmission (kbit/s)
    h: float = 20.0         # Altitude du UAV (m)
    e_fly: float = 10.0     # Énergie de vol (J/m)
    e_data: float = 0.5     # Énergie de collecte (J/kbit)
    E_max: float = 70000.0  # Budget énergétique (J = 70 kJ)

    @property
    def total_available_data(self) -> float:
        return sum(s.data_volume for s in self.sensors)

    @property
    def num_sensors(self) -> int:
        return len(self.sensors)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "scenario": self.scenario,
            "area_size": self.area_size,
            "base_station": list(self.base_station),
            "T_max": self.T_max,
            "v": self.v,
            "R": self.R,
            "h": self.h,
            "e_fly": self.e_fly,
            "e_data": self.e_data,
            "E_max": self.E_max,
            "sensors": [asdict(s) for s in self.sensors]
        }

    def save_json(self, filepath: str) -> None:
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2)

    @classmethod
    def from_json(cls, filepath: str) -> "WSNInstance":
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        sensors = [SensorNode(**s) for s in data["sensors"]]
        return cls(
            name=data["name"],
            scenario=data["scenario"],
            area_size=data["area_size"],
            base_station=tuple(data["base_station"]),
            sensors=sensors,
            T_max=data["T_max"],
            v=data["v"],
            R=data["R"],
            h=data["h"],
            e_fly=data["e_fly"],
            e_data=data["e_data"],
            E_max=data["E_max"]
        )


def generate_wsn_instance(
    scenario: str = "medium",
    num_sensors: int = 100,
    area_size: float = 1000.0,
    seed: int = 42
) -> WSNInstance:
    """
    Génère une instance de réseau WSN conforme aux spécifications :
    - 100 capteurs répartis uniformément dans [0, 1000] x [0, 1000]
    - Station de base à (0, 0)
    - Di dans [50, 500] kbits
    - Deadlines selon le scénario :
        * 'tight' : delta_i dans [100, 500] s, T_max = 1000 s
        * 'medium' : delta_i dans [100, 1000] s, T_max = 1000 s
        * 'wide' : delta_i dans [300, 1500] s, T_max = 1500 s
    """
    rng = np.random.default_rng(seed)

    # Positions uniformes
    x_coords = rng.uniform(0.0, area_size, size=num_sensors)
    y_coords = rng.uniform(0.0, area_size, size=num_sensors)

    # Volumes de données Di dans [50, 500] kbits
    data_volumes = rng.uniform(50.0, 500.0, size=num_sensors)

    # Deadlines et T_max selon scénario
    if scenario == "tight":
        deadlines = rng.uniform(100.0, 500.0, size=num_sensors)
        t_max = 1000.0
    elif scenario == "medium":
        deadlines = rng.uniform(100.0, 1000.0, size=num_sensors)
        t_max = 1000.0
    elif scenario == "wide":
        deadlines = rng.uniform(300.0, 1500.0, size=num_sensors)
        t_max = 1500.0
    else:
        raise ValueError(f"Scénario inconnu : {scenario}. Choisissez parmi 'tight', 'medium', 'wide'.")

    sensors = [
        SensorNode(
            id=i + 1,  # IDs de 1 à N (0 étant réservé à la station de base)
            x=round(float(x_coords[i]), 2),
            y=round(float(y_coords[i]), 2),
            data_volume=round(float(data_volumes[i]), 2),
            deadline=round(float(deadlines[i]), 2)
        )
        for i in range(num_sensors)
    ]

    return WSNInstance(
        name=f"WSN_{scenario.capitalize()}_N{num_sensors}_Seed{seed}",
        scenario=scenario,
        area_size=area_size,
        base_station=(0.0, 0.0),
        sensors=sensors,
        T_max=t_max,
        v=10.0,
        R=50.0,
        h=20.0,
        e_fly=10.0,
        e_data=0.5,
        E_max=70000.0
    )
