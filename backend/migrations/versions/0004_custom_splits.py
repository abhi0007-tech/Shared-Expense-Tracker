"""Keep the split method and optional percentage precision."""
from alembic import op
import sqlalchemy as sa

revision = '0004'
down_revision = '0003'

def upgrade():
    op.add_column('expenses', sa.Column('split_mode', sa.String(16), nullable=False, server_default='equal'))
    with op.batch_alter_table('expenses') as batch:
        batch.alter_column('split_mode', existing_type=sa.String(16), server_default=None)
    op.add_column('shares', sa.Column('percentage_bps', sa.Integer(), nullable=True))

def downgrade():
    with op.batch_alter_table('shares') as batch:
        batch.drop_column('percentage_bps')
    with op.batch_alter_table('expenses') as batch:
        batch.drop_column('split_mode')
