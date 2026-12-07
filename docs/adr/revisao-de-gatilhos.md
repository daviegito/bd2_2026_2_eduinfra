# Revisão dos gatilhos dos ADRs

Cada ADR termina com gatilhos de revisão: condições medidas que, se acontecerem,
obrigam a reabrir a decisão. Esta página relê esses gatilhos no fim da E4, contra o
que o repositório mediu até 28 de novembro de 2026. Responde à issue #89.

Para cada gatilho, a página diz se ele disparou, aponta a evidência e conta o que
foi feito. "Não medido" quer dizer que nenhuma medição do repositório responde ao
gatilho. Nesses casos ele fica aberto, sem ser dado como respeitado.

## Resumo

| ADR | Status | Gatilhos | Disparados | Não medidos |
| --- | --- | ---: | ---: | ---: |
| [0001](0001-modelagem-insert-only-do-sistema-de-origem.md) Insert-only na origem | Aceito | 3 | 0 (1 perdeu o objeto) | 0 |
| [0003](0003-armazenamento.md) Delta e Parquet | Aceito | 6 | 1 | 2 |
| [0004](0004-ingestao.md) Lote e CDC | Aceito | 3 | 1 | 1 |
| [0005](0005-ferramenta-de-transformacao.md) dbt na Gold | Aceito | 3 | 0 | 1 |
| [0006](0006-consumo-etl-reverso.md) Consumo e ETL reverso | Aceito | 5 | 1 | 3 |
| [0007](0007-telemetria-e-fila-de-erros-do-cdc.md) Telemetria e fila do CDC | Aceito | 4 | 0 | 1 |
| [0008](0008-fonte-canonica-de-eventos.md) Fonte única de eventos | Aceito | 4 | 0 | 1 |

O [ADR 0002](0002-cadeia-tls-incompleta-do-inep.md), sobre a cadeia TLS do INEP, não
tem seção de gatilhos e fica fora desta revisão.

Três gatilhos dispararam:

- No ADR 0004, o atraso do slot passou de 100 MB durante a construção nacional da
  Gold, que roda todo dia às 3h. Fora da construção, em regime contínuo, não há
  medição acima do limite. A correção foi operacional, e a decisão de manter o
  consumidor próprio não foi reaberta.
- No ADR 0003, a `warehouse/vistoria_item` continua sendo gravada sem consumidor na
  Gold. A decisão está com a Squad.
- No ADR 0006, a regra de priorização mudou. A fila passou a usar a média encolhida em
  2 de dezembro de 2026 e virou a 1.0.0 ativa em 7 de dezembro. A decisão de empurrar a
  fila para a origem foi mantida.

## Portfólio avaliado

### 0001 — Esquema insert-only na origem

| Gatilho | Disparou? | Evidência | O que foi feito |
| --- | --- | --- | --- |
| Leitura de `escola_estado_atual` para uma escola acima de 200 ms | Não | De 0,13 a 0,24 ms por `co_entidade` ([caracterização](../caracterizacao.md)) | Nada; a view segue comum |
| `vistoria_item` acima de 50 milhões de linhas | Não | 3.078.105 itens por carga anual do Censo 2024 ([caracterização](../caracterizacao.md)); só há um ano carregado | Nada; sem particionamento |
| O aplicativo da secretaria exigir edição direta de vistoria | **Perdeu o objeto** | O aplicativo de vistorias era um cenário fictício e saiu do projeto. A origem recebe só os registros de infraestrutura do Censo, pela carga (`src/eduinfra/origem/carga.py`) | Reescrever o gatilho para a origem real. Sugestão: o INEP publicar retificação de um ano já carregado que não caiba como registro novo |

### 0003 — Delta nos destinos analíticos, Parquet puro na Silver

O próprio ADR já traz a revisão de 24 de novembro, feita por Artur Mendonça Arruda
([seção do ADR](0003-armazenamento.md#revisao-dos-gatilhos-em-24-de-novembro-de-2026)).
Esta tabela resume aquela revisão.

| Gatilho | Disparou? | Evidência | O que foi feito |
| --- | --- | --- | --- |
| #45 e #48 fecharem sem a transformação ler essas tabelas | **Sim, para `warehouse/vistoria_item`** | A Gold lê a Silver e a `eventos_vistoria` (`src/eduinfra/gold/fontes_dbt.py`). A `vistoria_item` continua sendo gravada pelo `publicar-analitica` no `tudo` e no orquestrador, e só a conferência de contagem dela a lê | Decisão pendente na Squad: tirar a tabela do `tudo` ou dar a ela um consumidor |
| Consulta de painel acima de 5 s | Deixou de se aplicar | O painel lê a Gold no PostgreSQL, não o lake | Nada |
| Mais de 500 arquivos sem compactação agendada, 128 MB por arquivo ou 1 GB por UF | Não medido | A compactação continua sem agendamento; a `eventos_vistoria` ganha um commit por passada do CDC com transação nova | Medir a contagem de arquivos da `eventos_vistoria` depois de uma carga |
| Ferramenta da E3 ou da E4 que só leia Iceberg | Não | O dbt lê o PostgreSQL; a cópia para a Gold usa `deltalake` e DuckDB | Nada |
| PyIceberg com reescrita de arquivos e `upsert` de 8.500 itens abaixo de 1 s | Não medido | — | Nada |
| Saída do disco local para armazenamento de objetos | Não | O lake segue no volume local do Compose | Nada |

### 0004 — Lote idempotente do Censo e CDC pelo slot lógico

| Gatilho | Disparou? | Evidência | O que foi feito |
| --- | --- | --- | --- |
| `UPDATE`/`DELETE` na origem, segundo consumidor do fluxo ou atraso do slot acima de 100 MB em operação normal | **Sim, no atraso do slot, durante a construção da Gold** | O excesso foi medido na construção, não em regime contínuo: com o Censo nacional, a construção reteve cerca de 940 MiB no caminho SQL e cerca de 1.142 MiB no caminho dbt ([issue #60](../evidencias/issue-60/retencao-wal.md)). Depois de religar o consumidor, a primeira passada encontrou 222 MB de WAL acumulado, que é efeito da parada e não do fluxo normal ([métricas do CDC](../metricas-cdc.md)). Depois da construção, o slot voltou a 4 MB em duas passadas do consumidor ([ADR 0008](0008-fonte-canonica-de-eventos.md)), e não há medição acima de 100 MB fora desses dois casos. `UPDATE`/`DELETE` seguem bloqueados pelas triggers do ADR 0001, e não há segundo consumidor | A PR #66 passou a avançar o slot ocioso e fixou `max_slot_wal_keep_size` em 2 GB. O consumidor próprio continuou; a troca de consumidor não foi reavaliada |
| Reprocessamento de janela acima de 1 minuto ou de 1 GB de memória | Não, no tempo; memória não medida | A primeira reconciliação do mês com 3.078.105 linhas levou 18,6 s, e a seguinte 5,4 s ([dado atrasado](../dado-atrasado.md)) | Nada |
| Eventos fora dos sete dias acima de 5% em um mês | Não medido | Só há o caso da demonstração (`demonstrar-atraso`), com eventos sintéticos | Nada; não há operação real que gere a taxa |

### 0005 — dbt nas transformações da Gold

| Gatilho | Disparou? | Evidência | O que foi feito |
| --- | --- | --- | --- |
| Reconstrução completa da Gold no Censo inteiro acima de 10 minutos | Não | O fluxo dbt completo, com preparo das fontes, testes e documentação, levou 109 s com o Censo nacional ([issue #60](../evidencias/issue-60/retencao-wal.md)); a opção nula, de 66 a 86 s ([ADR 0008](0008-fonte-canonica-de-eventos.md)) | Nada |
| Linha do fato fino com `escola_infra_sk` nula e item conhecido | Não medido | O teste `relationships` de `fato_vistoria_item.escola_infra_sk` (`transformacao/models/modelos.yml`) não acusa nulos, e não há teste `not_null` nessa coluna do fato fino | Acrescentar um teste de dados que falhe com `escola_infra_sk` nula e item conhecido |
| Segundo ano do Censo com tempo crescendo com o número de anos | Não | Só o Censo 2024 está carregado (`ANO_CENSO=2024`) | Nada |

### 0006 — Consumo e ETL reverso

| Gatilho | Disparou? | Evidência | O que foi feito |
| --- | --- | --- | --- |
| Novas equipes precisarem combinar métricas sem escrever SQL | Não medido | Não foram medidos usabilidade nem uso por novas equipes; a interface entregue é SQL/Python/CLI, sem combinação livre | Nada |
| Consumidores exigirem API remota, autorização por linha ou disponibilidade durante rebuild | Não | A interface é local (PostgreSQL, Python e CLI); não há API remota nem autorização por linha, e as views consultam a Gold na leitura | Nada |
| Medições com a Gold nacional violarem o SLA de consulta acordado pelo grupo | Não medido | A bancada usou 6.000 escolas sintéticas; carga nacional e SLA de consulta não foram medidos ([ADR 0006](0006-consumo-etl-reverso.md)) | Nada |
| Duplicações voltarem a gerar divergência mesmo com testes e interface | Não medido | Testes comparam alternativas e a fixture, mas não há operação real que mostre reincidência de divergência | Nada |
| Destino de ETL reverso ou regras de priorização mudarem | Sim | Em 07/12/2026 `prioridade_vistoria` passou de rascunho 0.3.0 para a 1.0.0 ativa, com média encolhida ([ETL reverso](../etl-reverso.md)) | A decisão de empurrar para a origem foi mantida. A mudança foi só na ordem da fila |

## Registros complementares

### 0007 — Telemetria por transação e fila de erros do CDC

| Gatilho | Disparou? | Evidência | O que foi feito |
| --- | --- | --- | --- |
| Fila acima de 0,1% dos itens em um mês | Não medido | Os 51 registros da fila em [métricas do CDC](../metricas-cdc.md) vêm de falhas injetadas de propósito, não de operação | Nada |
| p95 ponta a ponta do evento recente acima de 60 s | Não | p95 de 9,06 s e 4,94 s nas duas rodadas, medido pela telemetria ([métricas do CDC](../metricas-cdc.md)) | Nada |
| Mediana do merge na partição do mês acima de 5 s | Não | Mediana de 0,71 s e 0,29 s; na partição da linha de base, de 2,50 a 2,77 s ([métricas do CDC](../metricas-cdc.md)) | Nada |
| Auditoria acima de 5 minutos ou de 1 GB de memória | Não | Comparação linha a linha da tabela inteira em 17,4 s, com pico de 469 MiB ([custo do checksum](../evidencias/metricas-cdc/custo_do_checksum.txt)) | Nada |

### 0008 — Fonte única de eventos

| Gatilho | Disparou? | Evidência | O que foi feito |
| --- | --- | --- | --- |
| Cópia da fonte acima de 50% do tempo da construção da Gold | Não | Cópia de 15 a 22 s em construções de 66 a 86 s, de 17% a 33% ([ADR 0008](0008-fonte-canonica-de-eventos.md)) | Nada |
| Reconciliar um mês acima de 1 minuto ou de 1 GB de memória | Não, no tempo; memória não medida | 18,6 s na primeira reconciliação e 5,4 s na seguinte | Nada |
| Mais de 1% dos eventos de um mês chegarem pelas janelas, e não pelo CDC | Não medido | Só há os 34 itens da demonstração, que o CDC também leu e descartou pela chave | Nada; sem operação real |
| `UPDATE` ou `DELETE` legítimo na origem | Não | As triggers de insert-only seguem ativas (ADR 0001) | Nada |

## O que fica para a Squad

- Decidir o destino da `warehouse/vistoria_item` (gatilho disparado do ADR 0003).
- Registrar no ADR 0004 que o gatilho do slot disparou e por que o consumidor
  próprio foi mantido.
- Reescrever o gatilho do aplicativo no ADR 0001.
- Definir o destino do ETL reverso (#85).

## Histórico de Versões

| Versão | Descrição | Autor | Revisão | Data |
| --- | --- | --- | --- | --- |
| 1.0 | Revisão dos gatilhos dos ADRs 0001, 0003, 0004, 0005, 0007 e 0008 no fim da E4 | [Gabriel Lopes de Amorim](https://github.com/BrzGab) |  | 28 de novembro de 2026 |
| 1.1 | Deixa claro que o gatilho do slot do ADR 0004 disparou durante a construção da Gold, não em regime contínuo | [Gabriel Lopes de Amorim](https://github.com/BrzGab) | [Davi Coelho](https://github.com/daviegito) | 28 de novembro de 2026 |
| 1.2 | Inclui os gatilhos do ADR 0006 entregue pela PR #110 | Davi do Egito |  | 28 de novembro de 2026 |
| 1.3 | ADRs 0003, 0005, 0006 e 0008 aceitos pela Squad | [Gabriel Lopes de Amorim](https://github.com/BrzGab) |  | 1 de dezembro de 2026 |
| 1.4 | Gatilho do ADR 0006 disparado pela regra de prioridade 1.0.0 | [Lucas Mendonça Arruda](https://github.com/lucasarruda9) |  | 7 de dezembro de 2026 |
