-- Conferência da #100: consulta direta ao schema gold, com o valor que o painel mostra ao lado.
-- Rodar (Git Bash, na pasta do repositório, com a Gold real no banco local):
--   docker compose up -d banco
--   docker compose exec -T banco sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < consultas-conferencia.sql
-- Painel conferido: artefato site-documentacao de 30/11/2026 21:25 UTC (ano 2024, referência 2024-11-03).

-- Rodada 3: revisão do PR #119 (Pedrovargas10): (a) o universo do Censo vem de gold.dim_escola, não de escola_desempenho_infra;
-- (b) os percentuais do perfil dividem só pelas escolas com situação conhecida do item.
-- Os nomes de colunas de dim_escola e dim_escola_infraestrutura abaixo vêm das métricas e dos testes da camada semântica
-- (co_entidade, co_municipio, rede; itens jsonb). As consultas 0a e 0b mostram as colunas reais, para ajustar se algo falhar.

\echo '== 0a. Colunas de gold.dim_escola'
select column_name, data_type from information_schema.columns where table_schema = 'gold' and table_name = 'dim_escola' order by ordinal_position;
\echo '== 0b. Colunas de gold.dim_escola_infraestrutura'
select column_name, data_type from information_schema.columns where table_schema = 'gold' and table_name = 'dim_escola_infraestrutura' order by ordinal_position;
\echo '== 0c. Tabelas do schema gold'
select table_name from information_schema.tables where table_schema = 'gold' order by 1;

\echo '== 1. Cobertura (critério de aceite 2). Painel: 29400 | 25179 | 4221 | 4221 | 85.6'
select n_codigos_enem, n_identificadas_no_censo, n_sem_juncao, n_sem_juncao_poucos_participantes, pct_identificadas
from gold.cobertura_enem where ano = 2024;

\echo '== 2a. Universo do Censo (gold.dim_escola), Brasil todas as redes. Painel: Censo 181065'
select count(*) as n_censo_dim_escola from gold.dim_escola;
\echo '   Notas, média e desvio (escola_desempenho_infra e a tabela do recorte). Painel: com nota 25151 | média 528.7 | desvio 60.5'
select count(*) as n_identificadas, count(media_geral) as n_com_nota,
       round(avg(media_geral)::numeric, 1) as media, round(stddev_samp(media_geral)::numeric, 1) as desvio
from gold.escola_desempenho_infra where ano = 2024;
select n_escolas, n_escolas_com_nota, media, desvio_padrao from gold.desempenho_por_recorte
where ano = 2024 and uf = 'BR' and rede = 'todas' and area = 'media_geral';

\echo '== 2b. DF, todas as redes. Painel: Censo 1325 | com nota 241 | média 561.4 | desvio 61.3'
select count(*) as n_censo_dim_escola
from gold.dim_escola e join gold.dim_municipio m using (co_municipio) where m.sg_uf = 'DF';
select count(*) as n_identificadas, count(media_geral) as n_com_nota,
       round(avg(media_geral)::numeric, 1) as media, round(stddev_samp(media_geral)::numeric, 1) as desvio
from gold.escola_desempenho_infra where ano = 2024 and sg_uf = 'DF';
select n_escolas, n_escolas_com_nota, media, desvio_padrao from gold.desempenho_por_recorte
where ano = 2024 and uf = 'DF' and rede = 'todas' and area = 'media_geral';

\echo '== 2c. Brasil, rede estadual. Painel: Censo 29558 | com nota 17706 | média 499.1 | desvio 36.5'
select count(*) as n_censo_dim_escola from gold.dim_escola where rede = 'estadual';
select count(*) as n_identificadas, count(media_geral) as n_com_nota,
       round(avg(media_geral)::numeric, 1) as media, round(stddev_samp(media_geral)::numeric, 1) as desvio
from gold.escola_desempenho_infra where ano = 2024 and rede = 'estadual';
select n_escolas, n_escolas_com_nota, media, desvio_padrao from gold.desempenho_por_recorte
where ano = 2024 and uf = 'BR' and rede = 'estadual' and area = 'media_geral';

\echo '== 3. Perfil nacional, 3 primeiros itens. Painel: esgoto 84.7/54.6, lab_ciencias 66.2/42.6, refeitorio 68.2/46.8'
select caracteristica, n_alto, n_alto_conhecido, pct_alto, n_baixo, n_baixo_conhecido, pct_baixo, diferenca_pp
from gold.perfil_alto_baixo_desempenho
where ano = 2024 and rede = 'todas' and area = 'media_geral' and tipo = 'item' order by ordem limit 3;
-- Conta independente por escola. Denominador: só escolas com situação conhecida do item (existente ou inexistente),
-- como no painel (n_alto_conhecido / n_baixo_conhecido). nullif protege o denominador zero.
with base as (
  select e.faixa_desempenho, i.itens
  from gold.escola_desempenho_infra e
  join gold.dim_escola_infraestrutura i using (co_entidade)
  where e.ano = 2024 and e.faixa_desempenho in ('alto', 'baixo')
)
select faixa_desempenho,
       count(*) as n,
       count(*) filter (where itens->>'esgoto_rede_publica' in ('existente', 'inexistente')) as conhecido_esgoto,
       round(100.0 * count(*) filter (where itens->>'esgoto_rede_publica' = 'existente')
             / nullif(count(*) filter (where itens->>'esgoto_rede_publica' in ('existente', 'inexistente')), 0), 1) as pct_esgoto,
       round(100.0 * count(*) filter (where itens->>'lab_ciencias' = 'existente')
             / nullif(count(*) filter (where itens->>'lab_ciencias' in ('existente', 'inexistente')), 0), 1) as pct_lab_ciencias,
       round(100.0 * count(*) filter (where itens->>'refeitorio' = 'existente')
             / nullif(count(*) filter (where itens->>'refeitorio' in ('existente', 'inexistente')), 0), 1) as pct_refeitorio
from base group by 1 order by 1;

\echo '== 4a. Supressão. Painel: 756 linhas, 96 com média nula e 1 a 9 escolas, 0 sem nota nas linhas existentes'
select count(*) as linhas,
       count(*) filter (where media is null and n_escolas_com_nota between 1 and 9) as suprimidos,
       count(*) filter (where n_escolas_com_nota = 0) as sem_nota,
       count(*) filter (where media is null and n_escolas_com_nota >= 10) as erro_nula_com_10_ou_mais,
       count(*) filter (where media is not null and n_escolas_com_nota < 10) as erro_media_com_menos_de_10
from gold.desempenho_por_recorte where ano = 2024;

\echo '== 4b. Comparações. Painel: 12852 linhas, 6054 sem diferença'
select count(*) as linhas, count(*) filter (where diferenca is null) as sem_diferenca
from gold.comparacao_com_sem_item where ano = 2024 and n_com_item + n_sem_item > 0;

\echo '== 5. nao_informado. Painel: 0 escolas sem informação no perfil e nenhuma linha nao_informado em infra'
select count(*) filter (where n_alto <> n_alto_conhecido or n_baixo <> n_baixo_conhecido) as itens_com_desconhecido
from gold.perfil_alto_baixo_desempenho where ano = 2024 and tipo = 'item';
select situacao, count(*) from gold.infra_por_uf where ano = 2024 group by 1 order by 1;

\echo '== 6. Total do KPI "escolas do Censo" por item em infra_por_uf (BR/todas). Painel: 181065 nos 17 itens'
select item_codigo, sum(n_escolas) as total
from gold.infra_por_uf where ano = 2024 and uf = 'BR' and rede = 'todas' group by 1 order by 1;

\echo '== 7. Ordem do perfil (por que o esgoto saiu dos 3 primeiros?)'
select tipo, caracteristica, ordem, diferenca_pp, n_alto_conhecido, n_baixo_conhecido, pct_alto, pct_baixo
from gold.perfil_alto_baixo_desempenho
where ano = 2024 and rede = 'todas' and area = 'media_geral'
order by ordem limit 25;
