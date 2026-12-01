"""Add email-change token values and account deletion requests.

Revision ID: 0019_account_lifecycle
"""
from alembic import op
import sqlalchemy as sa

revision = "0019_account_lifecycle"
down_revision = "0018_royalty_agreement_versions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("email_action_tokens", sa.Column("action_value", sa.String(length=320), nullable=True))
    op.create_table(
        "account_deletion_requests",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="pending_review"),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_account_deletion_requests_user_id", "account_deletion_requests", ["user_id"])
    op.create_index("ix_account_deletion_requests_status", "account_deletion_requests", ["status"])


def downgrade() -> None:
    op.drop_index("ix_account_deletion_requests_status", table_name="account_deletion_requests")
    op.drop_index("ix_account_deletion_requests_user_id", table_name="account_deletion_requests")
    op.drop_table("account_deletion_requests")
    op.drop_column("email_action_tokens", "action_value")
