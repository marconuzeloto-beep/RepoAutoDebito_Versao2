# Detector de Duplicidades de Materiais

Sistema local (sem envio de dados para a internet, sem APIs externas) para
identificar possíveis materiais duplicados em planilhas Excel — não apenas
textos parecidos, mas materiais que **provavelmente representam o mesmo
produto físico/técnico**, cadastrados mais de uma vez com descrições
diferentes.

O campo principal de análise é **Texto Dados Básicos**. O campo **Material**
é apenas o identificador do registro. A coluna **Nº Antigo** nunca é
utilizada na análise.

---

## Parte 1 — Guia do usuário final

### 1. Executar

- **Com o executável (recomendado, sem instalar nada):** dê duplo clique em
  `DetectorDuplicidades.exe`. Uma janela de terminal abre (mantenha-a
  aberta enquanto usa o sistema) e o navegador padrão abre automaticamente
  em `http://127.0.0.1:8765`.
- **Em ambiente de desenvolvimento:** veja a seção "Instalação" da Parte 2.

### 2. Selecionar o Excel

Na tela inicial, clique em **Selecionar Excel** e escolha a planilha
`.xlsx`. Clique em **Validar arquivo**. O sistema mostra:

- nome do arquivo e quantidade de registros;
- quais colunas foram encontradas (localizadas pelo **nome do cabeçalho**,
  não pela posição da coluna);
- colunas obrigatórias ausentes (`Material` e `Texto Dados Básicos`), se
  houver;
- avisos, como células vazias em campos obrigatórios ou a presença da
  coluna `Nº Antigo` (que é ignorada de propósito).

### 3. Iniciar a análise

Se a planilha for válida, o botão **Iniciar análise** aparece. Ao clicar,
uma tela de progresso mostra: registros, pares candidatos, processados,
duplicidades encontradas e uma barra de progresso. É possível **cancelar a
análise** a qualquer momento — o cancelamento é seguro (não deixa o sistema
em um estado inconsistente).

Para bases grandes, a análise pode levar alguns minutos — isso é esperado
e aceitável (o sistema prioriza precisão sobre velocidade).

### 4. Interpretar o score

Cada par de materiais recebe um **score de probabilidade de duplicidade**
(0-100%) — **não é uma verdade absoluta**, é uma estimativa combinando
texto, semântica, tipo, características técnicas e unidades. Só aparecem
resultados com score **≥ 80%**:

| Faixa      | Classificação                  |
| ---------- | ------------------------------- |
| 95% - 100% | Duplicidade muito provável      |
| 90% - 94,9%| Duplicidade provável            |
| 85% - 89,9%| Forte candidato                 |
| 80% - 84,9%| Candidato para revisão          |

### 5. Visualizar detalhes

Clique em qualquer linha da tabela de **Resultados** para abrir a
comparação lado a lado: código, descrição e texto original de cada
material, mais **coincidências**, **diferenças** e uma **conclusão**
textual explicando por que o sistema chegou àquele score. A aba **Grupos**
mostra clusters de 3 ou mais materiais que provavelmente são o mesmo
produto.

### 6. Exportar resultados

Clique em **Exportar para Excel** para gerar `resultado_duplicidades.xlsx`,
com as abas **Resumo**, **Resultados**, **Grupos** e **Estatísticas**. O
arquivo original enviado nunca é alterado.

---

## Parte 2 — Guia do desenvolvedor

### Arquitetura

```
detector_duplicidades/
├── app/
│   ├── main.py                 # FastAPI app, servidor local, abre navegador
│   ├── config/
│   │   ├── settings.py         # Settings (paths, host/porta) + ScoringConfig (pesos/faixas)
│   │   └── logging_config.py   # logging centralizado (logs/app.log)
│   ├── api/
│   │   ├── routes.py           # endpoints REST
│   │   └── schemas.py          # modelos Pydantic de request/response
│   ├── excel/
│   │   ├── reader.py           # leitura .xlsx em memória + detecção de cabeçalho
│   │   ├── validator.py        # localização de colunas por nome + validação
│   │   └── exporter.py         # geração do .xlsx de saída (Resumo/Resultados/Grupos/Estatísticas)
│   ├── analysis/
│   │   ├── normalizer.py       # normalização de texto (Sprint 3)
│   │   ├── extractor.py        # extração de características técnicas (Sprint 4)
│   │   ├── similarity.py       # similaridade textual/semântica (Sprint 5)
│   │   ├── technical_comparison.py  # comparação campo a campo (Sprint 5)
│   │   ├── scoring.py          # score final + explicação (Sprint 6/10)
│   │   └── grouping.py         # candidatos (blocking) + grupos de duplicidade (Sprint 7/8)
│   ├── models/
│   │   └── material.py         # MaterialRecord
│   └── services/
│       ├── analysis_service.py # orquestração: job em background, progresso, cancelamento
│       └── export_service.py   # converte um AnalysisJob em dados para o exporter
├── frontend/                   # HTML + CSS + JS puro (sem framework, sem build step)
├── tests/                      # pytest, organizados por Sprint
├── sample_data/                # planilhas de exemplo para teste manual
├── logs/                       # logs/app.log (rotativo)
├── build/                      # build_exe.bat
└── DetectorDuplicidades.spec   # spec do PyInstaller
```

**Pipeline de análise** (`app/services/analysis_service.py`):

```
Excel (.xlsx)
  → app.excel.reader.read_excel            (leitura em memória, detecta cabeçalho)
  → app.excel.validator.validate/build_material_records
  → app.analysis.grouping.find_candidate_pairs   (evita O(n²): blocking por assinatura)
  → para cada par candidato:
      app.analysis.extractor.extract_features     (texto → características estruturadas)
      app.analysis.technical_comparison.compare_features
      app.analysis.similarity.*                    (texto/semântica)
      app.analysis.scoring.calculate_score         (combina tudo em um score final)
  → app.analysis.grouping.build_duplicate_groups  (union-find sobre os pares pontuados)
  → app.excel.exporter / app.services.export_service (exportação opcional)
```

### Instalação (ambiente de desenvolvimento)

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m app.main
```

O servidor sobe em `http://127.0.0.1:8765` e abre o navegador
automaticamente (pode ser desativado programaticamente via
`Settings(open_browser=False)`, útil em testes/CI).

### Testes

```bash
pytest tests/ -v
```

Os testes estão organizados por Sprint (`tests/test_sprintN_*.py`), do
mais fundamental (servidor/Excel) ao mais integrado (Casos A-F do
enunciado do projeto, em `test_sprint13_integration.py`). Todos os testes
usam dados sintéticos gerados em memória (`tests/excel_fixtures.py`) —
nenhum depende de arquivos externos.

### Build do executável (.exe)

No Windows, com o ambiente virtual criado e `requirements.txt` instalado:

```bat
build\build_exe.bat
```

Ou diretamente:

```bat
pyinstaller DetectorDuplicidades.spec --noconfirm
```

O executável final fica em `dist\DetectorDuplicidades.exe`. Não requer
Python, pip, Node ou qualquer biblioteca no computador de destino. O
`.spec` usa `collect_all` para numpy/pandas/openpyxl — necessário porque
essas bibliotecas embutem extensões binárias que o PyInstaller não detecta
via análise estática de imports (um `ImportError` silencioso no `.exe`
gerado, sem essa configuração, foi de fato reproduzido e corrigido durante
o desenvolvimento — ver `PROJECT_STATUS.md`).

**Importante sobre caminhos em build "onefile":** `app/config/settings.py`
distingue `base_dir` (gravável — onde ficam os logs, ao lado do `.exe`) de
`resource_dir` (somente leitura — o `frontend/` embutido, extraído em
tempo de execução para `sys._MEIPASS`). Ao adicionar novos arquivos
estáticos ou de dados, use `settings.resource_dir`, não `settings.base_dir`.

### Onde alterar os pesos do score

`app/config/settings.py`, classe `ScoringConfig` (instância `scoring_config`):

```python
min_score: float = 80.0
weight_technical: float = 40.0
weight_type: float = 15.0
weight_text: float = 20.0
weight_semantic: float = 15.0
weight_units: float = 5.0
weight_other: float = 5.0
classification_bands: [...]  # faixas de classificação (95/90/85/80)
```

### Onde alterar regras de comparação/penalização

- `app/analysis/technical_comparison.py`: quais campos são "críticos"
  (`CRITICAL_NUMERIC_FIELDS`, `NUMERIC_OR_TEXT_CRITICAL_FIELDS`) e a
  tolerância de arredondamento (`RELATIVE_TOLERANCE`).
- `app/analysis/scoring.py`: `CRITICAL_MISMATCH_TECHNICAL_CAP` (teto do
  score técnico quando há divergência crítica) e `NEUTRAL_SCORE` (score
  usado quando não há dado suficiente para avaliar uma dimensão).

### Onde adicionar novos tipos/materiais/características

`app/analysis/extractor.py`, no topo do arquivo:

```python
TYPE_KEYWORDS = ["CABO", "ROLAMENTO", ...]        # tipos de material
MATERIAL_KEYWORDS = ["COBRE", "ALUMINIO", ...]    # materiais de fabricação
ISOLATION_KEYWORDS = ["PVC", "XLPE", ...]
COLOR_KEYWORDS = ["PRETA", "AZUL", ...]
```

Basta adicionar o novo termo à lista correspondente — nenhuma outra
alteração é necessária. Para uma nova **dimensão numérica** (ex.:
"peso"), adicione a extração em `extract_features()` (padrão
`_extract_dimension(text, "PESO")`) e inclua o campo em
`TechnicalFeatures`, `CRITICAL_NUMERIC_FIELDS`
(`technical_comparison.py`) e `FIELD_LABELS_PT` (`scoring.py`, para a
explicação em português).

Para novos **sinônimos técnicos** na camada semântica (ex.: "FLEX" ~
"FLEXÍVEL"), edite `SYNONYM_GROUPS` em `app/analysis/similarity.py`.

Para novas **abreviações** normalizadas (ex.: "DIAM" → "DIAMETRO"), edite
`ABBREVIATIONS` em `app/analysis/normalizer.py`.

### Limitações conhecidas

- A extração de características é baseada em regras/regex, não em um
  modelo de linguagem — cobre bem os padrões comuns do enunciado do
  projeto, mas não interpreta 100% dos textos livres (por design: o
  sistema não deve inventar informação quando não a reconhece).
- O executável foi empacotado e testado nesta sessão de desenvolvimento em
  ambiente Linux (proxy de validação: build onefile, execução com PATH
  restrito, fluxo completo ponta a ponta funcionando). O teste final em uma
  máquina **Windows 10/11 real, sem Python instalado**, é uma pendência
  conhecida — ver `PROJECT_STATUS.md`.

---

Veja `PROJECT_STATUS.md` para o histórico completo de Sprints, decisões
arquiteturais e pendências.
