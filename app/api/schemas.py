"""Modelos Pydantic (schemas) das respostas da API."""

from __future__ import annotations

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str


class StatusResponse(BaseModel):
    app_name: str
    version: str
    status: str
