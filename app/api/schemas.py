"""Modelos Pydantic (schemas) das respostas da API."""

from __future__ import annotations

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str


class StatusResponse(BaseModel):
    app_name: str
    version: str
    status: str


class ColumnInfo(BaseModel):
    field: str
    label: str
    header: str | None
    found: bool


class ExcelValidationResponse(BaseModel):
    filename: str
    total_records: int
    columns: list[ColumnInfo]
    missing_required_columns: list[str]
    empty_cells: dict[str, int]
    warnings: list[str]
    is_valid: bool


class AnalysisStartResponse(BaseModel):
    job_id: str
    filename: str
    total_records: int


class AnalysisProgressResponse(BaseModel):
    status: str
    total_records: int
    total_candidate_pairs: int
    processed_pairs: int
    duplicates_found: int
    progress_percent: float
    error_message: str | None
    elapsed_seconds: float


class PairResultResponse(BaseModel):
    index: int
    material_a: str
    material_b: str
    score: float
    classification: str


class AnalysisResultsResponse(BaseModel):
    total: int
    results: list[PairResultResponse]


class PairDetailResponse(BaseModel):
    material_a: str
    material_b: str
    texto_a: str | None
    texto_b: str | None
    score: float
    classification: str
    matching_characteristics: list[str]
    differing_characteristics: list[str]
    explanation: str


class DuplicateGroupResponse(BaseModel):
    group_id: str
    material_ids: list[str]
    size: int
    average_score: float


class AnalysisGroupsResponse(BaseModel):
    total: int
    groups: list[DuplicateGroupResponse]
