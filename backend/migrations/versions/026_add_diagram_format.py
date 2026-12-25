"""Add diagram format and source

Revision ID: 026
Revises: 025
Create Date: 2026-12-24

"""
from alembic import op
import sqlalchemy as sa


revision = "026"
down_revision = "025"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "system_design_diagrams",
        sa.Column("format", sa.String(16), nullable=False, server_default="html"),
    )
    op.add_column("system_design_diagrams", sa.Column("source", sa.Text(), nullable=True))


def downgrade():
    op.drop_column("system_design_diagrams", "source")
    op.drop_column("system_design_diagrams", "format")
