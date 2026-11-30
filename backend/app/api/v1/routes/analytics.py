import hashlib
from collections import defaultdict
from datetime import date
from decimal import Decimal
from itertools import islice
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.artist import Artist
from app.models.metric_import_job import MetricImportJob
from app.models.platform import Platform
from app.models.platform_metric import PlatformMetric
from app.models.revenue_report import RevenueReport
from app.models.revenue_report_item import RevenueReportItem
from app.models.song import Song
from app.models.user import User
from app.schemas.analytics import MetricImportJobResponse
from app.services.report_parser import parse_report, parse_row

router = APIRouter()
MAX_REPORT_BYTES = 25 * 1024 * 1024
MAX_REPORT_ROWS = 100_000


def _validate_date_range(start_date: date | None, end_date: date | None) -> None:
    if start_date and end_date and start_date > end_date:
        raise HTTPException(status_code=422, detail="Başlangıç tarihi bitiş tarihinden sonra olamaz.")


@router.post("/imports", response_model=MetricImportJobResponse, status_code=status.HTTP_201_CREATED)
async def import_platform_report(
    platform_code: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    extension = Path(file.filename or "").suffix.lower()
    if extension not in {".csv", ".xlsx"}:
        raise HTTPException(status_code=415, detail="Yalnızca CSV veya XLSX raporu yükleyebilirsiniz.")
    content = await file.read(MAX_REPORT_BYTES + 1)
    await file.close()
    if not content:
        raise HTTPException(status_code=400, detail="Rapor dosyası boş.")
    if len(content) > MAX_REPORT_BYTES:
        raise HTTPException(status_code=413, detail="Rapor dosyası en fazla 25 MB olabilir.")

    digest = hashlib.sha256(content).hexdigest()
    platform = db.scalar(
        select(Platform).where(
            Platform.code == platform_code.strip().lower(),
            Platform.enabled.is_(True),
        )
    )
    if not platform:
        raise HTTPException(status_code=404, detail="Platform bulunamadı veya devre dışı.")

    duplicate = db.scalar(
        select(MetricImportJob).where(
            MetricImportJob.user_id == user.id,
            MetricImportJob.platform_id == platform.id,
            MetricImportJob.file_sha256 == digest,
        )
    )
    if duplicate:
        raise HTTPException(
            status_code=409,
            detail={"message": "Bu rapor dosyası daha önce içe aktarılmış.", "import_job_id": duplicate.id},
        )

    try:
        parsed_rows = list(islice(parse_report(content, extension), MAX_REPORT_ROWS + 1))
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if len(parsed_rows) > MAX_REPORT_ROWS:
        raise HTTPException(
            status_code=413,
            detail=f"Rapor en fazla {MAX_REPORT_ROWS:,} veri satırı içerebilir.",
        )

    job = MetricImportJob(
        user_id=user.id,
        platform_id=platform.id,
        file_name=Path(file.filename or "report").name[:255],
        file_sha256=digest,
        status="processing",
        rows_total=len(parsed_rows),
        rows_imported=0,
        errors=[],
    )
    db.add(job)
    db.flush()

    valid_rows = []
    errors = []
    for index, raw in enumerate(parsed_rows, start=2):
        try:
            row = parse_row(raw)
            song = db.scalar(
                select(Song)
                .join(Artist)
                .where(Song.isrc == row["isrc"], Artist.user_id == user.id)
            )
            if not song:
                raise ValueError("Bu ISRC ile eşleşen sanatçı kataloğunuzda şarkı bulunamadı.")
            row["song_id"] = song.id
            valid_rows.append(row)
        except Exception as exc:
            errors.append({"row": index, "message": str(exc)})

    if not valid_rows:
        job.status = "failed"
        job.errors = errors[:100]
        db.commit()
        db.refresh(job)
        return job

    period_start = min(row["metric_date"] for row in valid_rows)
    period_end = max(row["metric_date"] for row in valid_rows)
    overlapping_report = db.scalar(
        select(RevenueReport.id)
        .where(
            RevenueReport.user_id == user.id,
            RevenueReport.platform_id == platform.id,
            RevenueReport.period_start <= period_end,
            RevenueReport.period_end >= period_start,
        )
        .limit(1)
    )
    if overlapping_report:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "Bu platform için içe aktarılan raporla tarih aralığı çakışıyor. Çift sayımı önlemek için rapor aralıklarını çakıştırmayın.",
                "existing_report_id": overlapping_report,
                "period_start": period_start.isoformat(),
                "period_end": period_end.isoformat(),
            },
        )

    report = RevenueReport(
        user_id=user.id,
        platform_id=platform.id,
        import_job_id=job.id,
        period_start=period_start,
        period_end=period_end,
        status="partial" if errors else "imported",
    )
    db.add(report)
    db.flush()

    metric_totals = defaultdict(int)
    for source_row, row in enumerate(valid_rows, start=2):
        db.add(
            RevenueReportItem(
                report_id=report.id,
                song_id=row["song_id"],
                metric_date=row["metric_date"],
                streams=row["streams"],
                gross_revenue=row["gross_revenue"],
                currency=row["currency"],
                source_row=source_row,
            )
        )
        metric_totals[(row["song_id"], row["metric_date"])] += row["streams"]

    for (song_id, metric_date), streams in metric_totals.items():
        metric = db.scalar(
            select(PlatformMetric).where(
                PlatformMetric.song_id == song_id,
                PlatformMetric.platform_id == platform.id,
                PlatformMetric.metric_date == metric_date,
            )
        )
        if metric:
            metric.streams += streams
        else:
            db.add(
                PlatformMetric(
                    song_id=song_id,
                    platform_id=platform.id,
                    metric_date=metric_date,
                    streams=streams,
                )
            )

    job.status = "partial" if errors else "completed"
    job.rows_imported = len(valid_rows)
    job.errors = errors[:100]
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(job)
    return job


@router.get("/imports", response_model=list[MetricImportJobResponse])
def list_import_jobs(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return list(
        db.scalars(
            select(MetricImportJob)
            .where(MetricImportJob.user_id == user.id)
            .order_by(MetricImportJob.created_at.desc())
        )
    )


@router.get("/overview")
def analytics_overview(
    start_date: date | None = None,
    end_date: date | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    _validate_date_range(start_date, end_date)
    stream_query = (
        select(Platform.name, func.sum(PlatformMetric.streams))
        .join(Platform, PlatformMetric.platform_id == Platform.id)
        .join(Song, PlatformMetric.song_id == Song.id)
        .join(Artist, Song.artist_id == Artist.id)
        .where(Artist.user_id == user.id)
    )
    revenue_query = (
        select(Platform.name, RevenueReportItem.currency, func.sum(RevenueReportItem.gross_revenue))
        .join(RevenueReport, RevenueReportItem.report_id == RevenueReport.id)
        .join(Platform, RevenueReport.platform_id == Platform.id)
        .where(RevenueReport.user_id == user.id)
    )
    if start_date:
        stream_query = stream_query.where(PlatformMetric.metric_date >= start_date)
        revenue_query = revenue_query.where(RevenueReportItem.metric_date >= start_date)
    if end_date:
        stream_query = stream_query.where(PlatformMetric.metric_date <= end_date)
        revenue_query = revenue_query.where(RevenueReportItem.metric_date <= end_date)

    stream_rows = db.execute(stream_query.group_by(Platform.name)).all()
    revenue_rows = db.execute(revenue_query.group_by(Platform.name, RevenueReportItem.currency)).all()
    return {
        "streams_by_platform": [
            {"platform": name, "streams": int(total or 0)}
            for name, total in stream_rows
        ],
        "gross_revenue_by_platform_currency": [
            {"platform": name, "currency": currency, "gross_revenue": str(total or Decimal("0"))}
            for name, currency, total in revenue_rows
        ],
        "revenue_note": "Tutarlar kaynak rapordaki brüt değerlerdir. Para birimleri birbirine çevrilmez; net hakediş veya ödeme anlamına gelmez.",
    }


@router.get("/songs/{song_id}")
def song_analytics(
    song_id: int,
    start_date: date | None = None,
    end_date: date | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    _validate_date_range(start_date, end_date)
    song = db.scalar(
        select(Song).join(Artist).where(Song.id == song_id, Artist.user_id == user.id)
    )
    if not song:
        raise HTTPException(status_code=404, detail="Şarkı bulunamadı.")

    query = (
        select(Platform.name, PlatformMetric.metric_date, PlatformMetric.streams)
        .join(Platform, PlatformMetric.platform_id == Platform.id)
        .where(PlatformMetric.song_id == song_id)
    )
    if start_date:
        query = query.where(PlatformMetric.metric_date >= start_date)
    if end_date:
        query = query.where(PlatformMetric.metric_date <= end_date)
    metrics = db.execute(query.order_by(PlatformMetric.metric_date)).all()

    revenue_query = (
        select(
            Platform.name,
            RevenueReportItem.metric_date,
            RevenueReportItem.currency,
            RevenueReportItem.gross_revenue,
        )
        .join(RevenueReport, RevenueReportItem.report_id == RevenueReport.id)
        .join(Platform, RevenueReport.platform_id == Platform.id)
        .where(RevenueReportItem.song_id == song_id, RevenueReport.user_id == user.id)
    )
    if start_date:
        revenue_query = revenue_query.where(RevenueReportItem.metric_date >= start_date)
    if end_date:
        revenue_query = revenue_query.where(RevenueReportItem.metric_date <= end_date)
    revenue = db.execute(revenue_query.order_by(RevenueReportItem.metric_date)).all()

    return {
        "song_id": song.id,
        "title": song.title,
        "daily_streams": [
            {"platform": name, "date": metric_date, "streams": streams}
            for name, metric_date, streams in metrics
        ],
        "gross_revenue": [
            {"platform": name, "date": metric_date, "currency": currency, "amount": str(amount)}
            for name, metric_date, currency, amount in revenue
        ],
    }
