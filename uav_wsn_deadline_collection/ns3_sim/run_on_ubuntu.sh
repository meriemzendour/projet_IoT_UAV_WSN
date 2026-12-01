#!/bin/bash
# ==============================================================================
# Lancement de la simulation ns-3.43 sous Ubuntu 24.04 (VirtualBox)
# Usage : ./run_on_ubuntu.sh [chemin/vers/ns-3.43]
# Sans argument, ns-3.43 est recherché automatiquement dans $HOME.
# ==============================================================================
set -e
CURRENT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

NS3_DIR="${1:-$HOME/ns-allinone-3.43/ns-3.43}"
if [ ! -d "$NS3_DIR" ]; then
    echo "[INFO] $NS3_DIR introuvable, recherche dans $HOME ..."
    NS3_DIR=$(find "$HOME" -maxdepth 3 -type d -name "ns-3.43" 2>/dev/null | head -n 1)
fi
if [ -z "$NS3_DIR" ] || [ ! -d "$NS3_DIR" ]; then
    echo "[ERREUR] ns-3.43 introuvable. Passez son chemin en argument :"
    echo "         ./run_on_ubuntu.sh /chemin/vers/ns-3.43"
    exit 1
fi
NETANIM_DIR="$(dirname "$NS3_DIR")/netanim-3.109"
RESULTS_DIR="$CURRENT_DIR/results"
mkdir -p "$RESULTS_DIR"

echo "[1/4] ns-3 détecté : $NS3_DIR"
echo "[2/4] Copie du script C++ et des données dans scratch/ ..."
mkdir -p "$NS3_DIR/scratch/data"
cp "$CURRENT_DIR/uav_collection_sim.cc" "$NS3_DIR/scratch/"
# tr -d '\r' : protège contre les fins de ligne Windows (CRLF) après copie depuis l'hôte
tr -d '\r' < "$CURRENT_DIR/data/uav_waypoints.txt" > "$NS3_DIR/scratch/data/uav_waypoints.txt"
tr -d '\r' < "$CURRENT_DIR/data/sensors_config.csv" > "$NS3_DIR/scratch/data/sensors_config.csv"

echo "[3/4] Compilation et exécution ..."
cd "$NS3_DIR"
./ns3 run "scratch/uav_collection_sim \
    --waypointsFile=scratch/data/uav_waypoints.txt \
    --sensorsFile=scratch/data/sensors_config.csv \
    --resultsFile=uav_sim_results.csv \
    --animFile=uav_collection_anim.xml \
    --enablePcap=true --enableAnim=true"

echo "[4/4] Copie des résultats dans $RESULTS_DIR ..."
for f in uav_sim_results.csv uav_collection_anim.xml uav-wsn-0-0.pcap; do
    [ -f "$NS3_DIR/$f" ] && cp "$NS3_DIR/$f" "$RESULTS_DIR/"
done

cat <<EOT

==================================================================
Simulation terminée. Résultats dans : $RESULTS_DIR
  - uav_sim_results.csv      -> à analyser dans le notebook 06
  - uav_collection_anim.xml  -> NetAnim :  cd $NETANIM_DIR && ./NetAnim
  - uav-wsn-0-0.pcap         -> Wireshark : wireshark $RESULTS_DIR/uav-wsn-0-0.pcap &
Ramenez ce dossier results/ vers Windows (dossier partagé VirtualBox)
dans uav_wsn_deadline_collection/ns3_sim/results/ .
==================================================================
EOT
