"""Testes da Sprint 13: testes integrados com casos reais/artificiais do
enunciado do projeto (Casos A-F)."""

import time
import io

from openpyxl import Workbook
from fastapi.testclient import TestClient

from app.main import app
from app.models.material import MaterialRecord
from app.analysis.scoring import calculate_score
from app.services.analysis_service import job_registry
from tests.excel_fixtures import _workbook_to_bytes

client = TestClient(app)


def _record(material_id: str, texto: str) -> MaterialRecord:
    return MaterialRecord(material_id=material_id, texto_dados_basicos=texto)


def _wait_until_done(job, timeout: float = 10.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if job.progress.status in ("completed", "cancelled", "error"):
            return
        time.sleep(0.02)
    raise TimeoutError("Job não terminou a tempo.")


# ---------------------------------------------------------------------------
# Caso A: textos praticamente iguais -> score >= 95
# ---------------------------------------------------------------------------

def test_case_a_nearly_identical_texts_score_very_high():
    a = _record("A", "CABO ELETRICO 0,6-1KV 1 CONDUTOR 35MM2 COBRE PVC PRETA")
    b = _record("B", "CABO ELETRICO 0,6-1KV 1 CONDUTOR 35MM2 COBRE PVC PRETA")
    result = calculate_score(a, b)
    assert result.final_score >= 95


# ---------------------------------------------------------------------------
# Caso B: mesmo produto descrito de forma diferente -> score >= 90
# ---------------------------------------------------------------------------

def test_case_b_same_product_different_wording_score_high():
    a = _record(
        "A",
        "ROLAMENTO RIGIDO 1 CARREIRA DE ESFERAS DIAM. INT. 70,0 X DIAM. EXT. 150,0 X LARG. 35,0MM",
    )
    b = _record(
        "B",
        "ROLAMENTO RIGIDO 1 CARREIRA DE ESFERAS DIAMETRO INTERNO 70,0 X DIAMETRO EXTERNO 150,0 X LARGURA 35,0 MM",
    )
    result = calculate_score(a, b)
    assert result.final_score >= 90


# ---------------------------------------------------------------------------
# Caso C: mesmo tipo, número técnico diferente -> score reduzido
# ---------------------------------------------------------------------------

def test_case_c_same_type_different_technical_number_score_reduced():
    baseline = _record("BASE", "CABO ELETRICO 1 CONDUTOR 35MM2 COBRE PVC PRETA")
    same = _record("SAME", "CABO ELETRICO 1 CONDUTOR 35MM2 COBRE PVC PRETA")
    different_number = _record("DIFF", "CABO ELETRICO 1 CONDUTOR 95MM2 COBRE PVC PRETA")

    same_result = calculate_score(baseline, same)
    diff_result = calculate_score(baseline, different_number)

    assert diff_result.final_score < same_result.final_score
    assert diff_result.comparison.has_critical_mismatch is True


def test_case_c_rolamento_dimension_example_from_spec():
    a = _record(
        "A",
        "ROLAMENTO RIGIDO 1 CARREIRA DE ESFERAS DIAM. INT. 70,0 X DIAM. EXT. 150,0 X LARG. 35,0MM",
    )
    c = _record(
        "C",
        "ROLAMENTO RIGIDO 1 CARREIRA DE ESFERAS DIAM. INT. 70,0 X DIAM. EXT. 170,0 X LARG. 39,0MM",
    )
    result = calculate_score(a, c)
    assert result.final_score < 80


# ---------------------------------------------------------------------------
# Caso D: produtos completamente diferentes -> score < 80
# ---------------------------------------------------------------------------

def test_case_d_completely_different_products_below_threshold():
    a = _record("A", "CABO ELETRICO 0,6-1KV 1 CONDUTOR 35MM2 COBRE PVC PRETA")
    b = _record("B", "RETENTOR DIAMETRO INTERNO 60,00 DIAMETRO EXTERNO 80,00 ALTURA 10,00 MATERIAL: BORRACHA")
    result = calculate_score(a, b)
    assert result.final_score < 80
    assert result.classification is None


# ---------------------------------------------------------------------------
# Caso E: três registros do mesmo produto -> grupo de duplicidade
# ---------------------------------------------------------------------------

def test_case_e_three_records_same_product_form_group():
    wb = Workbook()
    ws = wb.active
    ws.append(["Material", "Texto Dados Básicos"])
    text = "RETENTOR DIAMETRO INTERNO 60,00 DIAMETRO EXTERNO 80,00 ALTURA 10,00 MATERIAL: BORRACHA NITRILICA"
    ws.append(["500000223", text])
    ws.append(["500001234", text])
    ws.append(["500007891", text])

    start_response = client.post(
        "/api/analysis/start",
        files={
            "file": (
                "caso_e.xlsx",
                io.BytesIO(_workbook_to_bytes(wb)),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )
    job_id = start_response.json()["job_id"]

    deadline = time.time() + 10
    status = None
    while time.time() < deadline:
        progress = client.get(f"/api/analysis/{job_id}/progress").json()
        status = progress["status"]
        if status in ("completed", "cancelled", "error"):
            break
        time.sleep(0.02)
    assert status == "completed"

    groups_body = client.get(f"/api/analysis/{job_id}/groups").json()
    assert groups_body["total"] == 1
    group = groups_body["groups"][0]
    assert group["size"] == 3
    assert set(group["material_ids"]) == {"500000223", "500001234", "500007891"}
    assert group["average_score"] >= 90


# ---------------------------------------------------------------------------
# Caso F: características incompletas -> sistema não inventa informações
# ---------------------------------------------------------------------------

def test_case_f_incomplete_characteristics_does_not_invent_data():
    a = _record("A", "PARAFUSO SEXTAVADO ACO INOX M8")
    b = _record("B", "PARAFUSO SEXTAVADO M8")  # sem material informado

    result = calculate_score(a, b)

    # 'material' só existe em A -> não pode aparecer nem como coincidência
    # nem como divergência (não há dado em B para comparar).
    fields_compared = {f.field for f in result.comparison.matching_fields} | {
        f.field for f in result.comparison.differing_fields
    }
    assert "material" not in fields_compared


def test_case_f_incomplete_data_score_is_neutral_not_penalized_to_zero():
    a = _record("A", "COMPONENTE XPTO123 MODELO ABC")
    b = _record("B", "COMPONENTE XPTO123 MODELO ABC")
    result = calculate_score(a, b)
    # mesmo com poucas características técnicas extraídas, texto idêntico
    # ainda deve gerar score alto (não penalizado apenas por falta de
    # características estruturadas reconhecidas).
    assert result.final_score >= 80
