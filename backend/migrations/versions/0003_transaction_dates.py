"""Store the actual date of expenses and repayments."""
from datetime import datetime, timedelta, timezone
from alembic import op
import sqlalchemy as sa

revision = '0003'
down_revision = '0002'

def upgrade():
    connection = op.get_bind()
    for name in ('expenses', 'repayments'):
        op.add_column(name, sa.Column('occurred_on', sa.Date(), nullable=True))
        table = sa.table(name, sa.column('id', sa.Integer()), sa.column('created_at', sa.String()), sa.column('occurred_on', sa.Date()))
        for row in connection.execute(sa.select(table.c.id, table.c.created_at)).all():
            timestamp = datetime.fromisoformat(row.created_at)
            if timestamp.tzinfo is None:
                timestamp = timestamp.replace(tzinfo=timezone.utc)
            day = timestamp.astimezone(timezone(timedelta(hours=5, minutes=30))).date()
            connection.execute(table.update().where(table.c.id == row.id).values(occurred_on=day))
        with op.batch_alter_table(name) as batch:
            batch.alter_column('occurred_on', existing_type=sa.Date(), nullable=False)

def downgrade():
    for name in ('repayments', 'expenses'):
        with op.batch_alter_table(name) as batch:
            batch.drop_column('occurred_on')
