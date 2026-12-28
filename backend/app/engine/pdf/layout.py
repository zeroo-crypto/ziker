"""
ZIKer — What stands on a page: paragraphs, tables, pictures, columns (U5)

A PDF only knows letters and their places. This module finds the structure again, for Word and for Excel.
Everything is measured in points, on the page as the reader sees it.
"""

import io
import re
from dataclasses import dataclass, field
from statistics import median
from typing import Iterator, List, Optional, Union

import pymupdf

WIDE_GAP = 1.3  # a gap of this many letter heights separates two pieces of a line
BULLETS = "•●▪■◦‣∙·○➢➤✓*–-"
LABEL = re.compile(rf"^(?:[{re.escape(BULLETS)}.]|\(?(?:\d{{1,3}}|[a-zA-Z]|[ivxIVX]{{1,5}})[.)]|\d{{1,2}}(?:\.\d{{1,2}}){{1,3}}\.?)$")  # what stands before an item
STARTS_ITEM = re.compile(rf"^(?:[{re.escape(BULLETS)}]|\(?\d{{1,3}}[.)]|\(?[a-zA-Z][.)])\s+\S")
PROSE = 24  # letters in a usual line of running text in a column

if hasattr(pymupdf, "no_recommend_layout"):
    pymupdf.no_recommend_layout()  # find_tables would print an advertisement


@dataclass
class Span:
    text: str
    font: str
    size: float
    bold: bool
    italic: bool
    color: int
    raised: bool = False
    serif: bool = False

    @property
    def look(self):
        return self.font, round(self.size, 1), self.bold, self.italic, self.color, self.raised, self.serif


@dataclass
class Piece:
    """Letters on one line without a wide gap."""
    spans: List[Span]
    x0: float
    y0: float
    x1: float
    y1: float
    base: float  # where the letters stand on

    @property
    def text(self) -> str:
        return "".join(span.text for span in self.spans)

    @property
    def size(self) -> float:
        return max((span.size for span in self.spans if span.text.strip()), default=10)

    @property
    def bold(self) -> bool:
        return all(span.bold for span in self.spans if span.text.strip())


@dataclass
class Row:
    """The pieces of one line, from left to right."""
    pieces: List[Piece]
    x0: float = 0
    y0: float = 0
    x1: float = 0
    y1: float = 0

    def __post_init__(self):
        self.pieces.sort(key=lambda piece: piece.x0)
        self.x0, self.y0 = self.pieces[0].x0, min(p.y0 for p in self.pieces)
        self.x1, self.y1 = max(p.x1 for p in self.pieces), max(p.y1 for p in self.pieces)

    @property
    def main(self) -> Piece:
        return max(self.pieces, key=lambda piece: piece.size)

    base = property(lambda self: self.main.base)
    size = property(lambda self: self.main.size)
    text = property(lambda self: "\t".join(piece.text.strip() for piece in self.pieces))
    bold = property(lambda self: all(piece.bold for piece in self.pieces))


@dataclass
class Paragraph:
    rows: List[Row]
    align: str = "left"
    kind: str = "text"  # "text", "bullet", or "item" for a number the author typed

    x0 = property(lambda self: min(row.x0 for row in self.rows))
    x1 = property(lambda self: max(row.x1 for row in self.rows))
    y0 = property(lambda self: self.rows[0].y0)
    y1 = property(lambda self: self.rows[-1].y1)
    size = property(lambda self: median(row.size for row in self.rows))
    bold = property(lambda self: all(row.bold for row in self.rows))
    text = property(lambda self: " ".join(row.text for row in self.rows))

    @property
    def pitch(self) -> float:
        """Distance between the lines."""
        steps = [b.base - a.base for a, b in zip(self.rows, self.rows[1:])]
        return median(steps) if steps else self.size * 1.2


@dataclass
class Cell:
    rows: List[Row] = field(default_factory=list)
    down: int = 1  # rows and columns the cell covers
    across: int = 1
    fill: Optional[int] = None

    text = property(lambda self: "\n".join(row.text.replace("\t", " ") for row in self.rows))


@dataclass
class Table:
    cells: List[List[Optional[Cell]]]  # None: covered by a cell to the left or above
    edges: List[float]  # left and right side of every column
    x0: float
    y0: float
    x1: float
    y1: float
    ruled: bool  # drawn with lines
    ys: List[float] = field(default_factory=list)  # top of every row, and the bottom of the last one

    text = property(lambda self: "\n".join(cell.text for row in self.cells for cell in row if cell))


@dataclass
class Picture:
    data: bytes  # PNG or JPEG
    x0: float
    y0: float
    x1: float
    y1: float
    words: List[Piece] = field(default_factory=list)  # text that is part of the picture
    beside: bool = False  # text stands next to it, so it takes no room of its own
    text = ""


Element = Union[Paragraph, Table, Picture]


@dataclass
class Band:
    """A horizontal part of the page with one column or more, read from left to right."""
    columns: List[List[Element]]
    edges: List[tuple]  # (left, right) of every column


@dataclass
class PageLayout:
    number: int
    width: float
    height: float
    bands: List[Band]
    letters: int  # letters on the page, to compare with the result
    scanned: bool
    paper: Optional[Picture] = None  # a picture behind everything

    @property
    def elements(self) -> Iterator[Element]:
        for band in self.bands:
            for column in band.columns:
                yield from column


def count_letters(text: str) -> int:
    return sum(char.isalnum() for char in text)


def _inside(box, x: float, y: float) -> bool:
    return box[0] <= x <= box[2] and box[1] <= y <= box[3]


def _pieces(page: pymupdf.Page, cell_of) -> List[Piece]:
    """Letters grouped into pieces. A piece also ends where another table cell begins."""
    flags = pymupdf.TEXT_PRESERVE_WHITESPACE | pymupdf.TEXT_MEDIABOX_CLIP | pymupdf.TEXT_CID_FOR_UNKNOWN_UNICODE
    pieces = []
    for block in page.get_text("rawdict", flags=flags)["blocks"]:
        for line in block.get("lines", []):
            level = abs(line["dir"][1]) < .05 and line["dir"][0] > 0
            now: Optional[Piece] = None
            place = None
            for span in line["spans"]:
                look = dict(
                    font=span["font"], size=span["size"], bold=bool(span["flags"] & 16) or "bold" in span["font"].lower(),
                    italic=bool(span["flags"] & 2), color=span["color"], raised=bool(span["flags"] & 1),
                    serif=bool(span["flags"] & 4),
                )
                fresh = True
                for char in span["chars"]:
                    x0, y0, x1, y1 = char["bbox"]
                    if char["c"].isspace():
                        if now:
                            now.spans[-1].text += " "
                        continue
                    here = cell_of((x0 + x1) / 2, (y0 + y1) / 2)
                    if now is None or here != place or (level and (x0 - now.x1 > span["size"] * WIDE_GAP or x0 < now.x1 - span["size"] * 2)):
                        now = Piece([Span("", **look)], x0, y0, x1, y1, char["origin"][1])
                        pieces.append(now)
                        place = here
                    elif fresh:
                        now.spans.append(Span("", **look))
                    fresh = False
                    now.spans[-1].text += char["c"]
                    now.x0, now.y0, now.x1, now.y1 = min(now.x0, x0), min(now.y0, y0), max(now.x1, x1), max(now.y1, y1)
    for piece in pieces:
        for span in piece.spans:
            span.text = re.sub(r"\s+", " ", span.text)
        piece.spans[-1].text = piece.spans[-1].text.rstrip()
    return _without_doubles([piece for piece in pieces if piece.text.strip()])


def _without_doubles(pieces: List[Piece]) -> List[Piece]:
    """Some programs print a text twice, a hair apart, to make it look bold."""
    seen, result = set(), []
    for piece in pieces:
        keys = [(piece.text, round(piece.x0 / 2) + dx, round(piece.base / 2) + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
        if len(piece.text) > 1 and any(key in seen for key in keys):
            continue
        seen.add(keys[4])
        result.append(piece)
    return result


def _rows(pieces: List[Piece]) -> List[Row]:
    groups: List[List[Piece]] = []
    for piece in sorted(pieces, key=lambda p: (p.base, p.x0)):
        for group in reversed(groups[-4:]):
            tall = max(group, key=lambda p: p.size)
            overlap = min(piece.y1, tall.y1) - max(piece.y0, tall.y0)
            free = all(piece.x0 >= other.x1 - 1 or piece.x1 <= other.x0 + 1 for other in group)
            if free and overlap > .55 * min(piece.y1 - piece.y0, tall.y1 - tall.y0) and abs(piece.base - tall.base) < .5 * tall.size:
                group.append(piece)
                break
        else:
            groups.append([piece])
    return sorted((Row(group) for group in groups), key=lambda row: (row.base, row.x0))


# --- Tables ---

def _ruled_tables(page: pymupdf.Page, drawings: list) -> List[Table]:
    tables = []
    if not drawings:
        return []
    try:
        found = page.find_tables().tables
    except Exception:  # an odd drawing must not stop the whole document
        return []
    for source in found:
        boxes = [cell for row in source.rows for cell in row.cells if cell]
        if len(boxes) < 2:
            continue
        xs, ys = (_lines([box[i] for box in boxes] + [box[i + 2] for box in boxes]) for i in (0, 1))
        if len(xs) < 3 or len(ys) < 2:
            continue
        cells: List[List[Optional[Cell]]] = [[None] * (len(xs) - 1) for _ in ys[1:]]
        for box in boxes:
            left, right = _nearest(xs, box[0]), _nearest(xs, box[2])
            top, bottom = _nearest(ys, box[1]), _nearest(ys, box[3])
            if right > left and bottom > top and cells[top][left] is None:
                cells[top][left] = Cell(down=bottom - top, across=right - left)
        tables.append(Table(cells, xs, xs[0], ys[0], xs[-1], ys[-1], True, ys))
    return tables


def _lines(values: List[float]) -> List[float]:
    """Close values as one."""
    result: List[float] = []
    for value in sorted(values):
        if not result or value - result[-1] > 3:
            result.append(value)
    return result


def _nearest(values: List[float], value: float) -> int:
    return min(range(len(values)), key=lambda i: abs(values[i] - value))


def _cell_at(table: Table, x: float, y: float) -> Optional[Cell]:
    column = next((i for i in range(len(table.edges) - 1) if table.edges[i] <= x <= table.edges[i + 1]), None)
    ys = table.ys
    row = next((i for i in range(len(ys) - 1) if ys[i] <= y <= ys[i + 1]), None)
    if row is None or column is None:
        return None
    for top in range(row, -1, -1):
        for left in range(column, -1, -1):
            cell = table.cells[top][left]
            if cell and top + cell.down > row and left + cell.across > column:
                return cell
    return None


def _fill_tables(drawings: list, tables: List[Table], pieces: List[Piece]) -> List[Piece]:
    """Puts the pieces into the cells, and returns the pieces outside."""
    rest, inside = [], {}
    for piece in pieces:
        x, y = (piece.x0 + piece.x1) / 2, (piece.y0 + piece.y1) / 2
        cell = next((c for t in tables if _inside((t.x0, t.y0, t.x1, t.y1), x, y) for c in [_cell_at(t, x, y)] if c), None)
        if cell is None:
            rest.append(piece)
        else:
            inside.setdefault(id(cell), (cell, []))[1].append(piece)
    for cell, found in inside.values():
        cell.rows = _rows(found)
    fills = [
        (path["rect"], path["fill"]) for path in drawings
        if path.get("fill") and path["fill"] != (1.0, 1.0, 1.0) and (path.get("fill_opacity") or 0) > .5
    ] if tables else []
    for table in tables:
        ys = table.ys
        for top, row in enumerate(table.cells):
            for left, cell in enumerate(row):
                if not cell:
                    continue
                x, y = (table.edges[left] + table.edges[left + cell.across]) / 2, (ys[top] + ys[top + cell.down]) / 2
                for rect, color in fills:
                    if rect.contains(pymupdf.Point(x, y)) and rect.height > 5 and rect.width > 5:
                        cell.fill = int("".join(f"{round(part * 255):02x}" for part in color), 16)
    tables[:] = [table for table in tables if any(cell and cell.rows for row in table.cells for cell in row)]
    return rest


def _open_table(rows: List[Row], start: int) -> Optional[tuple]:
    """
    A table without lines that begins at rows[start]: rows with several pieces whose gaps lie below each other.
    Returns (table, index of the first row after it).
    """
    if len(rows[start].pieces) < 2:
        return None
    end, last, kept = start, start, [rows[start]]
    gutters = _gaps(rows[start:start + 1])
    while end + 1 < len(rows):
        row, before = rows[end + 1], rows[end]
        if row.base - before.base > max(before.size, row.size) * 2.5:
            break
        narrower = _shared(gutters, _gaps([row], min(r.x0 for r in kept) - 400, max(r.x1 for r in kept) + 400))
        if len(narrower) < max(1, len(gutters) * .5) or any(not _fits(piece, narrower) for piece in row.pieces):
            break
        gutters = narrower
        end += 1
        kept.append(row)
        if len(row.pieces) > 1:
            last = end
    rows = rows[start:last + 1]
    several = [row for row in rows if len(row.pieces) > 1]
    if len(several) < 3 or len(several) < len(rows) * .4:
        return None
    left, right = min(row.x0 for row in rows), max(row.x1 for row in rows)
    # A gap counts when letters stand on both sides of it.
    edges = [left] + sorted(b - 1 for a, b in gutters if a > left and b < right) + [right + 1]
    columns = [[p for row in rows for p in row.pieces if edges[i] <= (p.x0 + p.x1) / 2 < edges[i + 1]] for i in range(len(edges) - 1)]
    if len(columns) < 2 or any(not column for column in columns):
        return None
    if all(median(len(p.text) for p in column) > PROSE for column in columns):
        return None  # running text in columns
    if sum(bool(LABEL.match(p.text.strip())) for p in columns[0]) > len(columns[0]) / 2 and len(columns) == 2:
        return None  # a list: (a), (b), (c)
    cells: List[List[Optional[Cell]]] = []
    for row in rows:
        parts = [[p for p in row.pieces if edges[i] <= (p.x0 + p.x1) / 2 < edges[i + 1]] for i in range(len(columns))]
        # A line with only one piece that is not in the first column goes on with the cell above it.
        if cells and len(row.pieces) == 1 and not parts[0] and cells[-1][0].rows:
            column = next(i for i, part in enumerate(parts) if part)
            if cells[-1][column].rows and row.base - cells[-1][column].rows[-1].base < row.size * 1.6:
                cells[-1][column].rows.append(row)
                continue
        cells.append([Cell([Row(part)] if part else []) for part in parts])
    tops = [min(part.y0 for cell in row if cell for part in cell.rows) for row in cells]
    return Table(cells, edges, left, rows[0].y0, right, rows[-1].y1, False, [*tops, rows[-1].y1]), start + len(rows)


def _gaps(rows: List[Row], left: Optional[float] = None, right: Optional[float] = None) -> List[tuple]:
    """The empty stretches between the pieces."""
    pieces = sorted((p for row in rows for p in row.pieces), key=lambda p: p.x0)
    gaps, at = ([(left, pieces[0].x0)] if left is not None else []), pieces[0].x1
    for piece in pieces[1:]:
        if piece.x0 > at:
            gaps.append((at, piece.x0))
        at = max(at, piece.x1)
    return gaps + ([(at, right)] if right is not None else [])


def _shared(a: List[tuple], b: List[tuple]) -> List[tuple]:
    both = ((max(x[0], y[0]), min(x[1], y[1])) for x in a for y in b)
    return [gap for gap in both if gap[1] - gap[0] > 3]


def _fits(piece: Piece, gutters: List[tuple]) -> bool:
    """A piece that crosses a gutter belongs to a title or to running text."""
    return not any(piece.x0 < a and piece.x1 > b for a, b in gutters)


# --- Pictures ---

def _paper(page: pymupdf.Page, xref: int) -> Optional[Picture]:
    """A picture behind the whole page, unless it is a scan whose text was recognized: that would show everything twice."""
    if not xref or not any(
        span["char_flags"] & pymupdf.mupdf.FZ_STEXT_FILLED for block in page.get_text("dict", flags=0)["blocks"]
        for line in block.get("lines", []) for span in line["spans"] if span["text"].strip()
    ):
        return None
    try:
        pixels = pymupdf.Pixmap(page.parent, xref)
        if pixels.alpha or not pixels.colorspace or pixels.colorspace.n != 3:
            pixels = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.Pixmap(pixels, 0) if pixels.alpha else pixels)
        return Picture(pixels.tobytes("jpeg", jpg_quality=85), 0, 0, page.rect.width, page.rect.height)
    except (RuntimeError, ValueError):
        return None


def _pictures(page: pymupdf.Page, drawings: list, tables: List[Table], pieces: List[Piece]) -> tuple:
    """Images, and drawings such as charts as an image. Returns (pictures, pieces that are part of a chart, paper)."""
    pictures, page_size, paper = [], abs(page.rect), None
    for info in page.get_image_info(xrefs=True):
        box = pymupdf.Rect(info["bbox"]) & page.rect
        if abs(box) > page_size * .8 and pieces:
            paper = paper or _paper(page, info["xref"])
            continue
        if box.width < 4 or box.height < 4:
            continue  # specks
        if any(_inside((t.x0, t.y0, t.x1, t.y1), (box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2) for t in tables if t.ruled):
            continue
        pictures.append(Picture(_snapshot(page, box), box.x0, box.y0, box.x1, box.y1))
    used = set()
    try:
        drawings = [d for d in drawings if abs(d["rect"]) < page_size * .5]
        clusters = page.cluster_drawings(drawings=drawings) if len(drawings) < 3000 else []
    except Exception:
        drawings, clusters = [], []
    for box in clusters:
        parts = [d for d in drawings if box.contains(d["rect"])]
        busy = sum(len(d["items"]) for d in parts) >= 6 and len({d["rect"].round() for d in parts}) >= 4
        slanted = any(item[0] == "c" or (item[0] == "l" and abs(item[1].x - item[2].x) > 1 and abs(item[1].y - item[2].y) > 1) for d in parts for item in d["items"])
        bars = sum(1 for d in parts if d.get("fill") and d["rect"].width > 4 and d["rect"].height > 4) >= 3
        if not busy or not (slanted or bars) or box.width < 60 or box.height < 40 or abs(box) > page_size * .6:
            continue
        if any(pymupdf.Rect(t.x0, t.y0, t.x1, t.y1).intersects(box) for t in tables):
            continue
        around = box + (-24, -14, 24, 16)  # the words at the axes
        words = [p for p in pieces if _inside(around, (p.x0 + p.x1) / 2, (p.y0 + p.y1) / 2)]
        if sum(len(p.text) for p in words) > 400 or any(len(p.text) > 60 for p in words):
            continue
        for piece in words:
            around |= pymupdf.Rect(piece.x0, piece.y0, piece.x1, piece.y1)
        around &= page.rect
        pictures.append(Picture(_snapshot(page, around), around.x0, around.y0, around.x1, around.y1, words))
        used |= {id(piece) for piece in words}
    for picture in pictures:
        picture.beside = any(
            min(p.y1, picture.y1) - max(p.y0, picture.y0) > 2 for p in pieces if id(p) not in used
        )
    return pictures, used, paper


def _snapshot(page: pymupdf.Page, box: pymupdf.Rect) -> bytes:
    zoom = min(200 / 72, 2400 / max(box.width, box.height))
    pixels = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), clip=box, alpha=False)
    if pixels.width * pixels.height > 250_000:
        photo = io.BytesIO(pixels.tobytes("jpeg", jpg_quality=88))
        drawing = pixels.tobytes("png")
        return min(photo.getvalue(), drawing, key=len)
    return pixels.tobytes("png")


# --- Reading order ---

def _bands(items: list, width: float) -> List[tuple]:
    """
    Splits the page from top to bottom into parts with one column and parts with more.
    items: rows, tables, and pictures. Returns [(columns, edges)].
    """
    strips: List[list] = []
    for item in sorted(items, key=lambda i: i.y0):
        if strips and item.y0 < max(other.y1 for other in strips[-1]) - 1:
            strips[-1].append(item)
        else:
            strips.append([item])
    bands, at = [], 0
    while at < len(strips):
        best, group = None, []
        for end in range(at, len(strips)):
            group = group + strips[end]
            gutter = _gutter(group, width)
            if gutter is not None and best is None and not _on_both_sides(strips[at], gutter):
                gutter = None  # a title above the columns stands on its own
                break
            if gutter is None and end - at > 6 and best is None:
                break
            if gutter is not None:
                best = (end, gutter, group)
            elif best is not None:
                break
        if best:
            end, gutter, group = best
            columns = [[i for i in _parts(group) if i.x1 <= gutter + 1], [i for i in _parts(group) if i.x0 >= gutter - 1]]
            inner = [_bands(column, width) if len(column) > 8 else [([column], None)] for column in columns]
            # Three columns: one of the halves has a gutter of its own.
            flat = [column for half, original in zip(inner, columns) for column in (half[0][0] if len(half) == 1 else [original])]
            bands.append((flat, [(min(i.x0 for i in c), max(i.x1 for i in c)) for c in flat]))
            at = end + 1
        else:
            if bands and bands[-1][1] is None:
                bands[-1][0][0].extend(strips[at])
            else:
                bands.append(([list(strips[at])], None))
            at += 1
    return bands


def _on_both_sides(items: list, gutter: float) -> bool:
    parts = _parts(items)
    return any(i.x1 <= gutter + 1 for i in parts) and any(i.x0 >= gutter - 1 for i in parts)


def _parts(items: list) -> list:
    """Rows cut into their pieces, because one row can reach over two columns."""
    result = []
    for item in items:
        result += [Row([piece]) for piece in item.pieces] if isinstance(item, Row) else [item]
    return result


def _gutter(items: list, width: float) -> Optional[float]:
    """The middle of an empty stretch with running text on both sides."""
    parts = _parts(items)
    if len(parts) < 8:
        return None
    parts.sort(key=lambda i: i.x0)
    at = parts[0].x1
    for i, part in enumerate(parts[1:], 1):
        if part.x0 - at > 9 and .2 * width < (at + part.x0) / 2 < .8 * width:
            sides = parts[:i], parts[i:]
            rows = [[p for p in side if isinstance(p, Row)] for side in sides]
            if all(len(side) >= 4 and median(len(r.text) for r in side) > PROSE for side in rows):
                return (at + part.x0) / 2
        at = max(at, part.x1)
    return None


# --- Paragraphs ---

def _joined(row: Row) -> Row:
    """A justified line with few words has wide gaps, but they are all alike. In a table they are not."""
    gaps = [b.x0 - a.x1 for a, b in zip(row.pieces, row.pieces[1:])]
    start = 1 if len(gaps) > 3 and LABEL.match(row.pieces[0].text.strip()) else 0
    if len(gaps) - start < 3 or max(gaps[start:]) > min(gaps[start:]) * 1.35:
        return row
    first, *others = row.pieces[start:]
    whole = Piece(list(first.spans), first.x0, first.y0, first.x1, first.y1, first.base)
    for piece in others:
        whole.spans += [Span(" ", *piece.spans[0].look), *piece.spans]
        whole.x1, whole.y0, whole.y1 = piece.x1, min(whole.y0, piece.y0), max(whole.y1, piece.y1)
    return Row([*row.pieces[:start], whole])


def _paragraphs(rows: List[Row], left: float, right: float) -> List[Paragraph]:
    result: List[Paragraph] = []
    for row in map(_joined, rows):
        starts = bool(STARTS_ITEM.match(row.text)) or (len(row.pieces) == 2 and bool(LABEL.match(row.pieces[0].text.strip())))
        if result and not starts and _goes_on(result[-1], row, left, right):
            result[-1].rows.append(row)
            continue
        kind = "text"
        if starts:
            kind = "bullet" if row.text.lstrip()[0] in BULLETS else "item"
        result.append(Paragraph([row], kind=kind))
    for paragraph in result:
        paragraph.align = _alignment(paragraph, left, right)
    return result


def _goes_on(paragraph: Paragraph, row: Row, left: float, right: float) -> bool:
    last, width = paragraph.rows[-1], right - left
    hangs = paragraph.kind != "text" and len(paragraph.rows) == 1 and len(last.pieces) == 2  # a label, then the text
    if hangs and abs(row.x0 - last.pieces[1].x0) > 6:
        return False
    if len(row.pieces) > 1 or (len(last.pieces) > 1 and not hangs) or abs(row.size - last.size) > .08 * last.size or row.bold != last.pieces[-1].bold:
        return False
    step = row.base - last.base
    if step > last.size * 1.9 or step <= 0 or (len(paragraph.rows) > 1 and step > paragraph.pitch * 1.25):
        return False
    first_word = row.text.split(" ", 1)[0]
    room = right - last.x1
    if room > max(.12 * width, len(first_word) * row.size * .6 + row.size):
        return False  # the next word would have fitted, so the author ended the line here
    second = len(paragraph.rows) == 1
    return hangs or row.x0 <= last.x0 + 6 or (second and paragraph.kind != "text")


def _alignment(paragraph: Paragraph, left: float, right: float) -> str:
    rows, width = paragraph.rows, right - left
    if paragraph.kind != "text" or any(len(row.pieces) > 1 for row in rows):
        return "left"
    if len(rows) > 1:
        ends = [row.x1 for row in rows[:-1]]
        return "justify" if max(ends) - min(ends) < 2 and len(rows) > 2 and right - max(ends) < .05 * width else "left"
    row = rows[0]
    if row.x0 - left > 18 and abs((row.x0 + row.x1) / 2 - (left + right) / 2) < 5:
        return "center"
    if row.x0 - left > .35 * width and right - row.x1 < 4:
        return "right"
    return "left"


def _elements(items: list, left: float, right: float, tables: bool = True) -> List[Element]:
    """Rows become open tables and paragraphs. Ruled tables and pictures stay where they are."""
    result: List[Element] = []
    result += [item for item in items if isinstance(item, Picture) and item.beside]
    others = sorted((item for item in items if not isinstance(item, Row) and item not in result), key=lambda i: i.y0)
    rows = _rows([piece for item in items if isinstance(item, Row) for piece in item.pieces])
    waiting: List[Row] = []

    def flush():
        result.extend(_paragraphs(waiting, left, right))
        waiting.clear()

    at = 0
    while at < len(rows) or others:
        if others and (at >= len(rows) or others[0].y0 < rows[at].y0 + 2):
            flush()
            result.append(others.pop(0))
            continue
        limit = next((i for i in range(at, len(rows)) if others and rows[i].y0 + 2 > others[0].y0), len(rows))
        found = _open_table(rows[at:limit], 0) if tables else None
        if found:
            flush()
            result.append(found[0])
            at += found[1]
        else:
            waiting.append(rows[at])
            at += 1
    flush()
    return result


def _straighten(page: pymupdf.Page) -> None:
    """Turns the content so that most of the text runs from left to right, also when the reader sees it on its side."""
    turns = {0: 0, 90: 0, 180: 0, 270: 0}
    for block in page.get_text("dict", flags=0)["blocks"]:
        for line in block.get("lines", []):
            x, y = line["dir"]  # in the page as it is stored, without /Rotate
            turn = (0 if x > 0 else 180) if abs(x) > abs(y) else (90 if y < 0 else 270)
            turns[turn] += sum(len(span["text"]) for span in line["spans"])
    if any(turns.values()):
        page.set_rotation(max(turns, key=turns.get))
    if page.rotation:
        page.remove_rotation()


def read_page(page: pymupdf.Page) -> PageLayout:
    _straighten(page)
    drawings = page.get_drawings()
    tables = _ruled_tables(page, drawings)

    def cell_of(x, y):
        for table in tables:
            if _inside((table.x0, table.y0, table.x1, table.y1), x, y):
                return id(_cell_at(table, x, y))
        return None

    pieces = _pieces(page, cell_of)
    letters = sum(count_letters(piece.text) for piece in pieces)
    pictures, in_charts, paper = _pictures(page, drawings, tables, pieces)
    rest = _fill_tables(drawings, tables, [piece for piece in pieces if id(piece) not in in_charts])
    items = [*_rows(rest), *tables, *pictures]
    bands = []
    if items:
        main = [i for i in items if not (isinstance(i, Picture) and i.beside)] or items
        left, right = min(i.x0 for i in main), max(i.x1 for i in main)
        for columns, edges in _bands(items, page.rect.width):
            edges = edges or [(left, right)]
            bands.append(Band([_elements(column, *edge) for column, edge in zip(columns, edges)], edges))
    scanned = not pieces and any(abs(pymupdf.Rect(p.x0, p.y0, p.x1, p.y1)) > abs(page.rect) * .5 for p in pictures)
    return PageLayout(page.number + 1, page.rect.width, page.rect.height, bands, letters, scanned, paper)
