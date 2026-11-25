"""exam_papers add set_no, unique key -> (exam_type, year, month, set_no)

Revision ID: rkhniqf9zbwu
Revises: a58b75239e3c
Create Date: 2026-11-25 15:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'rkhniqf9zbwu'
down_revision: Union[str, Sequence[str], None] = 'a58b75239e3c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('exam_papers') as batch:
        batch.add_column(sa.Column('set_no', sa.Integer(), nullable=False, server_default='1'))
        batch.drop_constraint('uq_paper_exam_ym', type_='unique')
        batch.create_unique_constraint('uq_paper_exam_ym_set', ['exam_type', 'year', 'month', 'set_no'])


def downgrade() -> None:
    with op.batch_alter_table('exam_papers') as batch:
        batch.drop_constraint('uq_paper_exam_ym_set', type_='unique')
        batch.create_unique_constraint('uq_paper_exam_ym', ['exam_type', 'year', 'month'])
        batch.drop_column('set_no')
