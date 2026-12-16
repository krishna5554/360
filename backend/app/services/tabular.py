"""Read CSV / XLSX uploads into rows with their spreadsheet row numbers, and parse values."""

import csv
import io
import re
from datetime import date, datetime

from openpyxl import load_workbook


class UploadRefused(Exception):
    """The whole file is refused; nothing is saved."""


def norm(h) -> str:
    return re.sub(r"[^a-z0-9]", "", str(h or "").strip().lower())


def read_table(filename: str, content: bytes) -> tuple[list[str], list[tuple[int, list]]]:
    """Return (headers, [(row_number, values)]) with row_number as shown in Excel (header = 1)."""
    name = (filename or "").lower()
    if name.endswith((".xlsx", ".xlsm")):
        try:
            wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        except Exception:
            raise UploadRefused("The file could not be read as an Excel workbook.")
        ws = wb.worksheets[0]
        rows = [list(r) for r in ws.iter_rows(values_only=True)]
    elif name.endswith((".csv", ".txt")):
        text = content.decode("utf-8-sig", errors="replace")
        rows = list(csv.reader(io.StringIO(text)))
    else:
        raise UploadRefused("Upload a .csv or .xlsx file.")
    if not rows:
        raise UploadRefused("The file is empty.")
    headers = [str(h).strip() if h is not None else "" for h in rows[0]]
    body = []
    for i, r in enumerate(rows[1:], start=2):
        r = list(r) + [None] * (len(headers) - len(r))
        if all(v is None or str(v).strip() == "" for v in r):
            continue
        body.append((i, r))
    return headers, body


def cell(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


_DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d-%b-%Y", "%d %b %Y", "%d-%m-%Y", "%d/%m/%y", "%d-%b-%y")


def parse_date(v) -> date | None:
    """Parse a date; return None if blank. Raise ValueError if not a date."""
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    s = str(v).strip()
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    raise ValueError(s)


def parse_number(v) -> float | None:
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace(",", "").replace("£", "")
    return float(s)  # raises ValueError


class Columns:
    """Find columns by any of several header spellings."""

    def __init__(self, headers: list[str]):
        self.headers = headers
        self.index = {norm(h): i for i, h in enumerate(headers) if h}

    def find(self, *names: str) -> int | None:
        for n in names:
            if norm(n) in self.index:
                return self.index[norm(n)]
        return None

    def get(self, row: list, *names: str):
        i = self.find(*names)
        return row[i] if i is not None and i < len(row) else None


def month_key(d: date) -> str:
    return f"{d.year:04d}-{d.month:02d}"


def month_label(m: str) -> str:
    y, mo = m.split("-")
    return date(int(y), int(mo), 1).strftime("%B %Y")
