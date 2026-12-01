from datetime import datetime, timezone
from types import SimpleNamespace

import psycopg
import pytest

from eduinfra.etl_reverso import comandos, fila_vistoria
from eduinfra.etl_reverso.fila_vistoria import Fila, FilaDaUf, Vistoria

AGORA = datetime(2026, 12, 1, 3, 0, tzinfo=timezone.utc)
LINHAS = ((101, "DF", "estadual", 1, 480.5, 0.0), (102, "DF", "municipal", 2, 490.0, 0.05))
DEFINICAO = {
    "nome": "prioridade_vistoria", "versao": "0.2.0", "status": "rascunho", "formula": "select 1",
    "supressao": {"minimo": 10, "regra": "x"},
}


def fila() -> Fila:
    return Fila("0.2.0", "rascunho", AGORA, 7, LINHAS, "impressao", 0.1)


def test_regra_em_rascunho_nao_e_calculada_sem_permissao(monkeypatch):
    monkeypatch.setattr(fila_vistoria, "carregar_definicao", lambda pasta: DEFINICAO)

    with pytest.raises(fila_vistoria.RegraEmRascunho, match="rascunho"):
        fila_vistoria.calcular("dsn que nem é aberta", 2024)


def test_job_com_regra_em_rascunho_nao_falha_e_nao_publica(monkeypatch, capsys):
    def rascunho(*_):
        raise fila_vistoria.RegraEmRascunho("em rascunho")

    monkeypatch.setattr(fila_vistoria, "calcular", rascunho)
    monkeypatch.setattr(fila_vistoria, "publicar", lambda *_: pytest.fail("não pode publicar"))
    opcoes = SimpleNamespace(permitir_rascunho=False)
    configuracao = SimpleNamespace(dsn="x", dsn_orquestrador=None, ano_enem=2024)

    assert comandos.publicar_fila_vistoria(opcoes, configuracao) == 0
    assert "não publicada" in capsys.readouterr().out


def test_job_que_nao_conseguiu_publicar_sai_com_erro_para_o_dagster_repetir(monkeypatch):
    def falha(*_):
        raise psycopg.OperationalError("fora do ar")

    monkeypatch.setattr(fila_vistoria, "calcular", falha)
    configuracao = SimpleNamespace(dsn="x", dsn_orquestrador=None, ano_enem=2024)

    assert comandos.publicar_fila_vistoria(SimpleNamespace(permitir_rascunho=True), configuracao) == 1


def test_impressao_muda_com_a_regra_ou_o_resultado():
    base = fila_vistoria.impressao(DEFINICAO, 2024, LINHAS)

    assert base == fila_vistoria.impressao(dict(DEFINICAO), 2024, LINHAS)
    assert base != fila_vistoria.impressao(DEFINICAO, 2024, LINHAS[:1])
    assert base != fila_vistoria.impressao(DEFINICAO, 2025, LINHAS)
    for campo, valor in (("versao", "1.0.0"), ("status", "ativa"), ("formula", "select 2"), ("supressao", {"minimo": 5})):
        assert base != fila_vistoria.impressao({**DEFINICAO, campo: valor}, 2024, LINHAS)


def test_destino_fora_do_ar_tenta_de_novo_com_espera_crescente(monkeypatch):
    tentativas, esperas = [], []

    def publicar_uma_vez(*_):
        tentativas.append(1)
        if len(tentativas) < 3:
            raise psycopg.OperationalError("connection refused")
        return 7, True

    monkeypatch.setattr(fila_vistoria, "_publicar_uma_vez", publicar_uma_vez)

    publicacao = fila_vistoria.publicar("dsn", fila(), espera_inicial_s=0.5, dormir=esperas.append)

    assert (publicacao.lote_id, publicacao.nova, publicacao.tentativas, publicacao.escolas) == (7, True, 3, 2)
    assert esperas == [0.5, 1.0]


@pytest.mark.parametrize("erro", [psycopg.errors.ForeignKeyViolation, psycopg.errors.InsufficientPrivilege])
def test_defeito_nao_e_repetido(monkeypatch, erro):
    chamadas = []

    def defeito(*_):
        chamadas.append(1)
        raise erro("defeito")

    monkeypatch.setattr(fila_vistoria, "_publicar_uma_vez", defeito)

    with pytest.raises(erro):
        fila_vistoria.publicar("dsn", fila(), dormir=lambda _: None)

    assert chamadas == [1]


def test_consumidor_avisa_quando_a_regra_esta_em_rascunho():
    texto = fila_vistoria.formatar_proximas(FilaDaUf(
        "DF", "0.2.0", "rascunho", AGORA, AGORA,
        (Vistoria(1, 101, "Escola A", "Brasília", "estadual", 480.54),), 2, 1,
    ))

    assert "ATENÇÃO" in texto
    assert "2 escolas na fila da UF, 1 já vistoriadas depois do cálculo." in texto
    assert "| 1 | 101 | Escola A | Brasília | estadual | 480.5 |" in texto
