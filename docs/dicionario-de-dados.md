# Dicionário de dados

Este dicionário explica os dados usados na E4: o que uma linha representa,
as chaves, os campos de negócio e as regras de interpretação. O ano das fontes
integradas é **2024**. Aceitar outros anos no schema não significa que tenham
sido carregados.

O schema `public` guarda a origem e o retorno operacional; `gold` guarda os
modelos analíticos; `metricas` publica o contrato de consulta. **PK** é chave
primária; **FK** é referência entre tabelas; **grão** é o significado de uma linha.
As referências da Gold abaixo são relacionamentos do modelo e dos testes dbt,
não uma declaração de que todas sejam constraints físicas de FK no PostgreSQL.

## Como localizar a definição completa

| Conteúdo | Fonte de verdade |
| --- | --- |
| Tipos, obrigatoriedade, PK, FK e restrições da origem | [Migrações Alembic](https://github.com/daviegito/bd2_2026_2_eduinfra/tree/main/alembic/versions), aplicadas em sequência |
| Colunas, fórmulas e grão da Gold | [Modelos SQL e YAML dbt](https://github.com/daviegito/bd2_2026_2_eduinfra/tree/main/transformacao/models) e [catálogo navegável](dbt/index.html) |
| Linhagem dos campos e das fontes | [Catálogo e linhagem](linhagem.md) |
| Fórmulas, filtros, versões e supressão dos indicadores | [Métricas](metricas.md) |
| Dados pessoais, acesso e tratamento | [LGPD](lgpd.md) e [controle de acesso](controle-de-acesso.md) |

Este guia apresenta os campos principais para leitura e uso do projeto. O
catálogo dbt complementa os campos técnicos, intermediários e de consumo;
as migrações documentam as restrições exatas da origem. Mudanças de schema ou
significado devem atualizar estas definições junto com o código.

## Origem — cadastros e eventos

### `public.municipio`

**Grão:** um município. **PK:** `co_municipio`. Fonte: cadastro do Censo Escolar.

| Campo | Tipo | Significado e regra |
| --- | --- | --- |
| `co_municipio` | integer | Código IBGE; identifica o município |
| `no_municipio` | text | Nome do município |
| `sg_uf` | char(2) | Sigla da UF, como DF |
| `co_uf` | smallint | Código numérico da UF; restrição entre 11 e 53 |

Todos esses campos são obrigatórios. Fonte: migração 0001.

### `public.escola`

**Grão:** uma escola. **PK:** `co_entidade`. Fonte: cadastro do Censo Escolar.

| Campo | Tipo | Significado e regra |
| --- | --- | --- |
| `co_entidade` | integer | Código INEP da escola; chave de junção com o ENEM |
| `no_entidade` | text | Nome da escola |
| `co_municipio` | integer | FK para `municipio.co_municipio` |
| `tp_dependencia` | smallint | 1 federal, 2 estadual, 3 municipal, 4 privada |
| `tp_localizacao` | smallint | 1 urbana, 2 rural |
| `ano_censo_referencia` | smallint | Ano do cadastro; schema aceita 2007–2100, mas a carga analisada é 2024 |
| `registrado_em` | timestamptz | Momento de registro no banco; padrão `now()` |

Todos esses campos são obrigatórios. Fonte: migração 0001.

### `public.item_infraestrutura`

**Grão:** um tipo de item. **PK:** `codigo`. São 17 itens no catálogo inicial.

| Campo | Tipo | Significado e regra |
| --- | --- | --- |
| `codigo` | text | Identificador, como `biblioteca` ou `lab_ciencias` |
| `descricao` | text | Nome legível do item |
| `coluna_censo` | text | Coluna correspondente na fonte, como `IN_BIBLIOTECA`; única |
| `categoria` | text | `pedagogico`, `esportivo`, `basico`, `acessibilidade` ou `tecnologia` |

Todos esses campos são obrigatórios. Fonte: migração 0002.

### `public.tecnico`

**Grão:** um técnico ou identidade usada pelo sistema. **PK:** `id`.

| Campo | Tipo | Significado e regra |
| --- | --- | --- |
| `id` | bigint identity | Identificador interno gerado pelo banco |
| `matricula` | text | Identificador único; dado pessoal |
| `nome` | text | Nome; dado pessoal |
| `lotacao_uf` | char(2) | UF de lotação |
| `ativo` | boolean | Situação do cadastro; padrão verdadeiro |
| `registrado_em` | timestamptz | Momento de registro; padrão `now()` |

Todos esses campos são obrigatórios. Os registros atuais são sintéticos; isso
não elimina a classificação pessoal de nome e matrícula. Não são exportados
como atributos de identificação para a análise. Fontes: migração 0003 e [LGPD](lgpd.md).

### `public.vistoria`

**Grão:** uma observação de uma escola em um instante. **PK:** `id`.
Insert-only: UPDATE, DELETE e TRUNCATE são bloqueados por triggers.

| Campo | Tipo | Significado e regra |
| --- | --- | --- |
| `id` | bigint identity | Identificador da vistoria |
| `co_entidade` | integer | FK para `escola.co_entidade` |
| `tecnico_id` | bigint | FK para `tecnico.id` |
| `origem` | text | `censo_escolar`, `vistoria_presencial` ou `autodeclaracao_escola` |
| `ocorrido_em` | timestamptz | Quando ocorreu a observação; não pode ser posterior ao registro |
| `registrado_em` | timestamptz | Quando o dado entrou no banco; padrão `now()` |
| `observacao` | text, opcional | Texto livre; não deve ser usado como canal de dados pessoais |

Só `observacao` admite nulo. A migração 0009 restringe as datas a valores finitos,
com ano UTC entre 1 e 9999. Uma observação derivada do Censo não comprova uma
vistoria presencial. Fontes: migrações 0003 e 0009.

### `public.vistoria_item`

**Grão e PK:** um par `(vistoria_id, item_codigo)`. Também é insert-only.

| Campo | Tipo | Significado e regra |
| --- | --- | --- |
| `vistoria_id` | bigint | FK para `vistoria.id`; obrigatório |
| `item_codigo` | text | FK para `item_infraestrutura.codigo`; obrigatório |
| `situacao` | enum `situacao_item` | Estado do item; obrigatório, conforme domínio abaixo |
| `quantidade` | integer, opcional | Quantidade observada; nula ou maior/igual a zero |

Fonte: migração 0003. Quantidade nula não é quantidade zero.

### Domínio de situação

| Valor | Significado |
| --- | --- |
| `existente` | Item registrado como existente |
| `inexistente` | Item registrado como inexistente |
| `em_obra` | Item em obra |
| `inutilizavel` | Item registrado como inutilizável |
| `nao_informado` | Não há informação; não equivale a inexistência |

Na dimensão histórica, uma informação desconhecida preserva o conhecimento
anterior; ela não apaga automaticamente uma situação já conhecida. O booleano
anual de um item indica se a situação é `existente`: falso também pode decorrer
de `em_obra` ou `inutilizavel`, e nulo indica ausência de informação no perfil.
Para comparar “com” e “sem”, as métricas usam suas regras explícitas, não uma
interpretação genérica de `false`.

## Controle da ingestão e eventos analíticos

### `public.ingestao_execucao`

**Grão:** uma execução concluída da ingestão. **PK:** `id`. O manifesto é gravado
na transação da carga. Fontes: migrações 0006 e 0008.

| Campo | Tipo | Significado |
| --- | --- | --- |
| `id` | bigint identity | Identificador da execução |
| `fonte` | text | `censo` ou `enem` |
| `ano` | smallint | Ano da fonte; nome atual da antiga coluna `ano_censo` |
| `arquivo_origem` | text | Arquivo processado |
| `hash_sha256` | char(64) | Impressão do arquivo para rastreabilidade e reexecução |
| `forcada` | boolean | Indica carga forçada; padrão falso |
| `municipios_inseridos`, `escolas_inseridas`, `vistorias_inseridas`, `itens_inseridos` | integer | Contagens obrigatórias no Censo; podem ser nulas no ENEM, que não grava no OLTP |
| `linhas_publicadas` | integer, opcional | Contagem publicada na Silver |
| `iniciado_em`, `concluido_em` | timestamptz | Início e conclusão da execução |

Os campos não indicados como opcionais ou condicionais são obrigatórios.

### `warehouse/eventos_vistoria` — Delta

**Grão e chave de merge:** `(vistoria_id, item_codigo)`. Fonte canônica da Gold
para eventos, compartilhada por linha de base, CDC e reconciliação de atrasados.
Os campos de negócio incluem escola (`co_entidade`), item (`item_codigo`),
`situacao`, `quantidade`, `origem`, `ocorrido_em` e `registrado_em`.
Datas de ocorrência e de registro têm significados distintos: a primeira situa
o evento no histórico, a segunda identifica sua chegada à origem.
Ver [CDC](cdc-e-semantica-de-entrega.md), [camada analítica](camada-analitica.md)
e [ADR 0008](adr/0008-fonte-canonica-de-eventos.md) para schema e garantias.

## Gold — dimensões e fatos

A Gold é construída pelo dbt. Os tipos físicos e as colunas completas podem ser
consultados no [catálogo dbt](dbt/index.html); aqui são descritos os campos de
negócio e de relacionamento. Os modelos com ENEM dependem dessa fonte habilitada.

### Dimensões de cadastro

| Modelo e grão | Campos e significado |
| --- | --- |
| `gold.dim_municipio`: um município | `co_municipio` identifica o município; `no_municipio` é o nome; `sg_uf` e `co_uf` identificam a UF |
| `gold.dim_escola`: uma escola | `co_entidade` identifica a escola; `no_entidade` é o nome; `co_municipio` relaciona o município; `tp_dependencia` preserva o código da rede; `rede` traduz para federal/estadual/municipal/privada; `localizacao` traduz para urbana/rural; `ano_censo_referencia` é o ano do cadastro |
| `gold.dim_item`: um tipo de item | `item_codigo` identifica o item; `descricao` é seu nome; `categoria` é sua classificação |

### `gold.dim_escola_infraestrutura`

**Grão:** uma versão do perfil de infraestrutura de uma escola.
**Chave substituta:** `escola_infra_sk`; unicidade também por `(co_entidade, valid_from)`.

| Campo | Significado e regra |
| --- | --- |
| `escola_infra_sk` | Identificador bigint calculado por hash da escola e do início UTC da versão |
| `co_entidade` | Escola à qual o perfil pertence |
| `valid_from`, `valid_to` | Vigência `[início, fim)`: inclui início, exclui fim; a última versão termina em `infinity` |
| `is_current` | Indica a última versão da escola |
| `vistoria_origem_id` | Vistoria associada ao início da versão |
| `n_itens_conhecidos` | Número de itens com situação conhecida |
| `n_existentes`, `n_inexistentes`, `n_em_obra`, `n_inutilizaveis` | Contagens por situação no perfil |
| `itens` | JSONB de código do item para situação conhecida |
| `quantidades` | JSONB de código do item para quantidade conhecida |

O histórico é SCD Tipo 2: fatos se associam à versão válida na data do evento
ou na referência analítica, não necessariamente à versão mais recente.

### `gold.fato_vistoria_item`

**Grão e unicidade:** `(vistoria_id, item_codigo)`.

| Campo | Significado |
| --- | --- |
| `vistoria_id`, `item_codigo` | Identificam a observação do item |
| `co_entidade` | Escola observada |
| `ocorrido_em` | Instante do evento |
| `data_ocorrencia` | Data civil do evento em UTC |
| `origem` | Censo, presencial ou autodeclaração; só presencial conta como visita no ETL reverso |
| `escola_infra_sk` | Perfil vigente no instante do evento; pode ser nulo se não houver perfil correspondente |
| `situacao`, `quantidade` | Estado e quantidade observados |

### `gold.fato_infra_escola_ano`

**Grão e unicidade:** `(co_entidade, ano)` para anos com evento da escola.

| Campo | Significado |
| --- | --- |
| `co_entidade`, `ano` | Escola e ano civil em UTC |
| `escola_infra_sk` | Perfil no fim do ano, ou no instante atual se o fim do ano ainda não ocorreu |
| `n_itens_conhecidos`, `n_existentes`, `n_inexistentes`, `n_em_obra`, `n_inutilizaveis` | Contagens do perfil; zero quando não há perfil associado |
| `pct_existentes` | `100 × existentes / conhecidos`; nulo quando não há itens conhecidos |
| Uma coluna por item, como `biblioteca` | Booleano: situação existente; nulo quando o item não está informado no perfil |

### `gold.fato_desempenho_escola_ano`

**Grão e unicidade:** `(co_entidade, ano)` do ENEM encontrado no Censo.

| Campo | Significado e regra |
| --- | --- |
| `co_entidade`, `ano` | Código INEP e edição do ENEM |
| `data_referencia_infraestrutura` | Data usada para escolher o perfil de infraestrutura associado à prova |
| `escola_infra_sk` | Perfil vigente nessa referência; pode ser nulo sem perfil correspondente |
| `n_participantes` | Participantes agregados da escola |
| `media_cn`, `media_ch`, `media_lc`, `media_mt` | Médias por área entre participantes presentes com nota válida |
| `media_redacao` | Média de redação, incluindo zero oficial de redação anulada |
| `media_geral` | Média das médias individuais das cinco provas entre participantes com as cinco notas válidas; não é necessariamente a média das cinco médias por área |

As médias podem ser nulas quando não há participantes válidos. Os dados da
Silver são agregados por escola; o consumo não expõe linhas de participantes.

## Gold — tabelas para o painel

| Modelo | Grão e uso |
| --- | --- |
| `escola_desempenho_infra` | Escola/ano; reúne cadastro, notas, referência de infraestrutura e itens, com faixa de desempenho |
| `desempenho_por_recorte` | Ano, UF, rede e área; médias das escolas e desvio, com supressão por tamanho do grupo |
| `desempenho_por_item` | Recortes por item e situação; comparação de desempenho por infraestrutura |
| `comparacao_com_sem_item` | Recortes por item; resultados com/sem e ajuste por rede, UF e localização |
| `perfil_alto_baixo_desempenho` | Ano, rede, área e característica; comparação das faixas de maior/menor nota |
| `infra_por_uf` | Ano, UF, rede, item e situação; contagens e percentuais |
| `cobertura_enem` | Ano; escolas do ENEM com e sem correspondência no Censo |

Os grupos de UF/rede podem incluir totais nacionais e de todas as redes;
não se deve somar totais e subgrupos como se fossem populações distintas.
Ver os grãos completos no [modelo analítico](modelo-analitico.md) e no catálogo dbt.

| Campo ou família | Significado e cuidado de uso |
| --- | --- |
| `n_escolas` e contagens com/sem item | Quantidade de escolas, não de participantes do ENEM |
| `media`, `media_geral` | Ver o modelo: média escolar e média de um grupo de escolas não são a mesma operação |
| `diferenca` | Diferença descritiva sem ajuste; pode misturar populações |
| `diferenca_ajustada`, `margem_ajustada` | Comparação dentro de rede, UF e localização e margem indicativa; não estimam efeito causal |
| `n_escolas_comparaveis`, `pct_escolas_comparaveis` | Cobertura das escolas incluídas nos grupos comparáveis |
| `faixa_desempenho` | `alto`, `intermediario`, `baixo` ou `sem_nota`; alto/baixo são quintis dentro da rede |
| `itens_existentes` | Lista dos códigos de itens existentes para a escola |

As médias de grupo usam peso igual por escola. Grupos pequenos têm supressão;
a comparação ajustada exige cobertura mínima conforme o [catálogo de métricas](metricas.md).
Nulo pode representar ausência de nota, falta de perfil ou supressão, conforme
o campo. Não substituir indiscriminadamente por zero.

## Retorno operacional — ETL reverso

### `public.lote_priorizacao_vistoria`

**Grão:** uma publicação da fila. **PK:** `id`.

| Campo | Tipo | Significado |
| --- | --- | --- |
| `id` | bigint identity | Identificador do lote |
| `metrica`, `versao_metrica`, `status_metrica` | text | Regra, versão e status usados na publicação |
| `impressao` | text | SHA-256 da regra e das linhas; resultado igual ao lote vigente não gera nova gravação |
| `calculado_em`, `publicado_em` | timestamptz | Momento da leitura da Gold e da publicação na origem |
| `ultima_vistoria_na_gold` | bigint | Maior id de vistoria presente na Gold lida; referência para detectar novas visitas |
| `escolas` | integer | Quantidade de escolas no lote; maior/igual a zero |

Todos os campos são obrigatórios. Fonte: migração 0011.

### `public.fila_priorizacao_vistoria`

**Grão e PK:** `(lote_id, co_entidade)`.

| Campo | Tipo | Significado |
| --- | --- | --- |
| `lote_id` | bigint | FK para o recibo do lote |
| `co_entidade` | integer | FK para a escola |
| `sg_uf` | char(2) | UF da escola |
| `rede` | text | Rede pública: federal, estadual ou municipal |
| `posicao_na_uf` | integer | Ordem positiva, única por lote e UF |
| `media_geral` | double precision | Média observada da escola; não é a média encolhida usada para ordenar |
| `percentil` | double precision | Posição relativa calculada sobre a média encolhida dentro de rede e UF |

Todos os campos são obrigatórios. A regra ativa usa encolhimento bayesiano para
priorizar, mas a tabela guarda a média observada em `media_geral`. Fonte:
[métrica de prioridade](https://github.com/daviegito/bd2_2026_2_eduinfra/blob/main/metricas/prioridade_vistoria.yml)
e migração 0011.

`fila_priorizacao_vigente` expõe o último lote, com nomes, versão e indicador
`vistoriada`. `fila_priorizacao_uf` restringe a fila à UF do papel conectado.
O indicador de visita considera uma vistoria presencial posterior ao maior id
presente na Gold usada pelo lote. Ver [ETL reverso](etl-reverso.md).

## Exemplo de leitura

Uma escola identificada por `co_entidade` pode ter várias vistorias. Em cada
uma, o item `biblioteca` possui uma situação. Essas observações formam versões
em `dim_escola_infraestrutura`. O fato de desempenho de 2024 referencia a versão
vigente na data analítica da infraestrutura. A comparação de médias agrupa as
escolas segundo a regra da métrica; uma diferença positiva é uma associação,
não prova de que construir uma biblioteca elevaria a nota naquele valor.
