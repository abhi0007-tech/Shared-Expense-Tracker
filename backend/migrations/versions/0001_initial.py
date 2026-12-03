"""Initial accounts, shopping and ledger schema."""
from alembic import op
import sqlalchemy as sa
revision = '0001'
down_revision = None

def upgrade():
    op.create_table('users',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(80), nullable=False),
        sa.Column('email', sa.String(254), nullable=False, unique=True),
        sa.Column('password_hash', sa.String(), nullable=False))
    op.create_table('groups',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('invite', sa.String(64), nullable=False, unique=True))
    op.create_table('memberships',
        sa.Column('group_id', sa.Integer(), sa.ForeignKey('groups.id'), primary_key=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), primary_key=True))
    op.create_table('expenses',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('group_id', sa.Integer(), sa.ForeignKey('groups.id'), nullable=False),
        sa.Column('title', sa.String(120), nullable=False),
        sa.Column('amount', sa.Integer(), nullable=False),
        sa.Column('payer_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('creator_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('request_id', sa.String(64)),
        sa.Column('fingerprint', sa.String()),
        sa.Column('created_at', sa.String(), nullable=False),
        sa.UniqueConstraint('group_id', 'request_id'), sa.CheckConstraint('amount > 0'))
    op.create_table('shares',
        sa.Column('expense_id', sa.Integer(), sa.ForeignKey('expenses.id'), primary_key=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), primary_key=True),
        sa.Column('amount', sa.Integer(), nullable=False), sa.CheckConstraint('amount >= 0'))
    op.create_table('items',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('group_id', sa.Integer(), sa.ForeignKey('groups.id'), nullable=False),
        sa.Column('name', sa.String(120), nullable=False),
        sa.Column('quantity', sa.String(80), nullable=False),
        sa.Column('claimed_by', sa.Integer(), sa.ForeignKey('users.id')),
        sa.Column('bought', sa.Boolean(), nullable=False),
        sa.Column('expense_id', sa.Integer(), sa.ForeignKey('expenses.id')))
    op.create_table('repayments',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('group_id', sa.Integer(), sa.ForeignKey('groups.id'), nullable=False),
        sa.Column('from_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('to_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('amount', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.String(), nullable=False),
        sa.CheckConstraint('amount > 0'), sa.CheckConstraint('from_id != to_id'))

def downgrade():
    for table in ['repayments', 'items', 'shares', 'expenses', 'memberships', 'groups', 'users']:
        op.drop_table(table)
