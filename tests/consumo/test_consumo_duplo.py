"""Consumo duplo (#84): o painel e a camada semântica entregam o mesmo número.

O painel exporta tabelas prontas da Gold (marts/gestao). A camada semântica calcula as
mesmas métricas pelas views de `metricas`. Aqui as duas pontas são lidas no mesmo banco e
comparadas. Sem banco (CONSUMO_DUPLO_DSN ausente) rodam só os testes da lógica de
comparação, que provam que uma definição alterada em apenas um dos lados é detectada.
"""

import json
import os
import re
from pathlib import Path
from types import SimpleNamespace

import psycopg
import pytest

from eduinfra import semantica
from eduinfra.consumo import painel

# A Gold guarda médias com uma casa decimal; a camada semântica devolve o valor sem arredondar.
ARREDONDAMENTO = 0.0501
REDES = ("federal", "estadual", "municipal", "privada")
AREAS = ("media_geral", "media_mt")
# Amostra comparada no banco. A lista está em docs/metricas.md: ao ampliar aqui, ampliar lá.
UFS_DA_MEDIA = ("BR", "DF", "SP", "AC")
UFS_DA_DIFERENCA = ("BR", "DF", "SP")
ITENS_DA_DIFERENCA = 3
# Metade das comparações com dado, no mínimo, para o teste com banco valer: um recorte suprimido dos dois
# lados "coincide" sem provar nada, então só conta quando algum lado traz número.
MINIMO_MEDIAS_COM_DADOS = 15
MINIMO_DIFERENCAS_COM_DADOS = 6
# Perfil alto x baixo: a linha "todas" e as quatro redes x as duas áreas, no mínimo metade com alguma característica.
MINIMO_PERFIS_COM_DADOS = 5
# Métricas que o consumidor SQL precisa exercitar, no mínimo. Uma métrica nova no catálogo não derruba o teste.
METRICAS_DO_CONSUMIDOR = {"media_enem_escolas", "diferenca_media_com_sem_item",
                          "pct_escolas_por_situacao_do_item", "cobertura_enem_censo",
                          "perfil_alto_baixo_desempenho"}
CONSUMIDOR_SQL = Path(__file__).resolve().parents[2] / "metricas" / "consumidores" / "consumidor_analista.sql"
CONTAGENS_DA_DIFERENCA = (("n_com_item", "n_com"), ("n_sem_item", "n_sem"))
VALORES_DA_DIFERENCA = (
    ("media_com_item", "media_com", ARREDONDAMENTO),
    ("media_sem_item", "media_sem", ARREDONDAMENTO),
    ("diferenca", "diferenca", 2 * ARREDONDAMENTO),
    ("diferenca_ajustada", "diferenca_ajustada", ARREDONDAMENTO),
    ("margem_ajustada", "margem_ajustada", ARREDONDAMENTO),
    ("pct_escolas_comparaveis", "pct_escolas_comparaveis", ARREDONDAMENTO),
)
CAMPOS_COBERTURA = (
    ("n_codigos_enem", "escolas_enem"),
    ("n_identificadas_no_censo", "encontradas"),
    ("n_sem_juncao", "nao_encontradas"),
    ("n_sem_juncao_poucos_participantes", "mascaradas"),
)
# Todos os campos que a métrica devolve e o painel lê da Gold: contagens, flags e ordem exatas;
# percentuais iguais, porque os dois lados leem o mesmo valor já arredondado.
CAMPOS_PERFIL_EXATOS = ("descricao", "n_alto", "n_alto_conhecido", "n_baixo", "n_baixo_conhecido",
                        "n_escolas_comparaveis", "diferenca_clara", "ordem")
CAMPOS_PERFIL_PCT = ("pct_alto", "pct_baixo", "diferenca_pp", "pct_alto_ajustado", "pct_baixo_ajustado",
                     "diferenca_ajustada_pp", "margem_ajustada_pp", "pct_escolas_comparaveis")


def difere(a, b, tolerancia=0.0):
    if a is None or b is None:
        return (a is None) != (b is None)
    return abs(float(a) - float(b)) > tolerancia


def divergencias_da_media(rotulo, linha_painel, semantico):
    """linha_painel: desempenho_por_recorte (ou None); semantico: `dados` de media_enem_escolas."""
    n_painel = linha_painel["n_escolas_com_nota"] if linha_painel else 0
    media_painel = linha_painel["media"] if linha_painel else None
    if media_painel is None:
        if semantico:
            return [f"{rotulo}: o painel suprime a média ({n_painel} escolas com nota), "
                    f"a camada semântica devolve {semantico[0]['n_escolas']} escolas"]
        return []
    if not semantico:
        return [f"{rotulo}: o painel mostra média com {n_painel} escolas com nota, a camada semântica suprime"]
    linha = semantico[0]
    erros = []
    if int(linha["n_escolas"]) != int(n_painel):
        erros.append(f"{rotulo}: escolas com nota {n_painel} no painel e {linha['n_escolas']} na camada semântica")
    if difere(media_painel, linha["media"], ARREDONDAMENTO):
        erros.append(f"{rotulo}: média {media_painel} no painel e {linha['media']} na camada semântica")
    if difere(linha_painel["desvio_padrao"], linha["desvio_padrao"], ARREDONDAMENTO):
        erros.append(f"{rotulo}: desvio {linha_painel['desvio_padrao']} no painel e {linha['desvio_padrao']} na camada semântica")
    return erros


def divergencias_da_diferenca(rotulo, linha_painel, semantico):
    """linha_painel: comparacao_com_sem_item (ou None); semantico: `dados` de diferenca_media_com_sem_item."""
    if linha_painel is None or not semantico:
        if linha_painel is None and semantico:
            return [f"{rotulo}: o painel não tem a linha, a camada semântica devolve {semantico[0]['n_com']} e {semantico[0]['n_sem']} escolas"]
        if linha_painel is not None:
            return [f"{rotulo}: o painel tem a linha, a camada semântica não devolve nenhuma"]
        return []
    linha = semantico[0]
    erros = [f"{rotulo}: {campo} {linha_painel[campo_painel]} no painel e {linha[campo]} na camada semântica"
             for campo_painel, campo in CONTAGENS_DA_DIFERENCA if int(linha_painel[campo_painel]) != int(linha[campo])]
    erros += [f"{rotulo}: {campo} {linha_painel[campo_painel]} no painel e {linha[campo]} na camada semântica"
              for campo_painel, campo, tolerancia in VALORES_DA_DIFERENCA
              if difere(linha_painel[campo_painel], linha[campo], tolerancia)]
    if bool(linha_painel["diferenca_clara"]) != bool(linha["diferenca_clara"]):
        erros.append(f"{rotulo}: diferenca_clara {linha_painel['diferenca_clara']} no painel e {linha['diferenca_clara']} na camada semântica")
    return erros


def divergencias_da_cobertura(cobertura_painel, semantico):
    if not semantico:
        return ["cobertura: a camada semântica não devolveu linha"]
    linha = semantico[0]
    erros = [f"cobertura: {p} {cobertura_painel[p]} no painel e {linha[s]} ({s}) na camada semântica"
             for p, s in CAMPOS_COBERTURA if int(cobertura_painel[p]) != int(linha[s])]
    if difere(cobertura_painel["pct_identificadas"], linha["percentual"], ARREDONDAMENTO):
        erros.append(f"cobertura: {cobertura_painel['pct_identificadas']}% no painel e {linha['percentual']}% na camada semântica")
    return erros


def divergencias_do_perfil(rotulo, linhas_painel, semantico):
    """linhas_painel: perfil_alto_baixo_desempenho do painel na rede e área; semantico: `dados` da métrica."""
    # O painel recebe também as características suprimidas; a métrica não as devolve.
    painel_visivel = {(p["tipo"], p["caracteristica"]): p for p in linhas_painel if not p["suprimido"]}
    da_metrica = {(s["tipo"], s["caracteristica"]): s for s in semantico}
    erros = [f"{rotulo}: {t}/{c} aparece no painel e a camada semântica suprime"
             for t, c in sorted(painel_visivel.keys() - da_metrica.keys())]
    erros += [f"{rotulo}: {t}/{c} aparece na camada semântica e o painel suprime"
              for t, c in sorted(da_metrica.keys() - painel_visivel.keys())]
    for chave in sorted(painel_visivel.keys() & da_metrica.keys()):
        linha, s = painel_visivel[chave], da_metrica[chave]
        for campo in CAMPOS_PERFIL_EXATOS:
            if linha[campo] != s[campo]:
                erros.append(f"{rotulo}: {chave[1]} {campo} {linha[campo]} no painel e {s[campo]} na camada semântica")
        for campo in CAMPOS_PERFIL_PCT:
            if difere(linha[campo], s[campo]):
                erros.append(f"{rotulo}: {chave[1]} {campo} {linha[campo]} no painel e {s[campo]} na camada semântica")
    return erros


def filtros_do_recorte(ano, uf, rede, area):
    filtros = {"ano": ano, "area": area}
    if uf != "BR":
        filtros["uf"] = uf
    if rede != "todas":
        filtros["rede"] = rede
    return filtros


def comparar_medias(dados, ano, consultar):
    linhas = {(r["uf"], r["rede"], r["area"]): r for r in dados["recortes"]}
    ufs = [uf for uf in UFS_DA_MEDIA if uf == "BR" or uf in dados["ufs"]]
    erros, comparados, com_dados = [], 0, 0
    for uf in ufs:
        for rede in ("todas", *REDES):
            for area in AREAS:
                semantico = consultar("media_enem_escolas", filtros_do_recorte(ano, uf, rede, area))
                linha = linhas.get((uf, rede, area))
                erros += divergencias_da_media(f"média {uf}/{rede}/{area}", linha, semantico)
                comparados += 1
                com_dados += bool(semantico) or (linha is not None and linha["media"] is not None)
    return erros, comparados, com_dados


def comparar_diferencas(dados, ano, consultar):
    linhas = {(c["uf"], c["rede"], c["item_codigo"], c["area"]): c for c in dados["comparacoes"]}
    ufs = [uf for uf in UFS_DA_DIFERENCA if uf == "BR" or uf in dados["ufs"]]
    itens = [item[0] for item in dados["itens"]][:ITENS_DA_DIFERENCA]
    erros, comparados, com_dados = [], 0, 0
    for uf in ufs:
        for item in itens:
            for area in AREAS:
                for rede in ("todas", *REDES):
                    filtros = filtros_do_recorte(ano, uf, rede, area) | {"item": item}
                    semantico = consultar("diferenca_media_com_sem_item", filtros)
                    linha = linhas.get((uf, rede, item, area))
                    erros += divergencias_da_diferenca(f"diferença {uf}/{rede}/{item}/{area}", linha, semantico)
                    comparados += 1
                    com_dados += any(lado["diferenca_ajustada"] is not None for lado in [*semantico, *([linha] if linha else [])])
    return erros, comparados, com_dados


def comparar_perfis(dados, ano, consultar):
    erros, comparados, com_dados = [], 0, 0
    for rede in ("todas", *REDES):
        for area in AREAS:
            filtros = {"ano": ano, "area": area} | ({} if rede == "todas" else {"rede": rede})
            semantico = consultar("perfil_alto_baixo_desempenho", filtros)
            linhas = [p for p in dados["perfil"] if (p["rede"], p["area"]) == (rede, area)]
            erros += divergencias_do_perfil(f"perfil {rede}/{area}", linhas, semantico)
            comparados += 1
            com_dados += bool(semantico) or any(not p["suprimido"] for p in linhas)
    return erros, comparados, com_dados


def instrucoes_do_consumidor_sql():
    texto = "\n".join(l for l in CONSUMIDOR_SQL.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("--"))
    return [i.strip() for i in texto.split(";") if i.strip()]


# --- Sem banco: a comparação detecta uma definição alterada em só um dos lados ---------------

def dados_de_exemplo():
    return {
        "ufs": ["DF"], "itens": [["biblioteca", "Biblioteca", "x"]],
        "recortes": [
            {"uf": "BR", "rede": "todas", "area": "media_geral", "n_escolas": 30, "n_escolas_com_nota": 25, "media": 510.5, "desvio_padrao": 5.9},
            {"uf": "DF", "rede": "estadual", "area": "media_geral", "n_escolas": 8, "n_escolas_com_nota": 8, "media": None, "desvio_padrao": None},
        ],
        "comparacoes": [
            {"uf": "BR", "rede": "estadual", "item_codigo": "biblioteca", "area": "media_geral", "n_com_item": 12, "n_sem_item": 11,
             "media_com_item": 552.5, "media_sem_item": 452.5, "diferenca": 100.0, "diferenca_ajustada": 95.0,
             "margem_ajustada": 3.0, "pct_escolas_comparaveis": 100.0, "diferenca_clara": True},
            {"uf": "BR", "rede": "federal", "item_codigo": "biblioteca", "area": "media_geral", "n_com_item": 15, "n_sem_item": 3,
             "media_com_item": 500.0, "media_sem_item": None, "diferenca": None, "diferenca_ajustada": None,
             "margem_ajustada": None, "pct_escolas_comparaveis": 0.0, "diferenca_clara": False},
            {"uf": "BR", "rede": "todas", "item_codigo": "biblioteca", "area": "media_geral", "n_com_item": 27, "n_sem_item": 14,
             "media_com_item": 530.0, "media_sem_item": 480.0, "diferenca": 50.0, "diferenca_ajustada": 8.0,
             "margem_ajustada": 2.5, "pct_escolas_comparaveis": 56.1, "diferenca_clara": True},
        ],
        "perfil": [
            {"rede": "todas", "area": "media_geral", "tipo": "item", "caracteristica": "biblioteca", "descricao": "Biblioteca",
             "n_alto": 42, "n_alto_conhecido": 40, "n_baixo": 41, "n_baixo_conhecido": 38, "pct_alto": 80.0, "pct_baixo": 42.1,
             "diferenca_pp": 37.9, "suprimido": False, "pct_alto_ajustado": 78.5, "pct_baixo_ajustado": 45.0,
             "diferenca_ajustada_pp": 33.5, "margem_ajustada_pp": 12.0, "n_escolas_comparaveis": 70,
             "pct_escolas_comparaveis": 89.7, "diferenca_clara": True, "ordem": 1},
            {"rede": "todas", "area": "media_geral", "tipo": "uf", "caracteristica": "AC", "descricao": "Escola em AC",
             "n_alto": 11, "n_alto_conhecido": 11, "n_baixo": 9, "n_baixo_conhecido": 9, "pct_alto": None, "pct_baixo": None,
             "diferenca_pp": None, "suprimido": True, "pct_alto_ajustado": None, "pct_baixo_ajustado": None,
             "diferenca_ajustada_pp": None, "margem_ajustada_pp": None, "n_escolas_comparaveis": 0,
             "pct_escolas_comparaveis": 0.0, "diferenca_clara": False, "ordem": 2},
        ],
        "cobertura": {"n_codigos_enem": 21, "n_identificadas_no_censo": 20, "n_sem_juncao": 1,
                      "n_sem_juncao_poucos_participantes": 1, "pct_identificadas": 95.2},
    }


def diferenca_espelhada(linha, minimo):
    n_com, n_sem = linha["n_com_item"], linha["n_sem_item"]
    lados = min(n_com, n_sem) >= minimo
    return {
        "n_com": n_com, "n_sem": n_sem,
        "media_com": linha["media_com_item"] if n_com >= minimo else None,
        "media_sem": linha["media_sem_item"] if n_sem >= minimo else None,
        "diferenca": linha["diferenca"] if lados else None,
        "diferenca_ajustada": linha["diferenca_ajustada"] if lados else None,
        "margem_ajustada": linha["margem_ajustada"] if lados else None,
        "pct_escolas_comparaveis": linha["pct_escolas_comparaveis"],
        "diferenca_clara": linha["diferenca_clara"] and lados,
    }


def espelho(dados, minimo=10):
    """O que a camada semântica devolveria se aplicasse o mesmo número com o mínimo `minimo`."""
    def consultar(nome, filtros):
        uf, rede = filtros.get("uf", "BR"), filtros.get("rede", "todas")
        if nome == "media_enem_escolas":
            linha = next((r for r in dados["recortes"] if (r["uf"], r["rede"], r["area"]) == (uf, rede, filtros["area"])), None)
            if linha is None or linha["n_escolas_com_nota"] < minimo:
                return []
            media = linha["media"] if linha["media"] is not None else 500.0
            return [{"n_escolas": linha["n_escolas_com_nota"], "media": media,
                     "desvio_padrao": linha["desvio_padrao"] if linha["desvio_padrao"] is not None else 1.0}]
        if nome == "diferenca_media_com_sem_item":
            chave = (uf, rede, filtros["item"], filtros["area"])
            linha = next((c for c in dados["comparacoes"] if (c["uf"], c["rede"], c["item_codigo"], c["area"]) == chave), None)
            return [] if linha is None else [diferenca_espelhada(linha, minimo)]
        if nome == "perfil_alto_baixo_desempenho":
            rede = filtros.get("rede", "todas")
            # A métrica aplica o mínimo nos dois lados; o percentual escondido pelo painel vira um número qualquer.
            return [{k: (v if v is not None else 50.0) for k, v in p.items() if k not in ("rede", "area", "suprimido")}
                    for p in dados["perfil"] if (p["rede"], p["area"]) == (rede, filtros["area"])
                    and min(p["n_alto_conhecido"], p["n_baixo_conhecido"]) >= minimo]
        raise AssertionError(nome)
    return consultar


def test_painel_e_camada_semantica_com_a_mesma_definicao_nao_divergem():
    dados = dados_de_exemplo()
    # BR e DF x 5 redes x 2 áreas; só o BR/todas/media_geral traz número (o DF/estadual é suprimido dos dois lados)
    assert comparar_medias(dados, 2024, espelho(dados)) == ([], 2 * 5 * 2, 1)
    erros, comparados, com_dados = comparar_diferencas(dados, 2024, espelho(dados))
    assert erros == [] and comparados == 2 * 1 * 2 * 5 and com_dados == 2


def test_perfil_com_a_mesma_definicao_nao_diverge():
    dados = dados_de_exemplo()
    # "todas" e as quatro redes x 2 áreas; só todas/media_geral tem característica visível
    assert comparar_perfis(dados, 2024, espelho(dados)) == ([], 5 * 2, 1)


def test_perfil_com_minimo_alterado_em_um_lado_e_detectado():
    dados = dados_de_exemplo()
    erros, *_ = comparar_perfis(dados, 2024, espelho(dados, minimo=9))
    assert any("todas/media_geral" in e and "uf/AC aparece na camada semântica" in e for e in erros)
    erros, *_ = comparar_perfis(dados, 2024, espelho(dados, minimo=41))
    assert any("item/biblioteca aparece no painel" in e for e in erros)


def test_perfil_com_percentual_alterado_em_um_lado_e_detectado():
    dados = dados_de_exemplo()
    consultar = espelho(dados)
    def outra_faixa(nome, filtros):
        return [dict(l, pct_alto=l["pct_alto"] + 0.1) for l in consultar(nome, filtros)]
    erros, *_ = comparar_perfis(dados, 2024, outra_faixa)
    assert any("biblioteca pct_alto 80.0" in e for e in erros)


@pytest.mark.parametrize("campo,valor", [("n_alto", 43), ("n_baixo", 40), ("n_escolas_comparaveis", 69),
                                         ("pct_escolas_comparaveis", 90.0)])
def test_perfil_com_contagem_ou_cobertura_alterada_em_um_lado_e_detectado(campo, valor):
    dados = dados_de_exemplo()
    consultar = espelho(dados)
    def alterada(nome, filtros):
        return [dict(l, **{campo: valor}) for l in consultar(nome, filtros)]
    erros, *_ = comparar_perfis(dados, 2024, alterada)
    assert any(f"biblioteca {campo}" in e for e in erros)


def test_comparacao_sem_nenhum_dado_nao_conta_como_comparada():
    # Painel e camada semântica vazios: nada diverge, mas também nada foi provado.
    vazio = {"ufs": ["DF"], "itens": [["biblioteca", "Biblioteca", "x"]], "recortes": [], "comparacoes": [], "perfil": []}
    sem_resposta = lambda nome, filtros: []
    erros, comparados, com_dados = comparar_medias(vazio, 2024, sem_resposta)
    assert erros == [] and comparados == 2 * 5 * 2 and com_dados == 0
    assert com_dados < MINIMO_MEDIAS_COM_DADOS
    erros, comparados, com_dados = comparar_diferencas(vazio, 2024, sem_resposta)
    assert erros == [] and comparados > 0 and com_dados == 0
    assert com_dados < MINIMO_DIFERENCAS_COM_DADOS
    erros, comparados, com_dados = comparar_perfis(vazio, 2024, sem_resposta)
    assert erros == [] and comparados == 5 * 2 and com_dados == 0
    assert com_dados < MINIMO_PERFIS_COM_DADOS


def test_minimo_alterado_so_na_camada_semantica_e_detectado():
    dados = dados_de_exemplo()
    erros, *_ = comparar_medias(dados, 2024, espelho(dados, minimo=5))
    assert any("DF/estadual/media_geral" in e and "o painel suprime" in e for e in erros)
    erros, *_ = comparar_diferencas(dados, 2024, espelho(dados, minimo=12))
    assert any("BR/estadual/biblioteca" in e and "diferenca_ajustada 95.0 no painel e None" in e for e in erros)


def test_minimo_alterado_so_no_painel_e_detectado():
    dados = dados_de_exemplo()
    dados["recortes"][1] |= {"n_escolas_com_nota": 8, "media": 505.0, "desvio_padrao": 4.0}
    erros, *_ = comparar_medias(dados, 2024, espelho(dados))
    assert any("DF/estadual/media_geral" in e and "o painel mostra média" in e for e in erros)


def test_formula_alterada_so_em_um_lado_e_detectada():
    dados = dados_de_exemplo()
    consultar = espelho(dados)
    def formula_alterada(nome, filtros):
        return [dict(linha, media=linha["media"] + 3.0) for linha in consultar(nome, filtros)] if nome == "media_enem_escolas" else consultar(nome, filtros)
    erros, *_ = comparar_medias(dados, 2024, formula_alterada)
    assert any("BR/todas/media_geral" in e and "média 510.5" in e for e in erros)


def test_medias_com_e_sem_item_divergentes_com_a_mesma_diferenca_sao_detectadas():
    dados = dados_de_exemplo()
    consultar = espelho(dados)
    def medias_deslocadas(nome, filtros):
        linhas = consultar(nome, filtros)
        if nome != "diferenca_media_com_sem_item":
            return linhas
        # Mesmas contagens e mesma diferença (100), mas as duas médias 100 pontos acima do painel.
        return [dict(l, media_com=l["media_com"] + 100.0, media_sem=l["media_sem"] + 100.0) if l["diferenca"] else l for l in linhas]
    erros, *_ = comparar_diferencas(dados, 2024, medias_deslocadas)
    assert any("BR/estadual/biblioteca" in e and "media_com 552.5" in e for e in erros)
    assert any("BR/estadual/biblioteca" in e and "media_sem 452.5" in e for e in erros)
    assert not any("diferenca 100.0 no painel" in e for e in erros)


def test_ajuste_feito_so_em_um_lado_e_detectado():
    dados = dados_de_exemplo()
    consultar = espelho(dados)
    def sem_ajuste(nome, filtros):
        linhas = consultar(nome, filtros)
        if nome != "diferenca_media_com_sem_item":
            return linhas
        return [dict(resposta, diferenca_ajustada=resposta["diferenca"], diferenca_clara=True) for resposta in linhas]
    erros, *_ = comparar_diferencas(dados, 2024, sem_ajuste)
    assert any("BR/todas/biblioteca/media_geral" in e and "diferenca_ajustada 8.0 no painel e 50.0" in e for e in erros)
    assert any("BR/federal/biblioteca/media_geral" in e and "diferenca_clara False no painel e True" in e for e in erros)


def test_arredondamento_da_gold_nao_conta_como_divergencia():
    linha = {"n_escolas_com_nota": 25, "media": 510.5, "desvio_padrao": 5.9}
    assert divergencias_da_media("x", linha, [{"n_escolas": 25, "media": 510.54, "desvio_padrao": 5.93}]) == []
    assert divergencias_da_media("x", linha, [{"n_escolas": 25, "media": 510.6, "desvio_padrao": 5.9}])


def test_cobertura_com_contagem_diferente_e_detectada():
    cobertura = dados_de_exemplo()["cobertura"]
    igual = [{"escolas_enem": 21, "encontradas": 20, "nao_encontradas": 1, "mascaradas": 1, "percentual": 95.2}]
    assert divergencias_da_cobertura(cobertura, igual) == []
    assert divergencias_da_cobertura(cobertura, [igual[0] | {"mascaradas": 2}])
    assert divergencias_da_cobertura(cobertura, [])


def test_consumidor_sql_so_chama_a_interface_publicada_de_cada_metrica_ativa():
    instrucoes = instrucoes_do_consumidor_sql()
    assert instrucoes and all(re.match(r"select\b", i, re.I) for i in instrucoes)
    assert not any(re.search(r"base_analise|base_cobertura|validar_filtros|gold\.", i) for i in instrucoes)
    chamadas = {nome for i in instrucoes for nome in re.findall(r"metricas\.(\w+)\(", i)}
    # Só funções publicadas; as cinco métricas de hoje são o mínimo, mas uma métrica nova não obriga a editar o arquivo.
    assert chamadas <= set(semantica.carregar_definicoes())
    assert METRICAS_DO_CONSUMIDOR <= chamadas


# --- Com banco: Gold construída e métricas publicadas (CI: depois de publicar-metricas) -------

@pytest.fixture(scope="module")
def real():
    dsn = os.environ.get("CONSUMO_DUPLO_DSN")
    if not dsn:
        pytest.skip("defina CONSUMO_DUPLO_DSN (papel do painel, Gold construída, métricas publicadas)")
    ano = int(os.environ.get("ANO_ENEM", "2024"))
    with painel.conectar(SimpleNamespace(dsn=dsn)) as conexao:
        dados = painel.ler_dados(conexao, ano)
    return dsn, ano, dados


def consulta_semantica(dsn):
    return lambda nome, filtros: semantica.consultar(dsn, nome, filtros)["dados"]


@pytest.mark.integracao
def test_media_do_painel_e_da_camada_semantica_coincidem(real):
    dsn, ano, dados = real
    erros, comparados, com_dados = comparar_medias(dados, ano, consulta_semantica(dsn))
    assert not erros, "\n".join(erros)
    assert comparados >= 20
    assert com_dados >= MINIMO_MEDIAS_COM_DADOS, f"só {com_dados} de {comparados} recortes têm média em algum lado"
    assert next(r for r in dados["recortes"] if (r["uf"], r["rede"], r["area"]) == ("BR", "todas", "media_geral"))["media"] is not None


@pytest.mark.integracao
def test_diferenca_do_painel_e_da_camada_semantica_coincidem(real):
    dsn, ano, dados = real
    erros, comparados, com_dados = comparar_diferencas(dados, ano, consulta_semantica(dsn))
    assert not erros, "\n".join(erros)
    assert comparados >= 12
    assert com_dados >= MINIMO_DIFERENCAS_COM_DADOS, f"só {com_dados} de {comparados} diferenças existem em algum lado"


@pytest.mark.integracao
def test_perfil_do_painel_e_da_camada_semantica_coincidem(real):
    dsn, ano, dados = real
    erros, comparados, com_dados = comparar_perfis(dados, ano, consulta_semantica(dsn))
    assert not erros, "\n".join(erros)
    assert comparados == 10
    assert com_dados >= MINIMO_PERFIS_COM_DADOS, f"só {com_dados} de {comparados} recortes do perfil têm características"


@pytest.mark.integracao
def test_cobertura_do_painel_e_da_camada_semantica_coincidem(real):
    dsn, ano, dados = real
    erros = divergencias_da_cobertura(dados["cobertura"], consulta_semantica(dsn)("cobertura_enem_censo", {"ano": ano}))
    assert not erros, "\n".join(erros)


@pytest.mark.integracao
def test_versoes_do_rodape_sao_as_publicadas_no_banco(real):
    dsn, _, dados = real
    with psycopg.connect(dsn) as conexao:
        publicadas = {nome: str(versao) for nome, versao in conexao.execute("select nome, versao from metricas.definicoes")}
    assert publicadas == dados["versoes_metricas"]


@pytest.mark.integracao
def test_consumidor_sql_devolve_o_mesmo_que_a_interface_python(real):
    dsn, ano, _ = real
    comparadas = set()
    with psycopg.connect(dsn) as conexao:
        for instrucao in instrucoes_do_consumidor_sql():
            assert re.match(r"select\b", instrucao, re.I), f"o consumidor só pode consultar: {instrucao[:60]}"
            achado = re.search(r"metricas\.(\w+)\('(\{.*?\})'::jsonb\)", instrucao, re.S)
            if not achado:
                conexao.execute(instrucao)
                continue
            nome, filtros = achado.group(1), json.loads(achado.group(2))
            assert filtros["ano"] == ano, f"{nome}: o arquivo usa o ano {filtros['ano']} e o teste, {ano} (ANO_ENEM)"
            via_sql = conexao.execute(instrucao).fetchone()[1]
            # Igualdade vazia == vazia não prova nada: as chamadas do arquivo precisam devolver linhas.
            assert via_sql, f"{nome}: a chamada do consumidor SQL voltou vazia"
            assert via_sql == semantica.consultar(dsn, nome, filtros)["dados"], nome
            comparadas.add(nome)
    assert comparadas >= METRICAS_DO_CONSUMIDOR
