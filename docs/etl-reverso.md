# ETL reverso da fila de vistorias

O ETL reverso leva a métrica
[`prioridade_vistoria`](https://github.com/daviegito/bd2_2026_2_eduinfra/blob/main/metricas/prioridade_vistoria.yml)
da Gold de volta ao sistema de vistorias.

## Quem consome e o que muda

| Pergunta | Resposta |
| --- | --- |
| Quem lê | O operador de vistorias, que vê só a fila da própria UF |
| O que decide | Quais escolas visitar primeiro |
| Regra | Escolas públicas entre as 20% de menor média no ENEM da rede e da UF, sem laboratório de ciências e sem vistoria presencial no último ano. A média é encolhida em direção à da rede e da UF conforme o número de alunos (bayes empírico), para que uma escola pequena não entre na fila só por oscilação da nota |
| O que muda | A visita vai primeiro para onde a falta de infraestrutura coincide com o pior desempenho. A escola visitada sai da lista na hora |
| Frequência | Uma vez por dia, no pipeline das 3h, depois dos testes da Gold |


## Como funciona

O passo `publicar_fila_vistoria` lê a métrica pela camada semântica e grava um lote numa transação.

| Objeto na origem | Conteúdo |
| --- | --- |
| `lote_priorizacao_vistoria` | Recibo com versão da regra, horário do cálculo e impressão do resultado |
| `fila_priorizacao_vistoria` | Escolas de cada lote, com a posição na UF |
| `fila_priorizacao_vigente` | View do último lote, de todas as UFs |
| `fila_priorizacao_uf` | View do último lote na UF do técnico conectado |

As tabelas ficam separadas das insert-only. Só o papel `eduinfra_orquestrador` grava nelas.

- **Repetição.** Se a impressão for igual à do lote vigente, nada é gravado.
- **Destino fora do ar.** O comando tenta 5 vezes com espera crescente, e depois o Dagster repete o passo.
- **Jobs ao mesmo tempo.** Uma trava no banco faz um esperar o outro.
- **Regra nova.** Uma versão em `rascunho` só é publicada com `--permitir-rascunho`, e o lote sai marcado assim.

## Como rodar

Com a Gold construída, execute os comandos abaixo.

```bash
docker compose --profile admin run --rm migracao
docker compose run --rm carga publicar-metricas
docker compose run --rm carga publicar-fila-vistoria
docker compose run --rm -e DATABASE_URL=postgresql://eduinfra_tecnico_df:senha_local_tecnico_df@banco:5432/eduinfra carga proximas-vistorias
```

A UF vem do papel conectado. O técnico só vê a fila da própria UF.

Para ver o destino fora do ar, pare o banco com `docker compose stop banco`, publique com
`docker compose run --rm --no-deps carga publicar-fila-vistoria`, religue com
`docker compose start banco` e publique de novo. A
[saída de 01/12/2026](evidencias/etl-reverso/demonstracao.txt) mostra esse caso com a Gold
sintética dos testes e a regra 0.2.0.

## Com a Gold nacional

A CI do site roda o ETL reverso depois de montar a Gold com o Censo e o ENEM reais. O passo
publica duas vezes para conferir que a segunda não grava nada, lista a fila do técnico do DF e
roda os testes de integração. A saída fica no artefato `etl-reverso-gold-real` do workflow
Documentação.

## Histórico de Versões

| Versão | Descrição | Autor | Revisão | Data |
| --- | --- | --- | --- | --- |
| 1.0 | Fila de prioridade no sistema de vistorias | [Lucas Mendonça Arruda](https://github.com/lucasarruda9) |  | 1 de dezembro de 2026 |
| 1.1 | Regra ordena pela média encolhida pelo número de alunos | [Artur Mendonça Arruda](https://github.com/ArtyMend07) |  | 2 de dezembro de 2026 |
| 1.2 | Regra 1.0.0 ativa e execução com a Gold nacional na CI | [Lucas Mendonça Arruda](https://github.com/lucasarruda9) |  | 7 de dezembro de 2026 |
