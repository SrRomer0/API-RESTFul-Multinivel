"""update_customer_table_remove_user_id

Revision ID: dc1bce36b469
Revises: d1128ec3a4ca
Create Date: 2025-06-28 14:43:36.506581

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'dc1bce36b469'
down_revision: Union[str, Sequence[str], None] = 'd1128ec3a4ca'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Primero, necesitamos migrar los datos existentes
    # 1. Eliminar tabla existente y recrear con la nueva estructura
    op.drop_table('customers')
    
    # 2. Recrear tabla con id como FK a users
    op.create_table(
        'customers',
        sa.Column('id', sa.Integer(), sa.ForeignKey('users.id'), primary_key=True, index=True),
        sa.Column('sponsor_id', sa.Integer(), sa.ForeignKey('customers.id'), nullable=True),
        sa.Column('enrollment_date', sa.DateTime(), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('status', sa.String(), nullable=False, server_default='active'),
        sa.Column('is_active', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        
        # Constraints
        sa.CheckConstraint('id != sponsor_id', name='no_self_sponsor'),
    )
    
    # Crear índices
    op.create_index('ix_customers_sponsor_id', 'customers', ['sponsor_id'])
    op.create_index('ix_customers_status', 'customers', ['status'])


def downgrade() -> None:
    """Downgrade schema."""
    # Eliminar tabla nueva
    op.drop_index('ix_customers_status', 'customers')
    op.drop_index('ix_customers_sponsor_id', 'customers')
    op.drop_table('customers')
    
    # Recrear tabla original
    op.create_table(
        'customers',
        sa.Column('id', sa.Integer(), primary_key=True, index=True),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('sponsor_id', sa.Integer(), nullable=True),
        sa.Column('enrollment_date', sa.DateTime(), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('status', sa.String(), nullable=False, server_default='active'),
        sa.Column('is_active', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.String(), nullable=True),
        
        # Foreign keys
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.ForeignKeyConstraint(['sponsor_id'], ['customers.id'], ),
        
        # Constraints
        sa.UniqueConstraint('user_id'),
        sa.CheckConstraint('id != sponsor_id', name='no_self_sponsor'),
    )
