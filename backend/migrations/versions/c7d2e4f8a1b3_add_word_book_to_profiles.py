"""add word_book to user profiles

Revision ID: c7d2e4f8a1b3
Revises: 30c9c44fca95
Create Date: 2026-11-26 21:50:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'c7d2e4f8a1b3'
down_revision: Union[str, Sequence[str], None] = '30c9c44fca95'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('user_profiles', sa.Column('word_book', sa.String(length=30), nullable=True))


def downgrade() -> None:
    op.drop_column('user_profiles', 'word_book')
