import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.entities import router as entities_router
from app.config import settings
from app.repositories.store import build_store

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Build the in-memory store once, at startup.
    app.state.store = build_store(settings)
    yield


app = FastAPI(title="Museigen Reconciliation Service", lifespan=lifespan)
app.include_router(entities_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
