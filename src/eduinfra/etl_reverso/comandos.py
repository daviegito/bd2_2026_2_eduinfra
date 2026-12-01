import argparse
import logging

from psycopg import Error as ErroPostgreSQL

from eduinfra.etl_reverso import fila_vistoria
from eduinfra.nucleo.configuracao import Configuracao

log = logging.getLogger(__name__)


def publicar_fila_vistoria(opcoes: argparse.Namespace, configuracao: Configuracao) -> int:
    dsn = configuracao.dsn_orquestrador or configuracao.dsn
    try:
        fila = fila_vistoria.calcular(dsn, configuracao.ano_enem, opcoes.permitir_rascunho)
        publicacao = fila_vistoria.publicar(dsn, fila)
    except fila_vistoria.RegraEmRascunho as erro:
        log.warning("%s", erro)
        print("Fila de vistorias não publicada, regra em rascunho.")
        return 0
    except (RuntimeError, ErroPostgreSQL) as erro:
        log.error("%s", erro)
        return 1

    print(
        f"{publicacao.escolas} escolas no lote {publicacao.lote_id} "
        f"({'publicado' if publicacao.nova else 'já vigente, nada gravado'}), "
        f"regra {fila_vistoria.METRICA} {fila.versao} ({fila.status}), "
        f"cálculo {fila.duracao_s:.2f} s, publicação {publicacao.duracao_s:.2f} s em {publicacao.tentativas} tentativa(s)."
    )
    return 0


def proximas_vistorias(opcoes: argparse.Namespace, configuracao: Configuracao) -> int:
    if opcoes.uf and len(opcoes.uf.strip()) != 2:
        log.error("--uf espera a sigla da UF, por exemplo --uf DF")
        return 2
    if opcoes.limite < 1:
        log.error("--limite precisa ser pelo menos 1")
        return 2
    try:
        fila = fila_vistoria.proximas_vistorias(configuracao.dsn, opcoes.uf, opcoes.limite)
    except fila_vistoria.UfNaoPermitida as erro:
        log.error("%s", erro)
        return 2
    except ErroPostgreSQL as erro:
        log.error("%s", erro)
        return 1
    print(fila_vistoria.formatar_proximas(fila))
    return 0


COMANDOS = {
    "publicar-fila-vistoria": publicar_fila_vistoria,
    "proximas-vistorias": proximas_vistorias,
}
