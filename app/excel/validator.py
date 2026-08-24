"""Validação da planilha: localização de colunas por nome e checagens."""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from app.config.logging_config import get_logger
from app.excel.reader import normalize_header
from app.models.material import MaterialRecord

logger = get_logger(__name__)

# Mapeamento campo canônico -> possíveis variações normalizadas de cabeçalho.
# A comparação é feita por igualdade ou, quando marcado com "prefix", por
# prefixo (útil para cabeçalhos truncados como "Texto Pedido Compr...").
COLUMN_ALIASES: dict[str, list[str]] = {
    "material": ["MATERIAL"],
    "descricao_curta": ["DESCRICAO CURTA", "DESC CURTA", "DESCRICAO"],
    "unidade_basica": ["UM BASICA", "UNIDADE BASICA", "UM BAS"],
    "unidade_pedido": ["UM PEDIDO", "UNIDADE DE PEDIDO", "UN PEDIDO"],
    "tipo_material": ["TIPO MATERIAL", "TIPO DE MATERIAL"],
    "texto_pedido": ["TEXTO PEDIDO COMPR", "TEXTO PEDIDO"],
    "texto_dados_basicos": ["TEXTO DADOS BASICOS", "TEXTO DADOS BASICO"],
}

# Coluna que existe na planilha mas NUNCA deve ser usada na análise.
IGNORED_COLUMN_ALIASES = ["N ANTIGO", "NO ANTIGO", "NUMERO ANTIGO"]

REQUIRED_FIELDS = ["material", "texto_dados_basicos"]

FIELD_LABELS = {
    "material": "Material",
    "descricao_curta": "Descrição Curta",
    "unidade_basica": "UM Básica",
    "unidade_pedido": "UM Pedido",
    "tipo_material": "Tipo Material",
    "texto_pedido": "Texto Pedido Compr...",
    "texto_dados_basicos": "Texto Dados Básicos",
}


@dataclass
class ColumnMatch:
    field: str
    label: str
    header: str | None
    found: bool


@dataclass
class ValidationResult:
    total_records: int
    columns: list[ColumnMatch]
    missing_required: list[str]
    empty_cells: dict[str, int]
    warnings: list[str] = field(default_factory=list)
    is_valid: bool = True


def _match_field(normalized_header: str) -> str | None:
    for field_name, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if normalized_header == alias or normalized_header.startswith(alias):
                return field_name
    return None


def locate_columns(df: pd.DataFrame) -> dict[str, str]:
    """Retorna um dicionário {campo_canonico: nome_original_da_coluna}."""
    column_map: dict[str, str] = {}
    for original_header in df.columns:
        normalized = normalize_header(original_header)
        field_name = _match_field(normalized)
        if field_name and field_name not in column_map:
            column_map[field_name] = original_header
    return column_map


def _has_ignored_column(df: pd.DataFrame) -> bool:
    for original_header in df.columns:
        normalized = normalize_header(original_header)
        if any(normalized == alias or normalized.startswith(alias) for alias in IGNORED_COLUMN_ALIASES):
            return True
    return False


def validate(df: pd.DataFrame) -> ValidationResult:
    """Executa as checagens da Sprint 2 sobre o DataFrame lido."""
    column_map = locate_columns(df)

    columns: list[ColumnMatch] = []
    for field_name, label in FIELD_LABELS.items():
        header = column_map.get(field_name)
        columns.append(
            ColumnMatch(field=field_name, label=label, header=header, found=header is not None)
        )

    missing_required = [
        FIELD_LABELS[f] for f in REQUIRED_FIELDS if f not in column_map
    ]

    empty_cells: dict[str, int] = {}
    for field_name, header in column_map.items():
        series = df[header]
        empty_count = int(series.isna().sum())
        empty_count += int(series.dropna().astype(str).str.strip().eq("").sum())
        empty_cells[FIELD_LABELS[field_name]] = empty_count

    warnings: list[str] = []

    if _has_ignored_column(df):
        warnings.append(
            "Coluna 'Nº Antigo' encontrada na planilha, mas será ignorada: "
            "não é utilizada na análise de duplicidades."
        )

    for field_name in REQUIRED_FIELDS:
        label = FIELD_LABELS[field_name]
        if field_name in column_map:
            count = empty_cells.get(label, 0)
            if count > 0:
                warnings.append(
                    f"Coluna obrigatória '{label}' possui {count} célula(s) vazia(s)."
                )

    if len(df) == 0:
        warnings.append("A planilha não contém nenhum registro de dados.")

    is_valid = len(missing_required) == 0 and len(df) > 0

    logger.info(
        "Validação concluída: %s registros, colunas_faltando=%s, avisos=%s",
        len(df),
        missing_required,
        len(warnings),
    )

    return ValidationResult(
        total_records=len(df),
        columns=columns,
        missing_required=missing_required,
        empty_cells=empty_cells,
        warnings=warnings,
        is_valid=is_valid,
    )


def build_material_records(df: pd.DataFrame) -> list[MaterialRecord]:
    """Constrói a lista de `MaterialRecord` a partir do DataFrame validado.

    Preserva os dados originais (sem normalização de texto — isso é
    responsabilidade da Sprint 3). Registros sem coluna "Material" mapeada
    usam string vazia como identificador.
    """
    column_map = locate_columns(df)

    def _get(row: pd.Series, field_name: str) -> str | None:
        header = column_map.get(field_name)
        if header is None:
            return None
        value = row.get(header)
        if pd.isna(value):
            return None
        value = str(value).strip()
        return value if value != "" else None

    records: list[MaterialRecord] = []
    for idx, row in df.iterrows():
        records.append(
            MaterialRecord(
                material_id=_get(row, "material") or "",
                texto_dados_basicos=_get(row, "texto_dados_basicos"),
                descricao_curta=_get(row, "descricao_curta"),
                unidade_basica=_get(row, "unidade_basica"),
                unidade_pedido=_get(row, "unidade_pedido"),
                tipo_material=_get(row, "tipo_material"),
                texto_pedido=_get(row, "texto_pedido"),
                row_number=int(idx) + 1,
            )
        )
    return records
