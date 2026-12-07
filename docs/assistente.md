# Assistente sobre o catálogo de métricas

O assistente responde perguntas em português sobre a camada semântica
([issue #92](https://github.com/daviegito/bd2_2026_2_eduinfra/issues/92)). Ele não gera SQL e não lê
a Gold diretamente. Cada pergunta vira uma métrica ativa do [catálogo](metricas.md) com os filtros
dela, e o valor sai de `eduinfra.semantica.consultar`. Assim, a definição da métrica continua valendo
para quem pergunta pelo assistente, como vale para o painel.

## O que ele faz e o que não faz

| Faz | Não faz |
| --- | --- |
| Responde as cinco métricas de grupo: `media_enem_escolas`, `diferenca_media_com_sem_item`, `pct_escolas_por_situacao_do_item`, `cobertura_enem_censo` e `perfil_alto_baixo_desempenho` | Responder `prioridade_vistoria`, que lista escolas e vai só para o [ETL reverso](etl-reverso.md) |
| Aceita os filtros do catálogo: ano, UF, município, rede, localização, área, item e situação. O perfil alto x baixo aceita só ano, rede e área; com outro filtro, a pergunta é recusada | Agrupar ("por UF", "por município"), comparar anos ou responder mais de um recorte por pergunta |
| Mostra na resposta o valor, o recorte aplicado, a definição, a versão da métrica e a regra de supressão | Inventar um ano: sem ano na pergunta, ele pergunta qual é |
| Explica quando a média é suprimida (menos de 10 escolas) | Interpretar causa, controlar por INSE ou falar de uma escola específica |
| Pergunta de volta quando a pergunta é ambígua (qual item, qual rede, estado ou município de mesmo nome) | Responder um recorte maior que o perguntado quando não entendeu parte da pergunta |

As comparações de nota são associações observadas. A resposta diz isso, e diz também que não há
controle do nível socioeconômico.

## Como a pergunta é interpretada

```mermaid
flowchart LR
    P["Pergunta"] --> R["Regras<br/>vocabulário do catálogo"]
    R -->|entendeu| C["Conferência<br/>métrica ativa e filtros aceitos"]
    R -->|recusa ou dúvida| S["Resposta sem consulta"]
    R -->|sobrou palavra| M{"ANTHROPIC_API_KEY?"}
    M -->|sim| L["Claude<br/>JSON com valores fechados"]
    M -->|não| S
    L --> C
    C --> Q["semantica.consultar"]
    Q --> T["Texto da resposta<br/>montado pelo código"]
```

1. **Regras.** O [interpretador por regras](https://github.com/daviegito/bd2_2026_2_eduinfra/blob/main/src/eduinfra/assistente/regras.py)
   reconhece os termos do [vocabulário](https://github.com/daviegito/bd2_2026_2_eduinfra/blob/main/src/eduinfra/assistente/vocabulario.py):
   UFs, redes, áreas do ENEM, os 17 itens de infraestrutura e as situações. Ele só aceita a pergunta
   quando todas as palavras dela têm papel conhecido. Uma palavra que sobra, como o nome de um município,
   "mediana" ou "Nordeste", impede a resposta: responder o Brasil inteiro para uma pergunta sobre
   Brasília seria errado. Perguntas causais, sobre INSE, rankings, agrupamentos, prioridade de vistoria
   e SQL são recusadas já aqui.
2. **Modelo (opcional).** Se as regras não cobrem a pergunta e `ANTHROPIC_API_KEY` está definida, a
   pergunta vai para o Claude (`claude-opus-5-5`, ou o valor de `MODELO_ASSISTENTE`). O modelo recebe
   só a pergunta e a descrição do catálogo, nunca dados da Gold. Ele devolve um JSON com saída
   estruturada: a métrica e os filtros vêm de listas fechadas, ou uma recusa. O município vem pelo nome
   e vira código IBGE pela `gold.dim_municipio`; um nome que existe em mais de uma UF faz o assistente
   perguntar qual é. Se o modelo recusar por política de uso, a API refaz a chamada no modelo indicado
   para aquela categoria (`fallbacks: "default"`).
3. **Conferência.** A saída das regras e a do modelo passam pela mesma conferência contra o catálogo:
   a métrica precisa estar ativa, cada filtro precisa ser aceito por ela e o item é obrigatório onde a
   interface exige. O servidor confere de novo na consulta.
4. **Resposta.** O texto é montado pelo código a partir dos `dados` da camada semântica, então não há
   número que não tenha vindo da consulta. O modelo só escreve a frase curta de uma recusa ou de um
   pedido de esclarecimento, e as instruções o proíbem de pôr números, lugares ou listas nela.

Sem a credencial, o assistente funciona só com as regras: offline, sem custo e com o mesmo resultado
toda vez. Nesse modo, o município é informado pelo código IBGE.

## Como usar

Depois de construir a Gold e publicar as métricas (`publicar-metricas`):

```bash
docker compose run --rm carga perguntar --pergunta "Qual a diferença de nota entre escolas com e sem biblioteca em 2024?"
docker compose run --rm carga perguntar --json --pergunta "Qual a média de matemática das escolas estaduais de SP em 2024?"
```

Para usar o modelo, defina `ANTHROPIC_API_KEY` no `.env`. `--sem-modelo` força só as regras mesmo com a
chave definida. Em Python, `eduinfra.assistente.perguntar(pergunta, dsn, modelo=None)` devolve o mesmo
objeto que `--json` imprime: `tipo`, `texto`, `origem`, `metrica`, `versao`, `filtros` e `dados`.

O comando usa o papel de análise (`DATABASE_URL_ANALISE`), o mesmo do `consultar-metrica`. O código de
saída é 0 para resposta, 3 para recusa, 4 para pedido de esclarecimento e 1 para erro da camada
semântica ou da API.

Exemplo de resposta, na Gold nacional (Censo e ENEM 2024). A primeira linha compara só escolas da
mesma rede, estado e localização, a mesma conta e o mesmo número do painel. A segunda descreve o recorte
sem ajuste, que mistura redes e por isso não sustenta conclusão
([paradoxo de Simpson](modelo-analitico.md#comparacao-entre-escolas-parecidas)):

```text
Comparando escolas da mesma rede, estado e localização, as que têm biblioteca têm média 11,2 pontos maior (média geral das cinco notas) que as que não têm, com margem de erro de 1,4 pontos (22.675 escolas, 90,2% do recorte).
Sem o ajuste, misturando redes, estados e localizações: com 533,6 (18.104 escolas), sem 516,2 (7.047 escolas), diferença de 17,4 pontos.

Recorte: ano 2024, Brasil, item biblioteca.
Métrica: diferenca_media_com_sem_item v2.0.0 — Diferença de nota entre escolas com e sem um item. Diferença de média no ENEM entre escolas com e sem um item, comparando só escolas da mesma rede, UF e localização.
Supressão: a diferença sem ajuste some quando um dos lados tem menos de 10 escolas; a ajustada usa só grupos de mesma rede, UF e localização com 10 ou mais escolas de cada lado e some quando esses grupos reúnem menos de 50% das escolas do recorte.
Associação observada: não indica causa e não controla o nível socioeconômico (INSE).
Interpretado por: regras.
```

## Conjunto de teste

O arquivo [`tests/assistente/perguntas.yml`](https://github.com/daviegito/bd2_2026_2_eduinfra/blob/main/tests/assistente/perguntas.yml)
tem 12 perguntas de teste, que cobrem as cinco métricas ativas. Cada uma vem com a métrica e os
filtros esperados. Ele traz também 9 perguntas que devem ser recusadas e 4 que devem gerar um pedido
de esclarecimento.

| # | Pergunta | Métrica | Filtros esperados |
| --- | --- | --- | --- |
| 1 | Qual a média geral do ENEM das escolas do DF em 2024? | `media_enem_escolas` | ano 2024, UF DF, área média geral |
| 2 | Média de matemática no ENEM 2024 das escolas estaduais de SP | `media_enem_escolas` | ano 2024, UF SP, rede estadual, área matemática |
| 3 | Qual a nota média de redação das escolas rurais em 2024? | `media_enem_escolas` | ano 2024, rural, área redação |
| 4 | Qual a média do ENEM em 2024 das escolas com biblioteca no DF? | `media_enem_escolas` | ano 2024, UF DF, biblioteca existente |
| 5 | Média do ENEM 2024 das escolas que não têm biblioteca | `media_enem_escolas` | ano 2024, biblioteca inexistente |
| 6 | Qual a diferença de nota entre escolas com e sem biblioteca em 2024? | `diferenca_media_com_sem_item` | ano 2024, item biblioteca |
| 7 | Diferença na média de matemática entre escolas com e sem internet em SP, 2024 | `diferenca_media_com_sem_item` | ano 2024, UF SP, internet, área matemática |
| 8 | Qual o percentual de escolas por situação da biblioteca no DF em 2024? | `pct_escolas_por_situacao_do_item` | ano 2024, UF DF, item biblioteca |
| 9 | Quantas escolas estaduais do município 5300108 têm internet em 2024? | `pct_escolas_por_situacao_do_item` | ano 2024, município 5300108, rede estadual, internet (destaca existente) |
| 10 | Qual a cobertura da junção ENEM e Censo em 2024? | `cobertura_enem_censo` | ano 2024 |
| 11 | O que diferencia as escolas de alto e baixo desempenho no ENEM 2024? | `perfil_alto_baixo_desempenho` | ano 2024 (todas as redes, média geral) |
| 12 | Perfil das escolas estaduais de desempenho alto e baixo em matemática, 2024 | `perfil_alto_baixo_desempenho` | ano 2024, rede estadual, área matemática |

A resposta esperada de cada pergunta é o valor que a camada semântica devolve para a métrica e os
filtros esperados. O
[teste de integração](https://github.com/daviegito/bd2_2026_2_eduinfra/blob/main/tests/assistente/test_assistente_integracao.py)
confere, na bancada sintética da #83, que o assistente entrega exatamente os mesmos `dados` e a mesma
versão que `semantica.consultar`. Ele roda no job `Validar contrato semântico e papéis` do CI, que
falha se algum teste for ignorado. Os demais testes de
[`tests/assistente/`](https://github.com/daviegito/bd2_2026_2_eduinfra/tree/main/tests/assistente/)
rodam sem banco e sem API: a camada semântica e o cliente da Anthropic são dublês.

```bash
uv run pytest tests/assistente -q
```

### Na Gold nacional

Em 1 de dezembro de 2026, com o ambiente do compose (Censo e ENEM 2024, `dbt build` com PASS=65 e
métricas publicadas), as 10 perguntas foram feitas pelo assistente, só com as regras e com o papel de
análise. As 10 respostas trouxeram os mesmos `dados` e a mesma versão de `semantica.consultar` para a
métrica e os filtros esperados. As 8 recusas e os 4 pedidos de esclarecimento também se confirmaram.

| # | Resposta do assistente |
| --- | --- |
| 1 | 561,4 pontos, 241 escolas, desvio padrão 61,3 |
| 2 | 497,9 pontos, 3.595 escolas, desvio padrão 32,4 |
| 3 | 518,4 pontos, 1.813 escolas, desvio padrão 119,2 |
| 4 | 573,3 pontos, 150 escolas, desvio padrão 63,1 |
| 5 | 516,2 pontos, 7.047 escolas, desvio padrão 55,0 |
| 6 | diferença de 5,3 (estadual), 14,0 (municipal) e 7,8 (privada) pontos; federal suprimida |
| 7 | suprimida em todas as redes: nenhuma tem 10 ou mais escolas com nota em cada um dos lados; é o caso do conjunto que exercita a supressão |
| 8 | existente 35,8% (474 escolas), inexistente 64,2% (851 escolas) |
| 9 | existente 99,3% (700 escolas), inexistente 0,7% (5 escolas) |
| 10 | 85,6% (25.179 de 29.400), 4.221 com código mascarado; o mesmo número de [ENEM](enem.md) |

As linhas 6 e 7 são da versão 1.2.0 da métrica, que comparava por rede sem separar estado e
localização. Em 6 de dezembro de 2026, com a versão 2.0.0 (#122), a pergunta 6 responde 11,2 pontos a
favor de quem tem biblioteca, com margem de 1,4 e 22.675 escolas comparáveis (90,2% do recorte), o
mesmo valor do painel. A pergunta 7 continua suprimida: em SP só 6 escolas com nota em matemática
declararam não ter internet, então nenhum grupo tem 10 escolas de cada lado.

Na primeira versão do conjunto, a pergunta 9 pedia escolas municipais de Brasília e voltava vazia,
porque o DF não tem rede municipal. A resposta estava certa, mas o teste não mostrava nada; ela passou
a pedir a rede estadual.

## Limites

- As regras entendem só o vocabulário do catálogo. Sem a chave da API, uma pergunta com outras
  palavras é recusada, e a resposta lista as palavras que não foram reconhecidas.
- Com o modelo, a interpretação pode variar entre execuções. O valor não varia: ele sai da camada
  semântica, depois da mesma conferência. O conjunto de teste foi validado com as regras. O modelo
  foi testado contra a API com 14 perguntas que as regras não cobrem, uma execução cada
  ([evidências](evidencias/issue-92/README.md)).
- A pergunta enviada ao modelo sai do ambiente da squad para a API da Anthropic. Não envie dado
  pessoal na pergunta. Nenhum dado da Gold é enviado.
- O assistente não guarda histórico: cada pergunta é independente.
- Ele responde só o que o catálogo responde. Perguntas por região, por escola ou sobre INSE dependem
  de novas métricas no catálogo, não do assistente.

## Histórico de Versões

| Versão | Descrição | Autor | Revisão | Data |
| --- | --- | --- | --- | --- |
| 1.0 | Assistente sobre o catálogo, com regras, modelo opcional e conjunto de teste | [Marcos Vinícius](https://github.com/MarcosViniciusG) |  | 1 de dezembro de 2026 |
| 1.1 | Resposta da diferença com o valor ajustado e a margem, igual ao painel (#122) | [Artur Mendonça Arruda](https://github.com/ArtyMend07) |  | 6 de dezembro de 2026 |
