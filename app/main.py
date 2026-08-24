"""Ponto de entrada da aplicação: servidor FastAPI + inicialização."""

from __future__ import annotations

import threading
import time
import webbrowser

import uvicorn
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse

from app.config.settings import settings
from app.config.logging_config import setup_logging, get_logger
from app.api.routes import router as api_router

setup_logging()
logger = get_logger(__name__)

app = FastAPI(title=settings.app_name, version=settings.app_version)

app.include_router(api_router)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Garante que nenhum erro inesperado derrube o servidor ou exponha um
    traceback bruto ao usuário: registra o erro completo no log e retorna
    uma mensagem amigável."""
    logger.exception("Erro não tratado em %s %s: %s", request.method, request.url.path, exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Ocorreu um erro interno inesperado. Consulte logs/app.log para mais detalhes."},
    )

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
