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

## No painel

O topo do [painel](painel.html) tem um bloco "Pergunte ao assistente" que funciona no GitHub Pages, sem
pedir chave ao visitante. Ele não usa a camada semântica: responde com as tabelas de consumo da Gold que
já vêm dentro do painel, as mesmas dos gráficos.

```mermaid
flowchart LR
    V["Visitante<br/>painel no Pages"] -->|"pergunta e ano"| W["Proxy no Cloudflare Workers<br/>guarda a chave do Gemini"]
    W -->|"pergunta, instruções e esquema fixos"| G["API Gemini<br/>gemini-3.5-flash-lite<br/>ou gemini-3.8-flash"]
    G -->|"consulta e filtros"| W
    W -->|"consulta e filtros"| V
    V --> R["EduInfra.responder<br/>números das tabelas embutidas"]
```

1. **Pergunta.** A página manda só a pergunta e o ano do painel para o proxy do projeto, uma função no
   Cloudflare Workers ([`proxy-assistente/`](https://github.com/daviegito/bd2_2026_2_eduinfra/tree/main/proxy-assistente)).
2. **Interpretação.** O proxy guarda a chave da API Gemini como segredo e monta o pedido com instruções e
   esquema fixos. O Gemini recebe a pergunta e a lista do que o painel responde: as consultas, os itens,
   as áreas, as UFs e o ano. Nenhum número da Gold vai junto. A resposta é um JSON com saída estruturada:
   uma consulta e filtros escolhidos de listas fechadas, ou uma recusa, ou um pedido de esclarecimento. O
   proxy devolve ao painel só esses campos.
3. **Resposta.** `EduInfra.responder`, o mesmo módulo JavaScript que escreve as frases do painel,
   confere os valores de novo e monta o texto com os números das tabelas embutidas. A resposta diz o
   recorte, a tabela de origem e a data da Gold. A frase de recusa ou de esclarecimento do modelo é
   descartada se tiver algum algarismo.

| Consulta | Responde | Filtros | Tabela da Gold |
| --- | --- | --- | --- |
| `media` | Média das escolas no ENEM | UF, rede, área | `desempenho_por_recorte` |
| `diferenca_com_sem_item` | Média com e sem um item, diferença sem ajuste e entre escolas parecidas, com margem | item, UF, rede, área | `comparacao_com_sem_item` |
| `situacao_do_item` | Escolas do Censo que têm, não têm, têm em obra, têm inutilizável ou não informaram um item | item, UF, rede, situação | `infra_por_uf` |
| `cobertura` | Escolas do ENEM encontradas no Censo | nenhum | `cobertura_enem` |
| `perfil_das_faixas` | O que diferencia as escolas de maior e de menor desempenho, só no Brasil | rede, área, item | `perfil_alto_baixo_desempenho` |
| `ranking_de_estados` | Os cinco estados com maior ou menor média, ou percentual de escolas com um item | medida, ordem, rede e área (média) ou item (percentual) | `desempenho_por_recorte`, `infra_por_uf` |

Cada consulta aplica só os filtros da tabela. Se o modelo devolver um filtro que a consulta não usa, como
`media` com um item, o painel recusa a pergunta em vez de responder um recorte diferente do anunciado.
Uma situação que apareça na Gold fora das cinco conhecidas é mostrada com o código, sem quebrar a resposta.

O painel tem só o ano em que foi gerado e não tem município nem localização, porque as tabelas de
consumo não descem a esse nível. Perguntas assim são recusadas no painel. O comando `perguntar` responde
a elas, porque consulta a camada semântica no banco.

### O proxy

A chave não pode ir para o painel: ele é um arquivo estático, e qualquer pessoa leria a chave no código
da página. Por isso ela fica só no Worker. O proxy:

- aceita só `POST /perguntar` com `{"pergunta": ..., "ano": ...}`, pergunta de até 400 caracteres, e só
  das origens de `ORIGENS_PERMITIDAS` (o Pages e o `mkdocs serve` local);
- recusa com 413 um corpo acima de 4 KB, pelo `Content-Length` ou durante a leitura, antes de interpretar
  o JSON;
- limita os pedidos a 5 por minuto por visitante e 15 por minuto no total, para proteger a cota gratuita.
  Os limites do Cloudflare são aproximados e contados por local;
- não serve para outro uso do Gemini, porque as instruções e o esquema são fixos no código;
- faz uma segunda tentativa, 1,5 s depois, no modelo reserva (`MODELO_RESERVA`, `gemini-3.8-flash`)
  quando o principal responde 500, 502, 503 ou 504, quando a conexão cai, ou quando a cota do principal
  acaba (429), porque o reserva tem cota própria. São só duas tentativas, dentro de um prazo de 25 s,
  porque toda tentativa conta na cota, mesmo a que volta 503 (o Gemini sobrecarregado, comum no plano
  gratuito). Erros de chave e de pedido (400) não são repetidos. Com `MODELO_RESERVA` vazio, a segunda
  tentativa é no mesmo modelo e só para as falhas passageiras;
- registra no log o código, o motivo e a mensagem de um erro do Gemini, nunca a chave.

O modelo principal é o `gemini-3.5-flash-lite`, por ter a maior cota gratuita. Cada modelo tem a sua cota,
por projeto. Os valores abaixo são os do painel de cotas do AI Studio em 7 de dezembro de 2026; a
documentação do Gemini não os publica:

| Modelo | Papel | Pedidos por minuto | Pedidos por dia |
| --- | --- | --- | --- |
| `gemini-3.5-flash-lite` | principal (`MODELO`) | 15 | 500 |
| `gemini-3.8-flash` | reserva (`MODELO_RESERVA`) | 5 | 20 |

O vocabulário do proxy (`proxy-assistente/src/vocabulario.js`) repete os códigos do painel e da CLI, e
`tests/test_proxy_assistente.py` confere que continuam iguais.

### Configuração

| Onde | Nome | O que é |
| --- | --- | --- |
| Secrets do repositório | `GEMINI_API_KEY` | Chave da API Gemini, do Google AI Studio |
| Secrets do repositório | `CLOUDFLARE_API_TOKEN` | Token do Cloudflare com permissão de editar Workers |
| Secrets do repositório | `CLOUDFLARE_ACCOUNT_ID` | ID da conta do Cloudflare |
| Variáveis do repositório | `URL_ASSISTENTE` | URL pública do proxy, como `https://eduinfra-assistente.<conta>.workers.dev/perguntar` |

O workflow [`assistente.yml`](https://github.com/daviegito/bd2_2026_2_eduinfra/blob/main/.github/workflows/assistente.yml)
tem dois jobs:

| Job | Quando roda | O que faz |
| --- | --- | --- |
| Conferir o proxy e o contrato do Gemini | em todo pull request e push que muda `proxy-assistente/` | confere a sintaxe, monta o Worker com `wrangler deploy --dry-run` (lê o `wrangler.toml` e os limites, sem conta) e roda `proxy-assistente/scripts/testar-gemini.mjs` contra o Gemini de verdade. Sem `GEMINI_API_KEY`, como em PR de fork, o teste com o Gemini é pulado com um aviso |
| Publicar o proxy do assistente | depois do primeiro, na `main` ou à mão (`workflow_dispatch`) | publica o Worker, envia a `GEMINI_API_KEY` como segredo e faz uma pergunta ao Worker publicado em `URL_ASSISTENTE`, com até 4 tentativas a 15 s uma da outra, porque o segredo leva alguns segundos para chegar depois do deploy |

O workflow da documentação gera o painel com `URL_ASSISTENTE`; sem ela, o bloco do assistente sai
desligado e o resto do painel não muda.

### Testes

- `tests/test_proxy_assistente.py` roda o Worker no Node com o Gemini e os limites simulados: origem,
  preflight, pedidos inválidos, corpo grande, limites, erros do Gemini e novas tentativas, chave fora das
  respostas e do log,
  e vocabulário igual ao do painel e da CLI.
- `tests/consumo/test_painel.py` roda `EduInfra.responder` para cada consulta e o script da página com um
  DOM mínimo e o `fetch` simulado: URL ausente, resposta 200, erros 401, 429 e 503, falta de rede e tempo
  esgotado.
- `proxy-assistente/scripts/testar-gemini.mjs` é o único que fala com o Gemini. Ele usa o mesmo código do
  Worker (`interpretar`) com três perguntas, duas que devem virar consultas e uma que deve ser recusada,
  em cada modelo sozinho, com 5 s entre elas. O principal recebe as três; o reserva, só a primeira, para
  poupar os 20 pedidos por dia dele. Sai com 1 se algum modelo recusar o pedido ou interpretar errado; com 3, inconclusivo, se o
  Gemini só responder sobrecarga ou cota; e com 0 se nenhum falhar e ao menos um responder tudo.

```bash
GEMINI_API_KEY=sua-chave node proxy-assistente/scripts/testar-gemini.mjs
```

Para testar localmente, com o [Wrangler](https://developers.cloudflare.com/workers/wrangler/):

```bash
cd proxy-assistente
echo "GEMINI_API_KEY=sua-chave" > .dev.vars   # ignorado pelo git
npx wrangler dev                               # proxy em http://localhost:8787
cd ..
URL_ASSISTENTE=http://localhost:8787/perguntar docker compose --profile analitico run --build --no-deps --rm -e URL_ASSISTENTE -v "$PWD/docs:/app/docs" painel
uv run mkdocs serve                            # painel em http://127.0.0.1:8000/painel.html
```

## Conjunto de teste

O arquivo [`tests/assistente/perguntas.yml`](https://github.com/daviegito/bd2_2026_2_eduinfra/blob/main/tests/assistente/perguntas.yml)
tem 12 perguntas de teste, que cobrem as cinco métricas de grupo. Cada uma vem com a métrica e os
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
- No painel, a pergunta vai para a API Gemini no plano gratuito, em que o Google pode usar o conteúdo
  para melhorar os produtos dele. O painel avisa o visitante para não escrever dados pessoais.
- A cota gratuita do Gemini (500 pedidos por dia no principal e 20 no reserva) é dividida entre todos os
  visitantes e o teste do CI; quando acaba nos dois modelos, o assistente avisa e volta a responder quando
  a cota renova, à meia-noite do horário do Pacífico.
- Ele responde só o que o catálogo responde. Perguntas por região, por escola ou sobre INSE dependem
  de novas métricas no catálogo, não do assistente.

## Histórico de Versões

| Versão | Descrição | Autor | Revisão | Data |
| --- | --- | --- | --- | --- |
| 1.0 | Assistente sobre o catálogo, com regras, modelo opcional e conjunto de teste | [Marcos Vinícius](https://github.com/MarcosViniciusG) |  | 1 de dezembro de 2026 |
| 1.1 | Resposta da diferença com o valor ajustado e a margem, igual ao painel (#122) | [Artur Mendonça Arruda](https://github.com/ArtyMend07) |  | 6 de dezembro de 2026 |
| 1.2 | Assistente no topo do painel com o Gemini, por um proxy no Cloudflare Workers que guarda a chave; as respostas saem das tabelas embutidas | [Marcos Vinícius](https://github.com/MarcosViniciusG) |  | 6 de dezembro de 2026 |
| 1.3 | Filtros aceitos por consulta, as cinco situações do item, limite do corpo no proxy, teste com o Gemini de verdade e job de PR no `assistente.yml` (revisão do PR #127) | [Marcos Vinícius](https://github.com/MarcosViniciusG) |  | 7 de dezembro de 2026 |
| 1.4 | Conferência do Worker publicado com até 4 tentativas, cada uma num arquivo próprio; o conjunto de teste cobre as cinco métricas de grupo | [Marcos Vinícius](https://github.com/MarcosViniciusG) |  | 7 de dezembro de 2026 |
