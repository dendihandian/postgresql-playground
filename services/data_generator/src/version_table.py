"""Where Alembic records the current migration: data_generator.alembic_version."""

from sqlalchemy import text

SCHEMA = "data_generator"


def prepare(connection, known_revisions):
    """Create the schema, and move the table there if it is still in public."""
    connection.execute(text(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}"))
    old, new = connection.execute(
        text("SELECT to_regclass('public.alembic_version'), to_regclass(:new)"),
        {"new": f"{SCHEMA}.alembic_version"},
    ).one()
    if old and not new:
        revisions = set(connection.scalars(text("SELECT version_num FROM public.alembic_version")))
        # Leave the table alone if it belongs to another application.
        if revisions and revisions <= set(known_revisions):
            connection.execute(text(f"ALTER TABLE public.alembic_version SET SCHEMA {SCHEMA}"))
    connection.commit()
