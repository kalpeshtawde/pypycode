"""Add illustration to problems

Revision ID: 025
Revises: 024
Create Date: 2026-12-21

"""
from alembic import op
import sqlalchemy as sa


revision = "025"
down_revision = "024"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("problems", sa.Column("illustration", sa.Text(), nullable=True))


def downgrade():
    op.drop_column("problems", "illustration")
