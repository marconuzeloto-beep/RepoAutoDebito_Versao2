"""Ponto de entrada da aplicação: servidor FastAPI + inicialização."""

from __future__ import annotations

import threading
import time
import webbrowser

import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.config.settings import settings
from app.config.logging_config import setup_logging, get_logger
from app.api.routes import router as api_router

setup_logging()
logger = get_logger(__name__)

app = FastAPI(title=settings.app_name, version=settings.app_version)

app.include_router(api_router)

if settings.frontend_dir.exists():
    app.mount(
        "/static",
        StaticFiles(directory=str(settings.frontend_dir)),
        name="static",
    )


@app.get("/")
def index() -> FileResponse:
    return FileResponse(str(settings.frontend_dir / "index.html"))


def _open_browser_when_ready(url: str) -> None:
    time.sleep(1.0)
    logger.info("Abrindo navegador em %s", url)
    webbrowser.open(url)


def main() -> None:
    url = f"http://{settings.host}:{settings.port}"
    logger.info("Iniciando %s v%s", settings.app_name, settings.app_version)
    logger.info("Servidor local: %s", url)

    if settings.open_browser:
        threading.Thread(
            target=_open_browser_when_ready, args=(url,), daemon=True
        ).start()

    uvicorn.run(app, host=settings.host, port=settings.port, log_config=None)


if __name__ == "__main__":
    main()
