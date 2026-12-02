"""teaching session's Knowledge Check (DEC-031 item 3, DEC-042)

Revision ID: c52e8f1a7b34
Revises: b41c7e2d9a10
Create Date: 2026-12-02 18:30:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c52e8f1a7b34'
down_revision = 'b41c7e2d9a10'
branch_labels = None
depends_on = None


def upgrade():
    # The session's one Knowledge Check question, Lino's answer, and the reply; empty (NULL) when
    # the student skipped it, and for sessions from before it
    with op.batch_alter_table('teaching_session', schema=None) as batch_op:
        batch_op.add_column(sa.Column('knowledge_check', sa.JSON(), nullable=True))


def downgrade():
    with op.batch_alter_table('teaching_session', schema=None) as batch_op:
        batch_op.drop_column('knowledge_check')
