"""Offline DDEX XSD validation with network access disabled.

DDEX schema bundles are not vendored. Operators must obtain the applicable
schema bundle under the appropriate DDEX licence and mount it locally.
"""
from __future__ import annotations

from pathlib import Path
from lxml import etree


def validate_ern_xml(xml_bytes: bytes, schema_path: str | Path | None) -> dict:
    if not schema_path:
        return {
            "status": "schema_not_configured",
            "valid": False,
            "errors": ["DDEX ERN XSD yolu yapılandırılmamış."],
        }

    path = Path(schema_path)
    if not path.is_file():
        return {
            "status": "schema_file_missing",
            "valid": False,
            "errors": ["Yapılandırılan DDEX ERN XSD dosyası bulunamadı."],
        }

    try:
        schema_parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False)
        schema_doc = etree.parse(str(path), parser=schema_parser)
        schema = etree.XMLSchema(schema_doc)
        message_parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False)
        message_doc = etree.fromstring(xml_bytes, parser=message_parser).getroottree()
        valid = schema.validate(message_doc)
        errors = [
            f"Satır {entry.line}: {entry.message}"
            for entry in schema.error_log
        ][:25]
        return {
            "status": "xsd_valid" if valid else "xsd_invalid",
            "valid": valid,
            "errors": errors,
        }
    except (OSError, etree.XMLSyntaxError, etree.XMLSchemaParseError, ValueError) as exc:
        return {
            "status": "validator_error",
            "valid": False,
            "errors": [f"XSD doğrulayıcı başlatılamadı: {type(exc).__name__}"],
        }
