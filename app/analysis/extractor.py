"""Extração de características técnicas estruturadas a partir de textos.

O sistema não precisa interpretar 100% dos textos com perfeição — o
objetivo é extrair o máximo de contexto estruturado possível, sempre
associando números ao seu significado (ex.: `diametro_interno=60`, não
apenas o número `60` solto). A lista de tipos/materiais/cores é
extensível: adicionar um novo termo às constantes no topo do arquivo é
suficiente para o sistema passar a reconhecê-lo.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Optional

from app.analysis.normalizer import normalize_text

# Tipos de material reconhecidos (extensível). A ordem não importa: o
# primeiro tipo encontrado no texto (da esquerda para a direita) é usado.
TYPE_KEYWORDS = [
    "CABO", "ROLAMENTO", "RETENTOR", "MANGUEIRA", "FITA ADESIVA", "FITA",
    "ADESIVO", "PARAFUSO", "PORCA", "ARRUELA", "CONECTOR", "VALVULA",
    "FLANGE", "JUNTA", "CORREIA", "MANCAL", "BUCHA", "ANEL", "VEDACAO",
    "SENSOR", "MOTOR", "BOMBA", "FILTRO", "LAMPADA", "REATOR", "DISJUNTOR",
    "CONTATOR", "RELE", "TERMINAL", "ABRACADEIRA", "MOLA", "ENGRENAGEM",
    "TAMPA", "CARCACA", "SUPORTE", "BRACO", "EIXO", "POLIA", "PINO",
    "CARTER", "CABECOTE", "BLOCO", "COXIM", "BUZINA", "COIFA",
]

# Palavras de posição/orientação: mesmo com o mesmo tipo, "TAMPA
# DIANTEIRA" e "TAMPA TRASEIRA" são peças fisicamente diferentes — este
# campo é tratado como crítico na comparação (ver technical_comparison.py).
POSITION_KEYWORDS = [
    "DIANTEIRO", "DIANTEIRA", "TRASEIRO", "TRASEIRA",
    "ESQUERDO", "ESQUERDA", "DIREITO", "DIREITA",
    "SUPERIOR", "INFERIOR", "FRONTAL", "POSTERIOR",
]

# Forma canônica (masculina) de cada palavra de posição, para que a mera
# concordância de gênero ("DIANTEIRA" vs "DIANTEIRO") não seja tratada
# como uma divergência real de peça.
_POSITION_CANONICAL = {
    "DIANTEIRA": "DIANTEIRO",
    "TRASEIRA": "TRASEIRO",
    "ESQUERDA": "ESQUERDO",
    "DIREITA": "DIREITO",
}

# Quantas palavras iniciais do texto são consideradas ao detectar o tipo.
# Restringir a janela evita falsos positivos em que uma palavra-chave de
# tipo aparece no MEIO da descrição (ex.: "MOTOR" citado incidentalmente)
# em vez de ser o tipo real do material.
TYPE_SEARCH_WORD_WINDOW = 4

MATERIAL_KEYWORDS = [
    "BORRACHA NITRILICA", "BORRACHA NATURAL", "BORRACHA SILICONE", "BORRACHA",
    "ACO INOX", "ACO CARBONO", "ACO", "COBRE", "ALUMINIO", "LATAO", "BRONZE",
    "FERRO FUNDIDO", "FERRO", "INOX", "PLASTICO", "NYLON", "POLIETILENO",
    "POLIPROPILENO", "PVC",
]

ISOLATION_KEYWORDS = ["XLPE", "EPDM", "SILICONE", "PVC", "PE"]

COLOR_KEYWORDS = [
    "PRETA", "PRETO", "BRANCA", "BRANCO", "AZUL", "VERMELHA", "VERMELHO",
    "VERDE", "AMARELA", "AMARELO", "CINZA", "MARROM", "LARANJA", "ROSA",
]

_NUM = r"(-?\d+[,.]?\d*)"


@dataclass
class TechnicalFeatures:
    tipo: Optional[str] = None

    diametro: Optional[float] = None
    diametro_interno: Optional[float] = None
    diametro_externo: Optional[float] = None
    altura: Optional[float] = None
    comprimento: Optional[float] = None
    largura: Optional[float] = None
    espessura: Optional[float] = None

    tensao: Optional[str] = None
    potencia: Optional[float] = None
    corrente: Optional[float] = None
    frequencia: Optional[float] = None

    quantidade: Optional[float] = None
    numero_condutores: Optional[int] = None
    numero_vias: Optional[int] = None
    secao: Optional[float] = None
    capacidade: Optional[float] = None
    temperatura: Optional[float] = None
    pressao: Optional[float] = None

    material: Optional[str] = None
    cor: Optional[str] = None
    isolacao: Optional[str] = None
    posicao: Optional[str] = None
    modelo: Optional[str] = None
    referencia: Optional[str] = None
    marca: Optional[str] = None

    numeros: tuple[float, ...] = ()
    """Todos os números que aparecem no texto, capturados literalmente —
    inclusive os que não têm um rótulo técnico reconhecido (ex.: um
    código ou dimensão que o extractor ainda não sabe nomear). Serve como
    rede de segurança: números diferentes quase sempre significam peças
    diferentes, mesmo quando o texto ao redor é muito parecido."""

    def to_dict(self) -> dict:
        return {
            k: v
            for k, v in asdict(self).items()
            if v is not None and v != ()
        }


def _parse_number(raw: str) -> float:
    return float(raw.replace(",", "."))


def _find_first_keyword(
    text: str, keywords: list[str], word_window: Optional[int] = None
) -> Optional[str]:
    """Retorna a primeira ocorrência (por posição no texto) entre as
    keywords fornecidas, preferindo a mais específica (mais longa) quando
    há empate na posição.

    `word_window`, se fornecido, restringe a busca às primeiras N
    palavras do texto — evita que uma keyword citada incidentalmente no
    meio de uma descrição longa seja confundida com a característica
    principal (ex.: tipo do material)."""
    search_space = text
    if word_window is not None:
        search_space = " ".join(text.split()[:word_window])

    best_pos = None
    best_keyword = None
    best_len = -1
    for keyword in keywords:
        match = re.search(rf"\b{re.escape(keyword)}\b", search_space)
        if match is None:
            continue
        pos = match.start()
        if best_pos is None or pos < best_pos or (pos == best_pos and len(keyword) > best_len):
            best_pos = pos
            best_keyword = keyword
            best_len = len(keyword)
    return best_keyword


def _extract_all_numbers(text: str) -> tuple[float, ...]:
    """Captura TODOS os números presentes no texto, com ou sem rótulo
    reconhecido, como uma rede de segurança adicional às dimensões
    contextuais já extraídas (ver docstring de `TechnicalFeatures.numeros`)."""
    raw_numbers = re.findall(r"\d+[,.]?\d*", text)
    return tuple(sorted(_parse_number(n) for n in raw_numbers))


def _extract_dimension(text: str, label: str) -> Optional[float]:
    match = re.search(rf"\b{label}[:\s]*{_NUM}", text)
    if match:
        return _parse_number(match.group(1))
    return None


def _extract_labeled_text(text: str, label: str, max_words: int = 1) -> Optional[str]:
    pattern = rf"\b{label}[:\s]+([A-Z0-9\-/]+(?:\s+[A-Z0-9\-/]+){{0,{max_words - 1}}})"
    match = re.search(pattern, text)
    if match:
        return match.group(1).strip("-/ ")
    return None


def extract_features(raw_text: Optional[str]) -> TechnicalFeatures:
    """Extrai características técnicas estruturadas de um texto (o texto é
    normalizado internamente antes da extração)."""
    features = TechnicalFeatures()

    text = normalize_text(raw_text)
    if not text:
        return features

    features.tipo = _find_first_keyword(text, TYPE_KEYWORDS, word_window=TYPE_SEARCH_WORD_WINDOW)
    posicao_raw = _find_first_keyword(text, POSITION_KEYWORDS)
    features.posicao = _POSITION_CANONICAL.get(posicao_raw, posicao_raw) if posicao_raw else None
    features.numeros = _extract_all_numbers(text)

    # Dimensões com contexto explícito (interno/externo antes do genérico).
    features.diametro_interno = _extract_dimension(text, "DIAMETRO INTERNO")
    features.diametro_externo = _extract_dimension(text, "DIAMETRO EXTERNO")
    if features.diametro_interno is None and features.diametro_externo is None:
        features.diametro = _extract_dimension(text, "DIAMETRO")

    features.altura = _extract_dimension(text, "ALTURA")
    features.comprimento = _extract_dimension(text, "COMPRIMENTO")
    features.largura = _extract_dimension(text, "LARGURA")
    features.espessura = _extract_dimension(text, "ESPESSURA")
    features.capacidade = _extract_dimension(text, "CAPACIDADE")
    features.temperatura = _extract_dimension(text, "TEMPERATURA")
    features.pressao = _extract_dimension(text, "PRESSAO")

    quantidade = _extract_dimension(text, "QUANTIDADE")
    if quantidade is not None:
        features.quantidade = quantidade

    # Tensão: mantém a representação textual (ex.: "0,6-1KV", "220V"),
    # pois é comparada como característica categórica, não numérica pura.
    tensao_match = re.search(r"\b(\d+[,.]?\d*-\d+[,.]?\d*KV|\d+[,.]?\d*KV|\d+[,.]?\d*V)\b", text)
    if tensao_match:
        features.tensao = tensao_match.group(1)

    potencia_match = re.search(rf"\b{_NUM}KW\b", text) or re.search(rf"\b{_NUM}W\b", text)
    if potencia_match:
        features.potencia = _parse_number(potencia_match.group(1))

    corrente_match = re.search(rf"\b{_NUM}A\b", text)
    if corrente_match:
        features.corrente = _parse_number(corrente_match.group(1))

    frequencia_match = re.search(rf"\b{_NUM}HZ\b", text)
    if frequencia_match:
        features.frequencia = _parse_number(frequencia_match.group(1))

    condutores_match = re.search(r"\b(\d+)\s*CONDUTOR", text)
    if condutores_match:
        features.numero_condutores = int(condutores_match.group(1))

    vias_match = re.search(r"\b(\d+)\s*VIAS?\b", text)
    if vias_match:
        features.numero_vias = int(vias_match.group(1))

    secao_match = re.search(rf"\b{_NUM}MM2\b", text)
    if secao_match:
        features.secao = _parse_number(secao_match.group(1))

    material_explicit = _extract_labeled_text(text, "MATERIAL", max_words=3)
    if material_explicit:
        keyword = _find_first_keyword(material_explicit, MATERIAL_KEYWORDS)
        features.material = keyword or material_explicit.split(" ")[0]
    else:
        features.material = _find_first_keyword(text, MATERIAL_KEYWORDS)

    features.isolacao = _find_first_keyword(text, ISOLATION_KEYWORDS)
    features.cor = _find_first_keyword(text, COLOR_KEYWORDS)

    features.modelo = _extract_labeled_text(text, "MODELO")
    features.referencia = _extract_labeled_text(text, "REFERENCIA")
    features.marca = _extract_labeled_text(text, "MARCA")

    return features
