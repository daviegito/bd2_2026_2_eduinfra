"""Auditoria dos dados da Gold depois da construção (#63).

Roda pelo comando auditar-gold, no asset testar_gold do orquestrador e no fim do construir-gold.
"""

from collections.abc import Callable
from dataclasses import dataclass

import psycopg

COLUNAS_OBRIGATORIAS = ("vistoria_id", "co_entidade", "item_codigo", "situacao")
SITUACOES_VALIDAS = ("existente", "inexistente", "nao_informado", "em_obra", "inutilizavel")
# Município com quase tudo existente ou quase nada indica carga truncada ou item mapeado errado.
PROPORCAO_MINIMA_DE_EXISTENTES = 0.05
PROPORCAO_MAXIMA_DE_EXISTENTES = 0.95
MUNICIPIOS_LISTADOS = 5


@dataclass(frozen=True)
class Verificacao:
    nome: str
    aprovada: bool
    detalhe: str


def verificar_esquema(colunas: set[str]) -> Verificacao:
    ausentes = sorted(set(COLUNAS_OBRIGATORIAS) - colunas)
    detalhe = f"colunas ausentes em gold.fato_vistoria_item: {', '.join(ausentes)}" if ausentes else "colunas presentes"
    return Verificacao("esquema", not ausentes, detalhe)


def verificar_volume(na_gold: int, na_origem: int) -> Verificacao:
    return Verificacao("volume", na_gold == na_origem, f"{na_gold} linhas na Gold e {na_origem} na origem")


def verificar_unicidade(duplicadas: int) -> Verificacao:
    return Verificacao("unicidade", duplicadas == 0, f"{duplicadas} pares de vistoria e item repetidos")


def verificar_integridade(escolas_sem_dimensao: int) -> Verificacao:
    return Verificacao("integridade referencial", escolas_sem_dimensao == 0, f"{escolas_sem_dimensao} escolas da fato fora da dim_escola")


def verificar_distribuicao(proporcoes: list[tuple[int, float]]) -> Verificacao:
    fora = [
        (municipio, proporcao)
        for municipio, proporcao in proporcoes
        if not PROPORCAO_MINIMA_DE_EXISTENTES < proporcao < PROPORCAO_MAXIMA_DE_EXISTENTES
    ]
    if not fora:
        return Verificacao("distribuição", True, f"{len(proporcoes)} municípios dentro da faixa")
    exemplos = ", ".join(f"{municipio} ({proporcao:.2%})" for municipio, proporcao in fora[:MUNICIPIOS_LISTADOS])
    return Verificacao("distribuição", False, f"{len(fora)} municípios fora da faixa, por exemplo {exemplos}")


def verificar_dominio(fora_do_dominio: int) -> Verificacao:
    return Verificacao("domínio da situação", fora_do_dominio == 0, f"{fora_do_dominio} linhas com situação fora do domínio")


def _contar(conexao: psycopg.Connection, sql: str, parametros: tuple = ()) -> int:
    return conexao.execute(sql, parametros).fetchone()[0]


def _esquema(conexao: psycopg.Connection) -> Verificacao:
    linhas = conexao.execute(
        "select column_name from information_schema.columns where table_schema = 'gold' and table_name = 'fato_vistoria_item'"
    ).fetchall()
    return verificar_esquema({coluna for (coluna,) in linhas})


def _volume(conexao: psycopg.Connection) -> Verificacao:
    return verificar_volume(
        _contar(conexao, "select count(*) from gold.fato_vistoria_item"),
        _contar(conexao, "select count(*) from public.vistoria_item"),
    )


def _unicidade(conexao: psycopg.Connection) -> Verificacao:
    return verificar_unicidade(_contar(conexao, """
        select count(*) from (
            select vistoria_id, item_codigo from gold.fato_vistoria_item
            group by 1, 2 having count(*) > 1
        ) repetidas
    """))


def _integridade(conexao: psycopg.Connection) -> Verificacao:
    return verificar_integridade(_contar(conexao, """
        select count(distinct f.co_entidade)
        from gold.fato_vistoria_item f
        left join gold.dim_escola e on e.co_entidade = f.co_entidade
        where e.co_entidade is null
    """))


def _distribuicao(conexao: psycopg.Connection) -> Verificacao:
    return verificar_distribuicao(conexao.execute("""
        select e.co_municipio, avg(case when f.situacao = 'existente' then 1.0 else 0.0 end)::float
        from gold.fato_vistoria_item f
        join gold.dim_escola e on e.co_entidade = f.co_entidade
        group by e.co_municipio
    """).fetchall())


def _dominio(conexao: psycopg.Connection) -> Verificacao:
    return verificar_dominio(_contar(
        conexao,
        "select count(*) from gold.fato_vistoria_item where situacao <> all(%s)",
        (list(SITUACOES_VALIDAS),),
    ))


VERIFICACOES_DE_DADOS: tuple[Callable[[psycopg.Connection], Verificacao], ...] = (
    _volume, _unicidade, _integridade, _distribuicao, _dominio,
)


def auditar(dsn: str) -> list[Verificacao]:
    with psycopg.connect(dsn, autocommit=True) as conexao:
        esquema = _esquema(conexao)
        # Sem as colunas, as consultas seguintes falhariam com erro de SQL em vez de apontar o defeito.
        if not esquema.aprovada:
            return [esquema]
        return [esquema, *(verificacao(conexao) for verificacao in VERIFICACOES_DE_DADOS)]


def reprovadas(verificacoes: list[Verificacao]) -> list[Verificacao]:
    return [verificacao for verificacao in verificacoes if not verificacao.aprovada]


def formatar(verificacoes: list[Verificacao]) -> str:
    return "\n".join(
        f"{'ok' if verificacao.aprovada else 'FALHOU'}  {verificacao.nome}: {verificacao.detalhe}"
        for verificacao in verificacoes
    )
