"""Testes das Sprints 9 e 10: orquestração da análise (progresso,
cancelamento, resultados e explicações) via serviço e via API."""

import io
import time

from fastapi.testclient import TestClient

from app.main import app
from app.services.analysis_service import job_registry
from tests.excel_fixtures import _workbook_to_bytes
from openpyxl import Workbook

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
    """Duas linhas praticamente idênticas + uma bem diferente."""
    wb = Workbook()
    ws = wb.active
    ws.append(["Material", "Texto Dados Básicos"])
    ws.append(["500000001", "CABO ELETRICO 0,6-1KV 1 CONDUTOR 35MM2 COBRE PVC PRETA"])
    ws.append(["500000002", "CABO ELETRICO 0,6-1KV 1 CONDUTOR 35MM2 COBRE PVC PRETO"])
    ws.append(["500000003", "ROLAMENTO RIGIDO 1 CARREIRA DE ESFERAS DIAM. INT. 70,0"])
    return _workbook_to_bytes(wb)


def _three_duplicates_workbook() -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.append(["Material", "Texto Dados Básicos"])
    text = "RETENTOR DIAMETRO INTERNO 60,00 DIAMETRO EXTERNO 80,00 ALTURA 10,00 MATERIAL: BORRACHA"
    for i in range(3):
        ws.append([f"60000000{i}", text])
    return _workbook_to_bytes(wb)


def _start(file_bytes: bytes, filename: str = "materiais.xlsx"):
    return client.post(
        "/api/analysis/start",
        files={
            "file": (
                filename,
                io.BytesIO(file_bytes),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )


# ---------------------------------------------------------------------------
# Service-level
# ---------------------------------------------------------------------------

def test_job_registry_runs_analysis_in_background_and_completes():
    job = job_registry.create("materiais.xlsx", _duplicates_workbook())
    deadline = time.time() + 10
    while job.progress.status not in ("completed", "error") and time.time() < deadline:
        time.sleep(0.05)
    assert job.progress.status == "completed"
    assert job.progress.total_records == 3
    assert len(job.results) >= 1
    assert job.results[0].score >= 80


def test_job_can_be_cancelled():
    job = job_registry.create("materiais.xlsx", _duplicates_workbook())
    job.cancel()
    deadline = time.time() + 10
    while job.progress.status not in ("completed", "cancelled", "error") and time.time() < deadline:
        time.sleep(0.01)
    assert job.progress.status in ("cancelled", "completed")


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------

def test_api_start_analysis_rejects_non_xlsx():
    response = _start(b"conteudo", filename="materiais.csv")
    assert response.status_code == 400


def test_api_start_analysis_rejects_corrupted_file():
    response = _start(b"nao e excel", filename="materiais.xlsx")
    assert response.status_code == 400


def test_api_full_flow_progress_results_and_detail():
    response = _start(_duplicates_workbook())
    assert response.status_code == 200
    job_id = response.json()["job_id"]

    progress = _wait_until_done(job_id)
    assert progress["status"] == "completed"
    assert progress["total_records"] == 3
    assert progress["progress_percent"] == 100.0

    results_response = client.get(f"/api/analysis/{job_id}/results")
    assert results_response.status_code == 200
    results_body = results_response.json()
    assert results_body["total"] >= 1
    assert results_body["results"][0]["score"] >= 80

    detail_response = client.get(f"/api/analysis/{job_id}/results/0")
    assert detail_response.status_code == 200
    detail_body = detail_response.json()
    assert detail_body["material_a"] in ("500000001", "500000002")
    assert detail_body["explanation"] != ""
    assert isinstance(detail_body["matching_characteristics"], list)
    assert isinstance(detail_body["differing_characteristics"], list)


def test_api_results_are_sorted_descending_by_score():
    response = _start(_duplicates_workbook())
    job_id = response.json()["job_id"]
    _wait_until_done(job_id)

    results_body = client.get(f"/api/analysis/{job_id}/results").json()
    scores = [r["score"] for r in results_body["results"]]
    assert scores == sorted(scores, reverse=True)


def test_api_groups_endpoint_returns_group_of_three():
    response = _start(_three_duplicates_workbook())
    job_id = response.json()["job_id"]
    _wait_until_done(job_id)

    groups_body = client.get(f"/api/analysis/{job_id}/groups").json()
    assert groups_body["total"] == 1
    group = groups_body["groups"][0]
    assert group["group_id"] == "Grupo de duplicidade #001"
    assert group["size"] == 3
    assert group["average_score"] >= 80


def test_api_result_detail_invalid_index_returns_404():
    response = _start(_duplicates_workbook())
    job_id = response.json()["job_id"]
    _wait_until_done(job_id)

    detail_response = client.get(f"/api/analysis/{job_id}/results/9999")
    assert detail_response.status_code == 404


def test_api_progress_unknown_job_returns_404():
    response = client.get("/api/analysis/does-not-exist/progress")
    assert response.status_code == 404


def test_api_cancel_endpoint():
    response = _start(_duplicates_workbook())
    job_id = response.json()["job_id"]
    cancel_response = client.post(f"/api/analysis/{job_id}/cancel")
    assert cancel_response.status_code == 200
    assert cancel_response.json()["status"] == "cancel_requested"


def test_api_unrelated_records_produce_no_results_above_threshold():
    wb = Workbook()
    ws = wb.active
    ws.append(["Material", "Texto Dados Básicos"])
    ws.append(["1", "PARAFUSO SEXTAVADO ACO INOX M8"])
    ws.append(["2", "REATOR ELETRONICO 40W BIVOLT"])
    response = _start(_workbook_to_bytes(wb))
    job_id = response.json()["job_id"]
    progress = _wait_until_done(job_id)
    assert progress["status"] == "completed"

    results_body = client.get(f"/api/analysis/{job_id}/results").json()
    assert results_body["total"] == 0
