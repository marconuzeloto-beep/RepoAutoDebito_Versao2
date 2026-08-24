# Detector de Duplicidades de Materiais

Sistema local (sem envio de dados para a internet) para identificar possíveis
materiais duplicados em planilhas Excel, com base no campo **Texto Dados
Básicos**.

> Projeto em desenvolvimento incremental por Sprints. Este README será
> expandido nas Sprints finais (documentação de usuário final e de
> desenvolvedor).

## Status atual

**Sprint 1 concluída** — fundação do projeto (servidor local FastAPI,
frontend básico, logging, configuração centralizada).

## Executando em ambiente de desenvolvimento

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m app.main
```

O servidor sobe em `http://127.0.0.1:8765` e abre o navegador automaticamente.

## Testes

```bash
pytest -v
```

Veja `PROJECT_STATUS.md` para o estado detalhado do projeto, Sprint atual e
próximos passos.
