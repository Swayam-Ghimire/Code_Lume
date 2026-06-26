"""Add index on analyses.language for efficient filtering."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'xxxx_language_index'
down_revision: Union[str, None] = '540b1f30fe31'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        'ix_analyses_language',
        'analyses',
        ['language'],
        unique=False,
    )
    with op.batch_alter_table('analyses') as batch_op:
        batch_op.alter_column(
            'language',
            server_default='python',
            nullable=False,
            existing_type=sa.String(),
        )


def downgrade() -> None:
    op.drop_index('ix_analyses_language', table_name='analyses')
