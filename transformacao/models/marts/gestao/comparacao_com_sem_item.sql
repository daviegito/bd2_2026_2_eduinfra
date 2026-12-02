{{ config(enabled=var('com_enem', false), indexes=[{'columns': ['ano', 'uf', 'rede', 'area']}]) }}

-- A pergunta de gestão em uma linha: média das escolas que têm o item contra a das que declararam não ter.
-- "diferenca" descreve o recorte e pode misturar redes, estados e localizações. "diferenca_ajustada" compara
-- só escolas do mesmo estrato, e é ela que sustenta destaque e ordenação.
-- Em obra, inutilizável e não informado ficam fora dos dois lados da comparação.
with lados as (
    select
        ano, uf, rede, item_codigo, area,
        max(media) filter (where situacao = 'existente') as media_com_item,
        coalesce(max(n_escolas_com_nota) filter (where situacao = 'existente'), 0) as n_com_item,
        max(media) filter (where situacao = 'inexistente') as media_sem_item,
        coalesce(max(n_escolas_com_nota) filter (where situacao = 'inexistente'), 0) as n_sem_item
    from {{ ref('desempenho_por_item') }}
    where situacao in ('existente', 'inexistente')
    group by ano, uf, rede, item_codigo, area
),
ajuste as (
    select
        ano,
        case when grouping(sg_uf) = 1 then 'BR' else sg_uf end as uf,
        case when grouping(rede) = 1 then 'todas' else rede end as rede,
        item_codigo, area,
        {{ media_ajustada('diferenca') }} as diferenca,
        {{ margem_ajustada('variancia_da_diferenca') }} as margem,
        {{ escolas_comparaveis('n_com_item + n_sem_item') }} as n_escolas_comparaveis,
        sum(n_com_item + n_sem_item) as n_escolas_dos_estratos
    from {{ ref('int_item_por_estrato') }}
    group by grouping sets (
        (ano, item_codigo, area, sg_uf, rede),
        (ano, item_codigo, area, sg_uf),
        (ano, item_codigo, area, rede),
        (ano, item_codigo, area)
    )
),
publicado as (
    select
        ano, uf, rede, item_codigo, area, n_escolas_comparaveis,
        round(100.0 * n_escolas_comparaveis / n_escolas_dos_estratos, 1) as pct_escolas_comparaveis,
        case when {{ ajuste_publicavel() }} then round(diferenca::numeric, 1) end as diferenca_ajustada,
        case when {{ ajuste_publicavel() }} then round(margem::numeric, 1) end as margem_ajustada
    from ajuste
)
select
    l.ano, l.uf, l.rede, l.item_codigo, i.descricao as item_descricao, l.area,
    l.media_com_item, l.n_com_item, l.media_sem_item, l.n_sem_item,
    l.media_com_item - l.media_sem_item as diferenca,
    p.diferenca_ajustada, p.margem_ajustada,
    coalesce(p.n_escolas_comparaveis, 0) as n_escolas_comparaveis,
    p.pct_escolas_comparaveis,
    coalesce(abs(p.diferenca_ajustada) > p.margem_ajustada, false) as diferenca_clara
from lados l
join {{ ref('dim_item') }} i on i.item_codigo = l.item_codigo
left join publicado p
    on p.ano = l.ano and p.uf = l.uf and p.rede = l.rede and p.item_codigo = l.item_codigo and p.area = l.area
