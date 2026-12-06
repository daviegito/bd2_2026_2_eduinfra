create temp table inse (co_entidade int, tp_rede int, tp_localizacao int, qtd_alunos int, media_inse numeric, nivel text);
\copy inse from '/tmp/inse_2023.csv' csv
create temp table base as
select b.co_entidade, b.rede, b.uf, b.localizacao, b.itens_enem, (b.notas->>'media_geral')::numeric as nota, i.nivel, i.media_inse
from metricas.base_analise b left join inse i using (co_entidade)
where b.ano = 2024 and b.notas->>'media_geral' is not null;
\echo cobertura por rede
select rede, count(*) as escolas_enem, count(nivel) as com_inse, round(100.0*count(nivel)/count(*),1) as pct from base group by rede order by rede;
select 'total', count(*), count(nivel), round(100.0*count(nivel)/count(*),1) from base;
\echo correlacao nota x inse (publicas com inse)
select round(corr(nota, media_inse)::numeric,3) as corr, count(*) from base where nivel is not null;
\echo ajuste por estrato, publicas com inse: sem inse no estrato vs com nivel do inse
with itens(item) as (values ('biblioteca'),('internet'),('lab_ciencias'),('lab_informatica'),('quadra_esportes'),('parque_infantil'),('cozinha'),('esgoto_rede_publica')),
esc as (
  select q.item, b.rede, b.uf, b.localizacao, b.nivel, b.itens_enem->>q.item as situacao, b.nota
  from base b cross join itens q
  where b.nivel is not null and b.itens_enem->>q.item in ('existente','inexistente')
),
lados as (
  select item, 'sem_inse' as estrato, rede, uf, localizacao, null::text as nivel,
    count(*) filter (where situacao='existente') n_com, count(*) filter (where situacao='inexistente') n_sem,
    avg(nota) filter (where situacao='existente') - avg(nota) filter (where situacao='inexistente') as dif,
    var_samp(nota) filter (where situacao='existente') v_com, var_samp(nota) filter (where situacao='inexistente') v_sem
  from esc group by item, rede, uf, localizacao
  union all
  select item, 'com_inse', rede, uf, localizacao, nivel,
    count(*) filter (where situacao='existente'), count(*) filter (where situacao='inexistente'),
    avg(nota) filter (where situacao='existente') - avg(nota) filter (where situacao='inexistente'),
    var_samp(nota) filter (where situacao='existente'), var_samp(nota) filter (where situacao='inexistente')
  from esc group by item, rede, uf, localizacao, nivel
),
pesos as (
  select *, case when uf is not null and least(n_com,n_sem) >= 10 then n_com::numeric*n_sem/(n_com+n_sem) end as peso from lados
)
select item, estrato,
  round(sum(peso*dif)/sum(peso),1) as dif_ajustada,
  round(1.96*sqrt(sum(peso*peso*(v_com/n_com + v_sem/n_sem)))/sum(peso),1) as margem,
  round(100.0*coalesce(sum(n_com+n_sem) filter (where peso is not null),0)/sum(n_com+n_sem),1) as pct_comparavel,
  count(*) filter (where peso is not null) as estratos_usados
from pesos group by item, estrato order by item, estrato desc;
