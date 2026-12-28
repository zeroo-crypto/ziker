"""
ZIKer — PDF to Word (U5)
"""

import functools
import io
import re
import time
import winreg
from pathlib import Path
from typing import List

import docx
import pymupdf
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_ROW_HEIGHT_RULE, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

from backend.app.core.exceptions import ToolExecutionError
from backend.app.core.temp_manager import TempFileManager
from backend.app.engine.base import ToolResult
from backend.app.engine.pdf.layout import BULLETS, PageLayout, Paragraph, Picture, Row, Span, Table, count_letters, read_page
from backend.app.engine.pdf.lock import pdf_lock
from backend.app.engine.pdf.verifier import PDFVerifier

ALIGN = {
    "left": WD_ALIGN_PARAGRAPH.LEFT, "center": WD_ALIGN_PARAGRAPH.CENTER,
    "right": WD_ALIGN_PARAGRAPH.RIGHT, "justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
}
FONTS = [  # fonts of PDF programs, and what Windows has instead
    (r"helvet|nimbussan|liberationsans|arial", "Arial"), (r"times|nimbusrom|liberationserif|tinos", "Times New Roman"),
    (r"courier|nimbusmono|liberationmono", "Courier New"), (r"^symbol|zapf", "Segoe UI Symbol"),
]
ENDINGS = re.compile(r"[-,]?(?:PS)?(?:MT)?[-,]?(?:Regular|Roman|Bold|Italic|Oblique|Semi|Demi|Medium|Light|Book|Black|Heavy|MT|PS)+$", re.I)
UNREADABLE = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff\ud800-\udfff]")  # not allowed in XML
NARROWEST_MARGIN = 22
CELL_MARGIN = 5.4  # between the border of a cell and its text, the default of Word


def read_document(file_path: Path) -> List[PageLayout]:
    """The lock is released between pages, so other work does not wait for a long document."""
    with pdf_lock:
        PDFVerifier.require_readable(file_path)
        doc = pymupdf.open(str(file_path))
    pages = []
    try:
        for number in range(len(doc)):
            with pdf_lock:
                pages.append(read_page(doc[number]))
    finally:
        with pdf_lock:
            doc.close()
    if not any(page.letters for page in pages):
        raise ToolExecutionError(f"'{file_path.name}' has no text.", "NO_TEXT", file=file_path.name)
    return pages


def clean(text: str) -> str:
    return UNREADABLE.sub("", text)


@functools.cache
def installed_fonts() -> dict:
    """The fonts of this computer: name without spaces -> name for Word."""
    names = {}
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts") as key:
            for number in range(winreg.QueryInfoKey(key)[1]):
                for name in winreg.EnumValue(key, number)[0].split("(")[0].split("&"):
                    names.setdefault(name.replace(" ", "").lower(), name.strip())
    except OSError:  # without the list only the well-known names are used
        pass
    return names


@functools.lru_cache(512)
def font_name(name: str, serif: bool = False) -> str:
    name = name.split("+", 1)[-1]
    for pattern, known in FONTS:
        if re.search(pattern, name.replace(" ", ""), re.I):
            return known
    name = ENDINGS.sub("", name).strip("-, ") or name
    # Word replaces an unknown font by one that often does not resemble it.
    return installed_fonts().get(re.sub(r"[\s-]", "", name).lower()) or ("Times New Roman" if serif else "Arial")


class WordWriter:
    def __init__(self, pages: List[PageLayout]):
        self.doc = docx.Document()
        self.body = self.doc.element.body
        self.floating: list = []
        for paragraph in list(self.doc.paragraphs):
            paragraph._p.getparent().remove(paragraph._p)
        weights = {}
        for page in pages:
            for element in page.elements:
                if isinstance(element, Paragraph):
                    for row in element.rows:
                        weights[round(row.size)] = weights.get(round(row.size), 0) + len(row.text)
        self.usual = max(weights, key=weights.get) if weights else 11  # size of the running text
        big = sorted({round(e.size) for p in pages for e in p.elements if isinstance(e, Paragraph) and self._is_heading(e)}, reverse=True)
        self.levels = {size: min(level, 3) for level, size in enumerate(big, 1)}

    def _is_heading(self, paragraph: Paragraph) -> bool:
        return paragraph.kind == "text" and len(paragraph.rows) <= 2 and len(paragraph.text) < 140 and (
            paragraph.size >= self.usual * 1.18 and (paragraph.bold or paragraph.size >= self.usual * 1.35)
        )

    def add_page(self, page: PageLayout, first: bool) -> None:
        everything = list(page.elements)
        self.floating = [(page.paper, True)] if page.paper else []  # pictures for the next paragraph
        elements = [e for e in everything if not (isinstance(e, Picture) and e.beside)] or everything
        lowest = max((e.y1 for e in everything), default=0)
        left = min((e.x0 for e in elements), default=56)
        right = page.width - max((e.x1 for e in elements), default=page.width - 56)
        top = min((e.y0 for e in elements), default=56)
        section = self.doc.sections[0] if first else self.doc.add_section(WD_SECTION.NEW_PAGE)
        section.page_width, section.page_height = Pt(page.width), Pt(page.height)
        section.left_margin = Pt(max(0, min(left, page.width / 3)))
        section.right_margin = Pt(max(NARROWEST_MARGIN, min(right, page.width / 3)) - 6)  # letters in Word can be a little wider
        section.top_margin = Pt(max(0, min(top, page.height / 2)))
        # A little room is left, so that a line that gets longer in Word does not start a new page.
        section.bottom_margin = Pt(max(3, min(NARROWEST_MARGIN, page.height - lowest - 16)))
        section.header_distance = section.footer_distance = Pt(10)
        self._columns(section, None)
        self.left, self.bottom = left, top
        for number, band in enumerate(page.bands):
            if number:
                # Word drops the space above the first line of such a part, so it goes below the line before.
                top = min((e.y0 for column in band.columns for e in column), default=self.bottom)
                last = self.doc.paragraphs[-1] if self.body[-2].tag == qn("w:p") else self._empty()
                last.paragraph_format.space_after = Pt(max(0, top - self.bottom))
                self.bottom = max(top, self.bottom)
                section = self.doc.add_section(WD_SECTION.CONTINUOUS)
            self._columns(section, band.edges if len(band.columns) > 1 else None)
            start = self.bottom
            for place, column in enumerate(band.columns):
                if place:
                    self._empty().add_run().add_break(WD_BREAK.COLUMN)
                    self.bottom = start
                self.left = band.edges[place][0] if len(band.columns) > 1 else left
                self.right = band.edges[place][1]
                for element in column:
                    self._add(element)
            self.bottom = max((e.y1 for column in band.columns for e in column), default=self.bottom)
        if not elements or self.floating or isinstance(elements[-1], Table):
            self._empty()  # Word needs a paragraph after a table

    def _columns(self, section, edges) -> None:
        cols = section._sectPr.find(qn("w:cols"))
        if cols is None:
            cols = OxmlElement("w:cols")
            section._sectPr.append(cols)
        for child in list(cols):
            cols.remove(child)
        cols.attrib.clear()
        if not edges:
            cols.set(qn("w:space"), "720")
            return
        cols.set(qn("w:num"), str(len(edges)))
        cols.set(qn("w:equalWidth"), "0")
        for i, (x0, x1) in enumerate(edges):
            col = OxmlElement("w:col")
            col.set(qn("w:w"), str(round((x1 - x0) * 20)))
            if i + 1 < len(edges):
                col.set(qn("w:space"), str(max(0, round((edges[i + 1][0] - x1) * 20))))
            cols.append(col)

    def _empty(self):
        """A paragraph that takes almost no room."""
        paragraph = self.doc.add_paragraph()
        form = paragraph.paragraph_format
        form.space_before = form.space_after = Pt(0)
        form.line_spacing_rule, form.line_spacing = WD_LINE_SPACING.EXACTLY, Pt(1)
        self._float_pictures(paragraph)
        return paragraph

    def _float_pictures(self, paragraph) -> None:
        """Pictures next to or behind the text. They stand at a place on the page and move no letters."""
        waiting, self.floating = self.floating, []
        for number, (picture, behind) in enumerate(waiting):
            run = paragraph.add_run()
            run.add_picture(io.BytesIO(picture.data), width=Pt(picture.x1 - picture.x0), height=Pt(picture.y1 - picture.y0))
            inline = run._r.find(qn("w:drawing"))[0]
            anchor = OxmlElement("wp:anchor")
            for key, value in {
                "distT": 0, "distB": 0, "distL": 0, "distR": 0, "simplePos": 0, "relativeHeight": 1 + number, "behindDoc": int(behind),
                "locked": 0, "layoutInCell": 1, "allowOverlap": 1,
            }.items():
                anchor.set(key, str(value))
            simple = OxmlElement("wp:simplePos")
            simple.set("x", "0")
            simple.set("y", "0")
            anchor.append(simple)
            for name, value in (("wp:positionH", picture.x0), ("wp:positionV", picture.y0)):
                position, offset = OxmlElement(name), OxmlElement("wp:posOffset")
                position.set("relativeFrom", "page")
                offset.text = str(int(Pt(value)))
                position.append(offset)
                anchor.append(position)
            anchor.append(inline.find(qn("wp:extent")))
            anchor.append(OxmlElement("wp:wrapNone"))
            for child in list(inline):
                anchor.append(child)
            inline.getparent().replace(inline, anchor)

    def _add(self, element) -> None:
        if isinstance(element, Picture) and element.beside:
            self.floating.append((element, False))
            return
        if isinstance(element, Table):
            self._add_table(element)
        elif isinstance(element, Picture):
            paragraph = self.doc.add_paragraph()
            form = paragraph.paragraph_format
            form.space_before, form.space_after = Pt(max(0, element.y0 - self.bottom)), Pt(0)
            form.left_indent = Pt(max(0, element.x0 - self.left))
            paragraph.add_run().add_picture(io.BytesIO(element.data), width=Pt(element.x1 - element.x0))
        else:
            self._add_paragraph(element)
        self.bottom = max(self.bottom, element.y1)

    def _add_paragraph(self, source: Paragraph) -> None:
        heading = self._is_heading(source)
        style = f"Heading {self.levels[round(source.size)]}" if heading else "List Bullet" if source.kind == "bullet" else None
        paragraph = self.doc.add_paragraph(style=style)
        self._float_pictures(paragraph)
        form = paragraph.paragraph_format
        pitch = source.pitch
        above = source.rows[0].base - pitch * .8  # where Word begins a line of this height
        form.space_before = Pt(max(0, min(above - self.bottom, 400)))
        form.space_after = Pt(0)
        form.line_spacing_rule, form.line_spacing = WD_LINE_SPACING.EXACTLY, Pt(round(pitch, 1))
        form.alignment = ALIGN[source.align]
        first, others = source.rows[0], source.rows[1:]
        indent = 0.0
        if source.align in ("left", "justify"):
            indent = max(0, min((row.x0 for row in others), default=first.x0) - self.left)
            form.left_indent = Pt(indent)
            if source.kind != "bullet":
                form.first_line_indent = Pt(first.x0 - self.left - indent)
        if source.kind == "bullet":
            form.left_indent, form.first_line_indent = Pt(max(14, first.x0 - self.left + 14)), Pt(-14)
        for piece in first.pieces[1:]:
            form.tab_stops.add_tab_stop(Pt(max(1, piece.x0 - self.left)))
        self._write_rows(paragraph, source.rows, skip_bullet=source.kind == "bullet")
        self.bottom = source.rows[-1].base + pitch * .2

    def _write_rows(self, paragraph, rows: List[Row], skip_bullet=False, breaks=False) -> None:
        spans: List[Span] = []
        for number, row in enumerate(rows):
            if number:
                if breaks:
                    spans.append(Span("\n", **self._look(spans[-1])))
                elif spans[-1].text.endswith("\u00ad"):  # a hyphen that only stands at the end of a line
                    spans[-1].text = spans[-1].text[:-1]
                else:
                    spans.append(Span(" ", **self._look(spans[-1])))
            for place, piece in enumerate(row.pieces):
                if place:
                    spans.append(Span("\t", **self._look(spans[-1])))
                spans += [Span(span.text, **self._look(span)) for span in piece.spans if span.text]
        if skip_bullet:
            while spans and (not spans[0].text.strip() or spans[0].text.lstrip()[0] in BULLETS):
                spans[0].text = spans[0].text.lstrip()[1:].lstrip()
                if spans[0].text:
                    break
                spans.pop(0)
        joined: List[Span] = []
        for span in spans:
            if joined and joined[-1].look == span.look:
                joined[-1].text += span.text
            else:
                joined.append(span)
        for span in joined:
            run = paragraph.add_run(clean(span.text))
            name = font_name(span.font, span.serif)
            run.font.name, run.font.size = name, Pt(round(span.size * 2) / 2)
            fonts = run._r.get_or_add_rPr().get_or_add_rFonts()
            for kind in ("w:eastAsia", "w:cs"):
                fonts.set(qn(kind), name)
            run.bold, run.italic = span.bold, span.italic
            run.font.color.rgb = RGBColor(span.color >> 16 & 255, span.color >> 8 & 255, span.color & 255)
            if span.raised:
                run.font.superscript = True

    @staticmethod
    def _look(span: Span) -> dict:
        return dict(font=span.font, size=span.size, bold=span.bold, italic=span.italic, color=span.color, raised=span.raised, serif=span.serif)

    def _add_table(self, source: Table) -> None:
        gap = self._empty()  # also keeps two tables apart
        gap.paragraph_format.space_before = Pt(max(0, source.y0 - self.bottom - 1))
        height, width = len(source.cells), len(source.edges) - 1
        table = self.doc.add_table(rows=height, cols=width)
        table.style = "Table Grid" if source.ruled else "Normal Table"
        table.autofit = False
        table.alignment = WD_TABLE_ALIGNMENT.LEFT
        shift = OxmlElement("w:tblInd")
        shift.set(qn("w:w"), str(round((source.x0 - self.left + (CELL_MARGIN if source.ruled else 0)) * 20)))
        shift.set(qn("w:type"), "dxa")
        table._tbl.tblPr.append(shift)
        if not source.ruled:  # the columns begin exactly where their letters begin
            margins = OxmlElement("w:tblCellMar")
            for side in ("left", "right"):
                margin = OxmlElement(f"w:{side}")
                margin.set(qn("w:w"), "0")
                margin.set(qn("w:type"), "dxa")
                margins.append(margin)
            table._tbl.tblPr.append(margins)
        widths = [Pt(b - a) for a, b in zip(source.edges, source.edges[1:])]
        for column, size in zip(table.columns, widths):
            column.width = size
        for row, above, below in zip(table.rows, source.ys, source.ys[1:]):
            row.height, row.height_rule = Pt(max(4, below - above)), WD_ROW_HEIGHT_RULE.AT_LEAST
        grid = [[table.cell(top, left) for left in range(width)] for top in range(height)]
        for top, row in enumerate(source.cells):
            for left, cell in enumerate(row):
                grid[top][left].width = widths[left]
                if not cell:
                    continue
                target = grid[top][left]
                if cell.down > 1 or cell.across > 1:
                    target = target.merge(grid[top + cell.down - 1][left + cell.across - 1])
                    for extra in target.paragraphs[1:]:
                        extra._p.getparent().remove(extra._p)
                paragraph = target.paragraphs[0]
                form = paragraph.paragraph_format
                form.space_before = form.space_after = Pt(0)
                if source.ruled:
                    target.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                if cell.rows:
                    x0, x1 = source.edges[left], source.edges[left + cell.across]
                    room_left, room_right = min(r.x0 for r in cell.rows) - x0, x1 - max(r.x1 for r in cell.rows)
                    if source.ruled and room_left > 12 and abs(room_left - room_right) < 5:
                        form.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    elif (source.ruled and room_right < 10 and room_left > room_right + 10) or self._to_the_right(source, left, cell):
                        form.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                    self._write_rows(paragraph, cell.rows, breaks=True)
                if cell.fill is not None:
                    shade = OxmlElement("w:shd")
                    for key, value in (("val", "clear"), ("color", "auto"), ("fill", f"{cell.fill:06X}")):
                        shade.set(qn(f"w:{key}"), value)
                    target._tc.get_or_add_tcPr().append(shade)

    @staticmethod
    def _to_the_right(source: Table, left: int, cell) -> bool:
        """Numbers are often lined up at the right side of their column."""
        rows = [c.rows[0] for line in source.cells for c in [line[left]] if c and c.rows and c.across == 1]
        if len(rows) < 3 or cell.across > 1:
            return False
        ends, starts = [r.x1 for r in rows], [r.x0 for r in rows]
        return max(ends) - min(ends) < 2 and max(starts) - min(starts) > 5

    @property
    def letters(self) -> int:
        return count_letters("".join(node.text or "" for node in self.body.iter(qn("w:t"))))


class WordExporter:
    def __init__(self):
        self.temp_manager = TempFileManager()

    def convert(self, file_path: Path, output_path: Path) -> ToolResult:
        t0 = time.time()
        pages = read_document(file_path)
        writer = WordWriter(pages)
        for number, page in enumerate(pages):
            writer.add_page(page, first=not number)
        with self.temp_manager.atomic_write(output_path) as swap_out:
            writer.doc.save(str(swap_out))
            docx.Document(str(swap_out))  # it opens again
        charts = sum(count_letters(p.text) for page in pages for e in page.elements if isinstance(e, Picture) for p in e.words)
        total = sum(page.letters for page in pages) - charts
        return ToolResult(
            success=True, tool_name="pdf_to_word", output_path=str(output_path), verification_passed=True,
            metrics={
                "duration_ms": (time.time() - t0) * 1000, "pages": len(pages), "scanned_pages": sum(page.scanned for page in pages),
                "text_kept": round(min(1.0, writer.letters / max(1, total)), 4),
            },
        )


word_exporter = WordExporter()
