# PROJECT_STATUS

## Sprint atual
Sprint 2 — Leitura e Validação do Excel

## Sprint concluída
Sprint 2 (Sprint 1 permanece concluída e intacta)

## Funcionalidades implementadas
### Sprint 1 (mantida)
- Servidor FastAPI local, frontend básico, logging centralizado,
  `GET /api/health`, `GET /api/status`.

### Sprint 2 (nova)
- `app/models/material.py`: dataclass `MaterialRecord` com
  `material_id`, `texto_dados_basicos` (campo principal de análise),
  `descricao_curta`, `unidade_basica`, `unidade_pedido`, `tipo_material`,
  `texto_pedido`, `row_number`. **Não possui campo para "Nº Antigo"** —
  deliberadamente fora do modelo.
- `app/excel/reader.py`:
  - `normalize_header()`: normaliza cabeçalhos (maiúsculas, sem acentos,
    espaços colapsados, remove reticências/pontos finais).
  - `_detect_header_row()`: heurística que varre as primeiras 15 linhas
    procurando a linha de cabeçalho real (útil quando há linhas de título
    antes do cabeçalho).
  - `read_excel()`: lê os bytes do `.xlsx` com `pandas`/`openpyxl`,
    `dtype=str` (preserva os dados originais, sem conversão numérica),
    remove colunas "Unnamed" e linhas totalmente vazias.
  - `ExcelReadError`: exceção de domínio para arquivos corrompidos ou
    ilegíveis.
- `app/excel/validator.py`:
  - `COLUMN_ALIASES`: localiza colunas por **nome de cabeçalho**
    (normalizado), não por posição A/B/C, incluindo variações e prefixos
    (ex.: "Texto Pedido Compr..." truncado).
  - `IGNORED_COLUMN_ALIASES`: reconhece a coluna "Nº Antigo" apenas para
    avisar que ela existe e **não** é usada — nunca é mapeada para
    `MaterialRecord`.
  - `validate()`: retorna `ValidationResult` com total de registros,
    colunas encontradas/faltando, contagem de células vazias por coluna,
    avisos e `is_valid`.
  - `build_material_records()`: converte o DataFrame validado em
    `list[MaterialRecord]`, preservando os dados originais.
- `app/api/routes.py`: novo endpoint `POST /api/excel/validate`
  (multipart upload, 100% em memória — nada é salvo em disco, planilha
  original nunca é alterada). Valida extensão `.xlsx`, arquivo vazio e
  arquivo corrompido com `HTTPException(400)`.
- `app/api/schemas.py`: `ColumnInfo`, `ExcelValidationResponse`.
- Frontend (`index.html`, `style.css`, `app.js`): tela de seleção de
  arquivo Excel, botão "Validar arquivo", exibição de nome do arquivo,
  número de registros, colunas encontradas, colunas obrigatórias
  ausentes e avisos (ex.: células vazias, coluna "Nº Antigo" ignorada).
- `tests/excel_fixtures.py`: geração de planilhas de teste em memória
  (válida, coluna faltando, células vazias, caracteres especiais, muitos
  registros, cabeçalho deslocado).
- `sample_data/`: exemplos `.xlsx` gerados para teste manual/UI
  (`exemplo_valido.xlsx`, `exemplo_coluna_faltando.xlsx`,
  `exemplo_celulas_vazias.xlsx`, `exemplo_caracteres_especiais.xlsx`,
  `exemplo_cabecalho_deslocado.xlsx`).

## Arquivos principais
```
app/models/material.py
app/excel/reader.py
app/excel/validator.py
app/api/routes.py (endpoint /api/excel/validate)
app/api/schemas.py (ExcelValidationResponse, ColumnInfo)
frontend/index.html / css/style.css / js/app.js (upload + validação)
tests/excel_fixtures.py
tests/test_sprint2_excel.py
sample_data/*.xlsx
```

## Testes executados
`pytest tests/ -v` — **28 testes** (6 da Sprint 1 + 22 da Sprint 2):
- normalização de cabeçalho (acentos, maiúsculas, espaços, reticências,
  `None`);
- leitura de planilha válida, com cabeçalho deslocado, arquivo inválido
  (exceção), caracteres especiais preservados;
- validação: planilha válida, coluna obrigatória faltando, células vazias
  detectadas, aviso sobre "Nº Antigo", planilha vazia é inválida;
- construção de `MaterialRecord`: dados originais preservados, sem campo
  de "Nº Antigo", tratamento de `material_id` ausente;
- volume: 500 registros lidos e validados corretamente;
- API `/api/excel/validate`: sucesso, coluna faltando, extensão inválida,
  arquivo vazio, arquivo corrompido.

Validação manual adicional: servidor real (`python -m app.main`) +
`curl -F` com os arquivos de `sample_data/` — confirmado que colunas são
localizadas por nome (não por posição), cabeçalho deslocado é detectado,
e o aviso sobre "Nº Antigo" aparece corretamente.

## Testes aprovados
28/28 testes automatizados aprovados. Validação manual end-to-end (upload
real via HTTP multipart) aprovada para os 3 cenários principais (válido,
coluna faltando, cabeçalho deslocado).

## Problemas conhecidos
- A heurística de detecção de linha de cabeçalho (`_detect_header_row`)
  usa um conjunto fixo de tokens de reconhecimento; planilhas com
  cabeçalhos muito diferentes do padrão esperado podem cair no fallback
  (linha 0). Isso é aceitável para a Sprint 2 e pode ser refinado se
  necessário nas próximas Sprints.
- Ainda não há normalização de texto (Sprint 3) nem qualquer lógica de
  comparação/similaridade — os dados são apenas lidos e preservados como
  estão.

## Decisões arquiteturais
- Leitura 100% em memória (`io.BytesIO`) — nenhum arquivo do usuário é
  gravado em disco durante a validação, reforçando a garantia de que os
  dados não saem do processo local e o Excel original nunca é alterado.
- `dtype=str` no `pandas.read_excel` para preservar exatamente os valores
  originais (evita conversão de "35,00" em float, perda de zeros à
  esquerda em códigos, etc.).
- Localização de colunas por nome normalizado (com suporte a prefixo para
  cabeçalhos truncados), nunca por posição fixa A/B/C — conforme
  requisito do projeto.
- "Nº Antigo" tratado como caso especial: reconhecido apenas para gerar
  aviso informativo, nunca mapeado para o modelo `MaterialRecord`.

## Próxima Sprint
Sprint 3 — Normalização dos Textos: criar `app/analysis/normalizer.py`
para produzir representações comparáveis dos textos (maiúsculas/minúsculas,
acentos, espaços, pontuação, hífens, barras, abreviações, unidades,
números), preservando informação técnica (ex.: "35MM2" não pode virar
"MM2"). Pelo menos 30 casos de teste de normalização.

## Pendências
- Nenhuma pendência bloqueante da Sprint 2 em aberto.
