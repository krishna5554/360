import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import inspect

from .db import SessionLocal, engine
from .routers import admin, auth, home, recon, timesheets, users


def create_app() -> FastAPI:
    app = FastAPI(title="Project 360 API", version="1.0.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_origin_regex=r"https://.*\.app\.github\.dev",
        allow_methods=["*"],
        allow_headers=["*"],
    )
    for r in (auth, users, admin, timesheets, recon, home):
        app.include_router(r.router)

    @app.get("/api/health")
    def health():
        return {"ok": True}

    @app.on_event("startup")
    def ensure_seeded():
        if not inspect(engine).has_table("users"):
            from .seed import reset

            with SessionLocal() as db:
                reset(engine, db)

    static = os.environ.get("P360_STATIC_DIR")
    if static and Path(static).is_dir():
        app.mount("/assets", StaticFiles(directory=Path(static) / "assets"), name="assets")

        @app.get("/{path:path}", include_in_schema=False)
        def spa(path: str):
            root = Path(static).resolve()
            f = (root / path).resolve()
            ok = path and f.is_file() and f.is_relative_to(root)
            return FileResponse(f if ok else root / "index.html")

    return app


app = create_app()
