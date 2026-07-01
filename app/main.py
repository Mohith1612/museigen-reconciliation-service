import logging

from fastapi import FastAPI

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Museigen Reconciliation Service")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
