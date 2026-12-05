"""Generate updated HNBGU-format diagrams (Figure 3.1 Roadmap and Figure 4.3 User Flow)."""
import os
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

DIAG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "diagrams")
os.makedirs(DIAG_DIR, exist_ok=True)


def make_roadmap_diagram():
    fig, ax = plt.subplots(figsize=(8.5, 5.2), dpi=200)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6.2)
    ax.axis("off")

    # Background diamond
    diamond = mpatches.Polygon(
        [[5, 5.9], [9.3, 3.1], [5, 0.3], [0.7, 3.1]],
        closed=True,
        facecolor="#dce4f2",
        edgecolor="#b0c2e0",
        linewidth=1.5,
        zorder=1,
    )
    ax.add_patch(diamond)

    phases = [
        (1.1, 3.35, 3.7, 2.1, "#2f64a8", "Phase 1 (Implemented)", "Vehicle Detection &\nSpatial Monitoring", "YOLOv8, ByteTrack, ROI,\nLine Crossing & Speed"),
        (5.2, 3.35, 3.7, 2.1, "#2a7b5c", "Phase 2 (Implemented)", "Integrated Multi-Stream\n& Adaptive Platform", "Phone/RTSP/YT Streams,\nWebster FSM & 21 Pages"),
        (1.1, 0.75, 3.7, 2.1, "#8a6220", "Phase 3 (Prototype)", "V2X SPaT / GLOSA &\nCorridor Telemetry", "HTTP JSON SPaT/GLOSA,\nDijkstra Green Wave"),
        (5.2, 0.75, 3.7, 2.1, "#2a7b5c", "Phase 4 (Implemented)", "SUMO-Based Traffic\nSimulation & Evaluation", "4-Way TraCI Digital Twin,\n9 Scenarios & Benchmarks"),
    ]

    for x, y, w, h, color, tag, title, sub in phases:
        box = mpatches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.12,rounding_size=0.22",
            facecolor=color,
            edgecolor="white",
            linewidth=2,
            zorder=2,
        )
        ax.add_patch(box)
        ax.text(x + w / 2, y + h - 0.32, tag, ha="center", va="center", fontsize=8.5, fontweight="bold", color="#e6f0ff", zorder=3)
        ax.text(x + w / 2, y + h / 2 + 0.05, title, ha="center", va="center", fontsize=10.5, fontweight="bold", color="white", zorder=3)
        ax.text(x + w / 2, y + 0.38, sub, ha="center", va="center", fontsize=8, color="#f2f6fa", zorder=3)

    plt.tight_layout(pad=0.2)
    out = os.path.join(DIAG_DIR, "fig_roadmap_updated.png")
    plt.savefig(out, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("Saved:", out)


def make_user_flow_diagram():
    fig, ax = plt.subplots(figsize=(10, 3.2), dpi=200)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 3.6)
    ax.axis("off")

    steps = [
        ("1", "Ingest Video or Live Stream", "Upload MP4 video or connect\nAndroid IP Webcam, RTSP,\nYouTube Live, or SUMO", "#1f4e79"),
        ("2", "AI Vision & Tracking", "YOLOv8 + ByteTrack (or MOG2)\ndetect, track, count crossings,\nand estimate speed & safety", "#2e6b9e"),
        ("3", "Adaptive Signal & Digital Twin", "Webster FSM + Emergency\nPreemption or SUMO TraCI\nclosed-loop evaluation", "#2a7b5c"),
        ("4", "Control Room & Analytics", "Live MJPEG HUD, KPI cards,\nSSE alerts, charts, JSON &\nbenchmark reports", "#4a5568"),
    ]

    xs = [0.3, 3.3, 6.3, 9.3]
    w, h = 2.4, 2.5
    for idx, (num, title, desc, color) in enumerate(steps):
        x = xs[idx]
        y = 0.55
        card = mpatches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.08,rounding_size=0.18",
            facecolor="#f8fafc",
            edgecolor="#cbd5e1",
            linewidth=1.5,
            zorder=1,
        )
        ax.add_patch(card)
        circle = mpatches.Circle((x + 0.35, y + h - 0.35), 0.22, facecolor=color, zorder=2)
        ax.add_patch(circle)
        ax.text(x + 0.35, y + h - 0.35, num, ha="center", va="center", fontsize=9.5, fontweight="bold", color="white", zorder=3)
        ax.text(x + w / 2, y + h - 0.85, title, ha="center", va="center", fontsize=9.2, fontweight="bold", color="#0f172a", zorder=2)
        ax.text(x + w / 2, y + 0.72, desc, ha="center", va="center", fontsize=7.8, color="#334155", linespacing=1.35, zorder=2)

        if idx < len(steps) - 1:
            ax.annotate(
                "",
                xy=(xs[idx + 1] - 0.12, y + h / 2),
                xytext=(x + w + 0.12, y + h / 2),
                arrowprops=dict(arrowstyle="->", color="#64748b", lw=1.8),
                zorder=4,
            )

    plt.tight_layout(pad=0.2)
    out = os.path.join(DIAG_DIR, "fig_user_flow_updated.png")
    plt.savefig(out, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("Saved:", out)


if __name__ == "__main__":
    make_roadmap_diagram()
    make_user_flow_diagram()
