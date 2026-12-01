/* -*- Mode:C++; c-file-style:"gnu"; indent-tabs-mode:nil; -*- */
/**
 * uav_collection_sim.cc
 * 
 * Simulation ns-3 (testée et compatible ns-allinone-3.43 sur Ubuntu 24.04 LTS).
 * Projet IoT : Optimisation de la collecte des données sensibles au temps par UAV.
 * 
 * Fonctionnalités intégrées :
 * 1. Mobilité UAV 4D : WaypointMobilityModel avec points de survol stationnaire (altitude h = 20 m).
 * 2. Mobilité WSN fixe : ConstantPositionMobilityModel pour les 100 capteurs au sol.
 * 3. Réseau Wi-Fi : IEEE 802.11b Ad-hoc, LogDistancePropagationLossModel.
 * 4. Pile Internet & UDP : PacketSink sur l'UAV (port 9) et OnOffApplication sur les capteurs collectés.
 * 5. Visualisation graphique NetAnim : Génération du fichier XML d'animation (uav_collection_anim.xml)
 *    avec couleurs différenciées (UAV en Bleu, capteurs collectés en Vert, ignorés en Gris).
 * 6. Analyse de paquets Wireshark : Génération des traces PCAP (uav-wsn-*.pcap).
 * 7. Analyse métrique : FlowMonitor exportant les résultats dans un fichier CSV.
 * 
 * Emplacement recommandé : /home/meriem/ns-allinone-3.43/ns-3.43/scratch/uav_collection_sim.cc
 */

#include "ns3/core-module.h"
#include "ns3/network-module.h"
#include "ns3/mobility-module.h"
#include "ns3/wifi-module.h"
#include "ns3/internet-module.h"
#include "ns3/applications-module.h"
#include "ns3/flow-monitor-module.h"
#include "ns3/netanim-module.h"

#include <iostream>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>
#include <map>

using namespace ns3;

NS_LOG_COMPONENT_DEFINE("UavCollectionSim");

struct SensorInfo {
    uint32_t id;
    double x;
    double y;
    double z;
    double dataKbits;
    double deadline;
    int isVisited;
    double txStart;
    double txStop;
};

int main(int argc, char *argv[])
{
    // Chemins par défaut configurés pour ns-3.43 sous Ubuntu
    std::string waypointsFile = "scratch/data/uav_waypoints.txt";
    std::string sensorsFile = "scratch/data/sensors_config.csv";
    std::string resultsFile = "uav_sim_results.csv";
    std::string animFile = "uav_collection_anim.xml";
    double totalSimTime = 1200.0;
    bool enablePcap = true;
    bool enableAnim = true;

    CommandLine cmd(__FILE__);
    cmd.AddValue("waypointsFile", "Chemin vers le fichier de waypoints UAV", waypointsFile);
    cmd.AddValue("sensorsFile", "Chemin vers la configuration des capteurs CSV", sensorsFile);
    cmd.AddValue("resultsFile", "Chemin du fichier de sortie CSV des résultats", resultsFile);
    cmd.AddValue("animFile", "Fichier XML de sortie pour NetAnim", animFile);
    cmd.AddValue("simTime", "Temps total de simulation en secondes", totalSimTime);
    cmd.AddValue("enablePcap", "Activer la génération des traces Wireshark PCAP", enablePcap);
    cmd.AddValue("enableAnim", "Activer la génération du fichier XML pour NetAnim", enableAnim);
    cmd.Parse(argc, argv);

    Time::SetResolution(Time::NS);

    std::cout << "==================================================================" << std::endl;
    std::cout << "  Simulation ns-3.43 : UAV Data Collection in WSN (Deadline-Aware)" << std::endl;
    std::cout << "  Environnement : Ubuntu 24.04 LTS (VirtualBox)" << std::endl;
    std::cout << "==================================================================" << std::endl;

    // 1. Lecture de la configuration des capteurs
    std::vector<SensorInfo> sensors;
    std::ifstream sFile(sensorsFile.c_str());
    if (!sFile.is_open()) {
        // Tentative de fallback si exécuté directement dans scratch
        sensorsFile = "data/sensors_config.csv";
        sFile.open(sensorsFile.c_str());
        if (!sFile.is_open()) {
            NS_FATAL_ERROR("Impossible d'ouvrir le fichier capteurs : " << sensorsFile << " ! Verifiez son chemin.");
        }
    }

    std::string line;
    std::getline(sFile, line); // Sauter l'en-tête CSV
    while (std::getline(sFile, line)) {
        if (line.empty()) continue;
        std::stringstream ss(line);
        std::string token;
        std::vector<std::string> parts;
        while (std::getline(ss, token, ',')) {
            parts.push_back(token);
        }
        if (parts.size() >= 9) {
            SensorInfo s;
            s.id = std::stoul(parts[0]);
            s.x = std::stod(parts[1]);
            s.y = std::stod(parts[2]);
            s.z = std::stod(parts[3]);
            s.dataKbits = std::stod(parts[4]);
            s.deadline = std::stod(parts[5]);
            s.isVisited = std::stoi(parts[6]);
            s.txStart = std::stod(parts[7]);
            s.txStop = std::stod(parts[8]);
            sensors.push_back(s);
        }
    }
    sFile.close();

    uint32_t numSensors = sensors.size();
    std::cout << "[INFO] " << numSensors << " capteurs charges avec succes." << std::endl;

    // 2. Création des nœuds réseau (Node 0 = UAV, Node 1..N = Capteurs)
    NodeContainer uavNode;
    uavNode.Create(1);

    NodeContainer sensorNodes;
    sensorNodes.Create(numSensors);

    NodeContainer allNodes;
    allNodes.Add(uavNode);
    allNodes.Add(sensorNodes);

    // 3. Mobilité du UAV (WaypointMobilityModel)
    Ptr<WaypointMobilityModel> uavMobility = CreateObject<WaypointMobilityModel>();
    uavNode.Get(0)->AggregateObject(uavMobility);

    std::ifstream wpFile(waypointsFile.c_str());
    if (!wpFile.is_open()) {
        waypointsFile = "data/uav_waypoints.txt";
        wpFile.open(waypointsFile.c_str());
        if (!wpFile.is_open()) {
            NS_FATAL_ERROR("Impossible d'ouvrir le fichier de waypoints : " << waypointsFile);
        }
    }

    double t, x, y, z;
    uint32_t wpCount = 0;
    while (wpFile >> t >> x >> y >> z) {
        Waypoint wp(Seconds(t), Vector(x, y, z));
        uavMobility->AddWaypoint(wp);
        wpCount++;
    }
    wpFile.close();
    std::cout << "[INFO] " << wpCount << " waypoints charges pour l'UAV." << std::endl;

    // 4. Mobilité des capteurs (ConstantPositionMobilityModel)
    MobilityHelper sensorMobility;
    Ptr<ListPositionAllocator> posAlloc = CreateObject<ListPositionAllocator>();
    for (size_t i = 0; i < sensors.size(); ++i) {
        posAlloc->Add(Vector(sensors[i].x, sensors[i].y, sensors[i].z));
    }
    sensorMobility.SetPositionAllocator(posAlloc);
    sensorMobility.SetMobilityModel("ns3::ConstantPositionMobilityModel");
    sensorMobility.Install(sensorNodes);

    // 5. Couche sans-fil Wi-Fi (IEEE 802.11b Ad-hoc)
    WifiHelper wifi;
    wifi.SetStandard(WIFI_STANDARD_80211b);
    wifi.SetRemoteStationManager("ns3::ConstantRateWifiManager",
                                 "DataMode", StringValue("DsssRate11Mbps"),
                                 "ControlMode", StringValue("DsssRate1Mbps"));

    // Canal construit à la main : Default() contient déjà un LogDistance (exposant 3),
    // ce qui doublait la perte de propagation. On n'applique ici qu'un seul modèle.
    YansWifiChannelHelper wifiChannel;
    wifiChannel.SetPropagationDelay("ns3::ConstantSpeedPropagationDelayModel");
    wifiChannel.AddPropagationLoss("ns3::LogDistancePropagationLossModel",
                                   "Exponent", DoubleValue(2.5));
    YansWifiPhyHelper wifiPhy;
    wifiPhy.SetChannel(wifiChannel.Create());

    WifiMacHelper wifiMac;
    wifiMac.SetType("ns3::AdhocWifiMac");

    NetDeviceContainer devices = wifi.Install(wifiPhy, wifiMac, allNodes);

    // 6. Traces Wireshark (.pcap)
    if (enablePcap) {
        // Capture des paquets reçus par le collecteur UAV (Device 0)
        wifiPhy.EnablePcap("uav-wsn", devices.Get(0));
        std::cout << "[INFO] Traces Wireshark activees : uav-wsn-0-0.pcap sera genere." << std::endl;
    }

    // 7. Pile Internet & Adressage IP
    InternetStackHelper internet;
    internet.Install(allNodes);

    Ipv4AddressHelper ipv4;
    ipv4.SetBase("10.1.0.0", "255.255.0.0");
    Ipv4InterfaceContainer interfaces = ipv4.Assign(devices);
    Ipv4Address uavIp = interfaces.GetAddress(0);

    // 8. Applications UDP
    // UAV : PacketSink UDP sur le port 9
    uint16_t sinkPort = 9;
    Address sinkAddress(InetSocketAddress(uavIp, sinkPort));
    PacketSinkHelper packetSinkHelper("ns3::UdpSocketFactory", InetSocketAddress(Ipv4Address::GetAny(), sinkPort));
    ApplicationContainer sinkApps = packetSinkHelper.Install(uavNode.Get(0));
    sinkApps.Start(Seconds(0.0));
    sinkApps.Stop(Seconds(totalSimTime));

    // Capteurs : OnOffApplication pendant la fenêtre de survol
    uint32_t activeSensorsCount = 0;
    for (size_t i = 0; i < sensors.size(); ++i) {
        if (sensors[i].isVisited == 1 && sensors[i].txStart >= 0.0) {
            OnOffHelper onoff("ns3::UdpSocketFactory", sinkAddress);
            onoff.SetAttribute("OnTime", StringValue("ns3::ConstantRandomVariable[Constant=1]"));
            onoff.SetAttribute("OffTime", StringValue("ns3::ConstantRandomVariable[Constant=0]"));
            onoff.SetAttribute("DataRate", DataRateValue(DataRate("50kbps")));
            onoff.SetAttribute("PacketSize", UintegerValue(512));

            ApplicationContainer app = onoff.Install(sensorNodes.Get(i));
            app.Start(Seconds(sensors[i].txStart));
            app.Stop(Seconds(sensors[i].txStop));
            activeSensorsCount++;
        }
    }
    std::cout << "[INFO] Applications d'emission configurees pour " << activeSensorsCount << " capteurs collectes." << std::endl;

    // 9. Visualisation NetAnim
    AnimationInterface *anim = nullptr;
    if (enableAnim) {
        anim = new AnimationInterface(animFile);
        anim->SetMaxPktsPerTraceFile(500000);
        anim->SetMobilityPollInterval(Seconds(1.0)); // fichier XML plus léger

        // Personnalisation du drone (Node 0) : Bleu et de grande taille
        anim->UpdateNodeDescription(uavNode.Get(0), "UAV (Drone)");
        anim->UpdateNodeColor(uavNode.Get(0), 0, 80, 220); // Bleu vif
        anim->UpdateNodeSize(uavNode.Get(0)->GetId(), 28.0, 28.0);

        // Personnalisation des capteurs (Vert pour collectés, Gris pour non-visités)
        for (size_t i = 0; i < sensors.size(); ++i) {
            uint32_t nodeId = sensorNodes.Get(i)->GetId();
            if (sensors[i].isVisited == 1) {
                anim->UpdateNodeDescription(sensorNodes.Get(i), "Capteur-" + std::to_string(sensors[i].id) + " [Collecte]");
                anim->UpdateNodeColor(sensorNodes.Get(i), 34, 139, 34); // Vert Forêt
                anim->UpdateNodeSize(nodeId, 12.0, 12.0);
            } else {
                anim->UpdateNodeDescription(sensorNodes.Get(i), "Capteur-" + std::to_string(sensors[i].id));
                anim->UpdateNodeColor(sensorNodes.Get(i), 180, 180, 180); // Gris clair
                anim->UpdateNodeSize(nodeId, 7.0, 7.0);
            }
        }
        std::cout << "[INFO] Visualisation NetAnim activee : " << animFile << std::endl;
    }

    // 10. Surveillance des flux via FlowMonitor
    FlowMonitorHelper flowmon;
    Ptr<FlowMonitor> monitor = flowmon.InstallAll();

    std::cout << "[SIMULATION] Lancement de la simulation ns-3..." << std::endl;
    Simulator::Stop(Seconds(totalSimTime));
    Simulator::Run();

    // 11. Analyse des résultats et écriture CSV
    monitor->CheckForLostPackets();
    Ptr<Ipv4FlowClassifier> classifier = DynamicCast<Ipv4FlowClassifier>(flowmon.GetClassifier());
    std::map<FlowId, FlowMonitor::FlowStats> stats = monitor->GetFlowStats();

    std::ofstream out(resultsFile.c_str());
    out << "sensor_id,tx_bytes,rx_bytes,tx_duration_s,first_rx_s,last_rx_s,deadline_s,deadline_respected,throughput_kbps\n";

    double totalRxBytes = 0.0;
    uint32_t successfulDeadlines = 0;

    for (std::map<FlowId, FlowMonitor::FlowStats>::const_iterator i = stats.begin(); i != stats.end(); ++i) {
        Ipv4FlowClassifier::FiveTuple t = classifier->FindFlow(i->first);
        if (t.destinationAddress == uavIp) {
            uint32_t sensorIdx = 0;
            for (uint32_t s = 0; s < numSensors; ++s) {
                if (interfaces.GetAddress(s + 1) == t.sourceAddress) {
                    sensorIdx = s;
                    break;
                }
            }

            const SensorInfo &sInfo = sensors[sensorIdx];
            double firstRx = i->second.timeFirstRxPacket.GetSeconds();
            double lastRx = i->second.timeLastRxPacket.GetSeconds();
            uint64_t rxBytes = i->second.rxBytes;
            uint64_t txBytes = i->second.txBytes;
            double duration = (lastRx > firstRx) ? (lastRx - firstRx) : 0.0;
            double throughput = (duration > 0) ? (rxBytes * 8.0 / 1000.0 / duration) : 0.0;
            bool deadlineMet = (rxBytes > 0 && lastRx <= sInfo.deadline); // réception effective exigée

            if (deadlineMet) {
                successfulDeadlines++;
            }
            totalRxBytes += rxBytes;

            out << sInfo.id << ","
                << txBytes << ","
                << rxBytes << ","
                << duration << ","
                << firstRx << ","
                << lastRx << ","
                << sInfo.deadline << ","
                << (deadlineMet ? "OUI" : "NON") << ","
                << throughput << "\n";
        }
    }
    out.close();

    std::cout << "==================================================================" << std::endl;
    std::cout << "[SUCCES] Simulation achevee avec succes !" << std::endl;
    std::cout << "  - Volume total recu au drone : " << (totalRxBytes * 8.0 / 1000.0) << " kbits" << std::endl;
    std::cout << "  - Respect strict des deadlines : " << successfulDeadlines << " / " << activeSensorsCount
              << " (" << (activeSensorsCount ? 100.0 * successfulDeadlines / activeSensorsCount : 0.0) << " %)" << std::endl;
    std::cout << "  - Fichier de resultats CSV : " << resultsFile << std::endl;
    if (enableAnim) {
        std::cout << "  - Fichier XML pour NetAnim : " << animFile << std::endl;
    }
    if (enablePcap) {
        std::cout << "  - Fichier PCAP pour Wireshark : uav-wsn-0-0.pcap" << std::endl;
    }
    std::cout << "==================================================================" << std::endl;

    if (anim) {
        delete anim;
    }

    Simulator::Destroy();
    return 0;
}
