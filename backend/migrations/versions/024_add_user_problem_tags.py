"""Add user problem tags

Revision ID: 024
Revises: 023
Create Date: 2026-12-21

"""
from alembic import op
import sqlalchemy as sa


revision = "024"
down_revision = "023"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "user_problem_tags",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "user_id",
            sa.String(36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "problem_id",
            sa.String(36),
            sa.ForeignKey("problems.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("tag", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.UniqueConstraint("user_id", "problem_id", "tag", name="uix_user_problem_tags"),
    )
    op.create_index("ix_user_problem_tags_user_id", "user_problem_tags", ["user_id"])
    op.create_index("ix_user_problem_tags_problem_id", "user_problem_tags", ["problem_id"])
    op.create_index("ix_user_problem_tags_tag", "user_problem_tags", ["tag"])


def downgrade():
    op.drop_index("ix_user_problem_tags_tag", table_name="user_problem_tags")
    op.drop_index("ix_user_problem_tags_problem_id", table_name="user_problem_tags")
    op.drop_index("ix_user_problem_tags_user_id", table_name="user_problem_tags")
    op.drop_table("user_problem_tags")
