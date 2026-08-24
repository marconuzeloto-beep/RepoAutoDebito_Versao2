"""Testes da Sprint 2: leitura e validação de planilhas Excel."""

import io

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.excel.reader import read_excel, normalize_header, ExcelReadError
from app.excel.validator import validate, build_material_records
from tests.excel_fixtures import (
    build_valid_workbook,
    build_missing_column_workbook,
    build_empty_cells_workbook,
    build_special_characters_workbook,
    build_many_records_workbook,
    build_header_with_offset_workbook,
)

client = TestClient(app)


# ---------------------------------------------------------------------------
# normalize_header
# ---------------------------------------------------------------------------

def test_normalize_header_removes_accents_and_case():
    assert normalize_header("Texto Dados Básicos") == "TEXTO DADOS BASICOS"


def test_normalize_header_strips_trailing_dots():
    assert normalize_header("Texto Pedido Compr...") == "TEXTO PEDIDO COMPR"


def test_normalize_header_collapses_spaces():
    assert normalize_header("  UM   Básica  ") == "UM BASICA"


def test_normalize_header_handles_none():
    assert normalize_header(None) == ""


# ---------------------------------------------------------------------------
# reader.read_excel
# ---------------------------------------------------------------------------

def test_read_excel_valid_structure():
    df = read_excel(build_valid_workbook(num_rows=5))
    assert len(df) == 5
    assert "Material" in df.columns
    assert "Texto Dados Básicos" in df.columns


def test_read_excel_detects_header_with_offset():
    df = read_excel(build_header_with_offset_workbook())
    assert len(df) == 1
    assert "Material" in df.columns
    assert df.iloc[0]["Material"] == "500020"


def test_read_excel_invalid_bytes_raises():
    with pytest.raises(ExcelReadError):
        read_excel(b"isso nao e um arquivo excel valido")


def test_read_excel_preserves_special_characters():
    df = read_excel(build_special_characters_workbook())
    texto = df.iloc[0]["Texto Dados Básicos"]
    assert "BORRACHA NITRÍLICA" in texto
    assert "60,00" in texto


# ---------------------------------------------------------------------------
# validator.validate
# ---------------------------------------------------------------------------

def test_validate_valid_workbook_is_valid():
    df = read_excel(build_valid_workbook(num_rows=10))
    result = validate(df)
    assert result.is_valid is True
    assert result.total_records == 10
    assert result.missing_required == []


def test_validate_missing_required_column():
    df = read_excel(build_missing_column_workbook())
    result = validate(df)
    assert result.is_valid is False
    assert "Texto Dados Básicos" in result.missing_required


def test_validate_detects_empty_required_cells():
    df = read_excel(build_empty_cells_workbook())
    result = validate(df)
    assert result.empty_cells["Texto Dados Básicos"] == 1
    assert result.empty_cells["Material"] == 1
    assert any("Texto Dados Básicos" in w for w in result.warnings)


def test_validate_warns_about_ignored_old_number_column():
    df = read_excel(build_valid_workbook(num_rows=1))
    result = validate(df)
    assert any("Nº Antigo" in w or "Antigo" in w for w in result.warnings)


def test_validate_empty_sheet_is_invalid():
    df = read_excel(build_missing_column_workbook())
    df = df.iloc[0:0]
    result = validate(df)
    assert result.is_valid is False
    assert result.total_records == 0


# ---------------------------------------------------------------------------
# validator.build_material_records
# ---------------------------------------------------------------------------

def test_build_material_records_preserves_original_data():
    df = read_excel(build_valid_workbook(num_rows=3))
    records = build_material_records(df)
    assert len(records) == 3
    assert records[0].material_id == "500000001"
    assert "CABO ELETRICO" in records[0].texto_dados_basicos
    assert records[0].row_number == 1


def test_build_material_records_does_not_expose_old_number_field():
    df = read_excel(build_valid_workbook(num_rows=1))
    record = build_material_records(df)[0]
    assert not hasattr(record, "numero_antigo")
    assert not hasattr(record, "nro_antigo")


def test_build_material_records_handles_missing_material_id():
    df = read_excel(build_empty_cells_workbook())
    records = build_material_records(df)
    empty_material_records = [r for r in records if r.material_id == ""]
    assert len(empty_material_records) == 1


# ---------------------------------------------------------------------------
# Performance / volume
# ---------------------------------------------------------------------------

def test_read_and_validate_many_records():
    file_bytes = build_many_records_workbook(num_rows=500)
    df = read_excel(file_bytes)
    result = validate(df)
    assert result.total_records == 500
    assert result.is_valid is True


# ---------------------------------------------------------------------------
# API: POST /api/excel/validate
# ---------------------------------------------------------------------------

def _upload(file_bytes: bytes, filename: str = "materiais.xlsx"):
    return client.post(
        "/api/excel/validate",
        files={
            "file": (
                filename,
                io.BytesIO(file_bytes),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )


def test_api_validate_valid_excel():
    response = _upload(build_valid_workbook(num_rows=8))
    assert response.status_code == 200
    body = response.json()
    assert body["is_valid"] is True
    assert body["total_records"] == 8
    assert body["filename"] == "materiais.xlsx"
    found_labels = [c["label"] for c in body["columns"] if c["found"]]
    assert "Material" in found_labels
    assert "Texto Dados Básicos" in found_labels


def test_api_validate_missing_column_returns_warning_details():
    response = _upload(build_missing_column_workbook())
    assert response.status_code == 200
    body = response.json()
    assert body["is_valid"] is False
    assert "Texto Dados Básicos" in body["missing_required_columns"]


def test_api_validate_rejects_non_xlsx_extension():
    response = _upload(b"conteudo qualquer", filename="materiais.csv")
    assert response.status_code == 400
    assert "xlsx" in response.json()["detail"].lower()


def test_api_validate_rejects_empty_file():
    response = _upload(b"", filename="vazio.xlsx")
    assert response.status_code == 400


def test_api_validate_rejects_corrupted_file():
    response = _upload(b"nao e um excel de verdade", filename="corrompido.xlsx")
    assert response.status_code == 400
