"""
Generates publication-grade technical diagrams and real-result charts
for the AITMS Final Academic Project Report.
"""
import os
import shutil
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DIAG_DIR = os.path.join(BASE_DIR, "diagrams")
SCR_DIR = os.path.join(BASE_DIR, "screenshots")
os.makedirs(DIAG_DIR, exist_ok=True)
os.makedirs(SCR_DIR, exist_ok=True)


def _box(ax, x, y, w, h, text, fc="#EFF6FF", ec="#1D4ED8", tc="#0F172A", fs=9, bold=True):
    patch = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.03",
                           facecolor=fc, edgecolor=ec, linewidth=1.6)
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, fontweight="bold" if bold else "normal", color=tc, wrap=True)


def _arrow(ax, x1, y1, x2, y2, color="#334155"):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="-|>", color=color, lw=1.6, shrinkA=2, shrinkB=2))


def gen_fig01_architecture():
    fig, ax = plt.subplots(figsize=(10, 6.2), dpi=220)
    ax.set_xlim(0, 10); ax.set_ylim(0, 7); ax.axis("off")
    ax.set_title("Figure 1: Overall STMS (AITMS) + SUMO Digital Twin System Architecture", fontsize=12, fontweight="bold", pad=10)

    # Top Presentation Layer
    _box(ax, 0.5, 5.8, 9.0, 0.85, "PRESENTATION LAYER (React 18 + Vite + Recharts, 21 Routes)\nDashboard | Live Control Room | Phone Streams | Video Analysis | SUMO Simulation Control Room", fc="#ECFDF5", ec="#047857", fs=8.5)
    # Backend Layer
    _box(ax, 0.5, 4.4, 9.0, 0.9, "BACKEND ORCHESTRATION LAYER (Node.js + Express + WebSocket /ws/live + SSE)\nREST APIs (/api/*) | Simulation Proxy (/api/simulation/*) | Stream Security | DBStore (MongoDB + In-Memory Fallback)", fc="#EFF6FF", ec="#1D4ED8", fs=8.5)

    _arrow(ax, 5.0, 5.8, 5.0, 5.3)
    _arrow(ax, 5.0, 5.3, 5.0, 5.8)

    # Left: Real-World Video Mode
    _box(ax, 0.5, 2.7, 4.2, 1.2, "REAL-WORLD VIDEO MODE (FastAPI :8000)\nMobile IP Webcam / RTSP / YouTube / MP4\nMultiStreamManager + MobileStreamWorker\nYOLOv8n + ByteTrack + VehicleCounter", fc="#FEF3C7", ec="#B45309", fs=8)
    # Right: SUMO Simulation Mode
    _box(ax, 5.3, 2.7, 4.2, 1.2, "SIMULATED TRAFFIC MODE (SUMO 1.29 + TraCI)\n4-Way Intersection (J0) + 7 Vehicle Classes\nTraCITelemetryCollector + SignalStateMachine\nSumoAdaptiveController / FixedTimeController", fc="#F3E8FF", ec="#6D28D9", fs=8)

    _arrow(ax, 2.6, 4.4, 2.6, 3.9)
    _arrow(ax, 7.4, 4.4, 7.4, 3.9)

    # Shared Intelligence Layer
    _box(ax, 0.5, 1.3, 9.0, 0.95, "SHARED TRAFFIC INTELLIGENCE & SAFETY LAYER\nTrafficAnalyzer (Flow, Density, Congestion) | AdaptiveSignalController (Webster's Method + Anti-Starvation + Emergency)\nAccident, Hazard, Pedestrian, Violation, ANPR, Green Corridor (Dijkstra), Holt Prediction, V2X SPaT/GLOSA", fc="#F1F5F9", ec="#475569", fs=8)
    _arrow(ax, 2.6, 2.7, 2.6, 2.25)
    _arrow(ax, 7.4, 2.7, 7.4, 2.25)

    # Persistence Layer
    _box(ax, 0.5, 0.2, 9.0, 0.7, "DATA & PERSISTENCE LAYER: MongoDB / Memory Server (15 Collections) + Simulation JSON Store (Configs & Session History)", fc="#FFF1F2", ec="#BE123C", fs=8.5)
    _arrow(ax, 5.0, 1.3, 5.0, 0.9)

    plt.tight_layout()
    plt.savefig(os.path.join(DIAG_DIR, "fig01_system_architecture.png"), dpi=220)
    plt.close()


def gen_fig02_data_flow():
    fig, ax = plt.subplots(figsize=(10, 4.5), dpi=220)
    ax.set_xlim(0, 10); ax.set_ylim(0, 4.5); ax.axis("off")
    ax.set_title("Figure 2: End-to-End Data Flow & Processing Pipeline", fontsize=12, fontweight="bold")

    steps = [
        ("1. Ingestion\n(Camera / SUMO)", "#EFF6FF", "#1D4ED8"),
        ("2. Detection &\nTraCI Telemetry", "#FEF3C7", "#B45309"),
        ("3. Tracking &\nUnique Counting", "#ECFDF5", "#047857"),
        ("4. Density &\nCongestion", "#F3E8FF", "#6D28D9"),
        ("5. AI Signal\nDecision", "#FFF1F2", "#BE123C"),
        ("6. Dashboard &\nSUMO Actuation", "#F1F5F9", "#334155"),
    ]
    w = 1.35
    gap = 0.25
    x = 0.35
    for i, (lbl, fc, ec) in enumerate(steps):
        _box(ax, x, 1.8, w, 1.1, lbl, fc=fc, ec=ec, fs=8)
        if i < len(steps) - 1:
            _arrow(ax, x + w, 2.35, x + w + gap, 2.35)
        x += w + gap

    _box(ax, 1.5, 0.35, 7.0, 0.85, "MongoDB / In-Memory Store + SSE/WS Live Broadcast (/ws/live, /api/simulation/stream)\nPersists TrafficReadings, SignalDecisions, Alerts, Incidents, and Simulation Sessions", fc="#F8FAFC", ec="#64748B", fs=8)
    _arrow(ax, 5.0, 1.8, 5.0, 1.2)
    plt.tight_layout()
    plt.savefig(os.path.join(DIAG_DIR, "fig02_data_flow_pipeline.png"), dpi=220)
    plt.close()


def gen_fig03_cv_pipeline():
    fig, ax = plt.subplots(figsize=(9.5, 4.2), dpi=220)
    ax.set_xlim(0, 10); ax.set_ylim(0, 4.2); ax.axis("off")
    ax.set_title("Figure 3: AI Vehicle Detection, ByteTrack Tracking & Line-Crossing Counting", fontsize=11.5, fontweight="bold")
    boxes = [
        (0.3, 1.7, 1.6, 1.0, "Video Frame\n(OpenCV BGR)", "#EFF6FF", "#1D4ED8"),
        (2.2, 1.7, 1.8, 1.0, "YOLOv8n Predict\n(Car, Moto, Bus, Truck)", "#FEF3C7", "#B45309"),
        (4.3, 1.7, 1.8, 1.0, "ByteTrack Tracker\n(Unique track_id)", "#ECFDF5", "#047857"),
        (6.4, 1.7, 1.7, 1.0, "Line-Crossing\n(counted_ids Set)", "#F3E8FF", "#6D28D9"),
        (8.4, 1.7, 1.3, 1.0, "Direction &\nSpeed (Est)", "#FFF1F2", "#BE123C"),
    ]
    for i, (x, y, w, h, t, fc, ec) in enumerate(boxes):
        _box(ax, x, y, w, h, t, fc=fc, ec=ec, fs=8)
        if i < len(boxes) - 1:
            _arrow(ax, x + w, y + h / 2, boxes[i + 1][0], y + h / 2)
    _box(ax, 1.8, 0.35, 6.4, 0.75, "Anti-Duplicate Guarantee: Each track_id enters counted_ids at most once;\nreconciled_counts uses temporally stabilized class labels from tracker.", fc="#F8FAFC", ec="#475569", fs=8)
    _arrow(ax, 7.25, 1.7, 6.5, 1.1)
    plt.tight_layout()
    plt.savefig(os.path.join(DIAG_DIR, "fig03_cv_detection_tracking.png"), dpi=220)
    plt.close()


def gen_fig04_streaming():
    fig, ax = plt.subplots(figsize=(9.5, 4.0), dpi=220)
    ax.set_xlim(0, 10); ax.set_ylim(0, 4.0); ax.axis("off")
    ax.set_title("Figure 4: Low-Latency Mobile Camera Streaming & Latest-Frame-First Architecture", fontsize=11, fontweight="bold")
    _box(ax, 0.3, 1.6, 1.9, 1.0, "Android Phone\nIP Webcam / RTSP\n/ Larix MediaMTX", "#EFF6FF", "#1D4ED8", fs=8)
    _box(ax, 2.6, 1.6, 2.1, 1.0, "MobileStreamWorker\nLatest-Frame Slot\n(Drops Stale Frames)", "#FEF3C7", "#B45309", fs=8)
    _box(ax, 5.1, 1.6, 2.1, 1.0, "Adaptive YOLO Loop\nFrame Skip 1..8\n(CPU-Bounded FPS)", "#ECFDF5", "#047857", fs=8)
    _box(ax, 7.6, 1.6, 2.1, 1.0, "React Dashboard\nAnnotated MJPEG +\nWS /ws/live Metrics", "#F3E8FF", "#6D28D9", fs=8)
    _arrow(ax, 2.2, 2.1, 2.6, 2.1)
    _arrow(ax, 4.7, 2.1, 5.1, 2.1)
    _arrow(ax, 7.2, 2.1, 7.6, 2.1)
    _box(ax, 1.5, 0.35, 7.0, 0.7, "Health State Machine: CONNECTING -> LIVE -> STALLED (>5s) -> OFFLINE (>30s) -> Auto-Reconnect", fc="#FFF1F2", ec="#BE123C", fs=8)
    _arrow(ax, 3.65, 1.6, 3.65, 1.05)
    plt.tight_layout()
    plt.savefig(os.path.join(DIAG_DIR, "fig04_mobile_streaming_arch.png"), dpi=220)
    plt.close()


def gen_fig05_signal_fsm():
    fig, ax = plt.subplots(figsize=(9.5, 4.6), dpi=220)
    ax.set_xlim(0, 10); ax.set_ylim(0, 4.6); ax.axis("off")
    ax.set_title("Figure 5: Safe Traffic Signal Phase Transition State Machine (No Conflicting Greens)", fontsize=11, fontweight="bold")
    _box(ax, 0.5, 2.6, 2.0, 0.9, "NS_GREEN\n(min_green..max_green)", "#DCFCE7", "#15803D", fs=8.5)
    _box(ax, 3.8, 2.6, 2.0, 0.9, "NS_YELLOW\n(3s-4s Clearance)", "#FEF9C3", "#A16207", fs=8.5)
    _box(ax, 7.1, 2.6, 2.2, 0.9, "ALL_RED_TO_EW\n(1s-2s Safety)", "#FEE2E2", "#B91C1C", fs=8.5)
    _box(ax, 7.1, 0.7, 2.2, 0.9, "EW_GREEN\n(min_green..max_green)", "#DCFCE7", "#15803D", fs=8.5)
    _box(ax, 3.8, 0.7, 2.0, 0.9, "EW_YELLOW\n(3s-4s Clearance)", "#FEF9C3", "#A16207", fs=8.5)
    _box(ax, 0.5, 0.7, 2.0, 0.9, "ALL_RED_TO_NS\n(1s-2s Safety)", "#FEE2E2", "#B91C1C", fs=8.5)

    _arrow(ax, 2.5, 3.05, 3.8, 3.05)
    _arrow(ax, 5.8, 3.05, 7.1, 3.05)
    _arrow(ax, 8.2, 2.6, 8.2, 1.6)
    _arrow(ax, 7.1, 1.15, 5.8, 1.15)
    _arrow(ax, 3.8, 1.15, 2.5, 1.15)
    _arrow(ax, 1.5, 1.6, 1.5, 2.6)
    plt.tight_layout()
    plt.savefig(os.path.join(DIAG_DIR, "fig05_signal_state_machine.png"), dpi=220)
    plt.close()


def gen_fig06_sumo_traci():
    fig, ax = plt.subplots(figsize=(9.5, 4.5), dpi=220)
    ax.set_xlim(0, 10); ax.set_ylim(0, 4.5); ax.axis("off")
    ax.set_title("Figure 6: SUMO Digital Twin & TraCI Closed-Loop Control Architecture", fontsize=11.5, fontweight="bold")
    _box(ax, 0.5, 2.5, 2.5, 1.1, "SUMO Engine (J0)\nsumo / sumo-gui\nVehicles & TLS Links", "#F3E8FF", "#6D28D9", fs=8.5)
    _box(ax, 3.7, 2.5, 2.6, 1.1, "TraCI Interface\n(TCP Socket API)\nstep / get / setRYG", "#EFF6FF", "#1D4ED8", fs=8.5)
    _box(ax, 7.0, 2.5, 2.5, 1.1, "AITMS AI Engine\nTraCITelemetryCollector\nSumoAdaptiveController", "#ECFDF5", "#047857", fs=8.5)
    _arrow(ax, 3.0, 3.25, 3.7, 3.25)
    _arrow(ax, 3.7, 2.85, 3.0, 2.85)
    _arrow(ax, 6.3, 3.25, 7.0, 3.25)
    _arrow(ax, 7.0, 2.85, 6.3, 2.85)
    _box(ax, 1.5, 0.5, 7.0, 1.1, "Node.js Express Backend (/api/simulation/* + SSE Stream)\n<--> React SUMO Control Room (Live Canvas, Charts, Comparison, History)", "#FEF3C7", "#B45309", fs=8.5)
    _arrow(ax, 8.25, 2.5, 6.5, 1.6)
    plt.tight_layout()
    plt.savefig(os.path.join(DIAG_DIR, "fig06_sumo_traci_loop.png"), dpi=220)
    plt.close()


def gen_fig07_intersection():
    fig, ax = plt.subplots(figsize=(6.5, 6.5), dpi=220)
    ax.set_xlim(-10, 10); ax.set_ylim(-10, 10); ax.axis("off")
    ax.set_title("Figure 7: Four-Way SUMO Intersection Geometry (J0, 3 Lanes/Direction)", fontsize=11, fontweight="bold")
    ax.add_patch(mpatches.Rectangle((-2.2, -9.5), 4.4, 19.0, fc="#334155", ec="none"))
    ax.add_patch(mpatches.Rectangle((-9.5, -2.2), 19.0, 4.4, fc="#334155", ec="none"))
    ax.add_patch(mpatches.Rectangle((-2.2, -2.2), 4.4, 4.4, fc="#475569", ec="#94A3B8", lw=1))
    ax.plot([0, 0], [-9.5, -2.2], color="#FACC15", lw=2)
    ax.plot([0, 0], [2.2, 9.5], color="#FACC15", lw=2)
    ax.plot([-9.5, -2.2], [0, 0], color="#FACC15", lw=2)
    ax.plot([2.2, 9.5], [0, 0], color="#FACC15", lw=2)
    ax.text(0, 0, "J0\n(TLS)", ha="center", va="center", color="white", fontweight="bold", fontsize=9)
    ax.text(-1.1, 6.2, "N_in\n(3 lanes)", ha="center", color="white", fontsize=8)
    ax.text(1.1, 6.2, "N_out\n(3 lanes)", ha="center", color="#93C5FD", fontsize=8)
    ax.text(1.1, -6.2, "S_in\n(3 lanes)", ha="center", color="white", fontsize=8)
    ax.text(-1.1, -6.2, "S_out\n(3 lanes)", ha="center", color="#93C5FD", fontsize=8)
    ax.text(6.0, 1.1, "E_in (3 lanes)", ha="center", va="center", color="white", fontsize=8)
    ax.text(6.0, -1.1, "E_out (3 lanes)", ha="center", va="center", color="#93C5FD", fontsize=8)
    ax.text(-6.0, -1.1, "W_in (3 lanes)", ha="center", va="center", color="white", fontsize=8)
    ax.text(-6.0, 1.1, "W_out (3 lanes)", ha="center", va="center", color="#93C5FD", fontsize=8)
    plt.tight_layout()
    plt.savefig(os.path.join(DIAG_DIR, "fig07_four_way_intersection.png"), dpi=220)
    plt.close()


def gen_fig08_adaptive_flow():
    fig, ax = plt.subplots(figsize=(8.5, 5.5), dpi=220)
    ax.set_xlim(0, 10); ax.set_ylim(0, 6.5); ax.axis("off")
    ax.set_title("Figure 8: Adaptive AI Signal Selection & Anti-Starvation Flowchart", fontsize=11, fontweight="bold")
    _box(ax, 3.0, 5.4, 4.0, 0.7, "Collect TraCI Observation (N, S, E, W)", "#EFF6FF", "#1D4ED8", fs=8.5)
    _box(ax, 3.0, 4.2, 4.0, 0.75, "Emergency Vehicle Detected?", "#FEE2E2", "#B91C1C", fs=8.5)
    _box(ax, 7.5, 4.2, 2.2, 0.75, "Grant Safe Priority\nCorridor", "#FEF3C7", "#B45309", fs=8)
    _box(ax, 3.0, 3.0, 4.0, 0.75, "Wait >= max_red_wait?", "#F3E8FF", "#6D28D9", fs=8.5)
    _box(ax, 7.5, 3.0, 2.2, 0.75, "Anti-Starvation\nSwitch Phase", "#FEF3C7", "#B45309", fs=8)
    _box(ax, 2.5, 1.6, 5.0, 0.9, "Compute 5-Factor Demand Score + Webster Split\nSelect Highest-Demand Group (NS vs EW)", "#ECFDF5", "#047857", fs=8.5)
    _box(ax, 2.5, 0.3, 5.0, 0.8, "Execute Safe Transition (Yellow -> All-Red -> Green)", "#F1F5F9", "#334155", fs=8.5)

    _arrow(ax, 5.0, 5.4, 5.0, 4.95)
    _arrow(ax, 7.0, 4.58, 7.5, 4.58)
    _arrow(ax, 5.0, 4.2, 5.0, 3.75)
    _arrow(ax, 7.0, 3.38, 7.5, 3.38)
    _arrow(ax, 5.0, 3.0, 5.0, 2.5)
    _arrow(ax, 5.0, 1.6, 5.0, 1.1)
    plt.tight_layout()
    plt.savefig(os.path.join(DIAG_DIR, "fig08_adaptive_flowchart.png"), dpi=220)
    plt.close()


def gen_fig09_er_diagram():
    fig, ax = plt.subplots(figsize=(9.5, 5.0), dpi=220)
    ax.set_xlim(0, 10); ax.set_ylim(0, 5.2); ax.axis("off")
    ax.set_title("Figure 9: Database Entity-Relationship Overview (MongoDB / DBStore)", fontsize=11.5, fontweight="bold")
    _box(ax, 0.4, 3.6, 2.6, 1.1, "Junction\njunctionId (PK)\napproaches[], signalState", "#EFF6FF", "#1D4ED8", fs=8)
    _box(ax, 3.7, 3.6, 2.6, 1.1, "Road\nroadId (PK)\nlanes, direction", "#ECFDF5", "#047857", fs=8)
    _box(ax, 7.0, 3.6, 2.6, 1.1, "Camera / Stream\ncameraId (PK), roadId (FK)\nprotocol, status, calibration", "#FEF3C7", "#B45309", fs=8)
    _box(ax, 0.4, 1.6, 2.6, 1.1, "SignalDecision\njunctionId (FK)\nphaseState, allocatedGreen", "#F3E8FF", "#6D28D9", fs=8)
    _box(ax, 3.7, 1.6, 2.6, 1.1, "TrafficReading\nroadId, cameraId, jobId\nvehicleCounts, density, speed", "#FFF1F2", "#BE123C", fs=8)
    _box(ax, 7.0, 1.6, 2.6, 1.1, "Incidents & Enforcement\nAccidentEvent, AnimalHazard,\nViolationRecord, ANPRRecord", "#F1F5F9", "#334155", fs=8)
    _box(ax, 2.0, 0.2, 6.0, 0.85, "SUMO Simulation Persistence (JSON Store)\nsaved_configs.json (ScenarioConfig) | sessions_history.json (Session Metrics)", "#ECFDF5", "#0F766E", fs=8)
    _arrow(ax, 3.0, 4.15, 3.7, 4.15)
    _arrow(ax, 6.3, 4.15, 7.0, 4.15)
    _arrow(ax, 1.7, 3.6, 1.7, 2.7)
    _arrow(ax, 5.0, 3.6, 5.0, 2.7)
    _arrow(ax, 8.3, 3.6, 8.3, 2.7)
    plt.tight_layout()
    plt.savefig(os.path.join(DIAG_DIR, "fig09_er_database_schema.png"), dpi=220)
    plt.close()


def gen_fig10_comparison_chart():
    # Exact observed results from test_12_fixed_vs_adaptive_comparison (East-West Heavy, 120s, seed 42)
    metrics = ["Avg Wait (s)", "Avg Queue (m)", "Max Queue (m)", "Total Stops", "Completed Veh"]
    fixed = [2.01, 4.78, 61.0, 32, 29]
    adaptive = [1.87, 3.63, 23.2, 23, 32]

    x = range(len(metrics))
    w = 0.35
    fig, ax = plt.subplots(figsize=(9.0, 4.5), dpi=220)
    b1 = ax.bar([i - w / 2 for i in x], fixed, width=w, label="Fixed-Time Control", color="#94A3B8")
    b2 = ax.bar([i + w / 2 for i in x], adaptive, width=w, label="Adaptive AI Control", color="#0F766E")
    ax.set_xticks(list(x))
    ax.set_xticklabels(metrics, fontsize=9)
    ax.set_ylabel("Measured Value")
    ax.set_title("Figure 10: Measured SUMO Comparison — Fixed-Time vs Adaptive AI (East-West Heavy, 120s, Seed 42)", fontsize=10.5, fontweight="bold")
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax.annotate(f"{h}", xy=(bar.get_x() + bar.get_width() / 2, h),
                    xytext=(0, 3), textcoords="offset points", ha="center", fontsize=8)
    plt.tight_layout()
    plt.savefig(os.path.join(DIAG_DIR, "fig10_comparison_results.png"), dpi=220)
    plt.close()


def copy_real_screenshots():
    repo_root = os.path.dirname(BASE_DIR)
    src_scr = os.path.join(repo_root, "docs", "screenshots")
    if os.path.isdir(src_scr):
        for fn in os.listdir(src_scr):
            if fn.lower().endswith((".png", ".jpg", ".jpeg")):
                shutil.copy2(os.path.join(src_scr, fn), os.path.join(SCR_DIR, fn))
    arch_png = os.path.join(repo_root, "docs", "system_architecture_diagram.png")
    if os.path.isfile(arch_png):
        shutil.copy2(arch_png, os.path.join(DIAG_DIR, "existing_system_architecture.png"))


if __name__ == "__main__":
    gen_fig01_architecture()
    gen_fig02_data_flow()
    gen_fig03_cv_pipeline()
    gen_fig04_streaming()
    gen_fig05_signal_fsm()
    gen_fig06_sumo_traci()
    gen_fig07_intersection()
    gen_fig08_adaptive_flow()
    gen_fig09_er_diagram()
    gen_fig10_comparison_chart()
    copy_real_screenshots()
    print("Generated 10 diagrams + copied existing screenshots into AITMS_Project_Documentation/")
