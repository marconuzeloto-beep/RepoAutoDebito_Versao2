"""Testes de correção: números não-rotulados e posição/orientação devem
ser considerados na comparação (relato do usuário: "TAMPA ... DIANT ..."
vs "TAMPA ... TRASEIRA ..." estava recebendo score alto indevidamente).
"""

from app.analysis.extractor import extract_features
from app.analysis.technical_comparison import compare_features
from app.models.material import MaterialRecord
from app.analysis.scoring import calculate_score


def _record(material_id: str, texto: str) -> MaterialRecord:
    return MaterialRecord(material_id=material_id, texto_dados_basicos=texto)


# ---------------------------------------------------------------------------
# extractor: vetor de números "soltos"
# ---------------------------------------------------------------------------

def test_extractor_captures_all_numbers_even_without_recognized_label():
    f = extract_features("TAMPA FOFO DIANT MOTOR 4CC 6.9 REF 12345")
    assert f.numeros == (4.0, 6.9, 12345.0)


def test_extractor_number_vector_is_order_independent():
    a = extract_features("COMPONENTE X 10 20 30")
    b = extract_features("COMPONENTE X 30 10 20")
    assert a.numeros == b.numeros


def test_extractor_captures_type_even_when_not_in_first_position_of_window():
    f = extract_features("TAMPA TRASEIRA MOTOR DIESEL")
    assert f.tipo == "TAMPA"


def test_type_detection_ignores_keyword_far_into_the_text():
    """Antes da correção, uma keyword de tipo citada bem no meio do texto
    (fora das primeiras palavras) podia ser confundida com o tipo real."""
    f = extract_features(
        "PLACA IDENTIFICACAO PARA USO GERAL PROXIMO AO CONECTOR ELETRICO DO MOTOR"
    )
    # "CONECTOR" e "MOTOR" aparecem, mas fora da janela das primeiras
    # palavras — o tipo não deve ser um deles.
    assert f.tipo not in ("CONECTOR", "MOTOR")


# ---------------------------------------------------------------------------
# extractor: posição/orientação
# ---------------------------------------------------------------------------

def test_extractor_detects_position_dianteira_traseira():
    a = extract_features("TAMPA FOFO DIANTEIRA MOTOR")
    b = extract_features("TAMPA FOFO TRASEIRA MOTOR")
    assert a.posicao == "DIANTEIRO"
    assert b.posicao == "TRASEIRO"


def test_extractor_position_gender_variants_are_canonicalized():
    """'DIANTEIRA' (feminino) e 'DIANT' (abreviação, expande para
    DIANTEIRO/masculino) devem ser tratados como o MESMO valor — é só
    concordância de gênero, não uma peça diferente."""
    a = extract_features("TAMPA DIANTEIRA MOTOR")
    b = extract_features("TAMPA DIANT MOTOR")
    assert a.posicao == b.posicao == "DIANTEIRO"


# ---------------------------------------------------------------------------
# technical_comparison: números soltos e posição entram na comparação
# ---------------------------------------------------------------------------

def test_unlabeled_numbers_that_differ_are_flagged_as_critical_mismatch():
    a = extract_features("COMPONENTE XPTO MODELO ABC 4CC 6.9 REF 12345")
    b = extract_features("COMPONENTE XPTO MODELO ABC 4CC 6.9 REF 98765")
    result = compare_features(a, b)
    numeros_field = next(f for f in result.differing_fields if f.field == "numeros")
    assert numeros_field.critical is True
    assert result.has_critical_mismatch is True


def test_identical_unlabeled_numbers_match():
    a = extract_features("COMPONENTE XPTO 4CC 6.9")
    b = extract_features("COMPONENTE XPTO 4CC 6.9")
    result = compare_features(a, b)
    assert any(f.field == "numeros" and f.match for f in result.matching_fields)


def test_position_mismatch_is_critical():
    a = extract_features("TAMPA FOFO DIANTEIRA MOTOR")
    b = extract_features("TAMPA FOFO TRASEIRA MOTOR")
    result = compare_features(a, b)
    posicao_field = next(f for f in result.differing_fields if f.field == "posicao")
    assert posicao_field.critical is True
    assert result.has_critical_mismatch is True


# ---------------------------------------------------------------------------
# scoring: caso real relatado pelo usuário
# ---------------------------------------------------------------------------

def test_front_and_rear_cover_score_below_threshold():
    """Caso relatado: 'TAMPA ... DIANT ...' e 'TAMPA ... TRASEIRA ...'
    recebiam score alto porque nem os números soltos nem a posição eram
    considerados. Após a correção, isso deve cair abaixo de 80%."""
    a = _record("A", "TAMPA FOFO DIANT MOTOR 4CC 6.9 REF 12345")
    b = _record("B", "TAMPA FOFO TRASEIRA MOTOR 4CC 6.9 REF 98765")
    result = calculate_score(a, b)
    assert result.final_score < 80
    assert result.classification is None
    assert result.comparison.has_critical_mismatch is True


def test_same_part_different_wording_still_scores_high():
    """Garante que a correção não introduziu falsos negativos: a MESMA
    peça, escrita de forma um pouco diferente, ainda deve pontuar alto."""
    a = _record("A", "TAMPA FOFO DIANTEIRA MOTOR 4CC 6.9 REF 12345")
    b = _record("B", "TAMPA FOFO DIANT MOTOR 4CC 6.9 REF 12345")
    result = calculate_score(a, b)
    assert result.final_score >= 80


def test_reference_number_difference_alone_reduces_score_via_numeros_field():
    a = _record("A", "PARAFUSO SEXTAVADO ACO INOX REF 100")
    b = _record("B", "PARAFUSO SEXTAVADO ACO INOX REF 200")
    result = calculate_score(a, b)
    assert result.comparison.has_critical_mismatch is True
