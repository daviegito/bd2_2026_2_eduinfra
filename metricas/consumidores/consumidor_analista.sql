-- Segundo consumidor da camada semântica (#84): consulta do analista às mesmas
-- métricas que o painel mostra, só pela interface publicada em `metricas`.
-- Não lê as views-base e não repete fórmula: o nome da métrica e os filtros bastam.
-- Quem lê precisa do papel de painel ou de análise e das métricas publicadas
-- (docker compose run --rm carga publicar-metricas).

select nome, versao from metricas.definicoes order by nome;

select 'media_enem_escolas' as metrica,
       metricas.media_enem_escolas('{"ano":2024,"uf":"DF","area":"media_geral"}'::jsonb) as resultado;

select 'diferenca_media_com_sem_item' as metrica,
       metricas.diferenca_media_com_sem_item('{"ano":2024,"uf":"DF","item":"biblioteca"}'::jsonb) as resultado;

select 'pct_escolas_por_situacao_do_item' as metrica,
       metricas.pct_escolas_por_situacao_do_item('{"ano":2024,"uf":"DF","item":"biblioteca"}'::jsonb) as resultado;

select 'cobertura_enem_censo' as metrica,
       metricas.cobertura_enem_censo('{"ano":2024}'::jsonb) as resultado;

select 'perfil_alto_baixo_desempenho' as metrica,
       metricas.perfil_alto_baixo_desempenho('{"ano":2024,"rede":"estadual","area":"media_geral"}'::jsonb) as resultado;
