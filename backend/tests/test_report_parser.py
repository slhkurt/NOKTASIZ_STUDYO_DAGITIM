import io
import zipfile

import pytest
from openpyxl import Workbook

from app.services.report_parser import parse_report, parse_row


def test_parser_supports_common_report_header_aliases_and_local_date_format():
    content = (
        "Track ISRC,Usage Date,Total Streams,Gross Amount,Revenue Currency\\n"
        "TRABC2600001,30.11.2026,125,1.25,USD\\n"
    ).encode()
    raw = list(parse_report(content, ".csv"))[0]
    parsed = parse_row(raw)
    assert parsed["isrc"] == "TRABC2600001"
    assert parsed["metric_date"].isoformat() == "2026-11-30"
    assert parsed["streams"] == 125
    assert str(parsed["gross_revenue"]) == "1.250000"


def test_parser_rejects_duplicate_canonical_columns():
    content = (
        "ISRC,Track ISRC,date,streams,gross_revenue,currency\\n"
        "TRABC2600001,TRABC2600001,2026-10-01,1,0.1,USD\\n"
    ).encode()
    with pytest.raises(ValueError, match="birden fazla"):
        list(parse_report(content, ".csv"))


def test_parser_rejects_non_xlsx_and_invalid_values():
    with pytest.raises(ValueError, match="geçerli bir Excel"):
        list(parse_report(b"not-an-excel-file", ".xlsx"))
    with pytest.raises(ValueError, match="tam sayı"):
        parse_row({"isrc": "TRABC2600001", "date": "2026-10-01", "streams": "NaN", "gross_revenue": "0.1", "currency": "USD"})


def test_parser_accepts_real_xlsx_and_ignores_empty_rows():
    stream = io.BytesIO()
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["ISRC", "date", "streams", "gross_revenue", "currency"])
    sheet.append(["TRABC2600001", "2026-10-01", 9, 0.5, "EUR"])
    sheet.append([None, None, None, None, None])
    workbook.save(stream)
    rows = list(parse_report(stream.getvalue(), ".xlsx"))
    assert len(rows) == 1
    assert parse_row(rows[0])["streams"] == 9
