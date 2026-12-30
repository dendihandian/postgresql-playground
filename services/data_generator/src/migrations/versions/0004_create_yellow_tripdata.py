"""create yellow_tripdata"""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def money(name, comment, nullable=False):
    return sa.Column(name, sa.Numeric(8, 2), nullable=nullable, comment=comment)


def upgrade():
    # Fields and codes follow the TLC data dictionary of November 5, 2026:
    # https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_yellow.pdf
    # Names are in lower case, so queries can write VendorID or vendorid without quotes.
    op.create_table(
        "yellow_tripdata",
        sa.Column(
            "id",
            sa.BigInteger,
            sa.Identity(always=True),
            primary_key=True,
            comment="Not a TLC field; added to identify rows",
        ),
        sa.Column(
            "vendorid",
            sa.SmallInteger,
            nullable=False,
            comment="1 = Creative Mobile Technologies, 2 = Curb Mobility, "
            "6 = Myle Technologies, 7 = Helix",
        ),
        sa.Column(
            "tpep_pickup_datetime",
            sa.DateTime,
            nullable=False,
            comment="When the meter was engaged, in New York time",
        ),
        sa.Column(
            "tpep_dropoff_datetime",
            sa.DateTime,
            nullable=False,
            comment="When the meter was disengaged, in New York time",
        ),
        sa.Column("passenger_count", sa.SmallInteger),
        sa.Column("trip_distance", sa.Numeric(8, 2), nullable=False, comment="In miles"),
        sa.Column(
            "ratecodeid",
            sa.SmallInteger,
            comment="1 = Standard rate, 2 = JFK, 3 = Newark, 4 = Nassau or Westchester, "
            "5 = Negotiated fare, 6 = Group ride, 99 = Null/unknown",
        ),
        sa.Column(
            "store_and_fwd_flag",
            sa.CHAR(1),
            comment="Y = held in vehicle memory before sending, N = not",
        ),
        sa.Column(
            "pulocationid", sa.SmallInteger, nullable=False, comment="TLC Taxi Zone of the pickup"
        ),
        sa.Column(
            "dolocationid", sa.SmallInteger, nullable=False, comment="TLC Taxi Zone of the dropoff"
        ),
        sa.Column(
            "payment_type",
            sa.SmallInteger,
            nullable=False,
            comment="0 = Flex Fare trip, 1 = Credit card, 2 = Cash, 3 = No charge, "
            "4 = Dispute, 5 = Unknown, 6 = Voided trip",
        ),
        money("fare_amount", "Time-and-distance fare calculated by the meter"),
        money("extra", "Miscellaneous extras and surcharges"),
        money("mta_tax", "Tax triggered by the metered rate in use"),
        money("tip_amount", "Credit card tips only; cash tips are not included"),
        money("tolls_amount", "Total of all tolls paid in the trip"),
        money("improvement_surcharge", "Charged at the flag drop"),
        money("total_amount", "Total charged to passengers, without cash tips"),
        money("congestion_surcharge", "NYS congestion surcharge", nullable=True),
        money("airport_fee", "Only for pickups at LaGuardia and JFK", nullable=True),
        money("cbd_congestion_fee", "MTA Congestion Relief Zone charge"),
        sa.Column(
            "request_source",
            sa.Text,
            comment="Origin of an e-hail request: CC = call center, A = company's own app, "
            "HVXXXX = high volume id, EHXXXX = e-hail id",
        ),
        schema="api",
        comment="Dummy yellow taxi trips written by the data_generator service, "
        "in the format of the NYC TLC trip records",
    )
    op.create_index(
        "yellow_tripdata_pickup_datetime_idx",
        "yellow_tripdata",
        ["tpep_pickup_datetime"],
        schema="api",
    )


def downgrade():
    op.drop_table("yellow_tripdata", schema="api")
