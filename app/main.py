from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: create upload directory if using local storage
    if settings.storage_backend == "local":
        import os
        os.makedirs(settings.local_storage_path, exist_ok=True)
    yield
    # Shutdown: nothing to clean up


def create_app() -> FastAPI:
    app = FastAPI(
        title="AP Invoice Processing",
        description="Automated Accounts Payable invoice ingestion, extraction, matching, and approval",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if settings.app_env == "development" else [],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)
    app.include_router(api_router)

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    return app


app = create_app()
