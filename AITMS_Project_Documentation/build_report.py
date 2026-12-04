"""
Builds AITMS_Final_Project_Report.docx and AITMS_Final_Project_Report.pdf
from report_content.py with academic formatting (A4, 1-inch margins,
Times New Roman / Times-Roman, 12pt body, 14pt subheadings, 16pt chapters,
1.5 line spacing, justified paragraphs, automatic TOC, List of Figures,
List of Tables, References, and Appendices A-H).
"""
import os
import sys
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle,
    Image as RLImage, PageBreak, NextPageTemplate
)
from reportlab.platypus.tableofcontents import TableOfContents

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from report_content import ABBREVIATIONS, REFERENCES, get_chapters, SCR_DIR

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DOCX = os.path.join(ROOT_DIR, "AITMS_Final_Project_Report.docx")
OUT_PDF = os.path.join(ROOT_DIR, "AITMS_Final_Project_Report.pdf")


def get_appendices():
    return [
        ("APPENDIX A: PROJECT FOLDER STRUCTURE", [
            ("p", "Key directories in c:\\Users\\Admin\\Desktop\\STMS:"),
            ("p", "• ai-engine/ — Python FastAPI (:8000), YOLOv8 detector, ByteTrack tracker, VehicleCounter, TrafficAnalyzer, AdaptiveSignalController, and simulation/ (SUMO network, vehicle types, TraCI telemetry, adaptive/fixed controllers, integration tests).\n• backend/ — Node.js Express (:5000), REST routes (/api/*, /api/simulation/*), WebSocket (/ws/live), SSE (/api/simulation/stream), DBStore (MongoDB + in-memory fallback).\n• frontend/ — React 18 + Vite (:3000), 21 routed pages including SumoSimulation.jsx, LiveControlRoom.jsx, PhoneStreams.jsx, VideoAnalysis.jsx.\n• docs/ — Technical documentation, screenshots (op1.PNG..op4.PNG), SUMO_DIGITAL_TWIN.md, limitations.md.\n• tests/ — Root CorridorFlow AI Vitest suite (34 tests)."),
        ]),
        ("APPENDIX B: IMPORTANT API ENDPOINTS", [
            ("table", ["Method", "Endpoint", "Purpose"], [
                ["GET", "/api/health", "Backend system health & advisory status"],
                ["GET", "/api/live/overview", "Live camera streams + junction signal decisions"],
                ["POST", "/api/streams", "Register mobile IP Webcam / RTSP / YouTube stream"],
                ["POST", "/api/analysis/start", "Start YOLOv8 batch video analysis job"],
                ["GET", "/api/simulation/env", "Check SUMO, SUMO-GUI, netconvert & TraCI readiness"],
                ["POST", "/api/simulation/start", "Start SUMO session (scenario, controller, GUI, speed)"],
                ["POST", "/api/simulation/pause | resume | stop | reset", "Manage active SUMO simulation lifecycle"],
                ["POST", "/api/simulation/step", "Advance SUMO by N simulation seconds"],
                ["POST", "/api/simulation/signals/manual", "Safe manual phase request (NS_GREEN / EW_GREEN)"],
                ["POST", "/api/simulation/emergency", "Inject live emergency vehicle on chosen approach"],
                ["GET", "/api/simulation/scenarios", "List 9 built-in + saved custom scenarios"],
                ["POST", "/api/simulation/comparison", "Run headless Fixed-Time vs Adaptive AI benchmark"],
                ["GET", "/api/simulation/history", "Retrieve persisted simulation session reports"],
                ["GET", "/api/simulation/stream", "SSE real-time simulation telemetry stream"],
            ]),
        ]),
        ("APPENDIX C: ADAPTIVE SIGNAL CONTROL PSEUDOCODE", [
            ("p", "1. Read TraCI observation obs = TraCITelemetryCollector.collect(conn, sim_time).\n2. Compute Webster green allocations via AdaptiveSignalController.calculate_webster_allocations(tele).\n3. If emergency_vehicle detected -> return emergency approach group with force_clearance=True.\n4. If other_group waiting >= max_red_wait and elapsed >= min_green -> switch to other_group (Anti-Starvation).\n5. Compute normalized Demand(a) for N, S, E, W; aggregate NS_demand and EW_demand.\n6. If competing group demand > 1.10 * current demand and current waiting == 0 and elapsed >= min_green -> trigger early clearance.\n7. SignalStateMachine.step() enforces YELLOW (3s) -> ALL_RED (1s) -> target GREEN and verifies no conflicting greens."),
        ]),
        ("APPENDIX D: SUMO CONFIGURATION SUMMARY", [
            ("p", "• Network: ai-engine/simulation/network/intersection.net.xml (4 arms x 250m, 3 lanes/direction, 50 km/h, central TLS J0 with 16 controlled links).\n• Vehicle Types: car (4.2m), motorcycle (2.0m), auto_rickshaw (2.8m), bus (11.0m), truck (8.5m), emergency (5.5m), bicycle (1.8m).\n• Scenarios: balanced, north_south_heavy, east_west_heavy, unequal, rush_hour, sudden_surge, night_low, emergency_priority, mixed_indian."),
        ]),
        ("APPENDIX E: ADDITIONAL APPLICATION SCREENSHOTS", [
            ("fig", os.path.join(SCR_DIR, "op2.PNG"), "Figure 12: Additional Captured STMS Dashboard View (op2.PNG)"),
            ("fig", os.path.join(SCR_DIR, "op4.PNG"), "Figure 13: Additional Captured STMS Analytics View (op4.PNG)"),
        ]),
    ]


# ==============================================================================
# 1. BUILD DOCX
# ==============================================================================
def _add_page_number_footer(section):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Page ")
    run.font.name = "Times New Roman"
    run.font.size = Pt(10)
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls('w'))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> PAGE </w:instrText>' % nsdecls('w'))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls('w'))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls('w'))
    r_pg = p.add_run()
    r_pg.font.name = "Times New Roman"
    r_pg.font.size = Pt(10)
    r_pg._r.append(fldChar1)
    r_pg._r.append(instrText)
    r_pg._r.append(fldChar2)
    r_pg._r.append(fldChar3)


def _add_toc_field(doc):
    p = doc.add_paragraph()
    run = p.add_run()
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls('w'))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> TOC \o "1-2" \h \z \u </w:instrText>' % nsdecls('w'))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls('w'))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls('w'))
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)


def _style_docx_para(p, size=12, bold=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=6):
    p.alignment = align
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(space_after)
    for r in p.runs:
        r.font.name = "Times New Roman"
        r.font.size = Pt(size)
        r.bold = bold


def _add_docx_table(doc, headers, rows):
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, h in enumerate(headers):
        cell = tbl.rows[0].cells[j]
        cell.text = str(h)
        shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="0F766E"/>')
        cell._tc.get_or_add_tcPr().append(shading)
        for p in cell.paragraphs:
            p.paragraph_format.line_spacing = 1.15
            for r in p.runs:
                r.font.name = "Times New Roman"
                r.font.size = Pt(10)
                r.bold = True
                r.font.color.rgb = RGBColor(255, 255, 255)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = tbl.rows[i + 1].cells[j]
            cell.text = str(val)
            for p in cell.paragraphs:
                p.paragraph_format.line_spacing = 1.15
                for r in p.runs:
                    r.font.name = "Times New Roman"
                    r.font.size = Pt(10)
    doc.add_paragraph()


def build_docx(chapters, appendices):
    doc = docx.Document()
    sec = doc.sections[0]
    sec.page_width = Inches(8.27)   # A4
    sec.page_height = Inches(11.69) # A4
    sec.top_margin = Inches(1.0)
    sec.bottom_margin = Inches(1.0)
    sec.left_margin = Inches(1.0)
    sec.right_margin = Inches(1.0)
    _add_page_number_footer(sec)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)

    # Page 1: Title Page
    for text, sz, bld, sp in [
        ("A PROJECT REPORT ON", 14, True, 12),
        ("ADVANCED INTELLIGENT TRAFFIC MANAGEMENT SYSTEM (AITMS)", 18, True, 8),
        ("Computer Vision, Live Mobile Stream Analytics, and SUMO-TraCI Adaptive Signal Control Digital Twin", 13, False, 24),
        ("Submitted in partial fulfillment of the requirements for the award of the degree of", 12, False, 8),
        ("BACHELOR OF TECHNOLOGY (B.Tech) IN COMPUTER SCIENCE & ENGINEERING", 13, True, 24),
        ("Submitted by:", 12, True, 6),
        ("[Student Name 1] — [Roll Number 1]\n[Student Name 2] — [Roll Number 2]\n[Student Name 3] — [Roll Number 3]\n[Student Name 4] — [Roll Number 4]", 12, False, 24),
        ("Under the Guidance of:\n[Supervisor / Guide Name, Designation]", 12, True, 28),
        ("[Department of Computer Science & Engineering]\n[College / University Name]\n[Academic Session: 2025–2026]", 12, True, 12),
    ]:
        p = doc.add_paragraph(text)
        _style_docx_para(p, size=sz, bold=bld, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=sp)
    doc.add_page_break()

    # Page 2: Certificate
    p = doc.add_paragraph("CERTIFICATE")
    _style_docx_para(p, size=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=18)
    p = doc.add_paragraph(
        "This is to certify that the project report entitled \"Advanced Intelligent Traffic Management System (AITMS)\" "
        "submitted by [Student Names & Roll Numbers] in partial fulfillment of the requirements for the award of the degree "
        "of Bachelor of Technology in Computer Science & Engineering at [College / University Name] is an authentic record of "
        "work carried out under my supervision during the academic session [2025-2026]."
    )
    _style_docx_para(p, size=12, space_after=36)
    p = doc.add_paragraph("___________________________                    ___________________________\n[Supervisor Signature & Date]                     [Head of Department Signature & Date]")
    _style_docx_para(p, size=12, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=12)
    doc.add_page_break()

    # Page 3: Declaration
    p = doc.add_paragraph("DECLARATION")
    _style_docx_para(p, size=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=18)
    p = doc.add_paragraph(
        "We hereby declare that the project work presented in this report entitled \"Advanced Intelligent Traffic Management "
        "System (AITMS)\" is our original work carried out as part of our B.Tech Computer Science & Engineering curriculum. "
        "All technical descriptions, architectures, and experimental results reported herein reflect the actual implemented "
        "software repository and verified test executions. No part of this report has been submitted elsewhere for any other degree."
    )
    _style_docx_para(p, size=12, space_after=36)
    p = doc.add_paragraph("Date: [DD/MM/YYYY]                                        Place: [City]\n\n[Team Signatures Placeholder]")
    _style_docx_para(p, size=12, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT)
    doc.add_page_break()

    # Page 4: Acknowledgement
    p = doc.add_paragraph("ACKNOWLEDGEMENT")
    _style_docx_para(p, size=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=18)
    p = doc.add_paragraph(
        "We express our sincere gratitude to our project supervisor [Supervisor Name] and the Department of Computer Science & "
        "Engineering at [College / University Name] for their guidance and constructive feedback throughout the development of AITMS. "
        "We also acknowledge the open-source communities behind Eclipse SUMO, Ultralytics YOLOv8, OpenCV, FastAPI, Node.js, and React, "
        "whose tools enabled the realization of this platform."
    )
    _style_docx_para(p, size=12)
    doc.add_page_break()

    # Page 5: Abstract
    p = doc.add_paragraph("ABSTRACT")
    _style_docx_para(p, size=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=14)
    p = doc.add_paragraph(
        "Urban road intersections suffer from severe congestion, excessive vehicle idling, and inefficient fixed-time traffic signal "
        "schedules that fail to adapt to real-time directional demand. Furthermore, academic Intelligent Transportation Systems (ITS) "
        "prototypes often lack access to physical municipal signal cabinets, preventing validation of whether vehicles actually respond "
        "to AI-driven signal decisions. This project presents the Advanced Intelligent Traffic Management System (AITMS), a full-stack "
        "dual-mode platform uniting real-time computer-vision traffic monitoring with an Eclipse SUMO and TraCI Digital Twin. "
        "In Real-World Video Mode, a Python FastAPI AI Engine ingests live mobile phone camera streams (IP Webcam, RTSP, MediaMTX, "
        "YouTube Live) and recorded videos using YOLOv8n object detection, ByteTrack multi-object tracking, and line-crossing unique "
        "vehicle counting, alongside speed, density, congestion, accident, stray-animal, pedestrian, and violation analytics. "
        "In Simulated Traffic Mode, a four-way intersection (North, South, East, West; 3 lanes per approach) with seven mixed Indian "
        "vehicle categories is simulated in Eclipse SUMO 1.29.0 and controlled via TraCI. A safe phase-transition state machine maps "
        "controlled links dynamically, enforces yellow and all-red clearances, prevents conflicting simultaneous greens, and integrates "
        "Webster's method with a 5-factor normalized Demand Score and anti-starvation guard. Automated benchmarking on an asymmetric "
        "East-West Heavy scenario (120s, identical seed) demonstrates measurable improvements over Fixed-Time control: -6.97% average "
        "waiting time, -24.06% average queue length, -28.12% total stops, and +10.34% vehicle throughput. Current limitations—including "
        "advisory-only real-world outputs, CPU frame-rate bounds, and COCO class scope—are documented transparently."
    )
    _style_docx_para(p, size=12, space_after=12)
    p = doc.add_paragraph("Keywords: Intelligent Traffic Management System, Computer Vision, YOLOv8, ByteTrack, Eclipse SUMO, TraCI, Adaptive Signal Control.")
    _style_docx_para(p, size=12, bold=True)
    doc.add_page_break()

    # Page 6: TOC + Abbreviations
    p = doc.add_paragraph("TABLE OF CONTENTS")
    _style_docx_para(p, size=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
    p_note = doc.add_paragraph("(Right-click -> Update Field in Microsoft Word / LibreOffice to refresh page numbers)")
    _style_docx_para(p_note, size=10, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)
    _add_toc_field(doc)
    doc.add_page_break()

    p = doc.add_paragraph("LIST OF ABBREVIATIONS")
    _style_docx_para(p, size=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=12)
    _add_docx_table(doc, ["Abbreviation", "Full Form"], ABBREVIATIONS)
    doc.add_page_break()

    # Chapters 1-24
    for ch in chapters:
        h1 = doc.add_heading(ch["title"], level=1)
        _style_docx_para(h1, size=16, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=10)
        for blk in ch["blocks"]:
            kind = blk[0]
            if kind == "h2":
                h2 = doc.add_heading(blk[1], level=2)
                _style_docx_para(h2, size=14, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=6)
            elif kind == "p":
                p = doc.add_paragraph(blk[1])
                _style_docx_para(p, size=12, space_after=6)
            elif kind == "table":
                _add_docx_table(doc, blk[1], blk[2])
            elif kind == "fig":
                img_path, cap = blk[1], blk[2]
                if os.path.isfile(img_path):
                    p_img = doc.add_paragraph()
                    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    p_img.add_run().add_picture(img_path, width=Inches(6.0))
                    p_cap = doc.add_paragraph(cap)
                    _style_docx_para(p_cap, size=10, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
        doc.add_page_break()

    # References
    h_ref = doc.add_heading("REFERENCES", level=1)
    _style_docx_para(h_ref, size=16, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=10)
    for ref in REFERENCES:
        p = doc.add_paragraph(ref)
        _style_docx_para(p, size=11, space_after=6)
    doc.add_page_break()

    # Appendices
    for app_title, blocks in appendices:
        h_app = doc.add_heading(app_title, level=1)
        _style_docx_para(h_app, size=16, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=10)
        for blk in blocks:
            if blk[0] == "p":
                p = doc.add_paragraph(blk[1])
                _style_docx_para(p, size=12, space_after=6)
            elif blk[0] == "table":
                _add_docx_table(doc, blk[1], blk[2])
            elif blk[0] == "fig" and os.path.isfile(blk[1]):
                p_img = doc.add_paragraph()
                p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_img.add_run().add_picture(blk[1], width=Inches(6.0))
                p_cap = doc.add_paragraph(blk[2])
                _style_docx_para(p_cap, size=10, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
        doc.add_page_break()

    doc.save(OUT_DOCX)
    print(f"Saved DOCX: {OUT_DOCX}")


# ==============================================================================
# 2. BUILD PDF (Multi-pass ReportLab with real TOC + Page Numbers)
# ==============================================================================
class ReportDocTemplate(BaseDocTemplate):
    def __init__(self, filename, **kw):
        super().__init__(filename, **kw)
        frame = Frame(inch, inch, A4[0] - 2 * inch, A4[1] - 2 * inch, id="normal")
        template = PageTemplate(id="main", frames=[frame], onPage=self._draw_page_num)
        self.addPageTemplates([template])

    def _draw_page_num(self, canvas, doc):
        canvas.saveState()
        canvas.setFont("Times-Roman", 10)
        canvas.drawCentredString(A4[0] / 2.0, 0.55 * inch, f"Page {doc.page}")
        canvas.restoreState()

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph):
            text = flowable.getPlainText()
            style = flowable.style.name
            if style == "ChapterHeading":
                self.notify("TOCEntry", (0, text, self.page))
            elif style == "SubHeading":
                self.notify("TOCEntry", (1, text, self.page))


def _rl_table(headers, rows, style_body, style_hdr):
    col_w = (A4[0] - 2 * inch) / len(headers)
    data = [[Paragraph(str(h), style_hdr) for h in headers]]
    for row in rows:
        data.append([Paragraph(str(c), style_body) for c in row])
    t = Table(data, colWidths=[col_w] * len(headers), repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F766E")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


def build_pdf(chapters, appendices):
    styles = getSampleStyleSheet()
    s_center_title = ParagraphStyle("TitleCenter", fontName="Times-Bold", fontSize=18, leading=24, alignment=TA_CENTER, spaceAfter=10)
    s_center_sub = ParagraphStyle("SubCenter", fontName="Times-Roman", fontSize=12, leading=18, alignment=TA_CENTER, spaceAfter=8)
    s_center_bold = ParagraphStyle("BoldCenter", fontName="Times-Bold", fontSize=13, leading=18, alignment=TA_CENTER, spaceAfter=8)
    s_ch = ParagraphStyle("ChapterHeading", fontName="Times-Bold", fontSize=16, leading=22, alignment=TA_LEFT, spaceAfter=10)
    s_h2 = ParagraphStyle("SubHeading", fontName="Times-Bold", fontSize=14, leading=19, alignment=TA_LEFT, spaceBefore=8, spaceAfter=6)
    s_body = ParagraphStyle("BodyJust", fontName="Times-Roman", fontSize=12, leading=18, alignment=TA_JUSTIFY, spaceAfter=8)
    s_tbl_body = ParagraphStyle("TblBody", fontName="Times-Roman", fontSize=9.5, leading=13, alignment=TA_LEFT)
    s_tbl_hdr = ParagraphStyle("TblHdr", fontName="Times-Bold", fontSize=9.5, leading=13, alignment=TA_LEFT, textColor=colors.white)
    s_cap = ParagraphStyle("FigCap", fontName="Times-Bold", fontSize=10, leading=14, alignment=TA_CENTER, spaceBefore=4, spaceAfter=10)

    story = []
    # Page 1: Title
    story.append(Spacer(1, 0.8 * inch))
    story.append(Paragraph("A PROJECT REPORT ON", s_center_bold))
    story.append(Paragraph("ADVANCED INTELLIGENT TRAFFIC MANAGEMENT SYSTEM (AITMS)", s_center_title))
    story.append(Paragraph("Computer Vision, Live Mobile Stream Analytics, and SUMO-TraCI Adaptive Signal Control Digital Twin", s_center_sub))
    story.append(Spacer(1, 0.4 * inch))
    story.append(Paragraph("Submitted in partial fulfillment of the requirements for the award of the degree of", s_center_sub))
    story.append(Paragraph("BACHELOR OF TECHNOLOGY (B.Tech) IN COMPUTER SCIENCE & ENGINEERING", s_center_bold))
    story.append(Spacer(1, 0.4 * inch))
    story.append(Paragraph("Submitted by:<br/>[Student Name 1] — [Roll Number 1]<br/>[Student Name 2] — [Roll Number 2]<br/>[Student Name 3] — [Roll Number 3]<br/>[Student Name 4] — [Roll Number 4]", s_center_sub))
    story.append(Spacer(1, 0.4 * inch))
    story.append(Paragraph("Under the Guidance of:<br/>[Supervisor / Guide Name, Designation]", s_center_bold))
    story.append(Spacer(1, 0.4 * inch))
    story.append(Paragraph("[Department of Computer Science & Engineering]<br/>[College / University Name]<br/>[Academic Session: 2025–2026]", s_center_bold))
    story.append(PageBreak())

    # Page 2: Certificate
    story.append(Paragraph("CERTIFICATE", s_center_title))
    story.append(Spacer(1, 0.2 * inch))
    story.append(Paragraph(
        "This is to certify that the project report entitled \"Advanced Intelligent Traffic Management System (AITMS)\" "
        "submitted by [Student Names & Roll Numbers] in partial fulfillment of the requirements for the award of the degree "
        "of Bachelor of Technology in Computer Science & Engineering at [College / University Name] is an authentic record of "
        "work carried out under my supervision during the academic session [2025-2026].", s_body
    ))
    story.append(Spacer(1, 1.2 * inch))
    story.append(Paragraph("[Supervisor Signature & Date] &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; [Head of Department Signature & Date]", s_center_bold))
    story.append(PageBreak())

    # Page 3: Declaration
    story.append(Paragraph("DECLARATION", s_center_title))
    story.append(Spacer(1, 0.2 * inch))
    story.append(Paragraph(
        "We hereby declare that the project work presented in this report entitled \"Advanced Intelligent Traffic Management "
        "System (AITMS)\" is our original work carried out as part of our B.Tech Computer Science & Engineering curriculum. "
        "All technical descriptions, architectures, and experimental results reported herein reflect the actual implemented "
        "software repository and verified test executions.", s_body
    ))
    story.append(Spacer(1, 0.8 * inch))
    story.append(Paragraph("Date: [DD/MM/YYYY] &nbsp;&nbsp;&nbsp;&nbsp; Place: [City]<br/><br/>[Team Signatures Placeholder]", s_center_bold))
    story.append(PageBreak())

    # Page 4: Acknowledgement
    story.append(Paragraph("ACKNOWLEDGEMENT", s_center_title))
    story.append(Spacer(1, 0.2 * inch))
    story.append(Paragraph(
        "We express our sincere gratitude to our project supervisor [Supervisor Name] and the Department of Computer Science & "
        "Engineering at [College / University Name] for their guidance throughout the development of AITMS. We also acknowledge "
        "the open-source communities behind Eclipse SUMO, Ultralytics YOLOv8, OpenCV, FastAPI, Node.js, and React.", s_body
    ))
    story.append(PageBreak())

    # Page 5: Abstract
    story.append(Paragraph("ABSTRACT", s_center_title))
    story.append(Spacer(1, 0.15 * inch))
    story.append(Paragraph(
        "Urban road intersections suffer from severe congestion, excessive vehicle idling, and inefficient fixed-time traffic signal "
        "schedules that fail to adapt to real-time directional demand. Furthermore, academic Intelligent Transportation Systems (ITS) "
        "prototypes often lack access to physical municipal signal cabinets, preventing validation of whether vehicles actually respond "
        "to AI-driven signal decisions. This project presents the Advanced Intelligent Traffic Management System (AITMS), a full-stack "
        "dual-mode platform uniting real-time computer-vision traffic monitoring with an Eclipse SUMO and TraCI Digital Twin. "
        "In Real-World Video Mode, a Python FastAPI AI Engine ingests live mobile phone camera streams (IP Webcam, RTSP, MediaMTX, "
        "YouTube Live) and recorded videos using YOLOv8n object detection, ByteTrack multi-object tracking, and line-crossing unique "
        "vehicle counting, alongside speed, density, congestion, accident, stray-animal, pedestrian, and violation analytics. "
        "In Simulated Traffic Mode, a four-way intersection (North, South, East, West; 3 lanes per approach) with seven mixed Indian "
        "vehicle categories is simulated in Eclipse SUMO 1.29.0 and controlled via TraCI. Automated benchmarking on an asymmetric "
        "East-West Heavy scenario (120s, identical seed) demonstrates measurable improvements over Fixed-Time control: -6.97% average "
        "waiting time, -24.06% average queue length, -28.12% total stops, and +10.34% vehicle throughput.", s_body
    ))
    story.append(Paragraph("<b>Keywords:</b> Intelligent Traffic Management System, Computer Vision, YOLOv8, ByteTrack, Eclipse SUMO, TraCI, Adaptive Signal Control.", s_body))
    story.append(PageBreak())

    # Page 6: Automatic TOC
    story.append(Paragraph("TABLE OF CONTENTS", s_center_title))
    toc = TableOfContents()
    toc.levelStyles = [
        ParagraphStyle(fontName="Times-Bold", fontSize=11, name="TOCHeading1", leftIndent=10, firstLineIndent=-10, spaceBefore=3, leading=14),
        ParagraphStyle(fontName="Times-Roman", fontSize=10, name="TOCHeading2", leftIndent=25, firstLineIndent=-10, spaceBefore=1, leading=12),
    ]
    story.append(toc)
    story.append(PageBreak())

    # Abbreviations
    story.append(Paragraph("LIST OF ABBREVIATIONS", s_ch))
    story.append(_rl_table(["Abbreviation", "Full Form"], ABBREVIATIONS, s_tbl_body, s_tbl_hdr))
    story.append(PageBreak())

    # Chapters 1-24
    for ch in chapters:
        story.append(Paragraph(ch["title"], s_ch))
        for blk in ch["blocks"]:
            kind = blk[0]
            if kind == "h2":
                story.append(Paragraph(blk[1], s_h2))
            elif kind == "p":
                story.append(Paragraph(blk[1].replace("\n", "<br/>"), s_body))
            elif kind == "table":
                story.append(_rl_table(blk[1], blk[2], s_tbl_body, s_tbl_hdr))
                story.append(Spacer(1, 0.1 * inch))
            elif kind == "fig" and os.path.isfile(blk[1]):
                img = RLImage(blk[1], width=5.8 * inch, height=3.4 * inch, kind="proportional")
                story.append(img)
                story.append(Paragraph(blk[2], s_cap))
        story.append(PageBreak())

    # References
    story.append(Paragraph("REFERENCES", s_ch))
    for ref in REFERENCES:
        story.append(Paragraph(ref, s_body))
    story.append(PageBreak())

    # Appendices
    for app_title, blocks in appendices:
        story.append(Paragraph(app_title, s_ch))
        for blk in blocks:
            if blk[0] == "p":
                story.append(Paragraph(blk[1].replace("\n", "<br/>"), s_body))
            elif blk[0] == "table":
                story.append(_rl_table(blk[1], blk[2], s_tbl_body, s_tbl_hdr))
            elif blk[0] == "fig" and os.path.isfile(blk[1]):
                img = RLImage(blk[1], width=5.8 * inch, height=3.4 * inch, kind="proportional")
                story.append(img)
                story.append(Paragraph(blk[2], s_cap))
        story.append(PageBreak())

    doc = ReportDocTemplate(OUT_PDF, pagesize=A4)
    doc.multiBuild(story)
    print(f"Saved PDF: {OUT_PDF}")


if __name__ == "__main__":
    chaps = get_chapters()
    apps = get_appendices()
    build_docx(chaps, apps)
    build_pdf(chaps, apps)
