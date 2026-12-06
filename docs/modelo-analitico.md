# Modelo analítico (Gold)

Há dois caminhos para construir o modelo de infraestrutura: o SQL direto de
`construir-gold`, descrito abaixo como opção nula, e o projeto dbt da issue #48.
O dbt lê um retrato da Silver e dos eventos em `entrada_transformacao`, mantém
os seis marts e integra o fato de desempenho da Silver real do ENEM. A equivalência dos seis marts é verificada por testes de integração
e por [benchmark com dados públicos](evidencias/issue-48/comparacao.md).

As garantias de transação única abaixo pertencem ao construtor SQL. No dbt, as
entradas são fixas durante o job, mas os modelos são publicados separadamente.
Consulte [Transformação declarativa](transformacao.md) para executar, explorar
o grafo, integrar as fontes e entender os limites de publicação.

A Gold responde à pergunta de gestão do projeto: a infraestrutura de uma escola
se reflete no desempenho dos seus alunos no ENEM? Esta página declara o grão de
cada tabela, a decisão de modelagem, as regras da dimensão de variação lenta e o
que ainda depende de outras entregas. O SQL fica em `src/eduinfra/experimentos/modelo_analitico.py`,
em constantes como opção nula; o projeto dbt implementa a decisão do ADR 0005.

## Como rodar

```bash
docker compose build carga
docker compose run --rm carga construir-gold
docker compose run --rm -v "${PWD}/docs:/app/docs" carga comparar-granularidades --saida docs/granularidades.md
```

O `build` vem primeiro: quem já tem a imagem antiga recebe `invalid choice` em
`construir-gold`, porque o comando é novo. O `-v` monta a pasta `docs/` no
contêiner (a imagem não a contém); sem ele o arquivo seria gravado dentro do
contêiner e perdido. No bash use `$(pwd)` no lugar de `${PWD}`.

`comparar-granularidades` mede os dois fatos abaixo; rode com a carga real e faça
o commit de `docs/granularidades.md`, que é a evidência do ADR 0005. Rode de novo
sempre que o desenho dos fatos mudar: os tamanhos e tempos dependem das colunas e
dos índices.

## Garantias da construção

- **Um retrato só da origem.** A construção roda numa transação `REPEATABLE READ`:
  se uma vistoria for confirmada no meio, nenhuma tabela da Gold a enxerga, e as
  tabelas ficam consistentes entre si. A vistoria entra na construção seguinte.
- **Independe do fuso.** A sessão usa UTC e a chave substituta é calculada sobre o
  instante em UTC; mudar o fuso do servidor não muda nenhuma chave.
- **Tudo ou nada.** O schema `gold` é recriado numa transação: quem consulta vê o
  modelo anterior completo ou o novo completo. Rodar duas vezes dá o mesmo resultado.

Limites conhecidos:

- Durante o `drop schema` e a recriação, leituras da Gold esperam o fim da transação.
- A construção grava bastante WAL, e o slot do CDC retém o WAL que o consumidor ainda
  não confirmou. Até o consumidor avançar em passadas vazias, **evite rodar
  `construir-gold` repetidas vezes num banco compartilhado**.

## Tabelas e grãos

| Tabela | Tipo | Grão (uma linha por...) |
| --- | --- | --- |
| `gold.dim_item` | dimensão, tipo 1 | item de infraestrutura do catálogo |
| `gold.dim_municipio` | dimensão, tipo 1 | município |
| `gold.dim_escola` | dimensão, tipo 1 | escola (atributos do Censo) |
| `gold.dim_escola_infraestrutura` | dimensão, **tipo 2** | escola, por intervalo em que o perfil de infraestrutura não mudou |
| `gold.fato_vistoria_item` | fato fino | escola, por item, por vistoria; aponta para a versão do perfil vigente no instante da vistoria, já com o efeito dela |
| `gold.fato_infra_escola_ano` | fato largo | escola, por ano civil em que houve vistoria, com o perfil vigente ao fim do ano |

```mermaid
erDiagram
    dim_municipio ||--o{ dim_escola : "co_municipio"
    dim_escola ||--o{ dim_escola_infraestrutura : "co_entidade"
    dim_escola ||--o{ fato_infra_escola_ano : "co_entidade"
    dim_escola_infraestrutura ||--o{ fato_infra_escola_ano : "escola_infra_sk"
    dim_escola ||--o{ fato_vistoria_item : "co_entidade"
    dim_escola_infraestrutura ||--o{ fato_vistoria_item : "escola_infra_sk"
    dim_item ||--o{ fato_vistoria_item : "item_codigo"
```

## Decisão de modelagem: estrela, com o fato largo como consumo

O modelo é uma **estrela**: dimensões compartilhadas e dois fatos. A camada de
consumo (painel e consultas da pergunta de gestão) lê o fato largo. A tabela única
(*one big table*) foi descartada pelos motivos abaixo, e o ADR 0005 (#6) formaliza
a decisão e define os gatilhos de revisão.

- **Reuso das dimensões.** O fato de desempenho do ENEM tem de apontar para a mesma
  escola e, no tempo, para a mesma versão do perfil. Com tabela única, os atributos
  da escola e o perfil seriam copiados em cada linha de cada fato.
- **Regras de versionamento num lugar só.** A dimensão de variação lenta concentra
  o que é "uma mudança"; numa tabela única essas regras se espalhariam pelas cargas.
- **A medição pesa a favor do largo.** Com o Censo 2024 real, o fato fino tem 17x
  mais linhas e ocupa dezenas de vezes mais espaço que o largo, e as duas consultas
  da mesma pergunta dão resultado idêntico (números em `granularidades.md`).
- **O fino não é descartado.** Continua como detalhe auditável por vistoria e item,
  ligado à versão do perfil; serve às perguntas que o largo não responde.

Revisar a decisão se surgir pergunta que precise de item por instante no grão do
evento como caminho principal, ou se o fato largo deixar de caber nas consultas.

## Tabelas de consumo da gestão

Na E3 o painel lia a estrela, abria o JSON de itens de cada escola e calculava as
médias no navegador. Quem abria o painel recebia escolas soltas e precisava cruzar
filtros para chegar à resposta. Na E4 a estrela continua como núcleo, e por cima dela
o dbt publica em `transformacao/models/marts/gestao` tabelas já agregadas, que
respondem à pergunta de gestão sem JOIN e sem cálculo no consumidor.

| Tabela | Grão (uma linha por...) | O que responde |
| --- | --- | --- |
| `gold.desempenho_por_recorte` | UF, rede e área da prova | como está a nota do recorte |
| `gold.desempenho_por_item` | UF, rede, item, situação do item e área | a nota das escolas em cada situação do item |
| `gold.comparacao_com_sem_item` | UF, rede, item e área | quanto a nota das escolas com o item difere da das sem, no recorte e entre escolas parecidas |
| `gold.perfil_alto_baixo_desempenho` | rede, área da prova e característica | o que as escolas de maior desempenho têm e as de menor não, nas faixas e entre escolas parecidas |
| `gold.infra_por_uf` | UF, rede, item e situação | onde falta infraestrutura, contando todas as escolas do Censo |
| `gold.cobertura_enem` | ano | quantas escolas do ENEM chegaram à análise |
| `gold.escola_desempenho_infra` | escola do ENEM e ano | a mesma informação por escola, uma coluna por item e a lista `itens_existentes`, para consulta, para a lista de escolas do painel e para o ETL reverso |

`uf = 'BR'` é o total do Brasil e `rede = 'todas'` soma as redes. O total sai do
`grouping sets` do PostgreSQL e não de uma soma no consumidor. Grupos com menos de
`minimo_escolas` (10) escolas com nota têm média e desvio nulos e `suprimido = true`.
A faixa de desempenho é o quintil da nota dentro de cada rede (`faixas_de_desempenho`),
para não confundir rede com infraestrutura. As duas variáveis ficam no `dbt_project.yml`.
Em `escola_desempenho_infra` a faixa usa a média geral. No perfil, `int_faixa_por_area`
calcula a faixa em cada área da prova, porque as escolas do topo em Matemática não são
as mesmas do topo em Redação.

O perfil compara quatro tipos de característica (`tipo`): cada item de infraestrutura,
a localização urbana, a UF e ter como existentes pelo menos metade dos itens com
situação informada. Cada uma tem o seu denominador. Nos itens só entram as escolas que
informaram a situação do item, e `ordem` classifica todas as características da rede e
da área pela diferença ajustada, em valor absoluto.

### Comparação entre escolas parecidas

`diferenca` e `diferenca_pp` descrevem o recorte e podem misturar redes, estados e
localizações. Com os dados de 2024, essa mistura chega a inverter o sinal de alguns itens
(paradoxo de Simpson). Juntando todas as redes, a média geral das escolas com cozinha é
46,4 pontos menor, mas é maior nas redes estadual, federal e privada. A municipal não
entra nessa conta porque só três escolas declararam não ter cozinha.

As colunas ajustadas comparam só escolas do mesmo estrato, que reúne rede, UF e
localização. Quando a UF ou a localização é a própria característica do perfil, ela sai
do estrato.

1. `int_item_por_estrato` e `int_perfil_por_estrato` calculam a diferença em cada estrato.
   Só participa o estrato com pelo menos `minimo_escolas` escolas de cada lado e UF conhecida.
2. As diferenças são juntadas com o peso `n1 * n2 / (n1 + n2)`, em que `n1` e `n2` são as
   escolas de cada lado. No perfil, os dois percentuais usam o mesmo peso, então
   `pct_alto_ajustado` e `pct_baixo_ajustado` têm a mesma composição de estratos.
3. O valor ajustado só é publicado quando os estratos comparáveis reúnem pelo menos
   `cobertura_minima_pct` (50) por cento das escolas. `pct_escolas_comparaveis` mostra
   essa parte em todas as linhas com escolas para comparar.
4. `margem_ajustada` e `margem_ajustada_pp` são margens indicativas de 95%, que supõem
   escolas independentes. `diferenca_clara` só é verdadeira quando a diferença passa da
   margem, e o painel só destaca essas linhas.

O painel mostra e ordena os itens pelos valores ajustados e deixa os do recorte na tabela
de conferência. O ajuste não inclui o nível socioeconômico, o porte nem as etapas de
ensino da escola, então o resultado continua sendo uma associação. A métrica
`diferenca_media_com_sem_item` da camada semântica, desde a versão 2.0.0, refaz essa conta a
partir das escolas e devolve os mesmos valores das colunas ajustadas, que o assistente usa na
resposta. O teste de consumo duplo compara a métrica com esta tabela (#122).

Os testes `supressao_de_grupos_pequenos`, `desempenho_por_item_grao_unico`,
`perfil_alto_baixo_coerente`, `ajuste_coerente`, `ajuste_nao_inverte_os_estratos`,
`cobertura_bate_com_o_fato`, `infra_conta_todas_as_escolas` e
`consumo_cobre_o_fato_de_desempenho` rodam no `dbt build`.

```sql
-- Em que itens a rede estadual mais separa as escolas de maior e de menor desempenho?
select tipo, descricao, pct_alto_ajustado, pct_baixo_ajustado, diferenca_ajustada_pp, margem_ajustada_pp
from gold.perfil_alto_baixo_desempenho
where ano = 2024 and rede = 'estadual' and area = 'media_geral' and diferenca_clara
order by ordem
limit 5;
```

### Por que o ajuste é feito assim (#122)

Antes do ajuste, a comparação somava escolas de todas as redes, estados e localizações. No recorte Brasil e todas as redes, o parque
infantil aparecia em primeiro lugar, com 82,6 pontos, e caía para 4,8 comparando escolas da mesma rede, UF e localização. A cozinha
mudava de sinal. Os números estão na #122. As alternativas consideradas foram estas:

| Alternativa | O que eliminou |
| --- | --- |
| Manter a conta sem ajuste | O ranking do painel colocava em primeiro um item que só aparece mais nas escolas privadas, e o sinal da cozinha saía o contrário do sinal nas redes. As colunas sem ajuste continuam publicadas para conferência. |
| Deixar o filtro de rede resolver | O recorte inicial do painel é Brasil e todas as redes. Dentro de uma rede, UFs e localizações continuam misturadas. |
| Pesar cada estrato pelo número de escolas | Um estrato com 300 escolas com o item e 10 sem pesaria 310, embora a diferença dele dependa de 10 escolas. O peso `n1 * n2 / (n1 + n2)` acompanha o lado menor. É o mesmo peso que uma regressão com efeito fixo por estrato daria à diferença de cada estrato. |
| Pareamento ou escore de propensão | Exige um modelo ajustado por item fora do dbt. A camada semântica e o assistente precisam refazer a mesma conta em SQL, e o teste de consumo duplo compara os dois valores. |
| Incluir o INSE no estrato | Avaliado em [evidencias/issue-122](evidencias/issue-122/inse-no-estrato.md). O INSE mais recente é de 2023 e o arquivo por escola não tem escolas privadas, então 6.741 das 25.151 escolas com nota sairiam do ajuste. |

A medição do INSE mostra que parte da diferença que sobra acompanha o nível socioeconômico. Nas escolas públicas, a diferença do esgoto
cai de 5,8 para 0,4 pontos quando o nível do INSE entra no estrato. Por isso o painel continua dizendo que o resultado é uma associação.
A decisão deve ser revista se o INEP publicar o INSE por escola com as redes privadas ou se a Squad integrar o INSE como fonte da Gold.

## Dimensão de variação lenta: `dim_escola_infraestrutura`

Cada versão é o perfil de infraestrutura de uma escola durante um intervalo
`[valid_from, valid_to)`. A versão atual tem `valid_to = 'infinity'` e
`is_current = true`.

| Coluna | Significado |
| --- | --- |
| `escola_infra_sk` | chave substituta da versão: hash de `(co_entidade, valid_from em UTC)` |
| `co_entidade` | escola |
| `valid_from`, `valid_to` | intervalo de vigência, fechado no início e aberto no fim |
| `is_current` | `true` na versão mais recente da escola |
| `vistoria_origem_id` | vistoria que originou a versão |
| `n_itens_conhecidos` | itens com situação conhecida nesta versão |
| `n_existentes`, `n_inexistentes`, `n_em_obra`, `n_inutilizaveis` | contagens por situação |
| `itens` | JSON `item -> situação` |
| `quantidades` | JSON `item -> quantidade`, só dos itens com quantidade conhecida |

### Regras

- **Uma versão nova nasce quando algum item muda** de situação ou de quantidade.
  Uma vistoria que repete o estado anterior não cria versão.
- **`nao_informado` não é estado.** Não cria versão nem apaga o que já se sabia
  do item. É a mesma regra da view `escola_estado_atual` da origem.
- **Quantidade não informada não apaga a conhecida.** Dentro de um trecho de mesma
  situação, uma revisita sem quantidade mantém a última quantidade informada e não
  cria versão. Depois que a situação muda, a quantidade antiga não volta.
- **Empate no mesmo instante** desempata pelo id da vistoria, nos dois fatos e na
  dimensão; duas vistorias do mesmo dia valem pela ordem em que ocorreram.
- **O histórico vem dos eventos insert-only** (`ocorrido_em` da vistoria), não de
  um segundo ano do Censo. Os atributos de `dim_escola` vêm de um único ano e por
  isso não têm histórico a guardar ainda.

### Exemplo

Vistorias da escola 53000001:

| `ocorrido_em` | Origem | Laboratório de ciências | Biblioteca | Internet |
| --- | --- | --- | --- | --- |
| 29/05/2024 | Censo | inexistente | existente | não informado |
| 10/03/2025 | presencial | existente (quantidade 2) | existente | não informado |
| 01/06/2025 | presencial | existente (sem quantidade) | existente | não informado |

Versões resultantes:

| `valid_from` | `valid_to` | `is_current` | Laboratório | Quantidade | Biblioteca | Internet |
| --- | --- | --- | --- | --- | --- | --- |
| 29/05/2024 | 10/03/2025 | não | inexistente | | existente | desconhecida |
| 10/03/2025 | infinity | sim | existente | 2 | existente | desconhecida |

A vistoria de 01/06/2025 não cria versão: repete a situação e não informa a
quantidade, então a de 2 continua valendo. Internet segue desconhecida, porque
nenhuma vistoria disse algo sobre ela.

### Chaves e eventos atrasados

A chave de uma versão é função de `(co_entidade, valid_from)`. Reconstruir a
dimensão depois de um evento atrasado tem dois desfechos:

- Se o evento **muda o estado** (por exemplo, uma vistoria de janeiro de 2024 que
  encontrou o laboratório existente), ele cria uma versão nova no início e as
  versões que já existiam mantêm a chave e o início.
- Se o evento **repete o estado** da versão seguinte, as duas se fundem: a versão
  passa a começar na data do evento atrasado e a **chave antiga deixa de existir**.
  Isso é inerente a derivar a chave do início.

Em nenhum dos casos uma chave passa a apontar para outra versão: ou ela segue
apontando para a mesma, ou deixa de existir. Como a Gold é reconstruída inteira, os
fatos são reconstruídos junto e não ficam com chave pendente; quem guardar chaves
fora da Gold deve tratá-las como válidas só até a próxima construção.

Consulta de um dia específico (ponto no tempo):

```sql
select itens ->> 'lab_ciencias'
from gold.dim_escola_infraestrutura
where co_entidade = 53000001
  and valid_from <= '2025-04-01' and '2025-04-01' < valid_to;
```

## Duas granularidades

O fato **fino** é o evento: preserva tudo, mas responder "como a escola estava no
ano X" exige escolher a última vistoria de cada escola e não herda o estado de
anos anteriores. O fato **largo** guarda o perfil do ano, herdado pela dimensão
de variação lenta, com um item por coluna. `comparar-granularidades` roda a mesma
pergunta nos dois (% de escolas com laboratório de ciências por UF e rede, no ano
de maior cobertura) e confere se as respostas são iguais. Se divergirem, o comando
avisa; a herança entre anos é uma causa possível, mas não a única.

## Integrações e evolução do modelo

- **ENEM integrado no dbt.** `fato_desempenho_escola_ano` tem grão
  `(co_entidade, ano)` e preserva médias, contagens de notas válidas e de participantes
  da Silver. Só inclui escolas encontradas na dimensão do Censo; as exclusões ficam
  no resumo. Não há corte adicional em 30 participantes. A referência analítica da
  infraestrutura é `data_referencia_infraestrutura`, configurada por
  `DATA_REFERENCIA_ENEM` (2024-11-03 por padrão), e não uma data individual fornecida
  pelo microdado. A junção é `valid_from <= referência < valid_to`; sem estado
  conhecido nesse instante, a chave SCD fica nula, sem inventar um perfil.
- **Fonte de eventos única.** Decidida no
  [ADR 0008](adr/0008-fonte-canonica-de-eventos.md): a Gold copia uma versão da
  tabela Delta `warehouse/eventos_vistoria` para `fonte.eventos_vistoria`, confere
  com a origem e lê só essa cópia nos três pontos de eventos: `stg_mudanca_item`
  (de onde sai a dimensão de variação lenta), o fato fino e os anos do fato largo.
  Vistoria sem item não é evento e não cria ano no fato largo.
- **Histórico real só cresce com o tempo.** Com apenas a carga do Censo, cada
  escola tem uma versão. Versões novas aparecem conforme as vistorias presenciais
  chegam.
