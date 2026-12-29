"""create product"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "product",
        sa.Column("id", sa.BigInteger, sa.Identity(always=True), primary_key=True),
        sa.Column("sku", sa.Text, nullable=False),
        sa.Column("barcode", sa.Text, nullable=False, comment="EAN-13"),
        sa.Column("name", sa.Text, nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("category", sa.Text, nullable=False),
        sa.Column("brand", sa.Text, nullable=False),
        sa.Column("color", sa.Text, comment="Null when color does not apply"),
        sa.Column("price", sa.Numeric(10, 2), nullable=False),
        sa.Column("cost", sa.Numeric(10, 2), nullable=False),
        sa.Column("currency", sa.CHAR(3), nullable=False),
        sa.Column("stock_quantity", sa.Integer, nullable=False),
        sa.Column("weight_grams", sa.Integer, nullable=False),
        sa.Column("rating", sa.Numeric(2, 1), comment="1 to 5; null without reviews"),
        sa.Column("review_count", sa.Integer, nullable=False),
        sa.Column("is_active", sa.Boolean, nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint("sku", name="product_sku_key"),
        sa.CheckConstraint("price > 0", name="product_price_check"),
        sa.CheckConstraint("stock_quantity >= 0", name="product_stock_quantity_check"),
        sa.CheckConstraint("rating BETWEEN 1 AND 5", name="product_rating_check"),
        schema="api",
        comment="Dummy products written by the data_generator service",
    )
    op.create_index("product_category_idx", "product", ["category"], schema="api")


def downgrade():
    op.drop_table("product", schema="api")
