{{ config(enabled=var('com_enem', false)) }}

-- O valor ajustado só aparece com cobertura suficiente e só é "claro" quando passa da margem. Os estratos
-- contam as mesmas escolas do recorte, que vem de outra consulta.
with publicados as (
    select
        'comparacao' as modelo, c.ano, c.uf::text as uf, c.rede, c.item_codigo as caracteristica, c.area,
        c.diferenca_ajustada as diferenca, c.margem_ajustada as margem, c.diferenca_clara,
        c.n_escolas_comparaveis, c.n_com_item + c.n_sem_item as n_escolas,
        (select coalesce(sum(e.n_com_item + e.n_sem_item), 0) from {{ ref('int_item_por_estrato') }} e
         where e.ano = c.ano and e.item_codigo = c.item_codigo and e.area = c.area
           and (c.uf = 'BR' or e.sg_uf = c.uf) and (c.rede = 'todas' or e.rede = c.rede)) as n_escolas_dos_estratos
    from {{ ref('comparacao_com_sem_item') }} c
    union all
    select
        'perfil', ano, 'BR', rede, caracteristica, area,
        diferenca_ajustada_pp, margem_ajustada_pp, diferenca_clara,
        n_escolas_comparaveis, n_alto_conhecido + n_baixo_conhecido,
        n_alto_conhecido + n_baixo_conhecido
    from {{ ref('perfil_alto_baixo_desempenho') }}
)
select modelo, ano, uf, rede, caracteristica, area
from publicados
where n_escolas <> n_escolas_dos_estratos
   or n_escolas_comparaveis > n_escolas
   or (diferenca is not null) <> {{ ajuste_publicavel() }}
   or (diferenca is null) <> (margem is null)
   or diferenca_clara <> coalesce(abs(diferenca) > margem, false)
