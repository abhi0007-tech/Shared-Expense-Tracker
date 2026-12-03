"""Switch login to usernames without changing user IDs or group data."""
import re
from alembic import op
import sqlalchemy as sa

revision = '0005'
down_revision = '0004'

def upgrade():
    op.add_column('users', sa.Column('username', sa.String(32), nullable=True))
    connection = op.get_bind()
    used = set()
    users = connection.execute(sa.text('SELECT id, email FROM users ORDER BY id')).all()
    for user in users:
        base = re.sub(r'[^a-z0-9._-]', '-', (user.email or '').split('@')[0].lower()).strip('._-')[:32]
        if len(base) < 3:
            base = 'user' + str(user.id)
        username = base
        suffix = 0
        while username in used:
            suffix += 1
            tail = '-' + str(user.id) + (('-' + str(suffix)) if suffix > 1 else '')
            username = base[:32-len(tail)] + tail
        used.add(username)
        connection.execute(sa.text('UPDATE users SET username=:username WHERE id=:id'), {'username': username, 'id': user.id})
    with op.batch_alter_table('users') as batch:
        batch.alter_column('username', existing_type=sa.String(32), nullable=False)
        batch.create_unique_constraint('uq_users_username', ['username'])
        batch.alter_column('email', existing_type=sa.String(254), nullable=True)

def downgrade():
    # New username-only accounts have no historical email address.
    connection = op.get_bind()
    for user in connection.execute(sa.text('SELECT id FROM users WHERE email IS NULL')).all():
        email = 'username-account-' + str(user.id) + '@migration.invalid'
        while connection.scalar(sa.text('SELECT id FROM users WHERE email=:email'), {'email': email}) is not None:
            email = 'x-' + email
        connection.execute(sa.text('UPDATE users SET email=:email WHERE id=:id'), {'email': email, 'id': user.id})
    with op.batch_alter_table('users') as batch:
        batch.alter_column('email', existing_type=sa.String(254), nullable=False)
        batch.drop_constraint('uq_users_username', type_='unique')
        batch.drop_column('username')
