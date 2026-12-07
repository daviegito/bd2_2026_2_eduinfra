from pathlib import Path

import pytest
import yaml

from eduinfra.assistente import regras
from eduinfra.assistente.interpretacao import Esclarecimento, NaoEntendida, Pedido, Recusa, conferir
from eduinfra.assistente import definicoes_do_assistente

CONJUNTO = yaml.safe_load((Path(__file__).parent / "perguntas.yml").read_text(encoding="utf-8"))
DEFINICOES = definicoes_do_assistente()


def interpretar_e_conferir(pergunta: str):
    resultado = regras.interpretar(pergunta)
    return conferir(resultado, DEFINICOES) if isinstance(resultado, Pedido) else resultado


def test_conjunto_tem_ao_menos_dez_perguntas_e_cobre_todas_as_metricas_ativas():
    assert len(CONJUNTO["responder"]) >= 10
    assert {caso["metrica"] for caso in CONJUNTO["responder"]} == set(DEFINICOES)


@pytest.mark.parametrize("caso", CONJUNTO["responder"], ids=lambda c: c["pergunta"])
def test_pergunta_do_conjunto_vira_a_metrica_e_os_filtros_esperados(caso):
    pedido = interpretar_e_conferir(caso["pergunta"])
    assert isinstance(pedido, Pedido)
    assert (pedido.metrica, pedido.filtros) == (caso["metrica"], caso["filtros"])
    assert pedido.situacao_destacada == caso.get("destaque")


@pytest.mark.parametrize("caso", CONJUNTO["recusar"], ids=lambda c: c["pergunta"])
def test_pergunta_fora_do_catalogo_nao_vira_consulta(caso):
    resultado = interpretar_e_conferir(caso["pergunta"])
    assert isinstance(resultado, (Recusa, NaoEntendida))


@pytest.mark.parametrize("caso", CONJUNTO["esclarecer"], ids=lambda c: c["pergunta"])
def test_pergunta_ambigua_pede_esclarecimento(caso):
    resultado = interpretar_e_conferir(caso["pergunta"])
    assert isinstance(resultado, Esclarecimento)
    assert caso["contem"].lower() in resultado.pergunta.lower()


@pytest.mark.parametrize("pergunta,sobra", [
    ("Média do ENEM em Brasília em 2024", "brasilia"),
    ("Média do ENEM das escolas do Nordeste em 2024", "nordeste"),
    ("Qual a média do ENEM das escolas com nota acima de 600 em 2024?", "acima"),
])
def test_palavra_sem_papel_conhecido_impede_resposta_de_recorte_maior(pergunta, sobra):
    resultado = regras.interpretar(pergunta)
    assert isinstance(resultado, NaoEntendida)
    assert sobra in resultado.termos


@pytest.mark.parametrize("pergunta", [
    "Perfil de desempenho por rede em 2024",
    "Perfil de desempenho por área em 2024",
    "O que diferencia escolas de alto e baixo desempenho por rede em 2024?",
])
def test_perfil_por_rede_ou_area_pede_esclarecimento_em_vez_de_responder_todas(pergunta):
    resultado = regras.interpretar(pergunta)
    assert isinstance(resultado, Esclarecimento)
    assert "uma rede e uma área por pergunta" in resultado.pergunta


@pytest.mark.parametrize("pergunta", [
    "Diferença de nota entre escolas com e sem biblioteca por rede em 2024",
    "Diferença de nota entre escolas com e sem biblioteca por área em 2024",
])
def test_diferenca_por_rede_ou_area_pede_esclarecimento_em_vez_de_responder_todas(pergunta):
    resultado = regras.interpretar(pergunta)
    assert isinstance(resultado, Esclarecimento)
    assert resultado.pergunta.startswith("A diferença responde uma rede e uma área por pergunta")


def test_alto_ou_baixo_sozinho_nao_vira_perfil():
    assert isinstance(regras.interpretar("Média do ENEM das escolas de nota alta em 2024"), NaoEntendida)


@pytest.mark.parametrize("pergunta", [
    "Perfil de infraestrutura das escolas em 2024",
    "Perfil das escolas em 2024",
    "Média do ENEM das escolas de ensino superior e de nota baixa em 2024",
])
def test_perfil_sem_desempenho_alto_e_baixo_nao_vira_a_metrica_do_perfil(pergunta):
    resultado = regras.interpretar(pergunta)
    assert not (isinstance(resultado, Pedido) and resultado.metrica == "perfil_alto_baixo_desempenho")


@pytest.mark.parametrize("pergunta", [
    "Qual a cobertura das escolas de alto e baixo desempenho em 2024?",
    "Qual a cobertura do perfil de desempenho em 2024?",
])
def test_perfil_junto_de_cobertura_nao_vira_cobertura(pergunta):
    # A cobertura ganha a escolha da métrica, mas não aceita o recorte do perfil: as palavras sobram.
    resultado = regras.interpretar(pergunta)
    assert isinstance(resultado, NaoEntendida)
    assert {"alto", "baixo"} <= set(resultado.termos) or "perfil" in resultado.termos


@pytest.mark.parametrize("pergunta", [
    "Perfil de desempenho das escolas em 2024",
    "Perfil do rendimento das escolas estaduais em 2024",
    "O que diferencia o quinto superior do quinto inferior no ENEM 2024?",
    "O que diferencia o quintil superior do quintil inferior no ENEM 2024?",
])
def test_perfil_do_desempenho_vira_a_metrica_do_perfil(pergunta):
    resultado = regras.interpretar(pergunta)
    assert isinstance(resultado, Pedido) and resultado.metrica == "perfil_alto_baixo_desempenho"


def test_situacao_depois_do_item_vence_o_com_de_antes():
    pedido = interpretar_e_conferir("Percentual de escolas com quadra em obra no Pará em 2024")
    assert pedido.filtros == {"ano": 2024, "uf": "PA", "item": "quadra_esportes"}
    assert pedido.situacao_destacada == "em_obra"


def test_para_sem_acento_e_preposicao_e_nao_estado():
    pedido = interpretar_e_conferir("Percentual de escolas com internet para alunos em 2024")
    assert pedido.filtros == {"ano": 2024, "item": "internet_alunos"}


def test_nome_de_estado_que_tambem_e_municipio_exige_a_palavra_estado():
    assert isinstance(regras.interpretar("Média do ENEM em São Paulo em 2024"), NaoEntendida)
    pedido = interpretar_e_conferir("Média do ENEM no estado de São Paulo em 2024")
    assert pedido.filtros == {"ano": 2024, "uf": "SP"}


def test_sigla_minuscula_so_conta_depois_de_uf():
    assert interpretar_e_conferir("Média do ENEM na uf df em 2024").filtros == {"ano": 2024, "uf": "DF"}
    # "se" minúsculo é conjunção, não Sergipe.
    assert interpretar_e_conferir("Média do ENEM se em 2024").filtros == {"ano": 2024}
    assert interpretar_e_conferir("Média do ENEM em SE em 2024").filtros == {"ano": 2024, "uf": "SE"}


def test_dois_itens_pedem_esclarecimento():
    resultado = regras.interpretar("Média do ENEM 2024 das escolas com biblioteca e quadra")
    assert isinstance(resultado, Esclarecimento)


def test_codigo_de_sete_digitos_sem_a_palavra_municipio_nao_e_aceito():
    assert isinstance(regras.interpretar("Média do ENEM 5300108 em 2024"), NaoEntendida)
