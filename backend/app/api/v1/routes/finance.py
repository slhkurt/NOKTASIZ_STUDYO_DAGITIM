from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
import re
from cryptography.fernet import Fernet, InvalidToken
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core.config import settings
from app.database.session import get_db
from app.models.artist import Artist
from app.models.bank_account import BankAccount
from app.models.commission_rule import CommissionRule
from app.models.payout_request import PayoutRequest
from app.models.payout_transaction import PayoutTransaction
from app.models.platform import Platform
from app.models.revenue_report import RevenueReport
from app.models.revenue_report_item import RevenueReportItem
from app.models.royalty_ledger import RoyaltyLedger
from app.models.royalty_statement import RoyaltyStatement
from app.models.song import Song
from app.models.user import User
from app.schemas.finance import BankAccountCreate, CommissionRuleCreate, PayoutMarkPaid, PayoutReject, PayoutRequestCreate, StatementCreate

router = APIRouter()
Q6 = Decimal("0.000001")
RESERVED_PAYOUT_STATES = ("pending", "approved", "paid")

def require_admin(user: User):
    if user.role not in {"admin", "super_admin"}:
        raise HTTPException(status_code=403, detail="Bu işlem için yönetici yetkisi gerekiyor.")
    return user

def fernet():
    if not settings.bank_data_encryption_key:
        raise HTTPException(status_code=503, detail="Banka bilgisi şifreleme anahtarı yapılandırılmamış.")
    try:
        return Fernet(settings.bank_data_encryption_key.encode())
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Banka bilgisi şifreleme anahtarı geçersiz.") from exc

def normalize_iban(value: str) -> str:
    iban = re.sub(r"\s+", "", value).upper()
    if not re.fullmatch(r"[A-Z]{2}[0-9]{2}[A-Z0-9]{11,30}", iban):
        raise HTTPException(status_code=422, detail="IBAN biçimi geçersiz.")
    rearranged = iban[4:] + iban[:4]
    numeric = "".join(str(ord(char) - 55) if char.isalpha() else char for char in rearranged)
    remainder = 0
    for digit in numeric:
        remainder = (remainder * 10 + int(digit)) % 97
    if remainder != 1:
        raise HTTPException(status_code=422, detail="IBAN kontrol basamağı doğrulanamadı.")
    return iban

def available_balance(db: Session, user_id: int, artist_id: int, currency: str) -> Decimal:
    approved = db.scalar(select(func.coalesce(func.sum(RoyaltyStatement.artist_share), 0)).where(
        RoyaltyStatement.user_id == user_id, RoyaltyStatement.artist_id == artist_id,
        RoyaltyStatement.currency == currency, RoyaltyStatement.status == "approved"
    )) or Decimal("0")
    reserved = db.scalar(select(func.coalesce(func.sum(PayoutRequest.amount), 0)).where(
        PayoutRequest.user_id == user_id, PayoutRequest.artist_id == artist_id,
        PayoutRequest.currency == currency, PayoutRequest.status.in_(RESERVED_PAYOUT_STATES)
    )) or Decimal("0")
    return Decimal(approved) - Decimal(reserved)

def serialize_bank(account: BankAccount):
    return {"id": account.id, "account_holder": account.account_holder, "bank_name": account.bank_name, "iban_masked": "•••• •••• •••• " + account.iban_last4, "is_active": account.is_active, "created_at": account.created_at}

@router.get("/royalties/statements")
def list_royalty_statements(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    statements = db.scalars(select(RoyaltyStatement).where(RoyaltyStatement.user_id == user.id).order_by(RoyaltyStatement.period_end.desc())).all()
    return statements

@router.get("/royalties/ledger")
def list_royalty_ledger(artist_id: int | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    query = select(RoyaltyLedger).where(RoyaltyLedger.user_id == user.id)
    if artist_id is not None:
        query = query.where(RoyaltyLedger.artist_id == artist_id)
    return list(db.scalars(query.order_by(RoyaltyLedger.metric_date.desc(), RoyaltyLedger.id.desc())))

@router.post("/payouts/bank-accounts", status_code=status.HTTP_201_CREATED)
def create_bank_account(payload: BankAccountCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    iban = normalize_iban(payload.iban)
    encrypted = fernet().encrypt(iban.encode()).decode()
    account = BankAccount(user_id=user.id, account_holder=payload.account_holder.strip(), bank_name=payload.bank_name, iban_ciphertext=encrypted, iban_last4=iban[-4:], is_active=True)
    db.add(account)
    db.commit()
    db.refresh(account)
    return serialize_bank(account)

@router.get("/payouts/bank-accounts")
def list_bank_accounts(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    accounts = db.scalars(select(BankAccount).where(BankAccount.user_id == user.id, BankAccount.is_active.is_(True)).order_by(BankAccount.created_at.desc())).all()
    return [serialize_bank(account) for account in accounts]

@router.get("/payouts/balance")
def get_payout_balance(artist_id: int, currency: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    artist = db.scalar(select(Artist).where(Artist.id == artist_id, Artist.user_id == user.id))
    if not artist:
        raise HTTPException(status_code=404, detail="Sanatçı profili bulunamadı.")
    code = currency.upper()
    return {"artist_id": artist_id, "currency": code, "available_balance": str(available_balance(db, user.id, artist_id, code))}

@router.post("/payouts/requests", status_code=status.HTTP_201_CREATED)
def create_payout_request(payload: PayoutRequestCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    artist = db.scalar(select(Artist).where(Artist.id == payload.artist_id, Artist.user_id == user.id))
    if not artist:
        raise HTTPException(status_code=404, detail="Sanatçı profili bulunamadı.")
    account = db.scalar(select(BankAccount).where(BankAccount.id == payload.bank_account_id, BankAccount.user_id == user.id, BankAccount.is_active.is_(True)))
    if not account:
        raise HTTPException(status_code=404, detail="Aktif banka hesabı bulunamadı.")
    currency = payload.currency.upper()
    available = available_balance(db, user.id, artist.id, currency)
    amount = payload.amount.quantize(Q6, rounding=ROUND_HALF_UP)
    if amount > available:
        raise HTTPException(status_code=422, detail={"message": "Ödeme talebi kullanılabilir bakiyeyi aşıyor.", "available_balance": str(available), "currency": currency})
    request = PayoutRequest(user_id=user.id, artist_id=artist.id, bank_account_id=account.id, amount=amount, currency=currency, status="pending")
    db.add(request)
    db.commit()
    db.refresh(request)
    return {"id": request.id, "artist_id": request.artist_id, "bank_account_id": request.bank_account_id, "amount": str(request.amount), "currency": request.currency, "status": request.status, "requested_at": request.requested_at}

@router.get("/payouts/requests")
def list_payout_requests(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    requests = db.scalars(select(PayoutRequest).where(PayoutRequest.user_id == user.id).order_by(PayoutRequest.requested_at.desc())).all()
    return [{"id": item.id, "artist_id": item.artist_id, "bank_account_id": item.bank_account_id, "amount": str(item.amount), "currency": item.currency, "status": item.status, "rejection_reason": item.rejection_reason, "requested_at": item.requested_at, "reviewed_at": item.reviewed_at} for item in requests]

@router.post("/admin/commission-rules", status_code=status.HTTP_201_CREATED)
def create_commission_rule(payload: CommissionRuleCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    require_admin(user)
    if payload.effective_to and payload.effective_to < payload.effective_from:
        raise HTTPException(status_code=422, detail="Komisyon bitiş tarihi başlangıç tarihinden önce olamaz.")
    overlap = db.scalar(select(CommissionRule).where(CommissionRule.is_active.is_(True), CommissionRule.effective_from <= (payload.effective_to or date.max), ((CommissionRule.effective_to.is_(None)) | (CommissionRule.effective_to >= payload.effective_from))))
    if overlap:
        raise HTTPException(status_code=409, detail="Bu tarih aralığında etkin bir komisyon kuralı zaten bulunuyor.")
    rule = CommissionRule(rate=payload.rate, effective_from=payload.effective_from, effective_to=payload.effective_to, is_active=True, created_by=user.id)
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return {"id": rule.id, "rate": str(rule.rate), "effective_from": rule.effective_from, "effective_to": rule.effective_to, "is_active": rule.is_active}

@router.get("/admin/commission-rules")
def list_commission_rules(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    require_admin(user)
    rules = db.scalars(select(CommissionRule).order_by(CommissionRule.effective_from.desc())).all()
    return [{"id": rule.id, "rate": str(rule.rate), "effective_from": rule.effective_from, "effective_to": rule.effective_to, "is_active": rule.is_active} for rule in rules]

@router.post("/admin/royalties/statements", status_code=status.HTTP_201_CREATED)
def create_royalty_statement(payload: StatementCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    require_admin(user)
    if payload.period_end < payload.period_start:
        raise HTTPException(status_code=422, detail="Rapor bitiş tarihi başlangıç tarihinden önce olamaz.")
    artist = db.scalar(select(Artist).where(Artist.id == payload.artist_id, Artist.user_id == payload.user_id))
    if not artist:
        raise HTTPException(status_code=404, detail="Kullanıcıya ait sanatçı profili bulunamadı.")
    currency = payload.currency.upper()
    rule = db.scalar(select(CommissionRule).where(CommissionRule.is_active.is_(True), CommissionRule.effective_from <= payload.period_end, ((CommissionRule.effective_to.is_(None)) | (CommissionRule.effective_to >= payload.period_end))).order_by(CommissionRule.effective_from.desc()))
    if not rule:
        raise HTTPException(status_code=409, detail="Bu rapor dönemi için etkin komisyon kuralı tanımlanmamış.")
    rows = db.execute(
        select(RevenueReportItem, RevenueReport.platform_id)
        .join(RevenueReport, RevenueReportItem.report_id == RevenueReport.id)
        .join(Song, RevenueReportItem.song_id == Song.id)
        .where(RevenueReport.user_id == payload.user_id, Song.artist_id == payload.artist_id,
               RevenueReportItem.metric_date >= payload.period_start, RevenueReportItem.metric_date <= payload.period_end,
               RevenueReportItem.currency == currency)
        .order_by(RevenueReportItem.id)
    ).all()
    if not rows:
        raise HTTPException(status_code=404, detail="Seçilen dönem ve para birimi için gelir raporu bulunamadı.")
    item_ids = [item.id for item, _platform_id in rows]
    already_ledgered = db.scalar(select(RoyaltyLedger.id).where(RoyaltyLedger.report_item_id.in_(item_ids)).limit(1))
    if already_ledgered:
        raise HTTPException(status_code=409, detail="Seçilen rapor satırlarından bazıları daha önce hakediş defterine işlendi.")
    gross = sum((Decimal(item.gross_revenue) for item, _platform_id in rows), Decimal("0")).quantize(Q6)
    deductions = payload.partner_deductions.quantize(Q6, rounding=ROUND_HALF_UP)
    taxes = payload.taxes.quantize(Q6, rounding=ROUND_HALF_UP)
    if deductions + taxes > gross:
        raise HTTPException(status_code=422, detail="Dağıtım ortağı kesintileri ve vergiler brüt geliri aşamaz.")
    net = gross - deductions - taxes
    statement = RoyaltyStatement(user_id=payload.user_id, artist_id=artist.id, period_start=payload.period_start, period_end=payload.period_end, currency=currency, gross_revenue=gross, partner_deductions=deductions, taxes=taxes, distributable_net=net, commission_rate=rule.rate, commission_amount=Decimal("0"), artist_share=Decimal("0"), status="pending_approval")
    db.add(statement)
    db.flush()
    total_commission = Decimal("0")
    total_artist_share = Decimal("0")
    remaining_deductions = deductions
    remaining_taxes = taxes
    for index, (item, platform_id) in enumerate(rows):
        line_gross = Decimal(item.gross_revenue).quantize(Q6)
        if index == len(rows) - 1:
            line_deduction = remaining_deductions
            line_tax = remaining_taxes
        else:
            line_deduction = (deductions * line_gross / gross).quantize(Q6, rounding=ROUND_HALF_UP) if gross else Decimal("0")
            line_tax = (taxes * line_gross / gross).quantize(Q6, rounding=ROUND_HALF_UP) if gross else Decimal("0")
            remaining_deductions -= line_deduction
            remaining_taxes -= line_tax
        line_net = line_gross - line_deduction - line_tax
        line_commission = (line_net * Decimal(rule.rate)).quantize(Q6, rounding=ROUND_HALF_UP)
        line_artist = line_net - line_commission
        total_commission += line_commission
        total_artist_share += line_artist
        db.add(RoyaltyLedger(statement_id=statement.id, report_item_id=item.id, user_id=payload.user_id, artist_id=artist.id, song_id=item.song_id, platform_id=platform_id, metric_date=item.metric_date, currency=currency, gross_revenue=line_gross, partner_deductions=line_deduction, taxes=line_tax, distributable_net=line_net, commission_rate=rule.rate, commission_amount=line_commission, artist_share=line_artist))
    statement.commission_amount = total_commission
    statement.artist_share = total_artist_share
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Bu dönem için hakediş kaydı zaten oluşturulmuş veya rapor satırları başka bir kayda işlenmiş.") from exc
    db.refresh(statement)
    return statement

@router.get("/admin/royalties/statements")
def admin_list_statements(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    require_admin(user)
    return list(db.scalars(select(RoyaltyStatement).order_by(RoyaltyStatement.period_end.desc())))

@router.post("/admin/royalties/statements/{statement_id}/approve")
def approve_royalty_statement(statement_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    require_admin(user)
    statement = db.get(RoyaltyStatement, statement_id)
    if not statement:
        raise HTTPException(status_code=404, detail="Hakediş kaydı bulunamadı.")
    if statement.status != "pending_approval":
        raise HTTPException(status_code=409, detail="Yalnızca onay bekleyen hakedişler onaylanabilir.")
    statement.status = "approved"
    statement.approved_at = datetime.now(timezone.utc)
    statement.approved_by = user.id
    db.commit()
    db.refresh(statement)
    return statement

@router.get("/admin/payouts/requests")
def admin_list_payouts(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    require_admin(user)
    requests = db.scalars(select(PayoutRequest).order_by(PayoutRequest.requested_at.desc())).all()
    return [{"id": item.id, "user_id": item.user_id, "artist_id": item.artist_id, "bank_account_id": item.bank_account_id, "amount": str(item.amount), "currency": item.currency, "status": item.status, "requested_at": item.requested_at} for item in requests]

@router.post("/admin/payouts/requests/{request_id}/approve")
def approve_payout_request(request_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    require_admin(user)
    payout = db.get(PayoutRequest, request_id)
    if not payout:
        raise HTTPException(status_code=404, detail="Ödeme talebi bulunamadı.")
    if payout.status != "pending":
        raise HTTPException(status_code=409, detail="Yalnızca bekleyen ödeme talepleri onaylanabilir.")
    payout.status = "approved"
    payout.reviewed_at = datetime.now(timezone.utc)
    payout.reviewed_by = user.id
    db.commit()
    return {"id": payout.id, "status": payout.status}

@router.post("/admin/payouts/requests/{request_id}/reject")
def reject_payout_request(request_id: int, payload: PayoutReject, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    require_admin(user)
    payout = db.get(PayoutRequest, request_id)
    if not payout:
        raise HTTPException(status_code=404, detail="Ödeme talebi bulunamadı.")
    if payout.status not in {"pending", "approved"}:
        raise HTTPException(status_code=409, detail="Bu ödeme talebi reddedilemez.")
    payout.status = "rejected"
    payout.rejection_reason = payload.reason
    payout.reviewed_at = datetime.now(timezone.utc)
    payout.reviewed_by = user.id
    db.commit()
    return {"id": payout.id, "status": payout.status, "rejection_reason": payout.rejection_reason}

@router.post("/admin/payouts/requests/{request_id}/mark-paid")
def mark_payout_paid(request_id: int, payload: PayoutMarkPaid, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    require_admin(user)
    payout = db.get(PayoutRequest, request_id)
    if not payout:
        raise HTTPException(status_code=404, detail="Ödeme talebi bulunamadı.")
    if payout.status != "approved":
        raise HTTPException(status_code=409, detail="Yalnızca onaylanmış ödeme talepleri ödendi olarak işaretlenebilir.")
    transaction = PayoutTransaction(payout_request_id=payout.id, amount=payout.amount, currency=payout.currency, status="paid", external_reference=payload.external_reference, receipt_url=str(payload.receipt_url) if payload.receipt_url else None, processed_by=user.id)
    payout.status = "paid"
    db.add(transaction)
    db.commit()
    return {"payout_request_id": payout.id, "status": "paid", "external_reference": payload.external_reference, "message": "Manuel ödeme kaydı oluşturuldu. Banka transferi bu uygulama tarafından gerçekleştirilmedi."}
