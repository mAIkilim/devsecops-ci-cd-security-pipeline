from typing import Annotated

from fastapi import FastAPI, Query, Request
from app.inventory import search_inventory

app = FastAPI(title="DevSecOps Inventory Lab", version="1.0.0", docs_url=None, redoc_url=None)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/items")
def list_items(name: Annotated[str, Query(max_length=100)] = ""):
    return {"items": search_inventory(name)}
