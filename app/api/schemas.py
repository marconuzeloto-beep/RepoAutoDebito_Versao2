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
