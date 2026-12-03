{{ config(enabled=var('com_enem', false), indexes=[{'columns': ['ano', 'item_codigo', 'area']}]) }}

-- Escolas com e sem o item em cada estrato. Em obra, inutilizável e não informado ficam fora dos dois lados.
with notas as (
    select b.ano, b.sg_uf, b.rede, b.localizacao, b.item_codigo, b.situacao, n.area, n.nota
    from {{ ref('int_desempenho_escola_item') }} b
    cross join lateral (values
        ('media_geral', b.media_geral), ('media_cn', b.media_cn), ('media_ch', b.media_ch),
        ('media_lc', b.media_lc), ('media_mt', b.media_mt), ('media_redacao', b.media_redacao)
    ) as n(area, nota)
    where b.situacao in ('existente', 'inexistente') and n.nota is not null
),
estratos as (
    select
        ano, sg_uf, rede, localizacao, item_codigo, area,
        count(*) filter (where situacao = 'existente') as n_com_item,
        count(*) filter (where situacao = 'inexistente') as n_sem_item,
        avg(nota) filter (where situacao = 'existente') as media_com_item,
        avg(nota) filter (where situacao = 'inexistente') as media_sem_item,
        var_samp(nota) filter (where situacao = 'existente') as variancia_com_item,
        var_samp(nota) filter (where situacao = 'inexistente') as variancia_sem_item
    from notas
    group by ano, sg_uf, rede, localizacao, item_codigo, area
)
select
    *,
    media_com_item - media_sem_item as diferenca,
    variancia_com_item / nullif(n_com_item, 0) + variancia_sem_item / nullif(n_sem_item, 0) as variancia_da_diferenca,
    {{ peso_do_estrato('n_com_item', 'n_sem_item') }} as peso
from estratos
