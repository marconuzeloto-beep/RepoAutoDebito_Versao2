# PROJECT_STATUS

## Sprint atual
Sprint 1 — Fundação do Projeto

## Sprint concluída
Sprint 1

## Funcionalidades implementadas
- Estrutura de diretórios completa do projeto (`app/`, `frontend/`, `tests/`,
  `sample_data/`, `logs/`, `build/`), seguindo a arquitetura definida, com
  módulos placeholder (`__init__.py`) já criados para `excel`, `analysis`,
  `models` e `services`, prontos para as próximas Sprints.
- Configuração centralizada (`app/config/settings.py`) com dataclass
  `Settings`, incluindo detecção de diretório base compatível com execução
  via PyInstaller (`sys.frozen` / `sys._MEIPASS`).
- Logging centralizado (`app/config/logging_config.py`) com
  `RotatingFileHandler` gravando em `logs/app.log` + saída em console.
- Servidor FastAPI (`app/main.py`) que:
  - serve o frontend estático (`/static/...`) e a página inicial (`/`);
  - inclui o router de API (`/api/...`);
  - abre o navegador automaticamente após o servidor subir (thread separada
    com pequeno delay).
- Endpoint `GET /api/health` retornando `{"status": "ok"}`.
- Endpoint `GET /api/status` retornando nome/versão/status da aplicação.
- Frontend básico (`frontend/index.html`, `css/style.css`, `js/app.js`)
  exibindo "Detector de Duplicidades de Materiais", "Sistema iniciado com
  sucesso." e o status ONLINE consultado dinamicamente via `/api/health`.
- `frontend/js/results.js` criado como placeholder (uso a partir da Sprint
  de resultados).
- `requirements.txt`, `.gitignore`, `README.md` (executar em dev, testes) e
  este `PROJECT_STATUS.md`.

## Arquivos principais
```
app/main.py
app/config/settings.py
app/config/logging_config.py
app/api/routes.py
app/api/schemas.py
frontend/index.html
frontend/css/style.css
frontend/js/app.js
tests/test_sprint1_foundation.py
requirements.txt
README.md
```

## Testes executados
`pytest tests/ -v` (6 testes, via `TestClient` do FastAPI):
1. `test_health_endpoint_returns_ok`
2. `test_status_endpoint_reports_online`
3. `test_index_page_is_served`
4. `test_static_assets_are_mounted`
5. `test_log_file_is_created_after_request`
6. `test_settings_are_loaded_with_expected_defaults`

Adicionalmente, validação manual de subida real do servidor (`python -m
app.main`) com `curl` em `/`, `/api/health` e `/api/status`, confirmando
respostas HTTP 200 e geração de `logs/app.log` com as etapas de
inicialização/shutdown.

## Testes aprovados
6/6 testes automatizados aprovados. Validação manual do servidor real
aprovada.

## Problemas conhecidos
- Nenhum bloqueante para a Sprint 1. `webbrowser.open()` não tem efeito
  visível em ambiente headless/CI (esperado); em um Windows real com
  navegador padrão configurado, deve abrir normalmente.
- Empacotamento `.exe` (PyInstaller) ainda não foi testado — previsto para
  Sprint 14/15.

## Decisões arquiteturais
- `Settings` como `dataclass(frozen=True)` para configuração central,
  já preparada para compatibilidade com PyInstaller (`sys.frozen`).
- Logging via `RotatingFileHandler` (5 MB, 5 backups) para evitar arquivos de
  log crescendo indefinidamente em uso prolongado.
- Frontend servido como arquivos estáticos simples (sem framework JS), como
  pedido no escopo (HTML + CSS + JS puro).
- Estrutura de pastas para Sprints futuras (`excel/`, `analysis/`, `models/`,
  `services/`) já criada com `__init__.py` vazios, sem lógica implementada
  ainda — evita retrabalho de estrutura mais adiante.

## Próxima Sprint
Sprint 2 — Leitura e Validação do Excel: upload de `.xlsx`, localização de
colunas por nome de cabeçalho (`Material`, `Texto Dados Básicos`, etc.),
validação de estrutura, contagem de registros, detecção de células vazias e
modelo interno `MaterialRecord`. **Nº Antigo não deve ser usado na análise.**

## Pendências
- Nenhuma pendência da Sprint 1 em aberto.
