"""Comandos da camada semântica registrados na CLI."""

import argparse
import json
import logging
import os

from psycopg import Error as ErroPostgreSQL

from eduinfra.nucleo.configuracao import Configuracao
from eduinfra.semantica import consultar, publicar

log = logging.getLogger(__name__)


def publicar_metricas(opcoes: argparse.Namespace, configuracao: Configuracao) -> int:
    dsn_publicador = os.environ.get("DATABASE_URL_TRANSFORMACAO") or configuracao.dsn
    try:
        resultado = {"metricas": publicar(dsn_publicador)}
        print(json.dumps(resultado, ensure_ascii=False))
        return 0
    except (ValueError, RuntimeError, ErroPostgreSQL) as erro:
        _registrar_erro(erro)
        return 1


def consultar_metrica(opcoes: argparse.Namespace, configuracao: Configuracao) -> int:
    dsn = configuracao.dsn_analise or os.environ.get("DATABASE_URL_ANALISE") or configuracao.dsn
    try:
        filtros = json.loads(opcoes.filtros)
        resultado = consultar(dsn, opcoes.metrica, filtros)
        print(json.dumps(resultado, ensure_ascii=False))
        return 0
    except (ValueError, RuntimeError, ErroPostgreSQL) as erro:
        _registrar_erro(erro)
        return 1


def _registrar_erro(erro: Exception) -> None:
    mensagem = erro.diag.message_primary if isinstance(erro, ErroPostgreSQL) else str(erro)
    log.error("%s", mensagem or str(erro))


COMANDOS = {
    "publicar-metricas": publicar_metricas,
    "consultar-metrica": consultar_metrica,
}
