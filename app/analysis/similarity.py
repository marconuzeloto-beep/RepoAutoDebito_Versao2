"""Similaridade textual e semântica entre textos normalizados.

Todo o processamento é local (sem chamadas externas), conforme requisito
do projeto. A "camada semântica" é um mecanismo leve baseado em um
dicionário de sinônimos técnicos conhecidos — suficiente para aproximar
termos como FLEX/FLEXÍVEL sem exigir modelos externos ou acesso à
internet.
"""

from __future__ import annotations

import re
from difflib import SequenceMatcher

from app.analysis.normalizer import normalize_text

# Sinônimos técnicos conhecidos: cada grupo é tratado como um único
# "conceito" na camada semântica. Extensível.
SYNONYM_GROUPS: list[set[str]] = [
    {"FLEX", "FLEXIVEL"},
    {"INOX", "INOXIDAVEL"},
    {"ALUMINIO", "ALUM"},
    {"ELETRICO", "ELETR"},
    {"HIDRAULICO", "HIDR"},
    {"PNEUMATICO", "PNEUM"},
    {"PARAFUSO", "PARAF"},
    {"ROLAMENTO", "ROLM"},
    {"VEDACAO", "VEDANTE"},
    {"BORRACHA", "ELASTOMERO"},
]

_CANONICAL_MAP: dict[str, str] = {}
for _group in SYNONYM_GROUPS:
    _canonical = sorted(_group)[0]
    for _word in _group:
        _CANONICAL_MAP[_word] = _canonical


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[A-Z0-9]+", text)


def _canonicalize_tokens(tokens: list[str]) -> list[str]:
    return [_CANONICAL_MAP.get(token, token) for token in tokens]


def text_similarity(text_a: str | None, text_b: str | None) -> float:
    """Similaridade textual (0-100) usando razão de sequência entre os
    textos normalizados. Bom para capturar diferenças/semelhanças gerais
    de redação."""
    a = normalize_text(text_a)
    b = normalize_text(text_b)
    if not a and not b:
        return 100.0
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio() * 100.0


def token_jaccard_similarity(text_a: str | None, text_b: str | None) -> float:
    """Similaridade (0-100) por sobreposição de conjuntos de tokens
    (ordem das palavras não importa)."""
    a_tokens = set(_tokenize(normalize_text(text_a)))
    b_tokens = set(_tokenize(normalize_text(text_b)))
    if not a_tokens and not b_tokens:
        return 100.0
    if not a_tokens or not b_tokens:
        return 0.0
    intersection = a_tokens & b_tokens
    union = a_tokens | b_tokens
    return (len(intersection) / len(union)) * 100.0


def semantic_similarity(text_a: str | None, text_b: str | None) -> float:
    """Similaridade (0-100) por sobreposição de tokens após mapear
    sinônimos técnicos conhecidos para uma forma canônica comum."""
    a_tokens = set(_canonicalize_tokens(_tokenize(normalize_text(text_a))))
    b_tokens = set(_canonicalize_tokens(_tokenize(normalize_text(text_b))))
    if not a_tokens and not b_tokens:
        return 100.0
    if not a_tokens or not b_tokens:
        return 0.0
    intersection = a_tokens & b_tokens
    union = a_tokens | b_tokens
    return (len(intersection) / len(union)) * 100.0


def combined_text_score(text_a: str | None, text_b: str | None) -> float:
    """Combina similaridade de sequência e de tokens (0-100), como
    aproximação geral de semelhança textual."""
    seq = text_similarity(text_a, text_b)
    jaccard = token_jaccard_similarity(text_a, text_b)
    return (seq * 0.5) + (jaccard * 0.5)
