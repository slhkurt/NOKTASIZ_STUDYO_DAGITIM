"""Create a RouteNote-ready personal release handoff archive.

This prepares assets for manual upload. It never submits music to RouteNote or
claims delivery to any DSP.
"""
from __future__ import annotations

import csv
import io
import json
import re
import zipfile
from pathlib import Path

import soundfile as sf
from fastapi import HTTPException

from app.core.config import settings


def _safe_name(value: str) -> str:
    value = re.sub(r"[^A-Za-z0-9._-]+", "_", value.strip())
    return value.strip("._-")[:100] or "release"


def _asset_path(storage_key: str) -> Path:
    root = Path(settings.media_storage_path).expanduser().resolve()
    path = (root / storage_key).resolve()
    if root not in path.parents or not path.is_file():
        raise HTTPException(status_code=404, detail="Yayın dosyası depoda bulunamadı.")
    return path


def _route_note_audio(audio, source: Path) -> tuple[bytes, str, str]:
    extension = Path(audio.original_filename).suffix.lower()
    if audio.sample_rate != 44100:
        raise HTTPException(
            status_code=422,
            detail="RouteNote paketi için ses örnekleme hızı 44.1 kHz olmalıdır. Master dosyanı 44.1 kHz olarak dışa aktar.",
        )
    if audio.channels != 2:
        raise HTTPException(
            status_code=422,
            detail="RouteNote paketi için stereo (2 kanal) master dosyası gereklidir.",
        )
    if extension == ".flac":
        if audio.mime_type != "audio/flac":
            raise HTTPException(status_code=422, detail="FLAC dosyasının MIME türü doğrulanamadı.")
        return source.read_bytes(), "audio.flac", "FLAC"
    if extension == ".mp3":
        if not audio.bitrate or audio.bitrate < 320000:
            raise HTTPException(status_code=422, detail="RouteNote için MP3 master en az 320 kbps olmalıdır; mümkünse kayıpsız FLAC kullan.")
        return source.read_bytes(), "audio.mp3", "MP3 320 kbps"
    if extension == ".wav":
        output = io.BytesIO()
        try:
            with sf.SoundFile(str(source), mode="r") as reader:
                subtype = "PCM_24" if reader.subtype in {"PCM_24", "PCM_32", "FLOAT", "DOUBLE"} else "PCM_16"
                dtype = "int32" if subtype == "PCM_24" else "int16"
                with sf.SoundFile(output, mode="w", samplerate=reader.samplerate, channels=reader.channels, format="FLAC", subtype=subtype) as writer:
                    while True:
                        block = reader.read(frames=65536, dtype=dtype, always_2d=True)
                        if len(block) == 0:
                            break
                        writer.write(block)
        except Exception as exc:
            raise HTTPException(status_code=422, detail="WAV dosyası kayıpsız FLAC biçimine dönüştürülemedi.") from exc
        return output.getvalue(), "audio.flac", f"FLAC ({subtype})"
    raise HTTPException(
        status_code=422,
        detail="RouteNote paketi yalnızca FLAC veya en az 320 kbps MP3 kabul eder. WAV dosyaları otomatik FLAC'a dönüştürülür; M4A desteklenmez.",
    )


def build_routenote_package(*, song, artist, audio, cover, contributors) -> bytes:
    if cover.width != 3000 or cover.height != 3000:
        raise HTTPException(
            status_code=422,
            detail="RouteNote kapak görseli 3000 × 3000 piksel olmalıdır. Kapak dosyanı bu ölçüde yeniden yükle.",
        )
    if cover.size_bytes > 25 * 1024 * 1024:
        raise HTTPException(status_code=422, detail="RouteNote kapak görseli 25 MB sınırını aşmamalıdır.")

    audio_path = _asset_path(audio.storage_key)
    cover_path = _asset_path(cover.storage_key)
    audio_bytes, audio_filename, audio_format = _route_note_audio(audio, audio_path)
    safe_release = _safe_name(song.title)
    safe_artist = _safe_name(artist.stage_name)
    archive = io.BytesIO()

    metadata = {
        "distributor": "RouteNote",
        "distribution_plan": "Free (artist receives 85% of net revenue; verify current terms before accepting)",
        "external_delivery": False,
        "submission_status": "not_submitted",
        "release": {
            "title": song.title,
            "release_type": song.release_type,
            "release_date": song.release_date.isoformat() if song.release_date else None,
            "original_release_date": song.original_release_date.isoformat() if song.original_release_date else None,
            "genre": song.genre,
            "subgenre": song.subgenre,
            "language": song.language,
            "explicit": bool(song.explicit),
            "label": song.label,
            "copyright_owner": song.copyright_owner,
            "phonogram_copyright": song.phonogram_copyright,
            "copyright_notice": song.copyright_notice,
            "isrc": song.isrc,
        },
        "artist": {"stage_name": artist.stage_name, "country": artist.country},
        "track": {
            "title": song.title,
            "audio_filename": audio_filename,
            "audio_format": audio_format,
            "duration_seconds": audio.duration_seconds,
            "sample_rate": audio.sample_rate,
            "channels": audio.channels,
        },
        "credits": {
            "composer": song.composer,
            "lyricist": song.lyricist,
            "producer": song.producer,
            "contributors": [{"name": item.name, "role": item.role} for item in contributors],
        },
        "artwork": {"filename": "cover.jpg", "width": cover.width, "height": cover.height},
        "identifiers": {
            "isrc": song.isrc,
            "upc": None,
            "upc_note": "RouteNote states it can generate a UPC for free if one is not supplied.",
        },
    }

    csv_buffer = io.StringIO(newline="")
    fields = [
        "release_title", "track_title", "artist_name", "release_type", "release_date",
        "genre", "subgenre", "language", "explicit", "composer", "lyricist",
        "producer", "label", "copyright_owner", "phonogram_copyright",
        "copyright_notice", "isrc", "audio_filename",
    ]
    writer = csv.DictWriter(csv_buffer, fieldnames=fields)
    writer.writeheader()
    writer.writerow({
        "release_title": song.title,
        "track_title": song.title,
        "artist_name": artist.stage_name,
        "release_type": song.release_type,
        "release_date": song.release_date.isoformat() if song.release_date else "",
        "genre": song.genre or "",
        "subgenre": song.subgenre or "",
        "language": song.language or "",
        "explicit": "Yes" if song.explicit else "No",
        "composer": song.composer or "",
        "lyricist": song.lyricist or "",
        "producer": song.producer or "",
        "label": song.label or "",
        "copyright_owner": song.copyright_owner or "",
        "phonogram_copyright": song.phonogram_copyright or "",
        "copyright_notice": song.copyright_notice or "",
        "isrc": song.isrc or "",
        "audio_filename": audio_filename,
    })

    instructions = f"""NOKTASIZ STÜDYO — ROUTENOTE FREE UPLOAD KIT

Release: {song.title}
Artist: {artist.stage_name}

IMPORTANT
- This ZIP is a preparation package only. It has NOT been uploaded or delivered.
- Extract this ZIP on a desktop computer and upload the audio and cover as separate files in RouteNote.
- RouteNote does not currently support release creation in its Android app; use its website on a desktop browser.
- The CSV and JSON files are reference sheets. They are not a RouteNote metadata-import format.
- Review every field in RouteNote's release form before submitting.
- RouteNote Free currently shares 85% of net revenue with the artist. Confirm the current agreement and payout terms in your account.
- Do not submit the same release to overlapping stores through another distributor at the same time.
- Make sure you own/control the master recording, composition, artwork and all samples/beats, and that contributor credits are accurate.
- If this recording already has an ISRC, keep the same ISRC. Do not invent or reuse an unrelated ISRC.
- RouteNote may assign a UPC if none is provided.

FILES
- {audio_filename}: upload this as the track audio.
- cover.jpg: upload this as the release artwork.
- metadata.csv and metadata.json: use as references while filling RouteNote's web form.

OFFICIAL HELP
https://support.routenote.com/kb-article/how-do-i-create-a-release-on-routenote/
https://support.routenote.com/kb-article/what-percentage-does-routenote-take/

No platform submission, moderation, release approval, UPC issuance, or royalty collection is performed by this archive.
"""
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        zf.writestr(f"{safe_artist}_{safe_release}/{audio_filename}", audio_bytes)
        zf.writestr(f"{safe_artist}_{safe_release}/cover.jpg", cover_path.read_bytes())
        zf.writestr(f"{safe_artist}_{safe_release}/metadata.json", json.dumps(metadata, ensure_ascii=False, indent=2))
        zf.writestr(f"{safe_artist}_{safe_release}/metadata.csv", csv_buffer.getvalue())
        if song.lyrics:
            zf.writestr(f"{safe_artist}_{safe_release}/lyrics.txt", song.lyrics)
        zf.writestr(f"{safe_artist}_{safe_release}/UPLOAD_INSTRUCTIONS.txt", instructions)
    return archive.getvalue()
