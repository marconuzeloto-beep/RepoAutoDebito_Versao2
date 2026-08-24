"""Configuração centralizada da aplicação."""

from __future__ import annotations

import sys
from pathlib import Path
from dataclasses import dataclass, field


def _base_dir() -> Path:
    """Retorna o diretório base da aplicação.

    Quando empacotado com PyInstaller, os recursos residem ao lado do
    executável (sys._MEIPASS para dados congelados, senão o diretório do
    .exe), e não no diretório de trabalho de onde o processo foi iniciado.
    """
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent.parent


@dataclass(frozen=True)
class Settings:
    app_name: str = "Detector de Duplicidades de Materiais"
    app_version: str = "0.1.0"

    host: str = "127.0.0.1"
    port: int = 8765

    base_dir: Path = field(default_factory=_base_dir)

    open_browser: bool = True

    log_level: str = "INFO"

    @property
    def frontend_dir(self) -> Path:
        return self.base_dir / "frontend"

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
