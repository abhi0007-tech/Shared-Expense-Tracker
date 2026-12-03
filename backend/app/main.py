"""Application composition and production frontend serving."""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from .dependencies import Db
from .routers import auth, expenses, groups, shopping

app = FastAPI(title="Shared Space · Shared Shopping & Expenses")
for router in (auth.router, groups.router, shopping.router, expenses.router):
    app.include_router(router)


@app.get("/api/health")
def health(db: Db):
    db.execute(text("SELECT 1"))
    return {"status": "ok"}


dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if dist.exists():
    app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    @app.get("/{path:path}")
    def frontend(path: str):
        if path.startswith("api/"):
            raise HTTPException(404, "Not found")
        return FileResponse(dist / "index.html")
