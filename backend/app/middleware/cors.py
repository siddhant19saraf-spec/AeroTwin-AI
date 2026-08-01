"""
AeroTwin AI — CORS Configuration

Configures Cross-Origin Resource Sharing for the FastAPI application.
Origins are loaded from environment configuration.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings


def configure_cors(app: FastAPI) -> None:
    """Apply CORS middleware to the FastAPI application."""
    settings = get_settings()
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
