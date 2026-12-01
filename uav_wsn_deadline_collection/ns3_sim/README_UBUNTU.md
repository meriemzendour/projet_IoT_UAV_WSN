# Simulation ns-3.43 sous Ubuntu 24.04 (VirtualBox)

Environnement : Windows (hôte) + VirtualBox + Ubuntu 24.04 LTS (4 Go RAM, 2 vCPU, 40 Go),
`ns-allinone-3.43`, NetAnim 3.109, Wireshark.

## 1. Installation (une seule fois, dans Ubuntu)
```bash
sudo apt update
sudo apt install -y g++ python3 cmake ninja-build git libsqlite3-dev libxml2-dev \
     qtbase5-dev qtchooser qt5-qmake qtbase5-dev-tools wireshark
cd ~ && wget https://www.nsnam.org/releases/ns-allinone-3.43.tar.bz2
tar xjf ns-allinone-3.43.tar.bz2 && cd ns-allinone-3.43
./build.py --enable-examples        # compile ns-3 + NetAnim
```

## 2. Workflow complet Anaconda (Windows) -> Ubuntu -> Anaconda
1. **Windows / Jupyter** : exécuter `notebooks/05_export_ns3_et_validation.ipynb`
   -> régénère `ns3_sim/data/` (waypoints + capteurs de la meilleure tournée ACO).
2. Copier le dossier `ns3_sim/` dans Ubuntu (dossier partagé VirtualBox ou glisser-déposer).
3. **Ubuntu** :
   ```bash
   cd ~/ns3_sim
   chmod +x run_on_ubuntu.sh
   ./run_on_ubuntu.sh            # ou ./run_on_ubuntu.sh /chemin/vers/ns-3.43
   ```
   Le script copie le `.cc` et les données dans `scratch/`, compile, exécute et
   range `uav_sim_results.csv`, `uav_collection_anim.xml`, `uav-wsn-0-0.pcap` dans `ns3_sim/results/`.
4. Recopier `ns3_sim/results/` vers Windows (même dossier du projet).
5. **Windows / Jupyter** : exécuter `notebooks/06_analyse_resultats_ns3.ipynb`
   -> compare le modèle analytique aux mesures ns-3 réelles et produit le tableau du rapport.

## 3. NetAnim
```bash
cd ~/ns-allinone-3.43/netanim-3.109 && ./NetAnim
```
Ouvrir `uav_collection_anim.xml`. UAV = bleu, capteurs collectés = vert, ignorés = gris.

## 4. Wireshark
```bash
wireshark ~/ns3_sim/results/uav-wsn-0-0.pcap &
```
Filtre `udp` : paquets de 512 octets vers le port 9 ; l'horodatage du dernier paquet
de chaque capteur doit être inférieur à son échéance δi.
