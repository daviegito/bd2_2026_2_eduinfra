import argparse
import logging
import os

from alembic import command
from alembic.config import Config

from eduinfra.nucleo.configuracao import Configuracao
from eduinfra.origem import anonimizacao

log = logging.getLogger(__name__)


def migrar(opcoes: argparse.Namespace, configuracao: Configuracao) -> int:
    command.upgrade(_alembic(configuracao), opcoes.revisao)
    from eduinfra import semantica

    semantica.preparar_acesso(os.environ.get("DATABASE_URL_ADMIN") or configuracao.dsn)
    return 0


def reverter(opcoes: argparse.Namespace, configuracao: Configuracao) -> int:
    command.downgrade(_alembic(configuracao), opcoes.revisao)
    return 0




def gerar_amostra(opcoes: argparse.Namespace, configuracao: Configuracao) -> int:
    from eduinfra.origem.amostra import gerar_amostra as gerar

    gerar(configuracao, opcoes.escolas)
    return 0


def anonimizar_tecnico(opcoes: argparse.Namespace, configuracao: Configuracao) -> int:
    try:
        resultado = anonimizacao.anonimizar_tecnico(configuracao.dsn, opcoes.matricula)
    except ValueError as erro:
        log.error("%s", erro)
        return 2
    if resultado is None:
        log.error("nenhum técnico com essa matrícula; se já foi anonimizado, a matrícula original não existe mais")
        return 1
    print(
        f"Técnico {resultado.tecnico_id} anonimizado: nome e matrícula substituídos e cadastro desativado. "
        f"{resultado.vistorias} vistorias continuam ligadas ao mesmo id."
    )
    return 0


def _alembic(configuracao: Configuracao) -> Config:
    return Config(str(configuracao.arquivo_alembic))


COMANDOS = {
    "migrar": migrar,
    "reverter": reverter,
    "gerar_amostra": gerar_amostra,
    "anonimizar-tecnico": anonimizar_tecnico,
}
