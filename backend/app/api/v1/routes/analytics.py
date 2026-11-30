import csv
import hashlib
from collections import defaultdict
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from itertools import islice
from io import StringIO
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.core.config import settings
from app.models.artist import Artist
from app.models.metric_import_job import MetricImportJob
from app.models.platform import Platform
from app.models.platform_metric import PlatformMetric
from app.models.revenue_report import RevenueReport
from app.models.revenue_report_item import RevenueReportItem
from app.models.royalty_calculation import RoyaltyCalculation
from app.models.royalty_calculation_item import RoyaltyCalculationItem
from app.models.royalty_calculation_split import RoyaltyCalculationSplit
from app.models.song_royalty_split import SongRoyaltySplit
from app.models.song import Song
from app.models.user import User
from app.schemas.analytics import MetricImportJobResponse, RevenueReportResponse, RoyaltyCalculationResponse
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


def _serialize_royalty_calculation(db: Session, calculation: RoyaltyCalculation) -> dict:
    report = db.get(RevenueReport, calculation.report_id)
    platform = db.get(Platform, report.platform_id)
    rows = db.scalars(
        select(RoyaltyCalculationItem)
        .where(RoyaltyCalculationItem.calculation_id == calculation.id)
        .order_by(RoyaltyCalculationItem.metric_date, RoyaltyCalculationItem.id)
    ).all()
    totals = {}
    for row in rows:
        bucket = totals.setdefault(row.currency, {
            "currency": row.currency,
            "streams": 0,
            "gross_revenue": Decimal("0.000000"),
            "commission_amount": Decimal("0.000000"),
            "artist_share_amount": Decimal("0.000000"),
        })
        bucket["streams"] += row.streams
        bucket["gross_revenue"] += row.gross_revenue
        bucket["commission_amount"] += row.commission_amount
        bucket["artist_share_amount"] += row.artist_share_amount
    item_payloads = []
    for row in rows:
        split_rows = db.scalars(
            select(RoyaltyCalculationSplit)
            .where(RoyaltyCalculationSplit.calculation_item_id == row.id)
            .order_by(RoyaltyCalculationSplit.id)
        ).all()
        split_total = sum((Decimal(split.amount) for split in split_rows), Decimal("0.000000"))
        item_payloads.append({
            "id": row.id,
            "song_id": row.song_id,
            "metric_date": row.metric_date,
            "streams": row.streams,
            "gross_revenue": str(row.gross_revenue),
            "commission_amount": str(row.commission_amount),
            "artist_share_amount": str(row.artist_share_amount),
            "catalog_owner_amount": str(max(Decimal("0.000000"), Decimal(row.artist_share_amount) - split_total).quantize(Decimal("0.000001"))),
            "currency": row.currency,
            "splits": [{
                "beneficiary_name": split.beneficiary_name,
                "role": split.role,
                "share_bps": split.share_bps,
                "share_percent": f"{split.share_bps / 100:.2f}",
                "amount": str(split.amount),
                "currency": split.currency,
            } for split in split_rows],
        })
    return {
        "id": calculation.id,
        "report_id": report.id,
        "platform_code": platform.code,
        "platform_name": platform.name,
        "period_start": report.period_start,
        "period_end": report.period_end,
        "commission_rate_bps": calculation.commission_rate_bps,
        "status": calculation.status,
        "created_at": calculation.created_at,
        "totals_by_currency": [
            {
                **bucket,
                "gross_revenue": str(bucket["gross_revenue"].quantize(Decimal("0.000001"))),
                "commission_amount": str(bucket["commission_amount"].quantize(Decimal("0.000001"))),
                "artist_share_amount": str(bucket["artist_share_amount"].quantize(Decimal("0.000001"))),
            }
            for _currency, bucket in sorted(totals.items())
        ],
        "items": item_payloads,
    }


@router.get("/reports", response_model=list[RevenueReportResponse])
def list_revenue_reports(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.execute(
        select(RevenueReport, Platform, RoyaltyCalculation)
        .join(Platform, RevenueReport.platform_id == Platform.id)
        .outerjoin(RoyaltyCalculation, RoyaltyCalculation.report_id == RevenueReport.id)
        .where(RevenueReport.user_id == user.id)
        .order_by(RevenueReport.created_at.desc())
    ).all()
    return [
        {
            "id": report.id,
            "platform_code": platform.code,
            "platform_name": platform.name,
            "period_start": report.period_start,
            "period_end": report.period_end,
            "status": report.status,
            "created_at": report.created_at,
            "royalty_calculation_id": calculation.id if calculation else None,
            "royalty_status": calculation.status if calculation else None,
            "commission_rate_bps": calculation.commission_rate_bps if calculation else None,
        }
        for report, platform, calculation in rows
    ]


@router.post("/reports/{report_id}/calculate-royalties", response_model=RoyaltyCalculationResponse)
def calculate_report_royalties(report_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    report = db.scalar(
        select(RevenueReport).where(RevenueReport.id == report_id, RevenueReport.user_id == user.id)
    )
    if not report:
        raise HTTPException(status_code=404, detail="Gelir raporu bulunamadı.")

    existing = db.scalar(
        select(RoyaltyCalculation).where(
            RoyaltyCalculation.report_id == report.id,
            RoyaltyCalculation.user_id == user.id,
        )
    )
    if existing:
        return _serialize_royalty_calculation(db, existing)

    report_items = db.scalars(
        select(RevenueReportItem)
        .where(RevenueReportItem.report_id == report.id)
        .order_by(RevenueReportItem.id)
    ).all()
    if not report_items:
        raise HTTPException(status_code=422, detail="Hesaplama için geçerli rapor satırı bulunamadı.")

    rate_bps = settings.royalty_commission_rate_bps
    if not 0 <= rate_bps <= 10000:
        raise HTTPException(status_code=503, detail="Komisyon oranı yapılandırması geçersiz.")

    calculation = RoyaltyCalculation(
        user_id=user.id,
        report_id=report.id,
        commission_rate_bps=rate_bps,
        status="estimate",
    )
    db.add(calculation)
    db.flush()

    rate = Decimal(rate_bps) / Decimal(10000)
    for item in report_items:
        gross = Decimal(item.gross_revenue)
        commission = (gross * rate).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
        artist_share = gross - commission
        calculation_item = RoyaltyCalculationItem(
            calculation_id=calculation.id,
            report_item_id=item.id,
            song_id=item.song_id,
            metric_date=item.metric_date,
            streams=item.streams,
            gross_revenue=gross,
            commission_amount=commission,
            artist_share_amount=artist_share,
            currency=item.currency,
        )
        db.add(calculation_item)
        db.flush()
        splits = db.scalars(
            select(SongRoyaltySplit)
            .where(SongRoyaltySplit.song_id == item.song_id)
            .order_by(SongRoyaltySplit.id)
        ).all()
        remaining_share = artist_share
        for split in splits:
            split_amount = (artist_share * Decimal(split.share_bps) / Decimal(10000)).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
            split_amount = min(split_amount, remaining_share)
            remaining_share -= split_amount
            db.add(RoyaltyCalculationSplit(
                calculation_item_id=calculation_item.id,
                beneficiary_name=split.beneficiary_name,
                role=split.role,
                share_bps=split.share_bps,
                amount=split_amount,
                currency=item.currency,
            ))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.scalar(
            select(RoyaltyCalculation).where(
                RoyaltyCalculation.report_id == report.id,
                RoyaltyCalculation.user_id == user.id,
            )
        )
        if existing:
            return _serialize_royalty_calculation(db, existing)
        raise
    db.refresh(calculation)
    return _serialize_royalty_calculation(db, calculation)


@router.get("/royalties", response_model=list[RoyaltyCalculationResponse])
def list_royalty_calculations(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    calculations = db.scalars(
        select(RoyaltyCalculation)
        .where(RoyaltyCalculation.user_id == user.id)
        .order_by(RoyaltyCalculation.created_at.desc())
    ).all()
    return [_serialize_royalty_calculation(db, calculation) for calculation in calculations]


@router.get("/royalties/{calculation_id}/statement.csv")
def export_royalty_statement(calculation_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Download an owner-scoped CSV statement for an estimated royalty calculation."""
    calculation = db.scalar(select(RoyaltyCalculation).where(RoyaltyCalculation.id == calculation_id, RoyaltyCalculation.user_id == user.id))
    if not calculation:
        raise HTTPException(status_code=404, detail="Hakediş hesaplaması bulunamadı.")
    report = db.get(RevenueReport, calculation.report_id)
    platform = db.get(Platform, report.platform_id) if report else None
    if not report or not platform or report.user_id != user.id:
        raise HTTPException(status_code=404, detail="Gelir raporu bulunamadı.")
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["Rapor türü", "Platform", "Dönem başlangıcı", "Dönem bitişi", "Şarkı", "ISRC", "Tarih", "Dinlenme", "Brüt gelir", "Komisyon", "Sanatçı payı", "Alıcı", "Rol", "Pay (%)", "Tahmini tutar", "Para birimi"])
    writer.writerow(["TAHMİNİ - ÖDEME BELGESİ DEĞİLDİR", platform.name, report.period_start.isoformat(), report.period_end.isoformat(), "", "", "", "", "", "", "", "", "", "", "", ""])
    items = db.execute(select(RoyaltyCalculationItem, Song).join(Song, RoyaltyCalculationItem.song_id == Song.id).where(RoyaltyCalculationItem.calculation_id == calculation.id).order_by(RoyaltyCalculationItem.metric_date, RoyaltyCalculationItem.id)).all()
    for item, song in items:
        splits = db.scalars(select(RoyaltyCalculationSplit).where(RoyaltyCalculationSplit.calculation_item_id == item.id).order_by(RoyaltyCalculationSplit.id)).all()
        allocated = Decimal("0.000000")
        common = [platform.name, report.period_start.isoformat(), report.period_end.isoformat(), song.title, song.isrc or "", item.metric_date.isoformat(), item.streams, str(item.gross_revenue), str(item.commission_amount), str(item.artist_share_amount)]
        for split in splits:
            allocated += Decimal(split.amount)
            name = split.beneficiary_name
            if name[:1] in ("=", "+", "-", "@"):
                name = "'" + name
            writer.writerow(["TAHMİNİ", *common, name, split.role, f"{split.share_bps / 100:.2f}", str(split.amount), split.currency])
        owner_amount = max(Decimal("0.000000"), Decimal(item.artist_share_amount) - allocated).quantize(Decimal("0.000001"))
        writer.writerow(["TAHMİNİ", *common, "Katalog sahibi bakiyesi", "catalog_owner", "", str(owner_amount), item.currency])
    filename = f"noktasiz-royalty-statement-{calculation.id}.csv"
    return StreamingResponse(iter([output.getvalue()]), media_type="text/csv; charset=utf-8", headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@router.get("/royalties/{calculation_id}", response_model=RoyaltyCalculationResponse)
def get_royalty_calculation(calculation_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    calculation = db.scalar(
        select(RoyaltyCalculation).where(
            RoyaltyCalculation.id == calculation_id,
            RoyaltyCalculation.user_id == user.id,
        )
    )
    if not calculation:
        raise HTTPException(status_code=404, detail="Hakediş hesaplaması bulunamadı.")
    return _serialize_royalty_calculation(db, calculation)
