import csv
import io
import re
import zipfile
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import PurePosixPath

from openpyxl import load_workbook

ALIASES = {
    "isrc": "isrc", "recording_code": "isrc", "isrc_code": "isrc",
    "track_isrc": "isrc", "recording_isrc": "isrc",
    "date": "date", "report_date": "date", "metric_date": "date",
    "usage_date": "date", "reporting_date": "date",
    "streams": "streams", "plays": "streams", "stream_count": "streams",
    "total_streams": "streams", "total_plays": "streams",
    "gross_revenue": "gross_revenue", "revenue": "gross_revenue",
    "amount": "gross_revenue", "gross_amount": "gross_revenue",
    "royalty": "gross_revenue",
    "currency": "currency", "currency_code": "currency",
    "revenue_currency": "currency",
}
MAX_XLSX_UNCOMPRESSED_BYTES = 100 * 1024 * 1024
MAX_XLSX_ENTRIES = 2000


def _canonical(value) -> str:
    return re.sub(r"_+", "_", re.sub(r"[^a-z0-9]+", "_", str(value or "").strip().lower())).strip("_")


def _rows_from_csv(content: bytes):
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("CSV dosyası UTF-8 kodlamasında olmalıdır.") from exc
    reader = csv.DictReader(io.StringIO(text, newline=""))
    if not reader.fieldnames:
        raise ValueError("CSV başlık satırı bulunamadı.")
    for row in reader:
        if not row or all(value is None or not str(value).strip() for value in row.values()):
            continue
        yield row


def _validate_xlsx_container(content: bytes) -> None:
    if not content.startswith(b"PK"):
        raise ValueError("XLSX dosyası geçerli bir Excel arşivi değil.")
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            entries = archive.infolist()
            if len(entries) > MAX_XLSX_ENTRIES:
                raise ValueError("Excel dosyasında izin verilenden fazla içerik bulunuyor.")
            total_size = sum(entry.file_size for entry in entries)
            if total_size > MAX_XLSX_UNCOMPRESSED_BYTES:
                raise ValueError("Excel dosyasının açılmış boyutu güvenlik sınırını aşıyor.")
            for entry in entries:
                path = PurePosixPath(entry.filename)
                if path.is_absolute() or ".." in path.parts:
                    raise ValueError("Excel dosyasında geçersiz arşiv yolu bulundu.")
                if entry.file_size > 0 and entry.compress_size == 0:
                    raise ValueError("Excel dosyasında geçersiz sıkıştırma bilgisi bulundu.")
                if entry.compress_size and entry.file_size / entry.compress_size > 250:
                    raise ValueError("Excel dosyasının sıkıştırma oranı güvenlik sınırını aşıyor.")
            if "[Content_Types].xml" not in archive.namelist() or "xl/workbook.xml" not in archive.namelist():
                raise ValueError("Dosya geçerli bir XLSX çalışma kitabı değil.")
    except zipfile.BadZipFile as exc:
        raise ValueError("XLSX dosyası bozuk veya geçersiz.") from exc


def _rows_from_xlsx(content: bytes):
    _validate_xlsx_container(content)
    workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True, keep_links=False)
    try:
        sheet = workbook.active
        iterator = sheet.iter_rows(values_only=True)
        headers = next(iterator, None)
        if not headers:
            raise ValueError("XLSX başlık satırı bulunamadı.")
        for values in iterator:
            row = {str(headers[index] or ""): value for index, value in enumerate(values) if index < len(headers)}
            if not row or all(value is None or not str(value).strip() for value in row.values()):
                continue
            yield row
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
            if canonical in header_map:
                raise ValueError(f"Aynı alan birden fazla kolonda tanımlanmış: {canonical}")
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
    raw = str(value or "").strip()
    for pattern in ("%Y-%m-%d", "%Y/%m/%d", "%d.%m.%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw[:10], pattern).date()
        except ValueError:
            continue
    raise ValueError("Tarih YYYY-AA-GG veya GG.AA.YYYY biçiminde olmalıdır.")


def parse_streams(value) -> int:
    try:
        number = Decimal(str(value).strip())
    except (InvalidOperation, AttributeError) as exc:
        raise ValueError("Dinlenme sayısı geçerli bir tam sayı olmalıdır.") from exc
    if not number.is_finite() or number < 0 or number != number.to_integral_value() or number > Decimal("9223372036854775807"):
        raise ValueError("Dinlenme sayısı 0 ile 64-bit tam sayı sınırı arasında olmalıdır.")
    return int(number)


def parse_revenue(value) -> Decimal:
    try:
        amount = Decimal(str(value).strip())
    except (InvalidOperation, AttributeError) as exc:
        raise ValueError("Gelir geçerli bir sayı olmalıdır.") from exc
    if not amount.is_finite() or amount < 0 or amount.adjusted() > 11:
        raise ValueError("Gelir negatif olmayan geçerli bir sayı olmalıdır.")
    return amount.quantize(Decimal("0.000001"))


def parse_currency(value) -> str:
    code = str(value or "").strip().upper()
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
