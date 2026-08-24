"""Cálculo do score final de probabilidade de duplicidade entre dois
materiais.

IMPORTANTE: o score NÃO é uma verdade absoluta. É um score de
PROBABILIDADE de duplicidade, combinando evidências técnicas, textuais e
semânticas — sempre respondendo à pergunta "um especialista humano diria
que se trata do mesmo produto cadastrado duas vezes?".
"""

from __future__ import annotations

from dataclasses import dataclass

from app.config.settings import scoring_config
from app.analysis.extractor import extract_features
from app.analysis.similarity import combined_text_score, semantic_similarity
from app.analysis.technical_comparison import ComparisonResult, compare_features
from app.models.material import MaterialRecord

# Score neutro usado quando não há dados suficientes para avaliar uma
# dimensão da comparação (evita tanto favorecer quanto penalizar
# indevidamente na ausência de informação — Caso F: "não inventar dados").
NEUTRAL_SCORE = 60.0

# Teto aplicado ao score técnico quando existe divergência crítica entre
# características técnicas (ex.: diâmetros/tensões diferentes), mesmo que
# a maioria dos outros campos coincida.
CRITICAL_MISMATCH_TECHNICAL_CAP = 30.0


@dataclass
class ScoreBreakdown:
    text_score: float
    semantic_score: float
    type_score: float
    technical_score: float
    units_score: float
    other_score: float

    final_score: float
    """Score de PROBABILIDADE de duplicidade (0-100), não uma verdade absoluta."""

    classification: str | None
    """None quando o score está abaixo do limiar mínimo configurado."""

    comparison: ComparisonResult

    @property
    def is_candidate(self) -> bool:
        return self.final_score >= scoring_config.min_score


FIELD_LABELS_PT = {
    "tipo": "tipo",
    "material": "material",
    "cor": "cor",
    "isolacao": "isolação",
    "modelo": "modelo",
    "referencia": "referência",
    "marca": "marca",
    "diametro": "diâmetro",
    "diametro_interno": "diâmetro interno",
    "diametro_externo": "diâmetro externo",
    "altura": "altura",
    "comprimento": "comprimento",
    "largura": "largura",
    "espessura": "espessura",
    "secao": "seção",
    "capacidade": "capacidade",
    "temperatura": "temperatura",
    "pressao": "pressão",
    "tensao": "tensão",
    "potencia": "potência",
    "corrente": "corrente",
    "frequencia": "frequência",
    "numero_condutores": "número de condutores",
    "numero_vias": "número de vias",
    "posicao": "posição/orientação",
    "numeros": "números presentes no texto",
}


def build_explanation(breakdown: ScoreBreakdown) -> tuple[list[str], list[str], str]:
    """Constrói a explicação legível (coincidências, diferenças e uma
    conclusão textual) a partir do breakdown de score, respondendo à
    pergunta: "por que estes dois materiais foram considerados
    semelhantes (ou não)?"."""
    comparison = breakdown.comparison

    matches = [
        f"Mesmo {FIELD_LABELS_PT.get(f.field, f.field)} ({f.value_a})"
        for f in comparison.matching_fields
    ]
    differences = [
        f"{FIELD_LABELS_PT.get(f.field, f.field).capitalize()} divergente: "
        f"{f.value_a} ≠ {f.value_b}"
        for f in comparison.differing_fields
    ]

    if breakdown.classification:
        conclusion = (
            f"Score de probabilidade de duplicidade: {breakdown.final_score:.1f}% "
            f"({breakdown.classification})."
        )
    else:
        conclusion = (
            f"Score de probabilidade de duplicidade: {breakdown.final_score:.1f}%, "
            "abaixo do limiar mínimo configurado."
        )

    if comparison.has_critical_mismatch:
        conclusion += (
            " Há divergência técnica crítica entre características importantes "
            "(ex.: dimensão, tensão ou seção diferentes), o que reduz fortemente "
            "a probabilidade de se tratar do mesmo produto."
        )
    elif matches and not differences:
        conclusion += (
            " Os materiais aparentam descrever o mesmo produto, apenas cadastrado "
            "mais de uma vez com redações diferentes."
        )

    return matches, differences, conclusion


def classify_score(score: float) -> str | None:
    """Classifica o score conforme as faixas configuradas. Retorna `None`
    quando o score está abaixo do limiar mínimo (não deve ser exibido)."""
    for threshold, label in scoring_config.classification_bands:
        if score >= threshold:
            return label
    if score >= scoring_config.min_score:
        return "Candidato para revisão"
    return None


def _type_score(comparison: ComparisonResult) -> float:
    if comparison.type_match is None:
        return NEUTRAL_SCORE
    return 100.0 if comparison.type_match else 0.0


def _technical_score(comparison: ComparisonResult) -> float:
    total = len(comparison.matching_fields) + len(comparison.differing_fields)
    score = NEUTRAL_SCORE if total == 0 else 100.0 * len(comparison.matching_fields) / total
    if comparison.has_critical_mismatch:
        score = min(score, CRITICAL_MISMATCH_TECHNICAL_CAP)
    return score


def _units_score(record_a: MaterialRecord, record_b: MaterialRecord) -> float:
    comparisons = []
    for field_name in ("unidade_basica", "unidade_pedido"):
        value_a = getattr(record_a, field_name)
        value_b = getattr(record_b, field_name)
        if value_a and value_b:
            comparisons.append(100.0 if value_a.strip().upper() == value_b.strip().upper() else 0.0)
    if not comparisons:
        return NEUTRAL_SCORE
    return sum(comparisons) / len(comparisons)


def calculate_score(record_a: MaterialRecord, record_b: MaterialRecord) -> ScoreBreakdown:
    """Calcula o score de probabilidade de duplicidade entre dois
    registros de material, considerando simultaneamente texto, semântica,
    tipo, características técnicas e unidades."""
    features_a = extract_features(record_a.texto_dados_basicos)
    features_b = extract_features(record_b.texto_dados_basicos)
    comparison = compare_features(features_a, features_b)

    text_score = combined_text_score(record_a.texto_dados_basicos, record_b.texto_dados_basicos)
    semantic_score = semantic_similarity(record_a.texto_dados_basicos, record_b.texto_dados_basicos)
    type_score = _type_score(comparison)
    technical_score = _technical_score(comparison)
    units_score = _units_score(record_a, record_b)
    other_score = 100.0  # reservado para critérios adicionais em Sprints futuras

    weights = scoring_config
    weighted_sum = (
        technical_score * weights.weight_technical
        + type_score * weights.weight_type
        + text_score * weights.weight_text
        + semantic_score * weights.weight_semantic
        + units_score * weights.weight_units
        + other_score * weights.weight_other
    )
    final_score = weighted_sum / weights.total_weight

    return ScoreBreakdown(
        text_score=text_score,
        semantic_score=semantic_score,
        type_score=type_score,
        technical_score=technical_score,
        units_score=units_score,
        other_score=other_score,
        final_score=round(final_score, 2),
        classification=classify_score(final_score),
        comparison=comparison,
    )
