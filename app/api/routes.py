"""Rotas da API."""

from __future__ import annotations

from fastapi import APIRouter, UploadFile, File, HTTPException

from app.config.settings import settings
from app.config.logging_config import get_logger
from app.api.schemas import (
    HealthResponse,
    StatusResponse,
    ExcelValidationResponse,
    ColumnInfo,
)
from app.excel.reader import read_excel, ExcelReadError
from app.excel.validator import validate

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


@router.post("/excel/validate", response_model=ExcelValidationResponse)
async def validate_excel(file: UploadFile = File(...)) -> ExcelValidationResponse:
    """Recebe um arquivo .xlsx, valida sua estrutura e retorna um resumo.

    Não persiste o arquivo em disco: a leitura é feita inteiramente em
    memória e os dados originais não são alterados.
    """
    filename = file.filename or ""
    if not filename.lower().endswith(".xlsx"):
        logger.warning("Upload rejeitado: extensão inválida (%s)", filename)
        raise HTTPException(
            status_code=400,
            detail="Extensão inválida. Envie um arquivo .xlsx.",
        )

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Arquivo vazio.")

    logger.info("Recebido arquivo para validação: %s (%d bytes)", filename, len(file_bytes))

    try:
        df = read_excel(file_bytes)
    except ExcelReadError as exc:
        logger.error("Falha ao ler o arquivo %s: %s", filename, exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    result = validate(df)

    return ExcelValidationResponse(
        filename=filename,
        total_records=result.total_records,
        columns=[
            ColumnInfo(field=c.field, label=c.label, header=c.header, found=c.found)
            for c in result.columns
        ],
        missing_required_columns=result.missing_required,
        empty_cells=result.empty_cells,
        warnings=result.warnings,
        is_valid=result.is_valid,
    )
