# PROJECT_STATUS

## Sprint atual
Sprint 16 — Documentação final

## Sprint concluída
Sprints 1 a 16 (projeto completo)

## Funcionalidades implementadas

| Sprint | Entregável |
| ------ | ---------- |
| 1 | Fundação: servidor FastAPI local, frontend básico, logging centralizado, `/api/health` |
| 2 | Leitura/validação de Excel: colunas localizadas por nome, `MaterialRecord`, `Nº Antigo` nunca usado |
| 3 | Normalização de texto preservando informação numérica |
| 4 | Extração de características técnicas estruturadas (tipo, dimensões, tensão, material, cor, etc.) |
| 5 | Comparação de materiais: similaridade textual/semântica local + comparação técnica campo a campo |
| 6 | Score final de probabilidade de duplicidade (pesos configuráveis) + filtro de 80% |
| 7 | Agrupamento de candidatos (blocking) para evitar comparação O(n²) |
| 8 | Detecção de grupos de 3+ materiais duplicados (union-find) |
| 9-10 | Orquestração em background (progresso/cancelamento) + interface de resultados (tabela, filtros, detalhamento lado a lado) |
| 11 | Exportação para Excel (Resumo/Resultados/Grupos/Estatísticas) |
| 12 | Logs completos, handler global de erros amigável, cancelamento seguro reforçado |
| 13 | Testes integrados dos Casos A-F do enunciado do projeto |
| 14-15 | Empacotamento `.exe` via PyInstaller, validado com build onefile + execução em ambiente limpo |
| 16 | Documentação final (este arquivo + README.md) |

Todas as funcionalidades de Sprints anteriores foram preservadas — nenhuma
foi removida ou substituída ao longo do desenvolvimento.

## Arquivos principais

```
app/main.py                              servidor FastAPI + handler de erros global
app/config/settings.py                   Settings + ScoringConfig (pesos/faixas configuráveis)
app/config/logging_config.py             logging rotativo (logs/app.log)
app/api/routes.py                        todos os endpoints REST
app/api/schemas.py                       schemas Pydantic
app/excel/reader.py                      leitura .xlsx em memória + detecção de cabeçalho
app/excel/validator.py                   localização de colunas por nome + validação
app/excel/exporter.py                    geração do .xlsx de saída
app/analysis/normalizer.py               normalização de texto
app/analysis/extractor.py                extração de características técnicas
app/analysis/similarity.py               similaridade textual/semântica local
app/analysis/technical_comparison.py     comparação técnica campo a campo
app/analysis/scoring.py                  score final + explicação textual
app/analysis/grouping.py                 candidatos (blocking) + grupos de duplicidade
app/models/material.py                   MaterialRecord
app/services/analysis_service.py         orquestração do job de análise (thread/progresso/cancelamento)
app/services/export_service.py           AnalysisJob -> dados para o exporter
frontend/index.html, css/, js/           interface completa (upload, progresso, resultados, detalhamento)
DetectorDuplicidades.spec                spec do PyInstaller
build/build_exe.bat                      script de build Windows
tests/test_sprint1_*.py .. test_sprint13_*.py   160 testes automatizados
```

## Testes executados

`pytest tests/ -v` — **160 testes, todos aprovados**, cobrindo:

- servidor/health/status/frontend (Sprint 1);
- leitura/validação de Excel: estrutura válida, coluna faltando, células
  vazias, caracteres especiais, cabeçalho deslocado, volume (Sprint 2);
- 46 casos de normalização de texto (Sprint 3);
- extração de características técnicas: cabos, rolamentos, retentores,
  fitas, adesivos, textos confusos (Sprint 4);
- similaridade e comparação técnica, incluindo o exemplo do rolamento do
  enunciado (Sprint 5);
- score final e classificação, incluindo o exemplo do rolamento (Sprint 6);
- agrupamento de candidatos com teste de performance (3.000 registros
  sintéticos, < 30s) (Sprint 7);
- detecção de grupos de 3+ materiais (Sprint 8);
- fluxo completo de análise via API (progresso, cancelamento, resultados,
  detalhamento, grupos) (Sprints 9-10);
- exportação para Excel com as 4 abas (Sprint 11);
- logs, cancelamento seguro e tratamento de erros amigável (Sprint 12);
- **Casos A-F do enunciado do projeto** (Sprint 13):
  - A: textos praticamente iguais → score ≥ 95%;
  - B: mesmo produto, redação diferente → score ≥ 90%;
  - C: mesmo tipo, número técnico diferente → score reduzido;
  - D: produtos completamente diferentes → score < 80%;
  - E: três registros do mesmo produto → grupo de duplicidade;
  - F: características incompletas → sistema não inventa dados.

Validação manual adicional (fora do pytest): servidor real via
`python -m app.main` + `curl`; build via PyInstaller executado com PATH
restrito a partir de diretório limpo, cobrindo upload → análise →
progresso → exportação ponta a ponta pelo `.exe` empacotado.

## Testes aprovados
160/160 (100%).

## Problemas conhecidos

- **Empacotamento validado em Linux, não em Windows real.** O ambiente
  desta sessão de desenvolvimento é Linux; o `.spec` do PyInstaller foi
  testado gerando (e executando) um binário Linux como proxy de
  validação — incluindo a correção de um bug real (`ImportError` do
  numpy por extensões binárias não coletadas, corrigido com
  `collect_all`). O teste final descrito na Sprint 15 (máquina Windows
  10/11 real, sem Python instalado) continua sendo uma pendência a ser
  executada por quem tiver acesso a essa máquina.
- A extração de características é baseada em regras/regex (não em um
  modelo de linguagem), por design — não interpreta 100% dos textos
  livres, mas é extensível (ver README.md, "Onde adicionar novos
  tipos/materiais/características").
- O registro de jobs de análise é em memória (processo único local);
  reiniciar o servidor limpa os jobs em andamento/concluídos — aceitável
  para um sistema local de uso pontual, mas vale citar caso o projeto
  evolua para uso prolongado/multiusuário.

## Decisões arquiteturais

- **100% local:** leitura de Excel em memória (nunca grava o arquivo do
  usuário em disco), sem chamadas de rede, camada "semântica" via
  dicionário de sinônimos local (não um serviço externo).
- **Score como probabilidade, não verdade:** `ScoreBreakdown.final_score`
  é documentado e testado como uma estimativa combinando múltiplas
  evidências (texto + semântica + tipo + características técnicas +
  unidades), nunca tratado como fato absoluto na UI ou na exportação.
- **Regra de ouro aplicada:** divergências técnicas críticas (dimensão,
  tensão, seção) reduzem fortemente o score mesmo com alta similaridade
  textual — validado explicitamente pelo exemplo do rolamento do
  enunciado do projeto (Sprints 5, 6 e 13).
- **Não inventar dados:** um campo só é comparado (como coincidência ou
  divergência) quando ambos os materiais possuem valor para ele —
  testado explicitamente no Caso F.
- **Separação leitura/gravação em build empacotado:** `base_dir`
  (gravável, ao lado do `.exe`) vs `resource_dir` (leitura, `sys._MEIPASS`
  em builds onefile) — necessário para logs persistirem e o frontend ser
  encontrado corretamente após o empacotamento.
- **Blocking multi-chave para agrupamento:** evita tanto O(n²) quanto
  rigidez excessiva (um material não é descartado só por cair em um
  "grupo" inicial diferente — múltiplas chaves de assinatura por
  registro dão múltiplas chances de virar candidato).

## Próxima Sprint
Nenhuma — todas as 16 Sprints do escopo foram concluídas. Trabalho futuro
sugerido (fora do escopo original): teste final em máquina Windows real
(Sprint 15 formal), e possível evolução para múltiplos usuários/jobs
persistentes caso o uso deixe de ser pontual/local.

## Pendências
- Validar `DetectorDuplicidades.exe` (build gerado via `pyinstaller
  DetectorDuplicidades.spec`) em uma máquina Windows 10/11 64 bits real,
  sem Python instalado — não realizável dentro desta sessão de
  desenvolvimento (ambiente Linux).
