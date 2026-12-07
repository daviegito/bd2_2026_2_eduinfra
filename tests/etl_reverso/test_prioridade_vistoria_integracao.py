import os
from dataclasses import dataclass

import psycopg
import pytest

from eduinfra.etl_reverso import fila_vistoria

pytestmark = pytest.mark.integracao

ANO = 2024
ESQUEMA = "gold_teste_prioridade"
MUNICIPIOS = {"DF": 5300108, "SP": 3550308}
ALUNOS_ESCOLA_GRANDE = 100
ALUNOS_ESCOLA_PEQUENA = 4


@dataclass(frozen=True)
class Escola:
    co_entidade: int
    media_geral: float
    alunos: int
    uf: str = "DF"
    rede: str = "estadual"
    lab_ciencias: str = "inexistente"
    vistoria_ha_dias: int | None = None


def grandes_e_pequenas() -> list[Escola]:
    grandes = [Escola(i, media, ALUNOS_ESCOLA_GRANDE) for i, media in enumerate([470, 471, 472, 473, 474, 526, 527, 528, 529, 530], 1)]
    pequenas = [Escola(i, media, ALUNOS_ESCOLA_PEQUENA) for i, media in enumerate([440, 441, 442, 443, 444, 556, 557, 558, 559, 560], 11)]
    return grandes + pequenas


@pytest.fixture
def conexao():
    dsn = os.environ.get("DATABASE_URL_ADMIN") or os.environ.get("DATABASE_URL")
    if not dsn:
        pytest.skip("DATABASE_URL_ADMIN não definida")
    with psycopg.connect(dsn, connect_timeout=5) as conexao:
        conexao.execute(f"create schema {ESQUEMA}")
        conexao.execute(f"""
            create table {ESQUEMA}.fato_desempenho_escola_ano (
                co_entidade bigint, ano int, media_geral numeric, n_participantes_com_todas_as_notas int);
            create table {ESQUEMA}.dim_escola (co_entidade bigint, co_municipio bigint, rede text, ano_censo_referencia int);
            create table {ESQUEMA}.dim_municipio (co_municipio bigint, sg_uf text);
            create table {ESQUEMA}.dim_escola_infraestrutura (co_entidade bigint, is_current boolean, itens jsonb);
            create table {ESQUEMA}.fato_vistoria_item (co_entidade bigint, origem text, ocorrido_em timestamptz)
        """)
        conexao.cursor().executemany(f"insert into {ESQUEMA}.dim_municipio values (%s, %s)",
                                     [(codigo, uf) for uf, codigo in MUNICIPIOS.items()])
        yield conexao
        conexao.rollback()


def carregar(conexao, escolas: list[Escola]) -> None:
    for e in escolas:
        conexao.execute(f"insert into {ESQUEMA}.fato_desempenho_escola_ano values (%s, %s, %s, %s)",
                        (e.co_entidade, ANO, e.media_geral, e.alunos))
        conexao.execute(f"insert into {ESQUEMA}.dim_escola values (%s, %s, %s, %s)",
                        (e.co_entidade, MUNICIPIOS[e.uf], e.rede, ANO))
        conexao.execute(f"insert into {ESQUEMA}.dim_escola_infraestrutura values (%s, true, jsonb_build_object('lab_ciencias', %s::text))",
                        (e.co_entidade, e.lab_ciencias))
        if e.vistoria_ha_dias is not None:
            conexao.execute(f"insert into {ESQUEMA}.fato_vistoria_item values (%s, 'vistoria_presencial', now() - make_interval(days => %s))",
                            (e.co_entidade, e.vistoria_ha_dias))


def fila(conexao) -> list[tuple[str, int]]:
    definicao = fila_vistoria.carregar_definicao()
    formula = (definicao["formula"]
               .replace("{{ minimo }}", str(definicao["supressao"]["minimo"]))
               .replace("gold.", f"{ESQUEMA}."))
    return conexao.execute(
        f"with parametros as (select {ANO} as ano) select sg_uf, co_entidade from ({formula}) r order by sg_uf, posicao_na_uf"
    ).fetchall()


def test_escola_pequena_com_nota_baixa_nao_passa_na_frente_de_escola_grande(conexao):
    carregar(conexao, grandes_e_pequenas())

    assert fila(conexao) == [("DF", 1), ("DF", 2), ("DF", 3), ("DF", 4)]


def test_mantem_fora_quem_tem_laboratorio_ou_vistoria_presencial_no_ultimo_ano(conexao):
    escolas = grandes_e_pequenas()
    escolas[0] = Escola(1, 470, ALUNOS_ESCOLA_GRANDE, lab_ciencias="existente")
    escolas[1] = Escola(2, 471, ALUNOS_ESCOLA_GRANDE, vistoria_ha_dias=30)
    escolas[2] = Escola(3, 472, ALUNOS_ESCOLA_GRANDE, vistoria_ha_dias=400)
    carregar(conexao, escolas)

    assert fila(conexao) == [("DF", 3), ("DF", 4)]


def test_grupo_com_menos_escolas_que_o_minimo_nao_entra(conexao):
    poucas_em_sp = [Escola(100 + i, 400 + i, ALUNOS_ESCOLA_GRANDE, uf="SP") for i in range(5)]
    carregar(conexao, grandes_e_pequenas() + poucas_em_sp)

    assert [uf for uf, _ in fila(conexao)] == ["DF"] * 4


def test_sem_variacao_no_numero_de_alunos_vale_a_ordem_da_media_bruta(conexao):
    mesmo_tamanho = [Escola(i, 500 + 10 * ((i * 7) % 20), 30) for i in range(1, 21)]
    carregar(conexao, mesmo_tamanho)

    esperadas = [e.co_entidade for e in sorted(mesmo_tamanho, key=lambda e: e.media_geral)[:4]]
    assert [co for _, co in fila(conexao)] == esperadas
