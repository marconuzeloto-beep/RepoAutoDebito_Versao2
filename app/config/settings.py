"""Configuração centralizada da aplicação."""

from __future__ import annotations

import sys
from pathlib import Path
from dataclasses import dataclass, field


def _base_dir() -> Path:
    """Retorna o diretório onde ficam os arquivos GRAVÁVEIS/persistentes da
    aplicação (logs, dados de exemplo).

    Empacotado com PyInstaller, isso é o diretório onde o .exe está (para
    que os logs sobrevivam entre execuções). Em desenvolvimento, é a raiz
    do projeto.
    """
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent.parent


def _resource_dir() -> Path:
    """Retorna o diretório onde ficam os recursos SOMENTE LEITURA
    empacotados junto ao executável (ex.: frontend/).

    Em um build "onefile" do PyInstaller, esses arquivos são extraídos em
    tempo de execução para uma pasta temporária apontada por
    `sys._MEIPASS` — diferente do diretório do .exe. Em desenvolvimento,
    é a raiz do projeto (igual a `_base_dir`).
    """
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    return Path(__file__).resolve().parent.parent.parent


@dataclass(frozen=True)
class Settings:
    app_name: str = "Detector de Duplicidades de Materiais"
    app_version: str = "0.1.0"

    host: str = "127.0.0.1"
    port: int = 8765

    base_dir: Path = field(default_factory=_base_dir)
    resource_dir: Path = field(default_factory=_resource_dir)

    open_browser: bool = True

    log_level: str = "INFO"

    @property
    def frontend_dir(self) -> Path:
        return self.resource_dir / "frontend"

    @property
    def logs_dir(self) -> Path:
        return self.base_dir / "logs"

    @property
    def sample_data_dir(self) -> Path:
        return self.base_dir / "sample_data"

    @property
    def log_file(self) -> Path:
        return self.logs_dir / "app.log"


settings = Settings()


@dataclass
class ScoringConfig:
    """Configuração central do cálculo de score de probabilidade de
    duplicidade. Todos os valores são deliberadamente configuráveis em um
    único lugar (ver README/PROJECT_STATUS: "onde alterar os pesos")."""

    min_score: float = 80.0

    weight_technical: float = 40.0
    weight_type: float = 15.0
    weight_text: float = 20.0
    weight_semantic: float = 15.0
    weight_units: float = 5.0
    weight_other: float = 5.0

    # Faixas de classificação (limiar mínimo, rótulo), da mais alta para a
    # mais baixa. O score é uma PROBABILIDADE de duplicidade, não uma
    # verdade absoluta.
    classification_bands: list[tuple[float, str]] = field(
        default_factory=lambda: [
            (95.0, "Duplicidade muito provável"),
            (90.0, "Duplicidade provável"),
            (85.0, "Forte candidato"),
            (80.0, "Candidato para revisão"),
        ]
    )

    @property
    def total_weight(self) -> float:
        return (
            self.weight_technical
            + self.weight_type
            + self.weight_text
            + self.weight_semantic
            + self.weight_units
            + self.weight_other
        )


scoring_config = ScoringConfig()
