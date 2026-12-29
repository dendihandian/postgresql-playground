"""Fills the tables in a background thread. The data itself comes from `tables`."""

import logging
import random
import threading
from pathlib import Path

import psycopg
from alembic import command
from alembic.config import Config

log = logging.getLogger("uvicorn.error")

RETRY_SECONDS = 5
ALEMBIC_INI = Path(__file__).with_name("alembic.ini")
# Lets cli.py see whether the generator is connected
APPLICATION_NAME = "data_generator"


class Generator:
    def __init__(self, tables):
        self.tables = tables
        self.rates = [table.rows_per_minute / 60 for table in tables]
        if sum(self.rates) <= 0:
            raise ValueError("At least one table needs a rate above 0")
        self.last_error = None
        self._running = threading.Event()
        self._running.set()
        self._shutdown = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def launch(self):
        self._thread.start()

    def shutdown(self):
        self._shutdown.set()
        self._running.set()  # Wake the thread if it is paused.
        self._thread.join(timeout=5)

    def pause(self):
        self._running.clear()

    def resume(self):
        self._running.set()

    def status(self):
        return {
            "running": self._running.is_set(),
            "tables": {f"{t.schema}.{t.name}": t.status() for t in self.tables},
            "last_error": self.last_error,
        }

    def _run(self):
        while not self._shutdown.is_set():
            try:
                command.upgrade(Config(ALEMBIC_INI), "head")
                # Connection settings come from the PG* environment variables.
                with psycopg.connect(
                    autocommit=True, connect_timeout=5, application_name=APPLICATION_NAME
                ) as connection:
                    log.info("Migrations are up to date. Generating data.")
                    self._generate(connection)
            except Exception as error:  # Keep the thread alive and report the problem.
                self.last_error = str(error).strip()
                log.error("Retrying in %s seconds: %s", RETRY_SECONDS, self.last_error)
                self._shutdown.wait(RETRY_SECONDS)

    def _generate(self, connection):
        for table in self.tables:
            table.prepare(connection)
        while True:
            self._running.wait()
            # Random gaps that average out to the combined rate of all tables.
            if self._shutdown.wait(random.expovariate(sum(self.rates))):
                return
            if not self._running.is_set():
                continue
            random.choices(self.tables, weights=self.rates)[0].insert(connection)
            self.last_error = None
