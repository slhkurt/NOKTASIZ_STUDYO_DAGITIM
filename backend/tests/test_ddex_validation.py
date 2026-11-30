from app.services.ddex_validation import validate_ern_xml


def test_validation_reports_missing_schema():
    result = validate_ern_xml(b"<release/>", None)
    assert result["status"] == "schema_not_configured"
    assert result["valid"] is False


def test_validation_reports_missing_schema_file(tmp_path):
    result = validate_ern_xml(b"<release/>", tmp_path / "missing.xsd")
    assert result["status"] == "schema_file_missing"
    assert result["valid"] is False


def test_local_xsd_validation_passes_and_fails(tmp_path):
    schema = tmp_path / "simple.xsd"
    schema.write_text("""<?xml version="1.0"?>
    <xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema">
      <xs:element name="release">
        <xs:complexType><xs:sequence>
          <xs:element name="title" type="xs:string"/>
        </xs:sequence></xs:complexType>
      </xs:element>
    </xs:schema>""", encoding="utf-8")

    valid = validate_ern_xml(b"<release><title>Test</title></release>", schema)
    invalid = validate_ern_xml(b"<release><artist>Test</artist></release>", schema)
    assert valid["status"] == "xsd_valid"
    assert valid["valid"] is True
    assert invalid["status"] == "xsd_invalid"
    assert invalid["valid"] is False
    assert invalid["errors"]
