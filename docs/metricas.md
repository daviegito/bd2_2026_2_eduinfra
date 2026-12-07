# Métricas

As métricas da plataforma são definidas em
[`metricas/`](https://github.com/daviegito/bd2_2026_2_eduinfra/tree/main/metricas),
um arquivo por métrica. Qualquer consumidor (painel, consultas, ETL reverso) deve
seguir essa definição.

| Métrica | Descrição | Grão do resultado | Versão |
| --- | --- | --- | --- |
| [`media_enem_escolas`](https://github.com/daviegito/bd2_2026_2_eduinfra/blob/main/metricas/media_enem_escolas.yml) | Média das escolas no ENEM, por área | grupo filtrado | 1.2.0 |
| [`diferenca_media_com_sem_item`](https://github.com/daviegito/bd2_2026_2_eduinfra/blob/main/metricas/diferenca_media_com_sem_item.yml) | Diferença de nota entre escolas com e sem um item, comparando escolas da mesma rede, UF e localização | grupo filtrado | 2.0.0 |
| [`pct_escolas_por_situacao_do_item`](https://github.com/daviegito/bd2_2026_2_eduinfra/blob/main/metricas/pct_escolas_por_situacao_do_item.yml) | Percentual de escolas por situação de um item | grupo filtrado x situação | 1.2.0 |
| [`cobertura_enem_censo`](https://github.com/daviegito/bd2_2026_2_eduinfra/blob/main/metricas/cobertura_enem_censo.yml) | Percentual de escolas do ENEM encontradas no Censo | nacional x ano | 1.2.0 |
| [`perfil_alto_baixo_desempenho`](https://github.com/daviegito/bd2_2026_2_eduinfra/blob/main/metricas/perfil_alto_baixo_desempenho.yml) | O que as escolas da faixa alta de nota têm e as da faixa baixa não | rede x área x característica | 1.0.0 |
| [`prioridade_vistoria`](https://github.com/daviegito/bd2_2026_2_eduinfra/blob/main/metricas/prioridade_vistoria.yml) | Escolas públicas a vistoriar primeiro | escola | 0.2.0 (rascunho) |

## Regras comuns

- A média do ENEM é a média das médias escolares: cada escola tem o mesmo peso.
- Grupos com menos de 10 escolas com nota não têm média exibida.
- "Sem o item" significa situação `inexistente`.
- A diferença com e sem item compara só escolas da mesma rede, UF e localização e junta os grupos com
  peso n1 × n2 / (n1 + n2), a mesma conta de `comparacao_com_sem_item` na Gold (#122).
- Faixa alta e faixa baixa são o quinto superior e o quinto inferior da nota (quintis, `faixas_de_desempenho: 5`
  no `dbt_project.yml`), calculados dentro de cada rede e em cada área da prova.

## Formato do arquivo

| Campo | Conteúdo |
| --- | --- |
| `nome` | igual ao nome do arquivo |
| `titulo`, `descricao` | o que o número significa |
| `versao`, `status` | `ativa`, `rascunho` ou `descontinuada` |
| `historico` | todas as versões, da mais recente para a mais antiga, com data e o que mudou |
| `dono` | responsável por aprovar mudanças |
| `formula` | SQL executável sobre as views, com o CTE `parametros` fornecido pelo publicador |
| `grao` | o que é uma linha nas tabelas lidas |
| `fonte` | tabelas lidas |
| `filtros` | o que pode ser escolhido no painel ou na consulta |
| `supressao` | `minimo` de escolas e a `regra` de quando o valor não é mostrado |
| `consumidores` | quem usa a métrica |
| `interface` | nomes técnicos dos filtros aceitos e se exige item |

## Versionamento

| Mudança | Versão |
| --- | --- |
| O valor muda para a mesma entrada (fórmula, grão, filtro, supressão) | maior: 1.0.0 → 2.0.0 |
| Novo filtro, sem alterar valores existentes | menor: 1.0.0 → 1.1.0 |
| Só texto | correção: 1.0.0 → 1.0.1 |

Toda nova versão entra no topo do campo `historico` do próprio arquivo.

## Cálculos duplicados

- A contagem de escolas sem biblioteca em `otimizacao_consulta.py` usa
  `biblioteca is false`, que inclui `em_obra` e `inutilizavel`; o painel usa só
  `inexistente`.
- A cobertura ENEM x Censo é calculada em `painel.py`, `cobertura_enem.py` e
  `fontes_transformacao.py`.

## Teste

`tests/test_metricas.py` verifica se cada arquivo tem os campos obrigatórios, se a
versão atual é a primeira do `historico`, se as tabelas da Gold citadas existem e se o mínimo de
supressão do painel é o mesmo da definição. Roda com os testes sem banco e na etapa
`testar_gold` do orquestrador.

```bash
uv run pytest tests/test_metricas.py -q
```

## Interface executável da camada semântica

Depois de construir a Gold, publique as definições ativas. O orquestrador já executa
`publicar_metricas` depois do dbt e antes de `testar_gold`. Para execução manual:

```bash
docker compose run --rm carga publicar-metricas
docker compose run --rm carga consultar-metrica --metrica media_enem_escolas --filtros '{"ano":2024,"uf":"DF","area":"media_mt"}'
docker compose run --rm carga consultar-metrica --metrica diferenca_media_com_sem_item --filtros '{"ano":2024,"item":"biblioteca"}'
```

A leitura devolve JSON com `metrica`, `versao`, `filtros` enviados e `dados`.
Python: `eduinfra.semantica.consultar(dsn, nome, filtros)` devolve o mesmo objeto.
No SQL, a função homônima devolve somente o array de dados:

```sql
select metricas.media_enem_escolas('{"ano":2024,"uf":"DF","area":"media_mt"}'::jsonb);
select * from metricas.definicoes;
```

| Métrica | Filtros aceitos |
| --- | --- |
| `media_enem_escolas` | `ano`, `uf`, `municipio`, `rede`, `localizacao`, `area`, `item` e `situacao` juntos |
| `diferenca_media_com_sem_item` | `ano`, `uf`, `municipio`, `rede`, `localizacao`, `area`, `item` obrigatório |
| `pct_escolas_por_situacao_do_item` | `ano`, `uf`, `municipio`, `rede`, `localizacao`, `item` obrigatório |
| `cobertura_enem_censo` | somente `ano` |
| `perfil_alto_baixo_desempenho` | `ano`, `rede`, `area`; sem rede, devolve a linha `todas`. É nacional: não aceita UF nem município |

`ano` é inteiro obrigatório entre 1 e 9999; não existe ano implícito.
Um ano sem dados é um recorte vazio válido. `municipio` é código IBGE inteiro
e precisa existir em `gold.dim_municipio`; código desconhecido é erro. UF em maiúsculas; rede: `federal`, `estadual`, `municipal`, `privada`;
localização: `urbana`, `rural`. Área padrão `media_geral`, ou `media_cn`, `media_ch`,
`media_lc`, `media_mt`, `media_redacao`. Item deve existir em `gold.dim_item`.
Situação: `existente`, `inexistente`, `em_obra`, `inutilizavel`, `nao_informado`.

Filtros desconhecidos e combinações inválidas falham no servidor, inclusive quando
a população está vazia. Cobertura não aceita UF/rede: códigos ENEM sem correspondência
não podem receber esses atributos com segurança. Filtro opcional ausente significa
sem restrição; JSON `null` nos filtros textuais também significa ausência.

Média devolve `n_escolas`, `media`, `desvio_padrao` amostral. Diferença devolve uma
linha para o recorte. `diferenca_ajustada`, `margem_ajustada` (indicativa de 95%),
`n_escolas_comparaveis`, `pct_escolas_comparaveis` e `diferenca_clara` comparam só escolas
parecidas, e o valor ajustado some quando os grupos comparáveis reúnem menos de
`cobertura_minima_pct` (50) por cento das escolas. `n_com`, `n_sem`, `media_com`, `media_sem` e
`diferenca` descrevem o recorte sem ajuste, e um lado abaixo de dez escolas suprime a média dele e a
diferença. Percentuais devolvem `situacao`,
`n_escolas`, `percentual`, incluindo desconhecidos no denominador; arredondamento
individual pode fazer a soma diferir de 100,0. Cobertura devolve `escolas_enem`,
`encontradas`, `nao_encontradas`, `mascaradas`, `percentual`. Perfil devolve uma linha por
característica, na ordem da diferença ajustada: `tipo`, `caracteristica`, `descricao`, `n_alto`,
`n_alto_conhecido`, `pct_alto`, `n_baixo`, `n_baixo_conhecido`, `pct_baixo`, `diferenca_pp`, os percentuais e
a diferença ajustados, a margem, `n_escolas_comparaveis`, `pct_escolas_comparaveis`, `diferenca_clara` e
`ordem`, os mesmos campos que o painel lê; a característica com menos de dez escolas informadas em uma das faixas não
aparece. É a única métrica que lê uma tabela pronta da Gold (`gold.perfil_alto_baixo_desempenho`), porque
o cálculo das faixas e do ajuste já está no dbt; a métrica fixa o recorte, a supressão e a versão. O perfil
é nacional, por rede: as faixas são calculadas dentro de cada rede, em todo o Brasil (a linha `todas` junta
as faixas de cada rede), e a UF é uma das características, não um filtro. Por isso o painel não mostra as
frases do perfil quando há um estado no filtro (#126). A supressão repete a regra da Gold (`minimo_escolas`)
na definição, e `tests/test_metricas.py` confere que os dois mínimos são iguais. Se uma tabela que a fórmula
lê direto não existir na Gold (Gold antiga ou `dbt build` parcial), a publicação deixa só essa métrica
indisponível; as que leem pelas bases de `metricas` continuam publicadas.

População vazia ou média suprimida devolve `[]`; cobertura vazia devolve contagens
zero e percentual `null`. Notas nulas não entram na contagem de médias. O percentual
de infraestrutura usa todas as escolas Censo do ano e o perfil SCD na data de
referência, incluindo escolas sem ENEM; médias usam o perfil referenciado pelo fato.

A publicação é transacional e não escreve na origem nem materializa outra cópia da
Gold. Precisa de permissão para criar objetos em `metricas` e ler suas fontes.
Com o #110, **eduinfra_dbt publica e é dono dos objetos**. A CLI usa
`DATABASE_URL_TRANSFORMACAO` para publicar e `DATABASE_URL_ANALISE` para
consultar, com fallback para `DATABASE_URL` enquanto o papel de análise não é
configurado. Na ausência da primeira, a publicação usa a DSN configurada. O
orquestrador pode publicar assumindo o papel dbt, do qual é membro. A carga não
recebe `EXECUTE` nas funções nem leitura da entrada congelada para contornar
essa separação.

Funções públicas são `SECURITY DEFINER`, com `search_path` fixo em
`pg_catalog, pg_temp`, SQL versionado e referências qualificadas. Painel e análise
recebem somente `USAGE` no schema, `SELECT` em `metricas.definicoes` e `EXECUTE`
nas funções ativas. Não recebem acesso a `base_analise`, `base_cobertura` ou ao
validador interno; `PUBLIC` não recebe execução. A publicação revoga também os
privilégios padrão amplos que a 0010 cria para tabelas futuras em `metricas`.
Isso restringe esta interface; não revoga o acesso direto à Gold que o #110
concede separadamente a painel/análise. Se a supressão precisar proteger toda a
Gold, a matriz de acesso da #86 também terá de restringir essas tabelas.

Na atualização de uma instalação já publicada, a etapa administrativa de migração
chama `semantica.preparar_acesso`: normaliza donos das funções antigas e fecha
as bases antes da publicação de rotina. No #110, que reorganizou a CLI, essa chamada
precisa ser preservada em `origem/comandos.py:migrar`, após o Alembic, usando a DSN
administrativa. Depois, a publicação dbt recria o contrato com os privilégios
restritos. Não executar novamente a 0010 isoladamente depois dessa etapa.
A bancada aplica o snapshot `0d83bc2` da 0010 e cobre a atualização de objetos
anteriores ao controle de acesso. Não expõe credenciais no resultado.

Após mudar o catálogo ou reconstruir a Gold, execute a publicação novamente.
A interface Python verifica versão e hash composto (YAML, todos os arquivos SQL e versão da interface) contra `metricas.definicoes`; se divergirem,
a leitura falha pedindo republicação. Leitores SQL devem acompanhar essa view para
identificar a versão publicada. `prioridade_vistoria` segue como rascunho, sem função
publicada: depende da confirmação das regras para a #85.

A migração dos cálculos duplicados do painel e dos outros consumidores deve ocorrer
nas respectivas issues. Esta interface não altera a branch de outro integrante.
A [comparação reproduzível](evidencias/issue-83/README.md) e o
[ADR 0006](adr/0006-consumo-etl-reverso.md) fundamentam a escolha.

### Gold sem ENEM

Se o fato de desempenho ou a entrada ENEM não existir, a publicação mantém apenas
`pct_escolas_por_situacao_do_item`; as funções dependentes do ENEM deixam de ser
publicadas e a API informa indisponibilidade, em vez de simular dados ausentes.
O perfil de infraestrutura usa o fechamento do ano (ou o instante atual, se anterior),
a mesma referência temporal anual da Gold de infraestrutura. Ao reconstruir com ENEM,
a republicação volta a expor as cinco métricas. Métricas desativadas/renomeadas têm
as funções da publicação anterior removidas na mesma transação.

### Validação do contrato no CI

O job `Validar contrato semântico e papéis` usa PostgreSQL descartável e a fixture
sintética, separadamente da carga nacional. Executa testes de semântica, publicação,
CLI, catálogo e orquestração; o job falha se houver teste ignorado. O teste conjunto
usa a migração do #110 em commit fixado, que precisa ser atualizado e revalidado
quando o contrato de acesso mudar. Veja a [bancada](evidencias/issue-83/README.md).

## Consumo duplo: painel e consulta do analista

Dois consumidores leem a mesma métrica por caminhos independentes, e um teste compara
os dois.

| Consumidor | De onde vem o número |
| --- | --- |
| Painel (`src/eduinfra/consumo/painel.py`) | tabelas prontas da Gold, em `transformacao/models/marts/gestao` |
| Consulta do analista (`metricas/consumidores/consumidor_analista.sql`) | funções publicadas em `metricas`, sem ler as views-base nem repetir fórmula |

O rodapé do painel (`id="versoes-metricas"`) lista a versão de cada métrica ativa do
catálogo. `tests/consumo/test_consumo_duplo.py` compara, no mesmo banco:

- **média, desvio e escolas com nota** (`media_enem_escolas`): BR, DF, SP e AC (as que existirem no painel)
  × todas as redes e as quatro redes × `media_geral` e `media_mt`, até 40 recortes;
- **diferença com e sem item** (`diferenca_media_com_sem_item`): BR, DF e SP × os três primeiros itens do
  catálogo do painel (hoje `internet`, `almoxarifado` e `banheiro_pne`) × `media_geral` e `media_mt` × todas
  as redes e as quatro redes, 90 comparações, com a diferença ajustada, a margem, a parte comparável e o
  destaque (`diferenca_clara`), além das contagens e das médias sem ajuste;
- **perfil alto x baixo** (`perfil_alto_baixo_desempenho`): a linha `todas` e as quatro redes × `media_geral`
  e `media_mt`, 10 recortes. As características que cada lado mostra têm de ser as mesmas, com todos os
  campos da métrica iguais (contagens, percentuais, ajuste, margem, escolas comparáveis e ordem); pelo menos 5 recortes precisam ter característica;
- **cobertura** (`cobertura_enem_censo`): a linha inteira;
- **versões** do rodapé com `metricas.definicoes`;
- **consumidor SQL**: as cinco chamadas do arquivo (ano 2024, DF e item `biblioteca`; no perfil, rede estadual) com o resultado
  da interface Python. Cada chamada tem de devolver linhas: vazio dos dois lados não conta. O teste
  falha se `ANO_ENEM` não for o ano escrito no arquivo.

A amostra está nas constantes `UFS_DA_MEDIA`, `UFS_DA_DIFERENCA` e `ITENS_DA_DIFERENCA` do teste. Uma divergência
fora dela passa no CI: das 27 UFs, 24 ficam de fora da comparação de médias (a amostra tem DF, SP e AC; o BR é o agregado nacional, não uma UF) e 25 da comparação de diferenças (DF e SP); também ficam de fora os outros 14 itens, as áreas de ciências da natureza, ciências humanas,
linguagens e redação, e os filtros de município e localização não são comparados. A métrica
`pct_escolas_por_situacao_do_item` também não é comparada com o painel (a tabela `infra_por_uf`) e só é
exercitada pelo consumidor SQL.

A Gold guarda médias com uma casa decimal e a camada semântica não arredonda, então
a média, a diferença ajustada, a margem e a parte comparável têm tolerância de 0,0501 (0,1002 na
diferença sem ajuste, que sai de duas médias já arredondadas).
Contagens e supressão têm de coincidir exatamente: um lado mostrar a média e o outro
suprimir é divergência. Quando os dois lados suprimem o mesmo recorte, o teste não compara as contagens
internas (nenhum dos dois as mostra); esses recortes entram no total comparado, mas não no mínimo de
comparações com dado que o teste exige (15 nas médias e 6 diferenças ajustadas), então um banco sem números
reprova em vez de passar vazio. Os testes sem banco provam que o mínimo ou a fórmula alterados
em um só lado são detectados.

O rodapé do painel lê as versões do catálogo em `metricas/definicoes`, não do banco; por isso o teste de
versões exige `publicar-metricas` antes (o CI faz nessa ordem). Se o catálogo mudar e a publicação não rodar, o
teste aponta a diferença.

```bash
docker compose run --rm carga publicar-metricas
docker compose run --rm --no-deps -v "${PWD}/metricas:/app/metricas:ro" \
  -e CONSUMO_DUPLO_DSN="postgresql://eduinfra_painel:senha_local_painel@banco:5432/eduinfra" \
  --entrypoint uv carga run --locked --group dev pytest tests/consumo/test_consumo_duplo.py -q -rs
```

Para ver o teste falhar, mude `supressao.minimo` de `media_enem_escolas` para 12,
rode `publicar-metricas` e repita o comando: a camada semântica passa a suprimir
grupos com 10 e 11 escolas que a Gold ainda publica. Desfaça a mudança depois.

Limites desta etapa. Os números do painel continuam vindo das tabelas da Gold: o teste
garante que coincidem com a camada semântica na amostra acima, mas o painel ainda não os lê
dela (#94). O ETL reverso (#85) não existe, então não entra na comparação.
`prioridade_vistoria` segue em rascunho e fora do consumo.
