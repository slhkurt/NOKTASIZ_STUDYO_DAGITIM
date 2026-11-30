from types import SimpleNamespace
from xml.etree import ElementTree as ET

from app.services.ddex_ern import ERN_NS, build_ern_draft


def test_build_ern_draft_contains_core_lists_and_metadata():
    song = SimpleNamespace(
        id=7, language="tr", title="Yaralarımı Sakladım", isrc="TRABC2600001",
        status="draft", phonogram_copyright="℗ 2026 NOKTASIZ",
        copyright_notice="© 2026 NOKTASIZ", original_release_date=None,
    )
    artist = SimpleNamespace(stage_name="NOKTASIZ", country="TR")
    audio = SimpleNamespace(duration_seconds=180, original_filename="master.wav",
                            size_bytes=1024, sha256="a" * 64)
    cover = SimpleNamespace(original_filename="cover.jpg", sha256="b" * 64)
    xml = build_ern_draft(song=song, artist=artist, audio=audio, cover=cover)
    root = ET.fromstring(xml)

    assert root.tag == f"{{{ERN_NS}}}NewReleaseMessage"
    assert root.attrib["MessageSchemaVersionId"] == "ern/432"
    assert root.attrib["AvsVersionId"] == "6"
    assert root.find(f"{{{ERN_NS}}}MessageHeader") is not None
    assert root.find(f"{{{ERN_NS}}}ResourceList") is not None
    assert root.find(f"{{{ERN_NS}}}ReleaseList") is not None
    assert root.find(f".//{{{ERN_NS}}}ISRC").text == "TRABC2600001"
    assert root.find(f".//{{{ERN_NS}}}TitleText").text == "Yaralarımı Sakladım"


def test_builder_escapes_user_supplied_xml_characters():
    song = SimpleNamespace(id=8, language="tr", title="A & B <Live>",
                           isrc=None, status="draft", phonogram_copyright=None,
                           copyright_notice=None, original_release_date=None)
    artist = SimpleNamespace(stage_name="NOKTASIZ & Co", country="TR")
    xml = build_ern_draft(song=song, artist=artist)
    root = ET.fromstring(xml)
    assert "A & B <Live>" in [n.text for n in root.iter() if n.tag.endswith("TitleText")]
