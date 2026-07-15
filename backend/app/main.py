from fastapi import FastAPI

from app.api import (
    routes_auth,
    routes_drive,
    routes_import,
    routes_ingest,
    routes_items,
    routes_librarian,
    routes_search,
)

app = FastAPI(title="Archivist API", version="0.1.0")

app.include_router(routes_auth.router)
app.include_router(routes_ingest.router)
app.include_router(routes_items.router)
app.include_router(routes_search.router)
app.include_router(routes_librarian.router)
app.include_router(routes_import.router)
app.include_router(routes_drive.router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
