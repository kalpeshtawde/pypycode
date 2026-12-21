"""Add notes to algorithms

Revision ID: 023
Revises: 022
Create Date: 2026-12-20

"""
from alembic import op
import sqlalchemy as sa


revision = "023"
down_revision = "022"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("algorithms", sa.Column("notes", sa.Text(), nullable=True))


def downgrade():
    op.drop_column("algorithms", "notes")
