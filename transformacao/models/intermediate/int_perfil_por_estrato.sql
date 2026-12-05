{{ config(enabled=var('com_enem', false), indexes=[{'columns': ['ano', 'rede', 'area']}]) }}

-- Escolas das faixas alta e baixa com cada característica, em cada estrato. A UF e a localização saem do
-- estrato quando são a própria característica: dentro de um estado, todas as escolas são do mesmo estado.
-- Cada característica tem o seu denominador: nos itens, só entram as escolas com a situação informada,
-- para "não informado" não ser lido como "não possui".
with extremos as (
    select *, case faixa when 1 then 'baixo' else 'alto' end as grupo
    from {{ ref('int_faixa_por_area') }}
    where faixa in (1, {{ var('faixas_de_desempenho') }})
),
ufs as (
    select distinct sg_uf from {{ ref('int_desempenho_escola') }} where sg_uf <> 'NI'
),
caracteristicas as (
    select
        x.ano, x.rede, x.sg_uf, x.localizacao, x.area, x.grupo,
        'item' as tipo, i.item_codigo as caracteristica, i.descricao,
        coalesce(x.itens ->> i.item_codigo, 'nao_informado') <> 'nao_informado' as conhecida,
        coalesce(x.itens ->> i.item_codigo = 'existente', false) as presente
    from extremos x
    cross join {{ ref('dim_item') }} i
    union all
    select
        ano, rede, sg_uf, 'todas', area, grupo,
        'localizacao', 'urbana', 'Localização urbana', true, localizacao = 'urbana'
    from extremos
    union all
    select
        x.ano, x.rede, 'BR', x.localizacao, x.area, x.grupo,
        'uf', u.sg_uf, 'Escola em ' || u.sg_uf, x.sg_uf <> 'NI', x.sg_uf = u.sg_uf
    from extremos x
    cross join ufs u
    union all
    -- Metade dos itens com situação informada; a escola sem nenhum item informado fica fora do denominador.
    select
        ano, rede, sg_uf, localizacao, area, grupo,
        'conjunto_de_itens', 'metade_dos_itens', 'Pelo menos metade dos itens',
        n_itens_conhecidos > 0, n_itens_conhecidos > 0 and 2 * n_existentes >= n_itens_conhecidos
    from extremos
),
contagens as (
    select
        ano, rede, sg_uf, localizacao, area, tipo, caracteristica, descricao,
        count(*) filter (where grupo = 'alto') as n_alto,
        count(*) filter (where grupo = 'alto' and conhecida) as n_alto_conhecido,
        count(*) filter (where grupo = 'alto' and conhecida and presente) as n_alto_com,
        count(*) filter (where grupo = 'baixo') as n_baixo,
        count(*) filter (where grupo = 'baixo' and conhecida) as n_baixo_conhecido,
        count(*) filter (where grupo = 'baixo' and conhecida and presente) as n_baixo_com
    from caracteristicas
    group by ano, rede, sg_uf, localizacao, area, tipo, caracteristica, descricao
),
percentuais as (
    select
        *,
        100.0 * n_alto_com / nullif(n_alto_conhecido, 0) as pct_alto,
        100.0 * n_baixo_com / nullif(n_baixo_conhecido, 0) as pct_baixo
    from contagens
)
select
    *,
    pct_alto * (100 - pct_alto) / nullif(n_alto_conhecido - 1, 0)
        + pct_baixo * (100 - pct_baixo) / nullif(n_baixo_conhecido - 1, 0) as variancia_da_diferenca,
    {{ peso_do_estrato('n_alto_conhecido', 'n_baixo_conhecido') }} as peso
from percentuais
