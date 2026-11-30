import csv
import io
import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from openpyxl import load_workbook

ALIASES = {
    "isrc": "isrc", "recording_code": "isrc",
    "date": "date", "report_date": "date", "metric_date": "date",
    "streams": "streams", "plays": "streams", "stream_count": "streams",
    "gross_revenue": "gross_revenue", "revenue": "gross_revenue", "amount": "gross_revenue",
    "currency": "currency", "currency_code": "currency",
}

def _canonical(value) -> str:
    return str(value or "").strip().lower().replace(" ", "_").replace("-", "_")

def _rows_from_csv(content: bytes):
    text = content.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError("CSV başlık satırı bulunamadı.")
    for row in reader:
        yield row

def _rows_from_xlsx(content: bytes):
    workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    try:
        sheet = workbook.active
        iterator = sheet.iter_rows(values_only=True)
        headers = next(iterator, None)
        if not headers:
            raise ValueError("XLSX başlık satırı bulunamadı.")
        for values in iterator:
            yield {str(headers[index] or ""): value for index, value in enumerate(values) if index < len(headers)}
    finally:
        workbook.close()

def parse_report(content: bytes, extension: str):
    if extension == ".csv":
        rows = _rows_from_csv(content)
    elif extension == ".xlsx":
        rows = _rows_from_xlsx(content)
    else:
        raise ValueError("Yalnızca CSV ve XLSX raporları desteklenir.")
    iterator = iter(rows)
    first = next(iterator, None)
    if first is None:
        raise ValueError("Rapor dosyasında veri satırı bulunamadı.")
    header_map = {}
    for key in first.keys():
        canonical = ALIASES.get(_canonical(key))
        if canonical:
            header_map[canonical] = key
    required = {"isrc", "date", "streams", "gross_revenue", "currency"}
    missing = sorted(required - set(header_map))
    if missing:
        raise ValueError("Eksik kolonlar: " + ", ".join(missing))
    def convert(row):
        return {name: row.get(source) for name, source in header_map.items()}
    yield convert(first)
    for row in iterator:
        yield convert(row)

def parse_date(value) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value).strip()[:10])

def parse_streams(value) -> int:
    number = Decimal(str(value).strip())
    if number < 0 or number != number.to_integral_value():
        raise ValueError("Dinlenme sayısı negatif olmayan tam sayı olmalıdır.")
    return int(number)

def parse_revenue(value) -> Decimal:
    amount = Decimal(str(value).strip())
    if not amount.is_finite() or amount < 0 or amount.adjusted() > 11:
        raise ValueError("Gelir negatif olmayan geçerli bir sayı olmalıdır.")
    return amount.quantize(Decimal("0.000001"))

def parse_currency(value) -> str:
    code = str(value).strip().upper()
    if len(code) != 3 or not code.isalpha() or not code.isascii():
        raise ValueError("Para birimi üç harfli ISO kodu olmalıdır.")
    return code

def parse_row(row: dict) -> dict:
    isrc = str(row.get("isrc") or "").strip().upper()
    if not re.fullmatch(r"[A-Z]{2}[A-Z0-9]{3}[0-9]{7}", isrc):
        raise ValueError("ISRC biçimi geçersiz.")
    return {
        "isrc": isrc,
        "metric_date": parse_date(row.get("date")),
        "streams": parse_streams(row.get("streams")),
        "gross_revenue": parse_revenue(row.get("gross_revenue")),
        "currency": parse_currency(row.get("currency")),
    }
