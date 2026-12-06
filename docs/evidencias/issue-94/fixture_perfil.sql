-- Perfil alto x baixo sintético para a bancada da #83 (issue #94). Mesmas colunas do modelo dbt
-- gold.perfil_alto_baixo_desempenho, inclusive n_alto_com e n_baixo_com, que o modelo expõe mas a métrica
-- e o painel não leem; os números não saem das escolas da fixture da #83.
-- Por rede e área: biblioteca e internet comparáveis, a UF DF suprimida (8 escolas na faixa baixa).
create table gold.perfil_alto_baixo_desempenho as
with base as (
    select r.rede, a.area, c.tipo, c.caracteristica, c.descricao, c.ordem,
           c.alto_conhecido, c.alto_com, c.baixo_conhecido, c.baixo_com, c.ajuste
    from (values ('todas'), ('estadual')) r(rede)
    cross join (values ('media_geral'), ('media_mt')) a(area)
    cross join (values
        ('item', 'biblioteca', 'Biblioteca', 1, 120, 96, 110, 44, 30.0),
        ('item', 'internet', 'Internet', 2, 118, 112, 105, 90, 4.0),
        ('uf', 'DF', 'Escola em DF', 3, 40, 12, 8, 1, null)
    ) c(tipo, caracteristica, descricao, ordem, alto_conhecido, alto_com, baixo_conhecido, baixo_com, ajuste)
),
calculo as (
    select *, alto_conhecido >= 10 and baixo_conhecido >= 10 as comparavel from base
)
select 2024::smallint as ano, rede, area, tipo, caracteristica, descricao,
       (alto_conhecido + 2)::bigint as n_alto, alto_conhecido::bigint as n_alto_conhecido, alto_com::bigint as n_alto_com,
       case when comparavel then round(100.0 * alto_com / alto_conhecido, 1) end as pct_alto,
       (baixo_conhecido + 3)::bigint as n_baixo, baixo_conhecido::bigint as n_baixo_conhecido, baixo_com::bigint as n_baixo_com,
       case when comparavel then round(100.0 * baixo_com / baixo_conhecido, 1) end as pct_baixo,
       case when comparavel then round(100.0 * alto_com / alto_conhecido, 1) - round(100.0 * baixo_com / baixo_conhecido, 1) end as diferenca_pp,
       not comparavel as suprimido,
       case when comparavel then round(100.0 * alto_com / alto_conhecido - ajuste / 2, 1) end as pct_alto_ajustado,
       case when comparavel then round(100.0 * alto_com / alto_conhecido - ajuste / 2 - ajuste, 1) end as pct_baixo_ajustado,
       case when comparavel then ajuste::numeric end as diferenca_ajustada_pp,
       case when comparavel then 8.0 end as margem_ajustada_pp,
       (alto_conhecido + baixo_conhecido)::numeric as n_escolas_comparaveis,
       100.0 as pct_escolas_comparaveis,
       coalesce(comparavel and ajuste > 8.0, false) as diferenca_clara,
       ordem::bigint as ordem
from calculo;
create index on gold.perfil_alto_baixo_desempenho (ano, rede, area);
analyze gold.perfil_alto_baixo_desempenho;
