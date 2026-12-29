"""HTTP server that reports on and controls the data generator."""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI

from generator import Generator

generator = Generator(
    rows_per_second=float(os.environ.get("ROWS_PER_SECOND") or 1),
    max_rows=int(os.environ.get("MAX_ROWS") or 100_000),
)


@asynccontextmanager
async def lifespan(_app):
    generator.launch()
    yield
    generator.shutdown()


app = FastAPI(title="Data generator", lifespan=lifespan)


@app.get("/")
def status():
    return generator.status()


@app.post("/start")
def start():
    generator.resume()
    return generator.status()


@app.post("/stop")
def stop():
    generator.pause()
    return generator.status()
