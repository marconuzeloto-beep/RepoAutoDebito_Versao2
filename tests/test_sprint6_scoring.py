"""Testes da Sprint 6: score final e filtro de 80%."""

from app.models.material import MaterialRecord
from app.analysis.scoring import calculate_score, classify_score
from app.config.settings import scoring_config


def _record(material_id: str, texto: str, **kwargs) -> MaterialRecord:
    return MaterialRecord(material_id=material_id, texto_dados_basicos=texto, **kwargs)


def test_identical_rolamentos_score_very_high():
    a = _record("A", "ROLAMENTO RIGIDO 1 CARREIRA DE ESFERAS DIAM. INT. 70,0 X DIAM. EXT. 150,0 X LARG. 35,0MM")
    b = _record("B", "ROLAMENTO RIGIDO 1 CARREIRA DE ESFERAS DIAM. INT. 70,0 X DIAM. EXT. 150,0 X LARG. 35,0 MM")
    result = calculate_score(a, b)
    assert result.final_score >= 95
    assert result.classification == "Duplicidade muito provável"
    assert result.is_candidate is True


def test_rolamento_with_different_dimensions_scores_low():
    a = _record("A", "ROLAMENTO RIGIDO 1 CARREIRA DE ESFERAS DIAM. INT. 70,0 X DIAM. EXT. 150,0 X LARG. 35,0MM")
    c = _record("C", "ROLAMENTO RIGIDO 1 CARREIRA DE ESFERAS DIAM. INT. 70,0 X DIAM. EXT. 170,0 X LARG. 39,0MM")
    result = calculate_score(a, c)
    assert result.final_score < scoring_config.min_score
    assert result.classification is None
    assert result.is_candidate is False
    assert result.comparison.has_critical_mismatch is True


def test_cable_different_section_scores_reduced():
    a = _record("A", "CABO ELETRICO 0,6-1KV 1 CONDUTOR 35MM2 COBRE PVC PRETA")
    b = _record("B", "CABO ELETRICO 0,6-1KV 1 CONDUTOR 50MM2 COBRE PVC PRETA")
    same = calculate_score(
        a, _record("A2", "CABO ELETRICO 0,6-1KV 1 CONDUTOR 35MM2 COBRE PVC PRETA")
    )
    different = calculate_score(a, b)
    assert different.final_score < same.final_score
    assert different.comparison.has_critical_mismatch is True


def test_completely_different_products_score_below_threshold():
    a = _record("A", "CABO ELETRICO 35MM2 COBRE PVC PRETA")
    b = _record("B", "ROLAMENTO RIGIDO 1 CARREIRA DE ESFERAS DIAM. INT. 70,0")
    result = calculate_score(a, b)
    assert result.final_score < scoring_config.min_score
    assert result.classification is None


def test_classify_score_bands():
    assert classify_score(97) == "Duplicidade muito provável"
    assert classify_score(95) == "Duplicidade muito provável"
    assert classify_score(92) == "Duplicidade provável"
    assert classify_score(87) == "Forte candidato"
    assert classify_score(81) == "Candidato para revisão"
    assert classify_score(79.9) is None
    assert classify_score(0) is None


def test_score_is_symmetric():
    a = _record("A", "CABO ELETRICO 35MM2 COBRE PVC PRETA")
    b = _record("B", "CABO ELETRICO 35MM2 COBRE PVC AZUL")
    ab = calculate_score(a, b)
    ba = calculate_score(b, a)
    assert ab.final_score == ba.final_score


def test_score_never_exceeds_100_or_goes_negative():
    a = _record("A", "CABO ELETRICO 35MM2 COBRE PVC PRETA")
    b = _record("B", "CABO ELETRICO 35MM2 COBRE PVC PRETA")
    result = calculate_score(a, b)
    assert 0 <= result.final_score <= 100


def test_missing_texto_dados_basicos_does_not_crash():
    a = _record("A", None)
    b = _record("B", "CABO ELETRICO 35MM2 COBRE")
    result = calculate_score(a, b)
    assert 0 <= result.final_score <= 100


def test_units_mismatch_reduces_score_slightly():
    a = _record("A", "CABO ELETRICO 35MM2 COBRE PVC PRETA", unidade_basica="M", unidade_pedido="M")
    b_same_unit = _record("B1", "CABO ELETRICO 35MM2 COBRE PVC PRETA", unidade_basica="M", unidade_pedido="M")
    b_diff_unit = _record("B2", "CABO ELETRICO 35MM2 COBRE PVC PRETA", unidade_basica="UN", unidade_pedido="UN")
    same = calculate_score(a, b_same_unit)
    diff = calculate_score(a, b_diff_unit)
    assert diff.final_score <= same.final_score
