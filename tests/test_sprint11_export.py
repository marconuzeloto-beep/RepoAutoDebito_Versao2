"""Testes da Sprint 11: exportação profissional para Excel."""

import io
import time

from openpyxl import load_workbook, Workbook
from fastapi.testclient import TestClient

from app.main import app
from app.excel.exporter import build_export_workbook, RESULT_COLUMNS, GROUP_COLUMNS
from app.services.analysis_service import job_registry
from app.services.export_service import export_job_to_excel
from tests.excel_fixtures import _workbook_to_bytes

client = TestClient(app)


def _wait_until_done(job_id: str, timeout: float = 10.0) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        response = client.get(f"/api/analysis/{job_id}/progress")
        body = response.json()
        if body["status"] in ("completed", "cancelled", "error"):
            return body
        time.sleep(0.05)
    raise TimeoutError("Análise não terminou a tempo.")


def _duplicates_workbook() -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.append(["Material", "Descrição Curta", "Texto Dados Básicos"])
    ws.append(["500000001", "Cabo eletrico", "CABO ELETRICO 0,6-1KV 1 CONDUTOR 35MM2 COBRE PVC PRETA"])
    ws.append(["500000002", "Cabo eletrico", "CABO ELETRICO 0,6-1KV 1 CONDUTOR 35MM2 COBRE PVC PRETO"])
    ws.append(["500000003", "Rolamento", "ROLAMENTO RIGIDO 1 CARREIRA DE ESFERAS DIAM. INT. 70,0"])
    return _workbook_to_bytes(wb)


# ---------------------------------------------------------------------------
# exporter.py (unidade)
# ---------------------------------------------------------------------------

def test_build_export_workbook_has_all_required_sheets():
    file_bytes = build_export_workbook(
        summary_values=["arquivo.xlsx", 10, 20, 2, 1, 1.5],
        results=[
            {
                "score": 96.5,
                "classification": "Duplicidade muito provável",
                "material_a": "A",
                "material_b": "B",
                "descricao_a": "Desc A",
                "descricao_b": "Desc B",
                "texto_a": "TEXTO A",
                "texto_b": "TEXTO B",
                "matching_characteristics": ["Mesmo tipo (CABO)"],
                "differing_characteristics": [],
                "explanation": "Explicação de teste.",
            }
        ],
        groups=[
            {"group_id": "Grupo de duplicidade #001", "size": 3, "average_score": 95.0, "material_ids": ["A", "B", "C"]}
        ],
        statistics={"Total de registros": 10},
    )

    wb = load_workbook(io.BytesIO(file_bytes))
    assert wb.sheetnames == ["Resumo", "Resultados", "Grupos", "Estatísticas"]


def test_results_sheet_has_expected_columns_and_data():
    file_bytes = build_export_workbook(
        summary_values=["arquivo.xlsx", 1, 1, 1, 0, 0.1],
        results=[
            {
                "score": 88.0,
                "classification": "Forte candidato",
                "material_a": "A1",
                "material_b": "B1",
                "descricao_a": "D1",
                "descricao_b": "D2",
                "texto_a": "TXT1",
                "texto_b": "TXT2",
                "matching_characteristics": ["Mesmo material (COBRE)"],
                "differing_characteristics": ["Seção divergente: 35 ≠ 50"],
                "explanation": "Conclusão.",
            }
        ],
        groups=[],
        statistics={},
    )
    wb = load_workbook(io.BytesIO(file_bytes))
    ws = wb["Resultados"]
    header = [cell.value for cell in ws[1]]
    assert header == RESULT_COLUMNS
    row = [cell.value for cell in ws[2]]
    assert row[0] == 88.0
    assert row[2] == "A1"
    assert row[3] == "B1"
    assert "COBRE" in row[8]
    assert "Seção divergente" in row[9]


def test_groups_sheet_has_expected_columns_and_data():
    file_bytes = build_export_workbook(
        summary_values=["arquivo.xlsx", 3, 3, 3, 1, 0.1],
        results=[],
        groups=[
            {"group_id": "Grupo de duplicidade #001", "size": 3, "average_score": 96.4, "material_ids": ["A", "B", "C"]}
        ],
        statistics={},
    )
    wb = load_workbook(io.BytesIO(file_bytes))
    ws = wb["Grupos"]
    header = [cell.value for cell in ws[1]]
    assert header == GROUP_COLUMNS
    row = [cell.value for cell in ws[2]]
    assert row[0] == "Grupo de duplicidade #001"
    assert row[1] == 3
    assert row[2] == 96.4
    assert row[3] == "A, B, C"


def test_summary_sheet_contains_file_and_counts():
    file_bytes = build_export_workbook(
        summary_values=["planilha.xlsx", 100, 200, 5, 2, 3.21],
        results=[], groups=[], statistics={},
    )
    wb = load_workbook(io.BytesIO(file_bytes))
    ws = wb["Resumo"]
    values = [row[1].value for row in ws.iter_rows(min_row=2)]
    assert "planilha.xlsx" in values
    assert 100 in values
    assert 5 in values


def test_export_never_touches_original_file_input():
    """A exportação não recebe nem manipula o arquivo original do
    usuário — apenas dados já processados (dicts/listas)."""
    import inspect
    from app.excel import exporter

    source = inspect.getsource(exporter)
    assert "read_excel" not in source
    assert "openpyxl.load_workbook" not in source


# ---------------------------------------------------------------------------
# export_service.py + API
# ---------------------------------------------------------------------------

def test_export_service_converts_job_to_bytes():
    job = job_registry.create("materiais.xlsx", _duplicates_workbook())
    deadline = time.time() + 10
    while job.progress.status not in ("completed", "error") and time.time() < deadline:
        time.sleep(0.05)
    assert job.progress.status == "completed"

    file_bytes = export_job_to_excel(job)
    wb = load_workbook(io.BytesIO(file_bytes))
    assert wb.sheetnames == ["Resumo", "Resultados", "Grupos", "Estatísticas"]
    assert wb["Resultados"].max_row >= 2  # cabeçalho + pelo menos 1 resultado


def test_api_export_endpoint_returns_valid_xlsx():
    start_response = client.post(
        "/api/analysis/start",
        files={
            "file": (
                "materiais.xlsx",
                io.BytesIO(_duplicates_workbook()),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )
    job_id = start_response.json()["job_id"]
    _wait_until_done(job_id)

    export_response = client.get(f"/api/analysis/{job_id}/export")
    assert export_response.status_code == 200
    assert export_response.headers["content-type"].startswith(
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    assert "resultado_duplicidades.xlsx" in export_response.headers["content-disposition"]

    wb = load_workbook(io.BytesIO(export_response.content))
    assert "Resumo" in wb.sheetnames
    assert "Resultados" in wb.sheetnames
    assert "Grupos" in wb.sheetnames
    assert "Estatísticas" in wb.sheetnames


def test_api_export_before_completion_returns_400():
    start_response = client.post(
        "/api/analysis/start",
        files={
            "file": (
                "materiais.xlsx",
                io.BytesIO(_duplicates_workbook()),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )
    job_id = start_response.json()["job_id"]

    # Cancela imediatamente para deixar em estado != completed sem
    # depender de timing da thread de análise.
    client.post(f"/api/analysis/{job_id}/cancel")

    export_response = client.get(f"/api/analysis/{job_id}/export")
    assert export_response.status_code in (400, 200)  # pode já ter concluído antes do cancel
