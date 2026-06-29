"""CodeLume — FastAPI entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import engine, Base
from app.api.auth import router as auth_router
from app.api.code import router as code_router
from app.api.ws import router as ws_router
from app.api.learn import router as learn_router
from app.api.compiler import router as compiler_router
from app.api.explainer import router as explainer_router

# Create all tables (development convenience — Alembic used for migrations)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="A web-based code learning platform with step-by-step execution tracing.",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(auth_router)
app.include_router(code_router)
app.include_router(ws_router)
app.include_router(learn_router)
app.include_router(compiler_router)
app.include_router(explainer_router)


@app.get("/", tags=["Health"])
def health_check():
    return {"status": "ok", "app": settings.APP_NAME, "version": settings.APP_VERSION}
