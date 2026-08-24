"""Normalização de textos técnicos para comparação.

O objetivo é produzir representações comparáveis de textos que descrevem o
mesmo significado de formas diferentes (maiúsculas/minúsculas, acentos,
espaçamento, pontuação, símbolos de unidade). A normalização NUNCA remove
informação técnica: números permanecem exatamente como estão (apenas o
espaçamento ao redor deles é padronizado).
"""

from __future__ import annotations

import re
import unicodedata

# Abreviações técnicas seguras (whole-word), usadas com frequência em textos
# de materiais. Expandidas para reduzir divergência textual entre registros
# que descrevem a mesma característica de formas diferentes.
ABBREVIATIONS: dict[str, str] = {
    "DIAM": "DIAMETRO",
    "INT": "INTERNO",
    "EXT": "EXTERNO",
    "COMPR": "COMPRIMENTO",
    "LARG": "LARGURA",
    "ALT": "ALTURA",
    "ESP": "ESPESSURA",
    "TENS": "TENSAO",
    "QTD": "QUANTIDADE",
    "QTDE": "QUANTIDADE",
    "FAB": "FABRICANTE",
    "REF": "REFERENCIA",
    "MOD": "MODELO",
    "TEMP": "TEMPERATURA",
    "PRESS": "PRESSAO",
    "DIANT": "DIANTEIRO",
    "TRAS": "TRASEIRO",
    "ESQ": "ESQUERDO",
    "DIR": "DIREITO",
    "SUP": "SUPERIOR",
    "INF": "INFERIOR",
}

# Unidades reconhecidas para colar ao número imediatamente anterior
# (ex.: "35 MM2" -> "35MM2"). A lista é mantida enxuta e específica o
# suficiente para não colidir com palavras comuns.
_UNIT_TOKENS = [
    "MM2", "MM3", "MM", "CM2", "CM3", "CM", "M2", "M3", "M",
    "KV", "V", "A", "W", "KW", "HZ", "KG", "G", "L", "ML",
    "PSI", "BAR", "C", "F", "POL", "OHM",
]
_UNIT_PATTERN = re.compile(
    r"(?<=\d)\s+(" + "|".join(sorted(_UNIT_TOKENS, key=len, reverse=True)) + r")\b"
)


def strip_accents(text: str) -> str:
    """Remove marcas diacríticas preservando a letra base."""
    normalized = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in normalized if not unicodedata.combining(ch))


def _replace_symbols(text: str) -> str:
    replacements = {
        "²": "2",
        "³": "3",
        "°": "",
        "º": "",
        "ª": "",
        "“": '"',
        "”": '"',
        "‘": "'",
        "’": "'",
        "–": "-",
        "—": "-",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text


def _standardize_hyphens_and_slashes(text: str) -> str:
    """Remove espaços ao redor de '-' e '/' quando cercados por caracteres
    alfanuméricos, tratando-os como parte de um mesmo token técnico
    (ex.: "0,6 - 1KV" -> "0,6-1KV", "PVC / PE" -> "PVC/PE").
    """
    text = re.sub(r"\s*-\s*", "-", text)
    text = re.sub(r"\s*/\s*", "/", text)
    return text


def _attach_units_to_numbers(text: str) -> str:
    """Remove o espaço entre um número e a unidade que o segue
    (ex.: "35 MM2" -> "35MM2"), sem alterar o valor numérico."""
    return _UNIT_PATTERN.sub(lambda m: m.group(1), text)


def _remove_dangling_dots(text: str) -> str:
    """Remove pontos usados como abreviação (ex.: 'DIAM.') mas preserva
    vírgulas e pontos decimais dentro de números (ex.: '60,00', '0.6')."""
    text = re.sub(r"(?<=[A-Z])\.(?=\s|$)", "", text)
    text = re.sub(r"(?<=[A-Z])\.(?=[A-Z0-9])", " ", text)
    return text


def _expand_abbreviations(text: str) -> str:
    def _expand(match: re.Match) -> str:
        word = match.group(0)
        return ABBREVIATIONS.get(word, word)

    return re.sub(r"\b[A-Z]+\b", _expand, text)


def _collapse_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def normalize_text(text: str | None) -> str:
    """Pipeline completo de normalização de um texto técnico.

    Preserva números integralmente. Não funde palavras diferentes que
    apenas *podem* ser sinônimos (ex.: FLEX / FLEXÍVEL) — essa é uma
    decisão de camada semântica, tratada em Sprints futuras.
    """
    if text is None:
        return ""

    text = str(text)
    if text.strip() == "":
        return ""

    text = _replace_symbols(text)
    text = strip_accents(text)
    text = text.upper()
    text = _remove_dangling_dots(text)
    text = _standardize_hyphens_and_slashes(text)
    text = _attach_units_to_numbers(text)
    text = re.sub(r"[^\w\s,.\-/%]", " ", text)
    text = _expand_abbreviations(text)
    text = _collapse_whitespace(text)

    return text
