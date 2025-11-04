from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .prisma_client import connect as prisma_connect, disconnect as prisma_disconnect
from .seed_prisma import seed_static
from .routers import health, users, taxonomy, prompts, leaderboard


def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name)

    # CORS
    origins = settings.api_cors_origins or []
    # Always allow chrome extension origins and common dev ports
    origins.extend([
        "chrome-extension://*",
        "http://localhost:3000",
        "http://localhost:3001",
        "http://localhost:5173",
        "http://localhost:8001",  # Auth service
    ])
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"]
    )

    # Routers (auth is now handled by separate auth service)
    app.include_router(health.router)
    app.include_router(users.router)
    app.include_router(taxonomy.router)
    app.include_router(prompts.router)
    app.include_router(leaderboard.router)

    return app


app = create_app()

@app.on_event("startup")
async def on_startup():
    await prisma_connect()
    await seed_static()

@app.on_event("shutdown")
async def on_shutdown():
    await prisma_disconnect()


