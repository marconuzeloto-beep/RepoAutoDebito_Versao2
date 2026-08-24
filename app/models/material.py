"""Modelo interno de um registro de material lido do Excel."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class MaterialRecord:
    """Representa um registro de material extraído da planilha.

    `texto_dados_basicos` é o campo principal de análise (Sprints futuras).
    `material_id` é apenas o identificador do registro, não uma
    característica técnica. `Nº Antigo` deliberadamente não faz parte deste
    modelo: não deve ser utilizado na análise de duplicidades.
    """

    material_id: str
    texto_dados_basicos: Optional[str]
    descricao_curta: Optional[str] = None
    unidade_basica: Optional[str] = None
    unidade_pedido: Optional[str] = None
    tipo_material: Optional[str] = None
    texto_pedido: Optional[str] = None

    row_number: int = 0
    """Número da linha original na planilha (1-based, útil para diagnóstico)."""
