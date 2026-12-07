"""Fluxo do assistente sem banco e sem API: a camada semântica e o cliente da Anthropic são dublês."""

import json
from pathlib import Path
from types import SimpleNamespace

import anthropic
import httpx2
import pytest
import yaml

from eduinfra import assistente, cli
from eduinfra.assistente.interpretacao import Pedido
from eduinfra.assistente.modelo import BETAS, MODELO_PADRAO, ModeloClaude
from eduinfra.assistente import definicoes_do_assistente

CONJUNTO = yaml.safe_load((Path(__file__).parent / "perguntas.yml").read_text(encoding="utf-8"))
DEFINICOES = definicoes_do_assistente()

DADOS = {
    "media_enem_escolas": [{"n_escolas": 1234, "media": 512.345, "desvio_padrao": 45.6}],
    "diferenca_media_com_sem_item": [{"n_com": 50, "n_sem": 20, "media_com": 520.0, "media_sem": 480.5,
                                      "diferenca": 39.5, "diferenca_ajustada": 11.2, "margem_ajustada": 1.4,
                                      "n_escolas_comparaveis": 60, "pct_escolas_comparaveis": 85.7,
                                      "diferenca_clara": True}],
    "pct_escolas_por_situacao_do_item": [{"situacao": "existente", "n_escolas": 700, "percentual": 70.0},
                                         {"situacao": "inexistente", "n_escolas": 300, "percentual": 30.0}],
    "cobertura_enem_censo": [{"escolas_enem": 29400, "encontradas": 25179, "nao_encontradas": 4221,
                              "mascaradas": 4221, "percentual": 85.6}],
    "perfil_alto_baixo_desempenho": [
        {"tipo": "item", "caracteristica": "biblioteca", "descricao": "Biblioteca", "pct_alto": 80.0, "pct_baixo": 40.0,
         "diferenca_ajustada_pp": 30.0, "margem_ajustada_pp": 8.0, "ordem": 1},
        {"tipo": "uf", "caracteristica": "SP", "descricao": "Escola em SP", "pct_alto": 30.5, "pct_baixo": 12.0,
         "diferenca_ajustada_pp": None, "margem_ajustada_pp": None, "ordem": 2},
    ],
}


class CamadaSemantica:
    """Registra as consultas e devolve dados fixos, no formato de semantica.consultar."""

    def __init__(self, dados=None):
        self.chamadas = []
        self.dados = dados

    def __call__(self, dsn, nome, filtros):
        self.chamadas.append((nome, filtros))
        dados = self.dados if self.dados is not None else DADOS[nome]
        return {"metrica": nome, "versao": str(DEFINICOES[nome]["versao"]), "filtros": filtros, "dados": dados}


class ModeloFixo:
    origem = "modelo de teste"

    def __init__(self, resultado):
        self.resultado = resultado
        self.perguntas = []

    def interpretar(self, pergunta):
        self.perguntas.append(pergunta)
        return self.resultado


def perguntar(pergunta, **kwargs):
    kwargs.setdefault("consultar", CamadaSemantica())
    return assistente.perguntar(pergunta, "dsn-de-teste", definicoes=DEFINICOES, **kwargs)


@pytest.mark.parametrize("caso", CONJUNTO["responder"], ids=lambda c: c["pergunta"])
def test_resposta_traz_valor_da_camada_semantica_com_definicao_e_versao(caso):
    camada = CamadaSemantica()
    resposta = perguntar(caso["pergunta"], consultar=camada)
    definicao = DEFINICOES[caso["metrica"]]
    assert resposta.tipo == "resposta"
    assert camada.chamadas == [(caso["metrica"], caso["filtros"])]
    assert resposta.dados == DADOS[caso["metrica"]]
    assert f"{caso['metrica']} v{definicao['versao']}" in resposta.texto
    assert definicao["descricao"] in resposta.texto


@pytest.mark.parametrize("caso", CONJUNTO["recusar"] + CONJUNTO["esclarecer"], ids=lambda c: c["pergunta"])
def test_recusa_e_esclarecimento_nao_consultam_a_camada_semantica(caso):
    camada = CamadaSemantica()
    resposta = perguntar(caso["pergunta"], consultar=camada)
    assert resposta.tipo in ("recusa", "esclarecimento")
    assert caso["contem"].lower() in resposta.texto.lower()
    assert camada.chamadas == []


def test_valores_saem_formatados_em_portugues():
    texto = perguntar("Qual a média geral do ENEM das escolas do DF em 2024?").texto
    assert "512,3 pontos, com 1.234 escolas, desvio padrão 45,6" in texto
    assert "não indica causa" in texto


def test_perfil_mostra_as_faixas_e_a_diferenca_ajustada():
    texto = perguntar("O que diferencia as escolas de alto e baixo desempenho no ENEM 2024?").texto
    assert "), todas as redes;" in texto
    assert "as 2 primeiras de 2 características, na ordem da diferença ajustada (as sem ajuste vêm no fim):" in texto
    assert "- Biblioteca: 80,0% na faixa alta e 40,0% na baixa; diferença ajustada de 30,0 pontos percentuais (margem 8,0)." in texto
    assert "- Escola em SP: 30,5% na faixa alta e 12,0% na baixa." in texto
    assert "não indica causa" in texto


def test_media_suprimida_e_explicada_sem_inventar_numero():
    resposta = perguntar("Qual a média geral do ENEM das escolas do DF em 2024?", consultar=CamadaSemantica(dados=[]))
    assert resposta.tipo == "resposta"
    assert "suprimida" in resposta.texto
    assert "Supressão: grupo com menos de 10 escolas com nota não mostra a média." in resposta.texto


PERGUNTA_DA_BIBLIOTECA = "Qual a diferença de nota entre escolas com e sem biblioteca em 2024?"


def diferenca_com(**campos):
    return CamadaSemantica(dados=[DADOS["diferenca_media_com_sem_item"][0] | campos])


def test_diferenca_responde_com_o_valor_ajustado_e_a_margem():
    texto = perguntar(PERGUNTA_DA_BIBLIOTECA).texto
    assert texto.startswith("Comparando escolas da mesma rede, estado e localização, as que têm biblioteca têm "
                            "média 11,2 pontos maior (média geral das cinco notas) que as que não têm, com margem "
                            "de erro de 1,4 pontos (60 escolas, 85,7% do recorte).")
    assert "Sem o ajuste, misturando redes, estados e localizações: com 520,0 (50 escolas)" in texto
    assert "cabe na margem" not in texto


def test_diferenca_dentro_da_margem_nao_e_afirmada():
    texto = perguntar(PERGUNTA_DA_BIBLIOTECA,
                      consultar=diferenca_com(diferenca_ajustada=-0.8, diferenca_clara=False)).texto
    assert "têm média 0,8 pontos menor" in texto
    assert "cabe na margem de erro" in texto


def test_diferenca_sem_escolas_parecidas_e_suprimida_sem_inventar_numero():
    texto = perguntar(PERGUNTA_DA_BIBLIOTECA, consultar=diferenca_com(
        diferenca_ajustada=None, margem_ajustada=None, media_sem=None, diferenca=None, n_sem=9,
        n_escolas_comparaveis=0, pct_escolas_comparaveis=0.0, diferenca_clara=False)).texto
    assert "Sem comparação entre escolas parecidas" in texto
    assert "a diferença é suprimida" in texto
    assert "média simples fica suprimida" in texto and "(50 com biblioteca e 9 sem)" in texto


@pytest.mark.parametrize("campos,trecho", [
    ({"n_sem": 0}, "nenhuma escola com nota deste recorte está sem biblioteca (50 têm)"),
    ({"n_com": 0}, "nenhuma escola com nota deste recorte tem biblioteca (20 não têm)"),
])
def test_diferenca_sem_escolas_de_um_lado_diz_que_nao_ha_os_dois_lados(campos, trecho):
    texto = perguntar(PERGUNTA_DA_BIBLIOTECA, consultar=diferenca_com(
        diferenca_ajustada=None, margem_ajustada=None, diferenca=None, diferenca_clara=False, **campos)).texto
    assert texto.startswith(f"Não há escolas dos dois lados para comparar: {trecho}.")
    assert "abaixo do mínimo" not in texto


def test_percentual_destaca_a_situacao_perguntada():
    texto = perguntar("Quantas escolas municipais do município 5300108 têm internet em 2024?").texto
    assert texto.startswith("70,0% das escolas (700): o item existe (acesso à internet).")


def test_erro_da_camada_semantica_vira_erro_e_nao_resposta():
    def recusar(dsn, nome, filtros):
        raise RuntimeError("Catálogo mudou: execute publicar-metricas após construir a Gold")

    resposta = perguntar("Qual a cobertura da junção ENEM e Censo em 2024?", consultar=recusar)
    assert resposta.tipo == "erro"
    assert "publicar-metricas" in resposta.texto


def test_sem_modelo_pergunta_nao_coberta_pelas_regras_e_recusada():
    resposta = perguntar("Média do ENEM em Brasília em 2024")
    assert resposta.tipo == "recusa"
    assert "brasilia" in resposta.texto
    assert "código IBGE" in resposta.texto


def test_modelo_so_e_chamado_quando_as_regras_nao_cobrem_a_pergunta():
    modelo = ModeloFixo(Pedido("media_enem_escolas", {"ano": 2024}, origem="modelo de teste"))
    perguntar("Qual a média geral do ENEM das escolas do DF em 2024?", modelo=modelo)
    assert modelo.perguntas == []
    perguntar("Qual a mediana do ENEM em 2024?", modelo=modelo)
    assert modelo.perguntas == ["Qual a mediana do ENEM em 2024?"]


def test_pedido_do_modelo_passa_pela_mesma_conferencia_do_catalogo():
    modelo = ModeloFixo(Pedido("prioridade_vistoria", {"ano": 2024}, origem="modelo de teste"))
    camada = CamadaSemantica()
    resposta = perguntar("Onde vistoriar?", modelo=modelo, consultar=camada)
    assert resposta.tipo == "recusa"
    assert camada.chamadas == []


def test_municipio_pelo_nome_vira_codigo_da_gold():
    municipios = [(5300108, "Brasília", "DF"), (3550308, "São Paulo", "SP"), (2933307, "Vitória da Conquista", "BA")]
    modelo = ModeloFixo(Pedido("media_enem_escolas", {"ano": 2024}, municipio_nome="brasilia", origem="modelo de teste"))
    camada = CamadaSemantica()
    resposta = perguntar("Média do ENEM em Brasília em 2024", modelo=modelo, consultar=camada,
                         buscar_municipios=lambda dsn: municipios)
    assert camada.chamadas == [("media_enem_escolas", {"ano": 2024, "municipio": 5300108})]
    assert "município Brasília (5300108)" in resposta.texto
    assert "Interpretado por: modelo de teste." in resposta.texto


def test_municipio_homonimo_pede_a_uf_e_inexistente_e_recusado():
    municipios = [(1, "Bom Jesus", "PI"), (2, "Bom Jesus", "RS")]
    for nome, tipo in (("Bom Jesus", "esclarecimento"), ("Atlântida", "recusa")):
        modelo = ModeloFixo(Pedido("media_enem_escolas", {"ano": 2024}, municipio_nome=nome, origem="m"))
        resposta = perguntar("pergunta com mediana", modelo=modelo, buscar_municipios=lambda dsn: municipios)
        assert resposta.tipo == tipo


def resposta_da_api(saida=None, stop_reason="end_turn"):
    texto = json.dumps(saida) if saida is not None else ""
    return SimpleNamespace(stop_reason=stop_reason, content=[SimpleNamespace(type="text", text=texto)])


class ClienteFalso:
    def __init__(self, resposta=None, erro=None):
        self.pedidos = []
        self.resposta, self.erro = resposta, erro
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))

    def create(self, **kwargs):
        self.pedidos.append(kwargs)
        if self.erro:
            raise self.erro
        return self.resposta


def saida_do_modelo(**campos):
    base = {campo: None for campo in ("metrica", "ano", "uf", "municipio_codigo", "municipio_nome", "rede",
                                       "localizacao", "area", "item", "situacao")}
    return {**base, "decisao": "responder", "mensagem": "", **campos}


def test_modelo_pede_saida_estruturada_restrita_ao_catalogo(monkeypatch):
    monkeypatch.delenv("MODELO_ASSISTENTE", raising=False)
    cliente = ClienteFalso(resposta_da_api(saida_do_modelo(metrica="media_enem_escolas", ano=2024, area="media_mt")))
    pedido = ModeloClaude(DEFINICOES, cliente=cliente).interpretar("nota de matemática em 2024, por favor")
    assert pedido == Pedido("media_enem_escolas", {"ano": 2024, "area": "media_mt"}, origem=f"modelo {MODELO_PADRAO}")

    enviado = cliente.pedidos[0]
    assert enviado["model"] == MODELO_PADRAO
    assert enviado["betas"] == BETAS and enviado["fallbacks"] == "default"
    esquema = enviado["output_config"]["format"]["schema"]
    assert esquema["additionalProperties"] is False
    metricas = esquema["properties"]["metrica"]["anyOf"][0]["enum"]
    assert set(metricas) == set(DEFINICOES) and "prioridade_vistoria" not in metricas
    assert "<pergunta>nota de matemática em 2024, por favor</pergunta>" in enviado["messages"][0]["content"]


def test_modelo_pode_recusar_e_a_recusa_por_politica_tambem_vira_recusa():
    recusa = ClienteFalso(resposta_da_api(saida_do_modelo(decisao="recusar", mensagem="Pergunta causal.")))
    resultado = perguntar("Qual a mediana do ENEM em 2024?", modelo=ModeloClaude(DEFINICOES, cliente=recusa, modelo="m"))
    assert (resultado.tipo, resultado.texto) == ("recusa", "Pergunta causal.")

    politica = ClienteFalso(resposta_da_api(stop_reason="refusal"))
    resultado = perguntar("Qual a mediana do ENEM em 2024?", modelo=ModeloClaude(DEFINICOES, cliente=politica, modelo="m"))
    assert resultado.tipo == "recusa"


def test_api_fora_do_ar_vira_erro_explicito():
    falha = anthropic.APIConnectionError(request=httpx2.Request("POST", "https://api.anthropic.com/v1/messages"))
    modelo = ModeloClaude(DEFINICOES, cliente=ClienteFalso(erro=falha), modelo="m")
    camada = CamadaSemantica()
    resposta = perguntar("Qual a mediana do ENEM em 2024?", modelo=modelo, consultar=camada)
    assert resposta.tipo == "erro"
    assert "sem conexão" in resposta.texto
    assert camada.chamadas == []


def test_erro_da_api_mostra_o_motivo_dado_pela_anthropic():
    requisicao = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    corpo = {"type": "error", "error": {"type": "invalid_request_error", "message": "Your credit balance is too low"}}
    falha = anthropic.BadRequestError("Error code: 400", response=httpx2.Response(400, request=requisicao), body=corpo)
    modelo = ModeloClaude(DEFINICOES, cliente=ClienteFalso(erro=falha), modelo="m")
    resposta = perguntar("Qual a mediana do ENEM em 2024?", modelo=modelo)
    assert resposta.tipo == "erro"
    assert "respondeu 400 (Your credit balance is too low)" in resposta.texto


def test_valor_fora_do_catalogo_vindo_do_modelo_e_recusado():
    # O esquema fecha os valores na API; a conferência local vale também sem ele.
    cliente = ClienteFalso(resposta_da_api(saida_do_modelo(metrica="media_enem_escolas", ano=2024, uf="XX")))
    camada = CamadaSemantica()
    resposta = perguntar("Qual a mediana do ENEM em 2024?", modelo=ModeloClaude(DEFINICOES, cliente=cliente, modelo="m"),
                         consultar=camada)
    assert resposta.tipo == "recusa"
    assert camada.chamadas == []


def test_perguntar_sem_pergunta_encerra_com_erro_de_uso(monkeypatch):
    monkeypatch.setattr(cli, "carregar_configuracao", lambda: None)
    with pytest.raises(SystemExit) as saida:
        cli.main(["perguntar"])
    assert saida.value.code == 2
