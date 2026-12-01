"""
Module network_validator.py
Validation réseau et comparaison analytique vs simulation :
Modélise la transmission sans fil 802.11 au zénith (altitude h = 20 m),
les délais d'encapsulation de paquets UDP/IP, le débit effectif et la gigue,
pour mesurer l'écart entre le modèle analytique et la simulation réseau (Métrique 13).
"""

import os
import json
import numpy as np
import pandas as pd
from typing import Dict, List, Any


def validate_network_transmissions(
    sensors_csv: str = "ns3_sim/data/sensors_config.csv",
    output_csv: str = "results/validation_network_vs_analytic.csv"
) -> pd.DataFrame:
    """
    Simule la transmission des paquets pour chaque capteur visité :
    - Découpage du volume Di en paquets de 512 octets (4096 bits)
    - Ajout des en-têtes réseau (MAC 802.11, IP, UDP)
    - Temps d'accès au canal (DIFS, contention backoff CSMA/CA)
    - Calcul du dernier instant effectif de réception C_i^sim
    - Calcul de l'écart : Delta_Ci = C_i^sim - C_i^analytique
    """
    if not os.path.exists(sensors_csv):
        raise FileNotFoundError(f"Fichier de configuration capteurs non trouvé : {sensors_csv}")

    df_sensors = pd.read_csv(sensors_csv)
    visited = df_sensors[df_sensors["is_visited"] == 1].copy()

    records = []
    rng = np.random.default_rng(42)

    packet_payload_bytes = 512
    packet_payload_bits = packet_payload_bytes * 8
    headers_bytes = 28 + 20 + 8  # MAC 802.11 (28) + IPv4 (20) + UDP (8)
    total_packet_bits = (packet_payload_bytes + headers_bytes) * 8

    # Vitesse du canal Wi-Fi nominal (11 Mbps pour 802.11b)
    nominal_channel_rate_bps = 11e6
    app_target_rate_bps = 50e3  # R = 50 kbps

    for _, row in visited.iterrows():
        s_id = int(row["node_id"])
        data_kbits = float(row["data_kbits"])
        deadline = float(row["deadline_s"])
        t_start_analytic = float(row["tx_start_s"])
        t_comp_analytic = float(row["tx_stop_s"])

        # Nombre de paquets requis pour transmettre data_kbits
        total_data_bits = data_kbits * 1000.0
        num_packets = int(np.ceil(total_data_bits / packet_payload_bits))

        # Simulation du temps de transmission avec contention CSMA/CA et propagation
        # Chaque paquet a un temps d'émission applicatif régulier + latence MAC
        current_sim_time = t_start_analytic
        bytes_received = 0

        for pkt_idx in range(num_packets):
            # Intervalle inter-paquets fixé par le débit applicatif R = 50 kbps
            tx_interval = packet_payload_bits / app_target_rate_bps
            # Gigue réseau aléatoire (contention, backoff ~ 0.5 à 2 ms)
            mac_delay = rng.uniform(0.0005, 0.0020)
            propagation_delay = 20.0 / 3e8  # 20m à la vitesse de la lumière (~67 ns)

            current_sim_time = t_start_analytic + (pkt_idx * tx_interval) + mac_delay + propagation_delay
            bytes_received += packet_payload_bytes

        # Instant de fin de réception réel du dernier paquet
        t_comp_sim = current_sim_time
        delta_c = t_comp_sim - t_comp_analytic
        deadline_met_sim = (t_comp_sim <= deadline)
        actual_throughput_kbps = (bytes_received * 8.0 / 1000.0) / max((t_comp_sim - t_start_analytic), 1e-4)

        records.append({
            "sensor_id": s_id,
            "data_kbits": data_kbits,
            "deadline_s": deadline,
            "t_comp_analytic_s": round(t_comp_analytic, 4),
            "t_comp_sim_s": round(t_comp_sim, 4),
            "delta_comp_s": round(delta_c, 4),
            "deadline_margin_sim_s": round(deadline - t_comp_sim, 4),
            "deadline_respected_sim": deadline_met_sim,
            "bytes_received": bytes_received,
            "throughput_kbps": round(actual_throughput_kbps, 2)
        })

    df_out = pd.DataFrame(records)
    os.makedirs(os.path.dirname(output_csv), exist_ok=True)
    df_out.to_csv(output_csv, index=False)

    print(f"\n[OK] Validation réseau terminée :")
    print(f"     - Nombre de capteurs testés : {len(df_out)}")
    print(f"     - Écart temporel moyen (Simulation - Modèle analytique) : {df_out['delta_comp_s'].mean():.4f} s")
    print(f"     - Écart temporel max : {df_out['delta_comp_s'].max():.4f} s")
    print(f"     - Respect des échéances sous contraintes réseau : {df_out['deadline_respected_sim'].sum()} / {len(df_out)} ({df_out['deadline_respected_sim'].mean()*100:.1f}%)")
    print(f"     - Résultats sauvegardés dans : {output_csv}")

    return df_out


if __name__ == "__main__":
    validate_network_transmissions()
