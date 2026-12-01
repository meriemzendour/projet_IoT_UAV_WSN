"""
Module ns3_results.py
Compare le modèle analytique Python aux résultats réseau et génère le tableau LaTeX du rapport.

Deux sources possibles (choisies automatiquement) :
  1. ns3_sim/results/uav_sim_results.csv  -> mesures RÉELLES de la simulation ns-3.43 (Ubuntu)
  2. results/validation_network_vs_analytic.csv -> pré-validation par le modèle réseau Python
     (network_validator.py) : utilisée tant que la simulation ns-3 n'a pas été exécutée.
"""
import os
import pandas as pd

# FlowMonitor compte les octets au niveau IP : paquet UDP de 512 octets utiles + 28 octets (IP 20 + UDP 8).
# On ramène donc les mesures ns-3 à la charge utile pour les comparer au modèle analytique (kbits de données).
PAYLOAD_BYTES, IP_UDP_HEADER = 512, 28
PAYLOAD_RATIO = PAYLOAD_BYTES / (PAYLOAD_BYTES + IP_UDP_HEADER)

NS3_CSV = "ns3_sim/results/uav_sim_results.csv"
PY_CSV = "results/validation_network_vs_analytic.csv"
SENSORS_CSV = "ns3_sim/data/sensors_config.csv"
TABLE_TEX = "docs/report_latex/tables/ns3_comparison.tex"


def load_comparison():
    """Retourne (DataFrame normalisé, nom de la source)."""
    sensors = pd.read_csv(SENSORS_CSV)
    vis = sensors[sensors["is_visited"] == 1].rename(columns={"node_id": "sensor_id"})
    if os.path.exists(NS3_CSV):
        r = pd.read_csv(NS3_CSV)
        r["deadline_respected"] = r["deadline_respected"].astype(str).str.upper().isin(["OUI", "YES", "TRUE"])
        df = vis[["sensor_id", "data_kbits", "deadline_s", "tx_stop_s"]].merge(
            r[["sensor_id", "rx_bytes", "last_rx_s", "deadline_respected", "throughput_kbps"]],
            on="sensor_id", how="left")
        df["rx_kbits"] = df["rx_bytes"].fillna(0) * PAYLOAD_RATIO * 8 / 1000.0
        df["throughput_kbps"] = df["throughput_kbps"] * PAYLOAD_RATIO   # débit applicatif (hors en-têtes IP/UDP)
        df["delta_s"] = df["last_rx_s"] - df["tx_stop_s"]
        return df, "ns-3.43"
    r = pd.read_csv(PY_CSV)
    df = pd.DataFrame({
        "sensor_id": r["sensor_id"], "data_kbits": r["data_kbits"], "deadline_s": r["deadline_s"],
        "tx_stop_s": r["t_comp_analytic_s"], "last_rx_s": r["t_comp_sim_s"],
        "rx_kbits": r["bytes_received"] * 8 / 1000.0, "delta_s": r["delta_comp_s"],
        "deadline_respected": r["deadline_respected_sim"].astype(bool),
        "throughput_kbps": r["throughput_kbps"]})
    return df, "modèle réseau Python"


def build_latex_table(df, source, out_path=TABLE_TEX):
    n = len(df)
    ok = int(df["deadline_respected"].sum())
    col = "Simulation ns-3.43 (Ubuntu)" if source == "ns-3.43" else "Modèle réseau Python (pré-validation)"
    rows = [
        ("Nombre de capteurs collectés", f"${n}$", f"${int(df['rx_kbits'].gt(0).sum())}$"),
        ("Volume total reçu (kbits)", f"${df['data_kbits'].sum():,.2f}$".replace(",", "\\,"),
         f"${df['rx_kbits'].sum():,.2f}$".replace(",", "\\,")),
        ("Écart moyen $\\Delta C_i$ (s)", "Réf. ($0$)", f"${df['delta_s'].mean():.4f}$"),
        ("Écart $\\Delta C_i$ maximal en valeur absolue (s)", "Réf. ($0$)", f"${df['delta_s'].abs().max():.4f}$"),
        ("Débit applicatif moyen par liaison (kbit/s)", "$50.00$", f"${df['throughput_kbps'].mean():.2f}$"),
        ("\\textbf{Échéances respectées}", f"$\\mathbf{{{n}/{n}}}$", f"$\\mathbf{{{ok}/{n}}}$"),
    ]
    body = " \\\\\n".join(" & ".join(r) for r in rows)
    tex = (f"% Généré automatiquement (source : {source}) - ne pas modifier à la main\n"
           "\\begin{table}[htbp]\n\\centering\n"
           f"\\caption{{Modèle analytique Python vs {col}}}\n\\label{{tab:ns3_comparison}}\n"
           "\\begin{tabularx}{\\textwidth}{lXX}\n\\toprule\n"
           f"\\textbf{{Indicateur}} & \\textbf{{Modèle analytique (Python)}} & \\textbf{{{col}}} \\\\\n\\midrule\n"
           f"{body} \\\\\n\\bottomrule\n\\end{{tabularx}}\n\\end{{table}}\n")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(tex)
    return out_path


if __name__ == "__main__":
    d, s = load_comparison()
    print(f"Source : {s} | {len(d)} capteurs | écart moyen {d['delta_s'].mean():.4f} s | "
          f"échéances {int(d['deadline_respected'].sum())}/{len(d)}")
    print("Tableau LaTeX :", build_latex_table(d, s))
