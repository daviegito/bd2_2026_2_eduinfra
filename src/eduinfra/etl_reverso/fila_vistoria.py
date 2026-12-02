import hashlib
import json
import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import psycopg
import yaml
from psycopg import sql

from eduinfra import semantica

log = logging.getLogger(__name__)

METRICA = "prioridade_vistoria"

COLUNAS = ("co_entidade", "sg_uf", "rede", "posicao_na_uf", "media_geral", "percentil")

CHAVE_DA_TRAVA = 85_000_085

FUSO = ZoneInfo("America/Sao_Paulo")

TENTATIVAS = 5
ESPERA_INICIAL_S = 0.5
LOCK_TIMEOUT_MS = 2000


class RegraEmRascunho(RuntimeError):
    pass


class UfNaoPermitida(RuntimeError):
    pass


@dataclass(frozen=True)
class Fila:
    versao: str
    status: str
    calculado_em: datetime
    ultima_vistoria_na_gold: int
    linhas: tuple[tuple, ...]
    impressao: str
    duracao_s: float


@dataclass(frozen=True)
class Publicacao:
    lote_id: int
    nova: bool
    escolas: int
    tentativas: int
    duracao_s: float


@dataclass(frozen=True)
class Vistoria:
    posicao_na_uf: int
    co_entidade: int
    escola: str
    municipio: str
    rede: str
    media_geral: float


@dataclass(frozen=True)
class FilaDaUf:
    uf: str
    versao: str | None
    status: str | None
    calculado_em: datetime | None
    publicado_em: datetime | None
    proximas: tuple[Vistoria, ...]
    na_fila: int
    ja_vistoriadas: int


def carregar_definicao(pasta: Path = semantica.CATALOGO) -> dict:
    return yaml.safe_load((pasta / f"{METRICA}.yml").read_text(encoding="utf-8"))


def impressao(definicao: dict, ano: int, linhas: tuple[tuple, ...]) -> str:
    regra = {campo: definicao[campo] for campo in ("nome", "versao", "status", "formula", "supressao")}
    conteudo = json.dumps({"regra": regra, "ano": ano, "linhas": linhas}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(conteudo.encode("utf-8")).hexdigest()


def calcular(dsn: str, ano: int, permitir_rascunho: bool = False, pasta: Path = semantica.CATALOGO) -> Fila:
    definicao = carregar_definicao(pasta)
    # O ADR 0006 só permite publicar depois que o grupo confirmar os cortes.
    ativa = definicao["status"] == "ativa"
    if not ativa and not permitir_rascunho:
        raise RegraEmRascunho(
            f"{METRICA} {definicao['versao']} está em {definicao['status']} e só pode ser "
            "publicada depois que o grupo confirmar os cortes (ADR 0006)"
        )

    inicio = time.perf_counter()
    with psycopg.connect(dsn, connect_timeout=5) as conexao:
        calculado_em, ultima_vistoria = conexao.execute(
            "select now(), coalesce(max(vistoria_id), 0) from gold.fato_vistoria_item"
        ).fetchone()
        dados = None if ativa else _calcular_rascunho(conexao, definicao, ano)
    if ativa:
        dados = semantica.consultar(dsn, METRICA, {"ano": ano}, pasta)["dados"]

    linhas = tuple(sorted(
        (
            (d["co_entidade"], d["sg_uf"], d["rede"], d["posicao_na_uf"], round(d["media_geral"], 4), round(d["percentil"], 6))
            for d in dados
        ),
        key=lambda linha: (linha[1], linha[3]),
    ))
    return Fila(
        str(definicao["versao"]), definicao["status"], calculado_em, ultima_vistoria, linhas,
        impressao(definicao, ano, linhas), time.perf_counter() - inicio,
    )


def _calcular_rascunho(conexao: psycopg.Connection, definicao: dict, ano: int) -> list[dict]:
    conexao.execute(
        sql.SQL("create function pg_temp.prioridade_em_rascunho(p_filtros jsonb) returns jsonb language sql as {}").format(
            sql.Literal(semantica.corpo_consulta(definicao))
        )
    )
    dados = conexao.execute(
        "select pg_temp.prioridade_em_rascunho(%s::jsonb)", (json.dumps({"ano": ano}),)
    ).fetchone()[0]
    conexao.rollback()
    return dados


def publicar(
    dsn: str,
    fila: Fila,
    tentativas: int = TENTATIVAS,
    espera_inicial_s: float = ESPERA_INICIAL_S,
    lock_timeout_ms: int = LOCK_TIMEOUT_MS,
    dormir: Callable[[float], None] = time.sleep,
) -> Publicacao:
    if fila.status != "ativa":
        log.warning("regra %s %s está em %s e o lote sai marcado assim", METRICA, fila.versao, fila.status)

    inicio = time.perf_counter()
    for tentativa in range(1, tentativas + 1):
        try:
            lote_id, nova = _publicar_uma_vez(dsn, fila, lock_timeout_ms)
        except psycopg.OperationalError as erro:
            if tentativa == tentativas:
                log.error("destino continua indisponível depois de %d tentativas (%s)", tentativas, _primeira_linha(erro))
                raise
            espera = espera_inicial_s * 2 ** (tentativa - 1)
            log.warning("tentativa %d falhou (%s), nova tentativa em %.1f s", tentativa, _primeira_linha(erro), espera)
            dormir(espera)
            continue

        if nova:
            log.info("lote %d publicado com %d escolas na tentativa %d", lote_id, len(fila.linhas), tentativa)
        else:
            log.info("lote %d já é o vigente com a mesma impressão, nada gravado", lote_id)
        return Publicacao(lote_id, nova, len(fila.linhas), tentativa, time.perf_counter() - inicio)

    raise ValueError("tentativas precisa ser pelo menos 1")


def _publicar_uma_vez(dsn: str, fila: Fila, lock_timeout_ms: int) -> tuple[int, bool]:
    with psycopg.connect(dsn, connect_timeout=5) as conexao:
        with conexao.transaction():
            conexao.execute(f"set local lock_timeout = {int(lock_timeout_ms)}")
            conexao.execute("select pg_advisory_xact_lock(%s)", (CHAVE_DA_TRAVA,))

            vigente = conexao.execute(
                "select id, impressao from lote_priorizacao_vistoria order by id desc limit 1"
            ).fetchone()
            if vigente and vigente[1] == fila.impressao:
                return vigente[0], False

            lote_id = conexao.execute(
                """
                insert into lote_priorizacao_vistoria
                    (metrica, versao_metrica, status_metrica, impressao, calculado_em, ultima_vistoria_na_gold, escolas)
                values (%s, %s, %s, %s, %s, %s, %s)
                returning id
                """,
                (
                    METRICA, fila.versao, fila.status, fila.impressao, fila.calculado_em,
                    fila.ultima_vistoria_na_gold, len(fila.linhas),
                ),
            ).fetchone()[0]

            with conexao.cursor().copy(
                f"copy fila_priorizacao_vistoria (lote_id, {', '.join(COLUNAS)}) from stdin"
            ) as copia:
                for linha in fila.linhas:
                    copia.write_row((lote_id, *linha))

    return lote_id, True


def proximas_vistorias(dsn: str, uf: str | None = None, limite: int = 20) -> FilaDaUf:
    # O papel que lê todas as UFs escolhe a UF e o técnico só lê a própria.
    uf = uf.strip().upper() if uf else None
    with psycopg.connect(dsn, connect_timeout=5) as conexao:
        todas_as_ufs = conexao.execute(
            "select has_table_privilege('public.fila_priorizacao_vigente', 'select')"
        ).fetchone()[0]
        if todas_as_ufs:
            if not uf:
                raise UfNaoPermitida("informe a UF, por exemplo --uf DF")
        else:
            propria = conexao.execute("select uf_do_papel(current_user)").fetchone()[0]
            if uf and uf != propria:
                raise UfNaoPermitida(f"este papel só lê a fila de {propria}")
            uf = propria

        lote = conexao.execute(
            """
            select versao_metrica, status_metrica, calculado_em, publicado_em
            from lote_priorizacao_vistoria order by id desc limit 1
            """
        ).fetchone()
        if lote is None:
            return FilaDaUf(uf, None, None, None, None, (), 0, 0)

        visao = "fila_priorizacao_vigente" if todas_as_ufs else "fila_priorizacao_uf"
        linhas = conexao.execute(
            f"""
            select posicao_na_uf, co_entidade, no_entidade, no_municipio, rede, media_geral, vistoriada
            from {visao} where sg_uf = %s order by posicao_na_uf
            """,
            (uf,),
        ).fetchall()

    pendentes = [Vistoria(*linha[:6]) for linha in linhas if not linha[6]]
    return FilaDaUf(uf, *lote, tuple(pendentes[:limite]), len(linhas), len(linhas) - len(pendentes))


def formatar_proximas(fila: FilaDaUf) -> str:
    if fila.versao is None:
        return "Nenhuma fila publicada ainda. Rode publicar-fila-vistoria depois da Gold."

    linhas = [
        f"Próximas vistorias presenciais em {fila.uf}",
        f"Regra {METRICA} {fila.versao} ({fila.status}), calculada em {_data(fila.calculado_em)}"
        f" e publicada em {_data(fila.publicado_em)}.",
    ]
    if fila.status != "ativa":
        linhas.append("ATENÇÃO, regra em rascunho. Os cortes ainda não foram aprovados pelo grupo.")
    linhas.append(f"{fila.na_fila} escolas na fila da UF, {fila.ja_vistoriadas} já vistoriadas depois do cálculo.")
    if not fila.proximas:
        linhas.append("Nenhuma escola pendente nesta UF.")
        return "\n".join(linhas)

    linhas += ["", "| Posição | INEP | Escola | Município | Rede | Média ENEM |", "| ---: | ---: | --- | --- | --- | ---: |"]
    linhas += [
        f"| {v.posicao_na_uf} | {v.co_entidade} | {v.escola} | {v.municipio} | {v.rede} | {v.media_geral:.1f} |"
        for v in fila.proximas
    ]
    return "\n".join(linhas)


def _primeira_linha(erro: Exception) -> str:
    return str(erro).strip().splitlines()[0] if str(erro).strip() else type(erro).__name__


def _data(momento: datetime | None) -> str:
    return momento.astimezone(FUSO).strftime("%d/%m/%Y %H:%M") if momento else "-"
