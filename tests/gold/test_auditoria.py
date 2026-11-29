import pytest

from eduinfra.gold import auditoria
from eduinfra.gold.auditoria import (
    COLUNAS_OBRIGATORIAS,
    PROPORCAO_MAXIMA_DE_EXISTENTES,
    PROPORCAO_MINIMA_DE_EXISTENTES,
)


def test_esquema_aprova_com_todas_as_colunas_e_aponta_as_ausentes():
    assert auditoria.verificar_esquema(set(COLUNAS_OBRIGATORIAS) | {"escola_infra_sk"}).aprovada

    resultado = auditoria.verificar_esquema({"vistoria_id", "co_entidade"})
    assert not resultado.aprovada
    assert "item_codigo, situacao" in resultado.detalhe


@pytest.mark.parametrize(
    ("verificar", "valor", "aprovada"),
    [
        (auditoria.verificar_unicidade, 0, True),
        (auditoria.verificar_unicidade, 3, False),
        (auditoria.verificar_integridade, 0, True),
        (auditoria.verificar_integridade, 1, False),
        (auditoria.verificar_dominio, 0, True),
        (auditoria.verificar_dominio, 1, False),
    ],
)
def test_contagem_de_defeitos_so_aprova_com_zero(verificar, valor, aprovada):
    assert verificar(valor).aprovada is aprovada


@pytest.mark.parametrize(("na_gold", "na_origem", "aprovada"), [(10, 10, True), (9, 10, False), (11, 10, False), (0, 0, True)])
def test_volume_exige_a_mesma_contagem_da_origem(na_gold, na_origem, aprovada):
    assert auditoria.verificar_volume(na_gold, na_origem).aprovada is aprovada


@pytest.mark.parametrize(
    ("proporcao", "aprovada"),
    [
        (0.5, True),
        (PROPORCAO_MINIMA_DE_EXISTENTES, False),
        (PROPORCAO_MAXIMA_DE_EXISTENTES, False),
        (0.0, False),
        (1.0, False),
    ],
)
def test_distribuicao_reprova_municipio_na_borda_ou_fora_da_faixa(proporcao, aprovada):
    assert auditoria.verificar_distribuicao([(5300108, 0.5), (5208707, proporcao)]).aprovada is aprovada


def test_distribuicao_lista_o_municipio_fora_da_faixa():
    resultado = auditoria.verificar_distribuicao([(5300108, 0.5), (5208707, 0.99)])

    assert "1 municípios fora da faixa" in resultado.detalhe
    assert "5208707 (99.00%)" in resultado.detalhe


class ConexaoFalsa:
    def __init__(self, colunas):
        self.colunas = colunas
        self.consultas = []

    def __enter__(self):
        return self

    def __exit__(self, *erro):
        return False

    def execute(self, sql, parametros=()):
        self.consultas.append(sql)
        return self

    def fetchall(self):
        return [(coluna,) for coluna in self.colunas]


def test_auditoria_para_no_esquema_quando_falta_coluna(monkeypatch):
    conexao = ConexaoFalsa(["vistoria_id"])
    monkeypatch.setattr(auditoria.psycopg, "connect", lambda dsn, autocommit: conexao)

    verificacoes = auditoria.auditar("postgresql://teste")

    assert [verificacao.nome for verificacao in verificacoes] == ["esquema"]
    assert len(conexao.consultas) == 1


def test_formatar_marca_cada_verificacao():
    texto = auditoria.formatar([auditoria.verificar_volume(1, 1), auditoria.verificar_unicidade(2)])

    assert texto.splitlines() == [
        "ok  volume: 1 linhas na Gold e 1 na origem",
        "FALHOU  unicidade: 2 pares de vistoria e item repetidos",
    ]
