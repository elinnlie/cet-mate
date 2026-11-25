"""add exam paper and material tables

Revision ID: f0f0cc71723c
Revises: b2fe038ec5fa
Create Date: 2026-11-24 21:15:53.343806

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f0f0cc71723c'
down_revision: Union[str, Sequence[str], None] = 'b2fe038ec5fa'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('exam_papers',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('exam_type', sa.String(length=10), nullable=False),
    sa.Column('year', sa.Integer(), nullable=False),
    sa.Column('month', sa.Integer(), nullable=False),
    sa.Column('title', sa.String(length=100), nullable=False),
    sa.Column('source_pdf', sa.String(length=200), nullable=True),
    sa.Column('answer_pdf', sa.String(length=200), nullable=True),
    sa.Column('total_questions', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('exam_type', 'year', 'month', name='uq_paper_exam_ym')
    )
    op.create_index(op.f('ix_exam_papers_exam_type'), 'exam_papers', ['exam_type'], unique=False)

    op.create_table('materials',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('paper_id', sa.Integer(), nullable=False),
    sa.Column('kind', sa.String(length=20), nullable=False),
    sa.Column('title', sa.String(length=100), nullable=False),
    sa.Column('content', sa.Text(), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('paper_id', 'title', name='uq_material_paper_title')
    )
    op.create_index(op.f('ix_materials_paper_id'), 'materials', ['paper_id'], unique=False)

    op.add_column('questions', sa.Column('explanation_source', sa.String(length=20), nullable=True))
    op.add_column('questions', sa.Column('paper_id', sa.Integer(), nullable=True))
    op.add_column('questions', sa.Column('material_id', sa.Integer(), nullable=True))
    op.create_index(op.f('ix_questions_paper_id'), 'questions', ['paper_id'], unique=False)
    op.create_index(op.f('ix_questions_material_id'), 'questions', ['material_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_questions_material_id'), table_name='questions')
    op.drop_index(op.f('ix_questions_paper_id'), table_name='questions')
    op.drop_column('questions', 'material_id')
    op.drop_column('questions', 'paper_id')
    op.drop_column('questions', 'explanation_source')

    op.drop_index(op.f('ix_materials_paper_id'), table_name='materials')
    op.drop_table('materials')
    op.drop_index(op.f('ix_exam_papers_exam_type'), table_name='exam_papers')
    op.drop_table('exam_papers')
