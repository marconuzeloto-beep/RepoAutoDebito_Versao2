"""Comparação estruturada entre as características técnicas de dois
materiais (saída de `app.analysis.extractor.extract_features`).

Regra de ouro: nunca inventar informação. Um campo só é comparado quando
ambos os materiais possuem valor para ele; ausência de dado não é tratada
como divergência nem como coincidência.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.analysis.extractor import TechnicalFeatures

# Campos numéricos considerados "dimensões/características críticas":
# divergência aqui deve pesar fortemente contra a duplicidade (ver
# REGRA FUNDAMENTAL do projeto — ex.: 150mm x 170mm não é o mesmo produto).
CRITICAL_NUMERIC_FIELDS = [
    "diametro", "diametro_interno", "diametro_externo",
    "altura", "comprimento", "largura", "espessura",
    "secao", "capacidade", "temperatura", "pressao",
    "numero_condutores", "numero_vias",
]

# Campos numéricos "elétricos" — também críticos (220V != 380V).
NUMERIC_OR_TEXT_CRITICAL_FIELDS = ["tensao", "potencia", "corrente", "frequencia"]

# Campos categóricos/textuais comparados por igualdade.
CATEGORICAL_FIELDS = ["tipo", "posicao", "material", "cor", "isolacao", "modelo", "referencia", "marca"]

# Dentre os categóricos, estes são tratados como CRÍTICOS: divergência
# aqui indica peça fisicamente diferente mesmo que o restante do texto
# seja muito parecido (ex.: "TAMPA DIANTEIRA" vs "TAMPA TRASEIRA" têm o
# mesmo tipo, mas são produtos diferentes).
CRITICAL_CATEGORICAL_FIELDS = {"tipo", "posicao"}

# Tolerância relativa para considerar duas dimensões numericamente iguais
# (evita falso negativo por arredondamento, ex.: 35,00 vs 35,0).
RELATIVE_TOLERANCE = 0.02


@dataclass
class FieldComparison:
    field: str
    value_a: Any
    value_b: Any
    match: bool
    critical: bool


@dataclass
class ComparisonResult:
    type_match: bool | None
    matching_fields: list[FieldComparison]
    differing_fields: list[FieldComparison]

    @property
    def has_critical_mismatch(self) -> bool:
        return any(f.critical for f in self.differing_fields)


def _numbers_match(a: float, b: float) -> bool:
    if a == b:
        return True
    denominator = max(abs(a), abs(b), 1e-9)
    return abs(a - b) / denominator <= RELATIVE_TOLERANCE


def _number_sets_match(numbers_a: tuple[float, ...], numbers_b: tuple[float, ...]) -> bool:
    """Compara literalmente o conjunto de números de dois textos: todo
    número de um lado precisa ter um correspondente (dentro da tolerância
    de arredondamento) do outro lado, e vice-versa. Qualquer número
    presente em um texto e ausente no outro — ou com valor diferente —
    conta como divergência, mesmo que o restante da descrição seja
    idêntico (ver conversa com o usuário: números têm peso elevado)."""

    def _has_match(x: float, others: tuple[float, ...]) -> bool:
        return any(_numbers_match(x, y) for y in others)

    return all(_has_match(x, numbers_b) for x in numbers_a) and all(
        _has_match(y, numbers_a) for y in numbers_b
    )


def compare_features(a: TechnicalFeatures, b: TechnicalFeatures) -> ComparisonResult:
    matching: list[FieldComparison] = []
    differing: list[FieldComparison] = []

    type_match: bool | None = None
    if a.tipo is not None and b.tipo is not None:
        type_match = a.tipo == b.tipo

    for field in CATEGORICAL_FIELDS:
        value_a = getattr(a, field)
        value_b = getattr(b, field)
        if value_a is None or value_b is None:
            continue
        is_match = str(value_a).strip().upper() == str(value_b).strip().upper()
        comparison = FieldComparison(
            field=field, value_a=value_a, value_b=value_b,
            match=is_match, critical=(field in CRITICAL_CATEGORICAL_FIELDS),
        )
        (matching if is_match else differing).append(comparison)

    if a.numeros and b.numeros:
        is_match = _number_sets_match(a.numeros, b.numeros)
        comparison = FieldComparison(
            field="numeros", value_a=a.numeros, value_b=b.numeros,
            match=is_match, critical=True,
        )
        (matching if is_match else differing).append(comparison)

    for field in CRITICAL_NUMERIC_FIELDS:
        value_a = getattr(a, field)
        value_b = getattr(b, field)
        if value_a is None or value_b is None:
            continue
        is_match = _numbers_match(float(value_a), float(value_b))
        comparison = FieldComparison(
            field=field, value_a=value_a, value_b=value_b,
            match=is_match, critical=True,
        )
        (matching if is_match else differing).append(comparison)

    for field in NUMERIC_OR_TEXT_CRITICAL_FIELDS:
        value_a = getattr(a, field)
        value_b = getattr(b, field)
        if value_a is None or value_b is None:
            continue
        if isinstance(value_a, (int, float)) and isinstance(value_b, (int, float)):
            is_match = _numbers_match(float(value_a), float(value_b))
        else:
            is_match = str(value_a).strip().upper() == str(value_b).strip().upper()
        comparison = FieldComparison(
            field=field, value_a=value_a, value_b=value_b,
            match=is_match, critical=True,
        )
        (matching if is_match else differing).append(comparison)

    return ComparisonResult(
        type_match=type_match,
        matching_fields=matching,
        differing_fields=differing,
    )
