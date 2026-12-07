# AI-USAGE.md — Squad EduInfra

Registro de uso de assistentes e agentes de IA no Projeto Integrado.

Este arquivo cumpre a [Política de Uso de IA](https://unb-bd2.github.io/PlanoEnsino/uso-de-ia/)
da disciplina. Ele não é confissão nem formalidade: é o mesmo tipo de registro
que um ADR faz para decisões de arquitetura.

**Duas regras de forma.** Escreva **no momento do uso**, não na véspera da
Entrega — registro reconstruído de memória sai impreciso, e imprecisão aqui é o
que a política pune. E versione junto com o código: uma entrada por commit
relevante é melhor que um resumo mensal.

**Não precisa registrar** autocompletar de editor, correção ortográfica ou
tradução. Registre o que produziu artefato ou mudou uma decisão.

---

## Entradas

### 2026-11-08 — Avanço seguro do slot e retenção durante a Gold (issue #60)

- **Ferramenta:** Codex.
- **Onde:** `cdc.py`, `fluxo_cdc.py`, testes de slot ocioso, medição reproduzível,
  configuração de retenção e documentação operacional.
- **O que foi pedido:** assumir a issue #60 sem responsável e resolver o bloqueio
  direto da #48, preservando os contratos das PRs abertas.
- **O que foi aproveitado:** limite de leitura pelo WAL já persistido, confirmação
  da passada vazia, cenários de transação concorrente e medição com consumidor ativo.
- **Como foi verificado:** seis testes específicos e a suíte existente passaram
  em banco descartável; a construção SQL nacional foi medida com checkpoint
  durante a execução e uma vistoria concorrente entregue sem duplicação.
  Procedimento e resultados em `docs/evidencias/issue-60/retencao-wal.md`.
  Após sincronizar com a main contendo a #62, passaram 215 testes e houve uma
  falha de janelas, reproduzida também sem o patch da #60 e registrada nas evidências.
- **Quem revisou:** revisão humana pendente; Pedro Vargas aprovou o escopo.

### 2026-11-08 — Transformações declarativas da Gold (issue #48)

- **Ferramenta:** Codex
- **Onde:** projeto `transformacao/`, ponte de fontes, testes, Compose,
  dependências e documentação da transformação.
- **O que foi pedido:** implementar a issue #48 seguindo seu checklist e os
  critérios de aceite, reaproveitando o protótipo dbt da PR #64.
- **O que foi aproveitado:** separação staging/intermediate/marts, snapshot das
  entradas Silver/Delta/Parquet em PostgreSQL, consumidor opcional do contrato
  ENEM, execução dbt com testes e docs e comparação reproduzível com SQL direto.
- **Como foi verificado:** execução dos testes de integração num PostgreSQL
  separado, incluindo igualdade das seis tabelas com a opção nula, reexecução,
  SCD2, rejeição de duplicatas, atomicidade das entradas e contrato de ENEM com
  fixture sintética. Medições reais e condições ficam em
  `docs/evidencias/issue-48/comparacao.md`. A matriz em `docs/transformacao.md`
  distingue essas evidências das integrações reais pendentes das issues #44/#45.
  O teste nacional também confirmou a invalidação do slot da #60; foi acrescentado
  preflight que recusa cluster com slot lógico e registra a pendência de aceite.
- **Quem revisou:** revisão humana do código ainda pendente; Pedro Vargas
  autorizou o escopo e os arquivos antes da implementação.

### 2026-08-25 — Geração da proposta de domínio (ENEM × Infraestrutura Escolar)

- **Ferramenta:** Claude (assistente conversacional)
- **Onde:** definição do domínio, persona, perguntas de pesquisa e fontes de
  dados do projeto — texto depois reaproveitado no README e na escolha final
  de domínio pela enquete da Squad
- **O que foi pedido:** gerar uma descrição estruturada do problema, da
  persona (gestor regional de educação), das perguntas de pesquisa e das
  fontes de dados (microdados do ENEM e do Censo Escolar do INEP) para a ideia
  de projeto sobre infraestrutura escolar e desempenho no ENEM
- **O que foi aproveitado:** a estrutura do domínio, a persona, as perguntas
  de pesquisa e o mapeamento das fontes de dados (ENEM 2025/2024 + Censo
  Escolar, chaves `CO_ESCOLA`/`CO_ENTIDADE`). **Não foi aproveitada** — e ficou
  marcada como suspeita — a afirmação de que o INEP teria tornado "impossível"
  relacionar as duas bases do ENEM 2025 por proteção de dados
- **Como foi verificado:** a afirmação suspeita foi discutida no grupo
  (24–25/08); Davi questionou o trecho e Gabriel concordou que provavelmente
  era alucinação do modelo. A Squad optou por **não assumir essa premissa**
  sem confirmação técnica direta na documentação oficial do INEP antes de
  usá-la em qualquer decisão de projeto
- **Quem revisou:** Davi e Gabriel, em discussão no grupo da Squad
- **Atualização (2026-09-28):** conferida na documentação oficial, a afirmação
  procede. O Leia-me dos microdados do ENEM 2025 diz que "os arquivos
  PARTICIPANTES_2025.csv e RESULTADOS_2025.csv não possuem chave de ligação em
  comum", para que a escola de conclusão não permita identificar o
  participante. Ou seja, não é possível ligar o questionário socioeconômico de
  um aluno à nota e à escola dele. Não foi alucinação; a cautela da Squad em
  não assumir a premissa sem fonte é que estava certa.

### 2026-09-16 — Consolidação das planilhas da Squad e decisões de arquitetura da E1

- **Ferramenta:** Claude
- **Onde:** Planilhas de acompanhamento da disciplina, consolidação das propostas individuais da Squad em versão unificada (`Planilha_BD2_V3_Arquitetura_Escola_2024.xlsx`) e documentação de justificativas arquiteturais
- **O que foi pedido:**
  1. Análise e preenchimento inicial da planilha individual com base no problema do domínio;
  2. Pesquisa e validação das fontes de dados públicas do INEP (ENEM, Censo Escolar, INSE) e justificativas técnicas para formatos e motores (Parquet, PostgreSQL, DuckDB);
  3. Extração, análise cruzada e síntese de 7 planilhas individuais distintas dos integrantes da Squad, unificando temas comuns e melhores argumentos em uma planilha consolidada para o grupo;
  4. Adequação da arquitetura aos direcionamentos trazidos da aula (3 estágios de dados / S3, camada semântica para IA, enriquecimento geográfico com API do IBGE e preservação da fonte transacional OLTP/insert-only exigida na E1);
  5. Investigação sobre o impacto da LGPD na supressão do `CO_ESCOLA` entre 2018 e 2023, avaliando o trade-off entre agregar por município ou manter o grão de escola restringindo a análise à edição de 2024;
- **O que foi aproveitado:**
  - A síntese das propostas em uma planilha final única no template oficial da disciplina, eliminando redundâncias e alinhando o grupo em uma arquitetura consistente;
  - A identificação da restrição do `CO_ESCOLA` nos microdados do INEP e a decisão arquitetural documentada no ADR de manter o grão da escola em 2024 e enriquecer com o IBGE;
  - O diagnóstico de conformidade com o checklist da E1, evitando a remoção indevida da fonte OLTP (sistema de vistorias) que causaria perda de pontos na entrega;
  - O roteiro de defesa e os argumentos técnicos para justificar a escolha de cada engine, formato e modelagem.
- **Como foi verificado:**
  - Conferência direta com as regras e checklist da E1 no site da disciplina (`unb-bd2.github.io/PlanoEnsino/projeto/e1/`), identificando a necessidade de preservar a origem transacional que quase havia sido descartada;
  - Verificação na documentação e portais do INEP sobre a disponibilidade dos microdados e as mudanças de esquema pós-LGPD;
  - Inspeção e validação do arquivo `.xlsx` gerado para conferir se todas as abas, células e fórmulas de validação atingiam o mínimo exigido pelo template;
- **Quem revisou:** Pedro Vargas

### 2026-09-23 — Esquema insert-only, migrações Alembic e ADR 0001

- **Ferramenta:** Claude (Claude Code, com acesso ao ambiente de execução)
- **Onde:** `alembic/` (`env.py` e as revisões `0001` a `0004`), `tests/test_insert_only.py`, `src/eduinfra/comparacao_modelagem.py` e `docs/adr/0001-modelagem-insert-only-do-sistema-de-origem.md`
- **O que foi pedido:** Artur definiu a direção: origem transacional insert-only para a E1, `uv` no lugar do `pip` e Alembic no lugar de um executor de arquivos `.sql`. A primeira versão do esquema saiu em `.sql` e foi refeita em Alembic por essa decisão. Ele também exigiu que o que fosse versionado tivesse sido conferido contra o banco real
- **O que foi aproveitado:** o esquema (cadastro escolar, catálogo de infraestrutura, vistoria e item insert-only, visão do estado atual), as quatro revisões, os testes de insert-only e a comparação reproduzível entre CRUD e insert-only usada no ADR 0001. A escrita final do ADR e a adequação ao template da disciplina passaram pela revisão do PR #13
- **Como foi verificado:** migrações aplicadas, revertidas e reaplicadas num PostgreSQL 16 em Docker; testes de integridade rodando contra esse banco; subida do zero com `docker compose up`
- **Quem revisou:** Lucas Mendonça Arruda (PR #11); Davi e Gabriel (PR #13)

### 2026-09-24 — Carga reprodutível do Censo Escolar 2024

- **Ferramenta:** Claude (Claude Code, com acesso ao ambiente de execução)
- **Onde:** `src/eduinfra/carga.py`, `src/eduinfra/microdados.py`, `src/eduinfra/transformacao.py`, `src/eduinfra/cli.py`, `src/eduinfra/configuracao.py`, `Dockerfile`, `docker-compose.yml` e `tests/test_transformacao.py`
- **O que foi pedido:** um comando que baixe o pacote público do INEP e popule o banco sem passo manual, com volume real e idempotência, como a E1 exige. Artur fixou as restrições: configuração só por variável de ambiente, nenhum dado bruto no repositório e `uv` para as dependências
- **O que foi aproveitado:** o download, a transformação do CSV nas tabelas da origem e a carga idempotente, que produz 181.065 escolas e 3.078.105 itens de vistoria
- **Como foi verificado:** `docker compose up` do zero até o fim da carga com os dados reais do INEP e `pytest` da transformação
- **Quem revisou:** Lucas Mendonça Arruda (PR #11)

### 2026-09-26 — ADR 0002: cadeia TLS incompleta do INEP

- **Ferramenta:** Claude (Claude Code, com acesso ao ambiente de execução)
- **Onde:** `src/eduinfra/tls.py` e `docs/adr/0002-cadeia-tls-incompleta-do-inep.md`
- **O que foi pedido:** resolver a falha de certificado no download do INEP sem desligar a verificação. Artur ficou com a decisão de manter a verificação ativa
- **O que foi aproveitado:** a solução que completa a cadeia pelo endereço de emissão do certificado (AIA) e o texto do ADR, que registra a alternativa descartada
- **Como foi verificado:** o download real do pacote do INEP, com a verificação de certificado ligada, dentro da carga completa
- **Quem revisou:** Gabriel (PR #12)

### 2026-09-27 — Documentação de processo da E1 (diário de bordo e AI-USAGE.md)

- **Ferramenta:** Claude (assistente conversacional)
- **Onde:** `docs/diario/semana-01-a-07.md`, `AI-USAGE.md` e a descrição da PR
  do diário de bordo
- **O que foi pedido:** levantar quais documentos faltavam pra E1 checando o
  site da disciplina, o repositório e as issues abertas; gerar um rascunho do
  diário de bordo (Semanas 1 a 7) a partir do histórico da Squad no WhatsApp
  e do estado do repositório; auxílio na geração do próprio `AI-USAGE.md`, lendo as
  conversas do grupo para encontrar pontos importantes; e auxílio para escrever a
  descrição da PR do diário
- **O que foi aproveitado:** a identificação dos documentos faltantes (issues
  #8 e #9), a estrutura e parte do conteúdo do diário de bordo, e o
  texto da PR. Duas seções do diário ("O que surpreendeu" das Semanas 5 e 7)
  foram reescritas a pedido, porque a versão à mão ficou fraca ou
  incompleta demais para entrar como estava
- **Como foi verificado:** conferência manual de cada entrega contra o
  histórico real do grupo e o repositório (issues, ADRs, README); edição
  direta do arquivo entre uma geração e outra, corrigindo nome (Marcos) e
  tom de trechos específicos antes de aceitar o conteúdo
- **Quem revisou:** Pedro Teixeira

### 2026-09-28 — Consolidação da caracterização da carga

- **Ferramenta:** Claude (Claude Code, com acesso ao ambiente de execução)
- **Onde:** `docs/caracterizacao.md` e `src/eduinfra/sample_generator.py`
- **O que foi pedido:** Artur pediu a caracterização no formato do passo 1 do Método de Decisão e pediu que ela fosse somada ao que o Lucas já tinha escrito no `docs/caracterizacao.md`, sem apagar o que estava correto
- **O que foi aproveitado:** a consolidação num único `docs/caracterizacao.md` e o gerador de amostra
- **Como foi verificado:** os pontos sobre índices e restrições foram conferidos nas migrações Alembic, e o texto foi comparado com a versão do Lucas antes de unir
- **Quem revisou:** Lucas Mendonça Arruda (PR #20)

### 2026-10-12 — Migração 0005: habilitar a decodificação lógica do WAL (issue #22)

- **Ferramenta:** Perplexity (assistente conversacional)
- **Onde:** `alembic/versions/0005_habilita_cdc_logico.py`
- **O que foi pedido:** ajuda para melhor entender os requisitos pedidos
- **O que foi aproveitado:** a estrutura de outras migrações do alembic
- **Como foi verificado:** testes foram realizados para confirmar se os critérios de aceite foram feitos e um PR foi aberto para que outra pessoa revisasse também.
- **Quem revisou:** Davi

### 2026-10-12 — CDC pelo slot lógico e semântica de entrega (issues #25 e #26)

- **Ferramenta:** Claude (Claude Code, com acesso ao ambiente de execução)
- **Onde:** `src/eduinfra/pgoutput.py`, `cdc.py`, `fluxo_cdc.py`, `eventos.py`, `demonstracao_cdc.py`, `comparacao_ingestao.py`, `vistorias_de_teste.py`, `tests/test_pgoutput.py`, `tests/test_eventos.py`, `tests/test_fluxo_cdc_integracao.py`, o serviço `cdc` do `docker-compose.yml`, `docs/cdc-e-semantica-de-entrega.md` e a seção nova do README (PR #34)
- **O que foi pedido:** Artur escolheu o escopo: as issues #25 e #26, sem o que fosse só da #24 (que já tinha responsável) e sem nada além do necessário para as duas funcionarem. Também definiu as referências nas issues
- **O que foi aproveitado:** o decodificador de mensagens `pgoutput`, o consumidor em duas fases (espiar, gravar no Delta, confirmar o slot), a tabela Delta de eventos com `merge` pela chave `(vistoria_id, item_codigo)`, a demonstração do CDC com falha e reprocessamento, a medição contra a recarga incremental e a documentação. A semântica declarada (no mínimo uma vez, com efeito de exatamente uma) é a que o código e a demonstração mostram
- **Como foi verificado:** migrações 0001 a 0005 do zero num banco vazio, `publicar-analitico`, `demonstrar-cdc` (51 itens na entrega normal, 68 após o consumidor parado, 34 reentregues e 0 inseridos após a falha, 17 e depois 0 no reprocessamento) e 40 testes passando. Ficaram sem verificação o healthcheck do serviço `cdc` no Compose e a latência ponta a ponta, como registrado no PR
- **Quem revisou:** Gabriel (PR #34)

### 2026-10-12 — Serialização e compressão da camada Silver (issue #28)

- **Ferramenta:** Claude (Claude Code, com acesso ao ambiente de execução), como
  assistente de implementação e de escrita
- **Onde:** `src/eduinfra/comparacao_compressao.py`, `tests/test_comparacao_compressao.py`,
  o comando `comparar-compressao`, a constante `COMPRESSAO_PARQUET` em
  `transformacao.py` e `docs/serializacao-compressao.md` (PR #31)
- **O que foi pedido:** apoio para implementar a issue #28, no escopo definido por
  Gabriel: comparar CSV e Parquet (sem compressão, snappy e zstd) sobre a Silver real,
  a partir do padrão de acesso analítico
- **O que foi aproveitado:** sugestões e trechos de código para o comando de medição e
  as consultas típicas, a ideia de intercalar as leituras entre formatos para reduzir o
  ruído da máquina e a redação inicial do documento, revisados e ajustados por Gabriel
- **Como foi verificado:** Gabriel executou `comparar-compressao --repeticoes 15` sobre
  o Censo 2024 (3.078.105 itens), conferiu que as respostas eram idênticas em todos os
  formatos e que os testes do módulo passavam
- **Quem revisou:** Davi (PR #31)

### 2026-10-12 — Dado atrasado e reprocessamento de janela (issue #27)

- **Ferramenta:** Claude (Claude Code, com acesso ao ambiente de execução), como
  assistente de implementação e de escrita
- **Onde:** `src/eduinfra/janelas.py`, `src/eduinfra/demonstracao_atraso.py`, os comandos
  `processar-janelas`, `reprocessar-janela` e `demonstrar-atraso`, `tests/test_janelas.py`,
  `tests/test_janelas_integracao.py` e `docs/dado-atrasado.md` (PR #32)
- **O que foi pedido:** apoio para implementar a issue #27, no escopo definido por
  Gabriel: janelas pelo mês de `ocorrido_em`, tolerância a atraso e reprocessamento
  idempotente de uma janela
- **O que foi aproveitado:** sugestões de desenho discutidas e aprovadas por Gabriel
  (janela mensal, tolerância de 7 dias, reabrir a janela em vez de descartar o atraso),
  trechos de código, testes e a redação inicial do documento, revisados e ajustados
  por ele
- **Como foi verificado:** Gabriel rodou `demonstrar-atraso` contra o banco com o
  Censo 2024 e `reprocessar-janela --mes 2024-05` duas vezes, com a mesma impressão
  (7,9 s e 8,1 s); 11 testes de unidade e 5 de integração passando. A primeira versão
  estourou a memória nessa janela, o que levou ao limite de 1 GB no DuckDB. A mensagem
  de erro dos testes de integração foi corrigida depois da revisão do Davi
- **Quem revisou:** Davi (PR #32)

### 2026-10-13 — Ingestão em lote idempotente (issue #23)

- **Ferramenta:** Claude (assistente conversacional com acesso a ambiente de execução)
- **Onde:** `src/eduinfra/ingestao.py`, `alembic/versions/0006_manifesto_ingestao.py`,
  `src/eduinfra/cli.py`, `src/eduinfra/transformacao.py`, `src/eduinfra/carga.py`,
  `tests/test_ingestao.py` e a seção nova do README
- **O que foi pedido:** revisar e auxília no código relevante para a issue #23 sobre a `main` atual, com testes,
  rodando contra um PostgreSQL 16 local, e depois rebasear o trabalho quando as
  PRs de WAL, CDC, compressão e dado atrasado entraram na `main`
- **O que foi aproveitado:** o código e os testes. Decisões de projeto sugeridas
  e a revisar pela Squad: manifesto gravado na mesma transação da carga, Silver
  particionada por `ano_censo=AAAA` e arquivo corrigido que substitui só o
  Parquet, sem reescrever o OLTP (ADR 0001)
- **Como foi verificado:** `pytest` nos módulos de ingestão, transformação e
  insert-only (17 passando); CLI executada três vezes sobre um CSV sintético
  (carga, repetição ignorada e `--forcar` sem linhas novas); leitura da saída
  pela camada analítica existente. 
- **Quem revisou:** Pedro Teixeira

### 2026-10-18 — Elaboração do ADR 0004

- **Ferramenta:** Codex.
- **Onde:** ADR de ingestão, índice e navegação da documentação.
- **Pedido:** consolidar a decisão de ingestão com base na implementação e nas evidências do repositório.
- **Aproveitado:** rascunho sobre lote idempotente, CDC, alternativas, medições, perdas e gatilhos de revisão.
- **Verificação:** comparação com a issue #5, código e documentação da `main` após o merge da PR #36. Os benchmarks citados são os já registrados pela equipe.
- **Quem revisou:** Artur, na aprovação da PR #37, que conferiu as medições e as constantes contra o código e a documentação.

### 2026-10-19 — Diário de bordo da Semana 10 e revisão do AI-USAGE.md da E2

- **Ferramenta:** Claude (Claude Code, com acesso ao repositório)
- **Onde:** `docs/diario/diario-de-bordo-md` (Semana 10) e `AI-USAGE.md`
- **O que foi pedido:** ler o histórico do git (commits, branches remotas e
  ADR 0004) e sugerir o conteúdo da Semana 10, que ainda era uma cópia da
  Semana 6; depois ajustar as pendências para a preparação da E3, já que a E2
  é entregue hoje. Em seguida, comparar este arquivo com as PRs da E2 e com as
  outras branches para achar entradas faltando
- **O que foi aproveitado:** o texto das quatro seções da Semana 10 e as
  pendências da E3; a identificação de que a entrada do Davi sobre a migração
  0005 só existia na branch `docs/ai-usage` e nunca tinha sido integrada,
  trazida para cá por merge para manter a autoria dele
- **Como foi verificado:** os números da Semana 10 foram conferidos no ADR
  0004 e as falhas corrigidas no commit `dce18df`; a IA apontou que os
  benchmarks citados são de 12/10 (Semana 9), para não registrá-los como
  medição nova. A ausência da entrada do Davi foi confirmada com
  `git branch -a --contains 5e4c802` e buscando o texto em todas as branches.
  Os commits foram feitos à mão, sem a IA
- **Quem revisou:** Marcos Vinícius

### 2026-10-19 — Fechamento da E2 (PR #43)

- **Ferramenta:** Claude (Claude Code, com acesso ao repositório e ao ambiente Docker local)
- **Onde:** `docker-compose.yml`, `docs/cdc-e-semantica-de-entrega.md`, o status do ADR 0004 nas
  páginas que o citam, os links para o site da disciplina e duas entradas deste arquivo
- **O que foi pedido:** fechar as pendências da E2, medindo o healthcheck do serviço `cdc`, que
  aparecia unhealthy na partida, e corrigindo os links que davam 404
- **O que foi aproveitado:** o `start_period` de 120 s, a medição registrada no documento do CDC e a
  troca de `unb-bd2.github.io/Disciplina/` por `unb-bd2.github.io/PlanoEnsino/`
- **Como foi verificado:** a primeira passada do consumidor levou de 65 a 86 s no Docker Desktop, com
  200 escolas de amostra; com a nova carência, o serviço ficou saudável em 52 s, sem reinícios, e o
  stop e start com inserções durante a parada entregou os 15 itens ao Delta, sem duplicata. Artur
  conferiu os links novos antes do commit. Entrada registrada em 9 de novembro, a partir do PR e
  dos commits
- **Quem revisou:** Gabriel, no PR #43

### 2026-10-26 — Modelo dimensional da Gold e dimensão de variação lenta (E3-3 e E3-4)

- **Ferramenta:** Claude (assistente conversacional com acesso a ambiente de execução)
- **Onde:** `src/eduinfra/modelo_analitico.py`, `src/eduinfra/cli.py`,
  `tests/test_modelo_analitico.py`, `docs/modelo-analitico.md`, `mkdocs.yml` e README
- **O que foi pedido:** Auxílio no desenho e na implementação das dimensões, da dimensão de
  variação lenta (tipo 2) e dos dois fatos de granularidades diferentes, com testes
  e o comando de medição, a partir do esquema da origem
- **O que foi aproveitado:** o código, os testes e a documentação. Decisões de
  projeto sugeridas e a revisar pela Squad: o histórico da dimensão vem dos eventos
  insert-only e não de um segundo ano do Censo, `nao_informado` não é estado, a
  chave substituta é um hash de (escola, início) e o fato largo usa o perfil
  vigente ao fim do ano
- **Como foi verificado:** `pytest` com PostgreSQL 16 real e banco descartável por
  teste (11 testes novos, 32 com os de ingestão, transformação e insert-only); três
  defeitos reintroduzidos de propósito (tratar `nao_informado` como estado, criar
  versão a cada vistoria, chave instável) e o teste correspondente falhou em cada
  caso, o que levou a reforçar o teste da chave. A construção e a comparação rodaram
  num banco **sintético** com o volume do Censo (181 mil escolas, 3 milhões de
  itens).
- **Quem revisou:** Pedro Teixeira Moriel Sanchez

### 2026-10-31 — Métricas do CDC, telemetria e fila de erros (issues #52 e #56, ADR 0007)

- **Ferramenta:** Claude (Claude Code, com acesso ao repositório e ao ambiente Docker local)
- **Onde:** `src/eduinfra/telemetria_cdc.py`, `auditoria_cdc.py`, `fila_de_erros.py`,
  `contrato_cdc.py`, `comparacao_latencia.py`, `fluxo_cdc.py`, `pgoutput.py`, migração 0007,
  testes correspondentes, `docs/metricas-cdc.md` e ADR 0007
- **O que foi pedido:** implementar a lista de oito métricas que Artur escreveu antes da
  implementação (checksum de linhas, contagem por operação, fora de ordem, latência ponta a ponta,
  atraso de captura, atraso de carga, desvio de esquema e fila de erros), avaliando cada uma contra a
  arquitetura. Diante dos testes, Artur decidiu criar a fila de erros em vez de parar e alertar,
  publicar as quatro operações em vez de só `INSERT` e comparar a tabela inteira em vez da amostra que
  a lista previa
- **O que foi aproveitado:** o código, os testes e o rascunho da documentação; o frescor como nona
  métrica, por causa da issue #52, aceito por Artur; e a leitura do fora de ordem em três eixos. Foi
  descartada uma medição de 3 amostras que sugeria cerca de 12 s para o evento atrasado, porque a
  medida por fora marcava o instante antes de atualizar a tabela. Corrigida a medida, as 30 amostras
  deram cerca de 4 s. A IA também redigiu as issues #56, #57 e #58; as duas últimas registram o que
  ficou fora deste trabalho, as datas inválidas aceitas pela origem e a saída da fila de erros
- **Como foi verificado:** 176 testes (unitários e de integração), com as falhas provocadas em bancos
  descartáveis. A revisão do Davi achou um teste que dependia do intervalo entre dois commits, depois
  corrigido. Duas rodadas de medição nos dados reais, com a latência medida por fora e por dentro.
  A hipótese de que os arquivos pequenos piorariam o merge não se confirmou nesta escala. Os números
  de `docs/metricas-cdc.md` vêm das saídas dos comandos ali documentados, guardadas em
  `docs/evidencias/metricas-cdc/`.
  O conflito com o #55 ao trazer a main (`cli.py` e este arquivo) foi resolvido com a IA, juntando os
  comandos dos dois lados, e conferido com a suíte em banco temporário com o Censo 2024 (195 de 196 testes;
  o que falhou é o limite de 0,2 s de `test_transacao_longa_inverte...`, em arquivo que o merge não alterou)
- **Quem revisou:** Davi e Gabriel, no PR #59. O Gabriel aprovou depois de rodar os testes de
  resiliência três vezes com o Censo 2024 e aprovou de novo depois do merge com a main

### 2026-11-01 — Consulta otimizada com EXPLAIN (issue #51)

- **Ferramenta:** Claude (Claude Code, com acesso ao repositório e ao ambiente Docker local)
- **Onde:** `src/eduinfra/otimizacao_consulta.py`, o comando `comparar-consulta`, testes
  correspondentes, `docs/consulta-otimizada.md` e `docs/explain/`
- **O que foi pedido:** fazer a issue #51 seguindo oito pontos escritos por Artur: planos também em
  JSON, buffers só da raiz, aquecimento e mediana, investigar a estimativa antes de criar índice,
  justificar a ordem das colunas, separar diagnóstico de medição, medir o tempo de leitura e conferir
  se a view é comum ou materializada. Revisando a primeira versão, que otimizava a origem, Artur
  decidiu refazer sobre a Gold, como a issue pede
- **O que foi aproveitado:** o código, os testes, as consultas na Gold e o rascunho da documentação.
  Foram descartados a reescrita do filtro e o índice cobrindo da primeira versão, que não mostraram
  ganho de tempo com cache quente, e uma leitura inicial que atribuía ao índice uma queda vinda do cache.
  A IA também redigiu a issue #60, com o WAL que `construir-gold` gerou nesta medição e o que o slot
  retinha
- **Como foi verificado:** o aquecimento pedido por Artur expôs o efeito do cache. Duas rodadas sobre
  uma cópia dos dados reais, com a view e a Gold devolvendo as mesmas linhas, e as hipóteses da origem
  guardadas em `docs/explain/hipoteses.txt`. 188 testes (unitários e de integração) na mesma cópia.
  As correções de `docs/consulta-otimizada.md` pedidas na revisão do Lucas foram redigidas com a IA,
  com cada número e cada explicação de termo conferidos nos planos de `docs/explain/` e no código de
  `comparar-consulta`. Os conflitos ao trazer a branch do #59 (2 de novembro, no `cli.py`) e a main
  (9 de novembro, no `cli.py` e neste arquivo, e de novo depois do #67, no histórico do ADR 0007)
  foram resolvidos com a IA, mantendo o que os dois lados acrescentaram. Na primeira vez, 206 de 208 testes passaram numa cópia com o Censo 2024, e as duas
  falhas já existiam antes (o limite de 0,2 s de `test_transacao_longa_inverte...` e o prazo do
  Hypothesis em `test_transformacao_property`). Na segunda, a main e a branch rodaram cada uma num
  clone do mesmo banco com o Censo 2024: 244 testes passaram na main e 256 na branch, os mesmos 244
  mais os 12 da consulta, com os mesmos 5 pulados por falta da Gold. Com a Gold construída pelo código
  novo, que lê a fonte de eventos do ADR 0008, `comparar-consulta` devolveu as mesmas linhas na view e
  na Gold, e o passo de publicar essa fonte entrou na reprodução. Depois do #67, os 12 testes da
  consulta passaram sobre a migração 0009 e a suíte sem banco passou com 165 testes
- **Quem revisou:** Lucas, no PR #61

### 2026-11-02 — Frescor e SLA da Gold (issue #52)

- **Ferramenta:** Claude (Claude Code, com acesso ao ambiente de execução), como
  assistente de implementação e de escrita
- **Onde:** `src/eduinfra/frescor.py`, os comandos `medir-frescor` e
  `demonstrar-frescor` e o registro em `construir-gold` na CLI, `tests/test_frescor.py`,
  `tests/test_frescor_integracao.py`, `docs/frescor-e-sla.md`, `docs/testes.md`,
  `mkdocs.yml` e README
- **O que foi pedido:** apoio para implementar a issue #52, no escopo definido por
  Gabriel: medir o frescor da tabela que alimenta o painel, declarar o SLA, registrar
  a métrica, falhar na violação e demonstrá-la
- **O que foi aproveitado:** sugestões discutidas e aprovadas por Gabriel (frescor
  como a espera da vistoria pendente mais antiga, e não o tempo desde a última
  construção; SLA de 25 h; registro fora do schema `gold`), trechos de código, testes
  e a redação inicial do documento, revisados e ajustados por ele
- **Como foi verificado:** `construir-gold`, `demonstrar-frescor` e `medir-frescor`
  rodados contra o banco com o Censo 2024 (violação com código de saída 1 e retorno
  ao normal depois da reconstrução); 10 testes de unidade e 3 de integração
  passando, além da suíte de unidade inteira e dos testes do modelo analítico;
  `mkdocs build --strict` sem erro
- **Quem revisou:** Davi (PR #62)

### 2026-11-02 — ADR 0003 e comparação entre Parquet puro, Delta e Iceberg (issue #4)

- **Ferramenta:** Claude (Claude Code, com acesso ao repositório)
- **Onde:** `docs/adr/0003-armazenamento.md`, `src/eduinfra/formatos_de_tabela.py`,
  `comparacao_formato_tabela.py`, `comparacao_falha_tabela.py`,
  `comparacao_leitor_delta.py`, `tests/test_formatos_de_tabela.py` e os índices em `docs/`
- **O que foi pedido:** verificar se o rascunho do ADR 0003 se sustentava, medir as
  três alternativas e reescrever o texto com o resultado
- **O que foi aproveitado:** os quatro módulos, os testes e o texto do ADR. A medição
  derrubou dois argumentos do rascunho: reaplicar lote em Parquet puro não exige
  regravar a partição, e o Parquet puro é mais rápido que o Delta com poucos arquivos.
  A decisão ficou limitada aos destinos analíticos, com a Silver em Parquet puro
- **Como foi verificado:** comandos rodados com o Censo 2024 real em Linux no WSL2, com
  respostas conferidas entre as variantes e a falha testada matando o processo gravador.
  Uma primeira versão da opção nula, sem pasta temporária, a deixava pior do que ela é;
  foi corrigida antes de medir. A divergência do CSV (132,7 contra 116,4 MB) foi explicada
  pela coluna `ano_censo`, tabela por tabela. As fontes externas foram lidas diretamente.
  Não rodou em `docker compose` nem em armazenamento de objetos
- **Quem revisou:** Artur Mendonça Arruda; aguarda revisão da Squad

### 2026-11-03 — ADR 0005: ferramenta de transformação (issue #6)

- **Ferramenta:** Claude (Claude Code, com acesso ao ambiente de execução), como
  assistente de implementação e de escrita
- **Onde:** `docs/adr/0005-ferramenta-de-transformacao.md`, `docs/evidencias/adr-0005/`
  (protótipos dbt e SQLMesh, scripts de medição e saídas), `docs/adr/README.md`,
  `mkdocs.yml` e `.gitignore`
- **O que foi pedido:** apoio para comparar dbt, SQLMesh e a opção nula, no critério
  definido pela Squad (a ferramenta mais simples e fácil de usar), e redigir o ADR
- **O que foi aproveitado:** a montagem da mesma Gold nas três alternativas a partir do
  SQL do PR #55, os scripts de medição e comparação e a redação inicial do ADR,
  revisados e ajustados por Gabriel. A decisão pelo dbt segue o critério da Squad
- **Como foi verificado:** as três Golds foram comparadas tabela a tabela (contagem e
  soma dos hashes das linhas) e saíram iguais; os 12 testes passaram nas duas
  ferramentas; três rodadas de medição sobre o recorte SP + Centro-Oeste do Censo 2024,
  com as saídas brutas em `docs/evidencias/adr-0005/resultados.txt`
- **Quem revisou:** Davi (PR #64)

### 2026-11-03 — Prototipação e Conexão do Painel Analítico E4 à Camada Gold

- **Ferramenta:** Gemini, como assistente de integração e desenvolvimento.
- **O que foi pedido:** Conectar o gerador do painel analítico (`gerar-painel`) às tabelas do PostgreSQL no schema `gold`, corrigir a leitura via DuckDB para que não buscasse arquivos Delta inexistentes no disco e garantir a renderização dos gráficos de infraestrutura versus desempenho.
- **Onde:** `src/eduinfra/painel.py` (conexão DuckDB ao PostgreSQL via extensão `postgres`, criação de views sobre `dim_escola` e `fato_infra_escola_ano`, fallback de demonstração para a `fato_enem`), `src/eduinfra/cli.py` (registro do subcomando `gerar-painel`) e `README.md` (documentação das instruções de execução local do painel).
- **O que foi aproveitado:** A estrutura dimensional da Gold no PostgreSQL (`dim_escola`, `fato_infra_escola_ano`) e o layout estático responsivo com gráficos em Plotly exportados para a pasta `docs/`.
- **Como foi verificado:** O comando `gerar-painel` foi executado via Docker Compose gerando a visualização gráfica por nível de infraestrutura (Baixa, Média e Alta) controlada por rede de ensino e exibindo o aviso do modo de demonstração enquanto a `fato_enem` real não estava disponível.
- **Quem revisou:** Validação funcional da geração do painel pelo desenvolvedor e verificação dos critérios da entrega E4.

### 2026-11-05 — Refatoração da Auditoria E3 e Limpeza da Demonstração de Defeitos

- **Ferramenta:** Gemini, como assistente de integração e depuração.
- **O que foi pedido:** Corrigir a auditoria E3 para consultar o modelo dimensional normalizado no PostgreSQL no schema `gold` (em vez das tabelas Delta desatualizadas), implementar a limpeza automática da linha injetada durante os testes de demonstração e ajustar as configurações do Docker.
- **Onde:** `tests/test_e3_gold.py` (ajuste dos testes de esquema, unicidade e distribuição com `JOIN` em `dim_escola`, adição da marcação `@pytest.mark.integracao`), `tests/rodar_demonstracao.py` (adição de bloco `finally` com `DeltaTable.delete("situacao = 'ERRO_DE_DOMINIO'")`), `Dockerfile` (`COPY tests ./tests`), `docker-compose.yml` (remoção dos volumes montados de `./src` e `./tests`) e `docs/testes.md` (documentação do procedimento de teste).
- **O que foi aproveitado:** As 6 verificações originais da auditoria E3 (esquema, volume, unicidade, integridade referencial, distribuição e casos sujos do domínio), adaptando as consultas SQL ao schema `gold` do PostgreSQL.
- **Como foi verificado:** Execução da auditoria automática ao fim do `construir-gold` retornando `OK` nos 6 testes (1,569s), e execução do `rodar_demonstracao.py` que comprovou a falha esperada diante do defeito de domínio e executou o rollback limpo no `finally`.
- **Quem revisou:** Apontamentos de revisão por Pedro Vargas (referentes à persistência da linha suja e incompatibilidade de colunas legadas no DuckDB); validação local e documentação atualizada em `docs/testes.md`.

### 2026-11-08 — Recuperação da fila de erros do CDC (issue #58)

- **Ferramenta:** Codex, como assistente de implementação, testes e documentação.
- **Onde:** `recuperacao_cdc.py`, CLI, auditoria, testes de recuperação e evidências
  da issue #58, métricas do CDC e ADR 0007.
- **O que foi pedido:** concluir o checklist e os critérios de aceite da #58,
  preservando os PRs abertos e o trabalho da #48, com aprovação prévia dos dez arquivos.
- **O que foi aproveitado:** reprocessamento pela chave, recibos separados da DLQ,
  aceite explícito por LSN/chave e estado revisado, teste de reentrega e medição
  comparativa com a leitura completa sobre cópia nacional descartável.
- **Como foi verificado:** PostgreSQL e Delta descartáveis; resultados e limites
  em `docs/evidencias/issue-58/reprocessamento.md`.
- **Quem revisou:** Pedro aprovou o escopo; revisão de código pendente. O PR deve
  permanecer Draft até a integração dos PRs #61, #65, #66 e #67 e nova autorização.

### 2026-11-08 — Validação de datas de vistoria (issue #57)

- **Ferramenta:** Codex, como assistente de implementação, testes e documentação.
- **Onde:** migração 0008, leitura da origem em `eventos.py`, testes de datas e
  de resiliência, métricas do CDC, ADR 0007 e evidências da issue #57.
- **O que foi pedido:** concluir o checklist e os critérios de aceite, com aprovação
  prévia dos oito arquivos e das regras de datas.
- **O que foi aproveitado:** validação técnica de datas finitas nos anos 1 a 9999
  em UTC, sem corte arbitrário por ano do Censo; diagnóstico do legado sem alterar
  o histórico e rejeição da publicação completa antes de escrever no Delta.
- **Como foi verificado:** testes de integração em PostgreSQL descartável, migração
  sobre cópia populada e comparação integral do histórico; resultados registrados
  em `docs/evidencias/issue-57/validacao-datas.md`.
- **Quem revisou:** Pedro aprovou o escopo e as regras; revisão do código pendente.
### 2026-11-08 — Vistoria sem item nas janelas de dado atrasado

- **Ferramenta:** Claude (Claude Code, com acesso ao ambiente de execução), como
  assistente de implementação
- **Onde:** `src/eduinfra/janelas.py`, `tests/test_janelas_integracao.py` e
  `docs/dado-atrasado.md`
- **O que foi pedido:** apoio para corrigir a falha relatada no PR #66, em que uma
  vistoria sem item voltava como nova a cada execução das janelas
- **O que foi aproveitado:** o diagnóstico da causa, a condição na consulta das
  candidatas e o teste, revisados por Gabriel
- **Como foi verificado:** o teste novo falhou sem a correção e passou com ela; os 17
  testes das janelas e os 142 de unidade passaram, e a suíte de integração das janelas
  passou duas vezes seguidas com a vistoria sem item dentro da margem
- **Quem revisou:** Pedro Vargas (PR #71)

### 2026-11-08 — Ingestão do ENEM 2024 e junção com o Censo

- **Ferramenta:** Claude (Claude Code, com acesso ao ambiente de execução), como
  assistente de implementação e de escrita
- **Onde:** `src/eduinfra/enem.py`, `ingestao_enem.py`, `cobertura_enem.py`, a
  migração `0008`, a generalização da publicação da Silver (`transformacao.py`) e do
  download (`microdados.py`), os comandos `ingerir-enem` e `medir-cobertura-enem`,
  `tests/test_enem.py`, `tests/test_ingestao_enem.py`, `docs/enem.md` e README
- **O que foi pedido:** implementar a issue de integração do ENEM: conferir o link
  do pacote, verificar a chave `CO_ESCOLA` × `CO_ENTIDADE`, medir a cobertura,
  agregar por escola com critério declarado e generalizar o manifesto
- **O que foi aproveitado:** código, testes e a redação inicial de `docs/enem.md`,
  a revisar. O link foi conferido com a cadeia TLS do ADR 0002 (o 403 era do portal
  `gov.br`, não do servidor de download). A máscara do `CO_ESCOLA` (prefixo `60`,
  escolas com menos de 10 participantes) foi encontrada pela nota 2 do dicionário
  oficial e conferida no arquivo real
- **Como foi verificado:** transformação e cobertura rodadas sobre o ENEM 2024 e o
  Censo 2024 reais (números em `docs/enem.md`, conferidos contra contagens diretas
  no CSV bruto); testes sem banco passando; `mkdocs build --strict` sem erro. No
  Docker: `tests/test_ingestao_enem.py` e `tests/test_ingestao.py` passando (16
  testes), a migração `0008` testada na ida e na volta em banco descartável, e
  `migrar`, `ingerir`, `ingerir-enem` (a segunda execução foi ignorada pelo
  manifesto) e `medir-cobertura-enem` rodados no Compose, com a mesma cobertura da
  evidência; a cadeia TLS do download foi conferida de dentro do contêiner
- **Quem revisou:** Pedro Vargas, no PR #69, que apontou o teste de migração do CDC
  quebrado pelo rename da 0008 e a colisão da revisão 0008 com o #67. O teste foi
  corrigido com a IA (volta à 0007 antes do stamp, mesma linha do #67) e a suíte
  completa passou com a main integrada

### 2026-11-08 — Fonte única de eventos de vistoria (ADR 0008)

- **Ferramenta:** Claude (Claude Code, com acesso ao ambiente de execução), como
  assistente de implementação e de escrita
- **Onde:** `src/eduinfra/eventos.py`, `janelas.py`, `modelo_analitico.py`,
  `frescor.py` e a CLI; `tests/test_fonte_de_eventos.py`,
  `tests/test_fonte_de_eventos_integracao.py` e ajustes nos testes de janelas, Gold
  e frescor; `docs/adr/0008-fonte-canonica-de-eventos.md`, `docs/dado-atrasado.md`,
  `docs/arquitetura.md`, `docs/frescor-e-sla.md` e README
- **O que foi pedido:** resolver a issue de unificação dos caminhos de eventos:
  decidir a fonte canônica, a chave de deduplicação, garantir o evento atrasado na
  janela de `ocorrido_em`, expor uma fonte única para a transformação e testar a
  duplicata entre os caminhos
- **O que foi aproveitado:** a decisão proposta (Delta `eventos_vistoria` como fonte,
  janelas reconciliando por merge na mesma chave, Gold lendo uma cópia versionada em
  `fonte.eventos_vistoria`), código, testes e a redação do ADR 0008, a revisar. A
  mudança reverte a regra do PR #62 no frescor (vistoria sem item deixa de contar
  como pendente), o que precisa da revisão de quem a propôs
- **Como foi verificado:** suíte sem banco (150 testes) e suíte de integração
  inteira (73 testes) passando contra o PostgreSQL do Compose; `publicar-analitico`,
  `processar-janelas`, `demonstrar-atraso`, `cdc`, `construir-gold`, `medir-frescor`
  e `auditar-cdc` rodados no Docker sobre o Censo 2024, com 3.078.139 eventos
  conferidos entre fonte, origem e fato fino. A execução real revelou um erro da
  primeira versão (soma da impressão em ponto flutuante), corrigido e coberto por
  teste; `mkdocs build --strict` sem erro
- **Quem revisou:** Pedro Vargas, no PR #70, que pediu dois ajustes (frescor com
  entrega parcial e item confirmado depois do cabeçalho) e alertou para o volume de
  WAL. As correções foram feitas com a IA: frescor pela chave do evento, cabeçalhos
  sem item pendentes nas janelas e fonte `UNLOGGED` (1.348 MB → 940 MB de WAL por
  construção, medido no Docker), com testes de integração que falham no código
  anterior

### 2026-11-09 — Integração final da validação de datas (issue #57)

- **Ferramenta:** Codex, como assistente de integração e validação.
- **Onde:** migração renumerada para 0009 após o manifesto ENEM 0008,
  `eventos.py`, testes de datas/resiliência e documentação da #57.
- **O que foi pedido:** concluir as pendências do PR #67 preservando a fonte
  canônica, com aprovação explícita dos arquivos e de Hypothesis isolado.
- **O que foi aproveitado:** validação e exportação no mesmo snapshot UTC,
  mantendo o filtro e o esquema dos eventos integrados na main.
- **Como foi verificado:** resultados da suíte integrada, frescor com Gold
  e propriedades registrados nas evidências da issue #57.
- **Quem revisou:** escopo aprovado por Pedro; revisão do código pendente.

### 2026-11-09 — Integração final das transformações (issue #48)

- **Ferramenta:** Codex, como assistente de implementação, testes e documentação.
- **Onde:** ponte de fontes, runner e comparação dbt/SQL, fato ENEM e contratos,
  testes da #48, Compose, configuração de referência e documentação.
- **O que foi pedido:** concluir o checklist e o aceite após a entrada das #44/#45,
  preservando os PRs integrados e as alterações locais; os 18 arquivos e a referência
  temporal foram apresentados e aprovados antes desta etapa. A nota final de
  `docs/enem.md` teve aprovação adicional antes de ser atualizada.
- **O que foi aproveitado:** contrato real de desempenho_escola.parquet, referência
  analítica explícita em 03/11/2024, entrada preservando escolas não encontradas e
  fato somente com correspondência no Censo, preparo UNLOGGED e uso da fonte canônica.
- **Como foi verificado:** testes em bancos descartáveis, igualdade exata das seis
  tabelas de infraestrutura, benchmark com preparo incluído nos dois caminhos,
  execução em exportação sem ambiente/dados locais, grafo dbt e monitoramento do CDC.
  Resultados e limites em `docs/evidencias/issue-48/comparacao.md`.
- **Quem revisou:** Pedro aprovou o escopo e a referência; revisão do código pendente.

### 2026-11-09 — Testes de dados e execuções do orquestrador (issue #50)

- **Ferramenta:** Claude (Claude Code, com acesso ao repositório e ao ambiente Docker local)
- **Onde:** `src/eduinfra/orquestrador.py` (asset `testar_gold`), `tests/test_orquestrador.py`,
  `docs/orquestracao.md`, `docs/evidencias/orquestracao/` e o `uv.lock` do merge com a main, no PR #74
- **O que foi pedido:** completar o PR #74 com o que faltava para a #50: resolver o conflito do
  `uv.lock`, rodar no pipeline os testes de dados que só rodavam dentro do `construir-gold` e
  exercitar de verdade o retry e o backfill
- **O que foi aproveitado:** o asset `testar_gold`, sem retry, depois da Gold; o teste dele; o lock
  refeito a partir do da main, que só acrescenta os 41 pacotes do Dagster sem mudar versão de
  nenhum; as duas execuções e o texto que as registra
- **Como foi verificado:** 10 testes do orquestrador e `dagster definitions validate` passando. O
  retry e o backfill rodaram pelo Dagster num PostgreSQL descartável com amostra, e os logs estão em
  `docs/evidencias/orquestracao/`. O backfill por intervalo de partições pela CLI falhou, porque
  exige política de execução única, e foi feito com uma execução por mês. O pipeline completo, com o
  dbt sobre o Censo, não foi executado nesta etapa
- **Quem revisou:** pendente, no PR #74

### 2026-11-09 — Contradições da documentação da E3 e teste do construir-gold

- **Ferramenta:** Claude (Claude Code, com acesso ao repositório)
- **Onde:** os diagramas do `README.md` e de `docs/arquitetura.md`, `docs/index.md`,
  `docs/projeto.md`, `docs/frescor-e-sla.md`, `src/eduinfra/cli.py` e `tests/test_frescor.py`
- **O que foi pedido:** procurar o que a documentação dizia em contradição com o que está na main
  e com o plano da disciplina, e corrigir só o que fosse comprovável. O monitor tinha pedido para
  tirar o aplicativo dos diagramas
- **O que foi aproveitado:** a remoção do aplicativo dos dois diagramas; o dbt no lugar do DuckDB
  como quem transforma a Gold; a Gold e a E3 deixando de aparecer como previstas; o aviso de que
  `construir-gold` apaga o fato de desempenho do dbt; e a auditoria do `construir-gold` numa
  função, para o teste de unidade não tentar abrir um banco falso
- **Como foi verificado:** cada mudança foi conferida contra a main (#55, #63, #69, #72) e o ADR
  0005. O teste de frescor falhava na main com o comando de `docs/testes.md` e passou depois da
  mudança, com um teste novo para a auditoria que falha. O status dos ADRs 0005 e 0008 não foi
  mudado, porque bate com os próprios arquivos
- **Quem revisou:** pendente (PR)

### 2026-11-09 — Resolução de Erros no CI/CD, Alinhamento do MkDocs e Ajustes na CLI

- **Ferramenta:** Gemini, como assistente de integração e depuração.
- **O que foi pedido:** Corrigir as falhas nos workflows do GitHub Actions (`.github/workflows/docs.yml`), resolver violações de restrições do PostgreSQL ao popular a base sintética de testes, solucionar o conflito de compilação do MkDocs em modo estrito, padronizar a CLI e remover arquivos de build commitados por engano.
- **Onde:** `.github/workflows/docs.yml` (ajuste de `session_replication_role` de `DEFAULT` para `'origin'`, preenchimento das colunas `no_municipio`, `sg_uf` e `co_uf` na inserção do município 11 fictício), `src/eduinfra/painel.py` (alteração do destino do HTML de `index.html` para `painel.html`), `mkdocs.yml` (inclusão de `painel.html` no menu do site), `src/eduinfra/cli.py` (padronização do comando `gerar-painel` com hífen), `uv.lock` (reversão do upgrade indesejado do DuckDB para 1.5.5 via `git checkout`) e remoção da pasta `site/` e caches do rastreamento do Git.
- **O que foi aproveitado:** Os jobs de validação e publicação do GitHub Actions, a CLI integrada da aplicação e o ecossistema de documentação estática do MkDocs.
- **Como foi verificado:** O pipeline no GitHub Actions finalizou com sucesso (status verde), o MkDocs compilou em modo `--strict` sem conflitos e o artefato `docs/painel.html` foi exportado e publicado corretamente no site.
- **Quem revisou:** Code review e apontamentos de integração por Pedrovargas10 e Davi Coelho; correções validadas diretamente nos logs de execução do GitHub Actions.

### 2026-11-10 — Correções e validação do painel (PR #65, issue #53)

- **Ferramenta:** Codex, como assistente de diagnóstico, implementação e testes.
- **Onde:** `src/eduinfra/painel.py`, testes do painel e da auditoria Gold, workflow
  de documentação, README e navegação MkDocs. Os sete arquivos foram aprovados
  previamente por Pedro; dependências e migrações só foram executadas em ambiente
  de validação separado, sem alterar `pyproject.toml` ou `uv.lock`.
- **O que foi pedido:** corrigir o erro do CI e os bloqueios confirmados na revisão,
  preservando o trabalho local e sem publicar revisões antes de conversar com Pedro.
- **O que foi aproveitado:** consulta psycopg com `public.vistoria_item`, itens
  extraídos do JSON da SCD pela chave temporal do fato ENEM, seleção de ano,
  separação de estados desconhecidos/em obra/inutilizáveis, n somente de escolas
  com nota válida e cobertura incluindo as escolas ENEM sem Censo. O workflow usa
  fontes reais e publica o mesmo artefato validado, com conferência do HTML.
- **Como foi verificado:** dez testes do gerador/CLI passaram no host e no Docker;
  os seis testes da auditoria Gold passaram contra dados reais. O Compose
  `eduinfra65-aceite10`, com banco e volumes novos, baixou Censo e ENEM oficiais
  e concluiu 13 modelos e 26 testes dbt (PASS=39, sem WARN/ERROR/SKIP). A base
  contém 181.065 escolas do Censo, 29.400 escolas ENEM na entrada e 25.179 na Gold
  (85,6% de cobertura, 4.221 sem Censo). Os oito gráficos foram gerados; contagens,
  médias e desvios dos 51 grupos de desempenho dos sete itens coincidiram com
  consultas independentes no PostgreSQL da Gold nacional. `mkdocs build --strict`,
  inclusão do painel no menu, igualdade do HTML no site e checksum passaram.
  O CDC permaneceu saudável, com slot `reserved`. O deploy externo não foi
  executado nessa validação; depende da integração e execução do workflow.
- **Quem revisou:** escopo e validação isolada aprovados por Pedro; alterações
  preparadas para revisão humana.

- **Limpeza de escopo aprovada posteriormente:** `docs/testes.md` e
  `tests/rodar_demonstracao.py` restaurados exatamente à main para preservar
  a entrega da #63. A demonstração restaurada detectou o defeito intencional
  no banco descartável e removeu a linha; a Gold terminou com a mesma contagem
  de 3.078.105 eventos e zero linhas com `ERRO_DE_DOMINIO`.


### 2026-11-10 — Integração final da recuperação CDC (PR #68, issue #58)

- **Ferramenta:** Codex, como assistente de integração e validação.
- **O que foi pedido:** concluir a #58 após as integrações de #61, #65, #66
  e #67, preservando os critérios de aceite e aguardando autorização para publicar.
- **Onde:** resolução dos conflitos em `src/eduinfra/cli.py`, `docs/metricas-cdc.md`,
  ADR 0007 e este registro; atualização das evidências da #58. Os cinco arquivos
  e a validação isolada foram aprovados previamente por Pedro.
- **O que foi aproveitado:** integração da main `7912e44`, preservando os comandos
  do painel/ENEM/otimização e a regra de datas. A recuperação e seus testes não
  precisaram de alterações funcionais.
- **Como foi verificado:** 69 testes direcionados e 360 testes da suíte completa
  passaram, sem skips, incluindo Hypothesis e frescor. A auditoria Gold foi
  executada antes dos cenários que inserem vistorias. A cópia PostgreSQL isolada
  preservou as 181.148 vistorias no upgrade 0007→0009. Gold: 13 modelos e 26 testes,
  PASS=39, sem WARN/ERROR/SKIP; painel gerado. A medição repetida leu 17 itens
  no seletivo contra 3.080.009 no completo, medianas de 1,319 s e 2,847 s;
  repetição sem novas recuperações e sem pendências. Evidências registram também
  a falha inicial de frescor sob carga concorrente e as repetições aprovadas,
  sem flexibilizar o SLA. Fontes oficiais Silver foram reutilizadas localmente;
  a origem copiada contém resíduos sintéticos de testes.
- **Quem revisou:** escopo aprovado por Pedro; publicação e revisão humana pendentes.

### 2026-11-10 — Implementação do Painel Analítico E4 e Ajustes na Auditoria Gold

* **Ferramenta:** Gemini, como assistente de integração e depuração.
* **O que foi pedido:** implementar o gerador do painel analítico (E4) e corrigir a suíte de testes da auditoria Gold (E3), resolvendo os apontamentos da revisão sobre contratos de dados, dependência do PostgreSQL e quebras de pipeline no GitHub Actions.
* **Onde:** `src/eduinfra/cli.py` (registro do comando `gerar-painel`), `.github/workflows/docs.yml` (injeção de `.env`, mock do município com `co_uf`, publicação analítica e ingestão do ENEM), `src/eduinfra/painel.py` (consumo da tabela `fato_desempenho_escola_ano` e exportação para `painel.html`), `tests/test_e3_gold.py` (DuckDB anexado ao PostgreSQL) e `tests/rodar_demonstracao.py` (injeção e limpeza de defeito com bloco `finally`).
* **O que foi aproveitado:** a orquestração do Docker Compose e do MkDocs. A montagem local de volumes foi substituída pelo empacotamento (`COPY tests ./tests`) para espelhar o ambiente de produção, preservando os mesmos critérios originais da auditoria E3.
* **Como foi verificado:** a auditoria E3 executou os 6 testes lendo diretamente o banco relacional (comparando volume com a origem OLTP). O script de demonstração injetou a situação `ERRO_DE_DOMINIO`, falhou o teste apropriado e limpou o banco em seguida. O GitHub Actions executou `validar` e `publicar` com sucesso após injeção das variáveis de ambiente simuladas, gerando o artefato `painel.html` aprovado no modo estrito do MkDocs.
* **Quem revisou:** apontamentos técnicos e cenários de regressão levantados por `Pedrovargas10` e colaboradores; correções testadas, CI verde e merjado.

### 2026-11-22 — Definição única e versionada das métricas 

- **Ferramenta:** Claude.
- **O que foi pedido:** levantamento das métricas que já existiam no projeto, calculadas
  no painel da E3, e um rascunho inicial das definições da #82.
- **Onde:** `metricas/*.yml`, `docs/metricas.md`, `tests/test_metricas.py`; a etapa
  `testar_gold` de `src/eduinfra/orquestrador.py` passou a rodar o teste de completude
  (com o ajuste em `tests/test_orquestrador.py`); `Dockerfile`, `mkdocs.yml` e
  `docs/testes.md`.
- **O que foi aproveitado:** o levantamento das regras do painel (média por escola,
  supressão com menos de 10 escolas, comparação dentro da rede) e o rascunho das
  fórmulas em SQL, traduzidas do cálculo em JavaScript do painel. Lucas decidiu o
  formato final (arquivos yml com a fórmula em SQL, versão e histórico no próprio
  arquivo em vez de um `CHANGELOG.md` separado), cortou os textos explicativos e os
  campos sem uso, definiu os tópicos e o conteúdo de `docs/metricas.md` e executou as
  fórmulas no banco do projeto. A `prioridade_vistoria` segue como rascunho para o ETL
  reverso, com cortes a confirmar pelo grupo.
- **Como foi verificado:** `uv run pytest -m "not integracao"` aprovado; `mkdocs build
  --strict` sem avisos novos; fórmulas SQL executadas no banco do projeto.
- **Quem revisou:** lucasarruda9.

## 2026-11-24 — Camada semântica e ADR de consumo (#83 / #7)

- **Ferramenta:** Codex.
- **Pessoa responsável:** Pedrovargas10.
- **Pedido:** comparar uma ferramenta de métricas com views PostgreSQL, expor a
  interface nome/filtros e registrar a decisão de consumo e ETL reverso.
- **O que foi aproveitado:** protótipos MetricFlow/PostgreSQL e catálogo executável,
  publicador transacional, contrato SQL/Python/CLI, etapa após dbt no Dagster,
  testes de filtros/supressão e ADR 0006 proposto com perdas e gatilhos de revisão.
- **Autorização:** bancada isolada, dependências experimentais e PostgreSQL
  descartável aprovados pelo usuário; regras gerais permitem os arquivos da tarefa.
- **Como foi verificado:** comparação A/B em seis cenários e cinco repetições,
  incluindo mudança isolada do mínimo; testes de integração sobre fixture sintética,
  oráculo Python independente e testes do grafo Dagster. Evidências e comandos em
  `docs/evidencias/issue-83/`. O painel de outro integrante não foi migrado nesta branch.
- **Limites:** sem validação de carga nacional/concorrência, usabilidade humana,
  escrita de ETL reverso ou tamanho final de imagem com MetricFlow; o custo instalado
  foi comparado em venvs. A prioridade de vistoria continua como rascunho.
- **Quem revisou:** revisão humana pendente; ADR proposto para a Squad.

## 2026-11-24 — Corrigir a checagem do painel no CI (#103)

- **Ferramenta:** Codex.
- **Pessoa responsável:** Pedrovargas10.
- **Pedido:** investigar e corrigir a falha do CI, conferindo também o estado dos demais PRs.
- **O que foi aproveitado:** troca da busca pelo título antigo por três marcadores
  funcionais do HTML: dados, cálculos e gráfico de relação. Mantém a geração real
  do painel, a checagem de arquivo não vazio e as demais validações do workflow.
- **Como foi verificado:** a checagem antiga falhou sobre o HTML atual; a nova
  passou. Remover cada componente, ou fornecer apenas o título antigo sem o painel,
  continuou retornando falha. Testes do painel: 13 aprovados e quatro ignorados
  pela ausência de Node no contêiner. `git diff --check` sem erros.
- **Limites:** o resultado integral no GitHub depende da nova execução após o push.
  O #104 apresentou a mesma falha do título antigo; o #101 falhou antes, na
  inicialização dos papéis, conforme registrado no review.
- **Quem revisou:** revisão humana pendente.
### 2026-11-23 — Reorganização do src/ e dos testes em pacotes (issues #96 e #97)

- **Ferramenta:** Claude Code, como assistente de refatoração.
- **O que foi pedido:** executar o mapa de pacotes da #96 e a verificação da #97: mover os módulos de
  `src/eduinfra` e de `tests/`, reescrever os imports, dividir a CLI por pacote e checar os caminhos
  citados nos documentos.
- **Onde:** pacotes `nucleo`, `origem`, `ingestao`, `lake`, `cdc`, `gold`, `consumo` e `experimentos`;
  `cli.py` e um `comandos.py` por pacote; `scripts/verificar_caminhos.py`; workflows `docs.yml` e
  `caminhos.yml`; `docs/estrutura-do-codigo.md`, README e caminhos citados em `docs/`.
- **O que foi aproveitado:** a movimentação com `git mv`, a reescrita dos imports, a divisão da CLI e os
  testes de CLI, de dependência entre pacotes e de caminhos. Artur aprovou os ajustes ao mapa da #96
  (pontos de entrada na raiz, sufixo `_cdc` mantido, `docs/` no mesmo lugar) e definiu a entrega em duas
  branches. As entradas antigas deste registro e do diário não foram alteradas.
- **Como foi verificado:** `eduinfra --help` idêntico ao da main; suíte sem banco com o resultado da main
  mais os testes novos; os 160 testes de integração num PostgreSQL descartável iguais aos da main, teste
  a teste (130 passaram; as 14 falhas de ambiente são as mesmas); `mkdocs build --strict` e script de
  caminhos sem acusação. `docker compose up --build` não executado.
- **Quem revisou:** Artur (plano e resultados das verificações); revisão de outro membro da squad pendente.

### 2026-11-23 — Tabelas de consumo da Gold e painel (issues #94 e #95)

- **Ferramenta:** Claude Code, como assistente de modelagem e implementação.
- **O que foi pedido:** publicar na Gold tabelas já agregadas para a pergunta de gestão, fazer o painel
  ler só essas tabelas, sem cálculo no navegador, e levantar antes as práticas de referência para a
  camada Gold e para a estrutura de projetos dbt.
- **Onde:** `transformacao/models/intermediate/int_desempenho_escola*.sql`,
  `transformacao/models/marts/gestao/` (sete tabelas de consumo e a exposição do painel), variáveis
  `minimo_escolas` e `faixas_de_desempenho` em `transformacao/dbt_project.yml`, seis testes de dados em
  `transformacao/tests/`, `src/eduinfra/consumo/painel.py`, `tests/consumo/test_painel.py`,
  `tests/gold/test_gestao_dbt.py`, workflow de documentação, README e `docs/modelo-analitico.md`.
- **O que foi aproveitado:** os modelos de `marts/gestao`, os testes e o painel reescrito, seguindo o
  padrão de estrela como núcleo e tabelas de consumo por cima (guia de estrutura do dbt e documentação
  de medallion da Databricks). Artur definiu o que o painel precisa responder a partir da crítica da
  docência e aprovou o desenho das tabelas. A faixa alta e a baixa usam o quintil dentro da rede,
  sugerido na #94, e ainda precisam de confirmação do grupo. Pendentes: na #94, comparação por área e
  localização e UF como características; na #95, lista de escolas com CSV e teste de uso com duas pessoas.
- **Como foi verificado:** `dbt parse` com e sem ENEM; `dbt build` num PostgreSQL descartável com 60
  escolas sintéticas de resultado conhecido, conferindo a diferença com e sem biblioteca, os quintis,
  o perfil das faixas e a supressão de grupos pequenos; painel gerado dessa Gold sem nome de escola;
  integração completa com 136 testes passando, contra 130 na main, e as mesmas 14 falhas de ambiente;
  suíte sem banco e `mkdocs build --strict` passando. O painel ainda não foi gerado com os dados reais.
- **Quem revisou:** Artur (desenho das tabelas e resultados das verificações); revisão de outro membro da
  squad pendente.

### 2026-11-23 — Perfil por área, características além dos itens e lista de escolas (issues #94 e #95)

- **Ferramenta:** Claude Code, como assistente de implementação.
- **O que foi pedido:** fechar o que faltava nas duas issues antes de abrir a PR. Na #94, comparar o perfil
  por área da prova e incluir localização, UF e número de itens como características. Na #95, a lista de
  escolas das duas faixas com CSV, a frase de onde olhar primeiro, um glossário e cores que não dependam só
  do matiz.
- **Onde:** `transformacao/models/intermediate/int_faixa_por_area.sql`, `perfil_alto_baixo_desempenho.sql` e
  `escola_desempenho_infra.sql` em `transformacao/models/marts/gestao/`, `gestao.yml`, o teste
  `perfil_alto_baixo_coerente`, `src/eduinfra/consumo/painel.py`, `tests/consumo/test_painel.py`,
  `tests/gold/test_gestao_dbt.py`, README e `docs/modelo-analitico.md`.
- **O que foi aproveitado:** o perfil com grão de rede, área e característica, a lista com supressão da faixa
  pequena e o CSV com proteção contra fórmula. Artur decidiu que a PR só fecha as issues com esses itens
  feitos. "Pelo menos metade dos itens" como medida de quantidade de itens foi escolha nossa e entra na
  revisão do grupo. Ficam fora do código o teste de uso com duas pessoas (#95) e a leitura pela camada
  semântica (#94, depende das #82 e #83).
- **Como foi verificado:** testes do painel com Node (13 passando), incluindo ordem e supressão da lista, CSV
  com acento e nome começando por sinal de igual, e perfil seguindo a área do filtro; `dbt build` no
  PostgreSQL descartável com Matemática invertida em relação à média geral, conferindo que o perfil de
  Matemática dá a diferença oposta.
- **Quem revisou:** Artur; revisão de outro membro da squad pendente.

## 2026-11-24 — Experimento de cache de fontes no CI

- **Ferramenta:** Codex.
- **Pessoa responsável:** Pedrovargas10.
- **Pedido:** testar redução no tempo de espera do CI, mantendo a validação da Gold.
- **O que foi aproveitado:** testes rápidos antes da carga nacional, preparo separado
  das fontes, cache apenas dos ZIPs públicos e relatório de tempos/hashes. O override
  do Compose liga o cache ao caminho usado pelos leitores, sem cache de banco ou Gold.
- **Como foi verificado:** testes com servidor HTTP real local, cache vazio/restaurado
  e entrada inválida; configuração efetiva do Compose; extração dos ZIPs nacionais
  com rede desativada e volume original somente de leitura. Evidências em
  `docs/evidencias/ci-cache-fontes/`. Testes direcionados: 15 aprovados e quatro skips
  por ausência de Node. A suíte completa não coletou por ausência do extra Hypothesis.
- **Limites:** ganho total remoto ainda depende de execuções fria/quente no GitHub.
  A reorganização da suíte geral atribuída ao Davi na #99 não foi implementada aqui.
- **Quem revisou:** revisão humana pendente.

## 2026-11-24 — Corrigir propriedade da pasta de cache (#105)

- **Ferramenta:** Codex.
- **Pessoa responsável:** Pedrovargas10.
- **Pedido:** continuar a comparação real do tempo do CI.
- **Diagnóstico:** a primeira execução passou sem cache; a tentativa de restauração
  encontrou a chave, mas falhou com `Permission denied`, pois o primeiro contêiner
  havia criado o bind como root. A tentativa 2 foi cancelada e excluída da medição.
- **O que foi aproveitado:** criação antecipada dos diretórios como usuário do runner,
  sem chmod amplo ou alteração dos modelos/leitores. Teste de regressão com dois
  usuários reproduziu o erro antes da correção e passou depois. A conferência dos
  hashes dos ZIPs de teste foi reforçada com valores calculados das entradas HTTP.
- **Limites:** a medição com restauração corrigida ainda está pendente; o commit de
  cada execução será registrado para não atribuir equivalência a revisões distintas.
- **Quem revisou:** revisão humana pendente.

## 2026-11-24 — Disponibilizar o workflow ao teste de permissões (#105)

- **Ferramenta:** Codex.
- **Pessoa responsável:** Pedrovargas10.
- **Diagnóstico:** o teste de regressão leu o checkout completo na bancada local,
  mas a imagem da aplicação não copia `.github`; a execução real falhou antes da
  carga com `FileNotFoundError`. Essa tentativa não entra na comparação de tempos.
- **O que foi aproveitado:** bind somente de leitura dos workflows na etapa de
  testes, mantendo a imagem e os serviços de produção sem esse arquivo adicional.
- **Como foi verificado:** reproduzido o erro com os mesmos diretórios da imagem;
  com o bind explícito, os 16 testes direcionados passaram (quatro skips por Node).
- **Quem revisou:** revisão humana pendente.

## 2026-11-24 — Consolidar a medição real de cache do CI (#105)

- **Ferramenta:** Codex.
- **Pessoa responsável:** Pedrovargas10.
- **Resultado:** execução fria aprovada em 974 s; execução com restauração funcional
  aprovada em 329 s, economia observada de 66,2%. Preparo de fontes: 559 s para 13 s,
  mais 3 s de restauração. Os ZIPs e tamanhos dos CSVs coincidiram.
- **Verificação:** logs e metadados do GitHub preservados em JSON; `git diff`
  confirmou leitores, modelos, Compose e dependências iguais. Gold, auditoria,
  painel e site passaram. As duas tentativas de diagnóstico foram excluídas.
- **Limites:** uma amostra válida por cenário, em revisões diferentes pelas correções
  de diretórios/montagem do teste; sem promessa de duração fixa. Reuso entre PRs
  depende de integrar o workflow e semear o cache na main.
- **Quem revisou:** revisão humana pendente.

### 2026-11-24 — Atualização da reorganização com a main (PR #107)

- **Ferramenta:** Claude Code, como assistente de integração.
- **O que foi pedido:** resolver os conflitos do PR #107 com a main depois do merge do #98 e do #105.
- **Onde:** `AI-USAGE.md`, `docs/testes.md`, `.github/workflows/docs.yml`, `src/eduinfra/orquestrador.py`,
  `tests/test_orquestrador.py`, `tests/test_metricas.py`, `tests/test_preparar_fontes_ci.py`,
  `transformacao/scripts/preparar_fontes_ci.py`, `scripts/verificar_caminhos.py` e `README.md`.
- **O que foi aproveitado:** a junção dos dois lados de cada conflito, os imports e caminhos dos arquivos novos
  da main apontando para os pacotes, a pasta `docs/evidencias/` fora do verificador de caminhos e a correção do
  módulo da auditoria no README.
- **Como foi verificado:** script de caminhos sem acusação; suíte sem banco com 241 testes aprovados e a mesma
  falha de codificação no Windows que a main já tem em `test_cli_exporta_dados_e_calculos_reais_sem_duplicar_perfis_ou_anos`;
  `eduinfra --help` executado. Testes de integração e `docker compose up --build` não executados.
- **Quem revisou:** revisão de outro membro da squad pendente.

### 2026-11-24 — Atualização do painel com a reorganização atualizada (PR #108)

- **Ferramenta:** Claude Code, como assistente de integração.
- **O que foi pedido:** resolver os conflitos do PR #108 com a branch do #107, que recebeu a main.
- **Onde:** `AI-USAGE.md` e `.github/workflows/docs.yml`.
- **O que foi aproveitado:** a junção das entradas em ordem de data e, no workflow, a conferência do painel
  por componentes que veio da main, trocando o `grafico-relacao`, que o painel novo não tem, pelo
  `grafico-perfil`.
- **Como foi verificado:** suíte sem banco com 238 testes aprovados e script de caminhos sem acusação.
  Testes de integração não executados.
- **Quem revisou:** revisão de outro membro da squad pendente.

### 2026-11-24 — Revisão dos gatilhos do ADR 0003 depois da E3 (issue #4)

- **Ferramenta:** Claude Code, como assistente de revisão.
- **O que foi pedido:** conferir se o ADR 0003 atende ao guia e à rubrica de ADR da disciplina e
  trazê-lo para a main atual.
- **Onde:** `docs/adr/0003-armazenamento.md`, `docs/adr/README.md` e este registro.
- **O que foi aproveitado:** a conferência de cada gatilho contra o código da main e a seção de revisão
  com o resultado. A medição e a decisão de 2 de novembro não mudaram.
- **Como foi verificado:** leitura do `fontes_transformacao.py`, do `cli.py`, do `orquestrador.py` e do
  `fluxo_cdc.py` na main para saber quem lê cada tabela Delta e se a compactação está agendada;
  `tests/test_formatos_de_tabela.py` com 11 testes aprovados e os 3 de Iceberg ignorados sem o PyIceberg.
  Os gatilhos de tamanho de arquivo não foram medidos.
- **Quem revisou:** Artur Mendonça Arruda; aguarda revisão da Squad.

### 2026-11-25 — Integração da issue #86 com a reorganização de pacotes (PR #107)

- **Ferramenta:** Claude Code, como assistente de integração.
- **O que foi pedido:** adaptar o controle de acesso da issue #86 e os ajustes do PR #101 ao código atual,
  mantendo a integração com a branch `refactor/pacotes-src`, que já contém o #108, e com os PRs #106 e #109.
- **Onde:** worktree `feat/controle-acesso-integrado`, criada de `origin/refactor/pacotes-src` com merge de
  `origin/main`; pacote `src/eduinfra/seguranca/`, migração `0010`, papéis nos serviços do Compose,
  CLI, orquestrador, transformação dbt, documentação, CI e testes movidos para os pacotes correspondentes.
- **O que foi aproveitado:** os papéis de privilégio mínimo e a RLS da #86, a anonimização da #106,
  os módulos de comparação da #109 em `experimentos/`, e os modelos de gestão e o painel da #108. O painel
  passou a ler apenas a Gold, sem depender de `entrada_transformacao`, para funcionar como `eduinfra_painel`.
- **Como foi verificado:** `python -m compileall`, `scripts/verificar_caminhos.py`, `docker compose config`
  com os perfis `admin` e `analitico`, `mkdocs build --strict` com `docs/painel.html` gerado, suíte sem
  banco com 258 testes aprovados e 4 skips, migração 0010, preparo do slot CDC, `dbt build` com 66/66 nós,
  auditoria da Gold, 16 testes de integração de acesso, 3 de anonimização e geração do painel como
  `eduinfra_painel`, tudo em contêineres com a porta PostgreSQL alternativa 55432. A primeira tentativa
  da transformação falhou por margem insuficiente do slot e passou após o CDC drenar a carga inicial;
  o teste de CDC da suíte de acesso precisou de `tecnico_id`, `origem` válida e limpeza com superusuário.
- **Quem revisou:** revisão de outro membro da squad pendente.

### 2026-11-25 — Acoplamento das branches do PR #110 sem perder o controle de acesso

- **Ferramenta:** Claude Code, como assistente de integração.
- **O que foi pedido:** comparar as branches do PR #110 — `refactor/pacotes-src` (base) e
  `feat/controle_acesso` (head) — e integrá-las preservando o controle de acesso da issue #86,
  objetivo principal da branch.
- **Onde:** merge de `origin/refactor/pacotes-src` em `feat/controle_acesso` com resolução `-X ours`
  e este registro.
- **O que foi aproveitado:** o merge-base `f38633e` e o `git diff` mostraram que o commit `00b536e`
  já tinha reaplicado manualmente o refactor de pacotes e os PRs #106, #108 e #109. Por isso o Git
  apontava 18 conflitos aparentes (12 de conteúdo e 6 de `add/add`) em arquivos como `cli.py`,
  `README.md`, `AI-USAGE.md`, `mkdocs.yml`, `docs/testes.md` e comandos dos pacotes. A simulação
  `git merge-tree --write-tree -X ours feat/controle_acesso origin/refactor/pacotes-src` deu zero
  conflitos e árvore idêntica à do head, então a resolução manteve integralmente
  `src/eduinfra/seguranca/`, a migração `0010`, `docs/controle-de-acesso.md` e `tests/seguranca/`.
- **Como foi verificado:** o merge foi feito sem conflitos e a árvore do commit resultante é igual à
  de `00b536e`, confirmando que nenhum arquivo do controle de acesso foi perdido; `git diff --check`
  e `scripts/verificar_caminhos.py` sem acusação; suíte sem banco com 258 testes aprovados, 4 skips
  e 42 subtests. Testes de integração, Docker e dbt não refeitos nesta etapa.
- **Quem revisou:** revisão de outro membro da squad pendente.
## 2026-11-27 — Integrar a main no PR #103

- **Ferramenta:** Codex.
- **Pessoa responsável:** Pedrovargas10.
- **Pedido:** resolver os conflitos do PR #103 e conferir o motivo do Draft.
- **O que foi aproveitado:** integração da main preservando o workflow de cache
  do #105, as regras de ignore, os registros anteriores de IA e os comandos de
  métricas e anonimização na CLI. Os ADRs 0003 e 0006 permanecem no índice.
- **Como foi verificado:** 28 testes de semântica em PostgreSQL isolado, dez testes
  de orquestração em imagem existente, testes do catálogo, painel e preparo das
  fontes; comandos preservados no help e `mkdocs build --strict` aprovado usando
  o painel HTML local existente. Não foi reconstruída a Gold nacional.
- **Limites:** CI remoto ainda depende de commit e push aprovados. O controle de
  acesso do #101 foi substituído pelo #110 e não faz parte desta integração;
  criação/propriedade do schema metricas e concessões continuam exigindo
  validação conjunta antes da integração dos papéis. O ADR 0006 segue proposto.
- **Recursos:** bancada PostgreSQL parada após os testes; contêiner de validação
  efêmero, sem instalar dependências e com limite de CPU e memória.
- **Quem revisou:** revisão humana pendente.

## 2026-11-27 — Atender à revisão técnica do PR #103

- **Ferramenta:** Codex.
- **Pessoa responsável:** Pedrovargas10.
- **Pedido:** conferir e corrigir os apontamentos da revisão do Davi.
- **O que foi aproveitado:** publicação pelo papel dbt, funções de leitura com
  contexto fixo e permissões explícitas, bases internas restritas, preparação
  administrativa de objetos antigos, hash dos SQLs, validação de município,
  disponibilidade de infraestrutura sem ENEM e remoção de funções desativadas.
  Catálogo atualizado para 1.2.0; fórmulas das quatro métricas preservadas.
- **Testes:** regressões reproduziram antes da correção três SQLs ausentes do
  hash, município inexistente, catálogo vazio e função desativada remanescente.
  PostgreSQL novo com publicação legada, migração 0010 do #110 e publicação de
  rotina: 63 testes e 42 subtestes passaram sem skips, em imagem já existente.
- **CI:** job independente com fixture sintética, snapshot explícito da migração
  e falha em caso de skips; disparos incluem semântica, catálogo e testes.
  A publicação do site passa a depender dos dois jobs de validação.
- **Evidências:** a conclusão da mudança de regra foi restringida à supressão da
  média; os tempos originais A/B não foram medidos novamente nem apresentados
  como tempos da implementação revisada. ADR e documentação corrigidos.
- **Limites:** validação remota depende de commit/push autorizados; preservar no
  merge do #110 a preparação administrativa na CLI reorganizada. O acesso direto
  à Gold concedido pelo #110 é separado da proteção da interface semântica.
  ETL reverso e adoção do ADR pela Squad continuam nas respectivas entregas.
- **Recursos:** testes locais com CPU/memória limitadas; PostgreSQL descartável
  encerrado ao fim; nenhuma dependência instalada.
- **Quem revisou:** revisão humana pendente.

### Validação final da revisão do #103

- Suíte sem integração: 232 aprovados, sete skips opcionais (PyIceberg/Node) e
  42 subtestes. Os 17 testes do painel passaram no host com Node, sem skips.
- Hypothesis e extensões DuckDB vieram do cache local já existente, somente para
  leitura; nenhuma dependência foi instalada. Antes disso, a coleta sem Hypothesis
  e os testes Delta sem extensão/rede falharam por configuração da bancada.
  Um subprocesso ainda usava o código antigo da imagem; o PYTHONPATH do checkout
  foi propagado e a suíte foi executada novamente, sem falhas.
- Revisão independente somente leitura encontrou execução duplicada da 0010 no
  preparador após o merge do #110. A migração passou a ser administrada pelo Alembic
  numa cópia temporária, com a publicação legada antes da 0010 e sem reaplicação
  na segunda chamada. Preparação repetida e 63 testes passaram sem skips.
- Evidências em docs/evidencias/issue-83/validacao-contrato-103.txt e
  docs/evidencias/issue-83/validacao-unitarios-103.txt. Banco e contêineres encerrados.
### 2026-11-28 — Atualização da reorganização com a main depois do #106 e do #109 (PR #107)

- **Ferramenta:** Claude Code, como assistente de integração.
- **O que foi pedido:** resolver os conflitos do PR #107 com a main, que recebeu a anonimização do técnico (#106) e o ADR 0003 (#109).
- **Onde:** `AI-USAGE.md`, `docs/testes.md`, `docs/estrutura-do-codigo.md`, `docs/lgpd.md`, `docs/adr/0003-armazenamento.md`,
  `src/eduinfra/cli.py`, `src/eduinfra/origem/comandos.py`, `src/eduinfra/origem/anonimizacao.py`, os quatro módulos da
  medição do ADR 0003 em `src/eduinfra/experimentos/` e os testes correspondentes em `tests/origem/` e `tests/experimentos/`.
- **O que foi aproveitado:** a junção das entradas deste registro, o comando `anonimizar-tecnico` registrado no pacote
  `origem`, os módulos novos movidos para `origem` e `experimentos` com os imports e caminhos citados atualizados.
- **Como foi verificado:** suíte sem banco com 249 testes aprovados e 4 ignorados, script de caminhos sem
  acusação e `eduinfra --help` listando o `anonimizar-tecnico`. Os testes de integração da anonimização e o
  `docker compose up --build` não foram executados nesta atualização.
- **Quem revisou:** revisão de outro membro da squad pendente.

### 2026-11-28 — Auditoria da Gold como módulo de produção

- **Ferramenta:** Claude Code.
- **Pessoa responsável:** ArtyMend07, que aprovou o escopo, exigiu os testes antes do push e revisou e
  ajustou o resultado.
- **O que foi pedido:** levar a auditoria da Gold para o pacote, limpar sobras da reorganização e, em
  2026-11-30, resolver os conflitos com a main e testar o resultado.
- **Onde:** `gold/auditoria.py`, `auditar-gold`, `testar_gold`, `docs.yml`, limpeza em `origem`, testes,
  documentos e os seis arquivos com conflito, incluindo `cli.py` e este registro.
- **O que foi aproveitado:** as seis verificações no pacote, com testes das regras, e a integração com a main,
  com o `testar_gold` depois do `publicar_metricas`.
- **Como foi verificado:** depois do #117 e do #118, 317 testes sem banco e 38 no Docker passaram. Antes deles,
  passaram o dbt com os dados reais, os testes de integração e quatro etapas do Dagster, depois de remover dos
  dados isolados as sobras de um teste de acesso. O `auditar-gold` também reprovou uma linha inválida. Falta
  testar as outras etapas do Dagster, todas juntas, e o `rodar_demonstracao.py`.
- **Quem revisou:** Artur; Pedrovargas10, só até o commit 8dedb73. A revisão da versão atual por outro
  membro da squad está pendente.

### 2026-11-28 — Barras de menor desempenho no painel

- **Ferramenta:** Claude Code.
- **Pessoa responsável:** ArtyMend07, que pediu a conferência do painel com os dados reais e a correção, e
  revisou e ajustou o resultado.
- **O que foi pedido:** conferir o painel e corrigir as barras que não apareciam.
- **Onde:** `src/eduinfra/consumo/painel.py` e `tests/consumo/test_painel.py`.
- **O que foi aproveitado:** a cor de fundo da hachura e um teste dessa configuração.
- **Como foi verificado:** o teste falhou antes da correção e passou depois. Com os dados reais, as barras
  apareceram nos dois gráficos. A troca de filtros não foi testada.
- **Quem revisou:** Artur; Pedrovargas10, só até o commit 8dedb73. A revisão da versão atual por outro
  membro da squad está pendente.

## 2026-11-28 — Rebase da camada semântica sobre o refactor/pacotes-src

- **Ferramenta:** Codex.
- **Pessoa responsável:** Pedrovargas10.
- **Pedido:** adaptar o PR #103 à main que já contém o #107, sem duplicar a CLI nem o orquestrador.
- **O que foi aproveitado:** `semantica` virou pacote com `comandos.py`, o `preparar_acesso` passou a ser
  chamado pelo hook de `origem.migrar` e a consulta passou a usar `DATABASE_URL_ANALISE` com fallback para
  `DATABASE_URL`. O grafo do Dagster manteve `publicar_metricas` entre a Gold e os testes, com o caminho
  `tests.gold.test_e3_gold`. A única exceção de dependência é administrativa e está documentada.
- **Como foi verificado:** suíte sem integração com 256 testes aprovados, quatro skips opcionais e 42
  subtestes; `scripts/verificar_caminhos.py` sem acusação. Testes de integração e CI remoto não refeitos
  nesta etapa.
- **Quem revisou:** revisão humana pendente.

## 2026-11-28 — Integração do controle de acesso e da suíte no CI (#110 e #99)

- **Ferramenta:** Codex.
- **Pessoa responsável:** daviegito.
- **Pedido:** levar o #110 para a main com o #103 já integrado e incorporar a #99 ao mesmo PR.
- **O que foi aproveitado:** papéis/RLS/migração 0010, `DATABASE_URL_ANALISE` para `consultar-metrica`
  e `DATABASE_URL_TRANSFORMACAO` para publicar, senhas dos papéis no serviço `carga`, `cdc` voltou a
  depender de `carga` concluída, e o orquestrador combinou `preparar_slot_cdc` com `publicar_metricas`.
  A #99 entrou com `testes.yml` (Node no host), falha do painel sem Node no CI, prazo do Hypothesis
  declarado e `docs/testes.md` com o que roda em cada workflow.
- **Como foi verificado:** cinco execuções seguidas da suíte sem integração com 264 aprovados, quatro
  skips opcionais e 42 subtestes; os 13 testes do painel passaram com Node e nenhum ignorado;
  `scripts/verificar_caminhos.py`, `mkdocs build --strict` e `docker compose config` sem acusação.
  Testes de integração com banco, `docker compose up --build` e execução remota dos workflows não
  refeitos nesta etapa.
- **Quem revisou:** revisão humana pendente.

### 2026-11-28 — Correção do CI do #110 e alinhamento do slot com a #103

- **Ferramenta:** Codex.
- **Pessoa responsável:** daviegito.
- **Pedido:** corrigir as falhas dos workflows após integrar #110 e #99 e adotar para o slot do CDC
  o comportamento da #103, compatível com os PRs #113 e #114, sem fazer push.
- **O que foi aproveitado:** o passo explícito `preparar-slot-cdc` saiu do `docs.yml`;
  `publicar_linha_de_base` cria o slot via `eduinfra_cdc` quando ele não existe, depois da ingestão
  e antes da linha de base. `hypothesis` passou de `dev_extra` para o grupo `dev`, com `uv.lock`
  ajustado ao mínimo necessário.
- **Documentação:** quickstarts do README e de `docs/execucao.md` alinhados à #103; o comando
  `preparar-slot-cdc` continua documentado como preparo isolado em tabelas e demonstrações.
- **Testes:** acrescentado teste de integração para a criação do slot por `dsn_cdc` e para a falha
  sem `dsn_cdc`. Suíte sem integração com 264 aprovados, quatro skips opcionais e 42 subtestes;
  `uv lock --check`, `verificar_caminhos.py`, `mkdocs build --strict` e `docker compose config`
  sem acusação.
- **Limites:** o pipeline nacional Docker, a integração com PostgreSQL e a execução remota dos
  workflows não foram refeitos nesta etapa; a #113 não toca em workflows e a #114 não acrescenta
  dependência ao passo removido.
- **Quem revisou:** revisão humana pendente.

## 2026-12-01 — Assistente em linguagem natural sobre a camada semântica (issue #92)

- **Ferramenta:** Claude Code (Claude Opus 5.5).
- **Pessoa responsável:** MarcosViniciusG.
- **Pedido:** implementar a #92 numa branch própria, depois de conferir que ninguém trabalhava nela.
  A escolha entre regras, modelo ou os dois foi do responsável: regras por padrão e o Claude só
  quando elas não cobrem a pergunta.
- **O que foi aproveitado:** o pacote `assistente` (vocabulário, regras, conferência contra o
  catálogo, interpretador por modelo com saída estruturada e o comando `perguntar`), o conjunto de
  10 perguntas com 8 recusas e 4 esclarecimentos, os testes, `docs/assistente.md` e os ajustes de
  README, CLI, compose, `.env.example` e do job semântico do CI.
- **Uso de IA dentro do produto:** com `ANTHROPIC_API_KEY`, o assistente envia a pergunta e a
  descrição do catálogo à API da Anthropic. O modelo só escolhe métrica e filtros de listas fechadas;
  não recebe dados da Gold, não escreve SQL e não redige a resposta com valor; escreve só a frase de
  uma recusa ou de um esclarecimento. Sem a chave, nada sai do ambiente.
- **Teste contra a API:** 14 perguntas que as regras não cobrem, uma execução cada, registradas em
  `docs/evidencias/issue-92/`. Na primeira rodada, o modelo listou de memória as UFs de "Bom Jesus";
  as instruções passaram a mandar o nome adiante para a conferência na Gold e a proibir dados nas
  mensagens, e a segunda rodada confirmou a lista vinda da `gold.dim_municipio`.
- **Limites:** o conjunto de 10 perguntas foi validado com as regras; cada pergunta ao modelo foi feita
  uma vez, e o custo por pergunta não foi medido.
- **Como foi verificado:** suíte sem integração com 388 aprovados e os quatro skips opcionais de
  antes; os testes do job `Validar contrato semântico e papéis` (142 aprovados, nenhum ignorado),
  incluindo os 11 de integração do assistente, contra PostgreSQL 16 descartável preparado com
  `tests/preparar_semantica.py`; `uv lock --check` e `scripts/verificar_caminhos.py` sem acusação.
  No compose, com os volumes já existentes do responsável: migração administrativa, `up --build`,
  transformação nacional (`dbt build` com PASS=65) e `publicar-metricas`. As 10 perguntas, feitas pelo
  comando `perguntar` com o papel de análise, deram os mesmos dados de `semantica.consultar`.
  A pergunta 9 voltava vazia (o DF não tem rede municipal) e passou a pedir a rede estadual.
- **Quem revisou:** revisão humana pendente.

### 2026-12-01 — Comparação ajustada por rede, UF e localização na Gold

- **Ferramenta:** Claude Code.
- **Pessoa responsável:** ArtyMend07. Diante do parque infantil no topo da comparação, apontou que o erro
  podia estar no cálculo da Gold, e não só na frase do painel. Relacionou a mistura de redes e estados ao
  paradoxo de Simpson, explicou o caso do parque pela presença dele nas escolas privadas e pediu que o
  cálculo fosse refeito.
- **O que foi pedido:** comparar escolas com e sem cada item, e as faixas de maior e menor desempenho, sem
  misturar redes, estados e localizações.
- **Onde:** `transformacao/macros/comparacao_ajustada.sql`, `int_item_por_estrato`, `int_perfil_por_estrato`,
  `int_desempenho_escola_item`, `comparacao_com_sem_item`, `perfil_alto_baixo_desempenho`, `gestao.yml`,
  `dbt_project.yml`, os testes `ajuste_coerente` e `ajuste_nao_inverte_os_estratos`,
  `src/eduinfra/consumo/painel.py`, `tests/gold/test_gestao_dbt.py`, `tests/consumo/test_painel.py`,
  `docs/modelo-analitico.md` e `docs/estrutura-do-codigo.md`.
- **O que foi aproveitado:** as colunas ajustadas, com margem, parte das escolas comparáveis e
  `diferenca_clara`, e o painel ordenando e destacando por elas. As colunas antigas não mudaram, e a métrica
  `diferenca_media_com_sem_item` continua igual.
- **Como foi verificado:** com os dados reais no banco isolado, o dbt construiu os modelos alterados e passou
  nos testes. Um cálculo separado em Python, escola por escola, reproduziu as 12.852 linhas da comparação e
  as 1.380 do perfil, com diferença máxima de 0,05 pelo arredondamento, e as colunas antigas ficaram
  idênticas. A suíte sem banco passou. O pipeline completo no Dagster e o CI remoto não foram executados.
- **Quem revisou:** revisão humana pendente.

### 2026-12-05 — Assistente no topo do painel, sem servidor

- **Ferramenta:** Claude Code (Claude Opus 5.5).
- **Pessoa responsável:** MarcosViniciusG.
- **Pedido:** pôr no início do painel um espaço para perguntar ao assistente, com a chave da API do Claude
  informada antes, funcionando no GitHub Pages sem backend e respondendo só com o recorte da Gold do painel.
  Uma primeira versão com servidor local (`servir-painel`) foi descartada pelo responsável por não rodar no Pages.
- **O que foi aproveitado:** em `src/eduinfra/consumo/painel.py`, o bloco "Pergunte ao assistente", o script
  que confere a chave e chama a API da Anthropic direto do navegador, e as funções `esquemaDoAssistente`,
  `instrucoesDoAssistente` e `responder` no módulo `EduInfra`; os testes novos de `tests/consumo/test_painel.py`;
  a seção "No painel" de `docs/assistente.md` e o parágrafo do README.
- **Decisão de desenho:** o modelo recebe só a pergunta e as listas fechadas (consultas, itens, áreas, UFs, ano)
  e devolve a consulta e os filtros; os números saem das tabelas de consumo já embutidas no painel. Não foi
  preciso acrescentar dados: `desempenho_por_item` traria só a situação "não informado" e o desvio, e município
  e localização não existem nas tabelas de consumo.
- **Como foi verificado:** testes de `EduInfra.responder` no Node para cada consulta, recusas, valor fora das
  listas e descarte de mensagem do modelo com número; preflight de CORS da API para a origem do Pages; o script
  da página rodou no Node com DOM mínimo e `fetch` simulado (chave recusada, chave aceita, pergunta, 401 e
  falta de rede). A suíte sem banco passou. A chamada real com uma chave válida, no navegador, ficou com o
  responsável.
- **Quem revisou:** revisão humana pendente.

### 2026-12-06 — Assistente do painel com o Gemini e proxy no Cloudflare Workers

- **Ferramenta:** Claude Code (Claude Opus 5.5).
- **Pessoa responsável:** MarcosViniciusG.
- **Pedido:** depois da revisão do PR #127, trocar o Claude pela API Gemini, que tem plano gratuito, e tirar a
  chave do visitante: uma chave do projeto, guardada no Secrets do GitHub, usada no deploy. Embutir a chave no
  painel estático a deixaria pública, então o responsável escolheu um proxy no Cloudflare Workers.
- **O que foi aproveitado:** o Worker `proxy-assistente/` (instruções e esquema fixos, origens permitidas,
  limites de pedidos, chamada à Interactions API do Gemini e tratamento dos erros), o workflow `assistente.yml`
  que publica o Worker e envia a `GEMINI_API_KEY` como segredo, a `URL_ASSISTENTE` na geração do painel
  (`docs.yml`, compose e `.env.example`), o bloco do painel sem campo de chave, `tests/test_proxy_assistente.py`,
  os testes ajustados de `tests/consumo/test_painel.py` e a documentação.
- **Como foi verificado:** formato da Interactions API, modelos gratuitos, limites do Cloudflare e o
  `wrangler-action` lidos na documentação oficial em 2026-12-06; formato real do erro de chave inválida conferido
  com uma chave falsa; testes do Worker no Node com o Gemini e os limites simulados; suíte sem banco aprovada.
  O deploy no Cloudflare e a chamada real ao Gemini não foram executados, porque dependem das contas e dos
  segredos do responsável.
- **Quem revisou:** revisão humana pendente.

### 2026-12-06 — Métrica do perfil alto e baixo desempenho na camada semântica (#94)

- **Ferramenta:** Claude Code, como auxílio.
- **Pessoa responsável:** BrzGab. Escolheu o caminho de ler a tabela pronta da Gold com filtros de ano, rede
  e área, manter o painel lendo a Gold com o teste de consistência (padrão da #104) e deixar a #94 aberta
  pelo critério "o painel lê a camada semântica". Decidiu o que entrava em cada rodada de revisão do PR #128.
- **O que foi pedido:** ajuda para escrever a definição da métrica, o teste de consistência com o painel, o
  suporte no assistente, a fixture da bancada e a documentação, e para aplicar as revisões do PR.
- **Onde:** `metricas/perfil_alto_baixo_desempenho.yml`, `metricas/consumidores/consumidor_analista.sql`,
  `src/eduinfra/semantica/__init__.py`, `src/eduinfra/assistente/`, `tests/consumo/test_consumo_duplo.py`,
  `tests/gold/test_catalogo_gold.py`, `tests/test_metricas.py`, `tests/test_semantica.py`,
  `tests/assistente/`, `tests/preparar_semantica.py`, `docs/evidencias/issue-94/fixture_perfil.sql`,
  `transformacao/models/marts/gestao/gestao.yml`, `docs/metricas.md`, `docs/assistente.md` e
  `docs/linhagem.md`.
- **O que foi aproveitado:** a métrica, os testes, o reconhecimento das perguntas do perfil no assistente e
  os ajustes das revisões. Foram descartados: tirar o painel da Gold nesta PR e criar uma view-base nova
  para o perfil.
- **Como foi verificado:** suíte sem banco; testes do job `Validar contrato semântico e papéis` contra
  PostgreSQL 16 descartável preparado com `tests/preparar_semantica.py`, sem testes ignorados;
  `test_catalogo_gold.py` com o dbt instalado (`dbt parse` com e sem ENEM); comparação do perfil da Gold
  com a métrica na bancada; supressão conferida com 9 e 10 escolas; CI do PR, incluindo o consumo duplo com
  a Gold real.
- **Quem revisou:** daviegito e PedroDev-sketch, no PR #128.

### 2026-12-07 — Revisão do PR #127: filtros por consulta, teste com o Gemini e merge da main

- **Ferramenta:** Claude Code (Claude Opus 5.5).
- **Pessoa responsável:** MarcosViniciusG.
- **Pedido:** resolver os conflitos com a `main` e aplicar o que fizesse sentido da revisão de daviegito no
  PR #127.
- **O que foi aproveitado:** o conflito do `AI-USAGE.md` resolvido com as duas entradas; em `EduInfra.responder`,
  os filtros aceitos por consulta, com recusa quando o modelo cita um filtro que a consulta não aplica, as
  cinco situações do item e o recorte do ranking sem `replace`; no Worker, o limite de 4 KB do corpo antes do
  parse e as instruções alinhadas aos filtros; `proxy-assistente/scripts/testar-gemini.mjs`, o teste com o
  Gemini de verdade; o job de PR do `assistente.yml` com `wrangler deploy --dry-run`, o teste com o Gemini
  quando há chave e a pergunta ao Worker depois do deploy; os testes do script da página com DOM mínimo; a
  região `aria-live` sempre presente; a remoção do CSS de senha; a pasta `proxy-assistente/` em
  `docs/estrutura-do-codigo.md`.
- **Como foi verificado:** suíte sem banco; `wrangler deploy --dry-run` local com o Wrangler 4.171.1, que
  reconheceu os dois limites; a tag `cloudflare/wrangler-action@v4` conferida no GitHub. A chamada real ao
  Gemini ficou para o job de PR e para o responsável, que tem a chave.
- **Quem revisou:** revisão humana pendente.

### 2026-12-07 — Novas tentativas do proxy quando o Gemini está sobrecarregado

- **Ferramenta:** Claude Code (Claude Opus 5.5).
- **Pessoa responsável:** MarcosViniciusG.
- **Pedido:** entender a falha do job "Conferir o proxy e o contrato do Gemini" no PR #127, em que as cinco
  perguntas do teste com o Gemini real voltaram com HTTP 503 e o log não trazia o motivo.
- **O que foi aproveitado:** em `proxy-assistente/src/index.js`, até três tentativas com espera crescente
  para 500, 502, 503, 504 e falta de conexão, dentro do mesmo prazo de 25 s, e o log com a mensagem do
  Gemini, sem a chave; os testes novos de `tests/test_proxy_assistente.py`; o trecho em `docs/assistente.md`.
- **Como foi verificado:** testes do Worker no Node com o Gemini simulado (503 seguido de sucesso, 503 nas
  três tentativas, 400 e 429 sem repetição, erro sem JSON com a chave apagada do log, prazo comum às
  tentativas); suíte sem banco. O 503 vem do Gemini e não da chave nem do contrato; a nova rodada do job
  confirma a chamada real.
- **Quem revisou:** revisão humana pendente.

### 2026-12-07 — Modelo reserva e teste com o Gemini dentro da cota gratuita

- **Ferramenta:** Claude Code (Claude Opus 5.5).
- **Pessoa responsável:** MarcosViniciusG.
- **Pedido:** entender a segunda falha do teste com o Gemini real no PR #127. O log mostrou o
  `gemini-3.8-flash` sobrecarregado (503) e, depois, a cota gratuita de 5 pedidos por minuto esgotada (429),
  porque as tentativas que voltam 503 também contam.
- **O que foi aproveitado:** em `proxy-assistente/src/index.js`, o modelo reserva `gemini-3.5-flash-lite`,
  com cota própria, e no máximo duas tentativas por pergunta; o erro marcado como passageiro ou não; os
  limites do `wrangler.toml` baixados para 4 por visitante e 8 no total por minuto; o
  `testar-gemini.mjs` com três perguntas por modelo, 20 s entre elas e o resultado inconclusivo separado
  da falha de contrato; os testes e a documentação.
- **Como foi verificado:** a página de modelos do Gemini, lida em 2026-12-07, confirma que o
  `gemini-3.5-flash-lite` existe no plano gratuito com saída estruturada e que os limites valem por
  projeto; ela não publica os limites por minuto dos modelos de texto, e o de 5 por minuto saiu do erro da
  API. Testes do Worker e do script no Node com o Gemini simulado; suíte sem banco. O suporte do
  `gemini-3.5-flash-lite` à Interactions API não está na documentação e fica provado ou não pelo teste com
  o Gemini real.
- **Quem revisou:** revisão humana pendente.

### 2026-12-07 — gemini-3.5-flash-lite como modelo principal do assistente

- **Ferramenta:** Claude Code (Claude Opus 5.5).
- **Pessoa responsável:** MarcosViniciusG. Decidiu a troca depois de conferir as cotas no painel do AI Studio.
- **Pedido:** inverter os modelos do proxy depois do teste real no PR #127, em que o `gemini-3.5-flash-lite`
  acertou as três perguntas e o `gemini-3.8-flash` ficou sem resposta (sobrecarga e cota de 20 pedidos por
  dia esgotada).
- **O que foi aproveitado:** `gemini-3.5-flash-lite` como `MODELO` (15 por minuto, 500 por dia) e
  `gemini-3.8-flash` como `MODELO_RESERVA` (5 por minuto, 20 por dia); limites do Cloudflare em 5 por
  visitante e 15 no total por minuto; o teste com o Gemini mandando só uma pergunta ao reserva; os testes e
  a documentação.
- **Como foi verificado:** cotas lidas pelo responsável no painel do AI Studio em 2026-12-07; testes do
  Worker e do script com o Gemini simulado; suíte sem banco; `wrangler deploy --dry-run`.
- **Quem revisou:** revisão humana pendente.

### 2026-12-07 — Consolidação do diário e retrospectiva do ciclo de vida (#90)

- **Ferramenta:** Codex.
- **Pessoa responsável:** Pedro Vargas, que solicitou a #90 e confirmou todos
  os integrantes como responsáveis pelas Semanas 14–16.
- **O que foi pedido:** completar as semanas e relacionar decisões, medições,
  mudanças de rota, lições e riscos aos critérios da issue.
- **Onde:** `docs/diario/diario-de-bordo.md` e este registro.
- **O que foi aproveitado:** consolidação das Semanas 14–16 com PRs e evidências
  datadas; retrospectiva das cinco etapas; ligação à revisão de gatilhos.
  As entradas 11–13 foram preservadas. A responsabilidade coletiva foi adotada
  conforme orientação do solicitante, em lugar de um rodízio sem evidência.
  Integrações posteriores a 02/12 foram
  separadas da Semana 16. Não foi inventado rodízio individual nem atribuída
  contemporaneidade à redação feita em 07/12.
- **Como foi verificado:** conferência com histórico Git, PRs via `gh`, release E3,
  ADRs e resultados versionados das bancadas; `git diff --check`, verificador
  de caminhos e MkDocs em modo estrito aprovados. O site foi construído em cópia
  temporária com o catálogo dbt já publicado, sem alterar o painel local.
  Não foram executados novos benchmarks, serviços ou mudanças de banco nesta tarefa.
- **Quem revisou:** revisão humana da redação pendente.

### 2026-12-07 — Fechamento da E4: README, Release Notes 4 e site (#93)

- **Ferramenta:** Claude Code (Claude Opus 5.5).
- **Pessoa responsável:** MarcosViniciusG.
- **Pedido:** resolver a issue #93 numa branch nova: README com o estado da E4, comandos, estrutura, ADRs e
  documentação do processo; Release Notes 4 no modelo das anteriores; registro neste arquivo; conferência num
  clone limpo.
- **Onde:** `README.md`, `docs/release-notes-4.md`, `docs/index.md`, `docs/projeto.md`, `mkdocs.yml` e este
  registro.
- **O que foi aproveitado:** a seção "Estado atual: Entrega 4"; os passos da camada de consumo em "Como subir";
  os comandos da E4 na tabela da CLI (`auditar-gold`, `publicar-metricas`, `consultar-metrica`,
  `publicar-fila-vistoria`, `proximas-vistorias` e `anonimizar-tecnico`); as seções "Camada semântica e ETL
  reverso" e "Governança"; as evidências da E4 em "Validar a entrega"; a estrutura com `semantica/`,
  `assistente/`, `etl_reverso/`, `metricas/` e a migração 0011; as tabelas de ADRs iguais às de
  `docs/adr/README.md`; as Release Notes 4, com os números tirados do ADR 0006, da bancada da #83, da
  avaliação do INSE, do `docs/assistente.md` e do diário; a página inicial e a de entregas do site com a E4.
- **Como foi verificado:** comandos conferidos com o `--help` da CLI e com os registros dos pacotes; números
  conferidos com os documentos e evidências citados; tabelas de ADRs conferidas com os arquivos de
  `docs/adr/`; `scripts/verificar_caminhos.py`; num clone limpo da `main` com estas mudanças, o
  `mkdocs build --strict` falhou só pela falta do `painel.html` e do `docs/dbt/index.html` gerados e passou
  sem avisos com os dois arquivos publicados na `gh-pages`. O `docker compose up --build` não foi executado:
  o ambiente usado não tem Docker. A tag `e4` e a release no GitHub ficam com o responsável.

### 2026-12-07 — Chave do cache das fontes e conferência do Worker publicado

- **Ferramenta:** Claude Code (Claude Opus 5.5).
- **Pessoa responsável:** MarcosViniciusG.
- **Pedido:** entender por que o workflow Documentação da `main` ficou preso baixando o Censo do INEP depois do
  merge do PR #127 e por que o passo "Perguntar ao Worker publicado" falhou com o Worker respondendo certo; corrigir
  os dois numa branch.
- **O que foi aproveitado:** no `docs.yml`, a chave do cache dos ZIPs passa a usar o hash das URLs do Censo e do
  ENEM, lidas como a `Configuracao` lê, em vez do hash de `configuracao.py`, `microdados.py` e
  `docker-compose.yml`; o #127 mudou o Compose, a chave mudou e a `main` não achou cache. No `assistente.yml`, a
  pergunta ao Worker publicado tenta até 4 vezes, 15 s entre elas, e grava cada resposta num arquivo; o
  `--retry` do curl colava os corpos das tentativas e o `JSON.parse` falhava. O teste da chave em
  `tests/test_preparar_fontes_ci.py`, a evidência do cache, a frase das cinco métricas de grupo e o histórico
  do `docs/assistente.md`.
- **Como foi verificado:** o teste novo roda o passo do workflow e confere que a chave é estável, muda com
  `URL_CENSO` e com `URL_ENEM` e que a restauração não usa mais `hashFiles`; o passo do Worker rodou com
  `bash -eo pipefail` contra um servidor local que respondeu 503, 502 e 200 (passou na 3ª tentativa), só 503
  (falhou após 4) e sem servidor (falhou após 4); suíte sem banco. A primeira execução com a chave nova ainda
  precisa baixar os ZIPs do INEP uma vez.
- **Quem revisou:** revisão humana pendente.

### 2026-12-07 — Arquitetura atual da E4 e dicionário de dados

- **Ferramenta:** Codex.
- **Pessoa responsável:** Pedro Vargas.
- **O que foi pedido:** atualizar a arquitetura para o estado entregue e acrescentar
  um dicionário de dados para apoiar a apresentação e a consulta da documentação.
- **Onde:** `docs/arquitetura.md`, `docs/dicionario-de-dados.md`, `mkdocs.yml` e este registro.
- **O que foi aproveitado:** diagramas do fluxo implementado, distinção entre os
  assistentes CLI e Pages, camada semântica e retorno da fila à origem; dicionário
  dos campos principais com grão, chaves, tipos da origem e regras de interpretação.
- **Como foi verificado:** leitura das migrações, modelos dbt, catálogo de métricas,
  código do painel, assistente, orquestrador e ETL reverso. Sem executar migrações
  ou iniciar serviços. Verificador de caminhos, links locais e `git diff --check`
  aprovados; MkDocs em modo estrito aprovado em cópia temporária com o catálogo
  dbt já publicado.
- **Quem revisou:** revisão humana pendente.

### 2026-12-07 — Contexto e pergunta de gestão em destaque na home

- **Ferramenta:** Codex.
- **Pessoa responsável:** Pedro Vargas.
- **O que foi pedido:** explicar o projeto antes da tabela de entregas, destacar
  a pergunta de gestão e dar um exemplo acessível; texto aprovado antes da edição.
- **Onde:** `docs/index.md` e este registro.
- **O que foi aproveitado:** abertura sobre Censo e ENEM 2024, pergunta destacada,
  comparação de escolas com/sem biblioteca, públicos e links de acesso.
- **Como foi verificado:** conferência das regras na documentação da Gold;
  verificador de caminhos e MkDocs estrito antes da publicação. Painel e catálogo
  publicados são reutilizados sem reconstrução da Gold nem alteração dos dados.
- **Quem revisou:** Pedro Vargas aprovou o texto proposto.

### 2026-12-07 — Navegação do Pages e guia de leitura do painel

- **Ferramenta:** Codex.
- **Pessoa responsável:** Pedro Vargas.
- **O que foi pedido:** implementar localmente as melhorias propostas para a
  home e o menu, acrescentar um guia do painel e apresentar comparação antes/depois.
- **Onde:** `docs/index.md`, `docs/guia-do-painel.md`, `mkdocs.yml`,
  `docs/stylesheets/extra.css` e este registro.
- **O que foi aproveitado:** acesso ao painel logo após a pergunta, três percursos
  por intenção, disponibilidade separada de evoluções futuras, menu com nomes
  mais claros e guia baseado nos filtros e regras do painel existente.
- **Como foi verificado:** conferência com o código do painel e as definições
  das métricas; MkDocs estrito nas versões antes/depois; verificador de caminhos,
  links e âncoras locais conferidos, 46 destinos antigos do menu
  preservados e hashes do painel e do catálogo idênticos entre as versões.
  Sem reconstruir Gold ou iniciar bancos e consumidores CDC na validação local.
- **Quem revisou:** prévia antes/depois apresentada a Pedro Vargas, que autorizou
  os commits, push e abertura do PR. Revisão do código no PR pendente; sem
  publicação direta na gh-pages.
