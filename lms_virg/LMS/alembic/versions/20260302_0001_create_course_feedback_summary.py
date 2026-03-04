"""create course_feedback_summary table

Revision ID: 20260302_0001
Revises:
Create Date: 2026-03-02 00:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "20260302_0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "course_feedback_summary",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("course_id", sa.String(length=100), nullable=False),
        sa.Column("total_responses", sa.Integer(), nullable=False),
        sa.Column("average_rating", sa.Float(), nullable=False),
        sa.Column("sentiment", sa.String(length=50), nullable=False),
        sa.Column("executive_summary", sa.Text(), nullable=False),
        sa.Column("strengths", sa.JSON(), nullable=False),
        sa.Column("improvements", sa.JSON(), nullable=False),
        sa.Column("themes", sa.JSON(), nullable=False),
        sa.Column("model_version", sa.String(length=50), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_course_feedback_summary_course_id",
        "course_feedback_summary",
        ["course_id"],
        unique=False,
    )
    op.create_index(
        "ix_course_feedback_summary_created_at",
        "course_feedback_summary",
        ["created_at"],
        unique=False,
    )
    op.create_index(
        "ix_course_feedback_summary_course_id_created_at",
        "course_feedback_summary",
        ["course_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_course_feedback_summary_course_id_created_at", table_name="course_feedback_summary")
    op.drop_index("ix_course_feedback_summary_created_at", table_name="course_feedback_summary")
    op.drop_index("ix_course_feedback_summary_course_id", table_name="course_feedback_summary")
    op.drop_table("course_feedback_summary")
