import logging

from alembic import context
from sqlalchemy import create_engine, pool

import version_table

# The rest of the connection settings come from the PG* environment variables.
URL = "postgresql+psycopg://"

# Show progress on the command line. The server has its own logging.
if context.config.cmd_opts:
    logging.basicConfig(level=logging.INFO, format="%(message)s")

if context.is_offline_mode():
    context.configure(
        url=URL, literal_binds=True, version_table_schema=version_table.SCHEMA
    )
    with context.begin_transaction():
        context.execute(f"CREATE SCHEMA IF NOT EXISTS {version_table.SCHEMA}")
        context.run_migrations()
else:
    engine = create_engine(
        URL, poolclass=pool.NullPool, connect_args={"connect_timeout": 5}
    )
    with engine.connect() as connection:
        version_table.prepare(
            connection, [script.revision for script in context.script.walk_revisions()]
        )
        context.configure(
            connection=connection, version_table_schema=version_table.SCHEMA
        )
        with context.begin_transaction():
            context.run_migrations()
