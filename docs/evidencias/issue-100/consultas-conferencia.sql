-- Conferência da #100: consulta direta ao schema gold, com o valor que o painel mostra ao lado.
-- Rodar contra a Gold real: o CI executa este arquivo depois de gerar o painel e guarda a saída no
-- artefato conferencia-100. Localmente, com a Gold construída no banco:
--   docker compose exec -T banco sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < docs/evidencias/issue-100/consultas-conferencia.sql
-- Painel conferido: artefato site-documentacao de 30/11/2026 21:25 UTC (ano 2024, referência 2024-11-03).

\echo '== 1. Cobertura (critério de aceite 2). Painel: 29400 | 25179 | 4221 | 4221 | 85.6'
select n_codigos_enem, n_identificadas_no_censo, n_sem_juncao, n_sem_juncao_poucos_participantes, pct_identificadas
from gold.cobertura_enem where ano = 2024;

\echo '== 2a. Recorte Brasil, todas as redes. Painel: Censo 181065 | com nota 25151 | média 528.7 | desvio 60.5'
select count(*) as n_censo, count(media_geral) as n_com_nota,
       round(avg(media_geral)::numeric, 1) as media, round(stddev_samp(media_geral)::numeric, 1) as desvio
from gold.escola_desempenho_infra where ano = 2024;
select n_escolas, n_escolas_com_nota, media, desvio_padrao from gold.desempenho_por_recorte
where ano = 2024 and uf = 'BR' and rede = 'todas' and area = 'media_geral';

\echo '== 2b. Recorte DF, todas as redes. Painel: Censo 1325 | com nota 241 | média 561.4 | desvio 61.3'
select count(*) as n_censo, count(media_geral) as n_com_nota,
       round(avg(media_geral)::numeric, 1) as media, round(stddev_samp(media_geral)::numeric, 1) as desvio
from gold.escola_desempenho_infra where ano = 2024 and sg_uf = 'DF';
select n_escolas, n_escolas_com_nota, media, desvio_padrao from gold.desempenho_por_recorte
where ano = 2024 and uf = 'DF' and rede = 'todas' and area = 'media_geral';

\echo '== 2c. Recorte Brasil, rede estadual. Painel: Censo 29558 | com nota 17706 | média 499.1 | desvio 36.5'
select count(*) as n_censo, count(media_geral) as n_com_nota,
       round(avg(media_geral)::numeric, 1) as media, round(stddev_samp(media_geral)::numeric, 1) as desvio
from gold.escola_desempenho_infra where ano = 2024 and rede = 'estadual';
select n_escolas, n_escolas_com_nota, media, desvio_padrao from gold.desempenho_por_recorte
where ano = 2024 and uf = 'BR' and rede = 'estadual' and area = 'media_geral';

\echo '== 3. Perfil nacional, 3 primeiros itens. Painel: esgoto 84.7/54.6, lab_ciencias 66.2/42.6, refeitorio 68.2/46.8'
select caracteristica, n_alto, n_alto_conhecido, pct_alto, n_baixo, n_baixo_conhecido, pct_baixo, diferenca_pp
from gold.perfil_alto_baixo_desempenho
where ano = 2024 and rede = 'todas' and area = 'media_geral' and tipo = 'item' order by ordem limit 3;
-- Conta independente, a partir de uma linha por escola (alto: 5029 escolas, baixo: 5033):
select faixa_desempenho, count(*) as n,
       round(100.0 * count(*) filter (where 'esgoto_rede_publica' = any(itens_existentes)) / count(*), 1) as pct_esgoto,
       round(100.0 * count(*) filter (where 'lab_ciencias' = any(itens_existentes)) / count(*), 1) as pct_lab_ciencias,
       round(100.0 * count(*) filter (where 'refeitorio' = any(itens_existentes)) / count(*), 1) as pct_refeitorio
from gold.escola_desempenho_infra where ano = 2024 and faixa_desempenho in ('alto', 'baixo') group by 1 order by 1;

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
