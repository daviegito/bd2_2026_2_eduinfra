"""Catálogo da Gold: todo modelo publicado tem descrição e todo consumidor está declarado (issue #88)."""

import json
import os
import re
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[2]
MODELOS = RAIZ / "transformacao" / "models"
MARTS = MODELOS / "marts"
PAINEL = RAIZ / "src" / "eduinfra" / "consumo" / "painel.py"
METRICAS = RAIZ / "metricas"

# As três colunas do painel rastreadas até a fonte pública em docs/linhagem.md.
COLUNAS_RASTREADAS = {
    "escola_desempenho_infra": ("rede", "media_geral", "lab_ciencias"),
    "fato_desempenho_escola_ano": ("media_geral",),
    "dim_escola": ("rede",),
}


def _documentos():
    return [yaml.safe_load(arquivo.read_text(encoding="utf-8")) or {} for arquivo in MODELOS.rglob("*.yml")]


def _modelos_declarados() -> dict[str, dict]:
    return {modelo["name"]: modelo for documento in _documentos() for modelo in documento.get("models", [])}


def _exposures() -> list[dict]:
    return [exposure for documento in _documentos() for exposure in documento.get("exposures", [])]


def _modos(exposure: dict) -> set[bool]:
    """Em quais valores de var('com_enem') o exposure fica ligado."""
    ligado = str((exposure.get("config") or {}).get("enabled", True)).replace(" ", "")
    if ligado == "{{var('com_enem',false)}}":
        return {True}
    if ligado == "{{notvar('com_enem',false)}}":
        return {False}
    assert ligado == "True", f"{exposure['name']}: enabled não reconhecido pelo teste: {ligado!r}"
    return {True, False}


def _exposure(nome: str, com_enem: bool = True) -> dict:
    ligados = [exposure for exposure in _exposures() if exposure["name"] == nome and com_enem in _modos(exposure)]
    assert len(ligados) == 1, f"{nome}: esperado um exposure ligado com com_enem={com_enem}, há {len(ligados)}"
    return ligados[0]


def _sources_declaradas() -> set[tuple[str, str]]:
    return {
        (fonte["name"], tabela["name"])
        for documento in _documentos()
        for fonte in documento.get("sources", [])
        for tabela in fonte.get("tables", [])
    }


# ref('modelo'), ref("modelo"), ref('pacote', 'modelo') e source('fonte', 'tabela'), com aspas simples ou duplas.
DEPENDENCIA = re.compile(r"""\s*(ref|source)\(\s*(['"])(\w+)\2\s*(?:,\s*(['"])(\w+)\4\s*)?\)\s*""")


def _dependencias(exposure: dict) -> tuple[set[str], set[tuple[str, str]]]:
    """Separa os modelos e as fontes de um exposure; falha em sintaxe que o teste não entende."""
    refs, sources = set(), set()
    for dependencia in exposure.get("depends_on") or []:
        achado = DEPENDENCIA.fullmatch(dependencia)
        assert achado, f"{exposure['name']}: dependência em sintaxe não suportada pelo teste: {dependencia!r}"
        tipo, _, primeiro, _, segundo = achado.groups()
        if tipo == "source":
            assert segundo, f"{exposure['name']}: source exige fonte e tabela: {dependencia!r}"
            sources.add((primeiro, segundo))
        else:
            refs.add(segundo or primeiro)
    return refs, sources


def _refs(exposure: dict) -> set[str]:
    return _dependencias(exposure)[0]


@pytest.mark.parametrize("modelo", sorted(arquivo.stem for arquivo in MARTS.rglob("*.sql")))
def test_modelo_da_gold_tem_descricao(modelo):
    declarados = _modelos_declarados()
    assert modelo in declarados, f"{modelo} não está em nenhum .yml de transformacao/models"
    assert (declarados[modelo].get("description") or "").strip(), f"{modelo} está sem descrição"


def test_colunas_rastreadas_na_linhagem_tem_descricao():
    declarados = _modelos_declarados()
    for modelo, colunas in COLUNAS_RASTREADAS.items():
        descritas = {
            coluna["name"] for coluna in declarados[modelo].get("columns", []) if (coluna.get("description") or "").strip()
        }
        assert set(colunas) <= descritas, f"{modelo}: sem descrição em {sorted(set(colunas) - descritas)}"


def test_exposures_apontam_para_modelos_e_fontes_existentes():
    declarados, fontes = set(_modelos_declarados()), _sources_declaradas()
    for exposure in _exposures():
        nome = exposure["name"]
        assert exposure.get("owner"), f"{nome} está sem dono"
        assert (exposure.get("description") or "").strip(), f"{nome} está sem descrição"
        assert exposure.get("depends_on"), f"{nome} não declara dependências"
        refs, sources = _dependencias(exposure)
        assert refs <= declarados, f"{nome} depende de modelo inexistente: {sorted(refs - declarados)}"
        assert sources <= fontes, f"{nome} depende de fonte inexistente: {sorted(sources - fontes)}"


def test_leitura_das_dependencias_de_um_exposure():
    exposure = {
        "name": "exemplo",
        "depends_on": ["ref('a')", 'ref("b")', "ref('pacote', 'c')", "source('analitico', 'censo_escola')"],
    }
    assert _dependencias(exposure) == ({"a", "b", "c"}, {("analitico", "censo_escola")})
    for invalida in ("metric('m')", "ref(a)", "source('analitico')"):
        with pytest.raises(AssertionError):
            _dependencias({"name": "exemplo", "depends_on": [invalida]})


def test_painel_le_so_tabelas_declaradas_no_exposure():
    lidas = set(re.findall(r"pg\.gold\.(\w+)", PAINEL.read_text(encoding="utf-8")))
    assert lidas, "nenhuma leitura da Gold encontrada no painel"
    assert lidas == _refs(_exposure("painel_analitico"))


# O que a camada semântica publica em cada modo (src/eduinfra/semantica._publicar_bases): sem o ENEM, as views
# vêm dos arquivos *_sem_enem.sql e só pct_escolas_por_situacao_do_item fica no catálogo.
SQL_DA_SEMANTICA = {
    True: ("base_analise.sql", "base_cobertura.sql", "validar_filtros.sql"),
    False: ("base_analise_sem_enem.sql", "base_cobertura_sem_enem.sql", "validar_filtros.sql"),
}
# Espelha semantica.publicar: sem o ENEM, só esta métrica é publicada.
PUBLICADAS_SEM_ENEM = {"pct_escolas_por_situacao_do_item"}


def _tabelas(citadas: set[str]) -> tuple[set[str], set[tuple[str, str]]]:
    refs = {nome.split(".", 1)[1] for nome in citadas if nome.startswith("gold.")}
    sources = {("analitico", nome.split(".", 1)[1]) for nome in citadas if nome.startswith("entrada_transformacao.")}
    return refs, sources


def _formulas_publicadas(com_enem: bool) -> list[str]:
    """Fórmulas das métricas ativas publicadas no modo; sem o ENEM, a publicação mantém só uma delas."""
    formulas = []
    for definicao in sorted(METRICAS.glob("*.yml")):
        metrica = yaml.safe_load(definicao.read_text(encoding="utf-8"))
        if metrica.get("status") == "ativa" and (com_enem or metrica["nome"] in PUBLICADAS_SEM_ENEM):
            formulas.append(metrica["formula"])
    return formulas


def _lidas_pela_camada_semantica(com_enem: bool) -> tuple[set[str], set[tuple[str, str]]]:
    consultas = [(METRICAS / "sql" / arquivo).read_text(encoding="utf-8") for arquivo in SQL_DA_SEMANTICA[com_enem]]
    # Uma fórmula também pode ler a Gold direto, como perfil_alto_baixo_desempenho.
    citadas = set()
    for consulta in consultas + _formulas_publicadas(com_enem):
        citadas |= set(re.findall(r"\b(?:gold|entrada_transformacao)\.\w+", consulta))
    return _tabelas(citadas)


@pytest.mark.parametrize("com_enem", [True, False], ids=["com_enem", "sem_enem"])
def test_camada_semantica_le_so_o_declarado_no_exposure(com_enem):
    refs, sources = _lidas_pela_camada_semantica(com_enem)
    assert refs, "nenhuma tabela da Gold encontrada no SQL da camada semântica"
    assert (refs, sources) == _dependencias(_exposure("camada_semantica", com_enem))


def test_fonte_declarada_nas_metricas_ativas_esta_no_exposure():
    declaradas = set()
    for definicao in sorted(METRICAS.glob("*.yml")):
        metrica = yaml.safe_load(definicao.read_text(encoding="utf-8"))
        if metrica.get("status") == "ativa":
            declaradas |= set(metrica.get("fonte") or [])
    refs, sources = _tabelas(declaradas)
    exposure_refs, exposure_sources = _dependencias(_exposure("camada_semantica", com_enem=True))
    assert refs <= exposure_refs and sources <= exposure_sources


@pytest.mark.parametrize("com_enem", [True, False], ids=["com_enem", "sem_enem"])
def test_catalogo_gerado_pelo_dbt_registra_a_camada_semantica(com_enem, tmp_path, monkeypatch):
    # Precisa do grupo transformacao; roda no passo de testes do workflow de documentação.
    dbt = pytest.importorskip("dbt.cli.main", reason="exige o dbt (uv run --group transformacao)")
    monkeypatch.setenv("POSTGRES_USER", os.environ.get("POSTGRES_USER", "catalogo"))
    monkeypatch.setenv("POSTGRES_PASSWORD", os.environ.get("POSTGRES_PASSWORD", "catalogo"))
    monkeypatch.setenv("DBT_LOG_PATH", str(tmp_path / "logs"))
    resultado = dbt.dbtRunner().invoke([
        "parse", "--project-dir", str(MODELOS.parent), "--profiles-dir", str(MODELOS.parent),
        "--target-path", str(tmp_path / "target"), "--vars", json.dumps({"com_enem": com_enem}), "--quiet",
    ])
    assert resultado.success, resultado.exception
    manifesto = json.loads((tmp_path / "target" / "manifest.json").read_text(encoding="utf-8"))
    exposure = manifesto["exposures"]["exposure.eduinfra_gold.camada_semantica"]
    refs, sources = _lidas_pela_camada_semantica(com_enem)
    esperados = {f"model.eduinfra_gold.{nome}" for nome in refs} | {
        f"source.eduinfra_gold.{fonte}.{tabela}" for fonte, tabela in sources
    }
    assert set(exposure["depends_on"]["nodes"]) == esperados


def _consumidos() -> set[str]:
    return {nome for exposure in _exposures() for nome in _dependencias(exposure)[0]}


@pytest.mark.parametrize("modelo", sorted(_consumidos()))
def test_modelo_consumido_tem_dono_e_colunas_descritas_com_tipo(modelo):
    declarado = _modelos_declarados()[modelo]
    meta = ((declarado.get("config") or {}).get("meta") or {})
    assert meta.get("dono"), f"{modelo} está sem config.meta.dono"
    sem_tipo = [
        coluna["name"] for coluna in declarado.get("columns", [])
        if (coluna.get("description") or "").strip() and not coluna.get("data_type")
    ]
    assert not sem_tipo, f"{modelo}: colunas descritas sem data_type: {sem_tipo}"


def test_colunas_que_o_painel_seleciona_estao_descritas():
    codigo = PAINEL.read_text(encoding="utf-8")
    declarados = _modelos_declarados()
    faltando = []
    # Só listas explícitas de colunas; "select * exclude (...)" não entra.
    for lista, modelo in re.findall(r"select\s+(?:distinct\s+)?([\w\s,]+?)\s+from\s+pg\.gold\.(\w+)", codigo, re.I):
        descritas = {c["name"] for c in declarados[modelo].get("columns", []) if (c.get("description") or "").strip()}
        faltando += [f"{modelo}.{coluna.strip()}" for coluna in lista.split(",") if coluna.strip() not in descritas]
    assert not faltando, f"colunas lidas pelo painel sem descrição: {faltando}"
