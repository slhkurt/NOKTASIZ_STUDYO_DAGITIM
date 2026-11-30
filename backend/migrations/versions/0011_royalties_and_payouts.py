"""Add commission rules, royalty ledger and payout records.

Revision ID: 0011_royalties_and_payouts
"""
from alembic import op
import sqlalchemy as sa

revision = "0011_royalties_and_payouts"
down_revision = "0010_smart_links"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table(
        "commission_rules",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("rate", sa.Numeric(7, 6), nullable=False),
        sa.Column("effective_from", sa.Date(), nullable=False),
        sa.Column("effective_to", sa.Date(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "royalty_statements",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("artist_id", sa.Integer(), sa.ForeignKey("artists.id", ondelete="CASCADE"), nullable=False),
        sa.Column("period_start", sa.Date(), nullable=False),
        sa.Column("period_end", sa.Date(), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("gross_revenue", sa.Numeric(18, 6), nullable=False),
        sa.Column("partner_deductions", sa.Numeric(18, 6), nullable=False),
        sa.Column("taxes", sa.Numeric(18, 6), nullable=False),
        sa.Column("distributable_net", sa.Numeric(18, 6), nullable=False),
        sa.Column("commission_rate", sa.Numeric(7, 6), nullable=False),
        sa.Column("commission_amount", sa.Numeric(18, 6), nullable=False),
        sa.Column("artist_share", sa.Numeric(18, 6), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="pending_approval"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("approved_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.UniqueConstraint("user_id", "artist_id", "period_start", "period_end", "currency", name="uq_royalty_statement_period"),
    )
    op.create_index("ix_royalty_statements_user_id", "royalty_statements", ["user_id"])
    op.create_index("ix_royalty_statements_status", "royalty_statements", ["status"])
    op.create_table(
        "royalty_ledger",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("statement_id", sa.Integer(), sa.ForeignKey("royalty_statements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("report_item_id", sa.Integer(), sa.ForeignKey("revenue_report_items.id"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("artist_id", sa.Integer(), sa.ForeignKey("artists.id", ondelete="CASCADE"), nullable=False),
        sa.Column("song_id", sa.Integer(), sa.ForeignKey("songs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("platform_id", sa.Integer(), sa.ForeignKey("platforms.id"), nullable=False),
        sa.Column("metric_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("gross_revenue", sa.Numeric(18, 6), nullable=False),
        sa.Column("partner_deductions", sa.Numeric(18, 6), nullable=False),
        sa.Column("taxes", sa.Numeric(18, 6), nullable=False),
        sa.Column("distributable_net", sa.Numeric(18, 6), nullable=False),
        sa.Column("commission_rate", sa.Numeric(7, 6), nullable=False),
        sa.Column("commission_amount", sa.Numeric(18, 6), nullable=False),
        sa.Column("artist_share", sa.Numeric(18, 6), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("report_item_id", name="uq_royalty_ledger_report_item"),
    )
    op.create_index("ix_royalty_ledger_statement_id", "royalty_ledger", ["statement_id"])
    op.create_index("ix_royalty_ledger_user_id", "royalty_ledger", ["user_id"])
    op.create_table(
        "bank_accounts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("account_holder", sa.String(length=160), nullable=False),
        sa.Column("bank_name", sa.String(length=120), nullable=True),
        sa.Column("iban_ciphertext", sa.Text(), nullable=False),
        sa.Column("iban_last4", sa.String(length=4), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_bank_accounts_user_id", "bank_accounts", ["user_id"])
    op.create_table(
        "payout_requests",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("artist_id", sa.Integer(), sa.ForeignKey("artists.id", ondelete="CASCADE"), nullable=False),
        sa.Column("bank_account_id", sa.Integer(), sa.ForeignKey("bank_accounts.id"), nullable=False),
        sa.Column("amount", sa.Numeric(18, 6), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="pending"),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reviewed_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
    )
    op.create_index("ix_payout_requests_user_id", "payout_requests", ["user_id"])
    op.create_index("ix_payout_requests_status", "payout_requests", ["status"])
    op.create_table(
        "payout_transactions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("payout_request_id", sa.Integer(), sa.ForeignKey("payout_requests.id", ondelete="CASCADE"), nullable=False),
        sa.Column("amount", sa.Numeric(18, 6), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("external_reference", sa.String(length=160), nullable=False),
        sa.Column("receipt_url", sa.String(length=1000), nullable=True),
        sa.Column("processed_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("payout_request_id", name="uq_payout_transaction_request"),
    )

def downgrade() -> None:
    op.drop_table("payout_transactions")
    op.drop_index("ix_payout_requests_status", table_name="payout_requests")
    op.drop_index("ix_payout_requests_user_id", table_name="payout_requests")
    op.drop_table("payout_requests")
    op.drop_index("ix_bank_accounts_user_id", table_name="bank_accounts")
    op.drop_table("bank_accounts")
    op.drop_index("ix_royalty_ledger_user_id", table_name="royalty_ledger")
    op.drop_index("ix_royalty_ledger_statement_id", table_name="royalty_ledger")
    op.drop_table("royalty_ledger")
    op.drop_index("ix_royalty_statements_status", table_name="royalty_statements")
    op.drop_index("ix_royalty_statements_user_id", table_name="royalty_statements")
    op.drop_table("royalty_statements")
    op.drop_table("commission_rules")
