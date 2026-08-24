"""Rotas da API."""

from __future__ import annotations

from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import Response

from app.config.settings import settings
from app.config.logging_config import get_logger
from app.api.schemas import (
    HealthResponse,
    StatusResponse,
    ExcelValidationResponse,
    ColumnInfo,
    AnalysisStartResponse,
    AnalysisProgressResponse,
    AnalysisResultsResponse,
    PairResultResponse,
    PairDetailResponse,
    AnalysisGroupsResponse,
    DuplicateGroupResponse,
)
from app.excel.reader import read_excel, ExcelReadError
from app.excel.validator import validate
from app.services.analysis_service import job_registry, AnalysisJob
from app.services.export_service import export_job_to_excel

logger = get_logger(__name__)


def _get_job_or_404(job_id: str) -> AnalysisJob:
    job = job_registry.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Análise não encontrada.")
    return job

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


@router.post("/analysis/start", response_model=AnalysisStartResponse)
async def start_analysis(file: UploadFile = File(...)) -> AnalysisStartResponse:
    """Inicia uma análise de duplicidades em background e retorna
    imediatamente um `job_id` para acompanhamento do progresso."""
    filename = file.filename or ""
    if not filename.lower().endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="Extensão inválida. Envie um arquivo .xlsx.")

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Arquivo vazio.")

    try:
        # Validação rápida e síncrona apenas para falhar cedo em caso de
        # arquivo corrompido, antes de iniciar a thread de background.
        read_excel(file_bytes)
    except ExcelReadError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    job = job_registry.create(filename=filename, file_bytes=file_bytes)
    logger.info("Análise iniciada: job_id=%s arquivo=%s", job.job_id, filename)

    return AnalysisStartResponse(job_id=job.job_id, filename=filename, total_records=0)


@router.get("/analysis/{job_id}/progress", response_model=AnalysisProgressResponse)
def get_analysis_progress(job_id: str) -> AnalysisProgressResponse:
    job = _get_job_or_404(job_id)
    p = job.progress
    return AnalysisProgressResponse(
        status=p.status,
        total_records=p.total_records,
        total_candidate_pairs=p.total_candidate_pairs,
        processed_pairs=p.processed_pairs,
        duplicates_found=p.duplicates_found,
        progress_percent=p.progress_percent,
        error_message=p.error_message,
        elapsed_seconds=p.elapsed_seconds,
    )


@router.post("/analysis/{job_id}/cancel")
def cancel_analysis(job_id: str) -> dict:
    job = _get_job_or_404(job_id)
    job.cancel()
    logger.info("Cancelamento solicitado: job_id=%s", job_id)
    return {"status": "cancel_requested"}


@router.get("/analysis/{job_id}/results", response_model=AnalysisResultsResponse)
def get_analysis_results(job_id: str) -> AnalysisResultsResponse:
    job = _get_job_or_404(job_id)
    results = [
        PairResultResponse(
            index=idx,
            material_a=r.material_a,
            material_b=r.material_b,
            score=r.score,
            classification=r.classification,
        )
        for idx, r in enumerate(job.results)
    ]
    return AnalysisResultsResponse(total=len(results), results=results)


@router.get("/analysis/{job_id}/results/{index}", response_model=PairDetailResponse)
def get_analysis_result_detail(job_id: str, index: int) -> PairDetailResponse:
    job = _get_job_or_404(job_id)
    if index < 0 or index >= len(job.results):
        raise HTTPException(status_code=404, detail="Resultado não encontrado.")
    r = job.results[index]
    return PairDetailResponse(
        material_a=r.material_a,
        material_b=r.material_b,
        texto_a=r.texto_a,
        texto_b=r.texto_b,
        score=r.score,
        classification=r.classification,
        matching_characteristics=r.matching_characteristics,
        differing_characteristics=r.differing_characteristics,
        explanation=r.explanation,
    )


@router.get("/analysis/{job_id}/groups", response_model=AnalysisGroupsResponse)
def get_analysis_groups(job_id: str) -> AnalysisGroupsResponse:
    job = _get_job_or_404(job_id)
    groups = [
        DuplicateGroupResponse(
            group_id=g.group_id,
            material_ids=g.material_ids,
            size=g.size,
            average_score=g.average_score,
        )
        for g in job.groups
    ]
    return AnalysisGroupsResponse(total=len(groups), groups=groups)


@router.get("/analysis/{job_id}/export")
def export_analysis(job_id: str) -> Response:
    """Gera e retorna o arquivo `resultado_duplicidades.xlsx` com as abas
    Resumo, Resultados, Grupos e Estatísticas. Não altera o arquivo Excel
    original enviado pelo usuário."""
    job = _get_job_or_404(job_id)
    if job.progress.status != "completed":
        raise HTTPException(status_code=400, detail="A análise ainda não foi concluída.")

    file_bytes = export_job_to_excel(job)
    logger.info("Exportação gerada: job_id=%s (%d bytes)", job_id, len(file_bytes))

    return Response(
        content=file_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="resultado_duplicidades.xlsx"'},
    )
