"""add resolution to feedback

Revision ID: d7b3e9f1a425
Revises: 9e4a1b7c2d60
Create Date: 2026-11-30 16:20:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'd7b3e9f1a425'
down_revision: Union[str, Sequence[str], None] = '9e4a1b7c2d60'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('feedback', sa.Column('resolution', sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column('feedback', 'resolution')
