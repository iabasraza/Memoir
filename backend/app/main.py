from contextlib import asynccontextmanager
from collections.abc import AsyncIterator
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, SessionLocal, engine
from .routers.auth import ensure_demo_seed, router as auth_router
from .routers.memories import router as memories_router
from .routers.storage import router as storage_router


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(bind=engine)
    if os.getenv("MEMOIR_SEED_DEMO", "1") == "1":
        with SessionLocal() as db:
            ensure_demo_seed(db)
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="Memoir Memory Service", version="0.2.0", lifespan=lifespan)

    allowed_origins = os.getenv(
        "CORS_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    ).split(",")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[origin.strip() for origin in allowed_origins if origin.strip()],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health", tags=["health"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(auth_router)
    app.include_router(memories_router)
    app.include_router(storage_router)
    return app


app = create_app()
