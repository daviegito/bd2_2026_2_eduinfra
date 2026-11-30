import argparse
import logging
from datetime import timedelta

from eduinfra.gold import auditoria, frescor
from eduinfra.nucleo.configuracao import Configuracao

log = logging.getLogger(__name__)


def auditar_gold(configuracao: Configuracao) -> bool:
    verificacoes = auditoria.auditar(configuracao.dsn)
    print(auditoria.formatar(verificacoes))
    if auditoria.reprovadas(verificacoes):
        log.error("a auditoria da Gold reprovou; os dados não conferem com a origem ou com o domínio")
        return False
    return True


def auditar(opcoes: argparse.Namespace, configuracao: Configuracao) -> int:
    return 0 if auditar_gold(configuracao) else 1


def medir_frescor(opcoes: argparse.Namespace, configuracao: Configuracao) -> int:
    medicao = frescor.medir(configuracao.dsn, timedelta(hours=opcoes.sla_horas))
    print(frescor.resumo(medicao))
    return 0 if medicao.dentro_do_sla else 1


COMANDOS = {"medir-frescor": medir_frescor, "auditar-gold": auditar}
