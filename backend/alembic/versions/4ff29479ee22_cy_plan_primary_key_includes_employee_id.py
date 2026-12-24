"""cy_plan primary key includes employee_id

Revision ID: 4ff29479ee22
Revises: d10f3595b739
Create Date: 2026-12-24 12:03:55.297755

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '4ff29479ee22'
down_revision: Union[str, Sequence[str], None] = 'd10f3595b739'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema.

    The original primary key (month, position, cost_center, geo, emp_type, location)
    has no employee_id, so two employees with the same grade / cost center / geo /
    type / location collide in the same month. Alembic cannot detect PK changes, so
    the swap is written by hand.
    """
    op.drop_constraint('cy_plan_pkey', 'cy_plan', schema='forecast', type_='primary')
    op.alter_column('cy_plan', 'employee_id',
               existing_type=sa.VARCHAR(length=50),
               nullable=False,
               existing_comment='Employee id of each employee',
               schema='forecast')
    op.create_primary_key(
        'cy_plan_pkey', 'cy_plan',
        ['employee_id', 'month', 'position', 'cost_center', 'geo', 'emp_type', 'location'],
        schema='forecast',
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('cy_plan_pkey', 'cy_plan', schema='forecast', type_='primary')
    op.alter_column('cy_plan', 'employee_id',
               existing_type=sa.VARCHAR(length=50),
               nullable=True,
               existing_comment='Employee id of each employee',
               schema='forecast')
    op.create_primary_key(
        'cy_plan_pkey', 'cy_plan',
        ['month', 'position', 'cost_center', 'geo', 'emp_type', 'location'],
        schema='forecast',
    )
