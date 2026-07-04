"""FastAPI dependencies. The store is built at startup and lives on app.state."""

from fastapi import Request

from app.repositories.store import EntityStore


def get_store(request: Request) -> EntityStore:
    return request.app.state.store
