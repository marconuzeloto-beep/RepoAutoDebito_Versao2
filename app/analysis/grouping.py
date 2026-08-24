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
from dataclasses import dataclass, field
from itertools import combinations

from app.analysis.extractor import extract_features
from app.analysis.normalizer import normalize_text
from app.config.settings import scoring_config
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


class _UnionFind:
    """Estrutura union-find simples (path compression) usada para agrupar
    índices de registros conectados por pares de alta similaridade."""

    def __init__(self, size: int) -> None:
        self._parent = list(range(size))

    def find(self, x: int) -> int:
        while self._parent[x] != x:
            self._parent[x] = self._parent[self._parent[x]]
            x = self._parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        root_a, root_b = self.find(a), self.find(b)
        if root_a != root_b:
            self._parent[root_b] = root_a

    def components(self) -> dict[int, list[int]]:
        groups: dict[int, list[int]] = {}
        for idx in range(len(self._parent)):
            groups.setdefault(self.find(idx), []).append(idx)
        return groups


@dataclass
class DuplicateGroup:
    group_id: str
    material_ids: list[str] = field(default_factory=list)
    record_indices: list[int] = field(default_factory=list)
    average_score: float = 0.0

    @property
    def size(self) -> int:
        return len(self.material_ids)


def build_duplicate_groups(
    records: list[MaterialRecord],
    pair_scores: dict[tuple[int, int], float],
    min_group_score: float | None = None,
) -> list[DuplicateGroup]:
    """Identifica grupos de 3 ou mais registros que provavelmente
    representam o mesmo produto, a partir dos scores já calculados para
    os pares candidatos.

    Dois registros só ficam no mesmo grupo se houver um "caminho" de
    pares com score >= `min_group_score` os conectando (união
    transitiva), evitando duplicar a informação já presente nos pares
    individuais em uma explosão de grupos redundantes.
    """
    threshold = min_group_score if min_group_score is not None else scoring_config.min_score

    union_find = _UnionFind(len(records))
    for (i, j), score in pair_scores.items():
        if score >= threshold:
            union_find.union(i, j)

    groups: list[DuplicateGroup] = []
    counter = 1
    for indices in union_find.components().values():
        if len(indices) < 3:
            continue

        sorted_indices = sorted(indices)
        index_set = set(sorted_indices)
        scores_in_group = [
            score
            for (i, j), score in pair_scores.items()
            if i in index_set and j in index_set
        ]
        average_score = round(sum(scores_in_group) / len(scores_in_group), 2) if scores_in_group else 0.0

        groups.append(
            DuplicateGroup(
                group_id=f"Grupo de duplicidade #{counter:03d}",
                material_ids=[records[idx].material_id for idx in sorted_indices],
                record_indices=sorted_indices,
                average_score=average_score,
            )
        )
        counter += 1

    return groups
