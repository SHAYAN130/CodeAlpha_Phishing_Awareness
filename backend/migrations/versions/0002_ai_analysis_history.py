"""Add AI analysis history."""

from alembic import op
import sqlalchemy as sa

revision = "0002_ai_analysis_history"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "ai_analysis_history" in inspector.get_table_names():
        return
    op.create_table(
        "ai_analysis_history",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.String(length=36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("sender", sa.String(length=320), nullable=False, server_default=""),
        sa.Column("subject", sa.String(length=500), nullable=False, server_default=""),
        sa.Column("risk_score", sa.Integer(), nullable=False),
        sa.Column("classification", sa.String(length=20), nullable=False),
        sa.Column("warning_signs", sa.JSON(), nullable=False),
        sa.Column("analysis_source", sa.String(length=40), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_ai_history_user_created", "ai_analysis_history", ["user_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_ai_history_user_created", table_name="ai_analysis_history")
    op.drop_table("ai_analysis_history")
