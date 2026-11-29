"""Catálogo da Gold: todo modelo publicado tem descrição e todo consumidor está declarado (issue #88)."""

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


def _exposures() -> dict[str, dict]:
    return {exposure["name"]: exposure for documento in _documentos() for exposure in documento.get("exposures", [])}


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
    for nome, exposure in _exposures().items():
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
    assert lidas == _refs(_exposures()["painel_analitico"])


def _lidas_pela_camada_semantica() -> tuple[set[str], set[tuple[str, str]]]:
    """O campo fonte das métricas ativas e as tabelas citadas no SQL de metricas/sql."""
    citadas = set()
    for definicao in sorted(METRICAS.glob("*.yml")):
        metrica = yaml.safe_load(definicao.read_text(encoding="utf-8"))
        if metrica.get("status") == "ativa":
            citadas |= set(metrica.get("fonte") or [])
    for consulta in sorted((METRICAS / "sql").glob("*.sql")):
        citadas |= set(re.findall(r"\b(?:gold|entrada_transformacao)\.\w+", consulta.read_text(encoding="utf-8")))
    refs = {nome.split(".", 1)[1] for nome in citadas if nome.startswith("gold.")}
    sources = {("analitico", nome.split(".", 1)[1]) for nome in citadas if nome.startswith("entrada_transformacao.")}
    return refs, sources


def test_camada_semantica_le_so_o_declarado_no_exposure():
    refs, sources = _lidas_pela_camada_semantica()
    assert refs, "nenhuma tabela da Gold encontrada nas métricas ativas"
    assert (refs, sources) == _dependencias(_exposures()["camada_semantica"])
