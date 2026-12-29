"""Fills the tables in a background thread. The data itself comes from `tables`."""

import logging
import random
import threading
import time
from pathlib import Path

import psycopg
from alembic import command
from alembic.config import Config

from table_config import paused_tables, set_paused

log = logging.getLogger("uvicorn.error")

RETRY_SECONDS = 5
# How often to check which tables are paused
CONFIG_SECONDS = 1
ALEMBIC_INI = Path(__file__).with_name("alembic.ini")
# Lets cli.py see whether the generator is connected
APPLICATION_NAME = "data_generator"


def connect():
    # Connection settings come from the PG* environment variables.
    return psycopg.connect(autocommit=True, connect_timeout=5)


class Generator:
    def __init__(self, tables):
        self.tables = tables
        if not any(table.rows_per_minute for table in tables):
            raise ValueError("At least one table needs a rate above 0")
        self.paused = set()
        self.last_error = None
        self._shutdown = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def launch(self):
        self._thread.start()

    def shutdown(self):
        self._shutdown.set()
        self._thread.join(timeout=5)

    def set_paused(self, table_names, is_paused):
        with connect() as connection:
            set_paused(connection, table_names, is_paused)
            self.paused = paused_tables(connection)

    def status(self):
        return {
            "tables": {
                table.name: {"paused": table.name in self.paused, **table.status()}
                for table in self.tables
            },
            "last_error": self.last_error,
        }

    def _run(self):
        while not self._shutdown.is_set():
            try:
                command.upgrade(Config(ALEMBIC_INI), "head")
                with connect() as connection:
                    connection.execute(
                        "SELECT set_config('application_name', %s, false)", (APPLICATION_NAME,)
                    )
                    log.info("Migrations are up to date. Generating data.")
                    self._generate(connection)
            except Exception as error:  # Keep the thread alive and report the problem.
                self.last_error = str(error).strip()
                log.error("Retrying in %s seconds: %s", RETRY_SECONDS, self.last_error)
                self._shutdown.wait(RETRY_SECONDS)

    def _generate(self, connection):
        for table in self.tables:
            table.prepare(connection)
        self.last_error = None

        next_check = 0
        while not self._shutdown.is_set():
            if time.monotonic() >= next_check:
                self.paused = paused_tables(connection)
                next_check = time.monotonic() + CONFIG_SECONDS

            active = [t for t in self.tables if t.rows_per_minute and t.name not in self.paused]
            rates = [table.rows_per_minute / 60 for table in active]
            # Random gaps that average out to the combined rate of the active tables.
            gap = random.expovariate(sum(rates)) if active else CONFIG_SECONDS
            # Cutting a long gap short to check the settings, then drawing a new one,
            # does not change the average rate.
            self._shutdown.wait(min(gap, CONFIG_SECONDS))
            if gap < CONFIG_SECONDS and not self._shutdown.is_set():
                random.choices(active, weights=rates)[0].insert(connection)
