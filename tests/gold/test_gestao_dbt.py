"""Tabelas de consumo da Gold construídas pelo dbt a partir de escolas com resultado conhecido."""

import json
import re
from dataclasses import dataclass, replace
from decimal import Decimal

import psycopg
import pytest

from eduinfra.consumo import painel
from eduinfra.gold.fontes_dbt import Entradas, bloquear, preparar
from eduinfra.lake import silver_enem
from tests.experimentos.test_modelo_analitico import configuracao_de, consultar, dsn, vistoria
from tests.gold.test_fontes_dbt import gravar_consulta
from tests.lake.test_silver_enem import escrever_resultados, linha
from transformacao.scripts.executar import dbt

pytestmark = pytest.mark.integracao

PRIMEIRA = 101
# 60 escolas: cada quinto tem 12, acima do mínimo de 10 que libera a comparação.
CODIGOS = range(PRIMEIRA, PRIMEIRA + 60)
PARTICIPANTES_POR_ESCOLA = 10
BRASILIA, GOIANIA = 5300108, 5208707
ESTADUAL, PRIVADA = 2, 4
URBANA, RURAL = 1, 2


@dataclass(frozen=True)
class Grupo:
    municipio: int = BRASILIA
    dependencia: int = ESTADUAL
    localizacao: int = URBANA


GRUPO_PADRAO = Grupo()


@dataclass(frozen=True)
class EscolaDeTeste:
    codigo: int
    nota: int
    itens: dict
    grupo: Grupo = GRUPO_PADRAO
    matematica: int | None = None

    @property
    def nota_de_matematica(self) -> int:
        return self.nota if self.matematica is None else self.matematica

    @property
    def nota_de_redacao(self) -> int:
        # Compensa a Matemática: a média geral continua sendo a nota da escola.
        return 2 * self.nota - self.nota_de_matematica


def situacao(tem: bool) -> str:
    return "existente" if tem else "inexistente"


def nota_da(escola: int) -> int:
    return 400 + 5 * (escola - PRIMEIRA + 1)


def nota_invertida(escola: int) -> int:
    return nota_da(2 * PRIMEIRA + len(CODIGOS) - 1 - escola)


ESCOLAS = [
    EscolaDeTeste(codigo, nota_da(codigo), {"biblioteca": situacao(codigo >= PRIMEIRA + 30), "internet": "nao_informado"},
                  matematica=nota_invertida(codigo))
    for codigo in CODIGOS
]


def numerar(descricoes) -> list[EscolaDeTeste]:
    return [EscolaDeTeste(PRIMEIRA + indice, *descricao) for indice, descricao in enumerate(descricoes)]


def semear_escolas(dsn: str, escolas) -> None:
    with psycopg.connect(dsn, autocommit=True) as conexao:
        for escola in escolas:
            conexao.execute(
                "insert into escola (co_entidade, no_entidade, co_municipio, tp_dependencia, tp_localizacao, ano_censo_referencia) "
                "values (%s, %s, %s, %s, %s, 2024)",
                (escola.codigo, f"ESCOLA {escola.codigo}", escola.grupo.municipio, escola.grupo.dependencia, escola.grupo.localizacao))
    for escola in escolas:
        vistoria(dsn, escola.codigo, "2024-05-29", escola.itens, origem="censo_escolar")


def entradas_com_enem(dsn: str, pasta, escolas) -> Entradas:
    silver = pasta / "silver" / "ano_censo=2024"
    gravar_consulta(dsn, "select co_entidade, no_entidade, co_municipio, tp_dependencia, tp_localizacao, ano_censo_referencia from escola", silver / "escola.parquet")
    gravar_consulta(dsn, "select * from municipio", silver / "municipio.parquet")
    eventos = pasta / "eventos.parquet"
    gravar_consulta(dsn, "select v.id as vistoria_id, i.item_codigo, v.co_entidade, v.origem, v.ocorrido_em, v.registrado_em, i.situacao::text, i.quantidade from vistoria v join vistoria_item i on i.vistoria_id = v.id", eventos)
    linhas = []
    for escola in escolas:
        nota, matematica = str(escola.nota), str(escola.nota_de_matematica)
        for _ in range(PARTICIPANTES_POR_ESCOLA):
            linhas.append(linha(len(linhas) + 1, escola.codigo, ("1", "1", "1", "1"), (nota, nota, nota, matematica),
                                "1", str(escola.nota_de_redacao)))
    configuracao = replace(configuracao_de(dsn), diretorio_dados=pasta)
    _, preparo = silver_enem.montar_silver_enem(configuracao, escrever_resultados(pasta, linhas), "fixture-gestao")
    enem = silver_enem.publicar_silver_enem(configuracao, preparo) / "desempenho_escola.parquet"
    return Entradas(silver.parent, eventos, enem)


@pytest.fixture
def construir_gold(dsn, tmp_path, monkeypatch):
    monkeypatch.setenv("DBT_TARGET_PATH", str(tmp_path / "target"))
    monkeypatch.setenv("DBT_LOG_PATH", str(tmp_path / "logs"))

    def construir(escolas):
        semear_escolas(dsn, escolas)
        with bloquear(dsn) as conexao:
            preparar(conexao, entradas_com_enem(dsn, tmp_path / "dados", escolas))
            dbt("build", dsn, True, "gold")
        return dsn

    return construir


@pytest.fixture
def gold(construir_gold):
    return construir_gold(ESCOLAS)


def test_comparacao_com_e_sem_o_item_responde_a_pergunta_em_uma_linha(gold):
    assert consultar(gold, """select media_com_item, n_com_item, media_sem_item, n_sem_item, diferenca
        from gold.comparacao_com_sem_item
        where uf = 'DF' and rede = 'estadual' and item_codigo = 'biblioteca' and area = 'media_geral'""") == [
        (627.5, 30, 477.5, 30, 150.0)]


def test_grupo_unico_tem_a_mesma_diferenca_com_e_sem_ajuste(gold):
    assert consultar(gold, """select distinct diferenca, diferenca_ajustada, n_escolas_comparaveis, pct_escolas_comparaveis,
        diferenca_clara from gold.comparacao_com_sem_item
        where item_codigo = 'biblioteca' and area = 'media_geral' and n_com_item > 0""") == [(150.0, 150.0, 60, 100.0, True)]


@pytest.mark.parametrize("outro_grupo", [
    pytest.param(Grupo(dependencia=PRIVADA), id="rede"),
    pytest.param(Grupo(municipio=GOIANIA), id="estado"),
    pytest.param(Grupo(localizacao=RURAL), id="localizacao"),
])
def test_ajuste_desfaz_o_paradoxo_de_simpson_na_comparacao(construir_gold, outro_grupo):
    com, sem = {"biblioteca": "existente"}, {"biblioteca": "inexistente"}
    gold = construir_gold(numerar(
        [(510, com)] * 30 + [(500, sem)] * 10 + [(610, com, outro_grupo)] * 10 + [(600, sem, outro_grupo)] * 30))
    assert consultar(gold, """select media_com_item, media_sem_item, diferenca, diferenca_ajustada, margem_ajustada,
        n_escolas_comparaveis, pct_escolas_comparaveis, diferenca_clara from gold.comparacao_com_sem_item
        where uf = 'BR' and rede = 'todas' and item_codigo = 'biblioteca' and area = 'media_geral'""") == [
        (535.0, 575.0, -40.0, 10.0, 0.0, 80, 100.0, True)]


@pytest.mark.parametrize("outro_grupo", [
    pytest.param(Grupo(municipio=GOIANIA), id="estado"),
    pytest.param(Grupo(localizacao=RURAL), id="localizacao"),
])
def test_ajuste_desfaz_o_paradoxo_de_simpson_no_perfil(construir_gold, outro_grupo):
    def faixa(primeira_nota, *partes):
        escolas = [(situacao(posicao < com), grupo) for com, total, grupo in partes for posicao in range(total)]
        return [(primeira_nota + posicao, {"biblioteca": tem}, grupo) for posicao, (tem, grupo) in enumerate(escolas)]

    gold = construir_gold(numerar(
        faixa(300, (9, 10, GRUPO_PADRAO), (10, 40, outro_grupo))
        + faixa(400, (75, 150, GRUPO_PADRAO))
        + faixa(700, (30, 40, GRUPO_PADRAO), (1, 10, outro_grupo))))
    perfil = {caracteristica: tuple(valores) for caracteristica, *valores in consultar(gold, """select caracteristica,
        pct_alto, pct_baixo, diferenca_pp, pct_alto_ajustado, pct_baixo_ajustado, diferenca_ajustada_pp, margem_ajustada_pp,
        n_escolas_comparaveis, pct_escolas_comparaveis, diferenca_clara
        from gold.perfil_alto_baixo_desempenho where rede = 'todas' and area = 'media_geral'""")}
    assert perfil["biblioteca"] == (62.0, 38.0, 24.0, 42.5, 57.5, -15.0, Decimal("16.9"), 100, 100.0, False)
    grupo_que_confunde = "DF" if outro_grupo.municipio == GOIANIA else "urbana"
    assert perfil[grupo_que_confunde][:6] == (80.0, 20.0, 60.0, 80.0, 20.0, 60.0)


def test_ajuste_so_usa_grupo_com_dez_escolas_de_cada_lado_e_exige_metade_comparavel(construir_gold):
    goias = Grupo(municipio=GOIANIA)

    def itens_de_goias(posicao):
        return {
            "biblioteca": "existente",
            "internet": "nao_informado" if posicao == 0 else "existente",
            "cozinha": situacao(posicao >= 9),
            "refeitorio": situacao(posicao >= 10),
        }

    distrito = [(600 if posicao < 30 else 500, dict.fromkeys(itens_de_goias(0), situacao(posicao < 30))) for posicao in range(60)]
    gold = construir_gold(numerar(distrito + [(500, itens_de_goias(posicao), goias) for posicao in range(61)]))
    assert consultar(gold, """select item_codigo, n_escolas_comparaveis, pct_escolas_comparaveis,
        diferenca is not null, diferenca_ajustada is not null, diferenca_clara
        from gold.comparacao_com_sem_item where uf = 'BR' and rede = 'todas' and area = 'media_geral'
          and item_codigo in ('biblioteca', 'internet', 'cozinha', 'refeitorio') order by item_codigo""") == [
        ("biblioteca", 60, Decimal("49.6"), True, False, False),
        ("cozinha", 60, Decimal("49.6"), True, False, False),
        ("internet", 60, 50.0, True, True, True),
        ("refeitorio", 121, 100.0, True, True, True),
    ]


def test_faixas_alta_e_baixa_sao_quintis_dentro_da_rede(gold):
    assert consultar(gold, """select faixa_desempenho, count(*), min(media_geral), max(media_geral)
        from gold.escola_desempenho_infra where rede = 'estadual' group by 1 order by 1""") == [
        ("alto", 12, 645.0, 700.0), ("baixo", 12, 405.0, 460.0), ("intermediario", 36, 465.0, 640.0)]


def test_perfil_alto_baixo_ordena_todas_as_caracteristicas_pelo_que_mais_diferencia(gold):
    perfil = consultar(gold, """select tipo, caracteristica, pct_alto_ajustado, pct_baixo_ajustado, diferenca_ajustada_pp, ordem
        from gold.perfil_alto_baixo_desempenho where rede = 'estadual' and area = 'media_geral' and not suprimido
        order by ordem""")
    assert perfil == [
        ("conjunto_de_itens", "metade_dos_itens", 100.0, 0.0, 100.0, 1),
        ("item", "biblioteca", 100.0, 0.0, 100.0, 2),
        ("localizacao", "urbana", 100.0, 100.0, 0.0, 3),
        ("uf", "DF", 100.0, 100.0, 0.0, 4),
    ]


def test_perfil_suprime_item_sem_situacao_informada(gold):
    assert consultar(gold, """select pct_alto, pct_baixo, diferenca_pp, suprimido from gold.perfil_alto_baixo_desempenho
        where rede = 'estadual' and area = 'media_geral' and caracteristica = 'internet'""") == [(None, None, None, True)]


@pytest.mark.parametrize(("area", "diferenca"), [("media_mt", -100.0), ("media_redacao", 100.0)])
def test_perfil_calcula_a_faixa_de_cada_area_da_prova(gold, area, diferenca):
    assert consultar(gold, """select diferenca_pp, diferenca_ajustada_pp from gold.perfil_alto_baixo_desempenho
        where rede = 'estadual' and area = %s and caracteristica = 'biblioteca'""", [area]) == [(diferenca, diferenca)]


def test_grupo_com_menos_de_dez_escolas_nao_publica_media(gold):
    assert consultar(gold, """select n_escolas_com_nota, media, desvio_padrao, suprimido from gold.desempenho_por_item
        where uf = 'DF' and rede = 'estadual' and item_codigo = 'internet' and situacao = 'existente' and area = 'media_geral'""") == []
    pequenos = consultar(gold, "select count(*) from gold.desempenho_por_item where suprimido and media is not null")
    assert pequenos == [(0,)]


def test_infraestrutura_conta_escolas_do_censo_sem_enem(gold):
    total = consultar(gold, """select sum(n_escolas) from gold.infra_por_uf
        where uf = 'BR' and rede = 'todas' and item_codigo = 'biblioteca'""")
    assert total == [(len(ESCOLAS) + 3,)]


def test_painel_exporta_so_as_escolas_das_faixas_alta_e_baixa(gold, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    configuracao = replace(configuracao_de(gold), ano_enem=2024)
    with painel.conectar(configuracao) as conexao:
        dados = painel.ler_dados(conexao, 2024)
    html = painel.renderizar_html(dados)
    exportado = json.loads(re.search(r'id="dados-painel">(.*?)</script>', html, re.S).group(1))
    assert exportado["cobertura"]["n_identificadas_no_censo"] == len(ESCOLAS)
    nomes = {escola[0] for escola in exportado["escolas_alto_baixo"]}
    assert {"ESCOLA 101", "ESCOLA 160"} <= nomes and "ESCOLA 131" not in html
    biblioteca = next(p for p in exportado["perfil"]
                      if p["rede"] == "estadual" and p["area"] == "media_geral" and p["caracteristica"] == "biblioteca")
    assert biblioteca["diferenca_pp"] == 100.0
