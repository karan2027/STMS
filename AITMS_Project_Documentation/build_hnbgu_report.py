"""
Builds STMS_Updated_Project_Report.pdf and STMS_Updated_Project_Report.docx
in the exact HNBGU B.Tech. Seventh Semester Major Project Report format.
"""
import os
import sys
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

from PIL import Image as PILImage
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle,
    Image as RLImage, PageBreak, NextPageTemplate
)
from reportlab.platypus.tableofcontents import TableOfContents

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hnbgu_report_content import (
    TITLE_META,
    ABSTRACT_PARAGRAPHS,
    ACKNOWLEDGEMENT_PARAGRAPHS,
    ABBREVIATIONS,
    REFERENCES,
    get_chapters,
    get_appendices,
)

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PDF = os.path.join(ROOT_DIR, "STMS_Updated_Project_Report.pdf")
OUT_DOCX = os.path.join(ROOT_DIR, "STMS_Updated_Project_Report.docx")

ROMAN_MAP = {1: "i", 2: "ii", 3: "iii", 4: "iv", 5: "v", 6: "vi", 7: "vii", 8: "viii"}


def _collect_figures_and_tables(chapters, appendices):
    figs = []
    tables = []
    for ch in chapters:
        for b in ch["blocks"]:
            if b[0] == "fig":
                cap = b[2]
                parts = cap.split(" ", 2)
                if len(parts) >= 3 and parts[0] == "Figure":
                    figs.append((parts[1], parts[2]))
                else:
                    figs.append((str(len(figs) + 1), cap))
            elif b[0] == "table_caption":
                cap = b[1]
                parts = cap.split(" ", 2)
                if len(parts) >= 3 and parts[0] == "Table":
                    tables.append((parts[1].rstrip("."), parts[2]))
                else:
                    tables.append((str(len(tables) + 1), cap))
    for sec in appendices["sections"]:
        if sec.get("table_caption"):
            cap = sec["table_caption"]
            parts = cap.split(" ", 2)
            if len(parts) >= 3 and parts[0] == "Table":
                tables.append((parts[1].rstrip("."), parts[2]))
    return figs, tables


# ==============================================================================
# 1. REPORTLAB PDF BUILDER
# ==============================================================================
class HNBGUReportDoc(BaseDocTemplate):
    def __init__(self, filename, **kwargs):
        super().__init__(filename, **kwargs)
        self.arabic_offset = 6  # Updated dynamically when MainBody starts

    def handle_nextPageTemplate(self, pt_id):
        super().handle_nextPageTemplate(pt_id)

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph):
            style_name = flowable.style.name
            text = flowable.getPlainText()
            if style_name == "ChapterHeading":
                self.notify("TOCEntry", (0, text, self.page - self.arabic_offset))
            elif style_name == "SubHeading1":
                self.notify("TOCEntry", (1, text, self.page - self.arabic_offset))
            elif style_name == "SubHeading2":
                self.notify("TOCEntry", (2, text, self.page - self.arabic_offset))
            elif style_name == "MainBodyMarker":
                self.arabic_offset = self.page - 1


def _draw_roman_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Times-Roman", 10)
    roman = ROMAN_MAP.get(doc.page, str(doc.page))
    canvas.drawCentredString(A4[0] / 2.0, 0.55 * inch, roman)
    canvas.restoreState()


def _draw_arabic_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Times-Roman", 10)
    num = max(1, doc.page - doc.arabic_offset)
    canvas.drawCentredString(A4[0] / 2.0, 0.55 * inch, str(num))
    canvas.restoreState()


def _rl_table(headers, rows, col_widths=None):
    data = [headers] + rows
    s_hdr = ParagraphStyle("TH", fontName="Times-Bold", fontSize=10, leading=12.5, textColor=colors.black, alignment=TA_LEFT)
    s_cell = ParagraphStyle("TD", fontName="Times-Roman", fontSize=9.5, leading=12.5, textColor=colors.black, alignment=TA_LEFT)
    formatted = [[Paragraph(str(c), s_hdr) for c in data[0]]]
    for r in data[1:]:
        formatted.append([Paragraph(str(c), s_cell) for c in r])

    avail = A4[0] - 2.0 * inch
    if not col_widths:
        col_widths = [avail / len(headers)] * len(headers)

    t = Table(formatted, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e2e2")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#777777")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


def _rl_image(img_path, max_w=6.0 * inch, max_h=3.9 * inch):
    with PILImage.open(img_path) as im:
        iw, ih = im.size
    ratio = min(max_w / iw, max_h / ih)
    return RLImage(img_path, width=iw * ratio, height=ih * ratio)


def build_pdf():
    chapters = get_chapters()
    appendices = get_appendices()
    figs_list, tables_list = _collect_figures_and_tables(chapters, appendices)

    doc = HNBGUReportDoc(
        OUT_PDF,
        pagesize=A4,
        leftMargin=1.0 * inch,
        rightMargin=1.0 * inch,
        topMargin=0.95 * inch,
        bottomMargin=0.95 * inch,
        title="Smart Traffic Management System - Updated Project Report",
        author="Chhotelal Kushwaha, Arunabha Nag, Shweta Maurya",
    )

    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="normal")
    doc.addPageTemplates([
        PageTemplate(id="FrontMatter", frames=[frame], onPage=_draw_roman_footer),
        PageTemplate(id="MainBody", frames=[frame], onPage=_draw_arabic_footer),
    ])

    # Styles matching the attached HNBGU PDF
    st_cover_title = ParagraphStyle("CoverTitle", fontName="Times-Bold", fontSize=18, leading=24, alignment=TA_CENTER, spaceAfter=14)
    st_cover_sub = ParagraphStyle("CoverSub", fontName="Times-Bold", fontSize=13, leading=18, alignment=TA_CENTER, spaceAfter=14)
    st_cover_italic = ParagraphStyle("CoverItalic", fontName="Times-BoldItalic", fontSize=12, leading=17, alignment=TA_CENTER, spaceAfter=8)
    st_cover_name = ParagraphStyle("CoverName", fontName="Times-Bold", fontSize=13, leading=18, alignment=TA_CENTER, spaceAfter=6)
    st_cover_norm = ParagraphStyle("CoverNorm", fontName="Times-Bold", fontSize=11, leading=16, alignment=TA_CENTER, spaceAfter=4)

    st_front_h = ParagraphStyle("FrontHeading", fontName="Times-Bold", fontSize=14, leading=18, alignment=TA_CENTER, spaceAfter=14)
    st_ch_h = ParagraphStyle("ChapterHeading", fontName="Times-Bold", fontSize=15, leading=20, alignment=TA_CENTER, spaceBefore=4, spaceAfter=14)
    st_h2 = ParagraphStyle("SubHeading1", fontName="Times-Bold", fontSize=13, leading=17, alignment=TA_LEFT, spaceBefore=12, spaceAfter=6)
    st_h3 = ParagraphStyle("SubHeading2", fontName="Times-Bold", fontSize=12, leading=16, alignment=TA_LEFT, spaceBefore=8, spaceAfter=4)
    st_body = ParagraphStyle("Body", fontName="Times-Roman", fontSize=11.5, leading=17.5, alignment=TA_JUSTIFY, spaceAfter=8)
    st_bullet = ParagraphStyle("Bullet", fontName="Times-Roman", fontSize=11.5, leading=17.0, alignment=TA_JUSTIFY, leftIndent=18, firstLineIndent=-10, spaceAfter=4)
    st_tbl_cap = ParagraphStyle("TblCap", fontName="Times-Bold", fontSize=11, leading=14, alignment=TA_LEFT, spaceBefore=8, spaceAfter=4)
    st_fig_cap = ParagraphStyle("FigCap", fontName="Times-Italic", fontSize=10.5, leading=14, alignment=TA_CENTER, spaceBefore=4, spaceAfter=10)
    st_ref = ParagraphStyle("Ref", fontName="Times-Roman", fontSize=10.5, leading=14.5, alignment=TA_JUSTIFY, leftIndent=20, firstLineIndent=-20, spaceAfter=5)
    st_marker = ParagraphStyle("MainBodyMarker", fontName="Times-Roman", fontSize=1, leading=1)

    story = []

    # ---- PAGE i: COVER PAGE ----
    story.append(Spacer(1, 0.25 * inch))
    story.append(Paragraph(TITLE_META["title"], st_cover_title))
    story.append(Paragraph(TITLE_META["subtitle"], st_cover_sub))
    story.append(Spacer(1, 0.1 * inch))
    story.append(Paragraph("Submitted by", st_cover_italic))
    for nm in TITLE_META["submitted_by"]:
        story.append(Paragraph(nm, st_cover_name))
    story.append(Spacer(1, 0.12 * inch))
    story.append(Paragraph(TITLE_META["course"], st_cover_norm))
    story.append(Paragraph(TITLE_META["supervisor"], st_cover_italic))
    story.append(Spacer(1, 0.08 * inch))
    for txt, is_it in TITLE_META["degree_lines"]:
        story.append(Paragraph(txt, st_cover_italic if is_it else st_cover_name))
    story.append(Spacer(1, 0.55 * inch))
    story.append(Paragraph(TITLE_META["dept"], st_cover_norm))
    story.append(Paragraph(TITLE_META["school"], st_cover_norm))
    story.append(Paragraph(TITLE_META["university"], st_cover_norm))
    story.append(Spacer(1, 0.12 * inch))
    story.append(Paragraph(TITLE_META["date"], st_cover_norm))
    story.append(PageBreak())

    # ---- PAGE ii: ABSTRACT ----
    story.append(Paragraph("ABSTRACT", st_front_h))
    for p in ABSTRACT_PARAGRAPHS:
        story.append(Paragraph(p, st_body))
    story.append(PageBreak())

    # ---- PAGE iii: ACKNOWLEDGEMENT ----
    story.append(Paragraph("ACKNOWLEDGEMENT", st_front_h))
    for p in ACKNOWLEDGEMENT_PARAGRAPHS:
        story.append(Paragraph(p, st_body))
    story.append(PageBreak())

    # ---- PAGE iv: LIST OF ABBREVIATIONS ----
    story.append(Paragraph("LIST OF ABBREVIATIONS", st_front_h))
    avail = doc.width
    story.append(_rl_table(["Abbreviation", "Full Form"], ABBREVIATIONS, [avail * 0.26, avail * 0.74]))
    story.append(PageBreak())

    # ---- PAGE v: LIST OF FIGURES & LIST OF TABLES ----
    story.append(Paragraph("LIST OF FIGURES", st_front_h))
    story.append(_rl_table(["Figure No.", "Description"], figs_list, [avail * 0.18, avail * 0.82]))
    story.append(Spacer(1, 0.25 * inch))
    story.append(Paragraph("LIST OF TABLES", st_front_h))
    story.append(_rl_table(["Table No.", "Description"], tables_list, [avail * 0.18, avail * 0.82]))
    story.append(PageBreak())

    # ---- PAGE vi: TABLE OF CONTENTS ----
    story.append(Paragraph("TABLE OF CONTENTS", st_front_h))
    front_toc_rows = [
        ["Abstract", "ii"],
        ["Acknowledgement", "iii"],
        ["List of Abbreviations", "iv"],
        ["List of Figures", "v"],
        ["List of Tables", "v"],
        ["Table of Contents", "vi"],
    ]
    s_ft_l = ParagraphStyle("FTL", fontName="Times-Bold", fontSize=11, leading=15, alignment=TA_LEFT)
    s_ft_r = ParagraphStyle("FTR", fontName="Times-Roman", fontSize=11, leading=15, alignment=2)
    ft_data = [[Paragraph(r[0], s_ft_l), Paragraph(r[1], s_ft_r)] for r in front_toc_rows]
    ft_tbl = Table(ft_data, colWidths=[avail * 0.85, avail * 0.15])
    ft_tbl.setStyle(TableStyle([
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    story.append(ft_tbl)
    toc = TableOfContents()
    toc.dotsMinLevel = 0
    toc.levelStyles = [
        ParagraphStyle(name="TOC0", fontName="Times-Bold", fontSize=11, leading=15, leftIndent=0, spaceBefore=3),
        ParagraphStyle(name="TOC1", fontName="Times-Roman", fontSize=10.5, leading=14, leftIndent=16),
        ParagraphStyle(name="TOC2", fontName="Times-Roman", fontSize=10, leading=13, leftIndent=32),
    ]
    story.append(toc)
    story.append(NextPageTemplate("MainBody"))
    story.append(PageBreak())

    # Invisible marker to capture exact Arabic page offset
    story.append(Paragraph(" ", st_marker))

    # ---- CHAPTERS 1..6 ----
    for idx, ch in enumerate(chapters):
        if idx > 0:
            story.append(PageBreak())
        story.append(Paragraph(ch["title"], st_ch_h))
        for b in ch["blocks"]:
            kind = b[0]
            if kind == "p":
                story.append(Paragraph(b[1], st_body))
            elif kind == "h2":
                story.append(Paragraph(b[1], st_h2))
            elif kind == "h3":
                story.append(Paragraph(b[1], st_h3))
            elif kind == "bullet":
                story.append(Paragraph("•  " + b[1], st_bullet))
            elif kind == "table_caption":
                story.append(Paragraph(b[1], st_tbl_cap))
            elif kind == "table":
                headers, rows = b[1], b[2]
                ncols = len(headers)
                if ncols == 3:
                    widths = [avail * 0.26, avail * 0.44, avail * 0.30]
                elif ncols == 4:
                    widths = [avail * 0.22, avail * 0.22, avail * 0.28, avail * 0.28]
                elif ncols == 5:
                    widths = [avail * 0.10, avail * 0.22, avail * 0.36, avail * 0.22, avail * 0.10]
                else:
                    widths = None
                story.append(_rl_table(headers, rows, widths))
                story.append(Spacer(1, 0.1 * inch))
            elif kind == "fig":
                img_path, caption = b[1], b[2]
                if os.path.exists(img_path):
                    story.append(Spacer(1, 0.08 * inch))
                    story.append(_rl_image(img_path))
                    story.append(Paragraph(caption, st_fig_cap))

    # ---- REFERENCES ----
    story.append(PageBreak())
    story.append(Paragraph("REFERENCES", st_ch_h))
    for ref in REFERENCES:
        story.append(Paragraph(ref, st_ref))

    # ---- APPENDIX ----
    story.append(PageBreak())
    story.append(Paragraph(appendices["title"], st_ch_h))
    for sec in appendices["sections"]:
        story.append(Paragraph(sec["title"], st_h2))
        story.append(Paragraph(sec["intro"], st_body))
        if sec.get("table_caption"):
            story.append(Paragraph(sec["table_caption"], st_tbl_cap))
        if sec.get("headers") and sec.get("rows"):
            ncols = len(sec["headers"])
            widths = [avail * 0.14, avail * 0.36, avail * 0.50] if ncols == 3 else [avail * 0.25, avail * 0.75]
            story.append(_rl_table(sec["headers"], sec["rows"], widths))
            story.append(Spacer(1, 0.1 * inch))

    doc.multiBuild(story)
    print("Generated PDF:", OUT_PDF)


# ==============================================================================
# 2. PYTHON-DOCX BUILDER
# ==============================================================================
def _docx_style_para(p, size=12, bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=6):
    p.alignment = align
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(space_after)
    for r in p.runs:
        r.font.name = "Times New Roman"
        r.font.size = Pt(size)
        r.bold = bold
        r.italic = italic


def _docx_add_table(doc, headers, rows):
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.style = "Table Grid"
    for j, h in enumerate(headers):
        cell = tbl.rows[0].cells[j]
        cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="E2E2E2"/>'))
        p = cell.paragraphs[0]
        p.add_run(str(h))
        _docx_style_para(p, size=10, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=2)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = tbl.rows[i + 1].cells[j]
            p = cell.paragraphs[0]
            p.add_run(str(val))
            _docx_style_para(p, size=9.5, bold=False, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=2)
    doc.add_paragraph()


def _docx_add_toc(doc):
    p = doc.add_paragraph()
    run = p.add_run()
    for xml_str in [
        f'<w:fldChar {nsdecls("w")} w:fldCharType="begin"/>',
        f'<w:instrText {nsdecls("w")} xml:space="preserve"> TOC \\o "1-3" \\h \\z \\u </w:instrText>',
        f'<w:fldChar {nsdecls("w")} w:fldCharType="separate"/>',
        f'<w:fldChar {nsdecls("w")} w:fldCharType="end"/>',
    ]:
        run._r.append(parse_xml(xml_str))


def build_docx():
    chapters = get_chapters()
    appendices = get_appendices()
    figs_list, tables_list = _collect_figures_and_tables(chapters, appendices)

    doc = docx.Document()
    for sec in doc.sections:
        sec.page_width = Inches(8.27)
        sec.page_height = Inches(11.69)
        sec.top_margin = Inches(1.0)
        sec.bottom_margin = Inches(1.0)
        sec.left_margin = Inches(1.0)
        sec.right_margin = Inches(1.0)

    # Cover Page
    p = doc.add_paragraph(TITLE_META["title"])
    _docx_style_para(p, size=18, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
    p = doc.add_paragraph(TITLE_META["subtitle"])
    _docx_style_para(p, size=13, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=14)
    p = doc.add_paragraph("Submitted by")
    _docx_style_para(p, size=12, bold=True, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=6)
    for nm in TITLE_META["submitted_by"]:
        p = doc.add_paragraph(nm)
        _docx_style_para(p, size=13, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
    p = doc.add_paragraph(TITLE_META["course"])
    _docx_style_para(p, size=11, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
    p = doc.add_paragraph(TITLE_META["supervisor"])
    _docx_style_para(p, size=12, bold=True, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)
    for txt, is_it in TITLE_META["degree_lines"]:
        p = doc.add_paragraph(txt)
        _docx_style_para(p, size=12, bold=True, italic=is_it, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
    doc.add_paragraph()
    for line in [TITLE_META["dept"], TITLE_META["school"], TITLE_META["university"], TITLE_META["date"]]:
        p = doc.add_paragraph(line)
        _docx_style_para(p, size=11, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
    doc.add_page_break()

    # Abstract
    p = doc.add_paragraph("ABSTRACT")
    _docx_style_para(p, size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
    for para in ABSTRACT_PARAGRAPHS:
        p = doc.add_paragraph(para)
        _docx_style_para(p, size=12)
    doc.add_page_break()

    # Acknowledgement
    p = doc.add_paragraph("ACKNOWLEDGEMENT")
    _docx_style_para(p, size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
    for para in ACKNOWLEDGEMENT_PARAGRAPHS:
        p = doc.add_paragraph(para)
        _docx_style_para(p, size=12)
    doc.add_page_break()

    # List of Abbreviations
    p = doc.add_paragraph("LIST OF ABBREVIATIONS")
    _docx_style_para(p, size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
    _docx_add_table(doc, ["Abbreviation", "Full Form"], ABBREVIATIONS)
    doc.add_page_break()

    # List of Figures & Tables
    p = doc.add_paragraph("LIST OF FIGURES")
    _docx_style_para(p, size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)
    _docx_add_table(doc, ["Figure No.", "Description"], figs_list)
    p = doc.add_paragraph("LIST OF TABLES")
    _docx_style_para(p, size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)
    _docx_add_table(doc, ["Table No.", "Description"], tables_list)
    doc.add_page_break()

    # Table of Contents
    p = doc.add_paragraph("TABLE OF CONTENTS")
    _docx_style_para(p, size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)
    _docx_add_toc(doc)
    doc.add_page_break()

    # Chapters
    for idx, ch in enumerate(chapters):
        if idx > 0:
            doc.add_page_break()
        h = doc.add_heading(ch["title"], level=1)
        _docx_style_para(h, size=15, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=12)
        for b in ch["blocks"]:
            kind = b[0]
            if kind == "p":
                p = doc.add_paragraph(b[1])
                _docx_style_para(p, size=12)
            elif kind == "h2":
                h2 = doc.add_heading(b[1], level=2)
                _docx_style_para(h2, size=13, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=6)
            elif kind == "h3":
                h3 = doc.add_heading(b[1], level=3)
                _docx_style_para(h3, size=12, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=4)
            elif kind == "bullet":
                p = doc.add_paragraph("•  " + b[1])
                _docx_style_para(p, size=12, space_after=4)
            elif kind == "table_caption":
                p = doc.add_paragraph(b[1])
                _docx_style_para(p, size=11, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=4)
            elif kind == "table":
                _docx_add_table(doc, b[1], b[2])
            elif kind == "fig":
                img_path, caption = b[1], b[2]
                if os.path.exists(img_path):
                    p_img = doc.add_paragraph()
                    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    p_img.add_run().add_picture(img_path, width=Inches(5.8))
                    p_cap = doc.add_paragraph(caption)
                    _docx_style_para(p_cap, size=10.5, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)

    # References
    doc.add_page_break()
    h = doc.add_heading("REFERENCES", level=1)
    _docx_style_para(h, size=15, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=12)
    for ref in REFERENCES:
        p = doc.add_paragraph(ref)
        _docx_style_para(p, size=11, space_after=5)

    # Appendix
    doc.add_page_break()
    h = doc.add_heading(appendices["title"], level=1)
    _docx_style_para(h, size=15, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=12)
    for sec in appendices["sections"]:
        h2 = doc.add_heading(sec["title"], level=2)
        _docx_style_para(h2, size=13, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=6)
        p = doc.add_paragraph(sec["intro"])
        _docx_style_para(p, size=12)
        if sec.get("table_caption"):
            p = doc.add_paragraph(sec["table_caption"])
            _docx_style_para(p, size=11, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=4)
        if sec.get("headers") and sec.get("rows"):
            _docx_add_table(doc, sec["headers"], sec["rows"])

    doc.save(OUT_DOCX)
    print("Generated DOCX:", OUT_DOCX)


if __name__ == "__main__":
    build_pdf()
    build_docx()
