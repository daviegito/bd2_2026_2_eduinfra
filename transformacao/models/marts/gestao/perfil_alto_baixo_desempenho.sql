{{ config(enabled=var('com_enem', false), indexes=[{'columns': ['ano', 'rede', 'area']}]) }}

-- O que as escolas da faixa alta têm e as da baixa não (#94), em cada área da prova. A faixa é calculada
-- dentro de cada rede, inclusive na linha "todas", que junta as faixas de cada rede.
-- pct_alto e pct_baixo descrevem as faixas. Os ajustados dão às duas faixas a mesma composição de rede, UF e
-- localização, e a ordem segue a diferença ajustada.
with contagens as (
    select
        ano,
        case when grouping(rede) = 1 then 'todas' else rede end as rede,
        area, tipo, caracteristica, descricao,
        sum(n_alto)::bigint as n_alto,
        sum(n_alto_conhecido)::bigint as n_alto_conhecido,
        sum(n_alto_com)::bigint as n_alto_com,
        sum(n_baixo)::bigint as n_baixo,
        sum(n_baixo_conhecido)::bigint as n_baixo_conhecido,
        sum(n_baixo_com)::bigint as n_baixo_com,
        {{ media_ajustada('pct_alto') }} as alto_ajustado,
        {{ media_ajustada('pct_baixo') }} as baixo_ajustado,
        {{ margem_ajustada('variancia_da_diferenca') }} as margem,
        {{ escolas_comparaveis('n_alto_conhecido + n_baixo_conhecido') }} as n_escolas_comparaveis,
        sum(n_alto_conhecido + n_baixo_conhecido) as n_escolas_dos_estratos
    from {{ ref('int_perfil_por_estrato') }}
    group by grouping sets (
        (ano, area, tipo, caracteristica, descricao, rede),
        (ano, area, tipo, caracteristica, descricao)
    )
),
resultado as (
    select
        c.*,
        n_alto_conhecido >= {{ var('minimo_escolas') }} and n_baixo_conhecido >= {{ var('minimo_escolas') }} as comparavel,
        {{ ajuste_publicavel() }} as ajustavel
    from contagens c
),
percentuais as (
    select
        r.*,
        case when comparavel then round(100.0 * n_alto_com / n_alto_conhecido, 1) end as pct_alto,
        case when comparavel then round(100.0 * n_baixo_com / n_baixo_conhecido, 1) end as pct_baixo,
        case when ajustavel then round(alto_ajustado, 1) end as pct_alto_ajustado,
        case when ajustavel then round(baixo_ajustado, 1) end as pct_baixo_ajustado,
        case when ajustavel then round(alto_ajustado - baixo_ajustado, 1) end as diferenca_ajustada_pp,
        case when ajustavel then round(margem, 1) end as margem_ajustada_pp
    from resultado r
)
select
    ano, rede, area, tipo, caracteristica, descricao,
    n_alto, n_alto_conhecido, n_alto_com, pct_alto,
    n_baixo, n_baixo_conhecido, n_baixo_com, pct_baixo,
    pct_alto - pct_baixo as diferenca_pp,
    not comparavel as suprimido,
    pct_alto_ajustado, pct_baixo_ajustado, diferenca_ajustada_pp, margem_ajustada_pp,
    n_escolas_comparaveis,
    round(100.0 * n_escolas_comparaveis / nullif(n_escolas_dos_estratos, 0), 1) as pct_escolas_comparaveis,
    coalesce(abs(diferenca_ajustada_pp) > margem_ajustada_pp, false) as diferenca_clara,
    row_number() over (
        partition by ano, rede, area
        order by abs(diferenca_ajustada_pp) desc nulls last, tipo, caracteristica
    ) as ordem
from percentuais
