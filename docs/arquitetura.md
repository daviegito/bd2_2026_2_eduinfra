# Arquitetura

A plataforma integra o Censo Escolar e o ENEM de 2024 para analisar associações
entre infraestrutura e desempenho. A arquitetura entregue na **E4** preserva a
origem e os eventos, constrói a Gold e disponibiliza os resultados por painel,
camada semântica, assistentes e ETL reverso.

## Fluxo implementado

<div class="diagram-scroll" markdown="1">

```mermaid
flowchart LR
    INEP["INEP<br/>Censo e ENEM 2024"] --> BRONZE["Bronze<br/>ZIP e CSV originais"]
    BRONZE --> LOTE["Ingestão em lote<br/>validação e manifesto"]
    LOTE -->|Censo| OLTP[("Origem PostgreSQL<br/>escolas e vistorias insert-only")]
    LOTE --> SILVER["Silver<br/>Parquet com zstd"]
    OLTP --> CDC["CDC pelo WAL<br/>consumidor contínuo"]
    OLTP --> JANELAS["Reconciliação de atrasados<br/>janelas mensais"]
    LOTE -->|linha de base do Censo| EVENTOS["Delta<br/>eventos_vistoria"]
    CDC --> EVENTOS
    JANELAS --> EVENTOS
    SILVER --> DBT["dbt<br/>modelagem e testes"]
    EVENTOS --> DBT
    DBT --> GOLD[("Gold PostgreSQL<br/>dimensões, fatos e tabelas de consumo")]
    GOLD --> SEM["Camada semântica<br/>funções PostgreSQL e catálogo YAML"]
    GOLD --> PAINEL["Painel HTML<br/>publicado no GitHub Pages"]
    SEM --> CLI["Analista e assistente CLI"]
    SEM --> REVERSO["ETL reverso<br/>prioridade de vistoria"]
    REVERSO --> FILA[("Origem PostgreSQL<br/>lotes e fila de prioridade")]
    FILA --> TECNICO["Técnico<br/>consulta da própria UF"]
```

</div>

*Deslize o diagrama horizontalmente para ver o fluxo completo.*

A Bronze preserva os arquivos recebidos; a Silver contém os dados validados e
padronizados; a Gold organiza os dados para análise. A carga do Censo alimenta
a origem e a Silver. O ENEM é agregado por escola na Silver e integrado na Gold,
sem carregar resultados de participantes no banco transacional.

Os eventos de vistoria têm uma fonte canônica: `warehouse/eventos_vistoria`,
em Delta. Linha de base, CDC e janelas de atrasados convergem pela chave
`(vistoria_id, item_codigo)`. A Gold lê essa fonte para os eventos e também
os dados da Silver do Censo e do ENEM. Ver [ADR 0008](adr/0008-fonte-canonica-de-eventos.md).

Os campos, as chaves e o significado de cada registro estão no
[dicionário de dados](dicionario-de-dados.md).

## Componentes e responsabilidades

| Componente | Responsabilidade | Tecnologia ou formato |
| --- | --- | --- |
| Origem transacional | Cadastro e histórico de vistorias; novas observações acrescentam eventos | PostgreSQL 16; `vistoria` e `vistoria_item` insert-only |
| Bronze e manifesto | Preservar arquivos e identificar cargas concluídas por fonte, ano e hash | ZIP/CSV; SHA-256 e `ingestao_execucao` |
| Silver | Validar, padronizar e agregar o ENEM por escola | Python; Parquet com zstd |
| Destinos analíticos | Registrar eventos, telemetria e fila de erros; permitir reprocessamento | Delta Lake em volume Docker |
| Consulta e processamento | Ler arquivos analíticos e preparar dados para transformação/consumo | DuckDB; não é o armazenamento do lake |
| Transformação e Gold | Modelar dimensões, fatos, histórico SCD Tipo 2 e tabelas de gestão | dbt e PostgreSQL |
| Camada semântica | Publicar fórmulas, filtros, versões e regras de supressão das métricas | YAML; funções no schema `metricas`; interface Python/CLI |
| Painel | Gerar gráficos, conferências e respostas sobre um retrato da Gold | Python/Plotly e JavaScript; HTML no GitHub Pages |
| Assistente CLI | Interpretar perguntas e consultar métricas permitidas | Regras locais; Claude opcional; `semantica.consultar` |
| Assistente do painel | Interpretar a pergunta e responder com tabelas embutidas no HTML | Cloudflare Workers, Gemini e `EduInfra.responder` |
| ETL reverso | Publicar a fila de prioridade na origem, com recibo e repetição idempotente | Python; tabelas e views PostgreSQL |
| Orquestração | Encadear carga, transformação, métricas, auditoria e publicação da fila | Dagster; agenda padrão às 3h, horário de Brasília |

Origem, Gold e métricas compartilham o serviço PostgreSQL do Compose, com
schemas e papéis de acesso distintos. As tabelas de fila ficam separadas das
tabelas insert-only: publicar uma prioridade não altera o histórico das vistorias.
O [controle de acesso](controle-de-acesso.md) documenta os privilégios e a
[análise LGPD](lgpd.md) identifica os dados pessoais e os limites de tratamento.

## Consumo e assistentes: dois caminhos

```mermaid
flowchart TB
    PERGUNTA["Pergunta na CLI"] --> REGRAS["Regras locais<br/>Claude opcional para interpretação"]
    REGRAS --> VALIDAR["Conferir métrica ativa e filtros"]
    VALIDAR --> SEM["semantica.consultar<br/>funções PostgreSQL sobre a Gold"]
    SEM --> RESPOSTA["Resposta montada pelo código"]
    VISITANTE["Pergunta no painel"] --> WORKER["Proxy Cloudflare Workers<br/>chave guardada no servidor"]
    WORKER --> GEMINI["Gemini<br/>seleção de consulta e filtros"]
    GEMINI --> WORKER
    WORKER --> JS["EduInfra.responder<br/>validação no navegador"]
    DADOS["Tabelas da Gold<br/>embutidas no HTML"] --> JS
    JS --> TEXTO["Resposta com recorte,<br/>fonte e data da Gold"]
```

Na CLI, as regras funcionam sem uma API externa; o Claude é opcional para
interpretar perguntas não cobertas por elas. O modelo não recebe os dados da
Gold nem produz SQL livre. O código valida a interpretação e monta a resposta
com o resultado da camada semântica.

No Pages, o navegador não abre uma conexão ao PostgreSQL. O painel já contém
as tabelas de consumo da Gold. O proxy envia ao Gemini a pergunta e o esquema
das consultas permitidas, sem os números da Gold. O navegador valida a saída
e calcula a resposta sobre os dados embutidos. O recurso depende de proxy e
URL configurados; os gráficos continuam disponíveis sem ele.

**O painel e seu assistente não consultam a camada semântica em tempo de uso.**
O catálogo orienta as definições e testes de consumo duplo conferem resultados
com a Gold. Isso não representa uma migração integral do painel para as funções
semânticas. Detalhes: [métricas](metricas.md), [assistente](assistente.md) e
[catálogo e linhagem](linhagem.md).

## Orquestração e retorno à operação

O CDC é um serviço contínuo. O pipeline do Dagster tem agenda diária padrão
às 3h (`America/Sao_Paulo`), configurável. Após preparar as entradas e construir
a Gold, publica as métricas, executa a auditoria e só então publica a fila de
vistorias. A medição de frescor depende da construção da Gold.

O ETL reverso consulta `prioridade_vistoria`, ativa na versão 1.0.0, e grava
um lote com versão e impressão do resultado. Repetir o mesmo resultado vigente
não cria um novo lote. Os técnicos consultam a fila da própria UF, e uma nova
vistoria presencial retira a escola da lista de próximas visitas conforme a
regra da view. Ver [ETL reverso](etl-reverso.md) e [orquestração](orquestracao.md).

A geração e a publicação do site são feitas pelo workflow de documentação;
o HTML publicado é um retrato da Gold construída naquela execução, não uma
consulta ao banco em tempo real.

## O que permanece previsto

INSE e IBGE não estão integrados como fontes da Gold. O INSE foi avaliado em
bancada, com limites documentados no [modelo analítico](modelo-analitico.md).
Assistente RAG com busca em documentos, embeddings, banco vetorial e cache Redis
permanecem fora do fluxo entregue. O assistente atual consulta dados estruturados;
a imagem PostgreSQL com pgvector não comprova uso de busca vetorial.

As comparações são associações e não demonstram efeito causal. Os testes e a
supressão de grupos pequenos não eliminam os limites de cobertura das fontes.

## Garantias dos caminhos de ingestão e transformação { #caminhos-implementados-na-e2-e-na-e3 }

| Caminho | Entrada | Destino | Garantia e limite |
| --- | --- | --- | --- |
| Lote do Censo | Arquivo anual identificado por SHA-256 | Origem PostgreSQL e Silver em Parquet | Reexecução idempotente; publicação dos arquivos ocorre após o commit no banco |
| Lote do ENEM (E3) | `RESULTADOS_AAAA.csv` identificado por SHA-256 | `silver/enem/ano=AAAA/`, em Parquet, agregado por escola | Mesmo manifesto, com `fonte = 'enem'`; não grava no OLTP; junção com o Censo [medida](enem.md) |
| CDC | Inserções em `vistoria` e `vistoria_item` | `warehouse/eventos_vistoria`, em Delta (fonte canônica); `warehouse/fila_de_erros_cdc` e `warehouse/telemetria_cdc` para o que não converte e para a [medição](metricas-cdc.md) | Confirma o LSN após gravar; reentrega com efeito idempotente; linha que não converte vai para a fila e não para o fluxo |
| Publicação analítica | Tabelas Parquet da Silver | `warehouse/vistoria_item`, em Delta | Substitui os dados do ano; não recebe automaticamente os eventos do CDC |
| Janelas mensais | Vistorias da origem, pela marca d'água | `warehouse/eventos_vistoria`, a mesma fonte do CDC | Reconcilia o mês de ocorrência com a origem pelo mesmo merge do CDC; registra reaberturas ([dado atrasado](dado-atrasado.md)) |
| Transformação (E3) | `warehouse/eventos_vistoria`, numa versão | `fonte.eventos_vistoria` e schema `gold`, no PostgreSQL | Copia e confere a fonte com a origem na transação da Gold; recusa evento que a origem não tem |

Os caminhos são relativos ao diretório de dados, montado como `/dados` nos
contêineres. As [limitações da ingestão](adr/0004-ingestao.md) fazem parte da
arquitetura: não há commit conjunto entre PostgreSQL e arquivos. A Gold enxerga o
que já chegou à fonte canônica; o que ainda está só na origem aparece como
pendente no [frescor](frescor-e-sla.md).
