"""DDEX ERN XML draft builder.

The output is an internal interchange draft. It is deliberately not labelled
XSD-valid or deliverable until the applicable licensed ERN XSD/profile has
been configured and validation has passed.
"""
from __future__ import annotations

from datetime import datetime, timezone
from xml.etree import ElementTree as ET

ERN_NS = "http://ddex.net/xml/ern/432"
ET.register_namespace("", ERN_NS)


def _tag(name: str) -> str:
    return f"{{{ERN_NS}}}{name}"


def _add(parent: ET.Element, name: str, value: object | None) -> ET.Element | None:
    if value is None or value == "":
        return None
    node = ET.SubElement(parent, _tag(name))
    node.text = str(value)
    return node


def build_ern_draft(*, song, artist, album=None, audio=None, cover=None,
                    message_id: str | None = None, avs_version_id: str = "11", contributors=()) -> bytes:
    """Build an internal ERN 4.3.2 namespace draft; profile conformance is not implied."""
    root = ET.Element(_tag("NewReleaseMessage"), {
        "MessageSchemaVersionId": "ern/432",
        "LanguageAndScriptCode": song.language or "en",
        "AvsVersionId": avs_version_id,
    })
    header = ET.SubElement(root, _tag("MessageHeader"))
    sender = ET.SubElement(header, _tag("MessageSender"))
    sender_party = ET.SubElement(sender, _tag("PartyId"))
    sender_party.text = "NOKTASIZ-INTERNAL"
    sender_name = ET.SubElement(sender, _tag("PartyName"))
    _add(sender_name, "FullName", "NOKTASIZ STÜDYO / DAĞITIM")
    recipient = ET.SubElement(header, _tag("MessageRecipient"))
    recipient_party = ET.SubElement(recipient, _tag("PartyId"))
    recipient_party.text = "UNASSIGNED"
    recipient_name = ET.SubElement(recipient, _tag("PartyName"))
    _add(recipient_name, "FullName", "DSP recipient not assigned")
    _add(header, "MessageCreatedDateTime", datetime.now(timezone.utc).isoformat())
    _add(header, "MessageControlType", "TestMessage")
    _add(header, "MessageId", message_id or f"noktasiz-song-{song.id}")

    parties = ET.SubElement(root, _tag("PartyList"))
    party = ET.SubElement(parties, _tag("Party"))
    _add(party, "PartyReference", "P1")
    name = ET.SubElement(party, _tag("PartyName"))
    _add(name, "FullName", artist.stage_name)
    _add(party, "PartyRole", "MainArtist")

    contributor_role_codes = {
        "composer": "Composer",
        "lyricist": "Lyricist",
        "producer": "StudioProducer",
        "performer": "Performer",
        "featuring": "Performer",
        "arranger": "Arranger",
        "remixer": "Remixer",
    }
    contributor_nodes = []
    for index, contributor in enumerate(contributors, start=2):
        party_ref = f"P{index}"
        contributor_party = ET.SubElement(parties, _tag("Party"))
        _add(contributor_party, "PartyReference", party_ref)
        contributor_name = ET.SubElement(contributor_party, _tag("PartyName"))
        _add(contributor_name, "FullName", contributor.name)
        contributor_nodes.append((index - 1, party_ref, contributor_role_codes.get(contributor.role, "Artist")))

    resources = ET.SubElement(root, _tag("ResourceList"))
    sound = ET.SubElement(resources, _tag("SoundRecording"))
    _add(sound, "ResourceReference", "A1")
    title = ET.SubElement(sound, _tag("ReferenceTitle"))
    _add(title, "TitleText", song.title)
    _add(sound, "Duration", None if not audio or not audio.duration_seconds else
         f"PT{audio.duration_seconds}S")
    if song.isrc:
        _add(sound, "ISRC", song.isrc)
    for sequence_number, party_ref, role_code in contributor_nodes:
        credit = ET.SubElement(sound, _tag("Contributor"), {"SequenceNumber": str(sequence_number)})
        _add(credit, "ContributorPartyReference", party_ref)
        role = ET.SubElement(credit, _tag("Role"))
        _add(role, "Value", role_code)
        if contributors[sequence_number - 1].role == "featuring":
            _add(credit, "HasMadeFeaturedContribution", "true")
    if audio:
        tech = ET.SubElement(sound, _tag("TechnicalDetails"))
        _add(tech, "TechnicalResourceDetailsReference", "T1")
        _add(tech, "FileName", audio.original_filename)
        _add(tech, "FileSize", audio.size_bytes)
        _add(tech, "FileHash", audio.sha256)
        _add(tech, "HashSumAlgorithmType", "SHA256")

    if cover:
        image = ET.SubElement(resources, _tag("Image"))
        _add(image, "ResourceReference", "A2")
        _add(image, "FileName", cover.original_filename)
        _add(image, "FileHash", cover.sha256)
        _add(image, "HashSumAlgorithmType", "SHA256")

    releases = ET.SubElement(root, _tag("ReleaseList"))
    release = ET.SubElement(releases, _tag("Release"))
    _add(release, "ReleaseReference", "R1")
    release_id = ET.SubElement(release, _tag("ReleaseId"))
    if album and album.upc:
        _add(release_id, "UPC", album.upc)
    _add(release, "ReleaseResourceReference", "A1")
    if cover:
        _add(release, "ReleaseResourceReference", "A2")
    release_title = ET.SubElement(release, _tag("ReferenceTitle"))
    _add(release_title, "TitleText", album.title if album else song.title)
    _add(release, "ReleaseType", "Album" if album else "Single")
    _add(release, "DisplayArtistName", artist.stage_name)
    _add(release, "LabelName", getattr(song, "label", None) or (getattr(album, "label", None) if album else None))
    _add(release, "PLine", getattr(song, "phonogram_copyright", None))
    _add(release, "CLine", getattr(song, "copyright_notice", None))
    _add(release, "OriginalReleaseDate", getattr(song, "original_release_date", None))

    deals = ET.SubElement(root, _tag("DealList"))
    deal = ET.SubElement(deals, _tag("ReleaseDeal"))
    _add(deal, "DealReleaseReference", "R1")
    _add(deal, "DealType", "TakeDown" if song.status == "withdrawn" else "NewRelease")
    _add(deal, "TerritoryCode", getattr(artist, "country", None) or "Worldwide")
    _add(deal, "CommercialModelType", "SubscriptionModel")
    _add(deal, "Usage", "Stream")

    return ET.tostring(root, encoding="utf-8", xml_declaration=True)
