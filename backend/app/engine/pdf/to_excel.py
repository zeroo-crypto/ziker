"""
ZIKer — PDF to Excel (U5)

Numbers become numbers, so Excel can add them. What only looks like a number, such as an identity number or a
phone number, stays text: Excel would drop its zeros and round it after 15 digits.
"""

import re
import time
from datetime import date
from pathlib import Path
from typing import Any, List, NamedTuple, Optional, Tuple

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from backend.app.core.exceptions import ToolExecutionError
from backend.app.core.temp_manager import TempFileManager
from backend.app.engine.base import ToolResult
from backend.app.engine.pdf.layout import Cell, PageLayout, Paragraph, Table, count_letters
from backend.app.engine.pdf.to_word import clean, read_document

NUMBER = re.compile(r"^(?P<open>\()?(?P<sign>[-−–+])?\s*(?P<unit>Rp\.?|IDR|USD|US\$|\$|€|£)?\s*(?P<sign2>[-−–])?(?P<digits>\d[\d.,]*?)(?P<dash>,-)?\s*(?P<percent>%)?(?P<close>\))?$")
DATE = re.compile(r"^(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})$")
UNITS = {"rp": '"Rp" ', "rp.": '"Rp" ', "idr": '"IDR" ', "usd": '"USD" ', "us$": '"US$" ', "$": '"$"', "€": '"€" ', "£": '"£"'}
THIN = Side(style="thin", color="B7BCC6")


class Reading(NamedTuple):
    """How the numbers and dates of a document are written."""
    comma: bool  # 1.234,56 and not 1,234.56
    day_first: bool


def guess_reading(texts: List[str], chosen: str = "auto") -> Reading:
    comma = point = 0
    month_first = False
    for text in texts:
        found = NUMBER.match(text.strip())
        if found:
            digits = found["digits"]
            comma += bool(re.search(r"\.\d{3},\d|^\d+,\d{1,2}$|\.\d{3}\.\d{3}|,\d{4,}$", digits)) or bool(found["dash"])
            point += bool(re.search(r",\d{3}\.\d|^\d+\.\d{1,2}$|,\d{3},\d{3}|\.\d{4,}$", digits))
        found = DATE.match(text.strip())
        if found and int(found[1]) <= 12 < int(found[2]):
            month_first = True
    return Reading({"comma": True, "point": False}.get(chosen, comma >= point), not month_first)


def value_of(text: str, reading: Reading) -> Tuple[Any, Optional[str]]:
    """(value, number format) for a cell. Text comes back as it is."""
    text = text.strip()
    found = DATE.match(text)
    if found:
        a, b, year = map(int, found.groups())
        day, month = (a, b) if reading.day_first else (b, a)
        try:
            return date(year, month, day), "dd/mm/yyyy" if reading.day_first else "mm/dd/yyyy"
        except ValueError:
            return text, None
    found = NUMBER.match(text)
    if not found or bool(found["open"]) != bool(found["close"]):
        return text, None
    decimal, group = (",", ".") if reading.comma else (".", ",")
    digits = found["digits"]
    if not re.fullmatch(rf"\d+(?:{re.escape(decimal)}\d+)?|\d{{1,3}}(?:{re.escape(group)}\d{{3}})+(?:{re.escape(decimal)}\d+)?", digits):
        return text, None  # 1.2.3 is a chapter, not a number
    whole, _, rest = digits.replace(group, "").partition(decimal)
    if (whole.startswith("0") and len(whole) > 1) or len(whole + rest) > 15 or (found["sign"] == "+"):
        return text, None
    if len(whole) > 9 and group not in digits and not found["unit"]:
        return text, None  # an account or phone number
    value: Any = float(f"{whole}.{rest}") if rest else int(whole)
    if found["open"] or found["sign"] in ("-", "−", "–") or found["sign2"]:
        value = -value
    places = "." + "0" * len(rest) if rest else ""
    if found["percent"]:
        return round(value / 100, len(rest) + 4), f"0{places}%"
    unit = UNITS.get((found["unit"] or "").lower(), "")
    return value, f"{unit}#,##0{places}" if group in digits or unit else f"0{places}" if rest else "0"


class Sheet:
    """One table, possibly gathered from several pages."""

    def __init__(self, title: str, table: Table, page: int):
        self.title, self.edges, self.ruled = title, table.edges, table.ruled
        self.rows: List[List[Optional[Cell]]] = list(table.cells)
        self.last_page = page

    def takes(self, table: Table, page: int) -> bool:
        """The same table on the next page: the same columns at the same places."""
        same = len(table.edges) == len(self.edges) and all(abs(a - b) < 14 for a, b in zip(table.edges, self.edges))
        if not same or page != self.last_page + 1:
            return False
        rows = list(table.cells)
        if [c and c.text for c in rows[0]] == [c and c.text for c in self.rows[0]]:
            rows = rows[1:]  # the title row is repeated on every page
        self.rows += rows
        self.last_page = page
        return True


class ExcelExporter:
    def __init__(self):
        self.temp_manager = TempFileManager()

    def convert(self, file_path: Path, output_path: Path, everything: bool = False, numbers: str = "auto") -> ToolResult:
        """everything: also the text outside the tables, one sheet per page. numbers: 'auto', 'comma', or 'point'."""
        t0 = time.time()
        pages = read_document(file_path)
        tables = [(page, element) for page in pages for element in page.elements if isinstance(element, Table)]
        if not tables and not everything:
            raise ToolExecutionError(f"'{file_path.name}' has no table.", "NO_TABLES", file=file_path.name)
        reading = guess_reading([cell.text for _, table in tables for row in table.cells for cell in row if cell], numbers)
        book = openpyxl.Workbook()
        book.remove(book.active)
        count = self._pages(book, pages, reading) if everything else self._tables(book, tables, pages, reading)
        with self.temp_manager.atomic_write(output_path) as swap_out:
            book.save(str(swap_out))
            openpyxl.load_workbook(str(swap_out)).close()  # it opens again
        return ToolResult(
            success=True, tool_name="pdf_to_excel", output_path=str(output_path), verification_passed=True,
            metrics={
                "duration_ms": (time.time() - t0) * 1000, "pages": len(pages), "tables": count,
                "scanned_pages": sum(page.scanned for page in pages),
            },
        )

    def _tables(self, book, tables, pages: List[PageLayout], reading: Reading) -> int:
        sheets: List[Sheet] = []
        first = {page.number: next((e for e in page.elements if isinstance(e, Table)), None) for page in pages}
        for page, table in tables:
            if sheets and first[page.number] is table and sheets[-1].takes(table, page.number):
                continue
            sheets.append(Sheet(f"Tabel {len(sheets) + 1}", table, page.number))
        for sheet in sheets:
            target = book.create_sheet(sheet.title)
            self._write(target, sheet.rows, sheet.edges, 1, reading, sheet.ruled)
            if self._has_title_row(sheet.rows):
                target.freeze_panes = "A2"
        return len(sheets)

    def _pages(self, book, pages: List[PageLayout], reading: Reading) -> int:
        count = 0
        for page in pages:
            target, at = book.create_sheet(f"Halaman {page.number}"), 1
            for element in page.elements:
                if isinstance(element, Table):
                    count += 1
                    self._write(target, element.cells, element.edges, at, reading, element.ruled)
                    at += len(element.cells) + 1
                elif isinstance(element, Paragraph):
                    cell = target.cell(at, 1)
                    self._put(cell, element.text.replace("\t", "  "), None)
                    cell.font = Font(bold=element.bold, size=max(9, min(20, round(element.size))))
                    at += 1
        return count

    @staticmethod
    def _has_title_row(rows) -> bool:
        head = [cell for cell in rows[0] if cell and cell.rows]
        if len(rows) < 2 or not head or any(re.search(r"\d", cell.text) for cell in head):
            return False
        return all(row.bold for cell in head for row in cell.rows) or any(cell.fill is not None for cell in head)

    @staticmethod
    def _put(target, value, form: Optional[str]) -> None:
        if isinstance(value, str):
            value = clean(value)
            target.value = value
            if value.startswith("="):
                target.data_type = "s"  # text of a document must never run as a formula
        else:
            target.value = value
            target.number_format = form
        if isinstance(value, str) and re.fullmatch(r"[\d\s.+-]{6,}", value):
            target.number_format = "@"

    def _write(self, target, rows, edges, at: int, reading: Reading, ruled: bool) -> None:
        border = Border(THIN, THIN, THIN, THIN)
        for top, row in enumerate(rows):
            for left, cell in enumerate(row):
                place = target.cell(at + top, left + 1)
                if ruled:
                    place.border = border
                if not cell:
                    continue
                value, form = value_of(cell.text, reading)
                self._put(place, value, form)
                place.font = Font(bold=bool(cell.rows) and all(line.bold for line in cell.rows))
                place.alignment = Alignment(wrap_text="\n" in cell.text, vertical="top" if "\n" in cell.text else "center")
                if cell.fill is not None:
                    place.fill = PatternFill("solid", fgColor=f"{cell.fill:06X}")
                if cell.down > 1 or cell.across > 1:
                    target.merge_cells(start_row=at + top, start_column=left + 1, end_row=at + top + cell.down - 1, end_column=left + cell.across)
        for i in range(len(edges) - 1):
            letter = get_column_letter(i + 1)
            longest = max((len(part) for row in rows for cell in [row[i]] if cell and cell.across == 1 for part in cell.text.split("\n")), default=4)
            wanted = max(6, min(60, longest * 1.15 + 2))
            target.column_dimensions[letter].width = max(wanted, target.column_dimensions[letter].width if at > 1 else 0)


excel_exporter = ExcelExporter()
__all__ = ["excel_exporter", "guess_reading", "value_of", "Reading", "count_letters"]
