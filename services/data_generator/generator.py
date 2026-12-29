"""Writes simulated page views to api.user_traffic in a background thread."""

import logging
import random
import threading
from pathlib import Path

import psycopg
from alembic import command
from alembic.config import Config

from traffic import TrafficSimulator

log = logging.getLogger("uvicorn.error")

RETRY_SECONDS = 5
TRIM_EVERY_ROWS = 500
ALEMBIC_INI = Path(__file__).with_name("alembic.ini")

INSERT = """
INSERT INTO api.user_traffic (
    session_id, user_id, full_name, email, ip_address, country, city, latitude,
    longitude, page_url, referrer, status_code, response_time_ms, device_type, os,
    browser, language
) VALUES (
    %(session_id)s, %(user_id)s, %(full_name)s, %(email)s, %(ip_address)s, %(country)s,
    %(city)s, %(latitude)s, %(longitude)s, %(page_url)s, %(referrer)s, %(status_code)s,
    %(response_time_ms)s, %(device_type)s, %(os)s, %(browser)s, %(language)s
)
"""

# Ids only increase, so this keeps the newest rows.
TRIM = """
DELETE FROM api.user_traffic
WHERE id <= (SELECT max(id) FROM api.user_traffic) - %s
"""


class Generator:
    def __init__(self, rows_per_second, max_rows):
        if rows_per_second <= 0:
            raise ValueError("ROWS_PER_SECOND must be greater than 0")
        if max_rows < 0:
            raise ValueError("MAX_ROWS must be 0 (no limit) or more")
        self.rows_per_second = rows_per_second
        self.max_rows = max_rows
        self.rows_inserted = 0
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
            "table": "api.user_traffic",
            "rows_per_second": self.rows_per_second,
            "max_rows": self.max_rows,
            "rows_inserted_since_start": self.rows_inserted,
            "last_error": self.last_error,
        }

    def _run(self):
        while not self._shutdown.is_set():
            try:
                command.upgrade(Config(ALEMBIC_INI), "head")
                # Connection settings come from the PG* environment variables.
                with psycopg.connect(autocommit=True, connect_timeout=5) as connection:
                    log.info("Migrations are up to date. Writing to api.user_traffic.")
                    self._generate(connection)
            except Exception as error:  # Keep the thread alive and report the problem.
                self.last_error = str(error).strip()
                log.error("Retrying in %s seconds: %s", RETRY_SECONDS, self.last_error)
                self._shutdown.wait(RETRY_SECONDS)

    def _generate(self, connection):
        simulator = TrafficSimulator()
        while True:
            self._running.wait()
            # Random gaps that average out to the configured rate.
            if self._shutdown.wait(random.expovariate(self.rows_per_second)):
                return
            if not self._running.is_set():
                continue
            connection.execute(INSERT, simulator.next_page_view())
            self.last_error = None
            if self.max_rows and self.rows_inserted % TRIM_EVERY_ROWS == 0:
                connection.execute(TRIM, (self.max_rows,))
            self.rows_inserted += 1
