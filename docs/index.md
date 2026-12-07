# EduInfra AI

Infraestrutura escolar e desempenho educacional — projeto de Sistemas de
Banco de Dados 2, UnB/FCTE, 2026/2.

**Pergunta de gestão:** como a infraestrutura das escolas se relaciona com o
desempenho dos estudantes no ENEM?

O projeto combina um histórico de vistorias escolares com uma camada analítica.
Gestores e pesquisadores exploram esses dados pelo [painel](painel.html) e por um
assistente em linguagem natural, e o sistema de vistorias recebe de volta a fila
das escolas a visitar primeiro.

## Estado atual — E4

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
