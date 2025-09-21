#!/usr/bin/env python3
"""
FastAPI application for Novitas healthcare model inference and retrieval.

This API provides endpoints for:
- Querying healthcare knowledge base
- Chat completion with healthcare models
- Model health checks and monitoring
"""

import logging
import os
from contextlib import asynccontextmanager
from typing import Dict, List

import mlflow
import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# from api.routers import chat, health, models, query  # TODO: Implement routers

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class Settings:
    """Application settings."""

    app_name: str = "Novitas Healthcare API"
    app_version: str = "1.0.0"
    debug: bool = os.getenv("DEBUG", "false").lower() == "true"
    cors_allowed_origins: List[str] = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
    mlflow_experiment_tracking_uri: str = os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000")


settings = Settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting Novitas Healthcare API...")

    # Initialize MLflow
    mlflow.set_tracking_uri(settings.mlflow_experiment_tracking_uri)

    # Load models (this would be done here in production)
    logger.info("Loading healthcare models...")

    yield

    # Shutdown
    logger.info("Shutting down Novitas Healthcare API...")


# Create FastAPI app
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Healthcare knowledge base and model inference API for Novitas Health Concierge",
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers (TODO: Implement routers)
# app.include_router(query.router, prefix="/api/v1", tags=["query"])
# app.include_router(chat.router, prefix="/api/v1", tags=["chat"])
# app.include_router(health.router, prefix="/api/v1", tags=["health"])
# app.include_router(models.router, prefix="/api/v1", tags=["models"])


@app.get("/")
async def healthcare_api_root():
    """Root endpoint."""
    return {"message": "Novitas Healthcare API", "version": settings.app_version, "status": "healthy"}


@app.get("/health")
async def api_health_check():
    """Health check endpoint."""
    return {"status": "healthy", "version": settings.app_version, "mlflow_connected": mlflow.get_tracking_uri() is not None}


@app.exception_handler(Exception)
async def global_exception_handler(http_request, exception):
    """Global exception handler."""
    logger.error(f"Unhandled exception: {exception}")
    return JSONResponse(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, content={"detail": "Internal server error"})


if __name__ == "__main__":
    uvicorn.run(
        "api.main:app",
        host=os.getenv("API_HOST", os.getenv("HEALTHCARE_API_HOST", "0.0.0.0")),
        port=int(os.getenv("API_PORT", os.getenv("HEALTHCARE_API_PORT", "8000"))),
        reload=settings.debug,
        workers=int(os.getenv("API_WORKERS", os.getenv("HEALTHCARE_API_WORKERS", "1"))),
    )
