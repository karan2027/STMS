"""
Generates a realistic 4-Way Urban Intersection SUMO Network (.net.xml)
with 4 connected roads (North, South, East, West), 3 incoming & 3 outgoing lanes
per approach, dedicated left-turn, straight, and right-turn connections, and
a central traffic-light controlled junction (J0).
"""

import os
import subprocess
import logging
from simulation.services.sumo_manager import find_sumo_binary

logger = logging.getLogger("NetworkBuilder")

NETWORK_DIR = os.path.dirname(__file__)
NET_FILE = os.path.join(NETWORK_DIR, "intersection.net.xml")
NOD_FILE = os.path.join(NETWORK_DIR, "intersection.nod.xml")
EDG_FILE = os.path.join(NETWORK_DIR, "intersection.edg.xml")
CON_FILE = os.path.join(NETWORK_DIR, "intersection.con.xml")


NODES_XML = """<?xml version="1.0" encoding="UTF-8"?>
<nodes xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://sumo.dlr.de/xsd/nodes_file.xsd">
    <node id="J0" x="0.0" y="0.0" type="traffic_light" tl="J0"/>
    <node id="N_ext" x="0.0" y="600.0" type="priority"/>
    <node id="S_ext" x="0.0" y="-600.0" type="priority"/>
    <node id="E_ext" x="600.0" y="0.0" type="priority"/>
    <node id="W_ext" x="-600.0" y="0.0" type="priority"/>
</nodes>
"""

# Speed 13.89 m/s = 50 km/h urban arterial; 3 lanes per direction, 4.2m wider lane width
EDGES_XML = """<?xml version="1.0" encoding="UTF-8"?>
<edges xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://sumo.dlr.de/xsd/edges_file.xsd">
    <!-- North Road (approaching from North -> South, exiting South -> North) -->
    <edge id="N_in"  from="N_ext" to="J0" numLanes="3" speed="13.89" width="4.2" priority="2"/>
    <edge id="N_out" from="J0" to="N_ext" numLanes="3" speed="13.89" width="4.2" priority="2"/>

    <!-- South Road (approaching from South -> North, exiting North -> South) -->
    <edge id="S_in"  from="S_ext" to="J0" numLanes="3" speed="13.89" width="4.2" priority="2"/>
    <edge id="S_out" from="J0" to="S_ext" numLanes="3" speed="13.89" width="4.2" priority="2"/>

    <!-- East Road (approaching from East -> West, exiting West -> East) -->
    <edge id="E_in"  from="E_ext" to="J0" numLanes="3" speed="13.89" width="4.2" priority="2"/>
    <edge id="E_out" from="J0" to="E_ext" numLanes="3" speed="13.89" width="4.2" priority="2"/>

    <!-- West Road (approaching from West -> East, exiting East -> West) -->
    <edge id="W_in"  from="W_ext" to="J0" numLanes="3" speed="13.89" width="4.2" priority="2"/>
    <edge id="W_out" from="J0" to="W_ext" numLanes="3" speed="13.89" width="4.2" priority="2"/>
</edges>
"""

# Explicit lane-to-lane turning connections:
# Lane 0 (rightmost): Right turn + Straight
# Lane 1 (middle): Straight
# Lane 2 (leftmost): Left turn
CONNECTIONS_XML = """<?xml version="1.0" encoding="UTF-8"?>
<connections xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://sumo.dlr.de/xsd/connections_file.xsd">
    <!-- From North (N_in) -->
    <connection from="N_in" to="W_out" fromLane="0" toLane="0"/>
    <connection from="N_in" to="S_out" fromLane="0" toLane="0"/>
    <connection from="N_in" to="S_out" fromLane="1" toLane="1"/>
    <connection from="N_in" to="E_out" fromLane="2" toLane="2"/>

    <!-- From South (S_in) -->
    <connection from="S_in" to="E_out" fromLane="0" toLane="0"/>
    <connection from="S_in" to="N_out" fromLane="0" toLane="0"/>
    <connection from="S_in" to="N_out" fromLane="1" toLane="1"/>
    <connection from="S_in" to="W_out" fromLane="2" toLane="2"/>

    <!-- From East (E_in) -->
    <connection from="E_in" to="N_out" fromLane="0" toLane="0"/>
    <connection from="E_in" to="W_out" fromLane="0" toLane="0"/>
    <connection from="E_in" to="W_out" fromLane="1" toLane="1"/>
    <connection from="E_in" to="S_out" fromLane="2" toLane="2"/>

    <!-- From West (W_in) -->
    <connection from="W_in" to="S_out" fromLane="0" toLane="0"/>
    <connection from="W_in" to="E_out" fromLane="0" toLane="0"/>
    <connection from="W_in" to="E_out" fromLane="1" toLane="1"/>
    <connection from="W_in" to="N_out" fromLane="2" toLane="2"/>
</connections>
"""


def build_four_way_network(force: bool = False) -> str:
    """
    Build intersection.net.xml using SUMO netconvert.
    Returns path to generated .net.xml.
    """
    if os.path.isfile(NET_FILE) and not force:
        return NET_FILE

    netconvert = find_sumo_binary("netconvert")
    if not netconvert:
        raise FileNotFoundError("SUMO 'netconvert' binary not found. Cannot build network.")

    with open(NOD_FILE, "w", encoding="utf-8") as f:
        f.write(NODES_XML)
    with open(EDG_FILE, "w", encoding="utf-8") as f:
        f.write(EDGES_XML)
    with open(CON_FILE, "w", encoding="utf-8") as f:
        f.write(CONNECTIONS_XML)

    cmd = [
        netconvert,
        "--node-files", NOD_FILE,
        "--edge-files", EDG_FILE,
        "--connection-files", CON_FILE,
        "--output-file", NET_FILE,
        "--no-turnarounds", "true",
        "--tls.guess", "false",
        "--default.junctions.keep-clear", "true",
        "--offset.disable-normalization", "true",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if res.returncode != 0:
        raise RuntimeError(f"netconvert failed (code {res.returncode}): {res.stderr}\n{res.stdout}")

    logger.info(f"Built 4-way SUMO network at {NET_FILE}")
    return NET_FILE


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    path = build_four_way_network(force=True)
    print(f"Generated: {path}")
