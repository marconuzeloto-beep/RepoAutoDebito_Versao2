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
