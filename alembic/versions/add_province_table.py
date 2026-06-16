"""
Alembic migration for creating the province table and loading provinces from static SQL file.
"""
from alembic import op
import sqlalchemy as sa
import os

# revision identifiers, used by Alembic.
revision = 'add_province_table'
down_revision = 'add_country_table'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        'province',
        sa.Column('id', sa.Integer, primary_key=True, autoincrement=True),
        sa.Column('name', sa.String, nullable=False),
        sa.Column('state', sa.Integer, nullable=True),
        sa.Column('iva1', sa.Float, nullable=True),
        sa.Column('iva2', sa.Float, nullable=True),
        sa.Column('iva3', sa.Float, nullable=True),
        sa.Column('irpf', sa.Float, nullable=True),
        sa.Column('iva_commissions', sa.Float, nullable=True),
        sa.Column('abbreviation_iva', sa.String, nullable=True),
        sa.Column('abbreviation_irpf', sa.String, nullable=True),
        sa.Column('country_id', sa.Integer, sa.ForeignKey('country.id'), nullable=False),
    )

    # Cargar datos desde el archivo SQL
    sql_path = os.path.join(os.path.dirname(__file__), '../static/provinces.sql')
    with open(sql_path, encoding='utf-8') as f:
        sql = f.read()
    # Buscar el primer bloque INSERT completo (hasta el punto y coma)
    insert_start = sql.find('INSERT INTO')
    insert_end = sql.find(';', insert_start)
    if insert_start != -1 and insert_end != -1:
        insert_stmt = sql[insert_start:insert_end+1]
        conn = op.get_bind()
        conn.execute(sa.text(insert_stmt))

def downgrade():
    op.drop_table('province')
