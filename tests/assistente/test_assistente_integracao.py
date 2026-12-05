"""O assistente entrega o mesmo valor da camada semântica, na bancada sintética da #83."""

import os
from pathlib import Path

import pytest
import yaml

from eduinfra import assistente, semantica

CONJUNTO = yaml.safe_load((Path(__file__).parent / "perguntas.yml").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def dsn():
    valor = os.environ.get("SEMANTICA_BANCADA_DSN")
    if not valor:
        pytest.skip("defina SEMANTICA_BANCADA_DSN para a bancada isolada da #83")
    semantica.publicar(valor)
    return valor


@pytest.mark.integracao
@pytest.mark.parametrize("caso", CONJUNTO["responder"], ids=lambda c: c["pergunta"])
def test_assistente_responde_com_o_valor_da_camada_semantica(dsn, caso):
    esperado = semantica.consultar(dsn, caso["metrica"], caso["filtros"])
    resposta = assistente.perguntar(caso["pergunta"], dsn)
    assert resposta.tipo == "resposta"
    assert (resposta.metrica, resposta.versao, resposta.dados) == (caso["metrica"], esperado["versao"], esperado["dados"])


@pytest.mark.integracao
def test_municipio_inexistente_na_gold_e_erro_da_camada_semantica(dsn):
    resposta = assistente.perguntar("Média do ENEM 2024 no município 9999999", dsn)
    assert resposta.tipo == "erro"
