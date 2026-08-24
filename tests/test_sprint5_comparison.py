"""Testes da Sprint 5: comparação de materiais (similaridade + técnica)."""

from app.analysis.similarity import (
    text_similarity,
    token_jaccard_similarity,
    semantic_similarity,
    combined_text_score,
)
from app.analysis.extractor import extract_features
from app.analysis.technical_comparison import compare_features


# ---------------------------------------------------------------------------
# similarity.py
# ---------------------------------------------------------------------------

def test_text_similarity_identical_texts_is_100():
    assert text_similarity("CABO ELETRICO 35MM2", "CABO ELETRICO 35MM2") == 100.0


def test_text_similarity_completely_different_is_low():
    score = text_similarity("CABO ELETRICO COBRE", "ROLAMENTO RIGIDO ESFERAS")
    assert score < 50.0


def test_text_similarity_both_empty_is_100():
    assert text_similarity("", "") == 100.0


def test_text_similarity_one_empty_is_zero():
    assert text_similarity("CABO", "") == 0.0


def test_token_jaccard_ignores_word_order():
    a = "CABO ELETRICO COBRE PRETO"
    b = "PRETO COBRE ELETRICO CABO"
    assert token_jaccard_similarity(a, b) == 100.0


def test_token_jaccard_partial_overlap():
    a = "CABO ELETRICO COBRE PRETO"
    b = "CABO ELETRICO ALUMINIO AZUL"
    score = token_jaccard_similarity(a, b)
    assert 0 < score < 100


def test_semantic_similarity_treats_flex_and_flexivel_as_equivalent():
    a = "MANGUEIRA FLEX PVC"
    b = "MANGUEIRA FLEXIVEL PVC"
    assert semantic_similarity(a, b) == 100.0
    # sem a camada semântica, o jaccard puro seria menor:
    assert token_jaccard_similarity(a, b) < 100.0


def test_combined_text_score_between_0_and_100():
    score = combined_text_score("CABO ELETRICO 35MM2 COBRE", "CABO ELETRICO 50MM2 ALUMINIO")
    assert 0 <= score <= 100


# ---------------------------------------------------------------------------
# technical_comparison.py
# ---------------------------------------------------------------------------

def test_compare_features_identical_rolamentos_all_match():
    a = extract_features(
        "ROLAMENTO RIGIDO 1 CARREIRA DE ESFERAS DIAM. INT. 70,0 X DIAM. EXT. 150,0 X LARG. 35,0MM"
    )
    b = extract_features(
        "ROLAMENTO RIGIDO 1 CARREIRA DE ESFERAS DIAM. INT. 70,0 X DIAM. EXT. 150,0 X LARG. 35,0 MM"
    )
    result = compare_features(a, b)
    assert result.type_match is True
    assert result.has_critical_mismatch is False
    fields_matched = {f.field for f in result.matching_fields}
    assert "diametro_interno" in fields_matched
    assert "diametro_externo" in fields_matched
    assert "largura" in fields_matched


def test_compare_features_rolamento_with_different_dimensions_flags_critical_mismatch():
    a = extract_features(
        "ROLAMENTO RIGIDO 1 CARREIRA DE ESFERAS DIAM. INT. 70,0 X DIAM. EXT. 150,0 X LARG. 35,0MM"
    )
    c = extract_features(
        "ROLAMENTO RIGIDO 1 CARREIRA DE ESFERAS DIAM. INT. 70,0 X DIAM. EXT. 170,0 X LARG. 39,0MM"
    )
    result = compare_features(a, c)
    assert result.has_critical_mismatch is True
    differing_fields = {f.field for f in result.differing_fields}
    assert "diametro_externo" in differing_fields
    assert "largura" in differing_fields
    # diametro_interno igual (70,0) não deve aparecer como divergente
    assert "diametro_interno" not in differing_fields


def test_compare_features_cable_section_mismatch_is_critical():
    a = extract_features("CABO ELETRICO 1 CONDUTOR 35MM2 COBRE PVC PRETA")
    b = extract_features("CABO ELETRICO 1 CONDUTOR 50MM2 COBRE PVC PRETA")
    result = compare_features(a, b)
    assert result.has_critical_mismatch is True
    assert any(f.field == "secao" for f in result.differing_fields)


def test_compare_features_voltage_mismatch_is_critical():
    a = extract_features("DISJUNTOR BIPOLAR 220V")
    b = extract_features("DISJUNTOR BIPOLAR 380V")
    result = compare_features(a, b)
    assert any(f.field == "tensao" and not f.match for f in result.differing_fields)
    assert result.has_critical_mismatch is True


def test_compare_features_type_mismatch_is_flagged():
    a = extract_features("CABO ELETRICO 35MM2 COBRE")
    b = extract_features("ROLAMENTO RIGIDO ESFERAS")
    result = compare_features(a, b)
    assert result.type_match is False


def test_compare_features_missing_data_is_not_counted_as_mismatch():
    a = extract_features("PARAFUSO SEXTAVADO ACO INOX")
    b = extract_features("PARAFUSO SEXTAVADO")
    result = compare_features(a, b)
    # 'material' só existe em 'a' -> não deve virar divergência
    assert not any(f.field == "material" for f in result.differing_fields)
    assert not any(f.field == "material" for f in result.matching_fields)


def test_compare_features_rounding_tolerance_does_not_flag_mismatch():
    a = extract_features("ANEL DE VEDACAO DIAMETRO 25,00 MATERIAL: BORRACHA")
    b = extract_features("ANEL DE VEDACAO DIAMETRO 25,0 MATERIAL: BORRACHA")
    result = compare_features(a, b)
    assert result.has_critical_mismatch is False
