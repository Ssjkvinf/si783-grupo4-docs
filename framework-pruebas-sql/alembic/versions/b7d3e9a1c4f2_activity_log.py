"""activity log: who logged in, who logged out and what each account did

Revision ID: b7d3e9a1c4f2
Revises: a4b8c2d9e1f0
Create Date: 2026-12-12 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b7d3e9a1c4f2'
down_revision: Union[str, Sequence[str], None] = 'a4b8c2d9e1f0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Tabla del registro de actividad. Lo ocurrido antes de esta versión no existe y no se reconstruye."""
    op.create_table(
        'activity_log',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('username', sa.String(length=50), nullable=True),
        sa.Column('category', sa.String(length=20), nullable=False),
        sa.Column('action', sa.String(length=160), nullable=False),
        sa.Column('method', sa.String(length=8), nullable=False),
        sa.Column('path', sa.String(length=200), nullable=False),
        sa.Column('status_code', sa.Integer(), nullable=False),
        sa.Column('duration_ms', sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
    )
    for columna in ('id', 'created_at', 'username', 'category'):
        op.create_index(f'ix_activity_log_{columna}', 'activity_log', [columna])


def downgrade() -> None:
    op.drop_table('activity_log')
