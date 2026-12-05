"""
Content module for the updated STMS Project Report in the HNBGU
B.Tech. Seventh Semester Major Project Report format.

Written in natural, uneven-rhythm engineering prose while keeping every
technical fact, file path, formula, metric, and limitation accurate.
"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DIAG_DIR = os.path.join(BASE_DIR, "diagrams")
SCR_DIR = os.path.join(BASE_DIR, "screenshots")

TITLE_META = {
    "title": "SMART TRAFFIC MANAGEMENT SYSTEM",
    "subtitle": "A PROJECT REPORT",
    "submitted_by": [
        "Mr. Chhotelal Kushwaha",
        "Mr. Arunabha Nag",
        "Ms. Shweta Maurya",
    ],
    "course": "Skill Course: SET/CS/SC/C704 – Major Project",
    "supervisor": "Under the supervision of Prof. Premnath",
    "degree_lines": [
        ("in Computer Science & Engineering", True),
        ("of", True),
        ("B.Tech. Seventh Semester", False),
        ("in", False),
    ],
    "dept": "Department of Computer Science & Engineering",
    "school": "School of Engineering and Technology",
    "university": "Hemvati Nandan Bahuguna Garhwal University (A Central University), Srinagar",
    "date": "December 2026",
}

ABSTRACT_PARAGRAPHS = [
    (
        "The Smart Traffic Management System (STMS) turns road video into vehicle counts, "
        "speed estimates, congestion levels, and suggested traffic-light timings. You can "
        "feed it a saved MP4 clip or connect live feeds from an Android phone (via IP "
        "Webcam over Wi-Fi or Tailscale, RTSP, or Larix Broadcaster with MediaMTX) or a "
        "public YouTube Live camera. Inside the Python engine, OpenCV grabs each frame "
        "and Ultralytics YOLOv8 spots cars, bikes, buses, and trucks. ByteTrack then "
        "assigns each vehicle a steady ID so the same car does not get counted twice. On "
        "simple 2D test animations where YOLO finds nothing, the tracker falls back to "
        "MOG2 background subtraction. A user-defined road polygon keeps off-road traffic "
        "out of the numbers, a tripwire line counts crossings in both directions (DIR A "
        "and DIR B), two-point calibration estimates speed in km/h, and ROI occupancy "
        "gives a congestion label along with an experimental Passenger Car Equivalent (PCE) "
        "score."
    ),
    (
        "Our earlier Phase 1 build only handled one recorded video at a time. In this "
        "updated version, the system tracks several roads and junctions together, picks "
        "green-light durations using Webster's delay formula inside a four-phase safety "
        "state machine (GREEN, YELLOW, ALL-RED, anti-starvation, and emergency override), "
        "and adds detectors for crashes, stray cattle, crosswalk pedestrians, Indian "
        "plate syntax, and rule violations. We also built a four-way intersection model in "
        "Eclipse SUMO using TraCI with nine traffic scenarios to test Fixed-Time control "
        "against our Adaptive AI controller. A Node.js/Express backend saves data to "
        "MongoDB (or memory if MongoDB is off) and powers a 21-page React dashboard plus "
        "the CorridorFlow AI static app. Every automated test suite passes. In the SUMO "
        "East-West heavy run, adaptive timing cut total wait time by 14.97% and peak "
        "queue length by 61.97%. Still, all signal lights are advisory only, live ANPR "
        "OCR is switched off, and the emergency and fuel-saving modules use simple "
        "heuristics."
    ),
]

ACKNOWLEDGEMENT_PARAGRAPHS = [
    (
        "We would like to thank our project guide, Prof. Premnath, Department of Computer "
        "Science and Engineering, Hemvati Nandan Bahuguna Garhwal University, for steering "
        "this work from the first prototype to the current build. His feedback pushed us "
        "to test every claim and be upfront about what is still unfinished."
    ),
    (
        "We are grateful to the Head of the Department and our CSE faculty for lab "
        "access and practical comments during our semester reviews."
    ),
    (
        "Thanks also to our classmates and department scholars for helping out during "
        "live camera trials and debugging sessions."
    ),
    (
        "Finally, this project builds on open-source software maintained by many "
        "developers: Python, OpenCV, Ultralytics YOLOv8, ByteTrack, PyTorch, FastAPI, "
        "Eclipse SUMO, Node.js, Express, MongoDB, React, Vite, Recharts, NetworkX, and "
        "Scikit-Learn."
    ),
]

ABBREVIATIONS = [
    ("AI", "Artificial Intelligence"),
    ("ANPR", "Automatic Number Plate Recognition"),
    ("API", "Application Programming Interface"),
    ("CCTV", "Closed-Circuit Television"),
    ("CLI", "Command Line Interface"),
    ("COCO", "Common Objects in Context"),
    ("CPU", "Central Processing Unit"),
    ("CRUD", "Create, Read, Update, Delete"),
    ("CSE", "Computer Science and Engineering"),
    ("EW", "East-West Signal Group"),
    ("FPS", "Frames Per Second"),
    ("FSM", "Finite State Machine"),
    ("GLOSA", "Green Light Optimal Speed Advisory"),
    ("GUI", "Graphical User Interface"),
    ("HNBGU", "Hemvati Nandan Bahuguna Garhwal University"),
    ("HSV", "Hue, Saturation, Value"),
    ("HTTP", "Hypertext Transfer Protocol"),
    ("IoU", "Intersection over Union"),
    ("JSON", "JavaScript Object Notation"),
    ("KPI", "Key Performance Indicator"),
    ("MAE / MAPE", "Mean Absolute Error / Mean Absolute Percentage Error"),
    ("MJPEG", "Motion JPEG"),
    ("MOG2", "Mixture of Gaussians Background Subtractor"),
    ("NS", "North-South Signal Group"),
    ("OCR", "Optical Character Recognition"),
    ("PCE", "Passenger Car Equivalent"),
    ("REST", "Representational State Transfer"),
    ("RMSE", "Root Mean Square Error"),
    ("ROI", "Region of Interest"),
    ("RSU", "Roadside Unit"),
    ("RTSP / RTSPS", "Real-Time Streaming Protocol / Secure"),
    ("SPaT", "Signal Phase and Timing"),
    ("SSE", "Server-Sent Events"),
    ("SSRF", "Server-Side Request Forgery"),
    ("STMS", "Smart Traffic Management System"),
    ("SUMO", "Simulation of Urban MObility"),
    ("TraCI", "Traffic Control Interface"),
    ("UI", "User Interface"),
    ("V2X", "Vehicle-to-Everything"),
    ("VANET", "Vehicular Ad-hoc Network"),
    ("VPH", "Vehicles Per Hour"),
    ("WS", "WebSocket"),
    ("YOLO", "You Only Look Once"),
]

REFERENCES = [
    "[1] J. Redmon, S. Divvala, R. Girshick, and A. Farhadi, \"You Only Look Once: Unified, Real-Time Object Detection,\" in Proc. IEEE Conf. Computer Vision and Pattern Recognition (CVPR), 2016, pp. 779–788, doi: 10.1109/CVPR.2016.91.",
    "[2] A. Bochkovskiy, C. Y. Wang, and H. Y. M. Liao, \"YOLOv4: Optimal Speed and Accuracy of Object Detection,\" arXiv preprint arXiv:2004.10934, 2020.",
    "[3] Y. Zhang, P. Sun, Y. Jiang, D. Yu, F. Weng, Z. Yuan, P. Luo, W. Liu, and X. Wang, \"ByteTrack: Multi-Object Tracking by Associating Every Detection Box,\" in Proc. European Conf. Computer Vision (ECCV), 2022, pp. 1–21.",
    "[4] G. Jocher, A. Chaurasia, and J. Qiu, \"Ultralytics YOLOv8 Documentation,\" Ultralytics, 2023. [Online]. Available: https://docs.ultralytics.com. [Accessed: Dec. 2026].",
    "[5] F. V. Webster, \"Traffic Signal Settings,\" Road Research Technical Paper No. 39, Road Research Laboratory, London, UK, HMSO, 1958.",
    "[6] P. A. Lopez et al., \"Microscopic Traffic Simulation using SUMO,\" in Proc. IEEE Intelligent Transportation Systems Conf. (ITSC), 2018, pp. 2575–2582. [Online]. Available: https://sumo.dlr.de/docs/. [Accessed: Dec. 2026].",
    "[7] Eclipse SUMO, \"TraCI (Traffic Control Interface) Documentation,\" Eclipse Foundation. [Online]. Available: https://sumo.dlr.de/docs/TraCI.html. [Accessed: Dec. 2026].",
    "[8] OpenCV, \"OpenCV Documentation,\" [Online]. Available: https://docs.opencv.org. [Accessed: Dec. 2026].",
    "[9] S. Ramirez, \"FastAPI Framework Documentation,\" [Online]. Available: https://fastapi.tiangolo.com. [Accessed: Dec. 2026].",
    "[10] OpenJS Foundation, \"Node.js and Express.js Documentation,\" [Online]. Available: https://nodejs.org/docs and https://expressjs.com. [Accessed: Dec. 2026].",
    "[11] MongoDB Inc., \"MongoDB Atlas & Mongoose Documentation,\" [Online]. Available: https://www.mongodb.com/docs/atlas. [Accessed: Dec. 2026].",
    "[12] Meta Open Source & Recharts, \"React (v18) and Recharts Documentation,\" [Online]. Available: https://react.dev and https://recharts.org. [Accessed: Dec. 2026].",
    "[13] SAE International, \"J2735: V2X Communications Message Set Dictionary,\" SAE Standard, 2020.",
]


def get_chapters():
    """Return ordered chapters matching the HNBGU report structure."""
    return [
        {
            "num": "1",
            "title": "CHAPTER 1: INTRODUCTION",
            "blocks": [
                ("p", (
                    "Road demand shifts constantly from morning rush hour to late night. "
                    "Anyone looking after a busy stretch needs basic facts: how many vehicles "
                    "passed, how fast they moved, and whether a tailback is building. Doing "
                    "that by hand with a clipboard or staring at CCTV monitors does not scale. "
                    "Object detectors like YOLO [1]–[4] now run fast enough on normal PCs to "
                    "automate the counting and feed live queue numbers into signal timing."
                )),
                ("p", (
                    "STMS is our attempt to build that pipeline end to end. It reads saved "
                    "clips or live streams and outputs counts, speeds, alerts, and suggested "
                    "signal phases. Compared to our first Phase 1 submission, the current build "
                    "ties together phone and CCTV streaming, YOLOv8 + ByteTrack vision with "
                    "Indian-road hazard checks, a Node.js and MongoDB server, a 21-page React "
                    "dashboard, and an Eclipse SUMO digital twin."
                )),
                ("h2", "1.1 Background and Motivation"),
                ("p", (
                    "Existing traffic tools rarely fit together for a small team. Maps apps "
                    "guide drivers, road loops only sense one spot in the asphalt, and vendor "
                    "camera boxes are locked down."
                )),
                ("p", (
                    "Five headaches pushed us to grow the project past Phase 1. First, "
                    "per-frame boxes do not give vehicle motion, so we needed a tracker. "
                    "Second, parked cars or side lanes ruin local counts unless masked by a "
                    "road polygon. Third, Indian roads mix buses, bikes, stray cattle, and "
                    "pedestrians, so simple vehicle tallies miss real hazards. Fourth, buying "
                    "four commercial IP cameras for testing was out of budget, so we wired up "
                    "ordinary Android phones instead. Fifth, nobody should trust an adaptive "
                    "signal rule without testing it in a simulator like SUMO first."
                )),
                ("h2", "1.2 Project Overview"),
                ("p", (
                    "You can run STMS on saved videos or live camera feeds. In batch mode, "
                    "you pick a sample clip or upload an MP4, AVI, or MOV file, type a road "
                    "and camera ID, and watch the frame progress bar until an annotated H.264 "
                    "video comes out. In live mode, the Phone Streams page accepts up to eight "
                    "feeds from Android IP Webcam (Wi-Fi or Tailscale), RTSP, MediaMTX RTMP, "
                    "or YouTube Live links. The Live Control Room then displays live counts, "
                    "speeds, queues, and recommended RED/YELLOW/GREEN phases, while the SUMO "
                    "Simulation tab benchmarks Fixed-Time vs. Adaptive AI control."
                )),
                ("h3", "1.2.1 Core Features"),
                ("bullet", "Detects cars, motorbikes, buses, and trucks using pre-trained Ultralytics YOLOv8 (yolov8n.pt)."),
                ("bullet", "Tracks vehicles with persistent IDs via ByteTrack, with an automatic MOG2 fallback for synthetic animations."),
                ("bullet", "Filters detections using a polygonal road ROI, counts directional crossings (DIR A / DIR B) via a 2D cross product, and estimates speed from 2-point calibration."),
                ("bullet", "Streams live feeds from Android phones (IP Webcam over Wi-Fi or Tailscale), RTSP, MediaMTX, and YouTube Live using a bounded queue (maxsize=2) and adaptive frame skipping."),
                ("bullet", "Computes adaptive green times with Webster's formula inside a 4-phase safety state machine (GREEN, YELLOW, ALL-RED), complete with anti-starvation and emergency preemption."),
                ("bullet", "Includes vision and corridor modules for accident detection, stray cattle isolation, pedestrian crosswalk extensions, Indian plate regex checks, violation logs, Dijkstra green-wave routing, Holt forecasting, and V2X SPaT/GLOSA."),
                ("bullet", "Simulates a 4-way intersection in Eclipse SUMO + TraCI with 7 Indian vehicle classes, 9 scenarios, and automated Fixed-Time vs. Adaptive AI comparisons."),
                ("bullet", "Provides a 21-route React 18 dashboard, WebSocket/SSE live updates, and the standalone CorridorFlow AI static app."),
                ("h3", "1.2.2 Target Users"),
                ("bullet", "Traffic operators who want live counts, queue lengths, and advisory signal timings on one screen."),
                ("bullet", "Students and researchers looking for an open vision + SUMO testbed they can read and modify."),
                ("bullet", "Local authorities testing low-cost camera monitoring using existing CCTV or phone cameras."),
                ("h2", "1.3 Status at the Time of Submission"),
                ("p", (
                    "Since our Stage 1 report, we finished and tested multi-phone live "
                    "streaming, multi-junction adaptive signal logic, safety detectors, and "
                    "the SUMO + TraCI digital twin. Phases 1, 2, and 4 all work end to end "
                    "and pass automated tests. Phase 3 V2X SPaT/GLOSA and green-wave routing "
                    "work as HTTP JSON advisory endpoints."
                )),
                ("p", (
                    "To be completely clear about the gaps: all signal lights in the UI are "
                    "virtual recommendations and never drive real street hardware. Live ANPR "
                    "OCR is disabled (anpr: false in config.yaml), so that module only checks "
                    "Indian plate syntax. Emergency detection uses HSV color rules rather than "
                    "custom-trained weights, and environmental savings rely on standard "
                    "literature constants when field history is missing."
                )),
            ],
        },
        {
            "num": "2",
            "title": "CHAPTER 2: LITERATURE REVIEW",
            "blocks": [
                ("p", (
                    "Before building STMS, we grouped existing traffic tools into six "
                    "categories and reviewed the vision, signal-timing, and simulation "
                    "methods we wanted to reuse."
                )),
                ("p", (
                    "Navigation-based traffic information. Google Maps and Waze estimate "
                    "travel time from phone GPS and user reports. They help drivers pick "
                    "routes, not inspect a single camera feed."
                )),
                ("p", (
                    "Roadside sensor-based monitoring. Inductive loops, radar units, and "
                    "Econolite controllers measure spot speed and presence, but require "
                    "roadwork or gantry mounts."
                )),
                ("p", (
                    "Video-based traffic detection and analytics. Products like Miovision "
                    "Detection and TrafficLink pull counts and classes straight from video. "
                    "Weather, glare, and occlusion affect every vision tool, and STMS sits in "
                    "this family as an open academic build."
                )),
                ("p", (
                    "Traffic intelligence and network analytics. TomTom Traffic and TomTom "
                    "MOVE summarize regional flow and congestion trends using commercial "
                    "probe data."
                )),
                ("p", (
                    "Adaptive traffic signal control. SCOOT and SCATS adjust green splits "
                    "from street detectors, though they require compatible cabinets and "
                    "proprietary tuning."
                )),
                ("p", (
                    "Connected-vehicle and V2X systems. Cohda Wireless RSUs broadcast SAE "
                    "J2735 SPaT and safety alerts to vehicles equipped with DSRC or C-V2X "
                    "radios."
                )),
                ("p", (
                    "Detection, tracking, signal timing, and simulation methods. YOLO [1]–[2] "
                    "made single-pass detection fast enough for video, and YOLOv8 [4] runs "
                    "well on standard CPUs. ByteTrack [3] matches both high- and "
                    "low-confidence boxes across frames via a Kalman filter and Hungarian "
                    "assignment so tracks survive short occlusions. For signals, Webster's "
                    "equation [5] picks cycle length from approach flow ratios. Finally, "
                    "Eclipse SUMO and TraCI [6]–[7] let our Python controller read simulated "
                    "queues step by step."
                )),
                ("table_caption", "Table I. Comparison of Existing Traffic Management Approaches"),
                ("table", ["Category", "Examples", "Main capabilities", "Considerations / limitations"], [
                    ["Navigation-based traffic information", "Google Maps; Waze", "Live traffic, route planning, travel-time estimates", "Built for road users, not camera-based junction analytics"],
                    ["Roadside sensor-based monitoring", "Inductive loops; radar; Econolite", "Presence, point counts, speed, signal inputs", "High civil installation and maintenance cost"],
                    ["Video-based detection and analytics", "Miovision Detection; TrafficLink", "Road-user detection, classification, monitoring", "Affected by occlusion, lighting, camera angle, weather"],
                    ["Traffic intelligence & network analytics", "TomTom Traffic; TomTom MOVE", "Corridor flow, travel-time, congestion patterns", "Depends on probe coverage and commercial licensing"],
                    ["Adaptive signal control", "SCOOT; SCATS", "Traffic-responsive signal coordination and timing", "Needs compatible street-cabinet hardware"],
                    ["Connected-vehicle and V2X", "Cohda Wireless; RSUs", "Safety messages, SPaT/GLOSA communication", "Needs V2X transceivers and roadside infrastructure"],
                ]),
                ("h2", "Research Gap and Project Motivation"),
                ("p", (
                    "Most commercial tools are closed-source and pricey for a single-junction "
                    "test. We focused on four practical gaps: masking counts to the real road "
                    "with polygons, handling mixed classes and road hazards, taking live "
                    "feeds from normal phones or YouTube cams, and testing signal rules inside "
                    "SUMO before touching real streets."
                )),
                ("h2", "Open Risks"),
                ("p", (
                    "Four risks still stand. First, PCE weights and fuel/CO2 numbers are not "
                    "field-calibrated. Second, two-point speed assumes a flat road, so "
                    "oblique camera angles skew speed. Third, COCO YOLOv8 weights lack native "
                    "auto-rickshaw and Indian ambulance classes. Fourth, our benchmarks come "
                    "from SUMO and phone/recorded streams rather than live city cabinets."
                )),
            ],
        },
        {
            "num": "3",
            "title": "CHAPTER 3: PROBLEM FORMULATION",
            "blocks": [
                ("p", (
                    "Our core question is simple: How can saved and live road video be "
                    "turned into steady, road-masked, hazard-aware traffic data, and safely "
                    "tested with adaptive signals and simulation?"
                )),
                ("bullet", "Frames are not movement: single-frame boxes do not track paths. We use ByteTrack (with MOG2 fallback) to hold persistent IDs."),
                ("bullet", "Off-road detections skew counts: cars on nearby streets distort numbers. We filter by bottom-center anchor points inside a road polygon."),
                ("bullet", "Raw counts ignore mixed traffic and hazards: bikes, buses, cattle, and pedestrians behave differently. We separate classes, compute PCE, and add hazard detectors."),
                ("bullet", "Untested signal rules are risky: adaptive logic needs safe bounds. We enforce a 4-phase state machine and test it inside SUMO + TraCI."),
                ("h2", "3.1 Objectives"),
                ("bullet", "Detect and track vehicles across recorded MP4s and live phone/RTSP/YouTube streams using YOLOv8 and ByteTrack."),
                ("bullet", "Mask detections to a configurable road ROI, count directional line crossings, and estimate speed via 2-point calibration."),
                ("bullet", "Run multi-junction Webster adaptive signal control with YELLOW/ALL-RED interlocks and emergency preemption."),
                ("bullet", "Add safety and corridor modules for accidents, stray animals, crosswalks, Indian plate syntax, violations, green-wave routing, forecasting, and V2X SPaT/GLOSA."),
                ("bullet", "Build a 4-way Eclipse SUMO + TraCI digital twin to compare Fixed-Time and Adaptive AI controllers across multiple scenarios."),
                ("bullet", "Tie everything into a Node.js/Express + MongoDB backend and a 21-route React dashboard backed by automated tests."),
                ("h2", "3.2 Scope"),
                ("p", (
                    "This build includes batch MP4 processing with H.264 output, live "
                    "multi-phone/RTSP/YouTube streaming, the Control Room, multi-junction "
                    "adaptive signals, safety and violation checks, the 9-scenario SUMO "
                    "Digital Twin, the 21-page React app, and the CorridorFlow AI static tool."
                )),
                ("p", (
                    "Street-cabinet relays, custom Indian vehicle/emergency YOLO training, "
                    "live plate OCR, and user RBAC accounts are left for later."
                )),
                ("h2", "3.3 Four-Phase Project Roadmap"),
                ("p", (
                    "Figure 3.1 maps out our four phases. Phases 1, 2, and 4 are built and "
                    "verified, while Phase 3 (V2X SPaT/GLOSA and green-wave routing) runs as "
                    "an HTTP JSON advisory prototype."
                )),
                ("fig", os.path.join(DIAG_DIR, "fig_roadmap_updated.png"), "Figure 3.1 Four-Phase Project Roadmap (Updated Implementation Status)"),
            ],
        },
        {
            "num": "4",
            "title": "CHAPTER 4: IMPLEMENTATION",
            "blocks": [
                ("h2", "4.1 Technology Stack"),
                ("p", (
                    "Here is the exact software stack we used across the AI engine, backend, "
                    "database, frontend, and SUMO simulation (Table II)."
                )),
                ("table_caption", "Table II. Technology Stack Summary"),
                ("table", ["Component", "Technology & Verified Version", "Status"], [
                    ["AI Engine & API", "Python 3.13.9, FastAPI, Uvicorn", "Built & Verified"],
                    ["Video & Vision", "OpenCV 5.0.0, Ultralytics YOLOv8 (8.4.172), PyTorch 2.14.1, FFmpeg", "Built & Verified"],
                    ["Tracking", "ByteTrack (Kalman + Hungarian) with MOG2 fallback", "Built & Verified"],
                    ["Digital Twin Simulation", "Eclipse SUMO, TraCI, netconvert, custom Python controllers", "Built & Verified"],
                    ["Graph & Forecasting", "NetworkX 3.7, Scikit-Learn 1.9.0, SciPy, Pandas 3.0.3", "Built & Verified"],
                    ["Backend API & Realtime", "Node.js v24.14.0, Express 4.19.2, WebSocket (ws), SSE, Multer", "Built & Verified"],
                    ["Database", "MongoDB / Mongoose with automatic in-memory DBStore fallback", "Built & Verified"],
                    ["Frontend Dashboard", "React 18.3.1, Vite 5.4.21, React Router 6.23.1, Recharts, Lucide", "Built & Verified"],
                    ["Live Stream Ingest", "IP Webcam HTTP/MJPEG, RTSP/RTSPS, yt-dlp, MediaMTX RTMP", "Built & Verified"],
                    ["Physical Signal Relays", "NEMA TS2 / Model-170 GPIO hardware", "Not Implemented (Advisory Only)"],
                ]),
                ("h2", "4.2 System Architecture"),
                ("p", (
                    "STMS is split into four separate layers talking over REST JSON, MJPEG, "
                    "WebSockets, and SSE (Figure 4.1)."
                )),
                ("fig", os.path.join(DIAG_DIR, "fig01_system_architecture.png"), "Figure 4.1 System Architecture of Updated STMS"),
                ("h3", "4.2.1 Layer 1: Input, Live Stream & Video Acquisition"),
                ("p", (
                    "Layer 1 pulls in saved clips (.mp4, .avi, .mov) and live streams. For "
                    "phones, mobile_stream_ingest.py reads MJPEG or RTSP from Android IP "
                    "Webcam, DroidCam, MediaMTX, or YouTube Live (via yt-dlp). A small "
                    "latest-frame slot (maxsize=2) drops stale frames when CPU gets busy, and "
                    "flags STALLED (>5s) or OFFLINE (>30s) before reconnecting."
                )),
                ("h3", "4.2.2 Layer 2: AI Perception, Safety Heads, Adaptive Signal & SUMO Engine"),
                ("p", (
                    "FastAPI (port 8000) runs YOLOv8 + ByteTrack, ROI masking, line counting, "
                    "and speed estimation. For live junctions, multi_stream_manager.py manages "
                    "1 to 8 streams with adaptive frame skipping (skip 2..8), runs safety "
                    "checks, and feeds AdaptiveSignalController. Separately, "
                    "ai-engine/simulation/ drives Eclipse SUMO over TraCI."
                )),
                ("h3", "4.2.3 Layer 3: Backend Service, Real-Time Streaming & Data Persistence"),
                ("p", (
                    "Our Express server (port 5000) exposes 17 API route groups for roads, "
                    "cameras, traffic, analysis, junctions, incidents, hazards, violations, "
                    "ANPR, corridors, predictions, alerts, telemetry, streams, live overview, "
                    "emergency dispatch, and SUMO simulation. It pushes live data over "
                    "WebSocket (/ws/live) and SSE, checks CORS, path-traversal, SSRF, and "
                    "stream tokens, and stores 15 Mongoose models in MongoDB or DBStore."
                )),
                ("h3", "4.2.4 Layer 4: Presentation & Operations Dashboard"),
                ("p", (
                    "The React 18 + Vite UI (port 3000) gives operators 21 routed pages for "
                    "live control, phone setup, video upload, SUMO digital twin charts, "
                    "safety/accident views, enforcement logs, V2X advisory, and system health."
                )),
                ("h2", "4.3 Key Modules"),
                ("p", "Table III breaks down each module's inputs, techniques, and outputs."),
                ("table_caption", "Table III. Module Roles, Inputs, Techniques and Outputs"),
                ("table", ["Module", "Input", "Technique", "Output"], [
                    ["Frame & Stream Ingest", "MP4/AVI/MOV, MJPEG, RTSP, YouTube", "OpenCV, yt-dlp, bounded queue (maxsize=2)", "Normalized RGB frames & stream health"],
                    ["Detection & Tracking", "RGB frames", "YOLOv8n + ByteTrack (MOG2 fallback)", "Bounding boxes, classes, persistent IDs"],
                    ["Spatial & Line Counting", "Tracks, ROI polygon, line P1-P2", "Point-in-polygon + 2D vector cross product", "Directional counts (DIR A / DIR B)"],
                    ["Speed, Density & PCE", "Tracks, 2-pt calibration", "Pixel-to-meter scale, ROI occupancy, PCE", "Speed (km/h), density, congestion state"],
                    ["Adaptive Signal Engine", "Per-approach queue & flow", "Webster formula + 4-phase FSM interlocks", "Advisory GREEN/YELLOW/ALL-RED decisions"],
                    ["Safety & Vision Heads", "Tracks, ROIs, plate crops", "Kinematic IoU, COCO 0/16-19, regex, heading", "Accident, cattle, pedestrian, violation events"],
                    ["Corridor & Forecasting", "Network graph, count history", "NetworkX Dijkstra, Holt exponential smoothing", "Green-wave path, 5/15/30m forecasts"],
                    ["SUMO Digital Twin", "Network XML, 9 scenarios", "TraCI step loop (Fixed, Webster, Max-Pressure)", "Delay, queue, stops, throughput benchmarks"],
                ]),
                ("h3", "4.3.1 Vehicle Detection & Multi-Object Tracking"),
                ("p", (
                    "YOLOv8n (yolov8n.pt) spots cars, motorbikes, buses, and trucks after "
                    "confidence filtering and NMS. ByteTrack links boxes between frames using "
                    "Kalman prediction and Hungarian matching so every vehicle keeps one ID. "
                    "When a synthetic 2D clip gives zero YOLO hits, tracker.py switches to "
                    "MOG2 background subtraction."
                )),
                ("h3", "4.3.2 Spatial Filtering, Line Crossing & Speed Estimation"),
                ("p", (
                    "A vehicle is kept only if its bottom-center point sits inside the road "
                    "polygon. A tripwire line (P1, P2) uses a 2D cross product to count DIR A "
                    "and DIR B crossings once per ID. Speed comes from 2-point pixel-to-meter "
                    "scaling and is marked (Calib) when calibrated or (Est) otherwise."
                )),
                ("h3", "4.3.3 Density, Congestion & Exploratory PCE"),
                ("p", (
                    "ROI occupancy and stopped queues map to LOW, MODERATE, HIGH, or SEVERE "
                    "congestion. An exploratory PCE score weights buses and trucks above bikes "
                    "to reflect road space usage."
                )),
                ("h3", "4.3.4 Multi-Phone Live Streaming & Control Room"),
                ("p", (
                    "PhoneStreams.jsx and LiveControlRoom.jsx let you probe phone URLs "
                    "(guarded against SSRF), draw calibration points on a snapshot, and "
                    "watch live annotated MJPEG feeds (/api/streams/:id/annotated.mjpeg). If "
                    "a feed drops, the controller falls back to fixed splits or FAIL-SAFE MODE."
                )),
                ("fig", os.path.join(DIAG_DIR, "fig04_mobile_streaming_arch.png"), "Figure 4.2a Low-Latency Multi-Phone Live Streaming Architecture"),
                ("h3", "4.3.5 Adaptive Signal Control & Safety State Machine"),
                ("p", (
                    "AdaptiveSignalController sets green times with Webster's formula "
                    "C0 = (1.5L + 5) / (1 - Y), clamped between 15s and 75s. SignalStateMachine "
                    "enforces GREEN -> YELLOW -> ALL-RED -> NEXT GREEN, blocks opposing greens, "
                    "caps red wait time, and handles emergency overrides."
                )),
                ("fig", os.path.join(DIAG_DIR, "fig05_signal_state_machine.png"), "Figure 4.2b Safe Four-Phase Signal State Machine & Interlocks"),
                ("h3", "4.3.6 Specialized Vision, Enforcement & Corridor Modules"),
                ("p", (
                    "Nine extra modules sit in the AI engine: accident_detector.py (sudden "
                    "drop from >35 to 0 km/h plus IoU >0.25 for >8s), animal_hazard_detector.py "
                    "(COCO classes 16–19 kept out of vehicle queues), pedestrian_safety_detector.py "
                    "(COCO class 0 in crosswalk ROI for +5 to 10s walk time), anpr_detector.py "
                    "(CLAHE+Otsu preprocessing and Indian plate regex; live OCR off), "
                    "violation_detector.py (red-light, wrong-way >120 deg, helmet/triple-ride "
                    "heuristics), green_corridor_router.py (NetworkX Dijkstra), prediction_engine.py "
                    "(Holt smoothing at 5/15/30 min), v2x_spat_glosa.py (HTTP JSON SPaT/GLOSA), "
                    "and environmental_telemetry.py."
                )),
                ("h3", "4.3.7 SUMO & TraCI Digital Twin Simulation"),
                ("p", (
                    "In ai-engine/simulation/, we modeled a 4-way junction (intersection.net.xml: "
                    "250m arms, 3 lanes per side, 50 km/h, 16 TLS links) with 7 Indian vehicle "
                    "classes (car, motorcycle, auto_rickshaw, bus, truck, emergency, bicycle) "
                    "and 9 scenarios (balanced, north_south_heavy, east_west_heavy, unequal, "
                    "rush_hour, sudden_surge, night_low, emergency_priority, mixed_indian). "
                    "You can step through Fixed-Time, Webster Adaptive, or Max-Pressure live "
                    "or run headless comparisons."
                )),
                ("fig", os.path.join(DIAG_DIR, "fig06_sumo_traci_loop.png"), "Figure 4.2c Eclipse SUMO & TraCI Closed-Loop Digital Twin Architecture"),
                ("h3", "4.3.8 CorridorFlow AI Arterial Simulator"),
                ("p", (
                    "The root folder also holds CorridorFlow AI (index.html, src/*.js, "
                    "api/analyze.js), a static 4-junction corridor app testing Edge vs. Cloud "
                    "AI routing, emergency preemption, and optional Gemini forecasting."
                )),
                ("h2", "4.4 System Workflow"),
                ("p", (
                    "Figure 4.2 follows one full pass from video or stream capture through AI "
                    "inference, signal logic, database storage, and dashboard charts."
                )),
                ("fig", os.path.join(DIAG_DIR, "fig02_data_flow_pipeline.png"), "Figure 4.2 End-to-End System Workflow and Data Flow Pipeline"),
                ("h2", "4.5 User Flow"),
                ("p", (
                    "For the operator, work happens in four steps (Figure 4.3): pick a clip "
                    "or connect a live stream, run detection and tracking, engage adaptive "
                    "signals or SUMO simulation, and check the live Control Room."
                )),
                ("fig", os.path.join(DIAG_DIR, "fig_user_flow_updated.png"), "Figure 4.3 Updated User Flow Diagram"),
                ("h2", "4.6 Design Decisions"),
                ("bullet", "Separate layers: Python AI/SUMO, Node.js persistence, and React UI talk over REST, WebSocket, and SSE."),
                ("bullet", "Track before counting: counting unique IDs across a line prevents frame-by-frame duplicates."),
                ("bullet", "Bounded queues: dropping stale frames (maxsize=2) keeps live video responsive on CPU."),
                ("bullet", "Mandatory clearance states: YELLOW and ALL-RED intervals always run before switching greens."),
                ("bullet", "In-memory DB fallback: demos and tests work even when MongoDB is not running."),
                ("bullet", "Advisory-only boundary: signal states never touch physical traffic-light hardware."),
            ],
        },
        {
            "num": "5",
            "title": "CHAPTER 5: RESULT ANALYSIS",
            "blocks": [
                ("h2", "5.1 Test Setup"),
                ("p", (
                    "We tested the updated build on Python 3.13.9, Node.js v24.14.0, Vite "
                    "5.4.21, and Eclipse SUMO/TraCI. Inputs included saved MP4 clips (v1.mp4, "
                    "tv2.mp4, v3.mp4, traffic_road_01.mp4), a live Moto G32 Android phone "
                    "stream over Tailscale, 4-stream local MJPEG feeds "
                    "(tools/fake_phone_streams/run.py), backend API tests, AI and SUMO "
                    "integration suites, CorridorFlow Vitest checks, and a full Vite build."
                )),
                ("h2", "5.2 Observed Output"),
                ("p", (
                    "Figures 5.1 through 5.10 are real screenshots from our running system "
                    "using a live Moto G32 Tailscale phone camera, the Node.js/MongoDB "
                    "backend, the Python YOLOv8 + ByteTrack engine, and the SUMO Digital Twin."
                )),
                ("fig", os.path.join(SCR_DIR, "out01_main_dashboard_day.jpg"), "Figure 5.1 Main Dashboard (Corridor Traffic Monitor, Day Mode) Showing KPI Cards, Stream Controls, and Time-Series Readings"),
                ("fig", os.path.join(SCR_DIR, "out02_live_monitoring_day.jpg"), "Figure 5.2 Live Camera Monitoring & Real AI Detections (Day Mode) with Moto G32 Tailscale Feed, ROI, and Tracked Object #1652"),
                ("fig", os.path.join(SCR_DIR, "out03_adaptive_signals_day.jpg"), "Figure 5.3 4-Way Intersection Control Simulator (Adaptive Signals, Day Mode) with Webster Green Allocations and Emergency Pre-emption"),
                ("fig", os.path.join(SCR_DIR, "out04_video_analysis_day.png"), "Figure 5.4 Video Analysis Console (Day Mode) for Offline MP4 Upload, Preloaded CCTV Streams, and H.264 Output Playback"),
                ("fig", os.path.join(SCR_DIR, "out05_corridor_analytics_day.jpg"), "Figure 5.5 Corridor Traffic Analytics (Day Mode) Showing Volume Flow Rate (veh/h), Vehicle Breakdown, and Aggregated Window Log"),
                ("fig", os.path.join(SCR_DIR, "out06_phone_streams.jpg"), "Figure 5.6 Phone Streams Registration & Snapshot Calibration Helper for Moto G32 Tailscale IP Webcam"),
                ("fig", os.path.join(SCR_DIR, "out07_camera_setup.jpg"), "Figure 5.7 Camera Setup & Hardware Management Showing Online Mobile (Tailscale) and Fixed CCTV Devices"),
                ("fig", os.path.join(SCR_DIR, "out08_sumo_simulation.jpg"), "Figure 5.8 SUMO Digital Twin (Live TraCI Positions) Running AI Adaptive (Webster + Demand) on 4-Way Intersection"),
                ("fig", os.path.join(SCR_DIR, "out09_video_analysis_night.png"), "Figure 5.9 Video Analysis Console (Night Mode) Configured for ROAD001 / CAM001 Batch Analysis"),
                ("fig", os.path.join(SCR_DIR, "out10_system_health.jpg"), "Figure 5.10 System Health Diagnostics Showing Live Python AI Engine, Host CPU/RAM, MongoDB, and Environmental Telemetry"),
                ("p", (
                    "We also ran a headless SUMO comparison (SimulationRunner.run_comparison) "
                    "on East-West Heavy traffic (76% East-West, 24% North-South, 120s run, "
                    "seed 42, 55 vehicles). Table IV and Figure 5.11 show that Webster "
                    "Adaptive AI beat Fixed-Time (25s/25s) on every metric."
                )),
                ("table_caption", "Table IV. Measured SUMO Comparison — Fixed-Time vs. Adaptive AI (East-West Heavy, 120s)"),
                ("table", ["Performance Metric", "Fixed-Time (25s/25s)", "Adaptive AI (Webster)", "Measured Improvement (%)"], [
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
                ("fig", os.path.join(DIAG_DIR, "fig10_comparison_results.png"), "Figure 5.11 Measured SUMO Comparison Results — Fixed-Time vs. Adaptive AI"),
                ("p", (
                    "Table V summarizes all automated test suites run against the repo; every "
                    "suite passed."
                )),
                ("table_caption", "Table V. Automated Test Suite Verification Summary"),
                ("table", ["Test ID", "Suite / File", "Scope", "Observed Result", "Status"], [
                    ["TS-01", "test_sumo_integration.py", "9 tests across 12 scenarios (flow, red/green, adaptive, surge, fairness, emergency, comparison)", "9 tests passed in 55.269s", "PASS"],
                    ["TS-02", "test_aitms_ai_modules.py", "Accident, cattle, pedestrian, ANPR regex, violations, Dijkstra, Holt, V2X, Webster FSM, MultiStream", "13 / 13 passed", "PASS"],
                    ["TS-03", "test_aitms_e2e_pipeline.py", "10-step full CV + signal + safety + prediction workflow", "10 / 10 steps passed", "PASS"],
                    ["TS-04", "test_low_latency_streaming.py", "MJPEG parser, latest-frame slot, stall/offline, reconnect, slow-AI skip", "5 / 5 passed", "PASS"],
                    ["TS-05", "test_signal_engine.py", "1..8 approaches, anti-starvation, emergency preemption, fail-safe", "All assertions passed", "PASS"],
                    ["TS-06", "test_aitms_backend_api.js", "REST endpoints, SSRF guard, ANPR regex, DB seed/in-memory fallback", "18 / 18 passed", "PASS"],
                    ["TS-07", "Root Vitest (npm test)", "CorridorFlow traffic engine, router, UI & MJPEG player", "8 files, 34 / 34 passed", "PASS"],
                    ["TS-08", "Live Node+FastAPI+SUMO E2E", "Ephemeral ports 5011/8011: start, pause, step, manual, emergency, stop, history", "sim_time=24, generated=5", "PASS"],
                    ["TS-09", "Frontend Vite Build", "Vite 5.4.21 production compilation (npm run build)", "2,383 modules built cleanly", "PASS"],
                ]),
                ("h2", "5.3 Implementation Status"),
                ("p", (
                    "Table VI shows the current status of each module based on direct code checks."
                )),
                ("table_caption", "Table VI. Implementation Status of Each Module"),
                ("table", ["Module", "Status", "Verification / Notes"], [
                    ["Offline video ingestion & H.264 annotated MP4", "Working", "Verified with YOLOv8 + ByteTrack + FFmpeg"],
                    ["Multi-phone live streaming (IP Webcam/RTSP/YT)", "Working", "Verified with bounded queue & fake_phone_streams"],
                    ["Multi-road & multi-junction isolation", "Working", "Verified across 1–8 approaches"],
                    ["Webster adaptive signal engine & 4-phase FSM", "Working (Advisory)", "Enforces YELLOW/ALL-RED; no hardware relay"],
                    ["SUMO + TraCI Digital Twin & Comparison", "Working", "9 scenarios, 3 controllers, 9/9 tests pass"],
                    ["Express REST, WebSocket, SSE & DBStore", "Working", "18/18 backend tests pass; MongoDB + memory fallback"],
                    ["React 18 dashboard (21 routes) + CorridorFlow", "Working", "2,383 Vite modules + 34/34 Vitest pass"],
                    ["PCE-weighted traffic load", "Exploratory", "Implemented in analyzer; not field-validated"],
                    ["Emergency HSV color & signal-light ROI", "Experimental / Heuristic", "Can false-trigger on plain red/blue cars or glare"],
                    ["Holt prediction & environmental telemetry", "Heuristic / Seeded", "Uses assumed constants when DB history is empty"],
                    ["ANPR OCR in live video", "Disabled (Regex Only)", "anpr: false in config.yaml; validates Indian syntax"],
                    ["Physical traffic-light controller GPIO", "Not Implemented", "Advisory virtual decisions only"],
                ]),
                ("h2", "5.4 Problems and Limitations"),
                ("bullet", "Advisory-only signals: STMS does not connect to physical NEMA or Model-170 street-cabinet hardware."),
                ("bullet", "CPU speed limit: on a 4-core CPU without GPU, YOLOv8n runs around 5.0–6.7 FPS per stream via frame skipping (skip 2..8)."),
                ("bullet", "Generic COCO classes: pre-trained yolov8n.pt cannot separate auto-rickshaws, e-rickshaws, or Indian ambulances without custom training."),
                ("bullet", "MOG2 overcount on synthetic video: on traffic_road_01.mp4, MOG2 counted 18 crossings vs. 16 ground-truth (+12.5%) because blobs split."),
                ("bullet", "ANPR OCR off: live OCR is disabled; recognize_crop() only checks Indian plate format in tests."),
                ("bullet", "Angle and weather sensitivity: 2-point speed assumes a flat road; night glare, rain, fog, and heavy occlusion reduce accuracy."),
                ("bullet", "No user login/RBAC: stream writes support a shared STREAM_API_TOKEN, but role-based accounts are not built yet."),
            ],
        },
        {
            "num": "6",
            "title": "CHAPTER 6: CONCLUSION AND FUTURE SCOPE",
            "blocks": [
                ("h2", "6.1 Conclusion"),
                ("p", (
                    "The updated STMS brings together computer-vision detection, live phone "
                    "streaming, advisory adaptive signal timing, and an Eclipse SUMO + TraCI "
                    "digital twin in one open stack. Across 21 React pages, an Express + "
                    "MongoDB server, and a FastAPI AI engine, it handles directional counting, "
                    "speed and queue estimation, and safe four-phase signal switching."
                )),
                ("p", (
                    "All nine automated test suites pass. In the SUMO East-West heavy run, "
                    "adaptive timing cut total wait time by 14.97%, peak queue length by "
                    "61.97%, and vehicle stops by 28.12%, while raising throughput by 10.34%. "
                    "Being upfront about what is still rough—advisory-only lights, CPU frame "
                    "skipping, disabled ANPR OCR, and heuristic modules—gives a clean base "
                    "for future work."
                )),
                ("h2", "6.2 Future Scope"),
                ("p", "Table VII lists the next steps we plan to tackle."),
                ("table_caption", "Table VII. Plan for Remaining Work and Future Enhancements"),
                ("table", ["Priority Area", "Planned Focus"], [
                    ["Custom Indian-Traffic YOLO Weights", "Fine-tune YOLOv8 on annotated auto-rickshaws, e-rickshaws, tractors, cattle, and Indian emergency vehicles"],
                    ["Live ANPR OCR Integration", "Integrate PaddleOCR or EasyOCR with a dedicated plate-localization model"],
                    ["Multi-Intersection SUMO & RL", "Extend SUMO Digital Twin to multi-junction arterial grids with Reinforcement Learning (RL) agents"],
                    ["Multi-Video Accuracy Benchmark", "Evaluate detection precision/recall, count error, and speed error against manual ground truth on >= 3 real CCTV videos"],
                    ["Security & Privacy Governance", "Add JWT/RBAC user authentication and automatic Gaussian blurring of faces/plates in saved clips"],
                    ["Hardware-in-the-Loop (HIL)", "Interface with certified NEMA TS2 / NTCIP controllers after regulatory approval"],
                ]),
            ],
        },
    ]


def get_appendices():
    """Return Supporting Technical Details matching the PDF's Appendix A.1, A.2, A.3 format."""
    return {
        "title": "APPENDIX - SUPPORTING TECHNICAL DETAILS",
        "sections": [
            {
                "id": "A.1",
                "title": "A.1 Backend API Endpoints",
                "intro": "Table A1 lists the main REST, SSE, and WebSocket routes served by the Node.js/Express backend on port 5000.",
                "table_caption": "Table A1. Backend REST, SSE, and WebSocket Endpoints",
                "headers": ["Method", "Endpoint", "Purpose"],
                "rows": [
                    ["GET", "/api/health & /api/system/health", "System health, advisory notice, CPU/RAM & uptime"],
                    ["POST", "/api/analysis/upload & /api/analysis/start", "Upload traffic video and start YOLOv8 batch job"],
                    ["GET", "/api/traffic/readings & /api/traffic/latest", "List historical and latest traffic readings"],
                    ["GET/POST", "/api/roads & /api/cameras", "Road corridor and camera CRUD + connection probe"],
                    ["GET/POST", "/api/streams & /api/live/overview", "Register phone/RTSP/YouTube streams & live HUD overview"],
                    ["GET", "/api/streams/:id/annotated.mjpeg", "Live YOLOv8 + ByteTrack annotated MJPEG stream"],
                    ["GET/POST", "/api/junctions & /api/junctions/:id/spat", "Multi-junction status, phase control & V2X SPaT/GLOSA"],
                    ["GET/POST", "/api/incidents & /api/hazards", "Accident dispatch (2.5km police) & stray-animal/pedestrian events"],
                    ["GET/POST", "/api/violations & /api/anpr", "Traffic violation e-challans & Indian plate regex records"],
                    ["GET/POST", "/api/corridors & /api/predictions", "Dijkstra green-wave routing & 5/15/30-min forecasts"],
                    ["GET", "/api/alerts/stream & /api/telemetry", "SSE real-time alert feed & environmental telemetry"],
                    ["GET/POST", "/api/simulation/env | start | pause | stop", "SUMO environment check and session lifecycle control"],
                    ["POST", "/api/simulation/comparison & /history", "Run Fixed-Time vs. Adaptive AI benchmark & view history"],
                    ["GET", "/api/simulation/stream & WS /ws/live", "SSE simulation telemetry & WebSocket live control-room feed"],
                ],
            },
            {
                "id": "A.2",
                "title": "A.2 Project Folder Structure",
                "intro": "Table A2 outlines the main folders in the STMS workspace.",
                "table_caption": "Table A2. Project Folder Structure",
                "headers": ["Folder / File", "Contents"],
                "rows": [
                    ["ai-engine/", "Python FastAPI (:8000), YOLOv8/ByteTrack/MOG2, safety heads, adaptive signal controller, and simulation/ (SUMO network, TraCI, controllers, tests)"],
                    ["backend/", "Node.js Express (:5000), 17 route modules, 15 Mongoose models, WebSocket/SSE streamers, DBStore in-memory fallback, and API tests"],
                    ["frontend/", "React 18 + Vite (:3000), 21 routed pages (Control Room, Phone Streams, SUMO Simulation, Video Analysis, Analytics, etc.)"],
                    ["data/", "Sample/uploaded traffic videos, create_sample_video.py, and generated H.264 MP4 + JSON outputs"],
                    ["deploy/mediamtx/", "MediaMTX configuration and guide for mobile-data RTMP push via Larix Broadcaster"],
                    ["tools/", "fake_phone_streams/run.py (4-feed HTTP MJPEG test server), accuracy_check.py, test_multiphone_e2e.py"],
                    ["src/, api/, tests/", "CorridorFlow AI standalone 4-junction arterial simulator, Gemini proxy, and 34 Vitest tests"],
                    ["docs/", "Architecture docs, API guide, AUDIT_AND_CHANGELOG.md, limitations.md, SUMO_DIGITAL_TWIN.md, screenshots"],
                ],
            },
            {
                "id": "A.3",
                "title": "A.3 Data Models",
                "intro": (
                    "The backend defines 15 Mongoose schemas (with automatic in-memory fallback "
                    "when MongoDB is offline): Road, Camera, TrafficReading, AnalysisJob, "
                    "Junction, SignalDecision, AccidentEvent, AnimalHazard, ViolationRecord, "
                    "ANPRRecord, GreenCorridor, TrafficPrediction, Alert, EnvironmentalTelemetry, "
                    "and PoliceOfficer. On the Python side, "
                    "ai-engine/simulation/models/simulation_models.py defines Pydantic models "
                    "for SUMO intersection state, approach telemetry, controller metrics, and "
                    "comparison reports saved to sessions_history.json."
                ),
                "table_caption": None,
                "headers": None,
                "rows": None,
            },
        ],
    }
