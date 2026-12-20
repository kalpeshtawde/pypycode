"""Add algorithm library tables

Revision ID: 021
Revises: 020
Create Date: 2026-12-19

"""
from alembic import op
import sqlalchemy as sa


revision = "021"
down_revision = "020"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "algorithm_categories",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("slug", sa.String(64), nullable=False, unique=True),
        sa.Column("title", sa.String(128), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
    )

    op.create_table(
        "algorithms",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "category_id",
            sa.String(36),
            sa.ForeignKey("algorithm_categories.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("slug", sa.String(128), nullable=False, unique=True),
        sa.Column("name", sa.String(128), nullable=False),
        sa.Column("tagline", sa.String(512), nullable=False),
        sa.Column("definition", sa.Text(), nullable=False),
        sa.Column("video_url", sa.String(512), nullable=True),
        sa.Column("video_title", sa.String(256), nullable=True),
        sa.Column("python_example", sa.Text(), nullable=False),
        sa.Column("when_to_use", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("when_not_to_use", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("interview_note", sa.Text(), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_published", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_algorithms_category_id", "algorithms", ["category_id"])

    op.create_table(
        "algorithm_steps",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "algorithm_id",
            sa.String(36),
            sa.ForeignKey("algorithms.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("detail", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.UniqueConstraint("algorithm_id", "position", name="uix_algorithm_steps_position"),
    )
    op.create_index("ix_algorithm_steps_algorithm_id", "algorithm_steps", ["algorithm_id"])

    op.create_table(
        "algorithm_diagrams",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "algorithm_id",
            sa.String(36),
            sa.ForeignKey("algorithms.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("caption", sa.Text(), nullable=True),
        sa.Column("html", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.UniqueConstraint("algorithm_id", "position", name="uix_algorithm_diagrams_position"),
    )
    op.create_index("ix_algorithm_diagrams_algorithm_id", "algorithm_diagrams", ["algorithm_id"])

    op.create_table(
        "algorithm_complexities",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "algorithm_id",
            sa.String(36),
            sa.ForeignKey("algorithms.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("label", sa.String(64), nullable=False),
        sa.Column("value", sa.String(64), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("tone", sa.String(16), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.UniqueConstraint("algorithm_id", "position", name="uix_algorithm_complexities_position"),
    )
    op.create_index("ix_algorithm_complexities_algorithm_id", "algorithm_complexities", ["algorithm_id"])

    op.create_table(
        "algorithm_attributes",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "algorithm_id",
            sa.String(36),
            sa.ForeignKey("algorithms.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("label", sa.String(64), nullable=False),
        sa.Column("value", sa.String(128), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.UniqueConstraint("algorithm_id", "position", name="uix_algorithm_attributes_position"),
    )
    op.create_index("ix_algorithm_attributes_algorithm_id", "algorithm_attributes", ["algorithm_id"])


def downgrade():
    op.drop_index("ix_algorithm_attributes_algorithm_id", table_name="algorithm_attributes")
    op.drop_table("algorithm_attributes")
    op.drop_index("ix_algorithm_complexities_algorithm_id", table_name="algorithm_complexities")
    op.drop_table("algorithm_complexities")
    op.drop_index("ix_algorithm_diagrams_algorithm_id", table_name="algorithm_diagrams")
    op.drop_table("algorithm_diagrams")
    op.drop_index("ix_algorithm_steps_algorithm_id", table_name="algorithm_steps")
    op.drop_table("algorithm_steps")
    op.drop_index("ix_algorithms_category_id", table_name="algorithms")
    op.drop_table("algorithms")
    op.drop_table("algorithm_categories")
