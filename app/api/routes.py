"""Rotas da API."""

from __future__ import annotations

from fastapi import APIRouter

from app.config.settings import settings
from app.config.logging_config import get_logger
from app.api.schemas import HealthResponse, StatusResponse

logger = get_logger(__name__)

router = APIRouter(prefix="/api", tags=["api"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Endpoint simples de verificação de saúde do servidor."""
    return HealthResponse(status="ok")


@router.get("/status", response_model=StatusResponse)
def status() -> StatusResponse:
    """Retorna informações gerais de status da aplicação."""
    logger.debug("Consulta de status realizada.")
    return StatusResponse(
        app_name=settings.app_name,
        version=settings.app_version,
        status="ONLINE",
    )
