from __future__ import annotations

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import config
from .ai import llm_available
from .routes import router

DATA_ROOT = config.DATA_ROOT


def create_app() -> FastAPI:
    app = FastAPI(title="Notebook2Report API", version="2.0.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=os.getenv("N2R_CORS_ORIGINS", "*").split(","),
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(router)
    return app


app = create_app()


@app.get("/api/health")
def health() -> dict[str, object]:
    return {"status": "ok", "llm_configured": llm_available(), "data_root": str(config.DATA_ROOT)}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.app:app", host="127.0.0.1", port=int(os.getenv("PORT", "8000")), reload=True)
