"""
Structured academic report content for AITMS_Final_Project_Report (.docx and .pdf).
Every technical claim, file path, formula, metric, and test result is grounded
in the inspected STMS repository and verified test runs.
"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DIAG_DIR = os.path.join(BASE_DIR, "diagrams")
SCR_DIR = os.path.join(BASE_DIR, "screenshots")

ABBREVIATIONS = [
    ("AITMS", "Advanced Intelligent Traffic Management System"),
    ("ANPR", "Automatic Number Plate Recognition"),
    ("API", "Application Programming Interface"),
    ("CCTV", "Closed-Circuit Television"),
    ("COCO", "Common Objects in Context"),
    ("CPU", "Central Processing Unit"),
    ("CRUD", "Create, Read, Update, Delete"),
    ("DOA / DOD", "Direction of Arrival / Direction of Departure"),
    ("EW", "East-West Signal Group"),
    ("FPS", "Frames Per Second"),
    ("FSM", "Finite State Machine"),
    ("GLOSA", "Green Light Optimal Speed Advisory"),
    ("GUI", "Graphical User Interface"),
    ("HSV", "Hue, Saturation, Value"),
    ("HTTP", "Hypertext Transfer Protocol"),
    ("IoU", "Intersection over Union"),
    ("ITS", "Intelligent Transportation Systems"),
    ("JSON", "JavaScript Object Notation"),
    ("MAE", "Mean Absolute Error"),
    ("MAPE", "Mean Absolute Percentage Error"),
    ("MJPEG", "Motion JPEG"),
    ("MOG2", "Mixture of Gaussians (Background Subtractor)"),
    ("NMS", "Non-Maximum Suppression"),
    ("NS", "North-South Signal Group"),
    ("OCR", "Optical Character Recognition"),
    ("REST", "Representational State Transfer"),
    ("RMSE", "Root Mean Square Error"),
    ("ROI", "Region of Interest"),
    ("RTSP / RTSPS", "Real-Time Streaming Protocol / Secure"),
    ("RYG", "Red-Yellow-Green Signal State String"),
    ("SPaT", "Signal Phase and Timing"),
    ("SSE", "Server-Sent Events"),
    ("STMS", "Smart Traffic Management System"),
    ("SUMO", "Simulation of Urban Mobility"),
    ("TraCI", "Traffic Control Interface"),
    ("V2X", "Vehicle-to-Everything"),
    ("VPH", "Vehicles Per Hour"),
    ("WCAG", "Web Content Accessibility Guidelines"),
    ("WS", "WebSocket"),
    ("YOLO", "You Only Look Once"),
]

REFERENCES = [
    "[1] P. A. Lopez, M. Behrisch, L. Bieker-Walz, J. Erdmann, Y.-P. Flotterod, R. Hilbrich, L. Lucken, J. Rummel, P. Wagner, and E. Wiessner, \"Microscopic Traffic Simulation using SUMO,\" in Proc. IEEE Intelligent Transportation Systems Conf. (ITSC), 2018, pp. 2575-2582. Official Docs: https://sumo.dlr.de/docs/ (Accessed: Dec. 2026).",
    "[2] Eclipse SUMO, \"TraCI (Traffic Control Interface) Documentation,\" Eclipse Foundation. Available: https://sumo.dlr.de/docs/TraCI.html (Accessed: Dec. 2026).",
    "[3] F. V. Webster, \"Traffic Signal Settings,\" Road Research Technical Paper No. 39, Road Research Laboratory, London, UK, HMSO, 1958.",
    "[4] G. Jocher, A. Chaurasia, and J. Qiu, \"Ultralytics YOLOv8,\" Ultralytics, 2023. Available: https://docs.ultralytics.com/ (Accessed: Dec. 2026).",
    "[5] Y. Zhang, P. Sun, Y. Jiang, D. Yu, F. Weng, Z. Yuan, P. Luo, W. Liu, and X. Wang, \"ByteTrack: Multi-Object Tracking by Associating Every Detection Box,\" in Proc. European Conf. Computer Vision (ECCV), 2022, pp. 1-21.",
    "[6] G. Bradski, \"The OpenCV Library,\" Dr. Dobb's Journal of Software Tools, 2000. Available: https://docs.opencv.org/ (Accessed: Dec. 2026).",
    "[7] S. Ramirez, \"FastAPI Framework Documentation,\" 2024. Available: https://fastapi.tiangolo.com/ (Accessed: Dec. 2026).",
    "[8] Meta Open Source, \"React Documentation (v18),\" 2024. Available: https://react.dev/ (Accessed: Dec. 2026).",
    "[9] OpenJS Foundation, \"Express.js & Node.js Documentation,\" 2024. Available: https://expressjs.com/ (Accessed: Dec. 2026).",
    "[10] SAE International, \"J2735: V2X Communications Message Set Dictionary,\" SAE Standard, 2020.",
]


def get_chapters():
    """Return ordered list of chapter dicts with blocks: ('p', text), ('h2', text), ('code', text), ('table', headers, rows), ('fig', path, caption)."""
    return [
        {
            "num": "1",
            "title": "CHAPTER 1: INTRODUCTION",
            "blocks": [
                ("h2", "1.1 Background of Urban Traffic Management"),
                ("p", "Rapid urbanization and rising private vehicle ownership have placed unprecedented pressure on urban road networks, particularly in developing metropolitan regions characterized by heterogeneous, mixed-lane traffic. Signalized intersections represent the primary capacity bottlenecks in urban arterial corridors. When intersection signal timings fail to reflect real-time directional demand, queues spill back into upstream junctions, increasing fuel consumption, vehicular emissions, and commuter travel times."),
                ("h2", "1.2 Limitations of Conventional Signals and Manual Monitoring"),
                ("p", "Conventional traffic controllers predominantly rely on pre-timed (fixed-time) schedules calculated from historical offline traffic counts. These static plans cannot adapt to sudden demand surges, asymmetric directional flows, accidents, or emergency vehicle arrivals. Furthermore, manual traffic monitoring via human operators watching raw closed-circuit television (CCTV) feeds suffers from cognitive fatigue, delayed incident response, and an inability to quantify vehicle counts, speeds, or queue lengths accurately across multiple approaches simultaneously."),
                ("h2", "1.3 Role of Artificial Intelligence, Computer Vision, and Digital Twins"),
                ("p", "Modern Intelligent Transportation Systems (ITS) leverage deep-learning computer vision models—such as You Only Look Once (YOLO)—paired with multi-object trackers like ByteTrack to extract real-time traffic metrics directly from camera streams. However, academic and prototype deployments frequently lack access to physical municipal traffic signal cabinets, making it impossible to verify whether vehicles physically respond to AI-generated signal commands. Integrating a microscopic traffic simulator such as Eclipse SUMO (Simulation of Urban Mobility) via the Traffic Control Interface (TraCI) bridges this gap by providing a closed-loop Digital Twin where AI signal decisions actuate simulated signals and measurable vehicle responses feed back into the analytics engine."),
                ("h2", "1.4 Motivation, Scope, and Objectives of AITMS"),
                ("p", "The Advanced Intelligent Traffic Management System (AITMS / STMS) was developed to unify real-time mobile/CCTV video analytics with a verifiable SUMO-based adaptive signal control Digital Twin. The system operates in two cleanly separated modes within a single unified operations dashboard: (1) Real-World Video Mode, ingesting live mobile camera streams (IP Webcam, RTSP, MediaMTX, YouTube Live) or recorded traffic videos; and (2) Simulated Traffic Mode, controlling a four-way urban intersection in SUMO via TraCI. Importantly, all real-world signal outputs are explicitly designated as advisory recommendations only—no physical traffic signal hardware is controlled."),
            ],
        },
        {
            "num": "2",
            "title": "CHAPTER 2: PROBLEM STATEMENT AND OBJECTIVES",
            "blocks": [
                ("h2", "2.1 Problem Statement"),
                ("p", "Urban intersections experience severe inefficiencies due to: (1) unequal and time-varying directional traffic demand; (2) fixed-time signal plans that waste green time on empty approaches while starving congested approaches; (3) lack of automated, duplicate-free vehicle counting and density estimation from accessible camera hardware; (4) delayed emergency vehicle and incident response; and (5) inability to safely test and benchmark adaptive AI signal algorithms against conventional fixed-time controllers without physical street hardware."),
                ("h2", "2.2 Implemented Project Objectives vs. Future Objectives"),
                ("p", "Every objective below has been verified against the repository source code and automated test suites:"),
                ("table", ["Objective", "Status", "Verification Basis"], [
                    ["Automated vehicle detection, classification, tracking & unique counting", "Implemented & Tested", "YOLOv8n + ByteTrack + VehicleCounter (test_aitms_e2e_pipeline.py)"],
                    ["Live mobile webcam & RTSP stream ingestion on laptop", "Implemented & Tested", "MobileStreamWorker + MultiStreamManager (test_low_latency_streaming.py)"],
                    ["Traffic density, speed & congestion analysis", "Implemented & Tested", "TrafficAnalyzer + SpeedEstimator (test_aitms_ai_modules.py)"],
                    ["Webster-based adaptive signal recommendation & safety FSM", "Implemented & Tested", "AdaptiveSignalController (test_signal_engine.py)"],
                    ["4-way SUMO intersection & mixed Indian vehicle simulation", "Implemented & Tested", "build_network.py + vehicle_types.rou.xml + test_sumo_integration.py"],
                    ["Closed-loop TraCI signal control & Fixed vs Adaptive comparison", "Implemented & Tested", "SignalStateMachine + SimulationRunner (9/9 SUMO tests pass)"],
                    ["Physical roadside NEMA/170 cabinet hardware actuation", "Not Implemented (Future)", "Explicitly excluded for safety; advisory/simulation only"],
                ]),
            ],
        },
        {
            "num": "3",
            "title": "CHAPTER 3: EXISTING SYSTEM AND LITERATURE REVIEW",
            "blocks": [
                ("h2", "3.1 Overview of Conventional Traffic Control"),
                ("p", "Traditional intersection control relies on Webster's classical fixed-time cycle optimization [3] or actuated inductive-loop detectors buried in pavement. While inductive loops provide reliable presence detection, they incur high civil installation and maintenance costs and cannot classify vehicle categories (e.g., distinguishing motorcycles, buses, trucks, and auto-rickshaws). Video-based ITS platforms using YOLOv8 [4] and ByteTrack [5] overcome hardware intrusion, while microscopic simulators such as SUMO [1] and TraCI [2] enable reproducible evaluation of adaptive strategies prior to field deployment."),
                ("h2", "3.2 Comparative Analysis: Traditional System vs. Proposed AITMS"),
                ("table", ["Parameter", "Traditional Fixed-Time / Manual System", "Proposed AITMS (STMS + SUMO Digital Twin)"], [
                    ["Traffic monitoring", "Manual CCTV observation or inductive loops", "Automated YOLOv8n + live mobile/RTSP stream ingestion"],
                    ["Vehicle detection", "Loop presence only (no visual classification)", "Deep-learning bounding-box detection (car, motorcycle, bus, truck)"],
                    ["Vehicle classification", "Not supported or manual survey", "Multi-class CV classification + 7 SUMO vehicle types"],
                    ["Vehicle counting", "Manual tallies or pneumatic tubes", "ByteTrack ID + line-crossing set (prevents double-counting)"],
                    ["Congestion estimation", "Subjective operator judgment", "Rule-based speed + density matrix (LOW, MODERATE, HIGH, SEVERE)"],
                    ["Signal management", "Static pre-timed fixed schedules", "Webster + 5-factor Demand Score + Anti-Starvation + Emergency FSM"],
                    ["Simulation", "None / offline spreadsheet models", "Live Eclipse SUMO 1.29.0 + TraCI 4-way closed-loop Digital Twin"],
                    ["Traffic analytics", "Delayed offline reports", "Real-time Recharts, WebSocket/SSE streams & session history"],
                ]),
            ],
        },
        {
            "num": "4",
            "title": "CHAPTER 4: PROPOSED SYSTEM",
            "blocks": [
                ("h2", "4.1 Dual-Mode Operational Architecture"),
                ("p", "The proposed AITMS cleanly decouples real-world video analytics from simulated traffic execution while sharing core traffic intelligence. In Real-World Video Mode, an Android smartphone running IP Webcam, DroidCam, or Larix Broadcaster streams live frames over Wi-Fi/RTSP/MediaMTX to the Python FastAPI AI Engine, which runs YOLOv8n + ByteTrack and pushes telemetry via the Node.js backend to the React dashboard. In Simulated Traffic Mode, the FastAPI engine launches Eclipse SUMO, connects via TraCI, reads lane-level and vehicle-level measurements, computes adaptive green allocations, and writes actual Red-Yellow-Green (RYG) states back to SUMO traffic light J0."),
                ("h2", "4.2 Core Processing Pipeline"),
                ("p", "1. Video/SUMO Acquisition -> 2. Frame Decoding / TraCI Polling -> 3. Object Detection & Classification -> 4. ByteTrack Tracking & Unique Line-Crossing Counting -> 5. Density, Speed & Congestion Estimation -> 6. Adaptive Signal Decision & Safety Interlock -> 7. TraCI Signal Execution (Simulation Mode) / Advisory Broadcast (Video Mode) -> 8. Persistent Analytics & Historical Reporting."),
                ("fig", os.path.join(DIAG_DIR, "fig01_system_architecture.png"), "Figure 1: Overall STMS (AITMS) + SUMO Digital Twin System Architecture"),
            ],
        },
        {
            "num": "5",
            "title": "CHAPTER 5: FEASIBILITY STUDY",
            "blocks": [
                ("h2", "5.1 Technical Feasibility"),
                ("p", "All core technologies are open-source, cross-platform, and verified on standard laptop hardware (Windows, Python 3.13.5, Node.js v24.14.0): Ultralytics YOLOv8n (`yolov8n.pt`), OpenCV, Eclipse SUMO 1.29.0 (`eclipse-sumo`, `traci`, `sumolib`), FastAPI, Express.js, Mongoose with automatic `mongodb-memory-server` fallback, and React 18 + Vite. Adaptive frame skipping (`skip 1..8`) ensures CPU-only execution remains responsive (~5.0-6.7 FPS per stream) without requiring a discrete GPU."),
                ("h2", "5.2 Economic, Operational, and Legal/Safety Feasibility"),
                ("p", "Economically, replacing costly roadside inductive loops and proprietary cabinet controllers with commodity smartphones/cameras and open-source SUMO software eliminates licensing barriers for academic and pilot evaluations. Operationally, the web control room provides one-click scenario selection, live pause/resume/step controls, and automated Fixed-Time vs. Adaptive AI benchmarking. Legally and from a safety perspective, AITMS enforces a strict boundary: real-world video mode issues advisory signals only, and simulated actuation is confined to SUMO, avoiding unauthorized interference with municipal traffic hardware."),
            ],
        },
        {
            "num": "6",
            "title": "CHAPTER 6: REQUIREMENTS ANALYSIS",
            "blocks": [
                ("h2", "6.1 Functional & Non-Functional Requirements"),
                ("p", "Functional requirements include: multi-protocol stream ingestion, unique vehicle counting, speed/density/congestion computation, adaptive signal state machine with anti-starvation and emergency preemption, 4-way SUMO simulation with 9 scenarios, manual/automatic switching, and Fixed-Time vs. Adaptive AI comparison. Non-functional requirements emphasize safety (zero simultaneous conflicting greens), resilience (in-memory DB fallback, stream auto-reconnect, TraCI crash detection), security (SSRF URL guard, path traversal `path.sep` boundary checks, optional `STREAM_API_TOKEN`), and responsiveness."),
                ("h2", "6.2 Verified Software & Environment Stack"),
                ("table", ["Component", "Technology / Package", "Verified Version / Location"], [
                    ["Frontend", "React, Vite, React Router, Recharts, Lucide", "React 18.3.1, Vite 5.4.21 (frontend/package.json)"],
                    ["Backend API", "Node.js, Express, Mongoose, ws, Axios, Multer", "Node v24.14.0, Express 4.x (backend/package.json)"],
                    ["AI & Vision", "Python, FastAPI, Ultralytics YOLOv8, OpenCV, NumPy", "Python 3.13.5, yolov8n.pt (ai-engine/requirements.txt)"],
                    ["Simulation", "Eclipse SUMO, TraCI, sumolib", "eclipse-sumo 1.29.0, traci 1.29.0, sumolib 1.29.0"],
                    ["Testing", "unittest, Node test scripts, Vitest", "9 SUMO, 13+10+5 AI, 18 Backend, 34 Vitest tests"],
                ]),
            ],
        },
        {
            "num": "7",
            "title": "CHAPTER 7: SYSTEM ARCHITECTURE",
            "blocks": [
                ("h2", "7.1 Layered Architectural Separation"),
                ("p", "The repository enforces clean separation across five layers: (1) Presentation Layer (`frontend/src/pages/`), communicating via Axios REST calls, WebSocket `/ws/live`, and SSE `/api/simulation/stream`; (2) Backend API & Security Layer (`backend/src/`), handling routing, SSRF/path guards, and AI service proxying; (3) AI & Computer Vision Layer (`ai-engine/`), running YOLOv8n inference, tracking, and safety detectors; (4) Simulation & TraCI Layer (`ai-engine/simulation/`), managing SUMO processes, controlled link mapping, and telemetry collection; and (5) Persistence Layer (`dbStore.js` + JSON config/session stores)."),
                ("fig", os.path.join(DIAG_DIR, "fig02_data_flow_pipeline.png"), "Figure 2: End-to-End Data Flow & Processing Pipeline"),
            ],
        },
        {
            "num": "8",
            "title": "CHAPTER 8: METHODOLOGY",
            "blocks": [
                ("h2", "8.1 Twelve-Stage Engineering Methodology"),
                ("p", "The system was engineered and validated through 12 sequential stages: (1) Video/Stream & SUMO Data Acquisition; (2) Frame Decoding / TraCI Stepping; (3) YOLOv8n Vehicle Detection; (4) Class Mapping & Mixed Vehicle Typing; (5) ByteTrack Multi-Object Tracking; (6) Line-Crossing Unique Counting (`counted_ids`); (7) Flow, Speed & Density Estimation; (8) Congestion Classification; (9) Adaptive Demand Scoring & Webster Signal Control; (10) 4-Way SUMO Network Construction; (11) TraCI Closed-Loop Actuation; and (12) Automated Unit, Integration, API, and End-to-End Validation."),
            ],
        },
        {
            "num": "9",
            "title": "CHAPTER 9: ARTIFICIAL INTELLIGENCE AND COMPUTER VISION",
            "blocks": [
                ("h2", "9.1 Detection, Classification, Tracking, and Counting Distinction"),
                ("p", "In `ai-engine/detection/detector.py`, `VehicleDetector` loads `yolov8n.pt` (confidence threshold `0.35`, IoU NMS `0.45`) targeting COCO classes `{2: car, 3: motorcycle, 5: bus, 7: truck}`. Detection produces per-frame bounding boxes `[x1, y1, x2, y2]` and confidence scores. Classification assigns each box a semantic label. Tracking (`ai-engine/tracking/tracker.py`) associates boxes across consecutive frames via ByteTrack to assign persistent `track_id` values and temporally stabilized class labels (`get_stable_class()`). Counting (`ai-engine/counting/counter.py`) records each `track_id` in `self.counted_ids` only when its centroid trajectory intersects the configured counting line (`_intersect(prev_pos, curr_pos)`), eliminating duplicate frame-by-frame counting."),
                ("fig", os.path.join(DIAG_DIR, "fig03_cv_detection_tracking.png"), "Figure 3: AI Vehicle Detection, ByteTrack Tracking & Line-Crossing Counting"),
                ("h2", "9.2 Evaluation Metrics"),
                ("p", "Standard object-detection evaluation formulas implemented for validation are: Precision = TP / (TP + FP), Recall = TP / (TP + FN), and F1-Score = 2 * (Precision * Recall) / (Precision + Recall). Note that `yolov8n.pt` is evaluated against COCO classes; custom fine-tuning (`EMERGENCY_MODEL_PATH`) is required for Indian auto-rickshaw and ambulance classification in real-world video."),
            ],
        },
        {
            "num": "10",
            "title": "CHAPTER 10: VEHICLE COUNTING AND TRAFFIC ANALYTICS",
            "blocks": [
                ("h2", "10.1 Mathematical Formulations Implemented"),
                ("p", "All analytics in `TrafficAnalyzer` (`ai-engine/traffic/analyzer.py`) and `TraCITelemetryCollector` (`ai-engine/simulation/services/traci_service.py`) follow explicit mathematical definitions:"),
                ("p", "1. Unique Total Count = |counted_ids| = cars + motorcycles + buses + trucks (reconciled via stabilized tracker classes).\n2. Traffic Flow Rate (vph) = (vehicle_count / interval_seconds) * 3600.0.\n3. Speed Estimation: In video mode, `SpeedEstimator` converts pixel displacement over time using a 2-point pixel-to-meter calibration (uncalibrated feeds are labeled `(Est)`). In SUMO mode, exact instantaneous vehicle speeds (m/s * 3.6 = km/h) are read via `traci.vehicle.getSpeed(vid)`.\n4. Density & Congestion: Video mode classifies density by active vehicles in ROI (`<=5 LOW`, `<=15 MODERATE`, `<=25 HIGH`, `>25 VERY_HIGH`) and combines density with average speed (`<15 km/h` + `HIGH/VERY_HIGH` -> `SEVERE`). SUMO mode additionally reports `density_veh_per_km = vehicle_count / 0.25 km` and `throughput_vph = (total_completed / sim_time) * 3600`."),
            ],
        },
        {
            "num": "11",
            "title": "CHAPTER 11: REAL-TIME CAMERA STREAMING AND LIVE MONITORING",
            "blocks": [
                ("h2", "11.1 Low-Latency Mobile Stream Ingestion"),
                ("p", "In `ai-engine/video/mobile_stream_ingest.py` and `multi_stream_manager.py`, `MobileStreamWorker` ingests live Android IP Webcam (`http://<ip>:8080/video`), RTSP/RTSPS, MediaMTX RTMP, or YouTube Live streams. Unlike naive buffered queues that accumulate multi-second lag, `MobileStreamWorker` uses a single latest-frame slot that discards stale frames whenever AI inference lags. Connection health transitions cleanly through `CONNECTING` -> `LIVE` -> `STALLED` (>5s without frame) -> `OFFLINE` (>30s) with automatic exponential-backoff reconnection."),
                ("fig", os.path.join(DIAG_DIR, "fig04_mobile_streaming_arch.png"), "Figure 4: Low-Latency Mobile Camera Streaming & Latest-Frame-First Architecture"),
            ],
        },
        {
            "num": "12",
            "title": "CHAPTER 12: INTELLIGENT TRAFFIC SIGNAL MANAGEMENT",
            "blocks": [
                ("h2", "12.1 Safety Interlocks and Phase State Machine"),
                ("p", "Both `AdaptiveSignalController` (video mode) and `SignalStateMachine` (SUMO mode) enforce strict traffic-engineering safety invariants: (1) Non-conflicting phase grouping (`NS` vs `EW`); (2) Mandatory `YELLOW_CLEARANCE` (3-4s) followed by `ALL_RED_CLEARANCE` (1-2s) before any opposing movement receives `GREEN`; (3) `min_green` and `max_green` bounds; (4) `max_red_wait` anti-starvation; and (5) runtime verification that `NORTH`/`SOUTH` and `EAST`/`WEST` are never simultaneously `GREEN` or `YELLOW`."),
                ("fig", os.path.join(DIAG_DIR, "fig05_signal_state_machine.png"), "Figure 5: Safe Traffic Signal Phase Transition State Machine"),
            ],
        },
        {
            "num": "13",
            "title": "CHAPTER 13: SUMO DIGITAL TWIN AND TRAFFIC SIMULATION",
            "blocks": [
                ("h2", "13.1 Digital Twin Integration"),
                ("p", "Eclipse SUMO `1.29.0` provides microscopic, car-following, and lane-changing vehicle simulation. `SUMOManager` (`sumo_manager.py`) automatically discovers `sumo`, `sumo-gui`, and `netconvert` binaries from `SUMO_HOME` or the `eclipse-sumo` Python package, preventing duplicate or orphaned processes. Users can run headless high-speed simulations or launch `sumo-gui` alongside the web Digital Twin canvas, which plots live vehicle coordinates `(x, y, angle)` and actual signal states."),
                ("fig", os.path.join(DIAG_DIR, "fig06_sumo_traci_loop.png"), "Figure 6: SUMO Digital Twin & TraCI Closed-Loop Control Architecture"),
            ],
        },
        {
            "num": "14",
            "title": "CHAPTER 14: TRACI INTEGRATION",
            "blocks": [
                ("h2", "14.1 Bidirectional TraCI Communication"),
                ("p", "At initialization, `SignalStateMachine.initialize_from_traci()` calls `traci.trafficlight.getControlledLinks('J0')` to inspect all 16 controlled links and dynamically bind each character index in SUMO's RYG string to its incoming approach (`N_in`, `S_in`, `E_in`, `W_in`) and movement (`_2` left-turn `'g'`, `_0/_1` straight/right `'G'`). At each simulation step (`conn.simulationStep()`), `TraCITelemetryCollector` reads `getDepartedIDList()`, `getArrivedNumber()`, `getIDList()`, `getPosition()`, `getSpeed()`, `getWaitingTime()`, and `getRoadID()`. After the controller decides the next safe phase, `setRedYellowGreenState()` updates SUMO and `getRedYellowGreenState()` reads back the authoritative state."),
            ],
        },
        {
            "num": "15",
            "title": "CHAPTER 15: FOUR-WAY INTERSECTION AND VEHICLE SIMULATION",
            "blocks": [
                ("h2", "15.1 Intersection Geometry and Mixed Vehicle Fleet"),
                ("p", "The network (`intersection.net.xml`, built by `build_network.py`) models four 250m arterial approaches (`N_in/N_out`, `S_in/S_out`, `E_in/E_out`, `W_in/W_out`) meeting at traffic-light junction `J0`. Each road has 3 incoming and 3 outgoing lanes (3.5m width, 13.89 m/s = 50 km/h limit) with dedicated right/straight (`lane 0`), straight (`lane 1`), and left-turn (`lane 2`) connections. Seven realistic Indian urban vehicle types (`car`, `motorcycle`, `auto_rickshaw`, `bus`, `truck`, `emergency`, `bicycle`) are defined in `vehicle_types.rou.xml` with distinct lengths, widths, accelerations, decelerations, and minimum gaps."),
                ("fig", os.path.join(DIAG_DIR, "fig07_four_way_intersection.png"), "Figure 7: Four-Way SUMO Intersection Geometry (J0, 3 Lanes per Direction)"),
            ],
        },
        {
            "num": "16",
            "title": "CHAPTER 16: ADAPTIVE TRAFFIC SIGNAL ALGORITHM",
            "blocks": [
                ("h2", "16.1 Demand Scoring and Webster Green Allocation"),
                ("p", "`SumoAdaptiveController` (`ai-engine/simulation/controllers/adaptive_controller.py`) combines STMS's existing `AdaptiveSignalController.calculate_webster_allocations()` (Webster's cycle formula C_o = (1.5*L + 5)/(1 - Y)) with a normalized 5-factor Demand Score per approach:"),
                ("p", "Demand(a) = (W1*Q_norm + W2*N_norm + W3*T_norm + W4*C_norm + W5*R_norm) / Sum(W_i), where Q_norm = min(1, queue_length_m/120), N_norm = min(1, vehicle_count/25), T_norm = min(1, avg_waiting_time/60), C_norm in {0.15, 0.45, 0.75, 1.0}, and R_norm = min(1, arrival_rate_vph/1500). Default weights are W1=0.35, W2=0.25, W3=0.20, W4=0.10, W5=0.10. When an active approach clears (`waiting_count == 0`) after `min_green` while the competing group has >10% higher demand, early clearance is triggered so green time is never wasted on empty lanes."),
                ("fig", os.path.join(DIAG_DIR, "fig08_adaptive_flowchart.png"), "Figure 8: Adaptive AI Signal Selection & Anti-Starvation Flowchart"),
            ],
        },
        {
            "num": "17",
            "title": "CHAPTER 17: SOFTWARE IMPLEMENTATION",
            "blocks": [
                ("h2", "17.1 Codebase Organization & Persistence"),
                ("p", "The project comprises three coordinated services: `ai-engine/` (FastAPI, YOLO, SUMO/TraCI), `backend/` (Express REST + WS + SSE + Mongoose `DBStore`), and `frontend/` (React + Vite). Database entities (`Junction`, `Road`, `Camera`, `TrafficReading`, `SignalDecision`, `AnalysisJob`, `AccidentEvent`, `AnimalHazard`, `ViolationRecord`, `ANPRRecord`, `GreenCorridor`, `TrafficPrediction`, `Alert`, `EnvironmentalTelemetry`, `PoliceOfficer`) are stored in MongoDB or `mongodb-memory-server`, while SUMO scenario configurations and session histories persist in `ai-engine/simulation/data/`."),
                ("fig", os.path.join(DIAG_DIR, "fig09_er_database_schema.png"), "Figure 9: Database Entity-Relationship Overview (MongoDB / DBStore)"),
            ],
        },
        {
            "num": "18",
            "title": "CHAPTER 18: USER INTERFACE AND APPLICATION MODULES",
            "blocks": [
                ("h2", "18.1 Complete Frontend Page Inventory (21 Unique Routes)"),
                ("p", "Inspection of `frontend/src/App.jsx` confirms exactly 21 unique, independently navigable routes:"),
                ("table", ["#", "Route Path", "Page Component", "Primary Purpose & Backend Connection"], [
                    ["1", "/", "Dashboard.jsx", "System overview KPIs (/api/traffic, /api/alerts, /api/junctions)"],
                    ["2", "/control-room", "LiveControlRoom.jsx", "4-way live camera feeds + advisory signals (/api/live/overview, WS)"],
                    ["3", "/phone-streams", "PhoneStreams.jsx", "Register/probe mobile IP Webcam, RTSP & YouTube streams (/api/streams)"],
                    ["4", "/live", "LiveCameras.jsx", "Real-time camera monitoring & live metrics (/api/cameras, /api/live)"],
                    ["5", "/cameras", "CameraManagement.jsx", "Camera CRUD, connection test & reconnect (/api/cameras)"],
                    ["6", "/simulator", "IntersectionSimulator.jsx", "Interactive signal simulator & emergency override (/api/junctions)"],
                    ["7", "/sumo-simulation", "SumoSimulation.jsx", "SUMO Digital Twin canvas, controls, comparison & history (/api/simulation/*)"],
                    ["8", "/accidents", "AccidentDetection.jsx", "Collision alerts & 2.5km police dispatch (/api/incidents)"],
                    ["9", "/emergency", "EmergencyMonitoring.jsx", "Emergency preemption status & override (/api/emergency)"],
                    ["10", "/corridor", "GreenCorridor.jsx", "Dijkstra green-wave corridor routing (/api/corridors)"],
                    ["11", "/safety", "AnimalAndPedestrianSafety.jsx", "Stray cattle & crosswalk safety holds (/api/hazards)"],
                    ["12", "/anpr", "ANPRPage.jsx", "Indian license plate validation & records (/api/anpr)"],
                    ["13", "/violations", "TrafficViolations.jsx", "Red-light, wrong-way & helmet e-challans (/api/violations)"],
                    ["14", "/prediction", "TrafficPrediction.jsx", "5/15/30-min Holt demand forecasting (/api/predictions)"],
                    ["15", "/v2x", "V2XAdvisory.jsx", "SAE J2735 SPaT & GLOSA speed advisory (/api/junctions/:id/spat)"],
                    ["16", "/alerts", "AlertsPage.jsx", "Real-time SSE alert feed & acknowledge/resolve (/api/alerts)"],
                    ["17", "/analysis", "VideoAnalysis.jsx", "Upload/select MP4 videos for batch YOLOv8 analysis (/api/analysis)"],
                    ["18", "/analytics", "TrafficAnalytics.jsx", "Traffic flow, speed & environmental charts (/api/traffic, /api/telemetry)"],
                    ["19", "/roads", "RoadDetails.jsx", "Per-road lane & historical reading details (/api/roads)"],
                    ["20", "/history", "AnalysisHistory.jsx", "Completed video analysis jobs & outputs (/api/analysis/jobs)"],
                    ["21", "/system", "SystemHealth.jsx", "Backend, AI Engine & hardware diagnostics (/api/system/health)"],
                ]),
                ("fig", os.path.join(SCR_DIR, "op1.PNG"), "Figure 10a: Captured STMS Application Interface Screenshot (op1.PNG)"),
                ("fig", os.path.join(SCR_DIR, "op3.PNG"), "Figure 10b: Captured STMS Operations & Analytics View Screenshot (op3.PNG)"),
            ],
        },
        {
            "num": "19",
            "title": "CHAPTER 19: TESTING AND VALIDATION",
            "blocks": [
                ("h2", "19.1 Multi-Tier Automated Test Results"),
                ("p", "All test suites were executed directly against the repaired codebase:"),
                ("table", ["Test ID", "Module / Suite", "Test Scope", "Actual Result", "Status"], [
                    ["TS-01", "SUMO Integration (test_sumo_integration.py)", "9 tests covering 12 scenarios: 4-way flow, red stop, green go, EW-heavy adaptive, surge, fairness, manual/auto, emergency, reset, disconnect, comparison", "Ran 9 tests in 55.269s — OK", "PASS"],
                    ["TS-02", "AI Modules (test_aitms_ai_modules.py)", "Accident, animal hazard, pedestrian, ANPR, violations, Dijkstra corridor, prediction, V2X, telemetry, Webster FSM, emergency, MultiStreamManager", "13 / 13 passed", "PASS"],
                    ["TS-03", "AI E2E Pipeline (test_aitms_e2e_pipeline.py)", "10-step full CV + signal + safety + prediction workflow", "10 / 10 steps passed", "PASS"],
                    ["TS-04", "Low-Latency Streaming (test_low_latency_streaming.py)", "MJPEG parser, latest-frame slot, stall/offline, reconnect, slow-AI skip", "5 / 5 passed", "PASS"],
                    ["TS-05", "Signal Engine (test_signal_engine.py)", "N=1..8 approaches, anti-starvation, emergency, fail-safe", "All assertions passed", "PASS"],
                    ["TS-06", "Backend API (test_aitms_backend_api.js)", "All REST endpoints, SSRF guard, ANPR regex, DB seed", "18 / 18 passed", "PASS"],
                    ["TS-07", "Root Vitest (npm test)", "CorridorFlow traffic engine, router, UI & MJPEG player", "8 files, 34 / 34 passed", "PASS"],
                    ["TS-08", "Live Node+FastAPI+SUMO HTTP E2E", "Ephemeral ports 5011/8011: start, status, pause, step, manual, emergency, stop, history", "sim_time=24, generated=5, history=15", "PASS"],
                    ["TS-09", "Frontend Production Build", "Vite 5.4.21 bundle compilation (`npm run build`)", "2383 modules built cleanly", "PASS"],
                ]),
            ],
        },
        {
            "num": "20",
            "title": "CHAPTER 20: EXPERIMENTAL RESULTS AND PERFORMANCE EVALUATION",
            "blocks": [
                ("h2", "20.1 Fixed-Time vs. Adaptive AI Comparison (Actual SUMO Run)"),
                ("p", "Using `SimulationRunner.run_comparison()` on the **East-West Heavy Traffic** scenario (76% East-West, 24% North-South, 120s simulation duration, identical random seed `42`, 55 generated vehicles across mixed Indian categories), the Adaptive AI controller outperformed Fixed-Time control across every measured metric:"),
                ("table", ["Performance Metric", "Fixed-Time (25s/25s)", "Adaptive AI", "Measured Improvement (%)"], [
                    ["Average Waiting Time (s)", "2.01", "1.87", "+6.97%"],
                    ["Total Waiting Time (s)", "2732.0", "2323.0", "+14.97%"],
                    ["Average Queue Length (m)", "4.78", "3.63", "+24.06%"],
                    ["Maximum Queue Length (m)", "61.0", "23.2", "+61.97%"],
                    ["Total Vehicle Stops", "32", "23", "+28.12%"],
                    ["Congestion Duration (s)", "5", "0", "+100.00%"],
                    ["Average Speed (km/h)", "34.28", "36.04", "+5.13%"],
                    ["Throughput (veh/hr)", "870.0", "960.0", "+10.34%"],
                    ["Vehicles Completed", "29", "32", "+10.34%"],
                ]),
                ("fig", os.path.join(DIAG_DIR, "fig10_comparison_results.png"), "Figure 11: Measured SUMO Comparison — Fixed-Time vs Adaptive AI (East-West Heavy, 120s)"),
                ("p", "Note: Nine built-in scenarios (`balanced`, `north_south_heavy`, `east_west_heavy`, `unequal`, `rush_hour`, `sudden_surge`, `night_low`, `emergency_priority`, `mixed_indian`) are ready for multi-seed experimental evaluation directly from the Comparison tab."),
            ],
        },
        {
            "num": "21",
            "title": "CHAPTER 21: ADVANTAGES AND APPLICATIONS",
            "blocks": [
                ("h2", "21.1 Practical Advantages and Use Cases"),
                ("p", "1. Safe Pre-Deployment Validation: Evaluates adaptive signal algorithms in SUMO before touching street infrastructure.\n2. Accessible Camera Ingestion: Reuses standard Android smartphones over Wi-Fi/RTSP instead of requiring specialized IP-CCTV hardware.\n3. Mixed-Traffic Awareness: Models heterogeneous Indian vehicle fleets (two-wheelers, auto-rickshaws, buses, trucks) in SUMO.\n4. Reproducible Academic Benchmarking: Seeded route generation enables fair, side-by-side Fixed-Time vs. Adaptive AI comparisons."),
            ],
        },
        {
            "num": "22",
            "title": "CHAPTER 22: LIMITATIONS AND CHALLENGES",
            "blocks": [
                ("h2", "22.1 Verified Current Limitations"),
                ("p", "As documented in `docs/limitations.md` and verified during audit: (1) Advisory Only — no physical traffic-light relay integration exists; (2) CPU Inference Speed — `yolov8n.pt` achieves ~5.0-6.7 FPS on 4-core CPUs via adaptive frame skipping; (3) Generic COCO Classes — `yolov8n.pt` does not natively classify auto-rickshaws or emergency vehicles in live video without custom weights (`EMERGENCY_MODEL_PATH`); (4) ANPR OCR is disabled in live video (`anpr: false` in `config.yaml`); (5) Speed accuracy in video mode requires 2-point perspective calibration; and (6) Simulation-to-Real Gap — SUMO models idealized lane geometry without weather or pedestrian jaywalking."),
            ],
        },
        {
            "num": "23",
            "title": "CHAPTER 23: FUTURE SCOPE",
            "blocks": [
                ("h2", "23.1 Planned Future Enhancements"),
                ("p", "Future work outside the current implementation includes: (1) Fine-tuning YOLOv8 on an Indian traffic & emergency dataset (auto-rickshaws, ambulances, fire engines); (2) Enabling real-time PaddleOCR/EasyOCR for ANPR; (3) Multi-intersection SUMO grid coordination with Reinforcement Learning (RL) agents; (4) Hardware-in-the-loop (HIL) testing with certified NEMA TS2 / NTCIP controllers after regulatory approval; and (5) Role-based access control (RBAC) and cloud deployment."),
            ],
        },
        {
            "num": "24",
            "title": "CHAPTER 24: CONCLUSION",
            "blocks": [
                ("h2", "24.1 Summary of Achievements"),
                ("p", "The Advanced Intelligent Traffic Management System (AITMS) successfully integrates real-time computer-vision traffic monitoring with an Eclipse SUMO + TraCI Digital Twin. Through 21 React dashboard routes, a Node.js/Express + WebSocket/SSE backend, and a Python FastAPI AI Engine, the system demonstrates duplicate-free vehicle counting, live mobile stream processing, and closed-loop adaptive signal control. Automated SUMO benchmarking confirms measurable reductions in waiting time (-6.97%), queue length (-24.06%), and stops (-28.12%) alongside higher throughput (+10.34%) on asymmetric traffic demand, establishing a reliable, reproducible foundation for smart urban mobility research."),
            ],
        },
    ]
