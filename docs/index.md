# EduInfra AI

**Infraestrutura escolar e desempenho no ENEM**

Uma escola com biblioteca, laboratório de ciências ou acesso à internet
apresenta desempenho diferente no ENEM? O EduInfra AI cruza dados do
**Censo Escolar e do ENEM de 2024** para investigar essas relações e apoiar
gestores na identificação de necessidades de infraestrutura.

Projeto de Sistemas de Banco de Dados 2 — UnB/FCTE, 2026/2.

!!! question "Nossa pergunta de gestão"

    **Como a infraestrutura das escolas se relaciona com o desempenho dos estudantes no ENEM?**

## Um exemplo do que investigamos

Comparamos o desempenho de escolas **com e sem biblioteca**, considerando
escolas da mesma rede de ensino, UF e localização urbana ou rural. O painel
apresenta a diferença observada, a quantidade de escolas comparáveis e a
margem de erro.

**Essa comparação mostra uma associação. Ela não prova que construir uma
biblioteca, por si só, aumenta a nota no ENEM.**

## Para quem e para quê?

- **Gestores educacionais:** identificar carências e explorar indicadores
  para apoiar o planejamento.
- **Pesquisadores:** consultar relações entre infraestrutura e desempenho,
  com definições e limitações documentadas.
- **Equipes de vistoria:** consultar a fila de escolas priorizadas pela regra
  do projeto.

[Explorar o painel](painel.html){ .md-button .md-button--primary }
[Entender a arquitetura](arquitetura.md){ .md-button }
[Consultar o dicionário de dados](dicionario-de-dados.md){ .md-button }

## O que construímos — Entrega 4 { #estado-atual-e4 }

| Implementado | Fica para depois da disciplina |
| --- | --- |
| Origem PostgreSQL com vistorias insert-only | Integração do INSE e do IBGE |
| Carga do Censo com manifesto e reexecução idempotente | Assistente RAG e busca vetorial |
| Captura de novas vistorias pelo CDC | Cache |
| Parquet, tabelas Delta e consultas DuckDB | |
| Fonte única de eventos ([ADR 0008](adr/0008-fonte-canonica-de-eventos.md)) | |
| ENEM 2024 na Silver e no fato de desempenho da Gold | |
| Gold transformada pelo dbt, com testes de dados e frescor | |
| [Catálogo de métricas](metricas.md) e camada semântica no PostgreSQL | |
| [Painel](painel.html) e [assistente](assistente.md) em linguagem natural | |
| [ETL reverso](etl-reverso.md) da fila de vistorias | |
| [Controle de acesso](controle-de-acesso.md), [LGPD](lgpd.md) e [linhagem](linhagem.md) | |

O que a E4 entregou, as decisões e o que ficou pendente estão nas
[Release Notes 4](release-notes-4.md). Os ADRs 0001 a 0008 estão **aceitos**, e a
[revisão dos gatilhos](adr/revisao-de-gatilhos.md) relê cada um contra o que foi
medido. O diário de bordo vai até a Semana 16, com a retrospectiva do ciclo de vida.

## Explore a documentação

<div class="grid cards" markdown="1">

- **Entenda o projeto**

    [Arquitetura](arquitetura.md) e [modelo da origem](modelo-origem.md):
    o caminho dos dados e as responsabilidades de cada componente.

- **Execute e demonstre**

    [Guia de execução](execucao.md) e [testes](testes.md):
    preparação do ambiente, comandos e verificações.

- **Confira as evidências**

    [CDC](cdc-e-semantica-de-entrega.md), [compressão](serializacao-compressao.md),
    [dados atrasados](dado-atrasado.md), [camada analítica](camada-analitica.md),
    [métricas](metricas.md) e [ETL reverso](etl-reverso.md).

- **Acompanhe as decisões**

    [ADRs](adr/README.md), [fontes, equipe e entregas](projeto.md)
    e [diário de bordo](diario/diario-de-bordo.md).

</div>
