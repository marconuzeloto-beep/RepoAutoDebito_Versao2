"""Exportação profissional dos resultados da análise para Excel.

Este módulo trabalha apenas com dados primitivos (dicts/listas), sem
depender das dataclasses de `app.services.analysis_service` — a
orquestração de "o que exportar" fica em `app.services.export_service`,
mantendo este módulo focado exclusivamente na escrita do arquivo .xlsx.

O arquivo Excel ORIGINAL do usuário nunca é lido, modificado ou
sobrescrito por este módulo: aqui só é gerado um novo arquivo de saída.
"""

from __future__ import annotations

import io

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

_HEADER_FONT = Font(bold=True)

RESULT_COLUMNS = [
    "Score",
    "Classificação",
    "Material A",
    "Material B",
    "Descrição A",
    "Descrição B",
    "Texto Dados Básicos A",
    "Texto Dados Básicos B",
    "Características coincidentes",
    "Características divergentes",
    "Explicação",
]

GROUP_COLUMNS = ["Grupo", "Quantidade de materiais", "Score médio (%)", "Materiais"]

SUMMARY_ROWS = [
    "Arquivo analisado",
    "Quantidade de registros",
    "Pares candidatos avaliados",
    "Duplicidades encontradas (score ≥ limiar)",
    "Grupos de duplicidade (3+ materiais)",
    "Tempo de processamento (s)",
]


def _autofit_columns(worksheet, max_width: int = 60) -> None:
    for col_idx, column_cells in enumerate(worksheet.columns, start=1):
        length = max((len(str(cell.value)) for cell in column_cells if cell.value is not None), default=10)
        worksheet.column_dimensions[get_column_letter(col_idx)].width = min(max_width, max(10, length + 2))


def _write_header(worksheet, headers: list[str]) -> None:
    worksheet.append(headers)
    for cell in worksheet[1]:
        cell.font = _HEADER_FONT


def build_summary_sheet(workbook: Workbook, summary_values: list) -> None:
    ws = workbook.active
    ws.title = "Resumo"
    ws.append(["Métrica", "Valor"])
    for cell in ws[1]:
        cell.font = _HEADER_FONT
    for label, value in zip(SUMMARY_ROWS, summary_values):
        ws.append([label, value])
    _autofit_columns(ws)


def build_results_sheet(workbook: Workbook, results: list[dict]) -> None:
    ws = workbook.create_sheet("Resultados")
    _write_header(ws, RESULT_COLUMNS)
    for r in results:
        ws.append(
            [
                r["score"],
                r["classification"],
                r["material_a"],
                r["material_b"],
                r.get("descricao_a") or "",
                r.get("descricao_b") or "",
                r.get("texto_a") or "",
                r.get("texto_b") or "",
                "; ".join(r.get("matching_characteristics", [])),
                "; ".join(r.get("differing_characteristics", [])),
                r.get("explanation") or "",
            ]
        )
    _autofit_columns(ws)


def build_groups_sheet(workbook: Workbook, groups: list[dict]) -> None:
    ws = workbook.create_sheet("Grupos")
    _write_header(ws, GROUP_COLUMNS)
    for g in groups:
        ws.append(
            [
                g["group_id"],
                g["size"],
                g["average_score"],
                ", ".join(g["material_ids"]),
            ]
        )
    _autofit_columns(ws)


def build_statistics_sheet(workbook: Workbook, statistics: dict) -> None:
    ws = workbook.create_sheet("Estatísticas")
    _write_header(ws, ["Métrica", "Valor"])
    for label, value in statistics.items():
        ws.append([label, value])
    _autofit_columns(ws)


def build_export_workbook(
    summary_values: list,
    results: list[dict],
    groups: list[dict],
    statistics: dict,
) -> bytes:
    """Monta o workbook completo (Resumo, Resultados, Grupos,
    Estatísticas) e retorna os bytes do arquivo .xlsx gerado."""
    workbook = Workbook()
    build_summary_sheet(workbook, summary_values)
    build_results_sheet(workbook, results)
    build_groups_sheet(workbook, groups)
    build_statistics_sheet(workbook, statistics)

    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
