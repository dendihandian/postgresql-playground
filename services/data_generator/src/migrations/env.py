import logging

from alembic import context
from sqlalchemy import create_engine, pool

# The rest of the connection settings come from the PG* environment variables.
URL = "postgresql+psycopg://"

# Show progress on the command line. The server has its own logging.
if context.config.cmd_opts:
    logging.basicConfig(level=logging.INFO, format="%(message)s")

if context.is_offline_mode():
    context.configure(url=URL, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(
        URL, poolclass=pool.NullPool, connect_args={"connect_timeout": 5}
    )
    with engine.connect() as connection:
        context.configure(connection=connection)
        with context.begin_transaction():
            context.run_migrations()
