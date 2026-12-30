"""create taxi_zone_lookup"""

import csv
from pathlib import Path

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

# From https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv
CSV_FILE = Path(__file__).parents[1] / "data" / "taxi_zone_lookup.csv"


def upgrade():
    # Names are in lower case, as in yellow_tripdata.
    table = op.create_table(
        "taxi_zone_lookup",
        sa.Column("locationid", sa.SmallInteger, primary_key=True, autoincrement=False),
        sa.Column("borough", sa.Text, nullable=False),
        sa.Column("zone", sa.Text, nullable=False),
        sa.Column("service_zone", sa.Text, nullable=False),
        schema="api",
        comment="NYC TLC taxi zones",
    )
    with CSV_FILE.open(newline="", encoding="utf-8") as file:
        rows = [
            {name.lower(): value for name, value in row.items()} for row in csv.DictReader(file)
        ]
    op.bulk_insert(table, [{**row, "locationid": int(row["locationid"])} for row in rows])

    for column in ("pulocationid", "dolocationid"):
        op.create_foreign_key(
            f"yellow_tripdata_{column}_fkey",
            "yellow_tripdata",
            "taxi_zone_lookup",
            [column],
            ["locationid"],
            source_schema="api",
            referent_schema="api",
        )


def downgrade():
    for column in ("pulocationid", "dolocationid"):
        op.drop_constraint(
            f"yellow_tripdata_{column}_fkey", "yellow_tripdata", schema="api", type_="foreignkey"
        )
    op.drop_table("taxi_zone_lookup", schema="api")
