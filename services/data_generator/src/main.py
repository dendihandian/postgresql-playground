"""HTTP server that reports on and controls the data generator."""

from contextlib import asynccontextmanager
from typing import Literal

import psycopg
from fastapi import FastAPI, HTTPException

from generator import Generator
from tables import TABLE_NAMES, create_tables

TableName = Literal[*TABLE_NAMES]

generator = Generator(create_tables())


@asynccontextmanager
async def lifespan(_app):
    generator.launch()
    yield
    generator.shutdown()


app = FastAPI(title="Data generator", lifespan=lifespan)


@app.get("/")
def status():
    return generator.status()


def set_paused(table, is_paused):
    try:
        generator.set_paused([table] if table else TABLE_NAMES, is_paused)
    except psycopg.Error as error:
        raise HTTPException(503, f"Could not save the setting: {error}") from error
    return generator.status()


@app.post("/pause")
def pause(table: TableName | None = None):
    """Pause one table, or all of them if none is given."""
    return set_paused(table, True)


@app.post("/resume")
def resume(table: TableName | None = None):
    """Resume one table, or all of them if none is given."""
    return set_paused(table, False)
