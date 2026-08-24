"""Helpers para gerar planilhas de teste (.xlsx) em memória."""

from __future__ import annotations

import io

from openpyxl import Workbook

VALID_HEADERS = [
    "Material",
    "Descrição Curta",
    "UM Básica",
    "UM Pedido",
    "Tipo Material",
    "Nº Antigo",
    "Texto Pedido Compr...",
    "Texto Dados Básicos",
]


def _workbook_to_bytes(wb: Workbook) -> bytes:
    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def build_valid_workbook(num_rows: int = 5) -> bytes:
    """Planilha com estrutura válida e todos os campos preenchidos."""
    wb = Workbook()
    ws = wb.active
    ws.append(VALID_HEADERS)
    for i in range(1, num_rows + 1):
        ws.append(
            [
                f"50000{i:04d}",
                f"Cabo eletrico {i}",
                "M",
                "M",
                "MATERIA PRIMA",
                f"OLD{i}",
                "Texto de pedido de compras",
                f"CABO ELETRICO 0,6-1KV 1 CONDUTOR {i}MM2 COBRE PVC PRETA",
            ]
        )
    return _workbook_to_bytes(wb)


def build_missing_column_workbook() -> bytes:
    """Planilha sem a coluna 'Texto Dados Básicos' (obrigatória)."""
    wb = Workbook()
    ws = wb.active
    headers = [h for h in VALID_HEADERS if h != "Texto Dados Básicos"]
    ws.append(headers)
    ws.append(["500001", "Cabo eletrico", "M", "M", "MATERIA PRIMA", "OLD1", "Texto pedido"])
    return _workbook_to_bytes(wb)


def build_empty_cells_workbook() -> bytes:
    """Planilha válida estruturalmente, mas com células vazias em campos
    obrigatórios."""
    wb = Workbook()
    ws = wb.active
    ws.append(VALID_HEADERS)
    ws.append(
        ["500001", "Cabo eletrico", "M", "M", "MATERIA PRIMA", "OLD1", "Texto pedido",
         "CABO ELETRICO 35MM2 COBRE"]
    )
    ws.append(["500002", "Cabo eletrico 2", "M", "M", "MATERIA PRIMA", "OLD2", "Texto pedido", None])
    ws.append([None, "Cabo eletrico 3", "M", "M", "MATERIA PRIMA", "OLD3", "Texto pedido",
               "CABO ELETRICO 50MM2 COBRE"])
    return _workbook_to_bytes(wb)


def build_special_characters_workbook() -> bytes:
    """Planilha com acentos, símbolos e caracteres especiais nos textos."""
    wb = Workbook()
    ws = wb.active
    ws.append(VALID_HEADERS)
    ws.append(
        [
            "500010",
            "Retentor ELÉTRICO°",
            "UN",
            "UN",
            "MATÉRIA-PRIMA",
            "OLD10",
            "Texto c/ vírgula, ponto. e \"aspas\"",
            "RETENTOR DIMENSÃO: DIÂM. INT. 60,00 X DIÂM. EXT. 80,00 X ALT. 10,00MM "
            "MATERIAL: BORRACHA NITRÍLICA — 100% & Ref.#123",
        ]
    )
    return _workbook_to_bytes(wb)


def build_many_records_workbook(num_rows: int = 2000) -> bytes:
    """Planilha com muitos registros, para teste de volume."""
    return build_valid_workbook(num_rows=num_rows)


def build_header_with_offset_workbook() -> bytes:
    """Planilha em que o cabeçalho não está na primeira linha (linha de
    título antes do cabeçalho real)."""
    wb = Workbook()
    ws = wb.active
    ws.append(["Relatório de Materiais - Extração 2026"])
    ws.append([])
    ws.append(VALID_HEADERS)
    ws.append(
        ["500020", "Cabo eletrico", "M", "M", "MATERIA PRIMA", "OLD20", "Texto pedido",
         "CABO ELETRICO 16MM2 COBRE PVC AZUL"]
    )
    return _workbook_to_bytes(wb)
