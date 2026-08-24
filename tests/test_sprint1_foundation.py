"""Testes da Sprint 1: fundação do projeto."""

from fastapi.testclient import TestClient

from app.main import app
from app.config.settings import settings


client = TestClient(app)


def test_health_endpoint_returns_ok():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_status_endpoint_reports_online():
    response = client.get("/api/status")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ONLINE"
    assert body["app_name"] == settings.app_name
    assert body["version"] == settings.app_version


def test_index_page_is_served():
    response = client.get("/")
    assert response.status_code == 200
    assert "Detector de Duplicidades de Materiais" in response.text
    assert "Sistema iniciado com sucesso" in response.text


def test_static_assets_are_mounted():
    css_response = client.get("/static/css/style.css")
    js_response = client.get("/static/js/app.js")
    assert css_response.status_code == 200
    assert js_response.status_code == 200


def test_log_file_is_created_after_request():
    client.get("/api/health")
    assert settings.log_file.exists()


def test_settings_are_loaded_with_expected_defaults():
    assert settings.host == "127.0.0.1"
    assert isinstance(settings.port, int)
    assert settings.frontend_dir.exists()
