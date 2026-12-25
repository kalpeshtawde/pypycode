"""Add illustration format and source to problems

Revision ID: 027
Revises: 026
Create Date: 2026-12-24

"""
from alembic import op
import sqlalchemy as sa


revision = "027"
down_revision = "026"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "problems",
        sa.Column("illustration_format", sa.String(16), nullable=False, server_default="html"),
    )
    op.add_column("problems", sa.Column("illustration_source", sa.Text(), nullable=True))


def downgrade():
    op.drop_column("problems", "illustration_source")
    op.drop_column("problems", "illustration_format")
