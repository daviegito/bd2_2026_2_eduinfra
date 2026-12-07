# Release Notes 4 — Banco de Dados 2

Nome do grupo: EduInfra AI  
Integrantes:

- Artur Mendonça Arruda — 231033737
- Davi Coelho — 231030421
- Gabriel Lopes de Amorim — 231012129
- Lucas Mendonça Arruda — 231035464
- Marcos Vinícius — 232014100
- Pedro Sanchez — 232014146
- Pedro Vargas — 231039178

Data: 07/12/2026  
Domínio: infraestrutura escolar e sua relação com o desempenho no ENEM.

***

## 1. Domínio, perguntas e valor de negócio

### Domínio de aplicação

O EduInfra AI busca facilitar a análise da relação entre infraestrutura escolar e desempenho no ENEM, tornando os dados acessíveis a gestores educacionais e pesquisadores. A plataforma integra o Censo Escolar, o ENEM e as vistorias de infraestrutura e responde perguntas em linguagem natural sobre esses dados.

Na Entrega 4, o foco é o consumo e a governança da Gold construída na E3. Cada métrica passou a ter uma definição única e versionada, publicada no PostgreSQL e lida por todos os consumidores: o painel, a consulta do analista, o assistente em linguagem natural e o ETL reverso, que devolve ao sistema de vistorias a fila de escolas a visitar primeiro. A entrega também traz papéis de privilégio mínimo, a análise LGPD, o catálogo e a linhagem dos dados e o portfólio de ADRs aceito.

### Perguntas que o projeto pretende responder

1. Escolas com itens de infraestrutura registrados como “inexistente” ou “inutilizável” apresentam média no ENEM menor do que escolas com infraestrutura completa, no mesmo município?
2. Qual item de infraestrutura — biblioteca, laboratório, quadra etc. — apresenta maior associação com o desempenho médio no ENEM, considerando o Indicador de Nível Socioeconômico — INSE?
3. O desempenho médio de uma escola muda após uma melhoria de infraestrutura registrada entre duas vistorias?

**O que a plataforma responde nesta entrega.** A diferença de nota entre escolas com e sem um item compara só escolas da mesma rede, UF e localização e mostra a margem de erro. Sem esse ajuste, a comparação misturava redes: na Gold nacional de 2024, as escolas com biblioteca tinham média 17,4 pontos maior; comparando escolas parecidas, a diferença cai para 11,2 pontos, com margem de 1,4 e 22.675 escolas comparáveis (90,2% do recorte). O painel mostra também o que as escolas da faixa alta de nota têm e as da faixa baixa não, por rede e área da prova. Os resultados são **associações, não efeitos causais**, e respondem em parte às perguntas:

- A pergunta 1 é respondida dentro da mesma rede, UF e localização, não dentro do mesmo município.
- A pergunta 2 compara os itens com o ajuste acima, mas **sem controle de INSE**. A [medição do INSE no estrato](evidencias/issue-122/inse-no-estrato.md) mostrou que as diferenças diminuem com ele, mas o arquivo do INEP não traz as escolas privadas (26,8% das escolas com nota) e descreve os alunos do Saeb 2023, não os participantes do ENEM 2024. Por isso o INSE ficou fora do ajuste.
- A pergunta 3 continua sem resposta: cada escola tem uma única versão de perfil, vinda do Censo. O histórico só cresce conforme novas vistorias chegam.

### Valor de negócio dos dados gerados

Os dados apoiam gestores educacionais e pesquisadores na identificação de necessidades de infraestrutura e na priorização de investimentos.

A contribuição da E4 é levar o dado a quem decide. O gestor consulta o painel ou pergunta ao assistente e recebe o número com o recorte, a definição e a versão da métrica. O técnico de vistorias recebe, no sistema que já usa, a fila das escolas públicas da sua UF em que a falta de laboratório de ciências coincide com o pior desempenho e que não recebem vistoria presencial há mais de um ano.

## 2. Fontes de dados

| Fonte | Link | Formato | Pergunta(s) que apoia |
|---|---|---|---|
| Microdados do Censo Escolar 2024 | [INEP — Censo Escolar](https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados/censo-escolar) | CSV em pacote ZIP; convertido em Parquet na Silver | P1, P2 e P3 — infraestrutura e caracterização das escolas |
| Microdados do ENEM 2024 | [INEP — ENEM](https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados/enem) | CSV em pacote ZIP (`RESULTADOS_2024.csv`); agregado por escola na Silver | P1, P2 e P3 — desempenho educacional |
| Sistema de vistorias — origem transacional | Repositório do projeto, diretório `src/eduinfra/` | PostgreSQL 16; eventos na tabela Delta `eventos_vistoria`; recebe de volta a fila de vistorias | P1, P2 e P3 — estado e histórico dos itens; destino do ETL reverso |
| Catálogo de itens de infraestrutura | Migrações Alembic do repositório | Tabela relacional versionada | Nomes e classificação dos itens |
| Catálogo de métricas | Diretório `metricas/` do repositório | Um arquivo YAML por métrica, publicado como funções no schema `metricas` | P1 e P2 — definição única de cada número |
| Indicador de Nível Socioeconômico — INSE | [INEP — Nível Socioeconômico](https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/indicadores-educacionais/nivel-socioeconomico) | Planilha por escola (edição 2023) | P2 — controle socioeconômico; **medido no estrato, não integrado à Gold** |

**Cobertura da junção ENEM × Censo (2024).** O arquivo de resultados tem 29.400 escolas distintas, das quais 25.179 foram encontradas no Censo (85,6%). As 4.221 restantes têm código de escola mascarado pelo INEP por terem menos de dez participantes. Entre as escolas de código real, 100% foram encontradas. A medição está em [ENEM](enem.md).

**Dados pessoais.** O único dado pessoal direto é o da tabela `tecnico` da origem, que hoje só tem contas sintéticas. Censo e ENEM entram agregados por escola. O inventário, a base legal e a retenção estão na [análise LGPD](lgpd.md).

## 3. Escolha do banco de dados

Banco da Gold e da camada semântica: PostgreSQL 16, com a imagem `pgvector/pgvector:pg16`. A origem transacional, também em PostgreSQL 16, recebe a fila do ETL reverso.

Ferramentas da E4: funções PostgreSQL no schema `metricas` para a camada semântica, Dagster para a publicação das métricas e o ETL reverso, e, para o assistente, regras locais com o Claude opcional na CLI e o Gemini, por um proxy no Cloudflare Workers, no painel. Continuam da E3 o dbt, o Dagster e o data lake em DuckDB, Delta e Parquet.

### Principais argumentos

- **Camada semântica em funções PostgreSQL, não em MetricFlow.** A [bancada](evidencias/issue-83/README.md) comparou as duas com 6.000 escolas sintéticas e cinco repetições. As quatro métricas e dois casos extras deram valores iguais, com tolerância de `1e-7`. As funções levaram de 6 a 37 ms por consulta, contra 6 a 145 ms do SQL compilado pelo MetricFlow; o CLI do MetricFlow levou mais 3,3 a 3,6 s para compilar cada consulta e acrescentaria cerca de 19,8 MiB à imagem. As funções reaproveitam o banco e as dependências que o projeto já tinha.
- **Uma definição para todos os consumidores.** A interface recusa a leitura se o catálogo mudou sem nova publicação. Só os papéis de leitura executam as funções das métricas ativas, sem acesso às views-base.
- **ETL reverso que empurra a fila para a origem.** Foram comparados um CSV agendado, a origem lendo a Gold e o passo que grava na origem. O CSV gravou em 8 ms e o passo escolhido em 122 ms, medianas de 7 rodadas com 5.000 escolas sintéticas. A escolha se apoia no resto: a gravação é tudo ou nada, a repetição sem mudança não grava, a escola visitada sai da fila na hora e a operação só conhece a própria tabela.
- **O modelo de linguagem só interpreta.** Nos dois assistentes, o modelo escolhe uma métrica e os filtros, de listas fechadas. O número sai da camada semântica ou das tabelas da Gold, e uma resposta do modelo fora do esquema é descartada. Nenhum dado da Gold vai para o modelo.
- **Custos aceitos.** As funções não oferecem composição livre de métricas, que o MetricFlow daria. O ETL reverso cria duas tabelas na origem fora do insert-only e exige que o técnico tenha acesso ao banco ou ao comando. O assistente do painel depende da cota gratuita do Gemini, dividida entre todos os visitantes.
- **Alternativas consideradas.** MetricFlow, prototipado e medido; CSV agendado e leitura direta da Gold pela origem, para o ETL reverso; incluir o INSE no estrato da comparação, medido e descartado pelos motivos da seção 1.

Documentação das decisões:

- ADR 0001 — esquema insert-only na origem (aceito).
- ADR 0003 — tabelas Delta sobre Parquet zstd nos destinos analíticos (aceito).
- ADR 0004 — ingestão em lote e CDC (aceito).
- ADR 0005 — dbt nas transformações da Gold (aceito).
- **ADR 0006 — camada semântica em funções PostgreSQL e ETL reverso que empurra a fila (aceito).**
- Registros complementares: ADR 0002 (TLS do INEP), ADR 0007 (telemetria e fila de erros do CDC) e ADR 0008 (fonte única de eventos), todos aceitos.
- A [revisão dos gatilhos](adr/revisao-de-gatilhos.md) relê os 28 gatilhos dos sete ADRs contra o que foi medido.
- Documentos técnicos: [Métricas](metricas.md), [Assistente](assistente.md), [ETL reverso](etl-reverso.md), [Controle de acesso](controle-de-acesso.md), [LGPD](lgpd.md), [Catálogo e linhagem](linhagem.md) e [Estrutura do código](estrutura-do-codigo.md).

## 4. Pipeline de dados — versão E4

### Diagrama

```text
Censo Escolar ──► Silver (Parquet) ───────────────┐
                                                  │
ENEM 2024 ──► Silver (Parquet, agregado por escola)┤
                                                  ▼
PostgreSQL (vistorias) ──► CDC + janelas ──► eventos_vistoria (Delta, fonte canônica)
                                                  │
                                                  ▼
                       dbt: staging → intermediate → marts e marts/gestao (schema gold)
                                                  │
                                                  ▼
                       Publicação do catálogo de métricas (schema metricas)
                                                  │
        ┌──────────────────┬──────────────────────┼──────────────────────┐
        ▼                  ▼                      ▼                      ▼
  Painel (Pages)    Consulta do analista    Assistente (perguntar)   ETL reverso
  + assistente      (consultar-metrica,                               │
  do painel         SQL)                                              ▼
                                               fila de vistorias na origem (RLS por UF)

Dagster: agenda, ordem de dependência, retry e backfill sobre todo o fluxo
```

O painel lê as tabelas de consumo de `marts/gestao`, e um teste confere que elas dão os mesmos números da camada semântica.

### Etapas

| Etapa | O que faz | Ferramenta / script |
|---|---|---|
| Ingestão, CDC e transformação | Igual à E3: Censo e ENEM na Silver, eventos na fonte canônica, Gold pelo dbt | `src/eduinfra/ingestao/`, `cdc/`, `transformacao/` |
| Tabelas de consumo | Média por recorte, comparação com e sem item ajustada, perfil das faixas, situação dos itens e cobertura, prontas para o painel | `transformacao/models/marts/gestao` |
| Catálogo de métricas | Seis métricas com fórmula, filtros, supressão, dono e histórico de versões | `metricas/` |
| Camada semântica | Publica as métricas ativas como funções e as lê por Python, CLI e SQL | `src/eduinfra/semantica/`, `publicar-metricas`, `consultar-metrica` |
| Painel | HTML estático com os números da Gold, a versão de cada métrica no rodapé e a lista das escolas das faixas em CSV | `src/eduinfra/consumo/painel.py` |
| Assistente na CLI | Transforma a pergunta numa métrica e nos filtros, por regras ou pelo Claude, e responde com a camada semântica | `src/eduinfra/assistente/`, `perguntar` |
| Assistente no painel | O Gemini escolhe a consulta e os filtros; a página calcula a resposta com as tabelas embutidas | `proxy-assistente/` (Cloudflare Worker) |
| ETL reverso | Grava a fila de `prioridade_vistoria` na origem e a mostra ao técnico da UF | `src/eduinfra/etl_reverso/`, `publicar-fila-vistoria`, `proximas-vistorias` |
| Controle de acesso | Nove papéis de privilégio mínimo, RLS por UF e superusuário só na migração | `alembic/versions/0010_controle_de_acesso.py`, `src/eduinfra/seguranca/` |
| LGPD | Anonimiza o técnico sem perder o histórico das vistorias | `anonimizar-tecnico` |
| Catálogo e linhagem | Caminho de cada coluna da fonte ao consumidor, com o catálogo do dbt no site | `docs/linhagem.md`, exposures do dbt |
| Orquestração | `publicar_metricas` depois do dbt e `publicar_fila_vistoria` depois dos testes da Gold | `src/eduinfra/orquestrador.py` (Dagster) |

### Garantias demonstradas

- **Mesmo número no painel e na camada semântica.** `tests/consumo/test_consumo_duplo.py` compara, no mesmo banco, até 40 recortes da média, 90 da diferença com e sem item (com a margem e a parte comparável), 10 do perfil das faixas, a cobertura e as versões do rodapé. O CI roda esse teste com a Gold nacional.
- **Painel conferido com os dados reais.** A [conferência](evidencias/issue-100/conferencia-painel.md) recalculou na Gold, por consultas independentes, os números do painel gerado no CI de 05/12/2026.
- **Interpretação conferida.** O conjunto de teste do assistente tem 12 perguntas com métrica e filtros esperados, 9 que devem ser recusadas e 4 que pedem esclarecimento. O modelo foi testado contra a API com 14 perguntas que as regras não cobrem ([evidências](evidencias/issue-92/README.md)). O assistente do painel é testado no CI com o Gemini de verdade.
- **Acesso mínimo.** `demonstrar-acesso` mostra leitura permitida, escrita negada, recorte de linha por UF e coluna pessoal negada, 4 de 4 casos ([saída](evidencias/controle-de-acesso/saida.txt)). Nenhum papel de serviço é superusuário nem tem `BYPASSRLS`.
- **Anonimização.** O técnico anonimizado perde nome e matrícula, e as vistorias dele continuam contáveis ([saída](evidencias/lgpd/anonimizacao.txt)).
- **ETL reverso idempotente e resistente a falha.** Na [demonstração](evidencias/etl-reverso/demonstracao.txt), com dados sintéticos, a segunda publicação não gravou nada; com o banco parado, as novas tentativas deixaram um lote só; o técnico do DF viu só as escolas do DF, e a escola visitada saiu da fila. Com a Gold nacional, o CI publica duas vezes, confere que a segunda não grava e lista a fila do DF no artefato `etl-reverso-gold-real`.
- **CI mais rápido sem perder a validação nacional.** O cache das fontes levou o job do site de 974 s para 329 s, uma execução por cenário, sem tirar a construção nem os testes da Gold real ([medição](evidencias/ci-cache-fontes/README.md)).

### Execução

Construção completa da Gold (Censo, ENEM, eventos, dbt e testes):

```bash
cp .env.example .env
docker compose --profile admin run --rm migracao
docker compose up --build
docker compose run --build --rm transformacao
```

Camada semântica, assistente e ETL reverso:

```bash
docker compose run --rm carga publicar-metricas
docker compose run --rm carga consultar-metrica --metrica diferenca_media_com_sem_item --filtros '{"ano":2024,"item":"biblioteca"}'
docker compose run --rm carga perguntar --pergunta "Qual a diferença de nota entre escolas com e sem biblioteca em 2024?"
docker compose run --rm carga publicar-fila-vistoria
docker compose run --rm -e DATABASE_URL="postgresql://eduinfra_tecnico_df:<senha do .env>@banco:5432/eduinfra" carga proximas-vistorias
```

Governança:

```bash
docker compose run --rm carga demonstrar-acesso
docker compose --profile admin run --rm migracao anonimizar-tecnico --matricula T-0042
```

Painel:

```bash
docker compose --profile analitico run --no-deps --rm -v "$PWD/docs:/app/docs" painel
```

Painel publicado: <https://daviegito.github.io/bd2_2026_2_eduinfra/painel.html>

### Status atual

A E4 entrega o catálogo de métricas versionado, a camada semântica em PostgreSQL, o painel conferido contra a camada semântica e contra a Gold nacional, o assistente em linguagem natural na CLI e no painel, o ETL reverso da fila de vistorias, o controle de acesso por papéis e UF, a análise LGPD com anonimização, o catálogo e a linhagem dos dados e o portfólio de ADRs aceito.

Limitações e pendências desta entrega:

- Os resultados são associações, não efeitos causais. O INSE não controla as comparações, a comparação não é feita dentro do mesmo município e a pergunta sobre melhoria entre vistorias continua sem resposta.
- 14,4% das escolas do ENEM, as de menos de dez participantes, não podem ser ligadas ao Censo por terem o código mascarado.
- A [revisão dos gatilhos](adr/revisao-de-gatilhos.md) registra três gatilhos disparados e nove não medidos. Ficam com a Squad: decidir o destino da tabela `warehouse/vistoria_item`, que é gravada sem consumidor na Gold (ADR 0003); registrar no ADR 0004 que o atraso do slot passou de 100 MB durante a construção nacional da Gold; e reescrever o gatilho do aplicativo no ADR 0001.
- As medições da camada semântica e do ETL reverso usaram dados sintéticos (6.000 e 5.000 escolas). A concorrência e a carga nacional da camada semântica não foram medidas.
- O painel ainda lê as tabelas de consumo da Gold, e não a camada semântica. O teste de consumo duplo confere que os números são iguais, mas a fórmula existe nos dois lugares.
- A análise LGPD parte da premissa de que a secretaria estadual é a controladora. Essa premissa não foi confirmada por quem responde pelos dados.
- O assistente do painel usa o plano gratuito do Gemini: o Google pode usar as perguntas para melhorar os produtos dele, e a cota (500 pedidos por dia no modelo principal) é dividida entre todos os visitantes.
- Não há registro de uma execução completa disparada pela agenda do Dagster a partir de um clone limpo. Retry e backfill foram exercitados com amostra sintética.
- As medições são específicas dos experimentos registrados, não garantias gerais de desempenho.

Esta é a última entrega da disciplina. A integração do INSE, do IBGE e da busca por similaridade (RAG) fica como trabalho futuro.
