"""
Alembic migration for creating the country table and loading countries from static SQL file.
"""
from alembic import op
import sqlalchemy as sa
import os

# revision identifiers, used by Alembic.
revision = 'add_country_table'
down_revision = 'f46a43bd93c6'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        'country',
        sa.Column('id', sa.Integer, primary_key=True, autoincrement=True),
        sa.Column('name', sa.String(150), nullable=False),
        sa.Column('state', sa.Integer, nullable=False),
        sa.Column('code', sa.String(3), nullable=False, unique=True),
        sa.Column('language_code', sa.String(2), nullable=False),
        sa.Column('phone_code', sa.Integer, nullable=False),
        sa.Column('iva1', sa.Integer, nullable=False),
        sa.Column('iva2', sa.Integer, nullable=False),
        sa.Column('iva3', sa.Integer, nullable=False),
        sa.Column('irpf', sa.Integer, nullable=False),
        sa.Column('iva_commissions', sa.Float, nullable=False),
        sa.Column('abbreviation_irpf', sa.String(10)),
        sa.Column('abbreviation_iva', sa.String(10)),
        sa.Column('language_message', sa.String(3)),
        sa.Column('zone', sa.String(256), nullable=False),
    )

    # Cargar datos desde el archivo SQL
    sql_path = os.path.join(os.path.dirname(__file__), '../static/countries.sql')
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
    op.drop_table('country')
