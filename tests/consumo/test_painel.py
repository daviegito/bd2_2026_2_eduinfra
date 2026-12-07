"""O painel lê só a Gold de consumo, e o JavaScript só escolhe linhas e escreve as frases."""

import base64
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

import duckdb
import pytest
import yaml

from eduinfra import cli, semantica
from eduinfra.consumo import painel

RAIZ = Path(__file__).resolve().parents[2]


@pytest.fixture
def ambiente(monkeypatch, tmp_path):
    conexao = duckdb.connect()
    conexao.execute("attach ':memory:' as pg; create schema pg.gold")
    conexao.execute("""create table pg.gold.dim_item as
        select * from (values ('biblioteca', 'Biblioteca', 'pedagogico'), ('internet', 'Acesso à internet', 'tecnologia'),
        ('parque_infantil', 'Parque infantil', 'lazer'))
        t(item_codigo, descricao, categoria)""")
    conexao.execute("""create table pg.gold.escola_desempenho_infra as select
        i as co_entidade, 2024 as ano, date '2024-11-03' as data_referencia_infraestrutura,
        case when i = 1 then 'ESCOLA SIGILOSA' when i <= 11 then 'ALTA ' || i else 'BAIXA ' || i end as no_entidade,
        'Brasília' as no_municipio, 'DF' as sg_uf, 'estadual' as rede,
        case when i = 1 then 'intermediario' when i <= 11 then 'alto' else 'baixo' end as faixa_desempenho,
        (700 - i)::decimal(6,1) as media_geral,
        case when i <= 11 then ['biblioteca'] else []::varchar[] end as itens_existentes
        from range(1, 22) t(i)""")
    conexao.execute("""create table pg.gold.cobertura_enem as select 2024 as ano, 21 as n_codigos_enem,
        20 as n_identificadas_no_censo, 1 as n_sem_juncao, 1 as n_sem_juncao_poucos_participantes, 95.2::decimal(5,1) as pct_identificadas""")
    conexao.execute("""create table pg.gold.desempenho_por_recorte as select * from (values
        (2024, 'BR', 'todas', 'media_geral', 20, 20, 510.5::decimal(6,1), 5.9::decimal(6,1)),
        (2024, 'DF', 'estadual', 'media_geral', 4, 4, null, null))
        t(ano, uf, rede, area, n_escolas, n_escolas_com_nota, media, desvio_padrao)""")
    conexao.execute("""create table pg.gold.comparacao_com_sem_item as select * from (values
        (2024, 'BR', 'todas', 'biblioteca', 'media_geral', 552.5::decimal(6,1), 12, 452.5::decimal(6,1), 11, 100.0::decimal(6,1), 12.5::decimal(6,1), 3.0::decimal(6,1), 90.0::decimal(5,1), true),
        (2024, 'BR', 'todas', 'parque_infantil', 'media_geral', 600.0, 12, 400.0, 11, 200.0, 2.0, 5.0, 60.0, false),
        (2024, 'BR', 'todas', 'internet', 'media_geral', 500.0::decimal(6,1), 15, null, 3, null, null, null, 0.0, false),
        (2024, 'BR', 'todas', 'lab_ciencias', 'media_geral', null, 0, null, 0, null, null, null, null, false))
        t(ano, uf, rede, item_codigo, area, media_com_item, n_com_item, media_sem_item, n_sem_item, diferenca,
          diferenca_ajustada, margem_ajustada, pct_escolas_comparaveis, diferenca_clara)""")
    conexao.execute("""create table pg.gold.perfil_alto_baixo_desempenho as select * from (values
        (2024, 'todas', 'media_geral', 'item', 'biblioteca', 'Biblioteca', 10, 10, 72.5::decimal(5,1), 10, 10, 30.0::decimal(5,1), 42.5::decimal(5,1), false, 60.5::decimal(5,1), 40.0::decimal(5,1), 20.5::decimal(5,1), 4.0::decimal(5,1), 18, 90.0::decimal(5,1), true, 1),
        (2024, 'todas', 'media_geral', 'localizacao', 'urbana', 'Localização urbana', 10, 10, 90.0, 10, 10, 60.0, 30.0, false, 85.0, 70.0, 15.0, 4.0, 18, 90.0, true, 2),
        (2024, 'todas', 'media_geral', 'uf', 'DF', 'Escola em DF', 10, 10, 50.0, 10, 10, 50.0, 0.0, false, 51.0, 50.0, 1.0, 4.0, 18, 90.0, false, 3),
        (2024, 'todas', 'media_geral', 'item', 'parque_infantil', 'Parque infantil', 10, 10, 95.0, 10, 10, 5.0, 90.0, false, 50.5, 50.0, 0.5, 4.0, 18, 90.0, false, 4),
        (2024, 'todas', 'media_geral', 'item', 'internet', 'Acesso à internet', 10, 2, null, 10, 1, null, null, true, null, null, null, null, 0, 0.0, false, 5),
        (2024, 'todas', 'media_mt', 'item', 'biblioteca', 'Biblioteca', 10, 10, 20.0, 10, 10, 60.0, -40.0, false, 30.0, 55.0, -25.0, 4.0, 18, 90.0, true, 1))
        t(ano, rede, area, tipo, caracteristica, descricao, n_alto, n_alto_conhecido, pct_alto, n_baixo, n_baixo_conhecido,
          pct_baixo, diferenca_pp, suprimido, pct_alto_ajustado, pct_baixo_ajustado, diferenca_ajustada_pp, margem_ajustada_pp,
          n_escolas_comparaveis, pct_escolas_comparaveis, diferenca_clara, ordem)""")
    conexao.execute("""create table pg.gold.infra_por_uf as select * from (values
        (2024, 'BR', 'todas', 'biblioteca', 'existente', 15, 71.4::decimal(5,1)),
        (2024, 'BR', 'todas', 'biblioteca', 'inexistente', 6, 28.6::decimal(5,1)),
        (2024, 'DF', 'todas', 'biblioteca', 'existente', 10, 100.0::decimal(5,1)),
        (2024, 'NI', 'todas', 'biblioteca', 'existente', 5, 100.0::decimal(5,1)))
        t(ano, uf, rede, item_codigo, situacao, n_escolas, pct_das_escolas)""")
    configuracao = SimpleNamespace(dsn="fixture", ano_enem=2024)
    monkeypatch.setattr(painel, "conectar", lambda config: conexao)
    monkeypatch.setattr(painel, "carregar_configuracao", lambda: configuracao)
    monkeypatch.setattr(cli, "carregar_configuracao", lambda: configuracao)
    monkeypatch.setattr(painel, "get_plotlyjs", lambda: "/* biblioteca de gráficos */")
    monkeypatch.chdir(tmp_path)
    return conexao, tmp_path / painel.DESTINO


def exportado(destino):
    html = destino.read_text(encoding="utf-8")
    return html, json.loads(re.search(r'id="dados-painel">(.*?)</script>', html, re.S).group(1))


def rodar_node(programa, entrada):
    node = shutil.which("node")
    if node is None:
        if os.environ.get("CI"):
            pytest.fail("Node é obrigatório no CI para os testes de JavaScript do painel", pytrace=False)
        pytest.skip("Node necessário apenas para conferir o JavaScript do painel")
    resultado = subprocess.run([node, "-e", painel.CALCULOS + programa], input=json.dumps(entrada),
                               text=True, capture_output=True, check=True, encoding="utf-8")
    return json.loads(resultado.stdout)


def executar_js(chamada, dados, filtro):
    return rodar_node(f"""
        const entrada = JSON.parse(require('fs').readFileSync(0, 'utf8'));
        console.log(JSON.stringify(EduInfra.{chamada}(entrada.dados, entrada.filtro)));
    """, {"dados": dados, "filtro": filtro})


def test_cli_exporta_so_tabelas_agregadas_da_gold(ambiente):
    _, destino = ambiente
    assert cli.main(["gerar-painel"]) == 0
    html, dados = exportado(destino)
    assert dados["cobertura"]["n_identificadas_no_censo"] == 20
    assert dados["ufs"] == ["DF"]
    assert {c["item_codigo"] for c in dados["comparacoes"]} == {"biblioteca", "internet", "parque_infantil"}
    assert "ESCOLA SIGILOSA" not in html and "ALTA 2" in html
    assert "enem" not in dados
    assert "95,2%" in html and 'src="https://' not in html


def test_numero_decimal_da_gold_vira_numero_no_json(ambiente):
    conexao, _ = ambiente
    dados = painel.ler_dados(conexao, 2024)
    biblioteca = next(c for c in dados["comparacoes"] if c["item_codigo"] == "biblioteca")
    assert biblioteca["diferenca_ajustada"] == 12.5 and isinstance(biblioteca["diferenca_ajustada"], float)


@pytest.mark.parametrize("defeito", ["tabela_ausente", "duas_referencias", "cobertura_ausente"])
def test_gold_incompleta_falha_antes_de_exportar(ambiente, defeito):
    conexao, destino = ambiente
    if defeito == "tabela_ausente":
        conexao.execute("drop table pg.gold.perfil_alto_baixo_desempenho")
    elif defeito == "duas_referencias":
        conexao.execute("""insert into pg.gold.escola_desempenho_infra (co_entidade, ano, data_referencia_infraestrutura, no_entidade)
            values (99, 2024, date '2024-10-01', 'OUTRA')""")
    else:
        conexao.execute("delete from pg.gold.cobertura_enem")
    with pytest.raises(RuntimeError):
        cli.main(["gerar-painel"])
    assert not destino.exists()


def test_conclusoes_usam_o_perfil_e_trazem_o_que_nao_quer_dizer(ambiente):
    conexao, _ = ambiente
    dados = painel.ler_dados(conexao, 2024)
    conclusoes = executar_js("conclusoes", dados, {})
    assert [c.get("rotulo") for c in conclusoes] == ["Onde olhar primeiro", None, None, None]
    assert conclusoes[0]["texto"] == ("No Brasil, em todas as redes, os itens que mais separam as escolas de maior e de menor "
                                      "desempenho são biblioteca.")
    assert conclusoes[1]["texto"] == ("No Brasil, em todas as redes, comparando escolas da mesma rede, estado e localização, "
                                      "60,5% das escolas de maior desempenho têm biblioteca, contra 40,0% das de menor desempenho.")
    assert "Não quer dizer" in conclusoes[1]["ressalva"]
    assert conclusoes[2]["texto"] == ("No Brasil, em todas as redes, comparando escolas da mesma rede e do mesmo estado, "
                                      "85,0% das escolas de maior desempenho ficam em área urbana, contra 70,0% das de menor desempenho.")
    assert not any("acesso à internet" in c["texto"] and "%" in c["texto"] for c in conclusoes)
    assert not any("ficam em DF" in c["texto"] for c in conclusoes)
    assert conclusoes[3]["texto"] == ("No Brasil, em todas as redes, comparando escolas da mesma rede, estado e localização, "
                                      "a maior diferença de nota a favor de quem tem o item aparece em biblioteca (12,5 pontos, margem de 3,0).")


def test_item_que_so_lidera_sem_o_ajuste_nao_vira_conclusao(ambiente):
    conexao, _ = ambiente
    dados = painel.ler_dados(conexao, 2024)
    bruta = max((c for c in dados["comparacoes"] if c["diferenca"] is not None), key=lambda c: c["diferenca"])
    assert bruta["item_codigo"] == "parque_infantil"
    assert not any("parque infantil" in c["texto"] for c in executar_js("conclusoes", dados, {}))
    assert executar_js("recorte", dados, {})["comparacoes"][0]["item_codigo"] == "biblioteca"


def test_conclusao_lista_as_maiores_diferencas_claras(ambiente):
    conexao, _ = ambiente
    conexao.execute("""update pg.gold.comparacao_com_sem_item
        set diferenca_ajustada = 11.0, margem_ajustada = 2.0, diferenca_clara = true where item_codigo = 'parque_infantil'""")
    conclusoes = executar_js("conclusoes", painel.ler_dados(conexao, 2024), {})
    assert conclusoes[3]["texto"].endswith(
        "as maiores diferenças de nota a favor de quem tem o item aparecem em biblioteca (12,5 pontos, margem de 3,0) e "
        "parque infantil (11,0 pontos, margem de 2,0).")


@pytest.mark.parametrize(("clara", "rotulo"), [(True, "Biblioteca"), (False, "Biblioteca *")])
def test_grafico_marca_a_diferenca_que_cabe_na_margem(clara, rotulo):
    assert executar_js("marcar", "Biblioteca", {"diferenca_clara": clara}) == rotulo


def test_limites_citados_no_painel_sao_os_do_dbt():
    projeto = yaml.safe_load((RAIZ / "transformacao" / "dbt_project.yml").read_text(encoding="utf-8"))
    assert (painel.MINIMO_ESCOLAS, painel.COBERTURA_MINIMA_PCT) == (
        projeto["vars"]["minimo_escolas"], projeto["vars"]["cobertura_minima_pct"])


def test_recorte_sem_escolas_suficientes_diz_isso_em_vez_de_mostrar_numero(ambiente):
    conexao, _ = ambiente
    dados = painel.ler_dados(conexao, 2024)
    conclusoes = executar_js("conclusoes", dados, {"uf": "DF", "rede": "estadual"})
    assert len(conclusoes) == 1 and "pelo menos 10 escolas" in conclusoes[0]["texto"]


def test_recorte_escolhe_linhas_sem_recalcular_media(ambiente):
    conexao, _ = ambiente
    dados = painel.ler_dados(conexao, 2024)
    brasil = executar_js("recorte", dados, {})
    assert brasil["geral"]["media"] == 510.5 and brasil["censo"] == 21
    assert [c["item_codigo"] for c in brasil["comparacoes"]][0] == "biblioteca"
    distrito = executar_js("recorte", dados, {"uf": "DF", "rede": "estadual"})
    assert distrito["geral"]["media"] is None and distrito["comparacoes"] == []


def test_json_nao_permite_que_nome_da_fonte_execute_script(ambiente):
    conexao, _ = ambiente
    ataque = '</script><script>alert("xss")</script>'
    conexao.execute("update pg.gold.dim_item set descricao = ? where item_codigo = 'biblioteca'", [ataque])
    html = painel.renderizar_html(painel.ler_dados(conexao, 2024))
    assert ataque not in html
    serializado = re.search(r'id="dados-painel">(.*?)</script>', html, re.S).group(1)
    assert ataque in [item[1] for item in json.loads(serializado)["itens"]]


def test_hachura_das_barras_de_menor_desempenho_mantem_a_cor_de_fundo(ambiente):
    conexao, _ = ambiente
    html = painel.renderizar_html(painel.ler_dados(conexao, 2024))
    hachura = re.search(r"marker: \{color: COR_BAIXO, pattern: \{(.*?)\}\}", html).group(1)
    assert "fillmode: 'overlay'" in hachura


def test_recorte_com_estado_nao_mostra_as_frases_do_perfil_nacional(ambiente):
    conexao, _ = ambiente
    conexao.execute("""insert into pg.gold.desempenho_por_recorte values
        (2024, 'DF', 'todas', 'media_geral', 12, 12, 505.0, 3.0)""")
    conexao.execute("""insert into pg.gold.comparacao_com_sem_item values
        (2024, 'DF', 'todas', 'biblioteca', 'media_geral', 560.0, 12, 540.0, 11, 20.0, 10.0, 3.0, 90.0, true)""")
    dados = painel.ler_dados(conexao, 2024)
    conclusoes = executar_js("conclusoes", dados, {"uf": "DF"})
    assert [c["texto"] for c in conclusoes] == [
        "Em DF, em todas as redes, comparando escolas da mesma rede, estado e localização, "
        "a maior diferença de nota a favor de quem tem o item aparece em biblioteca (10,0 pontos, margem de 3,0)."]
    assert not any(c["texto"].startswith("No Brasil") or c.get("rotulo") for c in conclusoes)


def test_estado_sem_comparacao_clara_diz_que_nao_ha_conclusao_em_vez_de_frase_nacional(ambiente):
    conexao, _ = ambiente
    conexao.execute("insert into pg.gold.desempenho_por_recorte values (2024, 'RR', 'federal', 'media_geral', 4, 4, null, null)")
    dados = painel.ler_dados(conexao, 2024)
    conclusoes = executar_js("conclusoes", dados, {"uf": "RR", "rede": "federal"})
    assert len(conclusoes) == 1 and "não permite uma conclusão" in conclusoes[0]["texto"]
    assert "No Brasil" not in conclusoes[0]["texto"]
    # Com UF ativa, escolher todas as redes não leva ao resultado nacional: só o Brasil leva.
    assert conclusoes[0]["ressalva"] == "Escolha Brasil para ver o resultado nacional."


def test_brasil_sem_comparacao_clara_mantem_a_ressalva_de_escolher_todas_as_redes(ambiente):
    conexao, _ = ambiente
    dados = painel.ler_dados(conexao, 2024)
    conclusoes = executar_js("conclusoes", dados, {"uf": "BR", "rede": "federal"})
    assert len(conclusoes) == 1 and "não permite uma conclusão" in conclusoes[0]["texto"]
    assert conclusoes[0]["ressalva"] == "Escolha Brasil ou todas as redes para ver o resultado nacional."


def test_rede_sem_estado_continua_com_as_frases_do_perfil_nacional(ambiente):
    conexao, _ = ambiente
    conexao.execute("update pg.gold.perfil_alto_baixo_desempenho set rede = 'estadual' where rede = 'todas' and area = 'media_geral'")
    dados = painel.ler_dados(conexao, 2024)
    conclusoes = executar_js("conclusoes", dados, {"rede": "estadual"})
    assert conclusoes[0]["rotulo"] == "Onde olhar primeiro"
    assert len(conclusoes) > 1
    assert all(c["texto"].startswith("No Brasil, na rede estadual") for c in conclusoes)
    assert not any("não permite uma conclusão" in c["texto"] for c in conclusoes)


def test_brasil_continua_com_as_frases_do_perfil_nacional(ambiente):
    conexao, _ = ambiente
    dados = painel.ler_dados(conexao, 2024)
    assert [c.get("rotulo") for c in executar_js("conclusoes", dados, {})] == ["Onde olhar primeiro", None, None, None]


def test_glossario_explica_que_ha_escolas_encontradas_sem_media_geral(ambiente):
    conexao, _ = ambiente
    html = painel.renderizar_html(painel.ler_dados(conexao, 2024))
    glossario = re.search(r"<dt>Escolas com nota</dt><dd>(.*?)</dd>", html, re.S).group(1)
    assert "não têm média geral calculada" in glossario and "pode ser menor que o de escolas encontradas" in glossario


def test_perfil_segue_a_area_da_nota_escolhida(ambiente):
    conexao, _ = ambiente
    dados = painel.ler_dados(conexao, 2024)
    matematica = executar_js("recorte", dados, {"area": "media_mt"})
    assert [(p["caracteristica"], p["diferenca_ajustada_pp"]) for p in matematica["perfil"]] == [("biblioteca", -25.0)]
    conclusoes = executar_js("conclusoes", dados, {"area": "media_mt"})
    assert not any("têm biblioteca" in c["texto"] for c in conclusoes)


def test_lista_traz_as_faixas_em_ordem_e_suprime_faixa_pequena(ambiente):
    conexao, _ = ambiente
    dados = painel.ler_dados(conexao, 2024)
    escolas = executar_js("escolas", dados, {})
    assert [e["nome"] for e in escolas["alto"]][:2] == ["ALTA 2", "ALTA 3"]
    assert [e["nome"] for e in escolas["baixo"]][:2] == ["BAIXA 21", "BAIXA 20"]
    assert "ESCOLA SIGILOSA" not in {e["nome"] for e in escolas["alto"] + escolas["baixo"]}
    assert executar_js("escolas", dados, {"rede": "federal"}) == {"alto": [], "baixo": []}
    conexao.execute("delete from pg.gold.escola_desempenho_infra where no_entidade = 'BAIXA 21'")
    menos_de_dez = executar_js("escolas", painel.ler_dados(conexao, 2024), {})
    assert menos_de_dez["baixo"] == [] and len(menos_de_dez["alto"]) == 10


def test_csv_abre_na_planilha_em_portugues_sem_executar_formula(ambiente):
    conexao, _ = ambiente
    conexao.execute("""update pg.gold.escola_desempenho_infra set no_entidade = '=HYPERLINK("x")' where co_entidade = 2""")
    arquivo = executar_js("csv", painel.ler_dados(conexao, 2024), {})
    linhas = arquivo.split("\r\n")
    assert linhas[0] == '\ufeff"escola";"municipio";"uf";"rede";"faixa";"media_geral";"itens_existentes"'
    assert len(linhas) == 21
    assert linhas[1] == '"\'=HYPERLINK(""x"")";"Brasília";"DF";"estadual";"maior desempenho";"698,0";"Biblioteca"'


def test_logo_aparece_no_topo_no_rodape_e_na_aba(ambiente):
    conexao, _ = ambiente
    html = painel.renderizar_html(painel.ler_dados(conexao, 2024))
    topo = re.search(r'<div class="marca">(.*?)</div>', html, re.S).group(1)
    rodape = re.search(r'<footer class="rodape">(.*?)</footer>', html, re.S).group(1)
    assert topo == painel.logo("horizontal") and rodape.startswith(painel.logo("simbolo"))
    icone = re.search(r'<link rel="icon" type="image/svg\+xml" href="data:image/svg\+xml;base64,([^"]+)">', html).group(1)
    assert base64.b64decode(icone).decode("utf-8") == painel.logo("icone")


def test_rodape_mostra_a_versao_de_cada_metrica_ativa(ambiente):
    _, destino = ambiente
    assert cli.main(["gerar-painel"]) == 0
    html, dados = exportado(destino)
    versoes = {nome: str(definicao["versao"]) for nome, definicao in semantica.carregar_definicoes().items()}
    assert versoes and dados["versoes_metricas"] == versoes
    rodape = re.search(r'id="versoes-metricas">(.*?)</span>', html, re.S).group(1)
    assert rodape.startswith("Métricas: ")
    for nome, versao in versoes.items():
        assert f"{nome} v{versao}" in rodape


def test_rodape_sem_catalogo_diz_que_nao_ha_versao_em_vez_de_inventar(ambiente):
    conexao, _ = ambiente
    dados = painel.ler_dados(conexao, 2024) | {"versoes_metricas": {}}
    assert "Métricas: catálogo indisponível" in painel.renderizar_html(dados)


def test_minimo_do_painel_e_o_da_definicao_da_metrica():
    minimo = int(semantica.carregar_definicoes()["media_enem_escolas"]["supressao"]["minimo"])
    assert painel.MINIMO_ESCOLAS == minimo



# Assistente: o modelo devolve só a consulta e os filtros; os números da resposta saem dos dados embutidos.
SAIDA_VAZIA = {"decisao": "responder", "consulta": None, "ano": None, "uf": None, "rede": None, "area": None,
               "item": None, "situacao": None, "medida": None, "ordem": None, "mensagem": ""}


def responder_js(dados, **saida):
    return rodar_node("""
        const entrada = JSON.parse(require('fs').readFileSync(0, 'utf8'));
        console.log(JSON.stringify(EduInfra.responder(entrada.dados, entrada.saida, 'modelo de teste')));
    """, {"dados": dados, "saida": {**SAIDA_VAZIA, **saida}})


@pytest.fixture
def dados_do_painel(ambiente):
    _, destino = ambiente
    assert cli.main(["gerar-painel"]) == 0
    return exportado(destino)[1]






def test_assistente_responde_a_media_com_fonte_e_recorte(dados_do_painel):
    resposta = responder_js(dados_do_painel, consulta="media")
    assert resposta["tipo"] == "resposta"
    assert "510,5 pontos, com 20 escolas com nota, desvio padrão de 5,9" in resposta["texto"]
    assert "Recorte: ano 2024, Brasil, todas as redes, Média geral." in resposta["texto"]
    assert "Fonte: gold.desempenho_por_recorte" in resposta["texto"] and "Interpretado por: modelo de teste." in resposta["texto"]


def test_assistente_explica_a_media_suprimida(dados_do_painel):
    resposta = responder_js(dados_do_painel, consulta="media", uf="DF", rede="estadual")
    assert "não é publicada" in resposta["texto"] and "4 escolas com nota, menos que o mínimo de 10" in resposta["texto"]


def test_assistente_compara_com_e_sem_item_com_a_diferenca_ajustada(dados_do_painel):
    texto = responder_js(dados_do_painel, consulta="diferenca_com_sem_item", item="biblioteca")["texto"]
    assert "com biblioteca: 552,5 pontos (12 escolas)" in texto and "sem biblioteca: 452,5 pontos (11 escolas)" in texto
    assert "Diferença sem ajuste: +100,0 pontos." in texto
    assert "+12,5 pontos, com margem de erro de 3,0. A diferença passa da margem." in texto
    assert "não indica causa" in texto


def test_assistente_pede_o_item_quando_a_consulta_exige(dados_do_painel):
    for consulta in ("diferenca_com_sem_item", "situacao_do_item"):
        assert responder_js(dados_do_painel, consulta=consulta)["tipo"] == "esclarecimento"


def test_assistente_conta_escolas_por_situacao_do_item(dados_do_painel):
    texto = responder_js(dados_do_painel, consulta="situacao_do_item", item="biblioteca", situacao="existente")["texto"]
    assert texto.startswith("71,4% das escolas (15) têm biblioteca.")
    assert "- não têm o item: 28,6% (6 escolas)" in texto and "Fonte: gold.infra_por_uf" in texto


def test_assistente_lista_os_itens_que_separam_as_faixas_so_no_brasil(dados_do_painel):
    texto = responder_js(dados_do_painel, consulta="perfil_das_faixas")["texto"]
    assert "- Biblioteca: 60,5% das de maior desempenho contra 40,0% das de menor" in texto
    assert "Parque infantil" not in texto
    assert responder_js(dados_do_painel, consulta="perfil_das_faixas", uf="DF")["tipo"] == "recusa"


def test_assistente_ordena_estados_pelo_percentual_com_o_item(dados_do_painel):
    texto = responder_js(dados_do_painel, consulta="ranking_de_estados", medida="pct_com_item", item="biblioteca")["texto"]
    assert "1. DF: 100,0% (10 escolas)" in texto
    # A linha de UF "NI" (não informada) da Gold não entra no ranking: só as UFs da lista.
    assert not re.search(r"^\d+\. NI:", texto, re.M) and "2. " not in texto
    assert "Recorte: ano 2024, todos os estados, todas as redes, item biblioteca." in texto


@pytest.mark.parametrize(("saida", "filtros"), [
    ({"consulta": "media", "item": "biblioteca"}, "item de infraestrutura"),
    ({"consulta": "cobertura", "uf": "DF"}, "estado"),
    ({"consulta": "cobertura", "rede": "estadual", "area": "media_mt"}, "rede e área do ENEM"),
    ({"consulta": "situacao_do_item", "item": "biblioteca", "area": "media_mt"}, "área do ENEM"),
    ({"consulta": "ranking_de_estados", "uf": "DF"}, "estado"),
    ({"consulta": "ranking_de_estados", "medida": "media", "item": "biblioteca"}, "item de infraestrutura"),
    ({"consulta": "ranking_de_estados", "medida": "pct_com_item", "item": "biblioteca", "area": "media_mt"}, "área do ENEM"),
    ({"consulta": "diferenca_com_sem_item", "item": "biblioteca", "ordem": "maior"}, "ordem"),
])
def test_assistente_recusa_filtro_que_a_consulta_nao_aplica(dados_do_painel, saida, filtros):
    resposta = responder_js(dados_do_painel, **saida)
    assert resposta["tipo"] == "recusa"
    assert resposta["texto"].startswith(f"O painel não cruza esta consulta com {filtros};")
    assert "Recorte:" not in resposta["texto"]


def test_assistente_aceita_valores_neutros_em_qualquer_consulta(dados_do_painel):
    # Brasil, todas as redes e média geral querem dizer "a pergunta não cita" e não contam como filtro.
    resposta = responder_js(dados_do_painel, consulta="cobertura", uf="BR", rede="todas", area="media_geral")
    assert resposta["tipo"] == "resposta"


def test_assistente_nomeia_todas_as_situacoes_da_gold(ambiente):
    conexao, destino = ambiente
    conexao.execute("""insert into pg.gold.infra_por_uf values
        (2024, 'BR', 'todas', 'biblioteca', 'em_obra', 2, 1.0), (2024, 'BR', 'todas', 'biblioteca', 'inutilizavel', 1, 0.5),
        (2024, 'BR', 'todas', 'biblioteca', 'desativado_temporariamente', 1, 0.5)""")
    assert cli.main(["gerar-painel"]) == 0
    dados = exportado(destino)[1]
    texto = responder_js(dados, consulta="situacao_do_item", item="biblioteca", situacao="em_obra")["texto"]
    assert texto.startswith("1,0% das escolas (2) têm biblioteca em obra.")
    linhas = [linha for linha in texto.splitlines() if linha.startswith("- ")]
    assert linhas == ["- têm o item: 71,4% (15 escolas)", "- não têm o item: 28,6% (6 escolas)",
                      "- têm o item em obra: 1,0% (2 escolas)", "- têm o item inutilizável: 0,5% (1 escolas)",
                      "- em outra situação (desativado temporariamente): 0,5% (1 escolas)"]


def test_assistente_responde_a_cobertura(dados_do_painel):
    texto = responder_js(dados_do_painel, consulta="cobertura")["texto"]
    assert texto.startswith("95,2% das escolas do ENEM 2024 foram encontradas no Censo (20 de 21).")


def test_assistente_recusa_outro_ano_e_valor_fora_das_listas(dados_do_painel):
    assert "só os dados de 2024" in responder_js(dados_do_painel, consulta="media", ano=2023)["texto"]
    assert responder_js(dados_do_painel, consulta="media", uf="XX")["texto"].startswith("Não consegui ligar")
    assert responder_js(dados_do_painel, consulta="sql")["texto"].startswith("Não consegui ligar")


def test_mensagem_do_modelo_com_numero_e_descartada(dados_do_painel):
    com_numero = responder_js(dados_do_painel, decisao="recusar", mensagem="A média é 700 pontos.")
    assert com_numero["tipo"] == "recusa" and "700" not in com_numero["texto"]
    assert com_numero["texto"].startswith("A pergunta está fora do que o painel responde.")
    sem_numero = responder_js(dados_do_painel, decisao="esclarecer", mensagem="Qual rede: estadual ou municipal?")
    assert sem_numero == {"tipo": "esclarecimento", "texto": "Qual rede: estadual ou municipal?"}


def test_assistente_abre_o_painel_sem_pedir_chave(ambiente):
    _, destino = ambiente
    assert cli.main(["gerar-painel"]) == 0
    html, dados = exportado(destino)
    corpo = html[html.index("<body>"):]
    assert corpo.index('id="assistente"') < corpo.index("<h1>") < corpo.index('class="filtros"')
    assert "chave" not in corpo[corpo.index('id="assistente"'):corpo.index("<h1>")].lower()
    assert re.search(r'<input type="text" id="pergunta"[^>]*maxlength="400"[^>]*disabled', corpo)
    assert re.search(r'id="assistente-indisponivel" hidden', corpo)
    assert corpo.index('id="painel-calculos"') < corpo.index('id="painel-assistente"')
    # Sem URL_ASSISTENTE na geração, o bloco se desliga.
    assert dados["assistente_url"] is None


def test_url_do_assistente_vem_da_geracao(ambiente, monkeypatch):
    _, destino = ambiente
    monkeypatch.setenv("URL_ASSISTENTE", "https://eduinfra-assistente.exemplo.workers.dev/perguntar")
    assert cli.main(["gerar-painel"]) == 0
    assert exportado(destino)[1]["assistente_url"] == "https://eduinfra-assistente.exemplo.workers.dev/perguntar"


@pytest.mark.parametrize("url", ["http://exemplo.com/perguntar", "javascript:alert(1)", "https://a.dev/\"><script>"])
def test_url_do_assistente_insegura_e_recusada(monkeypatch, url):
    monkeypatch.setenv("URL_ASSISTENTE", url)
    with pytest.raises(RuntimeError):
        painel.url_do_assistente()


def test_url_local_do_assistente_e_aceita_para_teste(monkeypatch):
    monkeypatch.setenv("URL_ASSISTENTE", "http://localhost:8787/perguntar")
    assert painel.url_do_assistente() == "http://localhost:8787/perguntar"


def test_script_do_assistente_so_chama_o_proxy_e_nao_tem_chave():
    script = painel.ASSISTENTE
    assert "fetch(URL_ASSISTENTE" in script and "const URL_ASSISTENTE = dados.assistente_url;" in script
    assert not re.search(r"https?://", script)
    assert "EduInfra.responder(dados, corpo.saida" in script
    for proibido in ("innerHTML", "localStorage", "sessionStorage", "document.cookie", "x-api-key", "x-goog-api-key", "anthropic", "generativelanguage"):
        assert proibido not in script


# Roda o script do assistente da página com um DOM mínimo e um fetch simulado; cada cenário envia o formulário uma vez.
PAGINA_DO_ASSISTENTE = """
const entrada = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const elementos = {};
const el = id => elementos[id] ||= {id, value: '', textContent: '', hidden: id.includes('indisponivel') || id === 'resposta-assistente',
    disabled: true, dataset: {}, ouvintes: {}, addEventListener(tipo, f) { this.ouvintes[tipo] = f; }, focus() {},
    querySelectorAll() { return [el('pergunta'), el('enviar-pergunta')]; }};
globalThis.document = {getElementById: el};
const dados = entrada.dados;
const chamadas = [];
let cenario = null;
globalThis.fetch = async (url, opcoes) => {
    chamadas.push({url, metodo: opcoes.method, headers: opcoes.headers, corpo: JSON.parse(opcoes.body)});
    if (cenario.lancar) { const erro = new Error('falha'); erro.name = cenario.lancar; throw erro; }
    return new Response(typeof cenario.corpo === 'string' ? cenario.corpo : JSON.stringify(cenario.corpo), {status: cenario.status});
};
const estado = () => ({tipo: el('resposta-assistente').dataset.tipo || null, texto: el('texto-assistente').textContent,
    visivel: !el('resposta-assistente').hidden, habilitado: !el('pergunta').disabled && !el('enviar-pergunta').disabled,
    indisponivel: !el('assistente-indisponivel').hidden});
""" + painel.ASSISTENTE + """
(async () => {
    const inicio = estado();
    const resultados = [];
    for (const c of entrada.cenarios) {
        cenario = c;
        const antes = chamadas.length;
        el('pergunta').value = c.pergunta;
        await el('form-pergunta').ouvintes.submit({preventDefault() {}});
        resultados.push(Object.assign(estado(), {chamadas: chamadas.slice(antes)}));
    }
    console.log(JSON.stringify({inicio, resultados, ouvinte: Boolean(el('form-pergunta').ouvintes.submit)}));
})();
"""

SAIDA_BIBLIOTECA = {**SAIDA_VAZIA, "consulta": "diferenca_com_sem_item", "item": "biblioteca"}


def pagina_do_assistente(dados, cenarios, url="https://eduinfra-assistente.exemplo.workers.dev/perguntar"):
    return rodar_node(PAGINA_DO_ASSISTENTE, {"dados": {**dados, "assistente_url": url}, "cenarios": cenarios})


def test_pagina_sem_url_desliga_o_assistente_e_nao_chama_nada(dados_do_painel):
    resultado = pagina_do_assistente(dados_do_painel, [], url=None)
    assert resultado["inicio"]["indisponivel"] and not resultado["inicio"]["habilitado"]
    assert not resultado["ouvinte"]


def test_pagina_manda_so_pergunta_e_ano_e_responde_com_os_dados_embutidos(dados_do_painel):
    resultado = pagina_do_assistente(dados_do_painel, [
        {"pergunta": "  Diferença com e sem biblioteca?  ", "status": 200,
         "corpo": {"saida": SAIDA_BIBLIOTECA, "modelo": "gemini-3.8-flash"}}])
    assert resultado["inicio"]["habilitado"] and not resultado["inicio"]["indisponivel"]
    [final] = resultado["resultados"]
    [chamada] = final["chamadas"]
    assert chamada["url"] == "https://eduinfra-assistente.exemplo.workers.dev/perguntar" and chamada["metodo"] == "POST"
    assert chamada["corpo"] == {"pergunta": "Diferença com e sem biblioteca?", "ano": 2024}
    assert chamada["headers"] == {"content-type": "application/json"}
    assert final["tipo"] == "resposta" and final["visivel"] and final["habilitado"]
    # Os números vêm de EduInfra.responder, com os dados da página.
    assert "com biblioteca: 552,5 pontos (12 escolas)" in final["texto"]
    assert "Interpretado por: modelo gemini-3.8-flash." in final["texto"]


def test_pagina_corta_a_pergunta_longa_e_ignora_pergunta_vazia(dados_do_painel):
    resultado = pagina_do_assistente(dados_do_painel, [
        {"pergunta": "   ", "status": 200, "corpo": {}},
        {"pergunta": "a" * 500, "status": 200, "corpo": {"saida": SAIDA_BIBLIOTECA, "modelo": "m"}}])
    vazia, longa = resultado["resultados"]
    assert vazia["chamadas"] == [] and not vazia["visivel"]
    assert len(longa["chamadas"][0]["corpo"]["pergunta"]) == 400


@pytest.mark.parametrize(("cenario", "texto"), [
    ({"status": 429, "corpo": {"erro": "Muitas perguntas seguidas; espere um minuto e tente de novo."}},
     "Muitas perguntas seguidas; espere um minuto e tente de novo."),
    ({"status": 503, "corpo": {"erro": "A chave do Gemini no servidor do assistente foi recusada; avise quem mantém o painel."}},
     "A chave do Gemini no servidor do assistente foi recusada; avise quem mantém o painel."),
    ({"status": 401, "corpo": "<html>não autorizado</html>"}, "O assistente respondeu 401."),
    ({"lancar": "TypeError"}, "Sem conexão com o assistente."),
    ({"lancar": "AbortError"}, "O assistente não respondeu a tempo; tente de novo."),
])
def test_pagina_mostra_o_erro_e_libera_o_formulario(dados_do_painel, cenario, texto):
    [final] = pagina_do_assistente(dados_do_painel, [{"pergunta": "Qual a média?", **cenario}])["resultados"]
    assert final["tipo"] == "erro" and final["texto"] == texto
    assert final["visivel"] and final["habilitado"]


def test_pagina_com_saida_vazia_do_modelo_recusa_sem_numero(dados_do_painel):
    [final] = pagina_do_assistente(dados_do_painel, [{"pergunta": "Qual a média?", "status": 200,
                                                      "corpo": {"saida": None, "modelo": "m"}}])["resultados"]
    assert final["tipo"] == "recusa" and final["texto"].startswith("Não consegui ligar a pergunta")


def test_resposta_do_assistente_fica_numa_regiao_anunciada_desde_o_inicio(ambiente):
    _, destino = ambiente
    assert cli.main(["gerar-painel"]) == 0
    html = destino.read_text(encoding="utf-8")
    # Uma região aria-live que nasce escondida pode não anunciar a primeira resposta; o invólucro fica sempre presente.
    assert re.search(r'<div id="anuncio-assistente" aria-live="polite"><div class="resposta-assistente" id="resposta-assistente" hidden>', html)
    assert 'type=password' not in html
