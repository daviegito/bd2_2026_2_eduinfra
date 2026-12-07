# Diário de bordo — Squad EduInfra

Registro semanal curto: medido, surpreendeu, decidido e pendências, com uma entrada por semana. É insumo das
retrospectivas e da defesa final, e é a evidência que sustenta o componente de
processo da avaliação de Entrega.

## Semana 1 — Formação da Squad (11–17/08)

**O que foi medido**

Nada técnico ainda. Único número relevante: o grupo abriu com 4 pessoas (Davi, Marcos Vinícius,
Pedro Vargas, Pedro T.), com o plano do WhatsApp permitindo até 6–7
integrantes.

**O que surpreendeu**

Não existia ainda um grupo da turma inteira para tirar dúvidas — a Squad
precisou se organizar sem esse canal nas primeiras semanas.

**O que foi decidido**

Grupo criado e renomeado para "Squad - BD2". Decidido aguardar novos membros
via link de convite, em vez de recrutar ativamente.

**Pendências para a Semana seguinte**

- [x] Ver se mais alguém entra pelo link antes de fechar os 4 membros iniciais

## Semana 2 — Primeiras ideias de domínio (18–24/08)

**O que foi medido**

Nada técnico. A Squad cresceu de 4 para 7 nomes candidatos após divulgar o
link numa planilha compartilhada entre grupos da disciplina.

**O que surpreendeu**

Duas ideias de domínio surgiram quase ao mesmo tempo, por caminhos
independentes: uma pensada pelo Pedro Vargas (estágio × tempo de formação) e
outra sugerida por um assistente de IA a pedido do Marcos (explorador de
trajetórias acadêmicas). A entrada de 3 pessoas novas na Squad via planilha
também não fazia parte do plano original de composição do grupo.

**O que foi decidido**

Nenhuma decisão de domínio fechada ainda — as duas ideias ficaram em aberto
para amadurecer na Semana seguinte, junto com a decisão de como abordar os 3
novos nomes da planilha.

**Pendências para a Semana seguinte**

- [ ] Decidir se e como convidar os 3 nomes que apareceram na planilha
- [ ] Amadurecer as duas ideias de domínio

## Semana 3 — Domínio escolhido: ENEM × Infraestrutura Escolar (25–31/08)

**O que foi medido**

Nenhuma métrica de dado ainda — a Squad estava na fase de definição de
domínio, não de implementação.

**O que surpreendeu**

Um texto de proposta para o domínio ENEM × Infraestrutura trouxe uma
afirmação não verificada — de que o INEP teria tornado "impossível"
relacionar as duas bases do ENEM 2025 por proteção de dados. A Squad discutiu
e concluiu que provavelmente se tratava de uma alucinação do modelo de IA
usado para auxiliar na redação da proposta, e decidiu não assumir essa
premissa sem confirmação (ver `AI-USAGE.md`, entrada de 25/08).

**O que foi decidido**

Gabriel, Artur e Lucas entraram na Squad via planilha. Em enquete, o domínio
ENEM × Infraestrutura Escolar venceu o de trajetórias acadêmicas por 5 votos a
0. Planilha de acompanhamento da disciplina preenchida com a escolha.

**Pendências para a Semana seguinte**

- [x] Confirmar se a afirmação sobre a impossibilidade de relacionar as bases
      do ENEM 2025 procede, antes de assumi-la como restrição real do projeto
      *(confirmada em 28/09: procede. O Leia-me do ENEM 2025 diz que os
      arquivos de participantes e de resultados "não possuem chave de ligação
      em comum". Ver `AI-USAGE.md`, entrada de 25/08.)*
- [ ] Entender o que a professora espera do formato final da entrega (não
      ficou claro se o projeto vira uma "plataforma")

## Semana 4 — Organização de ferramentas (01–07/09)

**O que foi medido**

Nada técnico. A Squad organizou a logística: o When2Meet respondido pelo
grupo apontou terça-feira a partir das 21h como horário comum a todos.

**O que surpreendeu**

O primeiro Encontro previsto para a Semana seguinte (07/09) era feriado, algo
que só foi percebido a tempo graças ao aviso do Gabriel.

**O que foi decidido**

Discord da Squad criado. Planilha de acompanhamento consolidada com uma cópia
por pessoa e uma versão final. Prazo para todos preencherem sua cópia fixado
em terça, 09/09, por enquete, com votação unânime contra a alternativa de
sexta 11/09.

**Pendências para a Semana seguinte**

- [ ] Cada integrante preencher sua cópia da planilha até 09/09
- [ ] Marcar a primeira reunião da Squad pelo When2Meet

## Semana 5 — Primeira reunião, repositório e primeiro obstáculo de dados (08–14/09)

**O que foi medido**

Nenhuma métrica do banco ainda, mas surgiu o primeiro obstáculo real de
dados: o pacote do ENEM 2025 baixado trazia apenas `Participantes.csv` e
`Itens_Prova.csv`, sem base de resultados — identificado pelo Lucas em 07/09
e ainda sem solução em 08/09.

**O que surpreendeu**

O primeiro contato com o material de apoio da disciplina já expôs uma
fragilidade de acesso: parte do grupo não conseguiu abrir o PDF de Object
Storages disponibilizado pelo professor, e o arquivo só circulou depois de
passar por mais de um aplicativo até chegar a todos. É o mesmo tipo de
obstáculo de acesso a dado público que o domínio escolhido pela Squad se
propõe a investigar, só que, desta vez, na própria disciplina. A logística
de reunião também exigiu ajuste de última hora: dois When2Meets
independentes, um da Squad e outro de outra disciplina cursada por parte do
grupo, apontaram o mesmo horário, e o conflito só foi resolvido na própria
noite da reunião.

**O que foi decidido**

Repositório GitHub do projeto criado (`bd2_2026_2_eduinfra`), com branches
`develop` e `e1`. Todos os nicks do GitHub coletados e adicionados como
colaboradores. Página da Entrega 1 (`/projeto/e1/`) localizada — vale 10% da
nota, prazo original 22/09. Decidido continuar com o ENEM 2024 como base
provisória, já que o 2025 não tem resultados disponíveis.

**Pendências para a Semana seguinte**

- [ ] Resolver o acesso ao material de Object Storage para quem ainda não
      conseguiu
- [ ] Confirmar se dá para usar o ENEM 2024 sem prejuízo do projeto

## Semana 6 — Validação do domínio e mudança de prazo (15–21/09)

**O que foi medido**

Nenhuma métrica de dado ainda.

**O que surpreendeu**

O receio da Semana anterior — ter que trocar de base por causa da série
interrompida do ENEM — se dissolveu ao reler o material da disciplina:
descontinuidade e inconsistência de dado público é o objeto da matéria, não
um obstáculo a ser evitado. "Série interrompida" era exatamente a situação da
Squad.

**O que foi decidido**

Mantida a base do ENEM/Censo Escolar, sem trocar de domínio. Prazo da E1
adiado de 22/09 para 28/09 pela professora, repassado pelo Davi no Discord.
Pedro Vargas consolidou as planilhas individuais da Squad em uma só. Da fala
da professora em sala, Artur trouxe três direcionamentos: não usar
orquestrador do tipo Airflow neste projeto específico, definir a arquitetura
antes de avançar, e considerar GitHub Pages como alternativa ao Power BI para
disponibilização — detalhe que ninguém conseguiu esclarecer melhor depois.

**Pendências para a Semana seguinte**

- [ ] Definir a arquitetura da E1 (origem transacional) a partir do que foi
      discutido em sala
- [ ] Esclarecer com a professora ou monitoria o que ela quis dizer com
      GitHub Pages no lugar de Power BI

## Semana 7 — Implementação da origem transacional (22–28/09)

**O que foi medido**

Execução do comando `caracterizar` a partir de um clone limpo, em 26/09/2026:

| Tabela | Linhas |
| --- | ---: |
| `municipio` | 5.570 |
| `escola` | 181.065 |
| `item_infraestrutura` | 17 |
| `tecnico` | 1 |
| `vistoria` | 181.065 |
| `vistoria_item` | 3.078.105 |

Banco ocupando 445 MB (369 MB apenas em `vistoria_item`). Leitura do estado
atual de uma escola medida em menos de 1 ms com estatísticas atualizadas;
escrita esperada estimada em ~500 vistorias/dia, ainda não medida em
produção.

**O que surpreendeu**

Dois pontos não estavam previstos no planejamento inicial da E1. Primeiro, a
cadeia de certificados TLS do INEP se mostrou incompleta, o que impedia o
download direto dos microdados até ser resolvido — episódio registrado no
ADR 0002, e que exigiu completar a cadeia via AIA em vez da alternativa mais
simples de desabilitar a verificação de certificado. Segundo, o custo de
armazenamento da modelagem insert-only escolhida no ADR 0001 se revelou maior
do que o antecipado: a tabela de itens de vistoria já responde por cerca de
83% do tamanho do banco populado, e cresce em torno de 3 milhões de linhas a
cada novo ciclo de carga — um custo que a Squad decidiu pagar conscientemente
em troca de nunca perder o histórico de uma escola.

**O que foi decidido**

Modelagem da origem definida como insert-only (vistoria e vistoria_item nunca
sofrem UPDATE/DELETE, apenas INSERT), registrada no
[ADR 0001](../adr/0001-modelagem-insert-only-do-sistema-de-origem.md). Decisão
de completar a cadeia TLS do INEP via AIA em vez de relaxar a verificação de
certificado, registrada no
[ADR 0002](../adr/0002-cadeia-tls-incompleta-do-inep.md). Esquema versionado
em 4 migrações Alembic, carga automatizada e idempotente via Docker Compose.

**Pendências para a Semana seguinte**

- [ ] Mergear a PR que adequa o ADR 0001 ao template da disciplina e adiciona
      o índice de ADRs
- [ ] Definir o plano de ingestão para a E2 (Semana 10)

## Semana 8 — Apresentação e feedback (29–05/10)

**O que foi medido**

Nenhuma métrica de dado ainda.

**O que surpreendeu**

Para a apresentação, não sabíamos qual formato seria o melhor para apresentar e nos impressionamos que muitos dos grupos tinham criado GitPages para isso. Aproveitamos a ideia e acabamos criando um para o nosso projeto também.

**O que foi decidido**

Quem iria apresentar o quê na apresentação; o formato dos slides - se PowerPoint ou GitPages;

**Pendências para a Semana seguinte**

- [ ] Consolidar o feedback recebido em issues do GitHub
- [ ] Quem iria fazer o quê no pós-feedback

## Semana 9 — Pós-feedback (06–13/10)

**O que foi medido**

O desenvolvimento mostrou que as principais decisões do banco analítico foram orientadas por medições reais, e não apenas por preferência técnica. A escolha de Parquet com zstd reduziu drasticamente o armazenamento sem penalizar leitura; a partição por ano e UF acelerou consultas filtradas; e o CDC via slot lógico garantiu rastreabilidade e tolerância a falhas, ainda que com custo maior que a recarga incremental no volume testado.

**O que surpreendeu**

Compressão pode reduzir muito o armazenamento sem afetar sensivelmente o tempo de consulta; Dado atrasado pode ser tratado por reprocessamento idempotente, em vez de descarte; Uma alteração pequena no WAL lógico pode ser a base indispensável de todo o fluxo de CDC; CDC não é automaticamente mais rápido que recarga incremental; seu benefício está na captura confiável de mudanças; Muitas gravações pequenas fragmentam a tabela e pioram consultas, mas a compactação corrige isso rapidamente.

**O que foi decidido**

As decisões técnicas convergiram para um pipeline analítico baseado em PostgreSQL como origem, Parquet zstd na Silver, Delta Lake particionado por ano e UF na camada analítica e CDC por slot lógico para captura de mudanças.

Essas escolhas privilegiaram três critérios: reduzir armazenamento sem prejudicar consulta, garantir reprocessamento idempotente diante de dados atrasados e assegurar entrega controlada dos eventos mesmo após falhas do consumidor.

**Pendências para a Semana seguinte**

- [ ] Revisar documentação
- [ ] Resolver pendências
- [ ] Elaborar funcionalidades para a E2

## Semana 10 — Revisão da ingestão e ADR 0004 (14–21/10)

**O que foi medido**

Nenhum benchmark novo. O que se mediu nesta Semana foi o comportamento sob
falha da ingestão em lote: a revisão da PR #36 acrescentou 4 testes
(falha durante a troca da Silver, interrupção antes do commit, retorno ao
arquivo anterior A→B→A e queda entre os dois renames). As medições de captura
da Semana 9 foram consolidadas no
[ADR 0004](../adr/0004-ingestao.md): o slot lógico foi mais rápido só com 1
vistoria (19,7 ms contra 72,1 ms) e mais lento com 5.000 vistorias
(4.890,7 ms contra 1.011,0 ms), com contagens idênticas. Latência de ponta a
ponta e p95 seguem sem medição.

**O que surpreendeu**

A revisão da PR encontrou três falhas que os testes originais não pegavam.
A Silver podia ficar com uma mistura de versões, porque era trocada arquivo
a arquivo. Ela também era publicada antes do commit no banco: o bloco
transacional virava um savepoint, e o commit de fato só vinha depois da
publicação. Por fim, um arquivo que voltava a uma versão anterior
era ignorado, porque o hash era comparado com todo o histórico, não só com a
versão vigente. A ingestão "idempotente" estava correta no caminho feliz,
mas não na falha.

**O que foi decidido**

A partição `ano_censo=AAAA` passa a ser trocada inteira, por rename de
diretório, e só depois do commit do banco e do manifesto. A versão vigente
de cada ano é o hash da última execução do manifesto junto com o marcador
`origem.sha256` da Silver. A decisão de combinar lote idempotente e CDC pelo
slot lógico foi registrada no ADR 0004 (status: proposto), escolhida pelo
requisito da E2 e pela captura por ordem de commit, e não por velocidade.
Também foram definidos gatilhos de revisão: atraso do slot acima de 100 MB,
reprocessamento acima de 1 minuto ou 1 GB, e mais de 5% de eventos fora da
tolerância de 7 dias.

**Pendências para a Semana seguinte**

- [ ] Dividir as tarefas da E3 (camada analítica transformada, testada e
      orquestrada, prazo 03/11) entre a Squad
- [ ] Escrever o ADR 0005 (transformação, testes de dados e orquestração,
      issue #6)
- [ ] Escolher a ferramenta de orquestração sem usar Airflow, conforme a
      orientação da professora registrada na Semana 6
- [ ] Unificar os dois caminhos de atraso (Parquet por janelas e CDC em
      Delta) antes de construir a transformação sobre eles
- [ ] Escrever o ADR 0003 (armazenamento analítico em formato aberto), ainda
      "a escrever"


## Proveniência e responsáveis das Semanas 11–16

As entradas das Semanas 11–13 já estavam no diário no commit
[e0857b5](https://github.com/daviegito/bd2_2026_2_eduinfra/commit/e0857b5),
de autoria de Davi do Egito, integrado pelo PR #80 em 11/11 (horário de Brasília).
Essa autoria documental não comprova um rodízio de responsáveis pela execução.

As Semanas 14–16 e a retrospectiva foram consolidadas em **07/12/2026** a partir
de registros datados, não de lembranças nem de novas medições. As datas das
semanas seguem a sequência já adotada neste diário; datas de integração usam
o horário de Brasília. Uma proposta de PR não é tratada como entrega integrada.

| Semanas | Responsabilidade registrada | Base do registro |
| --- | --- | --- |
| 11–13 | Davi do Egito, autor da consolidação anterior; rodízio de execução não documentado | Commit e0857b5 e PR #80 |
| 14–16 | Todos os integrantes da Squad, conforme confirmação de Pedro Vargas nesta consolidação | Histórico de contribuições nos PRs citados e confirmação do solicitante |

A responsabilidade coletiva das Semanas 14–16 é a orientação confirmada para
este registro. **Não há evidência de rodízio individual histórico**. Para concluir a #90,
foi adotada a responsabilidade coletiva confirmada pelo solicitante, em lugar
de reconstruir um rodízio sem registro.
Os resultados anteriores podem ser conferidos no [modelo analítico](../modelo-analitico.md),
nos [ADRs](../adr/0005-ferramenta-de-transformacao.md) e no
[registro de uso de IA](https://github.com/daviegito/bd2_2026_2_eduinfra/blob/main/AI-USAGE.md). Pendências nas entradas representam
o estado ao fim daquela semana, não uma lista atualizada de tarefas abertas.

## Semana 11 — Modelagem dimensional da Gold e SCD Tipo 2 (22–28/10)

**O que foi medido**

* Testes automatizados executados contra PostgreSQL 16 com base sintética no volume do Censo Escolar (181.065 escolas e 3.078.105 itens de vistoria).
* 11 novos testes de unidade e integração validados (totalizando 32 testes cobrindo ingestão, transformação, insert-only e modelo analítico).

**O que surpreendeu**

* Tratar `nao_informado` como estado alterava indevidamente a versão temporal da escola.
* A chave substituta (*surrogate key*) necessitou ser um hash estável de `(co_entidade, data_inicio)` para evitar mutabilidade entre reprocessamentos.

**O que foi decidido**

* Implementação da dimensão de variação lenta (SCD Tipo 2) em `dim_escola` alimentada pelos eventos insert-only.
* Criação de duas tabelas fato de granularidades distintas: `fato_vistoria_item` (no grão atômico por item) e `fato_infra_escola_ano` (no grão anual para consumo analítico).

**Pendências para a Semana seguinte**

* [ ] Implementar telemetria transacional e fila de erros (DLQ) para o CDC (ADR 0007)
* [ ] Desenvolver a medição de frescor da Gold e definir o SLA da camada analítica

---

## Semana 12 — Telemetria CDC, Frescor/SLA da Gold e Seleção da Ferramenta de Transformação (29/10–04/11)

**O que foi medido**

* Telemetria do CDC: latência ponta a ponta mediana de 1,62 s a 1,90 s para eventos recentes e ~4,10 s para eventos atrasados.
* Checksum de integridade validou 3.174.801 linhas idênticas entre origem e Delta Lake sem divergências.
* Medição de frescor da Gold: tempo de reconstrução medido entre 60,3 s e 85,8 s.
* Benchmark ADR 0005: dbt, SQLMesh e opção nula geraram 6 tabelas analíticas idênticas em contagem e hashes.

**O que surpreendeu**

* A decisão de medir a tabela inteira por checksum custou apenas 17,4 s sobre 3,16 milhões de linhas, mostrando-se viável sem amostragem.
* O SLA de frescor da Gold foi definido em 25 horas para cobrir o ciclo diário com folga para uma nova tentativa (*retry*) sem onerar o banco com reconstruções contínuas custosas.

**O que foi decidido**

* Adoção da Opção B no ADR 0007: telemetria por transação e desvio de dados com erro para a `fila_de_erros_cdc` (DLQ) sem parar o consumidor.
* Fixação do SLA de frescor da Gold em 25h, medido a partir da vistoria pendente mais antiga na origem.
* Escolha do **dbt** como ferramenta oficial de transformação analítica (ADR 0005).
* Integração automática da auditoria E3 ao comando `construir-gold`.

**Pendências para a Semana seguinte**

* [ ] Ingerir dados do ENEM 2024 e realizar o cruzamento por código INEP com o Censo Escolar
* [ ] Definir a fonte única de eventos analíticos (ADR 0008)
* [ ] Implementar mecanismo de recuperação e tratamento da fila de erros do CDC

---

## Semana 13 — Fonte Única de Eventos, Validação de Datas, Recuperação do CDC e Painel E4 (05–11/11)

**O que foi medido**

* Ingestão do ENEM 2024: 29.400 escolas no arquivo do ENEM, alcançando 25.179 escolas no fato analítico conjunto (cobertura de 85,6%) e 4.221 escolas auditadas sem junção.
* Medição de recuperação do CDC (Issue #58): recuperação seletiva por chave leu apenas 17 itens (mediana de 1,319 s) contra 3.080.009 eventos na releitura completa (mediana de 2,847 s).
* Auditoria e testes de integração: 360 testes passando na suíte completa sem skips, 39 verificações dbt (`PASS=39`) e 6 verificações nativas da auditoria Gold E3.

**O que surpreendeu**

* A recuperação por chave no CDC utilizou busca por índice primário (`Index Scan`), eliminando a necessidade de varredura completa da tabela e reduzindo o tempo de processamento pela metade em relação ao merge completo.
* A ordenação da suíte de testes exigiu executar a auditoria Gold antes dos cenários de teste de integração que inserem vistorias sintéticas, evitando falsos positivos de violação de SLA de frescor.

**O que foi decidido**

* ADR 0008: Definida a tabela Delta `eventos_vistoria` como fonte única e canônica de eventos analíticos, unificando carga inicial, CDC e janelas de dado atrasado.
* Migração 0009 / Issue #57: Restrição de datas finitas em UTC (anos 1 a 9999) na origem, rejeitando dados inconsistentes antes da escrita na camada analítica.
* Issue #58: Criados os comandos `reprocessar-fila-cdc` e `tratar-desvio-cdc` com registro de recibos em `tratamentos_cdc` sem dados pessoais.
* Entrega 4: Finalizado o Painel Analítico E4 estático gerado via Python/Plotly (`docs/painel.html`), integrado ao MkDocs e workflow do GitHub Actions.

**Pendências para a Semana seguinte**

* [ ] Revisão humana final e autorização do merge dos PRs integrados na branch main
* [ ] Preparação dos materiais e slides da defesa da Entrega 3 e 4

---

## Semana 14 — Fechamento documental da E3 (12–18/11)

**Responsáveis:** todos os integrantes da Squad.

**O que foi medido**

- O [PR #81](https://github.com/daviegito/bd2_2026_2_eduinfra/pull/81)
  foi integrado em 12/11. A [release E3](https://github.com/daviegito/bd2_2026_2_eduinfra/releases/tag/e3)
  foi publicada no mesmo dia, às 14h33 de Brasília. A data de 11/11 no texto
  da release é a referência da entrega; não é o horário de publicação.
- Não foi localizado um novo benchmark desta semana. Os números de 25.179
  escolas na junção e 4.221 sem correspondência continuam sendo resultados
  registrados na Semana 13, não uma segunda execução.

**O que surpreendeu**

- Publicar o painel não significava responder integralmente às perguntas
  originais: a release limita a comparação à associação, sem controle de INSE
  e sem uma série de melhorias por escola que permita avaliar antes/depois.

**O que foi decidido**

- O README passou a apontar para a entrega E3 e a descrever o fluxo disponível,
  com seus limites, em vez de apresentar perguntas ainda abertas como resultados.
  Evidências: PR #81 e seção de perguntas da release.

**Pendências para a Semana seguinte**

- [ ] Definir métricas e o contrato de consumo da E4.
- [ ] Documentar os papéis de acesso e o tratamento dos dados pessoais.
- [ ] Manter explícita a diferença entre associação e efeito causal.

---

## Semana 15 — Contrato de métricas, LGPD e tempo do CI (19–25/11)

**Responsáveis:** todos os integrantes da Squad.

**O que foi medido**

- A [bancada da #83](../evidencias/issue-83/README.md), realizada em 24/11,
  comparou MetricFlow e funções/views PostgreSQL sobre 6.000 escolas sintéticas,
  com cinco repetições após aquecimento. As quatro métricas e dois casos
  adicionais tiveram igualdade exigida com tolerância de `1e-7`.
  A carga nacional e a concorrência não foram medidas nessa bancada.
- No [experimento de cache do CI](../evidencias/ci-cache-fontes/README.md),
  também de 24/11, o job passou de 974 s sem reaproveitamento para 329 s com
  cache: redução observada de 66,2%. O preparo das fontes caiu de 559 s para
  13 s, mais 3 s de restauração. Foi uma execução válida por cenário, em
  revisões diferentes pela preparação do workflow; não é garantia de duração.
- O catálogo de métricas entrou na `main` pelo
  [PR #98](https://github.com/daviegito/bd2_2026_2_eduinfra/pull/98), em 24/11.
  A implementação semântica foi proposta no
  [PR #103](https://github.com/daviegito/bd2_2026_2_eduinfra/pull/103), ainda
  sem integração nesta semana.

**O que surpreendeu**

- Mudar o limiar da média de 10 para 5.000 não comprovou supressão equivalente
  do grupo completo: no protótipo MetricFlow continuavam a contagem e o desvio;
  no protótipo SQL a linha inteira desaparecia. A comparação documenta esse limite.
- O gargalo do CI incluía baixar e preparar novamente as fontes. Era possível
  reduzir esse custo mantendo a construção e os testes reais da Gold.

**O que foi decidido**

- O ADR 0006 passou a recomendar o contrato YAML com funções PostgreSQL, com
  base no experimento, sem instalar o CLI MetricFlow na aplicação como resultado
  automático da bancada. Ver [ADR de consumo](../adr/0006-consumo-etl-reverso.md).
- O [PR #105](https://github.com/daviegito/bd2_2026_2_eduinfra/pull/105),
  integrado em 24/11, reaproveitou os ZIPs das fontes, preservando a validação
  completa da transformação.
- O [PR #106](https://github.com/daviegito/bd2_2026_2_eduinfra/pull/106)
  integrou a análise LGPD e a anonimização em 24/11, no horário de Brasília.
  O [PR #109](https://github.com/daviegito/bd2_2026_2_eduinfra/pull/109)
  consolidou o ADR 0003 no mesmo dia. A medição de armazenamento registrada
  nesse ADR é de 02/11, não um novo experimento de 24/11.

**Pendências para a Semana seguinte**

- [ ] Integrar a camada semântica e conferir o contrato com os papéis reais.
- [ ] Concluir a reorganização dos pacotes e a linhagem até o painel.
- [ ] Rever os gatilhos dos ADRs e demonstrar o ETL reverso.

---

## Semana 16 — Integração dos contratos e demonstração do ETL reverso (26/11–02/12)

**Responsáveis:** todos os integrantes da Squad.

**O que foi medido**

- A [revisão de gatilhos](../adr/revisao-de-gatilhos.md), com evidências até
  28/11, enumerou 28 gatilhos em sete ADRs: dois disparados e nove não medidos.
  Não medir um gatilho não demonstra que seu limite foi respeitado.
- A [demonstração do ETL reverso](../evidencias/etl-reverso/demonstracao.txt),
  de 01/12, publicou seis escolas sintéticas em um lote, com 0,03 s de cálculo
  e 0,02 s de publicação. A repetição manteve o lote 1 sem nova gravação;
  o papel do DF via três escolas e, após uma visita, duas continuavam elegíveis.
  Esses tempos não caracterizam a Gold nacional.
- O [PR #107](https://github.com/daviegito/bd2_2026_2_eduinfra/pull/107)
  integrou a organização em pacotes em 28/11; os
  [PRs #110](https://github.com/daviegito/bd2_2026_2_eduinfra/pull/110) e
  [#103](https://github.com/daviegito/bd2_2026_2_eduinfra/pull/103) integraram
  controle de acesso e camada semântica em 29/11. O
  [PR #123](https://github.com/daviegito/bd2_2026_2_eduinfra/pull/123)
  integrou o ETL reverso em 02/12.

**O que surpreendeu**

- O gatilho do slot CDC acima de 100 MB disparou durante a construção nacional
  da Gold. A correção operacional preservou o consumidor próprio; isso não
  equivale a ter demonstrado ausência de atraso em qualquer carga.
- A revisão encontrou `warehouse/vistoria_item` ainda sendo escrita sem
  consumidor na Gold. Ter uma tabela persistida não demonstrava sua utilidade.

**O que foi decidido**

- A linhagem da fonte ao painel e o catálogo dbt foram integrados pelo
  [PR #114](https://github.com/daviegito/bd2_2026_2_eduinfra/pull/114), em 28/11
  no horário de Brasília. Os papéis e o exposure semântico foram documentados
  no [PR #116](https://github.com/daviegito/bd2_2026_2_eduinfra/pull/116).
- A análise LGPD explicitou a secretaria estadual como premissa de controlador,
  e não como uma confirmação externa, no
  [PR #117](https://github.com/daviegito/bd2_2026_2_eduinfra/pull/117).
- Os ADRs 0003, 0005, 0006 e 0008 passaram a aceitos pelo
  [PR #120](https://github.com/daviegito/bd2_2026_2_eduinfra/pull/120), integrado
  em 01/12 no horário de Brasília. Isso não encerrou os gatilhos pendentes.
- A publicação da fila com regra em rascunho exigiu autorização explícita na
  demonstração; o comportamento padrão recusava a publicação.

**Pendências ao término da Semana 16**

- [ ] Concluir as revisões dos consumidores e das conferências independentes
  do painel (#104 e #119); sua integração só aconteceu em 05/12.
- [ ] Concluir a revisão do assistente (#121), integrado apenas em 05/12.
- [ ] Integrar a comparação ajustada (#124), que só entrou em 03/12.
- [ ] Decidir o destino da tabela analítica sem consumidor e medir os gatilhos
  ainda sem evidência, conforme a revisão dos ADRs.
- [ ] Validar o ETL reverso com a Gold nacional e confirmar os cortes da regra.

---

## Retrospectiva do ciclo de vida — consolidação em 07/12/2026

Esta retrospectiva considera também integrações posteriores à Semana 16.
Elas não foram antecipadas nas entradas semanais. Os resultados abaixo são
medições já versionadas; a escrita desta retrospectiva não executou uma nova
carga, benchmark ou migração.

### Percurso por etapa

| Etapa | Decisão, medição e mudança de rota | Evidência |
| --- | --- | --- |
| Geração | O cenário inicial de aplicativo de vistorias deu lugar à origem alimentada pelo Censo. A carga de 2024 registra 181.065 escolas e 3.078.105 itens; o insert-only mantém o histórico. O gatilho de edição pelo aplicativo perdeu o objeto e precisa ser reformulado. | [Caracterização](../caracterizacao.md), [ADR 0001 e revisão](../adr/revisao-de-gatilhos.md) |
| Armazenamento | Silver em Parquet e destinos com histórico em Delta. A comparação de armazenamento sustenta a escolha; não autoriza manter sem revisão uma tabela sem leitor. A revisão encontrou `warehouse/vistoria_item` nessa situação. | [ADR 0003](../adr/0003-armazenamento.md), [gatilhos](../adr/revisao-de-gatilhos.md) |
| Ingestão | Carga inicial, CDC e janelas de atrasados passaram a convergir em `eventos_vistoria`, em vez de alimentar caminhos independentes da transformação. A recuperação por chave leu 17 itens, contra 3.080.009 eventos na releitura completa, conforme registro da Semana 13. Telemetria, fila e recibos tornam os desvios rastreáveis. | [ADR 0008](../adr/0008-fonte-canonica-de-eventos.md), [ADR 0007](../adr/0007-telemetria-e-fila-de-erros-do-cdc.md), [recuperação](../evidencias/issue-58/reprocessamento.md) |
| Transformação | A comparação entre opção nula, dbt e SQLMesh produziu seis tabelas com contagens e hashes iguais; a decisão foi dbt, com testes e dependências explícitas. A dimensão de infraestrutura guarda versões SCD Tipo 2, e o SLA declarado da Gold é 25 h, não atualização instantânea. | [ADR 0005](../adr/0005-ferramenta-de-transformacao.md), [modelo analítico](../modelo-analitico.md) |
| Disponibilização | Do painel estático avançamos para catálogo de métricas, contrato semântico, papéis e retorno da fila à origem. A bancada semântica usou 6.000 escolas; o retorno de seis escolas foi sintético. Não se pode transferir essas latências para a carga nacional. | [Métricas](../metricas.md), [ADR 0006](../adr/0006-consumo-etl-reverso.md), [ETL reverso](../etl-reverso.md), [linhagem](../linhagem.md) |

### Mudanças de rota comprovadas

1. **Unificar os eventos antes de transformar.** A separação entre carga,
   CDC e atrasados exigia conciliação de caminhos. O
   [ADR 0008](../adr/0008-fonte-canonica-de-eventos.md) definiu a fonte canônica,
   preservando a identidade do evento entre reprocessamentos.
2. **Escolher a transformação por comparação, não por preferência.** A opção
   SQL existente foi confrontada com dbt e SQLMesh. A igualdade de seis tabelas
   foi condição para a decisão registrada no
   [ADR 0005](../adr/0005-ferramenta-de-transformacao.md).
3. **Resolver o consumo por contrato explícito.** A E4 comparou MetricFlow
   com funções PostgreSQL antes de adotar o caminho do
   [ADR 0006](../adr/0006-consumo-etl-reverso.md). A decisão está limitada pela
   bancada e pelo teste parcial de mudança de regra, não por uma alegação de
   superioridade universal do SQL.
4. **Reduzir espera sem retirar a validação nacional.** O
   [cache de fontes](../evidencias/ci-cache-fontes/README.md) substituiu o
   download repetido dos mesmos ZIPs; a Gold continuou sendo construída e testada.
5. **Rever comparações que misturavam populações.** O
   [PR #124](https://github.com/daviegito/bd2_2026_2_eduinfra/pull/124), integrado
   em 03/12, acrescentou ajuste por rede, UF e localização. A evidência registrada
   no [AI-USAGE.md](https://github.com/daviegito/bd2_2026_2_eduinfra/blob/main/AI-USAGE.md) de 01/12 compara separadamente 12.852
   linhas da comparação e 1.380 do perfil, com diferença máxima de 0,05 pelo
   arredondamento. Ajustar esses estratos não controla INSE nem prova causalidade.

### Decisões revistas e decisões mantidas

A [tabela de gatilhos E4-8](../adr/revisao-de-gatilhos.md) é a referência para
os estados, limites e evidências de cada decisão. A atualização de 07/12 registra
um terceiro gatilho disparado: a mudança da regra de priorização do ADR 0006. Não foi substituída por uma
aprovação genérica da arquitetura:

- **ADR 0004:** o gatilho de atraso do slot disparou durante a Gold. Houve
  correção operacional de retenção/avanço do slot, mantendo o consumidor próprio.
  A [medição de WAL](../evidencias/issue-60/retencao-wal.md) documenta a intervenção;
  não foi implementado um segundo serviço PostgreSQL para isolar a Gold.
- **ADR 0003:** o gatilho da tabela sem consumidor disparou; a decisão de
  retirar a escrita ou dar-lhe uso continua pendente na revisão publicada.
- **ADR 0001:** os limites medidos não exigiram particionamento ou troca da
  view comum. O gatilho relativo ao aplicativo precisa ser atualizado para a
  origem real; ele não foi demonstrado como satisfeito.
- **ADR 0006:** a regra de prioridade mudou para média encolhida e foi ativada
  na versão 1.0.0 em 07/12 pelo [PR #132](https://github.com/daviegito/bd2_2026_2_eduinfra/pull/132).
  A decisão de empurrar a fila para a origem foi mantida. Esse desdobramento
  é posterior à revisão inicial de 28/11 e à Semana 16.
- **ADRs 0005, 0007 e 0008:** não houve gatilho registrado como disparado
  nessa revisão. Foram mantidos, com medições faltantes. Entre elas estão
  verificações de chaves nulas, carga de consumo e evolução operacional;
  aceitar o ADR não transforma ausência de medição em aprovação do limite.

### Lições e o que faríamos diferente

1. **Comparar resultados antes de comparar velocidade.** O experimento de
   transformação exigiu igualdade de contagens e hashes; o semântico exigiu
   igualdade dentro de `1e-7`. Faríamos essa conferência independente desde
   o primeiro protótipo, incluindo população, denominadores e supressão do grupo
   inteiro. Evidências: [ADR 0005](../adr/0005-ferramenta-de-transformacao.md)
   e [limites da bancada #83](../evidencias/issue-83/README.md).
2. **Testar a convivência dos componentes.** O CDC isolado não antecipava a
   pressão de WAL da construção nacional da Gold. Executaríamos essa combinação
   antes de concluir a integração, com consumidor ativo e checkpoint observado.
   Evidência: [retenção durante a Gold](../evidencias/issue-60/retencao-wal.md).
3. **Medir o caminho que realmente demora.** O cache economizou 645 s na
   comparação observada sem remover testes. Instrumentaríamos desde o começo
   download, preparação, transformação e auditoria separadamente. Evidência:
   [comparação do CI](../evidencias/ci-cache-fontes/comparacao.json).
4. **Registrar limites junto da entrega.** A E3 já declarava perguntas
   parcialmente respondidas; a bancada de E4 separa dados sintéticos de nacionais.
   Manteríamos também o diário toda semana, com autor e fonte datada, evitando
   precisar consolidá-lo depois. Evidências: [release E3](https://github.com/daviegito/bd2_2026_2_eduinfra/releases/tag/e3)
   e [bancada #83](../evidencias/issue-83/README.md).

### Riscos e trabalho não encerrado por esta retrospectiva

- A revisão dos gatilhos ainda registra nove condições não medidas e a tabela
  sem consumidor. Esta documentação não resolve essas pendências operacionais.
- A [demonstração inicial do ETL reverso](../evidencias/etl-reverso/demonstracao.txt)
  é sintética. O PR #132 ativou a regra e adicionou a execução nacional ao workflow
  do site, com artefato `etl-reverso-gold-real`. A evidência dessa execução deve
  ser conferida no workflow; a saída sintética de 01/12 não comprova o resultado nacional.
- A [camada semântica](../metricas.md) não tem, na bancada citada, caracterização
  de concorrência nacional. O painel ainda pode ler a Gold com teste de
  consistência; isso não comprova migração integral de todos os consumidores.
- Comparações de infraestrutura e ENEM são associações. INSE não integrado,
  cobertura da junção, grupos pequenos e ausência de série longitudinal
  restringem conclusões e decisões de priorização. A [avaliação do INSE](../evidencias/issue-122/inse-no-estrato.md),
  incorporada pelo PR #129, não equivale à sua integração como fonte da Gold.
- A [análise LGPD](../lgpd.md) usa uma premissa de controlador. Papéis e
  anonimização implementados não substituem validação institucional dessa
  premissa nem autorização para uso em produção.

### Uso de IA e responsabilidade pelo registro

Assistentes apoiaram código, comparações, revisões e documentação. O
[AI-USAGE.md](https://github.com/daviegito/bd2_2026_2_eduinfra/blob/main/AI-USAGE.md) registra ferramentas, responsáveis, o que foi
aproveitado e como foi verificado; testes e revisão humana são evidências
separadas da geração por IA. A entrada de 07/12 registra especificamente esta
consolidação documental, sem atribuir à IA reuniões ou medições inexistentes.

As Semanas 11–13 foram preservadas como registro anterior. Para 14–16, Pedro
Vargas confirmou responsabilidade coletiva de **todos** os integrantes. Não há
registro que permita reconstruir um rodízio individual nessas semanas: a autoria
coletiva confirmada não é apresentada como evidência de rodízio realizado.
