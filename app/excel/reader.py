"""Leitura de arquivos Excel: detecção de cabeçalho e carga em DataFrame."""

from __future__ import annotations

import io
import re
import unicodedata

import pandas as pd
from openpyxl import load_workbook

from app.config.logging_config import get_logger

logger = get_logger(__name__)

MAX_HEADER_SCAN_ROWS = 15
MIN_HEADER_MATCHES = 2

# Tokens usados apenas para RECONHECER a linha de cabeçalho (heurística),
# não para mapear colunas — o mapeamento fica a cargo do validator.py.
_HEADER_HINT_TOKENS = {
    "MATERIAL",
    "DESCRICAO CURTA",
    "TEXTO DADOS BASICOS",
    "UM BASICA",
    "UM PEDIDO",
    "TIPO MATERIAL",
}


class ExcelReadError(Exception):
    """Erro ao ler ou interpretar o arquivo Excel."""


def normalize_header(text) -> str:
    """Normaliza um texto de cabeçalho para comparação (maiúsculas, sem
    acentos, espaços colapsados, sem pontuação de borda)."""
    if text is None:
        return ""
    text = str(text)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.upper()
    text = re.sub(r"[.…]+$", "", text.strip())
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _detect_header_row(file_bytes: bytes) -> int:
    """Retorna o índice (0-based) da linha que mais provavelmente é o
    cabeçalho, procurando nas primeiras `MAX_HEADER_SCAN_ROWS` linhas.
    """
    try:
        workbook = load_workbook(io.BytesIO(file_bytes), read_only=True, data_only=True)
        sheet = workbook.active
    except Exception as exc:  # noqa: BLE001
        raise ExcelReadError(f"Não foi possível abrir o arquivo Excel: {exc}") from exc

    best_row_idx = 0
    best_score = -1

    for row_idx, row in enumerate(sheet.iter_rows(max_row=MAX_HEADER_SCAN_ROWS, values_only=True)):
        normalized_cells = {normalize_header(cell) for cell in row if cell is not None}
        score = sum(1 for token in _HEADER_HINT_TOKENS if token in normalized_cells)
        if score > best_score:
            best_score = score
            best_row_idx = row_idx

    workbook.close()

    if best_score < MIN_HEADER_MATCHES:
        logger.warning(
            "Não foi possível identificar a linha de cabeçalho com confiança "
            "(melhor score=%s). Assumindo a primeira linha (0) como cabeçalho.",
            best_score,
        )
        return 0

    return best_row_idx


def read_excel(file_bytes: bytes) -> pd.DataFrame:
    """Lê os bytes de um arquivo .xlsx e retorna um DataFrame com o
    cabeçalho corretamente identificado.

    Todos os valores são lidos como texto (dtype=str) para preservar os
    dados originais e evitar conversões numéricas indesejadas (ex.: códigos
    de material, medidas com vírgula).
    """
    header_row = _detect_header_row(file_bytes)

    try:
        df = pd.read_excel(
            io.BytesIO(file_bytes),
            header=header_row,
            dtype=str,
            engine="openpyxl",
        )
    except Exception as exc:  # noqa: BLE001
        raise ExcelReadError(f"Não foi possível interpretar a planilha: {exc}") from exc

    # Remove colunas completamente sem nome (comuns em planilhas exportadas
    # com formatação extra) e linhas totalmente vazias.
    df = df.loc[:, ~df.columns.astype(str).str.match(r"^Unnamed.*")]
    df = df.dropna(how="all")

    df.columns = [str(c).strip() for c in df.columns]

    return df.reset_index(drop=True)
