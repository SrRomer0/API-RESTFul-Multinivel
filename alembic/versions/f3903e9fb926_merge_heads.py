"""merge heads

Revision ID: f3903e9fb926
Revises: 93684733f963, f3b9b2c1e4a5
Create Date: 2025-09-27 17:25:40.512430

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f3903e9fb926'
down_revision: Union[str, Sequence[str], None] = ('93684733f963', 'f3b9b2c1e4a5')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
