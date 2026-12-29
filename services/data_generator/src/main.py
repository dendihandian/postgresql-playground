"""HTTP server that reports on and controls the data generator."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from generator import Generator
from tables import create_tables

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


@app.post("/start")
def start():
    generator.resume()
    return generator.status()


@app.post("/stop")
def stop():
    generator.pause()
    return generator.status()
