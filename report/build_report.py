"""
report/build_report.py
-----------------------
Renders the project report to DOCX and PDF from the single content model in
report/content.py, so the two files can never disagree.

Both outputs use Times New Roman throughout, 12 pt body text, 1.5 line
spacing and justified paragraphs, matching the department's report format.
Front matter is numbered in lower-case roman numerals and the body in arabic,
with the numbering restarting at Chapter 1.

    python report/build_report.py
"""

import os
import shutil

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.platypus import (
    BaseDocTemplate, Frame, Image as RLImage, KeepTogether, ListFlowable,
    ListItem, NextPageTemplate, PageBreak, PageTemplate, Paragraph, Spacer,
    Table, TableStyle,
)

import content as C

BASE = os.path.dirname(os.path.abspath(__file__))
FIGURES = os.path.join(BASE, "figures")
OUT_DIR = os.path.join(BASE, "output")

FONT_DIR = "/System/Library/Fonts/Supplemental"
BODY_PT = 12
LINE_SPACING = 1.5

DOC_TITLE = "AI-Powered Academic Tutor"


# ─────────────────────────────────────────────
# Shared helpers
# ─────────────────────────────────────────────
def figure_index():
    """
    Assigns sequential figure numbers in document order, so the captions read
    'Figure 1', 'Figure 2', ... regardless of the file names.
    """
    numbers, n = {}, 0
    for block in C.BODY:
        if block[0] == "fig":
            n += 1
            numbers[block[1]] = n
    return numbers


FIG_NUMBERS = figure_index()


def table_index():
    numbers, n = {}, 0
    for block in C.BODY:
        if block[0] == "table":
            n += 1
            numbers[block[1]] = n
    return numbers


TABLE_NUMBERS = table_index()


# ─────────────────────────────────────────────
# DOCX
# ─────────────────────────────────────────────
def _field(paragraph, instruction):
    """Inserts a Word field code (used for PAGE numbers)."""
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar"); begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve")
    instr.text = instruction
    end = OxmlElement("w:fldChar"); end.set(qn("w:fldCharType"), "end")
    run._r.append(begin); run._r.append(instr); run._r.append(end)


def _page_number_format(section, fmt, start=None):
    """Sets roman/arabic page numbering for a section."""
    pr = section._sectPr
    pg = pr.find(qn("w:pgNumType"))
    if pg is None:
        pg = OxmlElement("w:pgNumType")
        pr.append(pg)
    pg.set(qn("w:fmt"), fmt)
    if start is not None:
        pg.set(qn("w:start"), str(start))


def _footer_page_number(section):
    footer = section.footer
    footer.is_linked_to_previous = False
    para = footer.paragraphs[0]
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _field(para, "PAGE")
    for run in para.runs:
        run.font.name = "Times New Roman"
        run.font.size = Pt(11)


def _style_document(doc):
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(BODY_PT)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    fmt = normal.paragraph_format
    fmt.line_spacing = LINE_SPACING
    fmt.space_after = Pt(6)


def _para(doc, text, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=BODY_PT,
          bold=False, italic=False, space_before=0, space_after=6,
          line_spacing=LINE_SPACING):
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.line_spacing = line_spacing
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    run = p.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    return p


def _docx_title_page(doc):
    _para(doc, "", space_after=0)
    _para(doc, "A Project Report On", WD_ALIGN_PARAGRAPH.CENTER, 14,
          space_before=36, space_after=14)
    _para(doc, C.TITLE, WD_ALIGN_PARAGRAPH.CENTER, 18, bold=True,
          space_after=40, line_spacing=1.3)

    _para(doc, "Submitted in the Partial Fulfillment of the",
          WD_ALIGN_PARAGRAPH.CENTER, 12.5, space_after=2, line_spacing=1.2)
    _para(doc, f"Requirements for the Degree of {C.DEGREE}",
          WD_ALIGN_PARAGRAPH.CENTER, 12.5, space_after=2, line_spacing=1.2)
    _para(doc, f"Awarded by {C.UNIVERSITY.title()}",
          WD_ALIGN_PARAGRAPH.CENTER, 12.5, space_after=34, line_spacing=1.2)

    _para(doc, "Submitted By:", WD_ALIGN_PARAGRAPH.CENTER, 13, bold=True,
          space_after=8)
    for author in C.AUTHORS:
        _para(doc, author, WD_ALIGN_PARAGRAPH.CENTER, 12.5,
              space_after=2, line_spacing=1.2)

    _para(doc, "", space_after=0)
    _para(doc, C.SCHOOL, WD_ALIGN_PARAGRAPH.CENTER, 13,
          space_before=44, space_after=2, line_spacing=1.2)
    _para(doc, C.FACULTY, WD_ALIGN_PARAGRAPH.CENTER, 13,
          space_after=2, line_spacing=1.2)
    _para(doc, C.UNIVERSITY, WD_ALIGN_PARAGRAPH.CENTER, 13, bold=True,
          space_after=2, line_spacing=1.2)
    _para(doc, C.SUBMISSION_DATE, WD_ALIGN_PARAGRAPH.CENTER, 13,
          space_after=0, line_spacing=1.2)


def _docx_toc(doc):
    _para(doc, "TABLE OF CONTENTS", WD_ALIGN_PARAGRAPH.CENTER, 14, bold=True,
          space_after=16)
    p = doc.add_paragraph()
    run = p.add_run()
    begin = OxmlElement("w:fldChar"); begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve")
    instr.text = r'TOC \o "1-3" \h \z \u'
    sep = OxmlElement("w:fldChar"); sep.set(qn("w:fldCharType"), "separate")
    placeholder = OxmlElement("w:t")
    placeholder.text = ("Right-click here and choose “Update Field” "
                        "to build the table of contents.")
    end = OxmlElement("w:fldChar"); end.set(qn("w:fldCharType"), "end")
    for el in (begin, instr, sep, placeholder, end):
        run._r.append(el)


def _docx_heading(doc, text, level, size, bold=True,
                  align=WD_ALIGN_PARAGRAPH.LEFT, space_before=14):
    """Real Word heading styles so the TOC field can pick them up."""
    p = doc.add_paragraph(style=f"Heading {level}")
    p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(8)
    pf.line_spacing = 1.25
    run = p.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.bold = bold
    run.font.color.rgb = RGBColor(0, 0, 0)
    return p


def _docx_figure(doc, filename, caption, width):
    path = os.path.join(FIGURES, filename)
    if not os.path.exists(path):
        _para(doc, f"[missing figure: {filename}]", WD_ALIGN_PARAGRAPH.CENTER)
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.add_run().add_picture(path, width=Inches(width))

    number = FIG_NUMBERS.get(filename, 0)
    _para(doc, f"Figure {number}: {caption}", WD_ALIGN_PARAGRAPH.CENTER,
          10.5, italic=True, space_after=14, line_spacing=1.0)


def _docx_table(doc, caption, rows, widths):
    number = TABLE_NUMBERS.get(caption, 0)
    _para(doc, f"Table 4.{number}: {caption}", WD_ALIGN_PARAGRAPH.CENTER,
          10.5, italic=True, space_before=10, space_after=6, line_spacing=1.0)

    table = doc.add_table(rows=len(rows), cols=len(rows[0]))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    for r, row in enumerate(rows):
        for c, cell_text in enumerate(row):
            cell = table.cell(r, c)
            cell.width = Inches(widths[c])
            para = cell.paragraphs[0]
            para.paragraph_format.line_spacing = 1.0
            para.paragraph_format.space_after = Pt(2)
            para.paragraph_format.space_before = Pt(2)
            run = para.add_run(cell_text)
            run.font.name = "Times New Roman"
            run.font.size = Pt(9.5)
            run.bold = (r == 0) or (c == 1 and cell_text == "Total")
            if r == 0:
                shading = OxmlElement("w:shd")
                shading.set(qn("w:fill"), "E8ECF2")
                cell._tc.get_or_add_tcPr().append(shading)
    doc.add_paragraph().paragraph_format.space_after = Pt(8)


def _update_fields_on_open(doc):
    """
    Tells Word to refresh field codes when the document is opened, so the
    table of contents shows real page numbers instead of the placeholder
    text without the reader having to right-click and update it.
    """
    settings = doc.settings.element
    if settings.find(qn("w:updateFields")) is None:
        el = OxmlElement("w:updateFields")
        el.set(qn("w:val"), "true")
        settings.append(el)


def build_docx(path):
    doc = Document()
    _style_document(doc)
    _update_fields_on_open(doc)

    section = doc.sections[0]
    section.top_margin = Inches(1.0)
    section.bottom_margin = Inches(1.0)
    section.left_margin = Inches(1.25)
    section.right_margin = Inches(1.0)

    # Title page — unnumbered
    _docx_title_page(doc)

    # Front matter — roman numerals
    front = doc.add_section(WD_SECTION.NEW_PAGE)
    front.top_margin = Inches(1.0); front.bottom_margin = Inches(1.0)
    front.left_margin = Inches(1.25); front.right_margin = Inches(1.0)
    _page_number_format(front, "lowerRoman", start=1)
    _footer_page_number(front)

    _para(doc, "ABSTRACT", WD_ALIGN_PARAGRAPH.CENTER, 14, bold=True,
          space_after=16)
    _para(doc, C.ABSTRACT)

    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
    _docx_toc(doc)

    # Body — arabic numerals restarting at 1
    body = doc.add_section(WD_SECTION.NEW_PAGE)
    body.top_margin = Inches(1.0); body.bottom_margin = Inches(1.0)
    body.left_margin = Inches(1.25); body.right_margin = Inches(1.0)
    _page_number_format(body, "decimal", start=1)
    _footer_page_number(body)

    for block in C.BODY:
        kind = block[0]

        if kind == "chapter":
            label, title = block[1], block[2]
            if label:
                _docx_heading(doc, label, 1, 15,
                              align=WD_ALIGN_PARAGRAPH.CENTER, space_before=0)
                _docx_heading(doc, title, 1, 15,
                              align=WD_ALIGN_PARAGRAPH.CENTER, space_before=0)
            else:
                _docx_heading(doc, title, 1, 15,
                              align=WD_ALIGN_PARAGRAPH.CENTER, space_before=0)
        elif kind == "h2":
            _docx_heading(doc, block[1], 2, 13)
        elif kind == "h3":
            _docx_heading(doc, block[1], 3, 12.5)
        elif kind == "p":
            _para(doc, block[1])
        elif kind == "bullets":
            for item in block[1]:
                p = doc.add_paragraph(style="List Bullet")
                p.paragraph_format.line_spacing = LINE_SPACING
                r = p.add_run(item)
                r.font.name = "Times New Roman"; r.font.size = Pt(BODY_PT)
        elif kind == "numbers":
            for item in block[1]:
                p = doc.add_paragraph(style="List Number")
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                p.paragraph_format.line_spacing = LINE_SPACING
                r = p.add_run(item)
                r.font.name = "Times New Roman"; r.font.size = Pt(BODY_PT)
        elif kind == "refs":
            for i, item in enumerate(block[1], start=1):
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                pf = p.paragraph_format
                pf.line_spacing = 1.15
                pf.space_after = Pt(9)
                pf.left_indent = Inches(0.45)
                pf.first_line_indent = Inches(-0.45)
                r = p.add_run(f"[{i}]\t{item}")
                r.font.name = "Times New Roman"; r.font.size = Pt(11.5)
        elif kind == "fig":
            _docx_figure(doc, block[1], block[2], block[3])
        elif kind == "table":
            _docx_table(doc, block[1], block[2], block[3])
        elif kind == "pagebreak":
            doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    doc.save(path)
    return path


# ─────────────────────────────────────────────
# PDF
# ─────────────────────────────────────────────
def _register_fonts():
    faces = {
        "TNR": "Times New Roman.ttf",
        "TNR-Bold": "Times New Roman Bold.ttf",
        "TNR-Italic": "Times New Roman Italic.ttf",
        "TNR-BoldItalic": "Times New Roman Bold Italic.ttf",
    }
    for name, filename in faces.items():
        pdfmetrics.registerFont(TTFont(name, os.path.join(FONT_DIR, filename)))
    pdfmetrics.registerFontFamily(
        "TNR", normal="TNR", bold="TNR-Bold",
        italic="TNR-Italic", boldItalic="TNR-BoldItalic")


class ReportDoc(BaseDocTemplate):
    """Handles the three numbering regimes: none, roman, then arabic."""

    def __init__(self, path, **kw):
        super().__init__(path, **kw)
        frame = Frame(self.leftMargin, self.bottomMargin,
                      self.width, self.height, id="body")
        self.addPageTemplates([
            PageTemplate(id="title", frames=[frame]),
            PageTemplate(id="front", frames=[frame],
                         onPage=self._roman),
            PageTemplate(id="body", frames=[frame],
                         onPage=self._arabic),
        ])
        self.roman_start = None
        self.arabic_start = None

    def beforeDocument(self):
        """
        multiBuild renders the document twice and reuses this object. The
        first pass's page offsets are stale on the second pass — the contents
        list grows from one line to a full page — so they are cleared here.
        """
        self.roman_start = None
        self.arabic_start = None

    def afterFlowable(self, flowable):
        """
        Feeds chapter and section headings into the table of contents.

        The page label reported is the one printed in the footer, not the
        absolute sheet number, because the body restarts at 1 after the
        roman-numbered front matter.
        """
        if not isinstance(flowable, Paragraph):
            return
        style = flowable.style.name
        if style not in ("chapter", "h2"):
            return

        text = flowable.getPlainText().strip()
        if not text or text in ("TABLE OF CONTENTS", "ABSTRACT"):
            return

        # Only body headings go in the contents list. The front matter is
        # roman-numbered and TableOfContents requires an integer page, so
        # ABSTRACT is written above the list as a fixed line instead.
        if self.arabic_start is None or self.page < self.arabic_start:
            return

        level = 0 if style == "chapter" else 1
        self.notify("TOCEntry",
                    (level, text, self.page - self.arabic_start + 1))

    @staticmethod
    def _to_roman(n):
        numerals = [(10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")]
        out = ""
        for value, sym in numerals:
            while n >= value:
                out += sym
                n -= value
        return out

    def _draw(self, canvas, text):
        canvas.saveState()
        canvas.setFont("TNR", 11)
        canvas.drawCentredString(A4[0] / 2, 0.62 * inch, text)
        canvas.restoreState()

    def _roman(self, canvas, doc):
        if self.roman_start is None:
            self.roman_start = doc.page
        self._draw(canvas, self._to_roman(doc.page - self.roman_start + 1))

    def _arabic(self, canvas, doc):
        if self.arabic_start is None:
            self.arabic_start = doc.page
        self._draw(canvas, str(doc.page - self.arabic_start + 1))


def _pdf_styles():
    return {
        "title_small": ParagraphStyle(
            "title_small", fontName="TNR", fontSize=14, leading=20,
            alignment=TA_CENTER),
        "title_big": ParagraphStyle(
            "title_big", fontName="TNR-Bold", fontSize=18, leading=25,
            alignment=TA_CENTER),
        "title_line": ParagraphStyle(
            "title_line", fontName="TNR", fontSize=12.5, leading=17,
            alignment=TA_CENTER),
        "chapter": ParagraphStyle(
            "chapter", fontName="TNR-Bold", fontSize=15, leading=21,
            alignment=TA_CENTER, spaceAfter=6),
        "h2": ParagraphStyle(
            "h2", fontName="TNR-Bold", fontSize=13, leading=18,
            spaceBefore=13, spaceAfter=7),
        "h3": ParagraphStyle(
            "h3", fontName="TNR-Bold", fontSize=12.5, leading=17,
            spaceBefore=10, spaceAfter=6),
        "body": ParagraphStyle(
            "body", fontName="TNR", fontSize=BODY_PT, leading=BODY_PT * 1.5,
            alignment=TA_JUSTIFY, spaceAfter=7),
        "caption": ParagraphStyle(
            "caption", fontName="TNR-Italic", fontSize=10.5, leading=13,
            alignment=TA_CENTER, spaceBefore=5, spaceAfter=13),
        "toc_entry": ParagraphStyle(
            "toc_entry", fontName="TNR", fontSize=12, leading=20),
        "toc_sub": ParagraphStyle(
            "toc_sub", fontName="TNR", fontSize=11.5, leading=19,
            leftIndent=22),
        "ref": ParagraphStyle(
            "ref", fontName="TNR", fontSize=11.5, leading=16,
            alignment=TA_JUSTIFY, spaceAfter=8,
            leftIndent=32, firstLineIndent=-32),
    }


def _pdf_title_page(story, S):
    story.append(Spacer(1, 0.55 * inch))
    story.append(Paragraph("A Project Report On", S["title_small"]))
    story.append(Spacer(1, 0.16 * inch))
    story.append(Paragraph(C.TITLE, S["title_big"]))
    story.append(Spacer(1, 0.52 * inch))

    for line in ("Submitted in the Partial Fulfillment of the",
                 f"Requirements for the Degree of {C.DEGREE}",
                 f"Awarded by {C.UNIVERSITY.title()}"):
        story.append(Paragraph(line, S["title_line"]))

    story.append(Spacer(1, 0.45 * inch))
    story.append(Paragraph("<b>Submitted By:</b>", S["title_line"]))
    story.append(Spacer(1, 0.1 * inch))
    for author in C.AUTHORS:
        story.append(Paragraph(author, S["title_line"]))

    story.append(Spacer(1, 0.62 * inch))
    for line in (C.SCHOOL, C.FACULTY, f"<b>{C.UNIVERSITY}</b>",
                 C.SUBMISSION_DATE):
        story.append(Paragraph(line, S["title_line"]))


def _pdf_toc(S):
    """
    A real table of contents with dotted leaders. Page numbers are resolved
    by building the document twice (multiBuild) — the first pass records
    where each heading landed, the second renders the finished list.
    """
    toc = TableOfContents()
    toc.dotsMinLevel = 0
    toc.levelStyles = [
        ParagraphStyle("toc0", fontName="TNR", fontSize=12, leading=21,
                       firstLineIndent=-18, leftIndent=18),
        ParagraphStyle("toc1", fontName="TNR", fontSize=11.5, leading=19,
                       firstLineIndent=-18, leftIndent=40),
    ]
    return toc


def _pdf_figure(story, filename, caption, width, S):
    path = os.path.join(FIGURES, filename)
    if not os.path.exists(path):
        return
    from PIL import Image as PILImage
    with PILImage.open(path) as im:
        w, h = im.size
    display_w = width * inch
    display_h = display_w * h / w

    max_h = 7.4 * inch
    if display_h > max_h:
        display_h = max_h
        display_w = display_h * w / h

    number = FIG_NUMBERS.get(filename, 0)
    story.append(KeepTogether([
        Spacer(1, 0.09 * inch),
        RLImage(path, width=display_w, height=display_h),
        Paragraph(f"Figure {number}: {caption}", S["caption"]),
    ]))


def _pdf_table(story, caption, rows, widths, S):
    number = TABLE_NUMBERS.get(caption, 0)
    cell = ParagraphStyle("cell", fontName="TNR", fontSize=9.5, leading=12.5)
    head = ParagraphStyle("head", fontName="TNR-Bold", fontSize=9.5,
                          leading=12.5)

    data = [[Paragraph(text, head if r == 0 else cell) for text in row]
            for r, row in enumerate(rows)]

    table = Table(data, colWidths=[w * inch for w in widths], repeatRows=1)
    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#8c93a0")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8ecf2")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
    ]))

    story.append(Spacer(1, 0.08 * inch))
    story.append(Paragraph(f"Table 4.{number}: {caption}", S["caption"]))
    story.append(table)
    story.append(Spacer(1, 0.18 * inch))


def build_pdf(path):
    _register_fonts()
    S = _pdf_styles()

    doc = ReportDoc(
        path, pagesize=A4,
        leftMargin=1.25 * inch, rightMargin=1.0 * inch,
        topMargin=1.0 * inch, bottomMargin=1.0 * inch,
        title=DOC_TITLE, author=", ".join(C.AUTHORS),
    )

    story = []
    _pdf_title_page(story, S)

    story.append(NextPageTemplate("front"))
    story.append(PageBreak())
    story.append(Paragraph("ABSTRACT", S["chapter"]))
    story.append(Spacer(1, 0.16 * inch))
    story.append(Paragraph(C.ABSTRACT, S["body"]))

    story.append(PageBreak())
    story.append(Paragraph("TABLE OF CONTENTS", S["chapter"]))
    story.append(Spacer(1, 0.16 * inch))
    story.append(Paragraph(
        'ABSTRACT<span color="white">.</span>'
        f'{"." * 96}<span color="white">.</span>i',
        ParagraphStyle("toc_abs", fontName="TNR", fontSize=12, leading=21,
                       firstLineIndent=-18, leftIndent=18)))
    story.append(_pdf_toc(S))

    story.append(NextPageTemplate("body"))
    story.append(PageBreak())

    for block in C.BODY:
        kind = block[0]
        if kind == "chapter":
            if block[1]:
                story.append(Paragraph(block[1], S["chapter"]))
            story.append(Paragraph(block[2], S["chapter"]))
            story.append(Spacer(1, 0.14 * inch))
        elif kind == "h2":
            story.append(Paragraph(block[1], S["h2"]))
        elif kind == "h3":
            story.append(Paragraph(block[1], S["h3"]))
        elif kind == "p":
            story.append(Paragraph(block[1], S["body"]))
        elif kind == "bullets":
            story.append(ListFlowable(
                [ListItem(Paragraph(i, S["body"])) for i in block[1]],
                bulletType="bullet", leftIndent=24,
                bulletFontName="TNR", bulletFontSize=BODY_PT))
        elif kind == "numbers":
            story.append(ListFlowable(
                [ListItem(Paragraph(i, S["body"])) for i in block[1]],
                bulletType="1", leftIndent=26,
                bulletFontName="TNR", bulletFontSize=BODY_PT))
        elif kind == "refs":
            for i, item in enumerate(block[1], start=1):
                story.append(Paragraph(f"[{i}]&nbsp;&nbsp;&nbsp;{item}", S["ref"]))
        elif kind == "fig":
            _pdf_figure(story, block[1], block[2], block[3], S)
        elif kind == "table":
            _pdf_table(story, block[1], block[2], block[3], S)
        elif kind == "pagebreak":
            story.append(PageBreak())

    doc.multiBuild(story)
    return path


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    name = "AI-Powered-Academic-Tutor-Project-Report"

    docx_path = build_docx(os.path.join(OUT_DIR, f"{name}.docx"))
    print("DOCX:", docx_path)

    pdf_path = build_pdf(os.path.join(OUT_DIR, f"{name}.pdf"))
    print("PDF :", pdf_path)

    desktop = os.path.expanduser("~/Desktop")
    if os.path.isdir(desktop):
        for src in (docx_path, pdf_path):
            dst = os.path.join(desktop, os.path.basename(src))
            shutil.copy2(src, dst)
            print("copied ->", dst)
