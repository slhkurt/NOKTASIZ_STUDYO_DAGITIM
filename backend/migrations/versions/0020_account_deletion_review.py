"""Add administrator review metadata and append-only account deletion events.

Revision ID: 0020_account_deletion_review
"""
from alembic import op
import sqlalchemy as sa

revision = "0020_account_deletion_review"
down_revision = "0019_account_lifecycle"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("account_deletion_requests", "status", existing_type=sa.String(length=24), type_=sa.String(length=40), existing_nullable=False)
    op.add_column("account_deletion_requests", sa.Column("reviewed_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=True))
    op.add_column("account_deletion_requests", sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True))
    op.create_table(
        "account_deletion_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("request_id", sa.Integer(), sa.ForeignKey("account_deletion_requests.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("actor_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("event_type", sa.String(length=40), nullable=False),
        sa.Column("previous_status", sa.String(length=40), nullable=True),
        sa.Column("new_status", sa.String(length=40), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_account_deletion_events_request_id", "account_deletion_events", ["request_id"])
    op.create_index("ix_account_deletion_events_actor_user_id", "account_deletion_events", ["actor_user_id"])


def downgrade() -> None:
    op.drop_index("ix_account_deletion_events_actor_user_id", table_name="account_deletion_events")
    op.drop_index("ix_account_deletion_events_request_id", table_name="account_deletion_events")
    op.drop_table("account_deletion_events")
    op.drop_column("account_deletion_requests", "reviewed_at")
    op.drop_column("account_deletion_requests", "reviewed_by")
    op.alter_column("account_deletion_requests", "status", existing_type=sa.String(length=40), type_=sa.String(length=24), existing_nullable=False)
