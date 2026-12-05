"""
Builds STMS_Updated_Final_PPT.pptx matching the exact visual style and
16-section structure of ppt/Team_8_STMS_Final PPT.pptx, updated with
all new STMS features, SUMO Digital Twin results, and the 10 new output
screenshots.
"""
import os
from io import BytesIO
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(BASE_DIR)
DIAG_DIR = os.path.join(BASE_DIR, "diagrams")
SCR_DIR = os.path.join(BASE_DIR, "screenshots")
OLD_PPTX = os.path.join(ROOT_DIR, "ppt", "Team_8_STMS_Final PPT.pptx")
OUT_PPTX = os.path.join(ROOT_DIR, "STMS_Updated_Final_PPT.pptx")

NAVY = RGBColor(0x0B, 0x1F, 0x4D)
TEAL = RGBColor(0x14, 0x6C, 0x60)
SLATE = RGBColor(0x46, 0x46, 0x46)
DARK = RGBColor(0x1E, 0x29, 0x3B)
LIGHT_BG = RGBColor(0xF4, 0xF7, 0xFB)
CARD_BORDER = RGBColor(0xCB, 0xD5, 0xE1)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GREEN_TAG = RGBColor(0x15, 0x80, 0x3D)
AMBER_TAG = RGBColor(0xB4, 0x53, 0x09)


def _extract_hnbgu_logo():
    """Extract the HNBGU seal image from Slide 1 of the old PPTX if present."""
    if not os.path.exists(OLD_PPTX):
        return None
    try:
        old_prs = Presentation(OLD_PPTX)
        for sh in old_prs.slides[0].shapes:
            if sh.shape_type == 13:  # PICTURE
                return BytesIO(sh.image.blob)
    except Exception:
        pass
    return None


def _add_chrome(slide, title_text, slide_num, footer_text="December 2026"):
    """Apply the exact top #0B1F4D bar, Times New Roman 30pt title, divider, and footer."""
    # Top navy bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.18))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()

    # Title
    tb = slide.shapes.add_textbox(Inches(0.62), Inches(0.38), Inches(12.1), Inches(0.65))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title_text
    r.font.name = "Times New Roman"
    r.font.size = Pt(28)
    r.font.bold = True
    r.font.color.rgb = NAVY

    # Thin divider line
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.62), Inches(1.12), Inches(12.1), Inches(0.025))
    line.fill.solid()
    line.fill.fore_color.rgb = RGBColor(0xCB, 0xD5, 0xE1)
    line.line.fill.background()

    # Footer left
    fl = slide.shapes.add_textbox(Inches(0.35), Inches(7.02), Inches(2.5), Inches(0.35))
    pf = fl.text_frame.paragraphs[0]
    rf = pf.add_run()
    rf.text = footer_text
    rf.font.name = "Aptos"
    rf.font.size = Pt(14)
    rf.font.color.rgb = SLATE

    # Footer right (slide number)
    fr = slide.shapes.add_textbox(Inches(12.25), Inches(7.00), Inches(0.75), Inches(0.35))
    pr = fr.text_frame.paragraphs[0]
    pr.alignment = PP_ALIGN.RIGHT
    rr = pr.add_run()
    rr.text = str(slide_num)
    rr.font.name = "Aptos"
    rr.font.size = Pt(14)
    rr.font.bold = True
    rr.font.color.rgb = NAVY


def _add_card(slide, left, top, width, height, heading, bullets, accent=NAVY):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    card.fill.solid()
    card.fill.fore_color.rgb = LIGHT_BG
    card.line.color.rgb = CARD_BORDER
    card.line.width = Pt(1)

    # Left accent stripe
    stripe = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(0.08), Inches(height))
    stripe.fill.solid()
    stripe.fill.fore_color.rgb = accent
    stripe.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(left + 0.2), Inches(top + 0.12), Inches(width - 0.3), Inches(height - 0.2))
    tf = tb.text_frame
    tf.word_wrap = True
    p0 = tf.paragraphs[0]
    r0 = p0.add_run()
    r0.text = heading
    r0.font.name = "Times New Roman"
    r0.font.size = Pt(16)
    r0.font.bold = True
    r0.font.color.rgb = accent
    p0.space_after = Pt(6)

    for b in bullets:
        p = tf.add_paragraph()
        r = p.add_run()
        r.text = f"• {b}"
        r.font.name = "Aptos"
        r.font.size = Pt(13)
        r.font.color.rgb = DARK
        p.space_after = Pt(4)


def _add_table(slide, left, top, width, height, headers, rows, font_size=11.5):
    tbl_shape = slide.shapes.add_table(1 + len(rows), len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = tbl_shape.table
    for j, h in enumerate(headers):
        cell = tbl.cell(0, j)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = str(h)
        r.font.name = "Times New Roman"
        r.font.size = Pt(font_size + 0.5)
        r.font.bold = True
        r.font.color.rgb = WHITE
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = tbl.cell(i + 1, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = WHITE if i % 2 == 0 else LIGHT_BG
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            r = p.add_run()
            r.text = str(val)
            r.font.name = "Aptos"
            r.font.size = Pt(font_size)
            r.font.color.rgb = DARK


def _add_two_screenshots(slide, slide_num, subtitle, img1, cap1, img2, cap2):
    _add_chrome(slide, "12. Results and Output", slide_num)

    sub = slide.shapes.add_textbox(Inches(0.62), Inches(1.22), Inches(12.1), Inches(0.38))
    p = sub.text_frame.paragraphs[0]
    r = p.add_run()
    r.text = subtitle
    r.font.name = "Times New Roman"
    r.font.size = Pt(16)
    r.font.bold = True
    r.font.color.rgb = TEAL

    for idx, (img_path, cap) in enumerate([(img1, cap1), (img2, cap2)]):
        x = 0.62 + idx * 6.20
        box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(1.70), Inches(5.90), Inches(5.05))
        box.fill.solid()
        box.fill.fore_color.rgb = LIGHT_BG
        box.line.color.rgb = CARD_BORDER
        box.line.width = Pt(1)

        if os.path.exists(img_path):
            slide.shapes.add_picture(img_path, Inches(x + 0.12), Inches(1.85), width=Inches(5.66))

        ctb = slide.shapes.add_textbox(Inches(x + 0.15), Inches(5.15), Inches(5.60), Inches(1.45))
        ctf = ctb.text_frame
        ctf.word_wrap = True
        cp = ctf.paragraphs[0]
        cr = cp.add_run()
        cr.text = cap
        cr.font.name = "Aptos"
        cr.font.size = Pt(13)
        cr.font.color.rgb = DARK


def build_ppt():
    prs = Presentation()
    prs.slide_width = Inches(13.333333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ---- SLIDE 1: TITLE SLIDE ----
    s1 = prs.slides.add_slide(blank)
    bar = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.18))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()

    tb = s1.shapes.add_textbox(Inches(0.35), Inches(0.25), Inches(4.0), Inches(0.45))
    r = tb.text_frame.paragraphs[0].add_run()
    r.text = "Presentation on,"
    r.font.name = "Times New Roman"
    r.font.size = Pt(20)
    r.font.color.rgb = DARK

    t_main = s1.shapes.add_textbox(Inches(0.5), Inches(0.75), Inches(12.3), Inches(0.75))
    p = t_main.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = "Smart Traffic Management System (Updated Full-Stack & Digital Twin)"
    r.font.name = "Times New Roman"
    r.font.size = Pt(28)
    r.font.bold = True
    r.font.color.rgb = NAVY

    logo = _extract_hnbgu_logo()
    if logo:
        s1.shapes.add_picture(logo, Inches(5.83), Inches(1.55), width=Inches(1.67))

    t_course = s1.shapes.add_textbox(Inches(3.2), Inches(3.25), Inches(6.9), Inches(0.7))
    p = t_course.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = "Skill Course: SET/CS/SC/C704 – Major Project (December 2026)"
    r.font.name = "Times New Roman"
    r.font.size = Pt(16)
    r.font.bold = True

    t_univ = s1.shapes.add_textbox(Inches(1.5), Inches(3.85), Inches(10.3), Inches(1.0))
    tf = t_univ.text_frame
    for line, sz, bld in [
        ("Hemvati Nandan Bahuguna Garhwal University (A Central University), Srinagar", 17, True),
        ("School of Engineering and Technology", 15, False),
        ("Department of Computer Science & Engineering", 15, False),
    ]:
        p = tf.paragraphs[0] if len(tf.paragraphs) == 1 and not tf.paragraphs[0].text else tf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = line
        r.font.name = "Times New Roman"
        r.font.size = Pt(sz)
        r.font.bold = bld

    # Bottom left & right
    bl = s1.shapes.add_textbox(Inches(0.6), Inches(5.2), Inches(5.8), Inches(1.8))
    tf_bl = bl.text_frame
    for line, bld, sz in [
        ("Under the supervision of", True, 16),
        ("Prof. Premnath", True, 16),
        ("Department of Computer Science and Engineering", False, 14),
    ]:
        p = tf_bl.paragraphs[0] if len(tf_bl.paragraphs) == 1 and not tf_bl.paragraphs[0].text else tf_bl.add_paragraph()
        r = p.add_run()
        r.text = line
        r.font.name = "Times New Roman"
        r.font.size = Pt(sz)
        r.font.bold = bld

    br = s1.shapes.add_textbox(Inches(7.0), Inches(5.2), Inches(5.8), Inches(2.0))
    tf_br = br.text_frame
    for line, bld, sz in [
        ("Presented by", True, 16),
        ("Mr. Chhotelal Kushwaha", True, 15),
        ("Mr. Arunabha Nag", True, 15),
        ("Ms. Shweta Maurya", True, 15),
        ("B.Tech. CSE (Seventh Semester)", False, 14),
    ]:
        p = tf_br.paragraphs[0] if len(tf_br.paragraphs) == 1 and not tf_br.paragraphs[0].text else tf_br.add_paragraph()
        p.alignment = PP_ALIGN.RIGHT
        r = p.add_run()
        r.text = line
        r.font.name = "Times New Roman"
        r.font.size = Pt(sz)
        r.font.bold = bld

    # ---- SLIDE 2: PRESENTATION OUTLINE ----
    s2 = prs.slides.add_slide(blank)
    _add_chrome(s2, "Presentation Outline", 2)
    outline_left = [
        "1. Introduction and Background",
        "2. Existing Systems and Approaches",
        "3. Research Gaps and Project Motivation",
        "4. Objectives and Scope",
        "5. Problem Statements & Proposed Solutions",
        "6. Four-Phase Project Roadmap",
        "7. Methodology and Implementation Overview",
        "8. System Architecture (Layers 1–4 + SUMO)",
    ]
    outline_right = [
        "9. System Workflow",
        "10. Project Folder Structure Overview",
        "11. User Flow Diagram",
        "12. Results and Output (10 Live & UI Captures + SUMO)",
        "13. Technologies and Libraries Used",
        "14. Limitations and Future Work",
        "15. Long-Term Research Directions",
        "16. References",
    ]
    _add_card(s2, 0.62, 1.55, 5.85, 5.0, "Part I — Background, Design & Architecture", outline_left, NAVY)
    _add_card(s2, 6.85, 1.55, 5.85, 5.0, "Part II — Workflows, Results & Roadmap", outline_right, TEAL)

    # ---- SLIDE 3: 1. INTRODUCTION AND BACKGROUND ----
    s3 = prs.slides.add_slide(blank)
    _add_chrome(s3, "1. Introduction and Background", 3)
    _add_card(s3, 0.62, 1.45, 5.85, 5.2, "Why Automate Roadway Monitoring?", [
        "Urban traffic demand shifts rapidly by hour and direction.",
        "Manual counting and raw CCTV watching are slow and error-prone.",
        "Single-frame YOLO boxes do not capture vehicle movement or queues.",
        "STMS converts recorded clips & live phone/CCTV feeds into counts, speeds, congestion states, and advisory signal timings.",
    ], NAVY)
    _add_card(s3, 6.85, 1.45, 5.85, 5.2, "What Changed in This Updated Build", [
        "Expanded from single-video Phase 1 to multi-road & multi-junction control.",
        "Added live Android phone streaming (IP Webcam over Wi-Fi / Tailscale, RTSP, MediaMTX, YouTube Live).",
        "Added Webster Adaptive Signal Engine with 4-phase safety state machine.",
        "Added Eclipse SUMO + TraCI Digital Twin & 21-route React Dashboard.",
    ], TEAL)

    # ---- SLIDE 4: 2. EXISTING SYSTEMS AND APPROACHES ----
    s4 = prs.slides.add_slide(blank)
    _add_chrome(s4, "2. Existing Systems and Approaches", 4)
    _add_table(s4, 0.62, 1.45, 12.1, 5.1,
        ["Category", "Examples", "Main Capabilities", "Limitations"],
        [
            ["Navigation Apps", "Google Maps; Waze", "Live routing, travel-time estimates", "Built for drivers, not single-junction camera analytics"],
            ["Roadside Sensors", "Inductive loops; Radar; Econolite", "Spot presence, counts, speed", "High civil installation & maintenance cost"],
            ["Video Analytics", "Miovision; TrafficLink", "Road-user detection & counts", "Closed commercial appliances; lighting/occlusion sensitive"],
            ["Network Analytics", "TomTom Traffic; MOVE", "Corridor flow & congestion history", "Depends on probe coverage & paid licensing"],
            ["Adaptive Signals", "SCOOT; SCATS", "Traffic-responsive signal splits", "Requires compatible street-cabinet hardware"],
            ["V2X Systems", "Cohda Wireless RSUs", "SAE J2735 SPaT & safety messages", "Needs DSRC/C-V2X roadside transceivers"],
        ], font_size=12)

    # ---- SLIDE 5: 3. RESEARCH GAPS AND PROJECT MOTIVATION ----
    s5 = prs.slides.add_slide(blank)
    _add_chrome(s5, "3. Research Gaps and Project Motivation", 5)
    _add_card(s5, 0.62, 1.45, 5.85, 2.45, "Gap 1: Spatial Relevance", [
        "Off-road vehicles on side lanes or pavements skew local counts.",
        "Solved with configurable polygonal ROIs and bottom-center anchor filtering.",
    ], NAVY)
    _add_card(s5, 6.85, 1.45, 5.85, 2.45, "Gap 2: Mixed Traffic & Hazards", [
        "Indian roads mix cars, bikes, buses, pedestrians, and stray cattle.",
        "Solved with class-wise counts, exploratory PCE, and hazard detectors.",
    ], TEAL)
    _add_card(s5, 0.62, 4.15, 5.85, 2.45, "Gap 3: Accessible Live Feeds", [
        "Commercial IP cameras are expensive for student/small-city testbeds.",
        "Solved with Android IP Webcam (Wi-Fi/Tailscale), RTSP, and YouTube Live.",
    ], TEAL)
    _add_card(s5, 6.85, 4.15, 5.85, 2.45, "Gap 4: Safe Signal Validation", [
        "Adaptive rules cannot be tested on live intersections without proof.",
        "Solved with 4-phase safety FSM + Eclipse SUMO & TraCI Digital Twin.",
    ], NAVY)

    # ---- SLIDE 6: 4. OBJECTIVES AND SCOPE ----
    s6 = prs.slides.add_slide(blank)
    _add_chrome(s6, "4. Objectives and Scope", 6)
    _add_card(s6, 0.62, 1.45, 5.85, 5.2, "Project Objectives", [
        "Detect & track vehicles in MP4 clips and live streams (YOLOv8 + ByteTrack).",
        "Filter by road ROI, count directional crossings (DIR A/B), and estimate speed.",
        "Run Webster adaptive signal control with YELLOW/ALL-RED interlocks.",
        "Integrate safety heads (accident, cattle, crosswalk, violations) & V2X JSON.",
        "Benchmark Fixed-Time vs. Adaptive AI inside Eclipse SUMO + TraCI.",
        "Deliver Node.js/Express + MongoDB API & 21-route React dashboard.",
    ], NAVY)
    _add_card(s6, 6.85, 1.45, 5.85, 5.2, "Scope Boundaries (Honest Summary)", [
        "Included: Batch MP4 analysis, 1–8 live phone/RTSP/YT streams, Control Room, SUMO Digital Twin (9 scenarios), 21 React pages, CorridorFlow AI.",
        "Advisory Only: Virtual RED/YELLOW/GREEN states never touch physical traffic cabinets.",
        "Disabled / Heuristic: Live ANPR OCR is off (regex only); emergency & fuel modules use heuristics.",
        "Excluded: Physical GPIO relays, custom Indian YOLO training, multi-user RBAC.",
    ], AMBER_TAG)

    # ---- SLIDE 7: 5. PROBLEM STATEMENTS & PROPOSED SOLUTIONS ----
    s7 = prs.slides.add_slide(blank)
    _add_chrome(s7, "5. Problem Statements & Proposed Solutions", 7)
    _add_card(s7, 0.62, 1.45, 5.85, 2.45, "1. Frames Are Not Movement", [
        "Problem: Single-frame detections count the same car repeatedly.",
        "Solution: ByteTrack Kalman + Hungarian IDs (MOG2 fallback on synthetic video).",
    ], NAVY)
    _add_card(s7, 6.85, 1.45, 5.85, 2.45, "2. CPU Latency on Live Video", [
        "Problem: Multi-stream YOLO on CPU builds frame queues and lag.",
        "Solution: Latest-frame slot (maxsize=2) + adaptive frame skip (2..8).",
    ], TEAL)
    _add_card(s7, 0.62, 4.15, 5.85, 2.45, "3. Unsafe Signal Switching", [
        "Problem: Sudden phase jumps risk conflicting green directions.",
        "Solution: Strict GREEN -> YELLOW -> ALL-RED FSM + anti-starvation.",
    ], TEAL)
    _add_card(s7, 6.85, 4.15, 5.85, 2.45, "4. Unproven Delay Reduction", [
        "Problem: Claims without traffic metrics are unconvincing.",
        "Solution: Seeded SUMO + TraCI Fixed-Time vs. Adaptive AI benchmark.",
    ], NAVY)

    # ---- SLIDE 8: 6. FOUR-PHASE PROJECT ROADMAP ----
    s8 = prs.slides.add_slide(blank)
    _add_chrome(s8, "6. Four-Phase Project Roadmap", 8)
    fig_rm = os.path.join(DIAG_DIR, "fig_roadmap_updated.png")
    if os.path.exists(fig_rm):
        s8.shapes.add_picture(fig_rm, Inches(2.2), Inches(1.35), width=Inches(8.9))

    # ---- SLIDE 9: 7. METHODOLOGY AND IMPLEMENTATION OVERVIEW ----
    s9 = prs.slides.add_slide(blank)
    _add_chrome(s9, "7. Methodology and Implementation Overview", 9)
    _add_table(s9, 0.62, 1.45, 12.1, 5.2,
        ["Module", "Input", "Core Technique", "Output"],
        [
            ["Stream & Video Ingest", "MP4, MJPEG, RTSP, YouTube", "OpenCV, yt-dlp, maxsize=2 slot", "Normalized RGB frames & health"],
            ["Detection & Tracking", "RGB frames", "YOLOv8n + ByteTrack (MOG2 fallback)", "Boxes, classes, persistent IDs"],
            ["ROI & Line Counting", "Tracks, ROI, line P1-P2", "Point-in-polygon + 2D cross product", "DIR A / DIR B counts"],
            ["Speed & Congestion", "Tracks, 2-pt calibration", "Pixel-to-meter scale, occupancy, PCE", "km/h speed, density, congestion"],
            ["Adaptive Signal FSM", "Approach queues & flows", "Webster formula + 4-phase interlocks", "Advisory RYG signal decisions"],
            ["Safety & Corridor", "Tracks, ROIs, graph", "Kinematic IoU, COCO 0/16-19, Dijkstra, Holt", "Crash/cattle/ped alerts, forecasts"],
            ["SUMO Digital Twin", "4-way net XML, 9 scenarios", "TraCI step loop (Fixed / Webster / Max-P)", "Delay, queue, stops, throughput"],
        ], font_size=11.5)

    # ---- SLIDE 10: 8. SYSTEM ARCHITECTURE ----
    s10 = prs.slides.add_slide(blank)
    _add_chrome(s10, "8. System Architecture", 10)
    fig_arch = os.path.join(DIAG_DIR, "fig01_system_architecture.png")
    if os.path.exists(fig_arch):
        s10.shapes.add_picture(fig_arch, Inches(1.8), Inches(1.30), width=Inches(9.7))

    # ---- SLIDE 11: 8.1 LAYER 1 ----
    s11 = prs.slides.add_slide(blank)
    _add_chrome(s11, "8.1 Layer 1: Input, Live Phone & Video Acquisition", 11)
    _add_card(s11, 0.62, 1.45, 5.85, 5.2, "Supported Video & Stream Sources", [
        "Offline Batch Files: .mp4, .avi, .mov via Video Analysis Console.",
        "Android Phone Live: IP Webcam over Wi-Fi or Tailscale (http://<ip>:8080/video).",
        "RTSP / RTSPS & MediaMTX: Larix Broadcaster RTMP push over mobile data.",
        "YouTube Live: Public traffic cams resolved automatically via yt-dlp.",
        "Test Generator: tools/fake_phone_streams/run.py --count 4 for local MJPEG.",
    ], NAVY)
    _add_card(s11, 6.85, 1.45, 5.85, 5.2, "Low-Latency Buffering & Health", [
        "Bounded latest-frame slot (maxsize=2) drops stale frames under CPU load.",
        "Stream states: CONNECTING -> LIVE -> STALLED (>5s) -> OFFLINE (>30s).",
        "Automatic reconnect loop with SSRF validation on user-supplied URLs.",
        "Snapshot Calibration Helper lets operators click Counting Line, Stop Line, Queue ROI, and 2-Point Speed Distance.",
    ], TEAL)

    # ---- SLIDE 12: 8.2 LAYER 2 ----
    s12 = prs.slides.add_slide(blank)
    _add_chrome(s12, "8.2 Layer 2: AI Perception, Safety Heads & Signal Engine", 12)
    _add_card(s12, 0.62, 1.45, 5.85, 5.2, "Core Vision & Adaptive Signal", [
        "FastAPI (:8000) runs YOLOv8n + ByteTrack (MOG2 fallback).",
        "multi_stream_manager.py coordinates 1–8 streams with adaptive skip (2..8).",
        "Webster's cycle C0 = (1.5L + 5) / (1 - Y) clamped between 15s and 75s.",
        "4-phase FSM enforces YELLOW (3–4s) and ALL-RED (1–2s) before switching.",
        "Anti-starvation max red wait + emergency vehicle preemption.",
    ], NAVY)
    _add_card(s12, 6.85, 1.45, 5.85, 5.2, "9 Specialized Vision & Corridor Heads", [
        "Accident Detector: Deceleration >35->0 km/h + sustained IoU >0.25 (>8s).",
        "Stray Animal Hazard: COCO 16–19 isolated from vehicle queue math.",
        "Pedestrian Crosswalk: COCO 0 in crosswalk ROI (+5 to 10s walk time).",
        "ANPR & Violations: Indian plate regex (live OCR off); red-light & wrong-way.",
        "Corridor & Forecasting: NetworkX Dijkstra green wave, Holt 5/15/30m, V2X JSON.",
    ], TEAL)

    # ---- SLIDE 13: 8.3 LAYER 3 ----
    s13 = prs.slides.add_slide(blank)
    _add_chrome(s13, "8.3 Layer 3: Backend Service, Streaming & Persistence", 13)
    _add_card(s13, 0.62, 1.45, 5.85, 5.2, "Node.js + Express Orchestration (:5000)", [
        "17 mounted REST API route groups (/api/streams, /api/live, /api/simulation, /api/junctions, /api/analysis, etc.).",
        "Real-time WebSocket (/ws/live) & SSE (/api/alerts/stream, /api/simulation/stream).",
        "Proxies annotated MJPEG feeds (/api/streams/:id/annotated.mjpeg).",
        "Security: CORS allowlist, path-traversal guard, SSRF guard, STREAM_API_TOKEN.",
    ], NAVY)
    _add_card(s13, 6.85, 1.45, 5.85, 5.2, "MongoDB + In-Memory DBStore Fallback", [
        "15 Mongoose models: Road, Camera, TrafficReading, AnalysisJob, Junction, SignalDecision, AccidentEvent, AnimalHazard, ViolationRecord, ANPRRecord, GreenCorridor, TrafficPrediction, Alert, EnvironmentalTelemetry, PoliceOfficer.",
        "Automatic in-memory DBStore fallback when MongoDB is offline.",
        "18 / 18 backend integration tests pass cleanly.",
    ], TEAL)

    # ---- SLIDE 14: 8.4 LAYER 4 ----
    s14 = prs.slides.add_slide(blank)
    _add_chrome(s14, "8.4 Layer 4: Presentation & Operations Dashboard", 14)
    _add_card(s14, 0.62, 1.45, 12.1, 5.2, "React 18 + Vite Dashboard (21 Routed Pages, Day & Night Modes)", [
        "Core Operations: Main Dashboard (/), Live Control Room (/control-room), Phone Streams (/phone-streams), Live Monitoring (/live), Camera Setup (/cameras), Adaptive Signals (/simulator), SUMO Simulation (/sumo-simulation).",
        "Incidents & Safety: Accident Dispatch (/accidents), Emergency Priority (/emergency), Green Corridor (/corridor), Cattle & Pedestrians (/safety).",
        "Enforcement & Mobility: ANPR & E-Challan (/anpr), Traffic Violations (/violations), AI Prediction (/prediction), V2X SPaT & GLOSA (/v2x), Live Alerts (/alerts).",
        "Analytics & System: Video Analysis (/analysis), Analytics & Reports (/analytics), Corridor Roads (/roads), Analysis History (/history), System Health (/system).",
        "Plus Root Static App: CorridorFlow AI (4-junction Edge/Cloud router, 34/34 Vitest tests pass).",
    ], NAVY)

    # ---- SLIDE 15: 8.5 SUMO DIGITAL TWIN ----
    s15 = prs.slides.add_slide(blank)
    _add_chrome(s15, "8.5 Digital Twin: Eclipse SUMO & TraCI Simulation", 15)
    fig_sumo = os.path.join(DIAG_DIR, "fig06_sumo_traci_loop.png")
    if os.path.exists(fig_sumo):
        s15.shapes.add_picture(fig_sumo, Inches(0.62), Inches(1.45), width=Inches(6.3))
    _add_card(s15, 7.15, 1.45, 5.55, 5.1, "4-Way Indian-Context Intersection", [
        "Network: 4 arms x 250m, 3 lanes/direction, 50 km/h, 16 TLS links (J0).",
        "7 Vehicle Types: car, motorcycle, auto_rickshaw, bus, truck, emergency, bicycle.",
        "9 Scenarios: balanced, north_south_heavy, east_west_heavy, unequal, rush_hour, sudden_surge, night_low, emergency_priority, mixed_indian.",
        "3 Controllers: Fixed-Time, Webster Adaptive, Max-Pressure + live manual/emergency controls.",
    ], TEAL)

    # ---- SLIDE 16: 9. SYSTEM WORKFLOW ----
    s16 = prs.slides.add_slide(blank)
    _add_chrome(s16, "9. System Workflow", 16)
    fig_wf = os.path.join(DIAG_DIR, "fig02_data_flow_pipeline.png")
    if os.path.exists(fig_wf):
        s16.shapes.add_picture(fig_wf, Inches(1.1), Inches(1.65), width=Inches(11.1))

    # ---- SLIDE 17: 10. PROJECT FOLDER STRUCTURE ----
    s17 = prs.slides.add_slide(blank)
    _add_chrome(s17, "10. Project Folder Structure Overview", 17)
    _add_table(s17, 0.62, 1.45, 12.1, 5.2,
        ["Folder / Path", "Contents & Role"],
        [
            ["ai-engine/", "FastAPI (:8000), YOLOv8/ByteTrack/MOG2, safety heads, adaptive signal controller, simulation/ (SUMO & TraCI)"],
            ["backend/", "Express (:5000), 17 route files, 15 Mongoose models, WebSocket/SSE, DBStore fallback, API tests"],
            ["frontend/", "React 18 + Vite (:3000), 21 routed pages, Day/Night themes, Recharts analytics"],
            ["data/", "Sample/uploaded MP4s, create_sample_video.py, generated H.264 outputs & JSON logs"],
            ["deploy/mediamtx/", "MediaMTX config & guide for Larix Broadcaster mobile-data RTMP push"],
            ["tools/", "fake_phone_streams/run.py (4-feed HTTP MJPEG test server), accuracy_check.py, E2E scripts"],
            ["src/, api/, tests/", "CorridorFlow AI 4-junction arterial simulator, Gemini serverless proxy, 34 Vitest tests"],
            ["docs/", "Architecture, API guide, AUDIT_AND_CHANGELOG.md, limitations.md, SUMO_DIGITAL_TWIN.md"],
        ], font_size=12)

    # ---- SLIDE 18: 11. USER FLOW DIAGRAM ----
    s18 = prs.slides.add_slide(blank)
    _add_chrome(s18, "11. User Flow Diagram", 18)
    fig_uf = os.path.join(DIAG_DIR, "fig_user_flow_updated.png")
    if os.path.exists(fig_uf):
        s18.shapes.add_picture(fig_uf, Inches(0.8), Inches(2.0), width=Inches(11.7))

    # ---- SLIDES 19-23: 12. RESULTS AND OUTPUT (ALL 10 NEW IMAGES) ----
    s19 = prs.slides.add_slide(blank)
    _add_two_screenshots(
        s19, 19,
        "01 — Main Dashboard & Live Camera Monitoring (Day Mode)",
        os.path.join(SCR_DIR, "out01_main_dashboard_day.jpg"),
        "Main Dashboard (Corridor Traffic Monitor, Day Mode): Shows ROAD001/CAM001 KPI cards, advisory notice banner, and Time-Series Readings chart.",
        os.path.join(SCR_DIR, "out02_live_monitoring_day.jpg"),
        "Live Camera Monitoring (Day Mode): Moto G32 Tailscale feed (24 ms latency) with blue ROI polygon, yellow counting line, and tracked object #1652 (Car, 56%).",
    )

    s20 = prs.slides.add_slide(blank)
    _add_two_screenshots(
        s20, 20,
        "02 — Adaptive Signals & Video Analysis Console (Day Mode)",
        os.path.join(SCR_DIR, "out03_adaptive_signals_day.jpg"),
        "4-Way Intersection Control Simulator (Day Mode): Junction JUNC001 aerial layout in ADAPTIVE mode with Webster green allocations and Emergency Pre-emption buttons.",
        os.path.join(SCR_DIR, "out04_video_analysis_day.png"),
        "Video Analysis Console (Day Mode): Preloaded CCTV stream selector (traffic_road_01.mp4), MP4/AVI/MOV uploader, and H.264 Processed Video + JSON tabs.",
    )

    s21 = prs.slides.add_slide(blank)
    _add_two_screenshots(
        s21, 21,
        "03 — Corridor Traffic Analytics & Phone Streams Setup",
        os.path.join(SCR_DIR, "out05_corridor_analytics_day.jpg"),
        "Corridor Traffic Analytics (Day Mode): Vehicle classification distribution, calculated volume flow rate (veh/h) bar chart, and Aggregated Window Readings Log (100).",
        os.path.join(SCR_DIR, "out06_phone_streams.jpg"),
        "Phone Streams Registration: Configures Moto G32 Tailscale IP Webcam (http://100.104.29.10:8080/video) for JUNC001 NORTH with Snapshot Calibration Helper.",
    )

    s22 = prs.slides.add_slide(blank)
    _add_two_screenshots(
        s22, 22,
        "04 — Camera Hardware Setup & SUMO Digital Twin",
        os.path.join(SCR_DIR, "out07_camera_setup.jpg"),
        "Camera Setup & Hardware Management: Tailscale setup guide and Registered Camera Devices showing both Mobile (Tailscale) and Fixed CCTV as ONLINE.",
        os.path.join(SCR_DIR, "out08_sumo_simulation.jpg"),
        "SUMO Digital Twin (Live TraCI Positions): 4-way intersection running AI Adaptive (Webster + Demand) with 14 active vehicles, phase state, and per-arm queues.",
    )

    s23 = prs.slides.add_slide(blank)
    _add_two_screenshots(
        s23, 23,
        "05 — Video Analysis (Night Mode) & System Health Diagnostics",
        os.path.join(SCR_DIR, "out09_video_analysis_night.png"),
        "Video Analysis Console (Night Mode): Configured for ROAD001 / CAM001 batch analysis with processed video player and JSON telemetry summary.",
        os.path.join(SCR_DIR, "out10_system_health.jpg"),
        "System Health Diagnostics: Live Python AI Engine (yolov8n.pt), host CPU/RAM, Node.js v24.14.0 process, MongoDB Connected, and Environmental Telemetry.",
    )

    # ---- SLIDE 24: 12.1 SUMO BENCHMARK & AUTOMATED TESTS ----
    s24 = prs.slides.add_slide(blank)
    _add_chrome(s24, "12.1 SUMO Benchmark & Automated Test Summary", 24)
    fig_cmp = os.path.join(DIAG_DIR, "fig10_comparison_results.png")
    if os.path.exists(fig_cmp):
        s24.shapes.add_picture(fig_cmp, Inches(0.62), Inches(1.45), width=Inches(6.2))
    _add_card(s24, 7.05, 1.45, 5.65, 5.1, "Verified Results (East-West Heavy, 120s, Seed 42)", [
        "Total Waiting Time: 2732s -> 2323s (+14.97% improvement).",
        "Max Queue Length: 61.0m -> 23.2m (+61.97% reduction).",
        "Total Stops: 32 -> 23 (+28.12% fewer stops); Throughput: +10.34%.",
        "Automated Suites (All PASS): SUMO (9/9), AI Modules (13/13), E2E (10/10), Streaming (5/5), Backend API (18/18), Vitest (34/34), Vite Build (2,383 modules).",
    ], GREEN_TAG)

    # ---- SLIDE 25: 13. TECHNOLOGIES AND LIBRARIES ----
    s25 = prs.slides.add_slide(blank)
    _add_chrome(s25, "13. Technologies and Libraries We Used", 25)
    _add_card(s25, 0.62, 1.45, 5.85, 5.2, "AI, Vision & Simulation", [
        "Python 3.13.9, FastAPI, Uvicorn",
        "OpenCV 5.0.0, Ultralytics YOLOv8 (8.4.172), PyTorch 2.14.1, FFmpeg",
        "ByteTrack (Kalman + Hungarian) + MOG2 fallback",
        "Eclipse SUMO + TraCI + netconvert",
        "NetworkX 3.7, Scikit-Learn 1.9.0, SciPy, Pandas 3.0.3",
    ], NAVY)
    _add_card(s25, 6.85, 1.45, 5.85, 5.2, "Backend, Database & Frontend", [
        "Node.js v24.14.0, Express 4.19.2, WebSocket (ws), SSE, Multer",
        "MongoDB / Mongoose with automatic in-memory DBStore fallback",
        "React 18.3.1, Vite 5.4.21, React Router 6.23.1, Recharts, Lucide",
        "IP Webcam, RTSP/RTSPS, yt-dlp, MediaMTX RTMP",
        "Vitest (34 tests) & Dockerfiles for containerized deployment",
    ], TEAL)

    # ---- SLIDE 26: 14. LIMITATIONS AND FUTURE WORK ----
    s26 = prs.slides.add_slide(blank)
    _add_chrome(s26, "14. Limitations and Future Work", 26)
    _add_card(s26, 0.62, 1.45, 5.85, 5.2, "Honest Current Limitations", [
        "Advisory-only signals: no physical NEMA / Model-170 cabinet relay.",
        "CPU speed: ~5.0–6.7 FPS per stream on 4-core CPU via frame skipping.",
        "COCO weights lack native auto-rickshaw & Indian ambulance classes.",
        "Live ANPR OCR is off (anpr: false); regex syntax validation only.",
        "Emergency HSV & fuel-saving constants are heuristic/uncalibrated.",
        "No user login/RBAC yet (uses shared STREAM_API_TOKEN).",
    ], AMBER_TAG)
    _add_card(s26, 6.85, 1.45, 5.85, 5.2, "Immediate Next Steps", [
        "Fine-tune YOLOv8 on Indian vehicles (auto-rickshaws, cattle, ambulances).",
        "Integrate PaddleOCR / EasyOCR with a plate-detection model.",
        "Benchmark precision, recall, count error & speed error on >= 3 real CCTV videos.",
        "Add JWT/RBAC user authentication & face/plate privacy blurring.",
    ], NAVY)

    # ---- SLIDE 27: 15. LONG-TERM RESEARCH DIRECTIONS ----
    s27 = prs.slides.add_slide(blank)
    _add_chrome(s27, "15. Long-Term Research Directions", 27)
    _add_card(s27, 0.62, 1.45, 5.85, 5.2, "Multi-Intersection RL & Digital Twin", [
        "Scale Eclipse SUMO from 1 junction to multi-intersection arterial corridors.",
        "Train Reinforcement Learning (RL) agents benchmarked against Webster & Max-Pressure.",
        "Calibrate microscopic SUMO demand directly from live roadside cameras.",
    ], NAVY)
    _add_card(s27, 6.85, 1.45, 5.85, 5.2, "V2X & Hardware-in-the-Loop (HIL)", [
        "Upgrade HTTP JSON SPaT/GLOSA to full ASN.1 SAE J2735 / MQTT RSU telemetry.",
        "Run edge inference on TensorRT FP16/INT8 (e.g., NVIDIA Jetson Orin Nano).",
        "Conduct certified NEMA TS2 / NTCIP hardware-in-the-loop testing after approval.",
    ], TEAL)

    # ---- SLIDE 28: 16. REFERENCES ----
    s28 = prs.slides.add_slide(blank)
    _add_chrome(s28, "16. References", 28)
    refs = [
        "[1] J. Redmon et al., \"You Only Look Once: Unified, Real-Time Object Detection,\" IEEE CVPR, 2016.",
        "[2] A. Bochkovskiy et al., \"YOLOv4: Optimal Speed and Accuracy of Object Detection,\" arXiv:2004.10934, 2020.",
        "[3] Y. Zhang et al., \"ByteTrack: Multi-Object Tracking by Associating Every Detection Box,\" ECCV, 2022.",
        "[4] G. Jocher et al., \"Ultralytics YOLOv8 Documentation,\" https://docs.ultralytics.com (Accessed Dec. 2026).",
        "[5] F. V. Webster, \"Traffic Signal Settings,\" Road Research Technical Paper No. 39, HMSO, 1958.",
        "[6] P. A. Lopez et al., \"Microscopic Traffic Simulation using SUMO,\" IEEE ITSC, 2018.",
        "[7] Eclipse SUMO, \"TraCI Documentation,\" https://sumo.dlr.de/docs/TraCI.html.",
        "[8] OpenCV, FastAPI, Node.js, Express, MongoDB, React & Recharts Official Documentations.",
        "[9] SAE International, \"J2735: V2X Communications Message Set Dictionary,\" 2020.",
    ]
    tb = s28.shapes.add_textbox(Inches(0.62), Inches(1.45), Inches(12.1), Inches(5.3))
    tf = tb.text_frame
    tf.word_wrap = True
    for idx, rf in enumerate(refs):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        r = p.add_run()
        r.text = rf
        r.font.name = "Times New Roman"
        r.font.size = Pt(14)
        r.font.color.rgb = DARK
        p.space_after = Pt(8)

    prs.save(OUT_PPTX)
    print("Generated PPTX:", OUT_PPTX)


if __name__ == "__main__":
    build_ppt()
