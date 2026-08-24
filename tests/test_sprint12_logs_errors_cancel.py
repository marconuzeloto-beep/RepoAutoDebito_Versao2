"""Testes da Sprint 12: logs, tratamento de erros amigável e cancelamento
seguro."""

import time
from unittest.mock import patch

from fastapi.testclient import TestClient
from openpyxl import Workbook

from app.main import app
from app.config.settings import settings
from app.services.analysis_service import job_registry
from tests.excel_fixtures import _workbook_to_bytes, build_missing_column_workbook

client = TestClient(app)


def _wait_until(job, statuses: tuple[str, ...], timeout: float = 10.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if job.progress.status in statuses:
            return
        time.sleep(0.02)
    raise TimeoutError(f"Job não atingiu status {statuses} a tempo (ficou em {job.progress.status}).")


def _read_log_tail(num_lines: int = 200) -> str:
    if not settings.log_file.exists():
        return ""
    with open(settings.log_file, "r", encoding="utf-8") as f:
        lines = f.readlines()
    return "".join(lines[-num_lines:])


# ---------------------------------------------------------------------------
# Logs
# ---------------------------------------------------------------------------

def test_successful_job_logs_start_count_and_completion():
    wb = Workbook()
    ws = wb.active
    ws.append(["Material", "Texto Dados Básicos"])
    ws.append(["1", "CABO ELETRICO 35MM2 COBRE"])
    ws.append(["2", "CABO ELETRICO 35MM2 COBRE"])

    job = job_registry.create("log_test.xlsx", _workbook_to_bytes(wb))
    _wait_until(job, ("completed", "error"))

    log_content = _read_log_tail()
    assert job.job_id in log_content
    assert "registros" in log_content
    assert "concluído" in log_content


def test_invalid_spreadsheet_job_logs_error_reason():
    job = job_registry.create("invalido.xlsx", build_missing_column_workbook())
    _wait_until(job, ("completed", "error"))

    assert job.progress.status == "error"
    assert job.progress.error_message is not None
    assert "Texto Dados Básicos" in job.progress.error_message or "inválida" in job.progress.error_message.lower()

    log_content = _read_log_tail()
    assert job.job_id in log_content


def test_log_file_exists_and_is_not_empty_after_requests():
    client.get("/api/health")
    assert settings.log_file.exists()
    assert settings.log_file.stat().st_size > 0


# ---------------------------------------------------------------------------
# Cancelamento seguro
# ---------------------------------------------------------------------------

def test_cancel_before_thread_starts_processing_is_safe():
    wb = Workbook()
    ws = wb.active
    ws.append(["Material", "Texto Dados Básicos"])
    for i in range(5):
        ws.append([str(i), f"CABO ELETRICO {i}MM2 COBRE"])

    job = job_registry.create("cancel_test.xlsx", _workbook_to_bytes(wb))
    job.cancel()  # pode ocorrer antes ou durante o processamento
    _wait_until(job, ("cancelled", "completed", "error"))

    # não deve crashar nem deixar o job em estado "running"/"pending" para sempre
    assert job.progress.status in ("cancelled", "completed", "error")


def test_cancelled_job_progress_endpoint_does_not_crash():
    wb = Workbook()
    ws = wb.active
    ws.append(["Material", "Texto Dados Básicos"])
    for i in range(20):
        ws.append([str(i), f"PARAFUSO SEXTAVADO ACO INOX M{i}"])

    import io
    start_response = client.post(
        "/api/analysis/start",
        files={
            "file": (
                "cancel.xlsx",
                io.BytesIO(_workbook_to_bytes(wb)),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )
    job_id = start_response.json()["job_id"]
    cancel_response = client.post(f"/api/analysis/{job_id}/cancel")
    assert cancel_response.status_code == 200

    deadline = time.time() + 10
    status = None
    while time.time() < deadline:
        progress_response = client.get(f"/api/analysis/{job_id}/progress")
        assert progress_response.status_code == 200
        status = progress_response.json()["status"]
        if status in ("cancelled", "completed", "error"):
            break
        time.sleep(0.02)

    assert status in ("cancelled", "completed", "error")

    # a API continua íntegra após um cancelamento: outros endpoints
    # continuam funcionando normalmente.
    assert client.get("/api/health").status_code == 200


# ---------------------------------------------------------------------------
# Erros amigáveis
# ---------------------------------------------------------------------------

def test_unhandled_exception_returns_friendly_json_not_raw_traceback():
    friendly_client = TestClient(app, raise_server_exceptions=False)
    with patch(
        "app.api.routes.job_registry.get",
        side_effect=RuntimeError("falha simulada para teste"),
    ):
        response = friendly_client.get("/api/analysis/qualquer-id/progress")

    assert response.status_code == 500
    body = response.json()
    assert "detail" in body
    assert "falha simulada" not in body["detail"]
    assert "Traceback" not in body["detail"]


def test_excel_validate_error_message_is_user_friendly():
    response = client.post(
        "/api/excel/validate",
        files={"file": ("corrompido.xlsx", b"nao e um excel valido", "application/octet-stream")},
    )
    assert response.status_code == 400
    detail = response.json()["detail"]
    assert "Traceback" not in detail
    assert len(detail) < 300
