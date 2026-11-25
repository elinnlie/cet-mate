"""add material translation

Revision ID: a58b75239e3c
Revises: f0f0cc71723c
Create Date: 2026-11-24 21:33:15.862554

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'a58b75239e3c'
down_revision: Union[str, Sequence[str], None] = 'f0f0cc71723c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    conn.exec_driver_sql("DROP TABLE IF EXISTS _alembic_tmp_questions")
    op.add_column('materials', sa.Column('translation', sa.TEXT(), nullable=True))


def downgrade() -> None:
    op.drop_column('materials', 'translation')
