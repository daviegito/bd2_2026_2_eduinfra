# Catálogo e linhagem

Esta página segue o dado da fonte pública do INEP até quem o consome. Responde à
issue #88. Quem olha uma coluna do painel consegue chegar ao arquivo e à coluna de
origem. O catálogo do dbt descreve o trecho da entrada da transformação até a Gold e,
pelo exposure `painel_analitico`, o painel que lê a Gold. Esta página completa o que
fica fora do dbt: a fonte pública, o bruto, a Silver, a origem transacional e a
Delta.

## Fontes públicas

| Fonte | Publicador | URL | Arquivo lido | Periodicidade | Licença |
| --- | --- | --- | --- | --- | --- |
| Microdados do Censo Escolar 2024 | INEP | `https://download.inep.gov.br/dados_abertos/microdados_censo_escolar_2024.zip` | `microdados_ed_basica_2024.csv`, uma linha por escola | Anual | CC-BY |
| Microdados do ENEM 2024 | INEP | `https://download.inep.gov.br/microdados/microdados_enem_2024.zip` | `RESULTADOS_2024.csv`, uma linha por inscrito | Anual | CC-BY |

A licença é a que a ficha de cada conjunto no Portal Brasileiro de Dados Abertos
informa: Creative Commons Atribuição (CC-BY), que permite reutilizar e
redistribuir com crédito à fonte
([Censo Escolar](https://dados.gov.br/dados/conjuntos-dados/inep-microdados-do-censo-escolar-da-educacao-basica)
e [ENEM](https://dados.gov.br/dados/conjuntos-dados/inep-microdados-do-enem)). O
rodapé das páginas do INEP no gov.br cita a CC BY-ND 3.0, mas ela cobre o conteúdo
do site, não os microdados.

As URLs são as de `.env.example` (`URL_CENSO` e `URL_ENEM`), e os nomes dos arquivos
vêm de `src/eduinfra/ingestao/microdados.py`. O download do INEP exige completar a
cadeia TLS ([ADR 0002](adr/0002-cadeia-tls-incompleta-do-inep.md)). O pacote do ENEM
também traz `PARTICIPANTES_2024.csv`, que o pipeline não lê
([ENEM e junção com o Censo](enem.md)).

## Caminho do dado

```mermaid
flowchart LR
    censo[ZIP do Censo<br/>microdados_ed_basica_2024.csv]
    enem[ZIP do ENEM<br/>RESULTADOS_2024.csv]
    bruto[(dados/bruto)]
    silver[(Silver<br/>Parquet zstd)]
    origem[(Origem PostgreSQL<br/>escola, vistoria, vistoria_item)]
    delta[(Delta<br/>eventos_vistoria)]
    entrada[(entrada_transformacao)]
    gold[(Gold<br/>estrela + marts/gestao)]
    painel[Painel analítico]
    censo --> bruto
    enem --> bruto
    bruto --> silver
    silver -->|carga| origem
    origem -->|linha de base e CDC| delta
    silver --> entrada
    delta --> entrada
    entrada -->|dbt| gold
    gold --> painel
```

| Camada | Onde | Quem escreve | Quem lê |
| --- | --- | --- | --- |
| Bruto | `dados/bruto/` e `dados/bruto/enem/` | `ingestao/microdados.py`, com retomada por `Range`; o manifesto por hash evita reprocessar o mesmo arquivo | Silver |
| Silver do Censo | `dados/silver/ano_censo=AAAA/` (`escola`, `municipio`, `vistoria_item`) | `lake/silver_censo.py` | carga da origem e entrada da transformação |
| Silver do ENEM | `dados/silver/enem/ano=AAAA/desempenho_escola.parquet` | `lake/silver_enem.py`, já agregado por escola | entrada da transformação |
| Origem | PostgreSQL, `public.escola`, `public.vistoria`, `public.vistoria_item` | `origem/carga.py`, a partir da Silver | linha de base e CDC |
| Delta | `dados/warehouse/eventos_vistoria` | `cdc/fluxo_cdc.py` (linha de base e CDC pelo slot lógico) e `cdc/janelas.py` | entrada da transformação |
| Entrada da transformação | schema `entrada_transformacao` | `gold/fontes_dbt.py`, que copia a Silver e a Delta | dbt |
| Gold | schema `gold`, modelos em `transformacao/models/` | dbt (`transformacao/scripts/executar.py`) | painel e consultas |
| Consumo | `docs/painel.html`, publicado no site | `consumo/painel.py` (`eduinfra gerar-painel`) | gestor educacional |

O trecho da entrada até a Gold está no [catálogo do dbt](dbt/index.html), publicado no
site. `dbt docs generate --static` roda ao fim de cada
`transformacao/scripts/executar.py` e grava o catálogo em `DBT_TARGET_PATH`
(`/dados/dbt` no Compose). O `static_index.html` já traz o manifesto e o catálogo
dentro do arquivo, então abre sem servidor. O workflow de documentação o copia para
`docs/dbt/index.html` depois de construir a Gold com as fontes reais. O consumo está
declarado como exposure do dbt (`painel_analitico`, em
`transformacao/models/marts/gestao/gestao.yml`), então o grafo do dbt termina no
painel.

Para ver o catálogo localmente, depois de `docker compose run --rm transformacao`:

```bash
docker compose run --rm --no-deps --entrypoint sh -v "$PWD/docs:/app/docs" transformacao \
  -c 'mkdir -p /app/docs/dbt && cp /dados/dbt/static_index.html /app/docs/dbt/index.html'
```

O `docs/dbt/index.html` é gerado e está no `.gitignore`. Como no caso do
`painel.html`, o `mkdocs build --strict` exige que ele exista.

## Linhagem de três colunas do painel

As três colunas abaixo são da tabela `gold.escola_desempenho_infra`, que alimenta a
lista de escolas, o perfil das faixas e o CSV do painel.

### `rede`

| Etapa | Onde | Coluna | Transformação |
| --- | --- | --- | --- |
| Fonte | `microdados_ed_basica_2024.csv` | `TP_DEPENDENCIA` | 1 federal, 2 estadual, 3 municipal, 4 privada |
| Silver | `escola.parquet` (`lake/silver_censo.py`) | `tp_dependencia` | `cast(TP_DEPENDENCIA as smallint)`; descarta escola sem dependência ou localização |
| Entrada | `entrada_transformacao.censo_escola` | `tp_dependencia` | cópia (`gold/fontes_dbt.py`) |
| Staging | `stg_censo_escola` | `tp_dependencia` | `select *` |
| Gold | `dim_escola` | `rede` | `case tp_dependencia` para o texto da rede |
| Intermediário | `int_desempenho_escola` | `rede` | junção com `dim_escola`; a faixa de desempenho é calculada dentro dela |
| Consumo | `escola_desempenho_infra` | `rede` | sem mudança |

### `media_geral`

| Etapa | Onde | Coluna | Transformação |
| --- | --- | --- | --- |
| Fonte | `RESULTADOS_2024.csv` | `NU_NOTA_CN`, `NU_NOTA_CH`, `NU_NOTA_LC`, `NU_NOTA_MT`, `NU_NOTA_REDACAO`, com `TP_PRESENCA_*`, `TP_STATUS_REDACAO` e `CO_ESCOLA` | uma linha por inscrito |
| Silver | `desempenho_escola.parquet` (`lake/silver_enem.py`) | `media_geral` | por escola, a média de `(cn + ch + lc + mt + redação) / 5` entre os participantes com as cinco notas válidas; nota objetiva só vale com presença |
| Entrada | `entrada_transformacao.enem_escola_ano` | `media_geral` | cópia; `co_escola` vira `co_entidade` |
| Staging | `stg_enem_escola_ano` | `media_geral` | `select *` |
| Gold | `fato_desempenho_escola_ano` | `media_geral` | só escolas que existem em `dim_escola`, ou seja, as que juntam com o Censo |
| Intermediário | `int_desempenho_escola` | `media_geral` e `faixa_na_rede` | quintil de `media_geral` dentro da rede |
| Consumo | `escola_desempenho_infra` | `media_geral` | sem mudança |

Escolas com menos de 10 participantes têm o `CO_ESCOLA` mascarado pelo INEP e não
juntam com o Censo, então não chegam à Gold ([LGPD](lgpd.md)).

### `lab_ciencias`

| Etapa | Onde | Coluna | Transformação |
| --- | --- | --- | --- |
| Fonte | `microdados_ed_basica_2024.csv` | `IN_LABORATORIO_CIENCIAS` | 1, 0 ou vazio |
| Catálogo | migração `alembic/versions/0002_catalogo_infraestrutura.py` | `item_infraestrutura.codigo = 'lab_ciencias'` | liga a coluna do Censo ao código do item |
| Silver | `vistoria_item.parquet` (`lake/silver_censo.py`) | `item_codigo`, `situacao` | `unpivot` das colunas do catálogo; 1 vira `existente`, 0 vira `inexistente`, vazio vira `nao_informado` |
| Origem | `public.vistoria_item` (`origem/carga.py`) | `item_codigo`, `situacao` | um registro do Censo por escola e data de referência, insert-only ([ADR 0001](adr/0001-modelagem-insert-only-do-sistema-de-origem.md)) |
| Delta | `warehouse/eventos_vistoria` | `item_codigo`, `situacao` | linha de base e CDC, uma linha por registro e item ([ADR 0008](adr/0008-fonte-canonica-de-eventos.md)) |
| Entrada | `entrada_transformacao.eventos_vistoria` | idem | cópia (`gold/fontes_dbt.py`) |
| Staging e intermediário | `stg_eventos_vistoria`, `int_mudanca_item` | `situacao`, `desde`, `ate` | trechos de mesma situação por escola e item; `nao_informado` não abre trecho |
| Gold | `dim_escola_infraestrutura` | `itens` (JSON item → situação) | perfil vigente entre `valid_from` e `valid_to` (dimensão de variação lenta) |
| Gold | `fato_desempenho_escola_ano` | `escola_infra_sk` | perfil vigente na data de referência da infraestrutura |
| Consumo | `escola_desempenho_infra` | `lab_ciencias` | `itens ->> 'lab_ciencias'`; ausente vira `nao_informado` |

## Consumidores

| Consumidor | O que lê | Declaração |
| --- | --- | --- |
| Painel analítico (`consumo/painel.py`) | `escola_desempenho_infra`, `cobertura_enem`, `dim_item`, `infra_por_uf`, `desempenho_por_recorte`, `comparacao_com_sem_item` e `perfil_alto_baixo_desempenho` | exposure `painel_analitico` |
| Camada semântica (`src/eduinfra/semantica`, `eduinfra consultar-metrica`) | `dim_escola`, `dim_escola_infraestrutura`, `dim_municipio`, `dim_item`, `fato_desempenho_escola_ano` e a entrada `enem_escola_ano`, pelas views e funções do schema `metricas`, e `perfil_alto_baixo_desempenho`, que a fórmula da métrica do perfil lê direto. Sem o ENEM, publica só `pct_escolas_por_situacao_do_item` e lê `dim_escola`, `dim_escola_infraestrutura`, `dim_municipio` e `dim_item` | exposure `camada_semantica`, com uma variante para cada modo |
| [ETL reverso](etl-reverso.md) (`etl_reverso/fila_vistoria.py`) | A métrica `prioridade_vistoria` pela camada semântica, que lê `fato_desempenho_escola_ano`, `dim_escola`, `dim_municipio`, `dim_escola_infraestrutura` e `fato_vistoria_item`. Grava a fila em `fila_priorizacao_vistoria`, na origem | exposure `camada_semantica` |

O teste `tests/gold/test_catalogo_gold.py` falha em sete casos:

- um modelo da Gold sem descrição;
- uma das colunas rastreadas acima sem descrição;
- um exposure sem dono ou apontando para modelo ou fonte que não existe;
- o painel passando a ler uma tabela da Gold que não está no exposure;
- a camada semântica passando a ler uma tabela que não está no exposure, com ou
  sem ENEM. A comparação usa o SQL de `metricas/sql/` de cada modo e as fórmulas
  das métricas publicadas nesse modo, e o campo `fonte` das métricas ativas precisa
  estar no exposure. Com o dbt instalado, o
  teste também gera o catálogo nos dois modos e confere o exposure no
  `manifest.json`.
- um modelo lido pelo painel ou pela camada semântica sem dono (`config.meta.dono`)
  ou com coluna descrita sem tipo (`data_type`, tirado do catálogo da Gold nacional);
- o painel passando a selecionar uma coluna sem descrição.

## Histórico de Versões

| Versão | Descrição | Autor | Revisão | Data |
| --- | --- | --- | --- | --- |
| 1.0 | Fontes públicas, caminho por camada, linhagem de três colunas do painel e consumidores | [Gabriel Lopes de Amorim](https://github.com/BrzGab) |  | 28 de novembro de 2026 |
| 1.1 | Registra a camada semântica entregue pela PR #110 e a pendência de exposure dbt | Davi do Egito |  | 28 de novembro de 2026 |
| 1.2 | Declara o exposure `camada_semantica`, com e sem ENEM, e os testes que o comparam com o SQL das métricas | [Gabriel Lopes de Amorim](https://github.com/BrzGab) |  | 29 de novembro de 2026 |
| 1.3 | Registra a licença CC-BY das duas fontes, conforme o dados.gov.br, e os donos, tipos e descrições das colunas consumidas | [Gabriel Lopes de Amorim](https://github.com/BrzGab) |  | 30 de novembro de 2026 |
