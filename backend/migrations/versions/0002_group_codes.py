"""Give existing and new groups a short shareable ID."""
import secrets
from alembic import op
import sqlalchemy as sa

revision = '0002'
down_revision = '0001'

def upgrade():
    op.add_column('groups', sa.Column('join_code', sa.String(6), nullable=True))
    connection = op.get_bind()
    used = set()
    for gid in connection.execute(sa.text('SELECT id FROM groups')).scalars():
        while True:
            code = ''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(6))
            if code not in used:
                used.add(code)
                break
        connection.execute(sa.text('UPDATE groups SET join_code = :code WHERE id = :gid'), {'code': code, 'gid': gid})
    with op.batch_alter_table('groups') as batch:
        batch.alter_column('join_code', existing_type=sa.String(6), nullable=False)
        batch.create_unique_constraint('uq_groups_join_code', ['join_code'])

def downgrade():
    with op.batch_alter_table('groups') as batch:
        batch.drop_constraint('uq_groups_join_code', type_='unique')
        batch.drop_column('join_code')
