"""Add system design library tables

Revision ID: 022
Revises: 021
Create Date: 2026-12-20

"""
from alembic import op
import sqlalchemy as sa


revision = "022"
down_revision = "021"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "system_design_categories",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("slug", sa.String(64), nullable=False, unique=True),
        sa.Column("title", sa.String(128), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
    )

    op.create_table(
        "system_design_components",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "category_id",
            sa.String(36),
            sa.ForeignKey("system_design_categories.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("slug", sa.String(128), nullable=False, unique=True),
        sa.Column("name", sa.String(128), nullable=False),
        sa.Column("tagline", sa.String(512), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("video_url", sa.String(512), nullable=True),
        sa.Column("video_title", sa.String(256), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_published", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_system_design_components_category_id", "system_design_components", ["category_id"])

    op.create_table(
        "system_design_sections",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "component_id",
            sa.String(36),
            sa.ForeignKey("system_design_components.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("variant", sa.String(16), nullable=False, server_default="default"),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.UniqueConstraint("component_id", "position", name="uix_system_design_sections_position"),
    )
    op.create_index("ix_system_design_sections_component_id", "system_design_sections", ["component_id"])

    op.create_table(
        "system_design_diagrams",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "component_id",
            sa.String(36),
            sa.ForeignKey("system_design_components.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("caption", sa.Text(), nullable=True),
        sa.Column("html", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.UniqueConstraint("component_id", "position", name="uix_system_design_diagrams_position"),
    )
    op.create_index("ix_system_design_diagrams_component_id", "system_design_diagrams", ["component_id"])

    op.create_table(
        "system_design_attributes",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "component_id",
            sa.String(36),
            sa.ForeignKey("system_design_components.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("label", sa.String(64), nullable=False),
        sa.Column("value", sa.String(128), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.UniqueConstraint("component_id", "position", name="uix_system_design_attributes_position"),
    )
    op.create_index("ix_system_design_attributes_component_id", "system_design_attributes", ["component_id"])


def downgrade():
    op.drop_index("ix_system_design_attributes_component_id", table_name="system_design_attributes")
    op.drop_table("system_design_attributes")
    op.drop_index("ix_system_design_diagrams_component_id", table_name="system_design_diagrams")
    op.drop_table("system_design_diagrams")
    op.drop_index("ix_system_design_sections_component_id", table_name="system_design_sections")
    op.drop_table("system_design_sections")
    op.drop_index("ix_system_design_components_category_id", table_name="system_design_components")
    op.drop_table("system_design_components")
    op.drop_table("system_design_categories")
