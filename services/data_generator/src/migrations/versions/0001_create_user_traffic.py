"""create user_traffic"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # Normally created by services/postgrest/setup.sh, which may not have run yet.
    op.execute("CREATE SCHEMA IF NOT EXISTS api")

    op.create_table(
        "user_traffic",
        sa.Column("id", sa.BigInteger, sa.Identity(always=True), primary_key=True),
        sa.Column(
            "accessed_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("session_id", sa.Uuid, nullable=False),
        sa.Column(
            "user_id",
            sa.Integer,
            comment="Null for visitors who are not logged in",
        ),
        sa.Column("full_name", sa.Text),
        sa.Column("email", sa.Text),
        sa.Column("ip_address", postgresql.INET, nullable=False),
        sa.Column("country", sa.Text, nullable=False),
        sa.Column("city", sa.Text, nullable=False),
        sa.Column("latitude", sa.Numeric(8, 5), nullable=False),
        sa.Column("longitude", sa.Numeric(8, 5), nullable=False),
        sa.Column("page_url", sa.Text, nullable=False),
        sa.Column(
            "referrer",
            sa.Text,
            comment="Previous page or external site; null for direct visits",
        ),
        sa.Column("status_code", sa.SmallInteger, nullable=False),
        sa.Column("response_time_ms", sa.Integer, nullable=False),
        sa.Column("device_type", sa.Text, nullable=False),
        sa.Column("os", sa.Text, nullable=False),
        sa.Column("browser", sa.Text, nullable=False),
        sa.Column("language", sa.Text, nullable=False),
        schema="api",
        comment="Dummy page views written by the data_generator service",
    )
    op.create_index(
        "user_traffic_accessed_at_idx", "user_traffic", ["accessed_at"], schema="api"
    )
    op.create_index(
        "user_traffic_session_id_idx", "user_traffic", ["session_id"], schema="api"
    )


def downgrade():
    # Leave the api schema in place: PostgREST uses it too.
    op.drop_table("user_traffic", schema="api")
