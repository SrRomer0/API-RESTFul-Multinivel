"""add_customer_table

Revision ID: d1128ec3a4ca
Revises: alter_address_country
Create Date: 2025-06-28 14:29:07.799921

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd1128ec3a4ca'
down_revision: Union[str, Sequence[str], None] = 'alter_address_country'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Crear tabla customers
    op.create_table(
        'customers',
        sa.Column('id', sa.Integer(), primary_key=True, index=True),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('sponsor_id', sa.Integer(), nullable=True),
        sa.Column('enrollment_date', sa.DateTime(), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('status', sa.String(), nullable=False, server_default='active'),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        
        # Foreign keys
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.ForeignKeyConstraint(['sponsor_id'], ['customers.id'], ),
        
        # Constraints
        sa.UniqueConstraint('user_id'),
        sa.CheckConstraint('id != sponsor_id', name='no_self_sponsor'),
    )
    
    # Crear índices (solo si no existen)
    op.create_index('ix_customers_sponsor_id', 'customers', ['sponsor_id'])
    op.create_index('ix_customers_status', 'customers', ['status'])


def downgrade() -> None:
    """Downgrade schema."""
    # Eliminar índices
    op.drop_index('ix_customers_status', 'customers')
    op.drop_index('ix_customers_sponsor_id', 'customers')
    
    # Eliminar tabla
    op.drop_table('customers')
