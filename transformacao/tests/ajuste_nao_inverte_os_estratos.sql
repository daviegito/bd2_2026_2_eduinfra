{{ config(enabled=var('com_enem', false)) }}

-- Paradoxo de Simpson: a diferença ajustada fica entre a menor e a maior diferença dos estratos comparados,
-- então não pode apontar para o lado contrário de todos eles. A folga cobre o arredondamento publicado.
{%- set folga = 0.0501 %}
with comparacao as (
    select
        c.ano, c.uf::text as uf, c.rede, c.item_codigo as caracteristica, c.area, c.diferenca_ajustada as ajustada,
        min(e.diferenca) as menor, max(e.diferenca) as maior
    from {{ ref('comparacao_com_sem_item') }} c
    left join {{ ref('int_item_por_estrato') }} e
        on e.ano = c.ano and e.item_codigo = c.item_codigo and e.area = c.area and e.peso is not null
        and (c.uf = 'BR' or e.sg_uf = c.uf) and (c.rede = 'todas' or e.rede = c.rede)
    where c.diferenca_ajustada is not null
    group by c.ano, c.uf, c.rede, c.item_codigo, c.area, c.diferenca_ajustada
),
perfil as (
    select
        p.ano, 'BR' as uf, p.rede, p.caracteristica, p.area, p.diferenca_ajustada_pp as ajustada,
        min(e.pct_alto - e.pct_baixo) as menor, max(e.pct_alto - e.pct_baixo) as maior
    from {{ ref('perfil_alto_baixo_desempenho') }} p
    left join {{ ref('int_perfil_por_estrato') }} e
        on e.ano = p.ano and e.tipo = p.tipo and e.caracteristica = p.caracteristica and e.area = p.area
        and e.peso is not null and (p.rede = 'todas' or e.rede = p.rede)
    where p.diferenca_ajustada_pp is not null
    group by p.ano, p.rede, p.tipo, p.caracteristica, p.area, p.diferenca_ajustada_pp
)
select *
from (select * from comparacao union all select * from perfil) recortes
where menor is null or ajustada < menor - {{ folga }} or ajustada > maior + {{ folga }}
