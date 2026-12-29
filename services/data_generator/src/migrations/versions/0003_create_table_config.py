"""create data_generator.table_config"""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    # This schema is separate from api, so PostgREST does not expose it. It already
    # exists, because version_table.py creates it for alembic_version.
    op.create_table(
        "table_config",
        sa.Column("table_name", sa.Text, primary_key=True),
        sa.Column("is_paused", sa.Boolean, server_default=sa.false(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        schema="data_generator",
        comment="Settings of the data_generator service. Tables without a row are not paused",
    )


def downgrade():
    op.drop_table("table_config", schema="data_generator")
