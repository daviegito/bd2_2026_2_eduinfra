"""Modelo dimensional da camada Gold (E3): dimensões, SCD tipo 2 e fatos de duas granularidades.

Os eventos vêm de uma fonte só, a tabela Delta warehouse/eventos_vistoria (ADR 0008).
No início da construção, uma versão dela é copiada para fonte.eventos_vistoria e
conferida com a origem. `stg_mudanca_item` (de onde sai a dimensão de variação
lenta), o fato fino e os anos do fato largo leem só essa cópia. As dimensões de
atributo (item, município, escola) são cadastro, não evento, e continuam lendo o OLTP.

Tudo roda numa única transação em REPEATABLE READ e com o fuso da sessão fixado em
UTC: todas as tabelas veem o mesmo retrato, mesmo que uma vistoria entre no meio da
construção, e o resultado não depende da configuração do servidor. O SQL fica em
constantes de propósito, para poder ser movido sem mudanças para dbt ou SQLMesh
quando o ADR 0005 escolher a ferramenta.
"""

import logging
import re
import statistics
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import duckdb
import psycopg

from eduinfra.cdc import eventos
from eduinfra.nucleo.configuracao import Configuracao

log = logging.getLogger(__name__)

PADRAO_DE_CODIGO_DE_ITEM = re.compile(r"^[a-z_]+$")

# Itens que aparecem como coluna booleana na tabela larga. Todos os itens do catálogo
# viram coluna; a lista é lida do banco para não divergir da migração 0002.
# A Gold é reconstruída a cada execução. O dono do esquema (papel do dbt) não pode
# recriar o esquema (exigiria CREATE no banco), então apagamos os objetos e mantemos
# o esquema criado pela migração 0010.
LIMPAR_GOLD = """
do $$
declare r record;
begin
    for r in
        select c.relname, c.relkind
        from pg_class c
        join pg_namespace n on n.oid = c.relnamespace
        where n.nspname = 'gold' and c.relkind in ('r', 'p', 'v', 'm')
    loop
        if r.relkind in ('r', 'p') then
            execute format('drop table if exists gold.%I cascade', r.relname);
        elsif r.relkind = 'v' then
            execute format('drop view if exists gold.%I cascade', r.relname);
        elsif r.relkind = 'm' then
            execute format('drop materialized view if exists gold.%I cascade', r.relname);
        end if;
    end loop;
end
$$
"""

CONSULTAS_DA_DIMENSAO = [
    # --- dimensões de atributo estável (tipo 1) ---
    """
    create table gold.dim_item as
    select codigo as item_codigo, descricao, categoria
    from public.item_infraestrutura
    """,
    "alter table gold.dim_item add primary key (item_codigo)",
    """
    create table gold.dim_municipio as
    select co_municipio, no_municipio, sg_uf, co_uf
    from public.municipio
    """,
    "alter table gold.dim_municipio add primary key (co_municipio)",
    # Atributos vêm de um único ano do Censo; enquanto só um ano for ingerido não há
    # histórico a preservar, e a variação lenta mora no perfil de infraestrutura.
    """
    create table gold.dim_escola as
    select
        e.co_entidade,
        e.no_entidade,
        e.co_municipio,
        e.tp_dependencia,
        case e.tp_dependencia
            when 1 then 'federal' when 2 then 'estadual'
            when 3 then 'municipal' else 'privada'
        end as rede,
        case e.tp_localizacao when 1 then 'urbana' else 'rural' end as localizacao,
        e.ano_censo_referencia
    from public.escola e
    """,
    "alter table gold.dim_escola add primary key (co_entidade)",
    "create index dim_escola_por_municipio on gold.dim_escola (co_municipio)",
]

# A fonte de eventos da transformação: uma versão da tabela Delta, com a mesma chave dela.
# A chave primária é a garantia, conferida pelo banco, de que cada evento aparece uma vez.
# UNLOGGED porque é recriada a cada construção: sem isso, a cópia de 3 milhões de linhas
# levava a construção de cerca de 1 GB para 1,3 GB de WAL, que o slot do CDC precisa reter
# (limite de 1 GB, issue #60). Uma queda do servidor a esvazia; a próxima construção a refaz.
TABELA_DA_FONTE = "fonte.eventos_vistoria"

CONSULTAS_DA_FONTE = [
    f"drop table if exists {TABELA_DA_FONTE}",
    f"""
    create unlogged table {TABELA_DA_FONTE} (
        vistoria_id bigint not null,
        item_codigo text not null,
        co_entidade integer not null,
        sg_uf text not null,
        origem text not null,
        ocorrido_em timestamptz not null,
        registrado_em timestamptz not null,
        situacao text not null,
        quantidade integer,
        mes_ocorrencia text not null,
        lsn_origem bigint
    )
    """,
]

INDICES_DA_FONTE = [
    f"alter table {TABELA_DA_FONTE} add primary key (vistoria_id, item_codigo)",
    f"analyze {TABELA_DA_FONTE}",
]

# Eventos da origem que faltam na fonte (o CDC ainda não entregou, ou estão na fila de
# erros) e eventos da fonte que a origem não tem, que não deveriam existir.
CONFERENCIA_DA_FONTE = f"""
    select (select count(*) from {TABELA_DA_FONTE}),
           (select count(*) from public.vistoria_item),
           (select count(*) from public.vistoria_item i
             where not exists (select 1 from {TABELA_DA_FONTE} e
                               where e.vistoria_id = i.vistoria_id and e.item_codigo = i.item_codigo)),
           (select count(*) from {TABELA_DA_FONTE} e
             where not exists (select 1 from public.vistoria_item i
                               where i.vistoria_id = e.vistoria_id and i.item_codigo = e.item_codigo))
"""

# Staging: a única leitura de eventos. Cada linha é uma MUDANÇA no estado de um item de
# uma escola, com o intervalo [desde, ate) em que aquele estado valeu. 'nao_informado'
# não é estado: não cria versão nem apaga o que se sabia (mesma regra de escola_estado_atual).
CONSULTAS_DE_STAGING = [
    """
    create temp table stg_mudanca_item on commit drop as
    with eventos as (
        select co_entidade, item_codigo, situacao, quantidade, ocorrido_em as desde, vistoria_id
        from fonte.eventos_vistoria
        where situacao <> 'nao_informado'
    ),
    com_inicio_de_trecho as (
        select *,
               case when situacao is distinct from lag(situacao) over janela then 1 else 0 end as inicia_trecho
        from eventos
        window janela as (partition by co_entidade, item_codigo order by desde, vistoria_id)
    ),
    com_trecho as (
        select *,
               sum(inicia_trecho) over (
                   partition by co_entidade, item_codigo order by desde, vistoria_id
               ) as trecho
        from com_inicio_de_trecho
    ),
    -- Quantidade vigente: dentro de um trecho de mesma situação, uma revisita que não informa
    -- a quantidade não apaga a última conhecida (mesma ideia do nao_informado). count() só
    -- avança nas linhas com quantidade, então cada grupo tem exatamente uma linha informada.
    com_grupo_de_quantidade as (
        select *,
               count(quantidade) over (
                   partition by co_entidade, item_codigo, trecho order by desde, vistoria_id
               ) as grupo_quantidade
        from com_trecho
    ),
    com_quantidade_vigente as (
        select *,
               max(quantidade) over (
                   partition by co_entidade, item_codigo, trecho, grupo_quantidade
               ) as quantidade_vigente
        from com_grupo_de_quantidade
    ),
    comparados as (
        select *,
               lag(situacao) over janela as situacao_anterior,
               lag(quantidade_vigente) over janela as quantidade_anterior,
               row_number() over janela as ordem
        from com_quantidade_vigente
        window janela as (partition by co_entidade, item_codigo order by desde, vistoria_id)
    ),
    mudancas as (
        select co_entidade, item_codigo, situacao, quantidade_vigente as quantidade, desde, vistoria_id
        from comparados
        where ordem = 1
           or situacao is distinct from situacao_anterior
           or quantidade_vigente is distinct from quantidade_anterior
    )
    select *,
           coalesce(
               lead(desde) over (partition by co_entidade, item_codigo order by desde, vistoria_id),
               'infinity'::timestamptz
           ) as ate
    from mudancas
    """,
    "create index on stg_mudanca_item (co_entidade, desde)",
    "analyze stg_mudanca_item",
]

# SCD tipo 2: uma versão do perfil de infraestrutura da escola a cada instante em que ALGUM
# item mudou. A chave substituta é função de (escola, início em UTC): enquanto o início de uma
# versão não muda, a chave não muda. Um evento atrasado que ANTECIPA o início de uma versão
# (mesmo estado, data anterior) funde as duas: a chave antiga deixa de existir, e nenhuma
# chave passa a apontar para outra versão.
CONSULTAS_DA_SCD = [
    """
    create table gold.dim_escola_infraestrutura as
    with inicios as (
        select co_entidade, desde as valid_from, max(vistoria_id) as vistoria_origem_id
        from stg_mudanca_item
        group by co_entidade, desde
    ),
    perfis as (
        select i.co_entidade, i.valid_from, i.vistoria_origem_id,
               count(*) as n_itens_conhecidos,
               count(*) filter (where m.situacao = 'existente') as n_existentes,
               count(*) filter (where m.situacao = 'inexistente') as n_inexistentes,
               count(*) filter (where m.situacao = 'em_obra') as n_em_obra,
               count(*) filter (where m.situacao = 'inutilizavel') as n_inutilizaveis,
               jsonb_object_agg(m.item_codigo, m.situacao) as itens,
               coalesce(jsonb_object_agg(m.item_codigo, m.quantidade)
                        filter (where m.quantidade is not null), '{}'::jsonb) as quantidades
        from inicios i
        join stg_mudanca_item m
          on m.co_entidade = i.co_entidade
         and m.desde <= i.valid_from
         and i.valid_from < m.ate
        group by i.co_entidade, i.valid_from, i.vistoria_origem_id
    )
    select
        hashtextextended(
            co_entidade::text || '|' || to_char(valid_from at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS.US'), 0
        ) as escola_infra_sk,
        co_entidade,
        valid_from,
        coalesce(lead(valid_from) over proxima, 'infinity'::timestamptz) as valid_to,
        lead(valid_from) over proxima is null as is_current,
        vistoria_origem_id,
        n_itens_conhecidos, n_existentes, n_inexistentes, n_em_obra, n_inutilizaveis,
        itens, quantidades
    from perfis
    window proxima as (partition by co_entidade order by valid_from)
    """,
    "alter table gold.dim_escola_infraestrutura add primary key (escola_infra_sk)",
    "alter table gold.dim_escola_infraestrutura add constraint escola_infra_unica_por_inicio unique (co_entidade, valid_from)",
    "create index dim_escola_infra_vigencia on gold.dim_escola_infraestrutura (co_entidade, valid_from, valid_to)",
]

# Fato fino. Grão: uma linha por escola, por item de infraestrutura, por vistoria. Aponta para a
# versão do perfil vigente no instante da vistoria, já com o efeito dela (junção point-in-time).
CONSULTAS_DO_FATO_FINO = [
    """
    create table gold.fato_vistoria_item as
    select e.vistoria_id,
           e.item_codigo,
           e.co_entidade,
           e.ocorrido_em,
           (e.ocorrido_em at time zone 'UTC')::date as data_ocorrencia,
           e.origem,
           d.escola_infra_sk,
           e.situacao,
           e.quantidade
    from fonte.eventos_vistoria e
    left join gold.dim_escola_infraestrutura d
      on d.co_entidade = e.co_entidade
     and d.valid_from <= e.ocorrido_em
     and e.ocorrido_em < d.valid_to
    """,
    "alter table gold.fato_vistoria_item add primary key (vistoria_id, item_codigo)",
    "create index fato_vistoria_item_por_item on gold.fato_vistoria_item (item_codigo, situacao) include (co_entidade, data_ocorrencia, ocorrido_em)",
    "create index fato_vistoria_item_por_versao on gold.fato_vistoria_item (escola_infra_sk)",
]


def _consultas_do_fato_largo(itens: list[str]) -> list[str]:
    """Fato grosso. Grão: uma linha por escola, por ano civil em que houve evento de vistoria,
    com o perfil vigente ao fim desse ano (ou agora, no ano corrente). Um item por coluna.
    Vistoria sem item não é evento e não cria ano."""
    for codigo in itens:
        if not PADRAO_DE_CODIGO_DE_ITEM.fullmatch(codigo):
            raise ValueError(f"código de item inesperado no catálogo: {codigo!r}")

    colunas = ",\n           ".join(
        f"(d.itens ->> '{codigo}') = 'existente' as {codigo}" for codigo in itens
    )

    return [
        f"""
        create table gold.fato_infra_escola_ano as
        with anos as (
            select distinct co_entidade,
                   extract(year from ocorrido_em at time zone 'UTC')::int as ano
            from fonte.eventos_vistoria
        ),
        referencia as (
            select co_entidade, ano,
                   least(make_timestamptz(ano, 12, 31, 23, 59, 59.999, 'UTC'), now()) as em
            from anos
        )
        select r.co_entidade,
               r.ano,
               d.escola_infra_sk,
               coalesce(d.n_itens_conhecidos, 0) as n_itens_conhecidos,
               coalesce(d.n_existentes, 0) as n_existentes,
               coalesce(d.n_inexistentes, 0) as n_inexistentes,
               coalesce(d.n_em_obra, 0) as n_em_obra,
               coalesce(d.n_inutilizaveis, 0) as n_inutilizaveis,
               round(100.0 * d.n_existentes / nullif(d.n_itens_conhecidos, 0), 2) as pct_existentes,
               {colunas}
        from referencia r
        left join gold.dim_escola_infraestrutura d
          on d.co_entidade = r.co_entidade
         and d.valid_from <= r.em
         and r.em < d.valid_to
        """,
        "alter table gold.fato_infra_escola_ano add primary key (co_entidade, ano)",
        "create index fato_infra_escola_ano_por_ano on gold.fato_infra_escola_ano (ano)",
    ]


@dataclass(frozen=True)
class ConferenciaDaFonte:
    versao_delta: int
    na_fonte: int
    na_origem: int
    so_na_origem: int
    so_na_fonte: int

    @property
    def confere(self) -> bool:
        return self.so_na_origem == 0 and self.so_na_fonte == 0


@dataclass(frozen=True)
class ResumoGold:
    linhas: dict[str, int]
    segundos: float
    fonte: ConferenciaDaFonte


TABELAS_DA_GOLD = (
    "dim_item",
    "dim_municipio",
    "dim_escola",
    "dim_escola_infraestrutura",
    "fato_vistoria_item",
    "fato_infra_escola_ano",
)


def construir(configuracao: Configuracao) -> ResumoGold:
    inicio = time.perf_counter()

    with psycopg.connect(configuracao.dsn) as conexao:
        # Um retrato só da origem para todas as tabelas: em READ COMMITTED cada create table
        # enxergaria o que tivesse sido confirmado até aquele instante.
        conexao.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
        with conexao.transaction():
            conexao.execute("set local timezone to 'UTC'")
            conferencia = _carregar_fonte(conexao, configuracao)
            itens = [
                linha[0]
                for linha in conexao.execute("select codigo from public.item_infraestrutura order by codigo")
            ]
            # A fonte e a entrada são do orquestrador; só a Gold é escrita como dbt.
            conexao.execute("set local role eduinfra_dbt")
            conexao.execute(LIMPAR_GOLD)
            for etapa in _etapas(itens):
                etapa(conexao)
            _conceder_leitura_gold(conexao)
            conexao.execute("reset role")

        conexao.execute("set role eduinfra_dbt")
        linhas = {
            tabela: conexao.execute(f"select count(*) from gold.{tabela}").fetchone()[0]
            for tabela in TABELAS_DA_GOLD
        }
        conexao.execute("reset role")

    resumo = ResumoGold(linhas=linhas, segundos=time.perf_counter() - inicio, fonte=conferencia)
    log.info("gold construída em %.1f s: %s", resumo.segundos, linhas)

    return resumo


def _conceder_leitura_gold(conexao: psycopg.Connection) -> None:
    """Reaplica a leitura da Gold depois do drop/create do esquema (issue #86).

    ``construir-gold`` recria ``gold``; o dono (papel de transformação) devolve
    USAGE e SELECT à carga, ao painel e à análise para não depender de rodar a
    migração de novo. A opção nula exige a migração 0010: os papéis são criados
    por ela e o ``set local role eduinfra_dbt`` depende do seu dono em ``gold``.
    """
    for papel in ("eduinfra_carga", "eduinfra_painel", "eduinfra_analise"):
        if conexao.execute("select 1 from pg_roles where rolname = %s", (papel,)).fetchone():
            conexao.execute(f'grant usage on schema gold to "{papel}"')
            conexao.execute(f'grant select on all tables in schema gold to "{papel}"')
            # O drop/create do esquema apaga os privilégios padrão; reaplica para
            # as próximas tabelas que o dbt criar.
            conexao.execute(f'alter default privileges in schema gold grant select on tables to "{papel}"')


def _carregar_fonte(conexao: psycopg.Connection, configuracao: Configuracao) -> ConferenciaDaFonte:
    """Copia uma versão da fonte canônica para o banco e a confere com a origem, na transação da Gold."""
    inicio = time.perf_counter()
    tabela, versao = eventos.ler(configuracao)
    _rodar(conexao, CONSULTAS_DA_FONTE)

    with tempfile.TemporaryDirectory(prefix="eduinfra_fonte_") as temporaria:
        csv = Path(temporaria) / "eventos.csv"
        leitor = duckdb.connect()
        try:
            leitor.execute("set timezone = 'UTC'")
            leitor.register("eventos", tabela)
            colunas = ", ".join(eventos.ESQUEMA.names)
            leitor.execute(f"copy (select {colunas} from eventos) to '{csv.as_posix()}' (format csv, header false)")
        finally:
            leitor.close()

        destino = f"{TABELA_DA_FONTE} ({', '.join(eventos.ESQUEMA.names)})"
        with csv.open("rb") as entrada, conexao.cursor().copy(f"copy {destino} from stdin (format csv)") as copia:
            while bloco := entrada.read(1 << 20):
                copia.write(bloco)

    _rodar(conexao, INDICES_DA_FONTE)
    conexao.execute(
        f"comment on table {TABELA_DA_FONTE} is "
        f"'Versão {versao} de warehouse/eventos_vistoria, a fonte de eventos da Gold (ADR 0008).'"
    )

    conferencia = ConferenciaDaFonte(versao, *conexao.execute(CONFERENCIA_DA_FONTE).fetchone())
    if conferencia.so_na_fonte:
        raise RuntimeError(
            f"a fonte canônica tem {conferencia.so_na_fonte} eventos que a origem não tem: "
            "ela foi escrita a partir de outro banco? A Gold não foi alterada."
        )
    if conferencia.na_origem and not conferencia.na_fonte:
        raise RuntimeError("a fonte canônica está vazia: rode publicar-analitico antes. A Gold não foi alterada.")
    if conferencia.so_na_origem:
        log.warning(
            "fonte de eventos (versão %d) sem %d evento(s) da origem: ainda não entregues pelo CDC ou na fila de "
            "erros; ficam pendentes no frescor até a próxima construção",
            versao, conferencia.so_na_origem,
        )
    log.info(
        "fonte de eventos: versão %d, %d eventos, origem com %d; carregada e conferida em %.1f s",
        versao, conferencia.na_fonte, conferencia.na_origem, time.perf_counter() - inicio,
    )

    return conferencia


def _etapas(itens: list[str]) -> list[Callable[[psycopg.Connection], None]]:
    return [
        lambda c: _rodar(c, CONSULTAS_DA_DIMENSAO),
        lambda c: _rodar(c, CONSULTAS_DE_STAGING),
        lambda c: _rodar(c, CONSULTAS_DA_SCD),
        lambda c: _rodar(c, CONSULTAS_DO_FATO_FINO),
        lambda c: _rodar(c, _consultas_do_fato_largo(itens)),
        lambda c: _rodar(c, [f"analyze gold.{tabela}" for tabela in TABELAS_DA_GOLD]),
    ]


def _rodar(conexao: psycopg.Connection, comandos: list[str]) -> None:
    for comando in comandos:
        conexao.execute(comando)


# --- Medição das duas granularidades (insumo do ADR 0005) -------------------------------

# A mesma pergunta em cada grão: % de escolas com laboratório de ciências por UF e rede,
# no ano de maior cobertura. O grão fino precisa escolher a última vistoria de cada escola (mesmo
# desempate da dimensão: instante e depois id); o largo já guarda o perfil do ano.
CONSULTA_NO_GRAO_FINO = """
    with ultima as (
        select distinct on (f.co_entidade) f.co_entidade, f.situacao
        from gold.fato_vistoria_item f
        where f.item_codigo = 'lab_ciencias'
          and f.situacao <> 'nao_informado'
          and extract(year from f.data_ocorrencia) = %(ano)s
        order by f.co_entidade, f.ocorrido_em desc, f.vistoria_id desc
    )
    select m.sg_uf, e.rede,
           count(*) as escolas,
           round(100.0 * count(*) filter (where u.situacao = 'existente') / count(*), 1) as pct_com_lab
    from ultima u
    join gold.dim_escola e using (co_entidade)
    join gold.dim_municipio m using (co_municipio)
    group by m.sg_uf, e.rede
    order by m.sg_uf, e.rede
"""

CONSULTA_NO_GRAO_LARGO = """
    select m.sg_uf, e.rede,
           count(*) as escolas,
           round(100.0 * count(*) filter (where f.lab_ciencias) / count(*), 1) as pct_com_lab
    from gold.fato_infra_escola_ano f
    join gold.dim_escola e using (co_entidade)
    join gold.dim_municipio m using (co_municipio)
    where f.ano = %(ano)s and f.lab_ciencias is not null
    group by m.sg_uf, e.rede
    order by m.sg_uf, e.rede
"""


@dataclass(frozen=True)
class MedidaDeGranularidade:
    nome: str
    grao: str
    linhas: int
    tamanho_bytes: int
    mediana_ms: float
    minimo_ms: float
    maximo_ms: float


@dataclass(frozen=True)
class ComparacaoDeGranularidades:
    ano: int
    escolas: int
    fino: MedidaDeGranularidade
    largo: MedidaDeGranularidade
    mesmo_resultado: bool


def comparar(dsn: str, repeticoes: int = 5) -> ComparacaoDeGranularidades:
    with psycopg.connect(dsn, autocommit=True) as conexao:
        # O ano de maior cobertura: num ano com poucas revisitas o grão fino não tem o estado
        # herdado de anos anteriores e a comparação deixaria de ser entre respostas equivalentes.
        linha = conexao.execute(
            "select ano from gold.fato_infra_escola_ano group by ano order by count(*) desc, ano desc limit 1"
        ).fetchone()
        if linha is None:
            raise RuntimeError("a Gold está vazia: rode construir-gold com a origem carregada antes de comparar")
        ano = linha[0]
        escolas = conexao.execute("select count(*) from gold.dim_escola").fetchone()[0]
        parametros = {"ano": ano}

        resultado_fino, tempos_fino = _medir(conexao, CONSULTA_NO_GRAO_FINO, parametros, repeticoes)
        resultado_largo, tempos_largo = _medir(conexao, CONSULTA_NO_GRAO_LARGO, parametros, repeticoes)

        fino = _medida(
            conexao, "Fino", "uma linha por escola, por item, por vistoria",
            "fato_vistoria_item", tempos_fino,
        )
        largo = _medida(
            conexao, "Largo", "uma linha por escola por ano, um item por coluna",
            "fato_infra_escola_ano", tempos_largo,
        )

    return ComparacaoDeGranularidades(
        ano=ano, escolas=escolas, fino=fino, largo=largo, mesmo_resultado=resultado_fino == resultado_largo
    )


def _medir(
    conexao: psycopg.Connection, consulta: str, parametros: dict, repeticoes: int
) -> tuple[list, list[float]]:
    conexao.execute(consulta, parametros).fetchall()  # aquecimento: cache e plano

    tempos = []
    resultado = []
    for _ in range(repeticoes):
        inicio = time.perf_counter()
        resultado = conexao.execute(consulta, parametros).fetchall()
        tempos.append((time.perf_counter() - inicio) * 1000)

    return resultado, tempos


def _medida(
    conexao: psycopg.Connection, nome: str, grao: str, tabela: str, tempos: list[float]
) -> MedidaDeGranularidade:
    linhas = conexao.execute(f"select count(*) from gold.{tabela}").fetchone()[0]
    tamanho = conexao.execute("select pg_total_relation_size(%s::regclass)", (f"gold.{tabela}",)).fetchone()[0]

    return MedidaDeGranularidade(
        nome=nome,
        grao=grao,
        linhas=linhas,
        tamanho_bytes=tamanho,
        mediana_ms=statistics.median(tempos),
        minimo_ms=min(tempos),
        maximo_ms=max(tempos),
    )


def formatar_markdown(comparacao: ComparacaoDeGranularidades) -> str:
    fino, largo = comparacao.fino, comparacao.largo
    razao_linhas = fino.linhas / largo.linhas if largo.linhas else float("nan")
    razao_tempo = fino.mediana_ms / largo.mediana_ms if largo.mediana_ms else float("nan")

    return "\n".join(
        [
            "### Granularidade do fato",
            "",
            f"Ano medido: {comparacao.ano}. Escolas na dimensão: {_milhar(comparacao.escolas)}.",
            "",
            "| Fato | Grão | Linhas | Tamanho com índices | Mediana | Mínimo | Máximo |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
            _linha(fino),
            _linha(largo),
            "",
            f"O grão fino tem {_decimal(razao_linhas)}x mais linhas e a consulta leva {_decimal(razao_tempo)}x o tempo do largo.",
            "As duas consultas respondem à mesma pergunta (% de escolas com laboratório de ciências, por UF e rede).",
            "Os resultados são idênticos."
            if comparacao.mesmo_resultado
            else "ATENÇÃO: os resultados diferem. O grão fino não herda o estado de anos anteriores, "
            "mas a diferença pode ter outra causa: investigue antes de concluir.",
        ]
    )


def _milhar(valor: int) -> str:
    return f"{valor:,}".replace(",", ".")


def _decimal(valor: float) -> str:
    return f"{valor:.1f}".replace(".", ",")


def _linha(medida: MedidaDeGranularidade) -> str:
    return (
        f"| {medida.nome} | {medida.grao} | {_milhar(medida.linhas)} | {_decimal(medida.tamanho_bytes / 1_048_576)} MB "
        f"| {_decimal(medida.mediana_ms)} ms | {_decimal(medida.minimo_ms)} ms | {_decimal(medida.maximo_ms)} ms |"
    )
