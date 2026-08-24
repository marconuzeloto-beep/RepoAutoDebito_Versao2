"""Testes da Sprint 3: normalização de textos técnicos."""

import pytest

from app.analysis.normalizer import normalize_text


@pytest.mark.parametrize(
    "raw,expected",
    [
        # Maiúsculas / minúsculas
        ("elétrico", "ELETRICO"),
        ("Cabo Eletrico", "CABO ELETRICO"),
        ("CABO ELETRICO", "CABO ELETRICO"),
        # Acentos
        ("ELÉTRICO", "ELETRICO"),
        ("ELETRICO", "ELETRICO"),
        ("BORRACHA NITRÍLICA", "BORRACHA NITRILICA"),
        ("ISOLAÇÃO", "ISOLACAO"),
        ("SEÇÃO", "SECAO"),
        # Espaços
        ("  UM   Básica  ", "UM BASICA"),
        ("CABO\tELETRICO\nPRETO", "CABO ELETRICO PRETO"),
        ("CABO    ELETRICO", "CABO ELETRICO"),
        # Unidades coladas ao número
        ("35MM2", "35MM2"),
        ("35 MM2", "35MM2"),
        ("35 MM²", "35MM2"),
        ("35mm²", "35MM2"),
        ("220 V", "220V"),
        ("0,6-1KV", "0,6-1KV"),
        ("0,6 - 1KV", "0,6-1KV"),
        ("0,6 -1 KV", "0,6-1KV"),
        # Barra
        ("PVC / PE", "PVC/PE"),
        ("PVC/ PE", "PVC/PE"),
        # Hífen
        ("MATERIA-PRIMA", "MATERIA-PRIMA"),
        ("MATERIA - PRIMA", "MATERIA-PRIMA"),
        # Pontuação / abreviações com ponto
        ("DIAM. INT. 60,00", "DIAMETRO INTERNO 60,00"),
        ("DIAM.INT.60,00", "DIAMETRO INTERNO 60,00"),
        # Abreviações técnicas
        ("DIAM 60 EXT 80", "DIAMETRO 60 EXTERNO 80"),
        ("ALT 10,00", "ALTURA 10,00"),
        ("COMPR 100MM", "COMPRIMENTO 100MM"),
        ("LARG 35,0MM", "LARGURA 35,0MM"),
        ("ESP 2MM", "ESPESSURA 2MM"),
        ("TENS 220V", "TENSAO 220V"),
        # Símbolos diversos
        ("RETENTOR°", "RETENTOR"),
        ("Nº ANTIGO", "N ANTIGO"),
        ("REF#123", "REFERENCIA 123"),
        # Números preservados integralmente (não podem virar apenas a unidade)
        ("35MM2", "35MM2"),
        ("100MM2", "100MM2"),
        ("0,6-1KV", "0,6-1KV"),
        # Vazio / None
        ("", ""),
        (None, ""),
        ("   ", ""),
    ],
)
def test_normalize_text_cases(raw, expected):
    assert normalize_text(raw) == expected


def test_normalize_preserves_numeric_value_35():
    result = normalize_text("35MM2")
    assert "35" in result
    assert result != "MM2"


def test_normalize_preserves_numeric_value_in_dimension_text():
    text = (
        "RETENTOR DIMENSAO: DIAM. INT. 60,00 X DIAM. EXT. 80,00 X ALT. 10,00 "
        "MATERIAL: BORRACHA NITRILICA"
    )
    result = normalize_text(text)
    assert "60,00" in result
    assert "80,00" in result
    assert "10,00" in result


def test_normalize_equivalent_forms_produce_same_result():
    variants = ["35MM2", "35 MM2", "35 MM²", "35mm²"]
    normalized = {normalize_text(v) for v in variants}
    assert len(normalized) == 1


def test_normalize_does_not_merge_flex_and_flexivel():
    assert normalize_text("FLEX") != normalize_text("FLEXIVEL")
    assert normalize_text("FLEXÍVEL") == normalize_text("FLEXIVEL")


def test_normalize_cable_example_from_spec():
    text = "CABO ELETRICO 0,6-1KV 1 CONDUTOR 35MM2 COBRE PVC PRETA"
    result = normalize_text(text)
    assert "0,6-1KV" in result
    assert "35MM2" in result
    assert "COBRE" in result
    assert "PVC" in result
    assert "PRETA" in result


def test_normalize_rolamento_dimension_diff_is_preserved():
    a = normalize_text("DIAM. EXT. 150,0 X LARG. 35,0MM")
    b = normalize_text("DIAM. EXT. 170,0 X LARG. 39,0MM")
    assert "150,0" in a and "170,0" not in a
    assert "170,0" in b and "150,0" not in b
    assert a != b
