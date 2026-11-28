# Como executar e demonstrar

## Transformação declarativa (issue #48)

Com `.env` configurado, inclusive `DATA_REFERENCIA_ENEM=2024-11-03`:

```bash
docker compose run --build --rm transformacao
```

O serviço aguarda a carga do Censo e o CDC saudável, ingere o ENEM real,
congela as sources, constrói/testa a Gold e gera o grafo. Uma falha na ingestão,
no preparo, no build/testes ou na documentação devolve código diferente de zero.
O fluxo padrão usa a Silver da #44 e a fonte canônica Delta da #45. A primeira
execução baixa os pacotes públicos; reexecuções usam o manifesto e a Bronze.

O modo explícito `--somente-infraestrutura` serve para execução parcial e não
substitui a validação completa com ENEM. Para contratos, variáveis, referência
temporal, grafo interativo e limites de publicação, consulte
[Transformação declarativa](transformacao.md).

Execute os comandos a partir da raiz do repositório. O fluxo padrão sobe o
PostgreSQL, prepara os dados do Censo e inicia o consumidor CDC.

## Preparar o ambiente

Pré-requisitos:

- Docker com Docker Compose v2 (`docker compose`, sem hífen);
- acesso à internet, porque a carga baixa cerca de 34 MB do INEP;
- espaço para imagens Docker, banco, arquivos de entrada e destinos analíticos;
  os 445 MB medidos na E1 correspondem apenas ao banco, não ao ambiente completo.

O resto vem nas imagens: PostgreSQL 16 (`pgvector/pgvector:pg16`) e Python 3.12
com [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/daviegito/bd2_2026_2_eduinfra.git
cd bd2_2026_2_eduinfra
cp .env.example .env
# Edite .env: troque POSTGRES_PASSWORD e as nove EDUINFRA_SENHA_* (uma por papel).
docker compose --profile admin run --rm migracao
docker compose up --build
```

O superusuário (`DATABASE_URL_ADMIN`) fica restrito ao serviço `migracao`; a
rotina usa papéis de privilégio mínimo. O serviço `carga` ingere o Censo 2024,
publica a linha de base analítica e cria o slot lógico como `eduinfra_cdc` se
ele ainda não existir. Imprime a caracterização e verifica as contagens da
tabela derivada da Silver. Ao terminar com código 0, libera o serviço `cdc`,
que acompanha novas vistorias a cada dois segundos. `banco` e `cdc` continuam
no ar. O tempo depende da máquina, da rede e do cache das imagens.

```bash
docker compose ps
docker compose logs --tail=30 cdc
```

A primeira leitura Delta pelo DuckDB pode baixar sua extensão e exigir internet.

Se a porta 5432 já estiver em uso, mude `PORTA_POSTGRES` no `.env`.

Para conferir a base populada:

```bash
docker compose exec banco psql -U eduinfra -d eduinfra \
  -c "select * from escola_estado_atual where co_entidade = 53002580;"
```

Para parar os serviços preservando os volumes:

```bash
docker compose down
```

??? warning "Recomeçar com volumes vazios"

    `docker compose down -v` remove os volumes deste projeto Compose, incluindo
    banco, arquivos e destinos analíticos. Use apenas quando quiser descartar
    esses dados e reconstruir o ambiente.

## Comandos da CLI

A imagem expõe a CLI `eduinfra`. Com o banco no ar:

| Comando | O que faz |
| --- | --- |
| `docker compose --profile admin run --rm migracao` | Aplica as migrações (serviço dedicado com `DATABASE_URL_ADMIN`) |
| `docker compose --profile admin run --rm migracao reverter` | Reverte a última migração |
| `docker compose run --no-deps --rm cdc preparar-slot-cdc` | Cria o slot lógico com `eduinfra_cdc`; opcional, pois a publicação da linha de base cria o slot se ele não existir |
| `docker compose run --rm carga ingerir` | Ingere o Censo com manifesto e publicação da Silver |
| `docker compose run --rm carga ingerir-enem` | Ingere o ENEM 2024 no mesmo manifesto e publica a Silver por escola ([ENEM](enem.md)) |
| `docker compose run --rm carga medir-cobertura-enem` | Mede a junção das escolas do ENEM com as do Censo |
| `docker compose run --rm carga caracterizar` | Exibe contagens e tamanhos da origem |
| `docker compose run --rm carga tudo` | Ingere, cria o slot se necessário, publica a linha de base e verifica a tabela analítica (não migra) |
| `docker compose run --rm carga publicar-analitica` | Republica a tabela Delta derivada da Silver |
| `docker compose run --rm carga demonstrar-cdc` | Demonstra captura, interrupção e reentrega sem duplicação |
| `docker compose run --rm carga demonstrar-atraso` | Demonstra o tratamento de eventos atrasados |
| `docker compose run --rm carga demonstrar-acesso` | Demonstra leitura, escrita negada, recorte de linha e de coluna ([Controle de acesso](controle-de-acesso.md)) |
| `docker compose run --rm carga comparar-ingestao` | Compara captura incremental com captura pelo slot, sem medir a escrita Delta |
| `docker compose run --rm carga medir-cdc --repeticoes 30` | Insere vistorias de teste, mede latência e ordem com o consumidor ligado e termina com a auditoria |
| `docker compose run --rm carga auditar-cdc` | Só lê: confere checksum, contagem por operação, fila de erros, esquema e frescor. Sai com código 1 se houver violação |
| `docker compose run --rm carga medir-recarga` | Mede a recarga periódica e o WAL retido, com o consumidor parado |
| `docker compose run --rm carga comparar-compressao` | Compara formatos e compressão |
| `docker compose run --rm carga comparar-particionamento` | Compara estratégias de particionamento |

O serviço `orquestrador` sobe o Dagster em <http://localhost:3000>. Ele roda o
pipeline em lote na agenda de `AGENDA_ORQUESTRADOR`, e o backfill das janelas
mensais é lançado pela interface. Detalhes e demonstrações em
[Orquestração](orquestracao.md).

As demonstrações de CDC e atraso e a comparação de ingestão inserem dados de
teste. Execute-as em um ambiente de desenvolvimento descartável. Para uma
demonstração manual do CDC, pause o consumidor contínuo antes e retome depois:

```bash
docker compose stop cdc
docker compose run --rm carga demonstrar-cdc
docker compose start cdc
```

Para rodar fora do Docker, com [uv](https://docs.astral.sh/uv/) e o banco do
compose publicado na porta do `.env`:

```bash
uv sync
set -a && source .env && set +a
uv run eduinfra migrar
uv run eduinfra tudo
```

## Demonstrações e medições

| Objetivo | Comando da CLI | Evidência documentada |
| --- | --- | --- |
| Retomada e deduplicação | `demonstrar-cdc` | [CDC e semântica de entrega](cdc-e-semantica-de-entrega.md#demonstracao) |
| Vistoria digitada com atraso | `demonstrar-atraso` | [Dados atrasados](dado-atrasado.md#demonstracao) |
| Papéis, recorte de linha e de coluna | `demonstrar-acesso` | [Controle de acesso](controle-de-acesso.md#demonstracao) |
| Formato e compressão | `comparar-compressao --repeticoes 15` | [Compressão](serializacao-compressao.md#resultados) |
| Organização dos arquivos | `comparar-particionamento --repeticoes 15` | [Camada analítica](camada-analitica.md#resultados) |
| Alternativas de captura | `comparar-ingestao` | [Comparação de ingestão](cdc-e-semantica-de-entrega.md#medicao-slot-logico-contra-recarga-incremental) |
| Consistência, latência e resiliência do CDC | `medir-cdc --repeticoes 30`, `auditar-cdc` | [Métricas do CDC](metricas-cdc.md) |
| Plano de execução antes e depois | `comparar-consulta --repeticoes 5` | [Consulta otimizada](consulta-otimizada.md#como-reproduzir), fora do Compose porque grava em `docs/explain` e depende da Gold construída |

Use o prefixo `docker compose run --rm carga` antes do comando da CLI. A CLI
troca de papel conforme o comando: `construir-gold` usa
`DATABASE_URL_ORQUESTRADOR` (e entra como `eduinfra_dbt` na Gold); as ferramentas
de bancada do CDC (`demonstrar-cdc`, `comparar-ingestao`, `medir-cdc`,
`medir-recarga`, `auditar-cdc`) usam `DATABASE_URL_CDC_BANCADA`;
`publicar-metricas` usa `DATABASE_URL_TRANSFORMACAO` e `consultar-metrica` usa
`DATABASE_URL_ANALISE`; os demais usam `DATABASE_URL` (`eduinfra_carga`).

A comparação entre Parquet puro, Delta e Iceberg fica fora da CLI, porque o
PyIceberg não é dependência do projeto; os comandos estão no
[ADR 0003](adr/0003-armazenamento.md#medicao) e rodam em Linux.
As medições publicadas descrevem os ambientes em que foram obtidas; os tempos
podem variar em outra máquina. A comparação de ingestão mede captura, sem a
escrita no Delta. Para a suíte automatizada, consulte [Testes](testes.md).
