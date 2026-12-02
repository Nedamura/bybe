"""concept reading version (DEC-041)

Revision ID: b41c7e2d9a10
Revises: 9ec9406ab243
Create Date: 2026-12-02 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b41c7e2d9a10'
down_revision = '9ec9406ab243'
branch_labels = None
depends_on = None


def upgrade():
    # The same words arranged for the Notes reader; empty (NULL) for concepts saved before it
    with op.batch_alter_table('concept', schema=None) as batch_op:
        batch_op.add_column(sa.Column('reading', sa.JSON(), nullable=True))


def downgrade():
    with op.batch_alter_table('concept', schema=None) as batch_op:
        batch_op.drop_column('reading')
