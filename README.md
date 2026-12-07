# EduInfra AI

Infraestrutura escolar e desempenho no ENEM. Projeto Integrado da Squad
EduInfra na disciplina Sistemas de Banco de Dados 2 (UnB/FCTE, 2026/2).

**O que o sistema faz:** mantém uma origem transacional de vistorias e um
pipeline analítico com ingestão do Censo e do ENEM, captura contínua de novas
vistorias, transformação da Gold pelo dbt e uma camada de consumo. Nela ficam o
catálogo de métricas versionado, a camada semântica no PostgreSQL, o painel, o
assistente em linguagem natural e o ETL reverso, que devolve ao sistema de
vistorias a fila de escolas a visitar primeiro. O Dagster coordena o pipeline em
lote, os testes de dados, a publicação das métricas, o ETL reverso e a
verificação de frescor.

**Problema que resolve:** reunir os dados públicos de infraestrutura e
desempenho por escola, com histórico, rastreabilidade e verificação de
qualidade, para apoiar a análise de gestores e pesquisadores e a escolha das
próximas vistorias. O assistente responde perguntas em linguagem natural pelo
catálogo de métricas; a busca por similaridade (RAG) continua prevista.

**Pergunta de gestão:** como a infraestrutura de uma escola se relaciona com
o desempenho dos seus alunos no ENEM? As comparações do painel são
associações observadas, ajustadas por rede, UF e localização, sem interpretação
causal nem controle de INSE.

## Arquitetura

A Bronze preserva os dados recebidos, a Silver contém dados validados e
padronizados e a Gold prepara os dados para consultas de negócio. O diagrama
é o mesmo da [página de arquitetura](docs/arquitetura.md), publicada no
[GitHub Pages](https://daviegito.github.io/bd2_2026_2_eduinfra/arquitetura/).
As setas pontilhadas representam integrações previstas.

```mermaid
flowchart LR
    INEP["INEP<br/>ENEM, Censo, INSE<br/>e dicionários"]
    IBGE["API do IBGE"]
    BRONZE["Bronze<br/>Arquivos e respostas<br/>originais"]
    LOTE["Ingestão em lote<br/>Validação e padronização"]
    SILVER["Silver e destinos analíticos<br/>Dados tratados<br/>Parquet / Delta"]
    OLTP[("Origem OLTP<br/>PostgreSQL<br/>insert-only")]
    CDC["CDC<br/>Captura pelo WAL"]
    DUCK["DuckDB<br/>Consulta e processamento"]
    DBT["dbt<br/>Transformação em camadas"]
    GOLD[("Gold<br/>PostgreSQL<br/>Dados para análise")]
    EMB["Geração de<br/>embeddings"]
    VET[("Banco vetorial<br/>pgvector")]
    AGENTE["Assistente RAG<br/>ferramentas MCP"]
    CACHE[("Cache<br/>Redis")]
    USER["Gestor / pesquisador"]
    INEP -->|extração anual| BRONZE
    IBGE -.->|enriquecimento previsto| BRONZE
    BRONZE --> LOTE
    LOTE --> SILVER
    LOTE -->|carga da origem| OLTP
    OLTP --> CDC
    CDC --> SILVER
    SILVER --> DUCK
    SILVER --> DBT
    DBT -->|transformação| GOLD
    SILVER -.->|conteúdo selecionado| EMB
    EMB -.-> VET
    GOLD -.-> AGENTE
    VET -.-> AGENTE
    CACHE <-.-> AGENTE
    AGENTE -.-> USER
```

Censo e ENEM 2024 alimentam a análise por escola. A linha de base,
o CDC e as janelas mensais completam a fonte Delta canônica
`warehouse/eventos_vistoria`, pela chave `(vistoria_id, item_codigo)`. O dbt
consome um retrato dessa fonte e das Silver para construir a Gold no
PostgreSQL.

Na E4, a Gold ganhou consumidores. As definições de `metricas/` são publicadas
como funções no schema `metricas`, que a consulta do analista, o comando
`perguntar` e o ETL reverso leem. O painel lê as tabelas de consumo da Gold, e um
teste confere que ele dá os mesmos números da camada semântica. O ETL reverso
grava a fila de vistorias na origem, onde cada técnico vê só a própria UF. O
caminho de cada coluna, da fonte pública ao consumidor, está em
[Catálogo e linhagem](docs/linhagem.md).

INSE, IBGE, embeddings, busca vetorial, Redis e assistente RAG continuam
previstos. O diagrama geral inclui essas partes futuras, enquanto o
[grafo do Dagster](docs/orquestracao.md) detalha as dependências executáveis
já implementadas.

| Componente | Responsabilidade | Tecnologia ou formato | Justificativa |
| --- | --- | --- | --- |
| Origem transacional | Armazenar escolas e vistorias de infraestrutura | PostgreSQL; vistorias insert-only | Garantir integridade e preservar o histórico das vistorias |
| Bronze | Preservar arquivos e respostas originais das fontes | Arquivos recebidos, como ZIP, CSV e JSON | Permitir rastreabilidade e reprocessamento |
| Ingestão em lote | Validar e padronizar os dados recebidos | Python | Controlar as cargas e evitar duplicações em reexecuções |
| CDC | Capturar novas vistorias pelo log do banco | WAL e slot lógico do PostgreSQL | Propagar mudanças e permitir retomada após interrupções |
| Silver | Armazenar dados tratados para análise | Parquet com compressão zstd e tabelas Delta | Permitir leitura colunar eficiente e, nas tabelas Delta, controle transacional |
| Consulta e processamento | Consultar e transformar os dados analíticos | DuckDB | Executar SQL diretamente sobre os arquivos, sem exigir um cluster |
| Transformação | Construir modelos em staging, intermediate e marts e executar testes de dados | dbt com PostgreSQL | Versionar SQL, dependências, documentação e contratos da Gold |
| Gold — camada de serviço | Disponibilizar fatos e dimensões para análise | PostgreSQL | Atender consultas estruturadas do painel |
| Orquestração | Coordenar dependências, agenda, retry, testes e frescor | Dagster | Registrar e acompanhar as execuções do pipeline |
| Catálogo e camada semântica | Definir cada métrica uma vez e servi-la a todos os consumidores | YAML versionado em `metricas/` e funções PostgreSQL no schema `metricas` | Uma só fórmula por métrica, com versão, supressão e papéis de leitura ([ADR 0006](docs/adr/0006-consumo-etl-reverso.md)) |
| Painel | Explorar infraestrutura e desempenho por escola | HTML estático e Plotly | Disponibilizar a análise localmente e no GitHub Pages |
| Assistente | Responder perguntas em português pelo catálogo | Regras, com Claude opcional na CLI; Gemini por um proxy no Cloudflare Workers no painel | O modelo só escolhe a métrica e os filtros; o número vem da Gold |
| ETL reverso | Levar a fila de vistorias de volta à origem | Passo do Dagster que grava tabelas na origem | A fila chega a quem decide a visita, com escrita idempotente e recorte por UF |
| Banco vetorial — previsto | Armazenar embeddings de conteúdos selecionados | pgvector | Permitir buscas por similaridade usando distância entre vetores |
| Cache — previsto | Reutilizar respostas e resultados válidos | Redis | Reduzir processamento repetido e tempo de resposta |

Bronze e Silver representam camadas de organização dos dados. Parquet é um formato de arquivo, e Delta acrescenta um log de transações aos arquivos Parquet. O DuckDB atua como mecanismo de consulta e processamento; ele não define, sozinho, um Data Lake.

Perguntas numéricas, como “qual é a diferença de nota no DF entre escolas com e sem quadra?”, já são respondidas pelo assistente da E4, que escolhe uma métrica do catálogo e lê o valor na camada semântica, sem gerar SQL. Na arquitetura prevista, o assistente acessará os dados também por ferramentas MCP, e perguntas sobre similaridade, como “quais escolas têm perfil parecido com a escola X?”, poderão utilizar o pgvector.

O Redis poderá reutilizar resultados conforme as regras de validade e atualização do cache.

## Estado atual: Entrega 4

A E4 fecha a plataforma com o consumo, a governança e o retorno à operação:

- **catálogo de métricas** em [`metricas/`](docs/metricas.md): seis métricas
  versionadas, com fórmula, filtros, supressão e dono. Cinco descrevem grupos de
  escolas e uma, `prioridade_vistoria`, lista as escolas da fila de vistorias;
- **camada semântica** no schema `metricas` do PostgreSQL, publicada depois do
  dbt e lida por `consultar-metrica`, pela interface Python e por SQL. A escolha
  contra o MetricFlow, com a bancada, está no
  [ADR 0006](docs/adr/0006-consumo-etl-reverso.md);
- **consumo duplo:** um teste compara, no mesmo banco, os números do painel com
  os da camada semântica ([Métricas](docs/metricas.md));
- **comparação ajustada:** a diferença entre escolas com e sem um item compara só
  escolas da mesma rede, UF e localização, com margem de erro. A
  [avaliação do INSE](docs/evidencias/issue-122/inse-no-estrato.md) mostrou por
  que ele não entrou no ajuste;
- **painel** conferido contra a Gold nacional
  ([conferência](docs/evidencias/issue-100/conferencia-painel.md)), com o perfil
  das escolas de maior e de menor desempenho e a lista dessas escolas em CSV;
- **assistente** em linguagem natural: o comando `perguntar` na CLI e o bloco
  "Pergunte ao assistente" no topo do painel. Os dois só escolhem uma métrica e os
  filtros; o número sai da Gold ([Assistente](docs/assistente.md));
- **ETL reverso:** a fila de vistorias vai da Gold para a origem uma vez por dia,
  numa transação e sem regravar o que não mudou, e cada técnico vê só a própria
  UF ([ETL reverso](docs/etl-reverso.md));
- **controle de acesso:** nove papéis de privilégio mínimo, recorte por UF (RLS) e
  superusuário só no serviço `migracao`
  ([Controle de acesso](docs/controle-de-acesso.md));
- **LGPD:** inventário dado a dado, base legal, retenção e o comando
  `anonimizar-tecnico` ([LGPD](docs/lgpd.md));
- **catálogo e linhagem** da fonte pública ao consumidor, com o catálogo do dbt
  publicado no site ([Catálogo e linhagem](docs/linhagem.md));
- **código em pacotes** pelo caminho do dado
  ([Estrutura do código](docs/estrutura-do-codigo.md)) e CI com cache das fontes,
  que baixou o job do site de 974 s para 329 s numa execução por cenário
  ([medição](docs/evidencias/ci-cache-fontes/README.md));
- **portfólio de ADRs aceito** e [revisão dos gatilhos](docs/adr/revisao-de-gatilhos.md):
  28 gatilhos em sete ADRs, três disparados;
- **diário de bordo** completo até a Semana 16, com a
  [retrospectiva do ciclo de vida](docs/diario/diario-de-bordo.md).

O que ficou pendente e os limites desta entrega estão nas
[Release Notes 4](docs/release-notes-4.md#status-atual).

Da E3, permanecem a transformação, os testes e a orquestração da camada analítica:

- **ENEM 2024 na Silver**, agregado por escola, com manifesto por fonte e ano
  e [cobertura da junção com o Censo](docs/enem.md) medida;
- **Gold declarativa em dbt**, com dimensões, perfis históricos de infraestrutura
  e fatos de vistoria, infraestrutura anual e desempenho por escola/ano;
- **13 modelos e 26 testes dbt** na validação nacional registrada, com
  [comparação com SQL direto](docs/evidencias/issue-48/comparacao.md);
- **testes de dados da Gold**, cobrindo esquema, volume, unicidade, referências,
  distribuição e domínio, descritos em [Testes](docs/testes.md);
- **frescor da Gold com SLA de 25 horas**, medido contra os itens pendentes
  da origem, e [SLA do CDC de 60 segundos](docs/frescor-e-sla.md);
- **Dagster**, com grafo de dependências, agenda configurável, retry e
  [demonstrações registradas de retry e backfill](docs/orquestracao.md);
- **painel analítico** publicado no [GitHub Pages](https://daviegito.github.io/bd2_2026_2_eduinfra/painel.html),
  com perfil temporal da infraestrutura, cobertura e limites da comparação;
- **recuperação seletiva da fila do CDC**, com recibos e aceite explícito de
  desvios, conforme o [procedimento operacional](docs/metricas-cdc.md);
- **consulta otimizada**, com [planos e medições](docs/consulta-otimizada.md).

Limites conhecidos da orquestração: a escolha do Dagster não tem comparação
formal registrada em ADR, e ainda não há registro de uma execução completa
disparada pela agenda a partir de clone limpo. Os logs existentes comprovam o
retry e o backfill, exercitados em ambiente isolado com amostra sintética. A
disponibilidade da interface do Dagster não substitui esse registro.

Da E2, permanecem implementados:

- **ingestão em lote idempotente**: cada execução fica registrada num manifesto
  com o SHA-256 do arquivo, e a Silver em Parquet é trocada inteira, só depois
  do commit no banco;
- **CDC pelo slot lógico** do PostgreSQL, com entrega no mínimo uma vez e
  efeito idempotente numa tabela Delta Lake;
- **dado atrasado** tratado em janelas mensais reprocessáveis, sem descarte;
- **camada analítica** em Delta Lake, particionada por ano do Censo e UF.

As decisões estão no [ADR 0004](docs/adr/0004-ingestao.md) e os detalhes na
seção "Ingestão e camada analítica (E2)", mais abaixo.

Da E1, que pedia uma fonte transacional modelada e populada com dado público:

- **origem de vistorias** em PostgreSQL 16, com esquema versionado em migrações
  Alembic;
- **modelo insert-only**: cada vistoria é um evento novo, com `ocorrido_em`
  (quando a realidade mudou na escola) separado de `registrado_em` (quando o dado
  entrou no banco). `UPDATE`, `DELETE` e `TRUNCATE` são bloqueados por gatilho
  ([ADR 0001](docs/adr/0001-modelagem-insert-only-do-sistema-de-origem.md));
- **carga reprodutível** do Censo Escolar 2024 com um comando: baixa o pacote do
  INEP, valida o cabeçalho e popula o banco como linha de base das vistorias;
- **carga idempotente**: rodar de novo não duplica nada.

### Modelo da origem

```mermaid
erDiagram
    municipio ||--o{ escola : "tem"
    escola ||--o{ vistoria : "recebe"
    tecnico ||--o{ vistoria : "registra"
    vistoria ||--|{ vistoria_item : "avalia"
    item_infraestrutura ||--o{ vistoria_item : "é avaliado em"
    municipio {
        integer co_municipio PK
        text no_municipio
        char sg_uf
    }
    escola {
        integer co_entidade PK
        text no_entidade
        integer co_municipio FK
        smallint tp_dependencia
        smallint tp_localizacao
    }
    tecnico {
        bigint id PK
        text matricula
        text nome
    }
    vistoria {
        bigint id PK
        integer co_entidade FK
        bigint tecnico_id FK
        text origem
        timestamptz ocorrido_em
        timestamptz registrado_em
    }
    vistoria_item {
        bigint vistoria_id PK
        text item_codigo PK
        situacao_item situacao
        integer quantidade
    }
    item_infraestrutura {
        text codigo PK
        text coluna_censo
        text categoria
    }
```

- `escola` e `municipio` são cadastro: vêm do Censo e só aceitam correção.
- `vistoria` e `vistoria_item` são eventos: só aceitam `INSERT`. Uma mudança na
  escola é uma vistoria nova, não a edição da anterior.
- `situacao` é um de `existente`, `inexistente`, `em_obra`, `inutilizavel` ou
  `nao_informado`. Um item não informado não apaga o que a vistoria anterior
  disse.
- `tecnico` é o único lugar com dado pessoal.
- A view `escola_estado_atual` pega, para cada escola e item, o evento mais
  recente.

## Como subir

Pré-requisitos:

- Docker com Docker Compose v2 (`docker compose`, sem hífen);
- acesso à internet para os pacotes oficiais e as imagens Docker. O Censo tem
  cerca de 34 MB compactados e o ENEM cerca de 526 MB;
- espaço em disco para os arquivos extraídos, o PostgreSQL, as tabelas Delta
  e o WAL. Os 445 MB registrados na E1 se referem apenas à origem daquela
  medição e não dimensionam o pipeline completo da E3.

O resto vem nas imagens: PostgreSQL 16 (`pgvector/pgvector:pg16`) e Python 3.12
com [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/daviegito/bd2_2026_2_eduinfra.git
cd bd2_2026_2_eduinfra
cp .env.example .env        # troque POSTGRES_PASSWORD e as senhas EDUINFRA_SENHA_*
docker compose --profile admin run --rm migracao
docker compose up --build
```

A migração administrativa roda com o superusuário apenas no serviço `migracao`
(`profiles: [admin]`). O serviço `carga` baixa e ingere o Censo 2024, publica a
linha de base nas tabelas Delta e, se o slot lógico ainda não existir, cria-o
pelo papel `eduinfra_cdc`; imprime a caracterização da base e termina com
código 0. O `cdc` sobe e fica consumindo o slot lógico a cada 2 segundos. O
`orquestrador` aguarda a
carga e o CDC saudável e disponibiliza o Dagster em <http://localhost:3000>. A
agenda padrão é `0 3 * * *`, diariamente às 3h no fuso `America/Sao_Paulo`,
configurável por `AGENDA_ORQUESTRADOR`.

Nenhum serviço de rotina recebe `DATABASE_URL_ADMIN`: apenas `migracao` usa o
superusuário. A matriz completa está em
[docs/controle-de-acesso.md](docs/controle-de-acesso.md).

Para construir e testar imediatamente a Gold completa da E3, execute também:

```bash
docker compose run --build --rm transformacao
```

Esse serviço ingere o ENEM, prepara as fontes, executa `dbt build`, mede o
frescor e gera a documentação dbt. Na primeira execução, há download e
processamento dos dados nacionais; o tempo de 3 a 4 minutos medido na E1
não representa esse fluxo completo. A agenda posterior depende de manter o
serviço do Dagster em execução.

Com a Gold construída, a camada de consumo da E4 sobe assim. Na agenda do
Dagster, a publicação das métricas e o ETL reverso já rodam depois do dbt; os
comandos abaixo fazem o mesmo à mão.

```bash
docker compose run --rm carga publicar-metricas      # publica o catálogo no schema metricas
docker compose run --rm carga consultar-metrica --metrica media_enem_escolas --filtros '{"ano":2024,"uf":"DF"}'
docker compose run --rm carga perguntar --pergunta "Qual a média de matemática das escolas estaduais de SP em 2024?"
docker compose run --rm carga publicar-fila-vistoria # ETL reverso: grava a fila na origem
set -a && source .env && set +a
docker compose run --rm \
  -e DATABASE_URL="postgresql://eduinfra_tecnico_df:${EDUINFRA_SENHA_TECNICO_DF}@banco:5432/${POSTGRES_DB}" \
  carga proximas-vistorias                           # a fila como o técnico do DF a vê
```

O painel e o site de documentação, com o catálogo do dbt:

```bash
docker compose --profile analitico run --no-deps --rm -v "$PWD/docs:/app/docs" painel
docker compose run --rm --no-deps --entrypoint sh -v "$PWD/docs:/app/docs" transformacao \
  -c 'mkdir -p /app/docs/dbt && cp /dados/dbt/static_index.html /app/docs/dbt/index.html'
uv run mkdocs build --strict                         # ou uv run mkdocs serve
```

O `mkdocs build --strict` exige o `docs/painel.html` e o `docs/dbt/index.html`
gerados acima; nenhum dos dois é versionado.

Se as portas estiverem ocupadas, ajuste `PORTA_POSTGRES` e `PORTA_DAGSTER`
no `.env`.

Para conferir a base populada:

```bash
docker compose exec banco psql -U eduinfra -d eduinfra \
  -c "select * from escola_estado_atual where co_entidade = 53002580;"
```

Para apagar tudo e começar do zero, inclusive o download em cache:

```bash
docker compose down -v
```

### Comandos da CLI

A imagem expõe a CLI `eduinfra`. Com o banco no ar:

| Comando | O que faz |
| --- | --- |
| `docker compose --profile admin run --rm migracao` | aplica as migrações até a última revisão, com o superusuário isolado |
| `docker compose --profile admin run --rm migracao reverter --revisao 0003` | volta o esquema até a revisão indicada |
| `docker compose run --no-deps --rm cdc preparar-slot-cdc` | cria o slot lógico com `eduinfra_cdc` (`REPLICATION`); opcional, pois `publicar-analitico` cria o slot se ele não existir |
| `docker compose run --rm carga demonstrar-acesso` | demonstra leitura, escrita negada, linha por UF e coluna negada (4/4 casos) |
| `docker compose run --rm carga ingerir` | baixa o Censo, se preciso, e ingere; é idempotente e registra a execução no manifesto |
| `docker compose run --rm carga ingerir --forcar` | reexecuta mesmo que o arquivo já conste no manifesto (não duplica linhas) |
| `docker compose run --rm carga carregar` | sinônimo de `ingerir`, mantido por compatibilidade com a E1 |
| `docker compose run --rm carga ingerir-enem` | baixa o ENEM 2024, se preciso, e publica a Silver agregada por escola; idempotente pelo mesmo manifesto ([ENEM](docs/enem.md)) |
| `docker compose run --rm carga medir-cobertura-enem` | mede a junção das escolas do ENEM com as do Censo; `--saida` grava o resultado em Markdown |
| `docker compose run --rm carga caracterizar` | imprime contagens e tamanhos em disco, em Markdown |
| `docker compose run --rm carga comparar-modelagem` | mede CRUD contra insert-only com a carga real, comparação do [ADR 0001](docs/adr/0001-modelagem-insert-only-do-sistema-de-origem.md) |
| `docker compose run --rm carga comparar-compressao` | mede CSV e Parquet (sem compressão, snappy, zstd) sobre a camada Silver ([resultado](docs/serializacao-compressao.md)) |
| `docker compose run --rm carga processar-janelas` | reconcilia com a origem as janelas mensais tocadas pelas vistorias registradas desde a última execução, completando a fonte canônica de eventos ([dado atrasado](docs/dado-atrasado.md)) |
| `docker compose run --rm carga reprocessar-janela --mes AAAA-MM` | regrava a janela de um mês a partir da origem; idempotente |
| `docker compose run --rm carga demonstrar-atraso` | insere vistorias atrasadas e mostra em que janela cada uma cai |
| `docker compose run --rm carga publicar-analitico` | carrega a origem na tabela Delta; idempotente e cria o slot lógico se ele não existir |
| `docker compose run --rm carga cdc` | uma passada do consumidor do slot lógico (`--continuo` fica acompanhando) |
| `docker compose run --rm carga demonstrar-cdc` | demonstra o CDC, a retomada e a reentrega |
| `docker compose run --rm carga comparar-ingestao` | mede slot lógico contra recarga incremental |
| `docker compose run --rm carga medir-cdc` | mede a latência do commit até o Delta com o consumidor contínuo no ar e termina com a auditoria do CDC; insere vistorias de teste ([métricas do CDC](docs/metricas-cdc.md)) |
| `docker compose run --rm carga medir-recarga` | mede a recarga periódica com o consumidor parado; insere vistorias de teste |
| `docker compose run --rm carga publicar-analitica` | grava a tabela Delta da camada analítica e confere a contagem com o OLTP |
| `docker compose run --rm carga comparar-particionamento` | mede particionamento, compactação e evolução de esquema da tabela Delta ([resultado](docs/camada-analitica.md)) |
| `docker compose run --build --rm transformacao` | prepara Censo, ENEM e eventos canônicos, constrói e testa a Gold com dbt e gera sua documentação; fluxo completo da E3 |
| `docker compose run --rm carga construir-gold` | construtor SQL de infraestrutura, mantido para comparação com dbt; não entrega o fato ENEM exigido pelo painel |
| `docker compose --profile analitico run --no-deps --rm -v "$PWD/docs:/app/docs" painel` | exporta `docs/painel.html` a partir da Gold completa, como `eduinfra_painel` |
| `docker compose run --rm carga auditar-cdc` | confere consistência, fila, contrato e saúde do slot |
| `docker compose run --rm carga reprocessar-fila-cdc --responsavel operador-01 --motivo esquema_corrigido` | recupera os INSERTs rejeitados pela chave, mantendo itens inválidos pendentes e registrando recibos ([procedimento](docs/metricas-cdc.md)) |
| `docker compose run --rm carga tratar-desvio-cdc --lsn <decimal> --chave <chave> --responsavel operador-01 --motivo desvio_revisado` | registra o aceite explícito de uma alteração fora do insert-only (`UPDATE`, `DELETE`, `TRUNCATE`) que está na fila, pela ocorrência exata |
| `docker compose run --rm carga comparar-consulta` | captura e compara os planos de execução da consulta otimizada em `docs/explain/`; exige a Gold construída ([consulta otimizada](docs/consulta-otimizada.md)) |
| `docker compose run --rm carga comparar-granularidades` | mede os dois fatos (fino e largo) com a mesma pergunta; `--saida` grava o resultado em Markdown |
| `docker compose run --rm carga medir-frescor` | mede o frescor da Gold e registra em `monitoramento.frescor_gold`; sai com código 1 fora do SLA de 25 h (`--sla-horas` muda o limite); ver [frescor e SLA](docs/frescor-e-sla.md) |
| `docker compose run --rm carga demonstrar-frescor` | insere uma vistoria fora da Gold e mostra a violação do SLA |
| `docker compose run --rm carga gerar_amostra --escolas 200` | popula a origem com uma amostra sintética de escolas e vistorias, para testes em banco descartável |
| `docker compose run --no-deps --rm carga auditar-gold` | confere a Gold construída com a origem e com o domínio dos dados; sai com código 1 se alguma verificação reprovar ([Testes](docs/testes.md)) |
| `docker compose run --rm carga publicar-metricas` | publica as métricas ativas de `metricas/` como funções no schema `metricas`, como `eduinfra_dbt` ([Métricas](docs/metricas.md)) |
| `docker compose run --rm carga consultar-metrica --metrica <nome> --filtros '<json>'` | lê uma métrica pela camada semântica, como `eduinfra_analise`, e imprime JSON com versão, filtros e dados |
| `docker compose run --rm carga perguntar --pergunta "..."` | responde uma pergunta em linguagem natural por uma métrica do catálogo, ou recusa o que estiver fora dele; `--json` imprime o resultado estruturado ([assistente](docs/assistente.md)) |
| `docker compose run --rm carga publicar-fila-vistoria` | ETL reverso: grava na origem a fila de `prioridade_vistoria`; não grava se nada mudou; `--permitir-rascunho` publica uma regra em rascunho ([ETL reverso](docs/etl-reverso.md)) |
| `docker compose run --rm carga proximas-vistorias` | lista a fila vigente da UF do papel conectado, por exemplo `eduinfra_tecnico_df`; `--limite` corta a lista |
| `docker compose --profile admin run --rm migracao anonimizar-tecnico --matricula T-0042` | anonimiza o nome e a matrícula de um técnico na origem, sem apagar as vistorias dele ([LGPD](docs/lgpd.md)) |
| `docker compose run --rm carga tudo` | ingerir, publicar-analitico, caracterizar e publicar-analitica em sequência, sem migrar; é o padrão do compose |

No Compose, a opção `--saida` grava dentro do contêiner. Para o arquivo
aparecer no repositório, monte a pasta, por exemplo
`docker compose run --rm -v "$PWD/docs:/app/docs" carga medir-cobertura-enem --saida docs/cobertura.md`.

Para rodar fora do Docker, com [uv](https://docs.astral.sh/uv/) e o banco do
compose publicado na porta do `.env`:

```bash
uv sync
set -a && source .env && set +a
uv run eduinfra migrar                    # usa DATABASE_URL_ADMIN
uv run eduinfra tudo                      # rotina como eduinfra_carga
```

## Transformações declarativas da Gold (E3, issue #48)

Depois de configurar `.env` a partir de `.env.example`, um comando prepara as
fontes reais, constrói e testa a Gold no PostgreSQL e gera o grafo dbt:

```bash
docker compose run --build --rm transformacao
```

O Compose executa a carga do Censo e aguarda o CDC saudável. O runner ingere o
ENEM 2024 pelo manifesto, fixa uma versão da fonte canônica Delta, publica as
sources em `entrada_transformacao` e roda `dbt build` e `dbt docs generate`.
A retenção do CDC é finita (2 GB por padrão), com verificação de margem e dreno
recente. O comando habitual da E2 continua disponível.

Os modelos ficam em `transformacao/models/{staging,intermediate,marts}`. Além
dos seis marts de infraestrutura, o fluxo completo publica
`gold.fato_desempenho_escola_ano`. Escolas do ENEM sem correspondência no Censo
ficam fora desse fato e são contabilizadas no resumo; a Silver original é
preservada e não há corte adicional em 30 participantes.

`DATA_REFERENCIA_ENEM=2024-11-03` define o ponto de corte da infraestrutura,
explicitamente parametrizado, sem tratá-lo como data individual da prova. O
modo parcial `--somente-infraestrutura` não atende ao aceite completo. O
construtor SQL `construir-gold` continua como opção nula para comparação.

Contratos, referência temporal, limites de publicação e exportação do grafo
interativo estão em [Transformação declarativa](docs/transformacao.md).
A [comparação com SQL direto e as evidências](docs/evidencias/issue-48/comparacao.md)
registram os tempos, os testes e a validação do fluxo completo.

## Painel analítico

O [painel no GitHub Pages](https://daviegito.github.io/bd2_2026_2_eduinfra/painel.html)
é atualizado pelo workflow de documentação. Ele usa HTML estático e Plotly, sem
servidor de aplicação ou serviço pago.

Para gerar localmente com Censo, ENEM e eventos canônicos reais:

```bash
docker compose run --build --rm transformacao
docker compose --profile analitico run --no-deps --rm -v "$PWD/docs:/app/docs" painel
uv run mkdocs serve
```

Abra `http://127.0.0.1:8000/painel.html`. O arquivo gerado é `docs/painel.html`;
ele não é versionado.

O painel lê só as tabelas de consumo da Gold, em `transformacao/models/marts/gestao`.
O dbt já entrega cada número pronto, por UF, rede e item: a média das escolas com e
sem cada item, o percentual de escolas com cada característica (item, localização,
UF e quantidade de itens) entre as de maior e as de menor desempenho da rede em cada
área da prova, a situação da infraestrutura de todas as escolas do Censo e a cobertura
da junção ENEM x Censo. O navegador só escolhe as linhas do recorte e escreve as frases
do topo da página. Ele não calcula média, desvio nem grupo.

No topo, o [assistente](docs/assistente.md#no-painel) responde perguntas em português com
os mesmos dados da página, sem pedir chave ao visitante. O Gemini, chamado por um proxy no
Cloudflare Workers que guarda a chave, só escolhe o recorte; os números saem das tabelas embutidas.

A página também lista as escolas das faixas de maior e de menor desempenho pela média
geral, com os itens que cada uma declarou, e baixa essa lista em CSV. A faixa com menos
de dez escolas no recorte não é listada.

Grupos com menos de dez escolas com nota não têm média publicada, e essa regra está
no `dbt_project.yml`, valendo para todo consumidor. A diferença entre escolas com e
sem um item compara só escolas da mesma rede, UF e localização e mostra a margem de
erro. As comparações são associações: o painel não controla o nível socioeconômico,
e a [avaliação do INSE](docs/evidencias/issue-122/inse-no-estrato.md) explica por que
ele não entrou no ajuste. O rodapé lista a versão de cada métrica do catálogo, e um
teste confere que o painel dá os mesmos números da camada semântica. O CI constrói
a Gold real, testa o gerador, confere o HTML no site e publica o mesmo artefato
validado.

## Assistente sobre o catálogo de métricas (E4, issue #92)

O comando `perguntar` transforma uma pergunta em português numa métrica ativa do
[catálogo](docs/metricas.md), com os filtros dela, e responde com o valor da camada
semântica, a definição e a versão da métrica. Ele não gera SQL e recusa o que o
catálogo não responde: causa, INSE, rankings, agrupamentos e a prioridade de vistoria,
que vai só para o ETL reverso.

```bash
docker compose run --rm carga perguntar --pergunta "Qual a diferença de nota entre escolas com e sem biblioteca em 2024?"
```

Por padrão, a pergunta é interpretada por regras, sem rede e sem custo. Com
`ANTHROPIC_API_KEY` no `.env`, as perguntas que as regras não cobrem vão para o Claude.
Ele escolhe só a métrica e os filtros, de listas fechadas, e o número continua vindo
da consulta. Escopo, limites e o conjunto de 12 perguntas de teste estão em
[Assistente](docs/assistente.md).

## Camada semântica e ETL reverso (E4)

Cada métrica de [`metricas/`](docs/metricas.md) é um arquivo YAML com fórmula, grão,
filtros, supressão, dono e histórico de versões. `publicar-metricas` publica as ativas
como funções no schema `metricas`, numa transação, e só os papéis de leitura recebem
execução. A interface Python, a CLI (`consultar-metrica`), a consulta SQL do analista,
o assistente e o ETL reverso leem por elas; a interface recusa a leitura se o catálogo
mudou sem nova publicação. A comparação com o MetricFlow, que levou a essa escolha,
está no [ADR 0006](docs/adr/0006-consumo-etl-reverso.md).

O [ETL reverso](docs/etl-reverso.md) lê `prioridade_vistoria` e grava a fila na origem,
em `lote_priorizacao_vistoria` e `fila_priorizacao_vistoria`, uma vez por dia depois dos
testes da Gold. A regra pega escolas públicas entre as 20% de menor média da rede e da
UF, sem laboratório de ciências e sem vistoria presencial no último ano, com a média
encolhida pelo número de alunos. Repetir a publicação sem mudança não grava nada, uma
falha não deixa lote pela metade e a escola visitada sai da fila na hora. O técnico lê
a view `fila_priorizacao_uf`, que mostra só a UF do papel conectado.

## Governança (E4)

| Tema | O que foi feito | Documento |
| --- | --- | --- |
| Controle de acesso | Nove papéis de privilégio mínimo (migração `0010`), RLS por UF na fila de vistorias, coluna pessoal de `tecnico` fora do papel de análise e superusuário só no serviço `migracao`; `demonstrar-acesso` mostra os quatro casos | [Controle de acesso](docs/controle-de-acesso.md) |
| LGPD | Inventário dado a dado, base legal com a premissa de controlador, retenção, descarte e o comando `anonimizar-tecnico` | [LGPD](docs/lgpd.md) |
| Catálogo e linhagem | Caminho de cada coluna da fonte pública ao consumidor, com o catálogo do dbt e os exposures do painel e da camada semântica | [Catálogo e linhagem](docs/linhagem.md) |
| Versão das métricas | Versionamento semântico de cada métrica, com o histórico no próprio arquivo e o teste de campos obrigatórios | [Métricas](docs/metricas.md#versionamento) |

## O que a carga produz

Medido numa execução a partir de um clone limpo, em 26/09/2026, com o comando
`caracterizar`.

| Tabela | Linhas | O que guarda |
| --- | ---: | --- |
| `municipio` | 5.570 | municípios onde há escola em atividade |
| `escola` | 181.065 | escolas em atividade no Censo 2024 |
| `item_infraestrutura` | 17 | catálogo de itens vistoriados, com a coluna correspondente no Censo |
| `tecnico` | 1 | operador da carga automática; na operação real, os técnicos da secretaria |
| `vistoria` | 181.065 | uma vistoria de linha de base por escola, datada de 29/05/2024 |
| `vistoria_item` | 3.078.105 | a situação de cada item em cada vistoria |

`vistoria_item` ocupa 369 MB dos 445 MB do banco, somando dados e índices. É o
custo do modelo insert-only, discutido no
[ADR 0001](docs/adr/0001-modelagem-insert-only-do-sistema-de-origem.md). Cada
nova carga anual acrescenta perto de 3 milhões de linhas de item.

A escrita esperada do aplicativo da secretaria é de cerca de 500 vistorias por
dia, estimativa da Squad que ainda será medida. A leitura do estado atual de uma
escola deve ficar abaixo de 300 ms; medida com as estatísticas do banco
atualizadas, ela leva menos de 1 ms.

## Ingestão e camada analítica (E2)

A E2 leva o dado para a camada analítica por dois caminhos complementares,
decididos no [ADR 0004](docs/adr/0004-ingestao.md): a ingestão em lote do
Censo, idempotente, e a captura de mudanças (CDC) da origem pelo slot lógico do
PostgreSQL. O `docker compose up --build` de [Como subir](#como-subir) executa os
dois sem passo manual: o serviço `carga` faz a ingestão e a linha de base, e o
serviço `cdc` fica consumindo o slot depois que ela termina.

### Onde ficam os dados

Tudo fica no volume `dados_censo`, montado em `/dados` no contêiner. Fora do
Docker, o diretório é `dados/` na raiz do repositório (variável
`DIRETORIO_DADOS`).

| Caminho | Formato | Partição | Quem grava |
| --- | --- | --- | --- |
| `silver/ano_censo=AAAA/` | Parquet zstd | ano do Censo | `ingerir` (lote) |
| `silver/enem/ano=AAAA/` | Parquet zstd | ano do ENEM | `ingerir-enem` (lote) |
| `warehouse/vistoria_item/` | Delta Lake | `ano_censo` e `sg_uf` | `publicar-analitica` |
| `warehouse/eventos_vistoria/` | Delta Lake | mês de `ocorrido_em` | `publicar-analitico` (linha de base), serviço `cdc` e `processar-janelas` |
| `warehouse/eventos_vistoria_janelas.json` | JSON | — | `processar-janelas` e `reprocessar-janela` (controle das janelas) |

- `warehouse/vistoria_item` é a tabela da camada analítica, montada a partir da
  Silver: um registro por item de vistoria, já com escola e município.
- `warehouse/eventos_vistoria` é a **fonte canônica de eventos**
  ([ADR 0008](docs/adr/0008-fonte-canonica-de-eventos.md)): um registro por item de
  vistoria, com chave `(vistoria_id, item_codigo)`. A linha de base, o CDC e as
  janelas de dado atrasado gravam nela pelo mesmo merge, então um evento que
  chega por mais de um caminho aparece uma vez. A Gold lê só esta tabela.
- O antigo destino das janelas em Parquet, `analitico/eventos_vistoria/`, não é
  mais escrito nem lido e pode ser apagado.

Os comandos `demonstrar-cdc`, `demonstrar-atraso` e `comparar-ingestao` inserem
vistorias de teste na origem: rode-os num ambiente de desenvolvimento.

### Ingestão em lote idempotente

A versão vigente de uma fonte num ano é o SHA-256 do arquivo da última execução
registrada na tabela `ingestao_execucao` (o manifesto) para aquela fonte. A Silver publicada guarda o hash do
arquivo que a gerou em `origem.sha256`. A execução só é ignorada quando o
arquivo de origem coincide com **as duas** versões vigentes; por isso a sequência
A → B → A reprocessa a última execução em vez de ignorá-la.

Ordem de uma ingestão:

1. a Silver é montada num diretório de preparo em `_publicacao/`, fora de `silver/`;
2. o banco é carregado e a linha do manifesto é gravada na mesma transação;
3. confirmado o commit, a partição `silver/ano_censo=AAAA/` é trocada **inteira**
   (o diretório é renomeado, nunca arquivo a arquivo), então município, escola e
   itens são sempre da mesma versão.

Consequências: falha antes do commit deixa banco, manifesto e Silver como
estavam. Falha depois do commit deixa a Silver antiga; a próxima execução vê o
manifesto vigente com outra Silver, republica só a Silver e não recarrega o
banco. Uma queda entre os dois renames da troca é desfeita automaticamente na
execução seguinte. Entre os dois renames existe uma janela de microssegundos em
que a partição do ano não existe; um leitor nunca vê uma mistura de versões.

Se o arquivo de um ano já ingerido mudar (o INEP republicou), a partição Parquet
é substituída e o OLTP recebe apenas chaves novas: `vistoria` é insert-only
(ADR 0001), então corrigir um evento passado exige registrar uma nova vistoria.

```bash
docker compose exec banco psql -U eduinfra -d eduinfra \
  -c "select id, fonte, ano, left(hash_sha256, 12) as hash, forcada, escolas_inseridas, itens_inseridos, linhas_publicadas from ingestao_execucao order by id;"
```

### Ingestão do ENEM

O ENEM 2024 entra pelo mesmo protocolo: manifesto por SHA-256, Silver trocada
inteira depois do commit e reexecução ignorada. A migração `0008` acrescenta ao
manifesto a coluna `fonte` (`censo` ou `enem`) e renomeia `ano_censo` para `ano`.
Do pacote do INEP entra só `RESULTADOS_2024.csv`, o único arquivo com a escola e
as notas. A Silver tem uma linha por escola, com participantes, notas válidas e
médias por área e da redação.

```bash
docker compose --profile admin run --rm migracao
docker compose run --rm carga ingerir-enem          # na primeira vez, baixa cerca de 526 MB
docker compose run --rm carga ingerir-enem          # repetir é ignorado pelo manifesto
docker compose run --rm carga medir-cobertura-enem  # precisa também da Silver do Censo
```

O `CO_ESCOLA` do ENEM junta com o `CO_ENTIDADE` do Censo em 100% das escolas de
código real. O INEP mascara o código das escolas com menos de 10 participantes,
que somam 14,4% das escolas e 1,4% dos participantes com escola. A medição, o
critério para ausentes, faltantes e nota zero e os limites estão em
[docs/enem.md](docs/enem.md). O ENEM não roda no `tudo`.

### Captura de mudanças pelo slot lógico

O serviço `banco` sobe com `wal_level=logical` e a migração `0005` publica
`vistoria` e `vistoria_item` na publicação `eduinfra_cdc`. O dado analítico fica
numa tabela Delta Lake, `eventos_vistoria`, em
`$DIRETORIO_DADOS/warehouse/eventos_vistoria` (volume `dados_censo` no Docker),
particionada pelo mês de `ocorrido_em`. O DuckDB lê com `delta_scan`.

```bash
docker compose run --rm carga publicar-analitico         # linha de base: origem -> Delta, idempotente
docker compose run --rm carga cdc                        # uma passada do consumidor do slot lógico
docker compose run --rm carga demonstrar-cdc             # insere na origem e mostra o efeito até o Delta
```

`publicar-analitico` cria o slot quando ele não existe; use
`docker compose run --no-deps --rm cdc preparar-slot-cdc` se quiser prepará-lo
isoladamente antes de iniciar o consumidor.

O serviço `cdc` do Compose roda o consumidor de forma contínua, a cada 2
segundos, depois que a carga termina. Para parar e retomar sem perder eventos:

```bash
docker compose stop cdc
docker compose start cdc
```

Mecanismo, semântica de entrega, demonstração e medições estão em
[docs/cdc-e-semantica-de-entrega.md](docs/cdc-e-semantica-de-entrega.md).

#### Confirmar o WAL lógico

O PostgreSQL de origem inicia com decodificação lógica habilitada. Para conferir
os parâmetros carregados pelo servidor:

```bash
docker compose exec banco psql -U eduinfra -d eduinfra \
  -c "SHOW wal_level;" \
  -c "SHOW max_replication_slots;" \
  -c "SHOW max_wal_senders;"
```

`wal_level` deve retornar `logical`. Para confirmar a publicação e suas tabelas:

```bash
docker compose exec banco psql -U eduinfra -d eduinfra \
  -c "SELECT pubname, pubinsert, pubupdate, pubdelete, pubtruncate
      FROM pg_publication
      WHERE pubname = 'eduinfra_cdc';" \
  -c "SELECT pubname, schemaname, tablename
      FROM pg_publication_tables
      WHERE pubname = 'eduinfra_cdc'
      ORDER BY schemaname, tablename;"
```

A publicação `eduinfra_cdc` inclui `public.vistoria` e
`public.vistoria_item`. Ambas usam `REPLICA IDENTITY DEFAULT`, isto é, suas
chaves primárias identificam linhas no WAL lógico. O modelo atual é insert-only,
mas a identidade por chave evita registrar a linha inteira e deixa a origem
preparada caso outros eventos sejam publicados no futuro.

### Dado atrasado em janelas mensais

A janela é o mês de `ocorrido_em`, a partição da fonte canônica de eventos.
`processar-janelas` pega as vistorias registradas desde a última execução,
reconcilia com a origem as janelas dos meses em que elas ocorreram e grava na
fonte só o que o CDC ainda não entregou. Uma vistoria que chega atrasada reabre
a janela do mês dela em vez de ser descartada, e reprocessar uma janela é
idempotente.

```bash
docker compose run --rm carga processar-janelas                  # janelas tocadas desde a última execução
docker compose run --rm carga demonstrar-atraso                  # insere vistorias atrasadas e mostra a janela de cada uma
docker compose run --rm carga reprocessar-janela --mes 2024-05   # reconcilia um mês com a origem
```

Margem, tolerância, reabertura e medições estão em
[docs/dado-atrasado.md](docs/dado-atrasado.md).

### Tabela Delta da camada analítica

A carga termina gravando uma tabela Delta, particionada por ano do Censo e UF,
com um registro por item de vistoria.
Critérios, medições e o que se perde estão em
[docs/camada-analitica.md](docs/camada-analitica.md).

| O quê | No contêiner | Fora do Docker |
| --- | --- | --- |
| Dados da tabela | `/dados/warehouse/vistoria_item/ano_censo=AAAA/sg_uf=UF/` | `dados/warehouse/vistoria_item/...` |
| Log de transações (catálogo) | `/dados/warehouse/vistoria_item/_delta_log/` | `dados/warehouse/vistoria_item/_delta_log/` |

Os dois ficam no volume `dados_censo`. Para consultar com o DuckDB:

```sql
install delta;
load delta;
select sg_uf, count(*) from delta_scan('dados/warehouse/vistoria_item') group by all;
```

## Orquestração (E3)

O serviço `orquestrador` sobe o [Dagster](https://docs.dagster.io/) em
<http://localhost:3000>, com o pipeline em lote agendado, retry e backfill.
A agenda padrão é diária às 3h, no horário de Brasília, e pode ser alterada
por `AGENDA_ORQUESTRADOR`. A Gold é construída pelo runner dbt e depois são
executados os testes da Gold e a medição de frescor. O backfill por mês atua
nas janelas da fonte de eventos; a Gold incorpora esse resultado na construção
seguinte. Detalhes, procedimentos e logs em
[docs/orquestracao.md](docs/orquestracao.md).

Para repetir as demonstrações, com o ambiente no ar:

- **Retry:** pare o banco com `docker compose stop banco`, abra o job
  `pipeline` na interface e clique em *Materialize all*. O passo `ingerir`
  falha e o Dagster agenda nova tentativa em 30 s. Religue o banco com
  `docker compose start banco`; a tentativa seguinte passa.
- **Backfill:** abra o asset `reprocessar_janela`, clique em *Materialize*,
  escolha os meses (por exemplo, 2024-01 a 2024-12) e lance o backfill. Em
  *Runs* › *Backfills* aparece uma execução por mês.
- **Agenda:** no `.env`, use `AGENDA_ORQUESTRADOR="*/5 * * * *"` e recrie o
  serviço com `docker compose up -d orquestrador`. As execuções disparadas pela
  agenda aparecem em *Runs*. Depois, volte para `"0 3 * * *"`, porque cada
  execução reconstrói a Gold inteira.

Os registros de retry e backfill estão em
[docs/evidencias/orquestracao/](docs/evidencias/orquestracao/).

## Validar a entrega

Com a Gold completa construída, execute a auditoria de dados:

```bash
docker compose run --no-deps --rm carga auditar-gold
```

Para os testes sem banco, com Python e uv disponíveis:

```bash
uv run --group dev --group transformacao pytest -m "not integracao" -q
```

Os testes de integração exigem PostgreSQL descartável, configuração de WAL
lógico e os demais pré-requisitos de [docs/testes.md](docs/testes.md). Alguns
cenários inserem vistorias de propósito. A auditoria da Gold deve observar o
mesmo retrato de origem usado em sua construção.

| Evidência | Documento |
| --- | --- |
| Construção nacional, modelos, testes e comparação dbt × SQL | [Transformação da Gold](docs/evidencias/issue-48/comparacao.md) |
| Junção ENEM × Censo e códigos mascarados | [ENEM 2024](docs/enem.md) |
| Modelo dimensional, grãos e perfis históricos | [Modelo analítico](docs/modelo-analitico.md) |
| Limite de WAL durante a construção | [Retenção do CDC](docs/evidencias/issue-60/retencao-wal.md) |
| Retry e backfill exercitados | [Orquestração](docs/orquestracao.md#execucoes-registradas) |
| Recuperação seletiva e repetição idempotente | [Recuperação da fila CDC](docs/evidencias/issue-58/reprocessamento.md) |
| Bancada MetricFlow × funções PostgreSQL, com valores iguais | [Bancada da camada semântica](docs/evidencias/issue-83/README.md) |
| Painel conferido com a Gold nacional | [Conferência do painel](docs/evidencias/issue-100/conferencia-painel.md) |
| Assistente com Censo e ENEM reais | [Validação do assistente](docs/evidencias/issue-92/README.md) |
| Papéis, recorte de linha e de coluna | [Saída do `demonstrar-acesso`](docs/evidencias/controle-de-acesso/saida.txt) |
| Anonimização do técnico | [Saída da anonimização](docs/evidencias/lgpd/anonimizacao.txt) |
| ETL reverso: repetição, destino fora do ar e fila por UF | [Demonstração do ETL reverso](docs/evidencias/etl-reverso/demonstracao.txt); com a Gold nacional, artefato `etl-reverso-gold-real` do workflow Documentação |
| Tempo do CI com e sem cache das fontes | [Cache das fontes no CI](docs/evidencias/ci-cache-fontes/README.md) |
| INSE no estrato da comparação ajustada | [INSE no estrato](docs/evidencias/issue-122/inse-no-estrato.md) |

## Estrutura do repositório

O código em `src/eduinfra/` está agrupado em pacotes pelo caminho do dado. O mapa completo, a regra de
dependência entre os pacotes e a tabela dos caminhos antigos estão em
[docs/estrutura-do-codigo.md](docs/estrutura-do-codigo.md).

```
alembic/versions/     migrações do esquema, em ordem (0001 a 0011)
src/eduinfra/
  cli.py              comandos da CLI eduinfra; cada pacote registra os seus em comandos.py
  orquestrador.py     pipeline em lote, agenda, retry e backfill no Dagster
  nucleo/             configuração por variável de ambiente e gravação da saída em arquivo
  origem/             OLTP: carga a partir da Silver, vistorias sintéticas, amostra e anonimização do técnico
  ingestao/           download do INEP, TLS (ADR 0002) e ingestão em lote do Censo e do ENEM
  lake/               Silver do Censo e do ENEM em Parquet e tabela Delta da camada analítica
  cdc/                slot lógico, pgoutput, fonte canônica de eventos, janelas, fila de erros e auditoria
  gold/               preparo das fontes do dbt, auditoria e SLA de frescor (os modelos ficam em transformacao/)
  semantica/          publicação do catálogo no schema metricas e leitura das métricas
  assistente/         comando perguntar: regras, modelo opcional e conferência da interpretação
  etl_reverso/        fila de vistorias gravada na origem e lida pelo técnico
  seguranca/          papéis, RLS por UF e demonstração de privilégios mínimos
  consumo/            painel HTML gerado a partir da Gold, com o assistente do topo
  experimentos/       medições, comparações e demonstrações dos ADRs; fora do pipeline agendado
metricas/             catálogo de métricas: um YAML por métrica, SQL das bases e consumidor do analista
transformacao/        projeto dbt da Gold: staging, intermediate, marts (estrela) e marts/gestao (consumo)
  scripts/            executar.py (fluxo completo), comparar.py (dbt x SQL) e preparar_fontes_ci.py (fontes do CI)
proxy-assistente/     Cloudflare Worker que guarda a chave do Gemini e interpreta as perguntas do painel
tests/                mesmos pacotes de src/, com testes unitários e de integração (ver docs/testes.md)
scripts/              verificar_caminhos.py: falha se um documento citar caminho inexistente
docs/                 guias, decisões, evidências e Release Notes da E1 à E4
docs/adr/             registros de decisão de arquitetura
docs/diario/          diário de bordo semanal
docs/evidencias/      medições, logs e scripts citados nos documentos
mkdocs.yml            site de documentação publicado no GitHub Pages
.github/workflows/    CI: testes, Gold real, métricas, ETL reverso, painel, site e proxy do assistente
docker-compose.yml    PostgreSQL, carga, CDC, transformação dbt e Dagster
Dockerfile            imagem da carga, com uv
.env.example          variáveis de ambiente; copie para .env
AI-USAGE.md           registro de uso de IA
```

## Documentação do processo

| Documento | Onde | Estado |
| --- | --- | --- |
| Decisões de arquitetura | [docs/adr/](docs/adr/README.md) | ADRs 0001 a 0008 aceitos; [revisão dos gatilhos](docs/adr/revisao-de-gatilhos.md) da E4 |
| Diário de bordo semanal | [docs/diario/diario-de-bordo.md](docs/diario/diario-de-bordo.md) | Semanas 1 a 16 e retrospectiva do ciclo de vida |
| Registro de uso de IA | [AI-USAGE.md](AI-USAGE.md) | E1 a E4, atualizado a cada uso |
| Release Notes | [releases no GitHub](https://github.com/daviegito/bd2_2026_2_eduinfra/releases) e [docs/release-notes-4.md](docs/release-notes-4.md) | E1 a E4 |

## Fontes de dados

| Fonte | Quem gera | Papel no projeto |
| --- | --- | --- |
| [Microdados do ENEM 2024](https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados/enem) | INEP | desempenho (variável dependente) |
| [Microdados do Censo Escolar 2024](https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados/censo-escolar) | INEP | infraestrutura (variável independente) e carga da origem |
| Indicador de Nível Socioeconômico (INSE) | INEP | controle socioeconômico das comparações |
| API do IBGE | IBGE | contexto regional do município da escola |
| Dicionários de variáveis | INEP | metadados da camada semântica e do RAG |
| Histórico de interação (prompts) | o próprio assistente | uso da plataforma; não é guardado, cada pergunta é independente |
| Sistema de vistorias | aplicativo da secretaria | origem transacional (OLTP) |

Censo e ENEM 2024 estão integrados. INSE e IBGE não estão, portanto as
comparações não controlam o nível socioeconômico. Na E4, o INSE 2023 foi
[medido no estrato da comparação ajustada](docs/evidencias/issue-122/inse-no-estrato.md)
e ficou de fora: o arquivo não traz as escolas privadas e descreve os alunos do
Saeb, não os participantes do ENEM 2024. O assistente responde sem guardar as
perguntas.

O código `CO_ESCOLA` do ENEM 2024 permite a junção com o Censo no grão escola.
Na medição registrada, 25.179 das 29.400 escolas da entrada foram encontradas
no Censo (85,6%). As 4.221 restantes têm código mascarado pelo INEP por terem
menos de dez participantes. Isso corresponde a 100% de junção entre os códigos
reais. Critérios de notas, participantes e cobertura em [ENEM](docs/enem.md).

Os microdados do INEP são anonimizados na origem. O único dado pessoal do sistema
é o do técnico que registra a vistoria, na tabela `tecnico`. Ele não sai da origem
sem pseudonimização e pode ser anonimizado por `anonimizar-tecnico`
([LGPD](docs/lgpd.md)).

## Decisões de arquitetura

O índice completo está em [docs/adr/](docs/adr/README.md).

Portfólio avaliado, com os 5 ADRs obrigatórios da disciplina:

| ADR | Decisão | Entrega | Status |
| --- | --- | --- | --- |
| [0001](docs/adr/0001-modelagem-insert-only-do-sistema-de-origem.md) | Esquema insert-only com carimbo de tempo do evento na origem | E1 | Aceito |
| [0003](docs/adr/0003-armazenamento.md) | Usar tabelas Delta sobre Parquet zstd nos destinos analíticos e manter a Silver anual em Parquet puro | Tema livre | Aceito |
| [0004](docs/adr/0004-ingestao.md) | Combinar lote idempotente do Censo com CDC pelo slot lógico do PostgreSQL | E2 | Aceito |
| [0005](docs/adr/0005-ferramenta-de-transformacao.md) | Usar o dbt para as transformações da Gold | E3 | Aceito |
| [0006](docs/adr/0006-consumo-etl-reverso.md) | Consumo (painel e camada semântica) e ETL reverso | E4 | Aceito |

Registros complementares, fora do portfólio avaliado:

| ADR | Decisão | Status |
| --- | --- | --- |
| [0002](docs/adr/0002-cadeia-tls-incompleta-do-inep.md) | Completar a cadeia TLS do INEP por AIA em vez de relaxar a verificação | Aceito |
| [0007](docs/adr/0007-telemetria-e-fila-de-erros-do-cdc.md) | Registrar telemetria por transação no consumidor do CDC e isolar linhas ruins numa fila de erros | Aceito |
| [0008](docs/adr/0008-fonte-canonica-de-eventos.md) | Adotar a tabela Delta `eventos_vistoria` como fonte única de eventos, completada pelo CDC e pelas janelas | Aceito |

A [revisão dos gatilhos](docs/adr/revisao-de-gatilhos.md) relê, no fim da E4, o gatilho
de cada ADR contra o que foi medido. Três dispararam (ADRs 0003, 0004 e 0006), e as
decisões que ficam com a Squad estão listadas lá.

## Entregas

| Entrega | Tema | Data | Release |
| --- | --- | --- | --- |
| E1 | Fonte transacional modelada e populada | 28/09/2026 | [e1](https://github.com/daviegito/bd2_2026_2_eduinfra/releases/tag/e1) |
| E2 | Ingestão em lote e captura de mudanças | 19/10/2026 | [e2](https://github.com/daviegito/bd2_2026_2_eduinfra/releases/tag/e2) |
| E3 | Camada analítica transformada, testada e orquestrada | 03/11/2026 | [e3](https://github.com/daviegito/bd2_2026_2_eduinfra/releases/tag/e3) |
| E4 | Plataforma completa, governada e defendida | 24/11/2026 | [e4](https://github.com/daviegito/bd2_2026_2_eduinfra/releases/tag/e4) |

Datas do [cronograma da disciplina](https://unb-bd2.github.io/PlanoEnsino/cronograma/).
As releases de [todas as entregas](https://github.com/daviegito/bd2_2026_2_eduinfra/releases)
trazem o Release Notes de cada uma.

## Equipe

| Integrante | GitHub |
| --- | --- |
| Artur Mendonça Arruda | [@ArtyMend07](https://github.com/ArtyMend07) |
| Davi Coelho | [@daviegito](https://github.com/daviegito) |
| Gabriel Lopes de Amorim | [@BrzGab](https://github.com/BrzGab) |
| Lucas Mendonça Arruda | [@lucasarruda9](https://github.com/lucasarruda9) |
| Marcos Vinícius | [@MarcosViniciusG](https://github.com/MarcosViniciusG) |
| Pedro Sanchez | [@PedroDev-sketch](https://github.com/PedroDev-sketch) |
| Pedro Vargas | [@Pedrovargas10](https://github.com/Pedrovargas10) |

## Licença

[GPL-3.0](LICENSE).
