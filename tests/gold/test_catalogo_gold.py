"""Catálogo da Gold: todo modelo publicado tem descrição e todo consumidor está declarado (issue #88)."""

import re
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

RAIZ = Path(__file__).resolve().parents[2]
MODELOS = RAIZ / "transformacao" / "models"
MARTS = MODELOS / "marts"
PAINEL = RAIZ / "src" / "eduinfra" / "consumo" / "painel.py"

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


def _refs(exposure: dict) -> set[str]:
    return {re.fullmatch(r"ref\('(\w+)'\)", dependencia).group(1) for dependencia in exposure["depends_on"]}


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


def test_exposures_apontam_para_modelos_existentes():
    declarados = _modelos_declarados()
    for nome, exposure in _exposures().items():
        assert exposure.get("owner"), f"{nome} está sem dono"
        assert (exposure.get("description") or "").strip(), f"{nome} está sem descrição"
        assert _refs(exposure) <= set(declarados), f"{nome} depende de modelo inexistente"


def test_painel_le_so_tabelas_declaradas_no_exposure():
    lidas = set(re.findall(r"pg\.gold\.(\w+)", PAINEL.read_text(encoding="utf-8")))
    assert lidas, "nenhuma leitura da Gold encontrada no painel"
    assert lidas == _refs(_exposures()["painel_analitico"])
