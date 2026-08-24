"""Agrupamento de candidatos para evitar comparação exaustiva (todos
contra todos) em bases grandes.

Estratégia: cada registro recebe múltiplas "chaves de assinatura"
(blocking keys) — tipo, material, características numéricas relevantes e
tokens textuais significativos. Dois registros viram candidatos à
comparação detalhada se compartilharem ao menos uma chave. O uso de
MÚLTIPLAS chaves (em vez de uma única "categoria rígida") evita que um
material seja descartado apenas por cair num grupo inicial diferente —
ele ainda pode ser candidato via outra chave (ex.: mesmo token textual
relevante, mesma seção, etc.).

Chaves cujo "balde" (bucket) fica grande demais (muito genéricas, ex.:
uma palavra comum a milhares de registros) são ignoradas como estratégia
de blocking, para não degradar a performance de volta a O(n²).
"""

from __future__ import annotations

import re
from itertools import combinations

from app.analysis.extractor import extract_features
from app.analysis.normalizer import normalize_text
from app.models.material import MaterialRecord

# Palavras muito comuns em textos de materiais que não ajudam a
# discriminar candidatos (gerariam buckets enormes e pouco úteis).
_STOPWORDS = {
    "PARA", "COM", "SEM", "MATERIAL", "TEXTO", "DADOS", "BASICOS", "TIPO",
    "MODELO", "REFERENCIA", "MARCA", "CONFORME", "SEGUNDO", "TIPOS",
    "DIMENSAO", "DIMENSOES", "GERAL", "OUTROS", "OUTRO", "PADRAO",
}

MAX_SIGNIFICANT_TOKENS_PER_RECORD = 6
MAX_BUCKET_SIZE = 400


def _significant_tokens(text: str | None) -> set[str]:
    normalized = normalize_text(text)
    tokens = re.findall(r"[A-Z]{4,}", normalized)
    return {t for t in tokens if t not in _STOPWORDS}


def build_signature_keys(record: MaterialRecord) -> set[str]:
    """Constrói o conjunto de chaves de assinatura de um registro."""
    keys: set[str] = set()
    features = extract_features(record.texto_dados_basicos)

    if features.tipo:
        keys.add(f"TIPO:{features.tipo}")
    if features.material:
        keys.add(f"MAT:{features.material}")
    if features.secao is not None:
        keys.add(f"SECAO:{features.secao:g}")
    if features.diametro is not None:
        keys.add(f"DIAM:{features.diametro:g}")
    if features.diametro_interno is not None:
        keys.add(f"DI:{features.diametro_interno:g}")
    if features.diametro_externo is not None:
        keys.add(f"DE:{features.diametro_externo:g}")
    if features.tensao:
        keys.add(f"TENSAO:{features.tensao}")

    tokens = sorted(_significant_tokens(record.texto_dados_basicos))
    for token in tokens[:MAX_SIGNIFICANT_TOKENS_PER_RECORD]:
        keys.add(f"TOK:{token}")

    return keys


def find_candidate_pairs(records: list[MaterialRecord]) -> set[tuple[int, int]]:
    """Retorna pares de índices (i, j), i < j, de registros candidatos a
    serem comparados em detalhe (compartilham ao menos uma chave de
    assinatura, dentro de um bucket de tamanho administrável).
    """
    inverted_index: dict[str, list[int]] = {}

    for idx, record in enumerate(records):
        for key in build_signature_keys(record):
            inverted_index.setdefault(key, []).append(idx)

    candidate_pairs: set[tuple[int, int]] = set()

    for indices in inverted_index.values():
        if len(indices) < 2 or len(indices) > MAX_BUCKET_SIZE:
            continue
        for i, j in combinations(sorted(indices), 2):
            candidate_pairs.add((i, j))

    return candidate_pairs
