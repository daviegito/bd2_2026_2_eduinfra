import pytest

from eduinfra.gold import auditoria
from eduinfra.nucleo.configuracao import carregar_configuracao

pytestmark = pytest.mark.integracao


def test_gold_construida_passa_na_auditoria():
    verificacoes = auditoria.auditar(carregar_configuracao().dsn)

    assert auditoria.reprovadas(verificacoes) == [], auditoria.formatar(verificacoes)
