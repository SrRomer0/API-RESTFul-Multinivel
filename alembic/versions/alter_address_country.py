"""
Alembic migration to update user_address: replace 'province' and 'country' fields with FKs to province and country tables.
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = 'alter_address_country'
down_revision = 'add_province_table'
branch_labels = None
depends_on = None

def upgrade():
    # Eliminar columnas antiguas
    with op.batch_alter_table('user_address') as batch_op:
        batch_op.drop_column('province')
        batch_op.drop_column('country')
        batch_op.add_column(sa.Column('province_id', sa.Integer, sa.ForeignKey('province.id'), nullable=True))
        batch_op.add_column(sa.Column('country_id', sa.Integer, sa.ForeignKey('country.id'), nullable=True))

def downgrade():
    with op.batch_alter_table('user_address') as batch_op:
        batch_op.drop_column('province_id')
        batch_op.drop_column('country_id')
        batch_op.add_column(sa.Column('province', sa.String, nullable=True))
        batch_op.add_column(sa.Column('country', sa.String, nullable=True))
