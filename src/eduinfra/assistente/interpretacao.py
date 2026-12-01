"""O que um interpretador devolve e a conferência dessa saída contra o catálogo, antes de qualquer consulta."""

from dataclasses import dataclass, field, replace

from eduinfra.assistente import vocabulario

# Filtros que a camada semântica aceita, em ordem estável para exibir.
FILTROS = ("ano", "uf", "municipio", "rede", "localizacao", "area", "item", "situacao")


@dataclass(frozen=True)
class Pedido:
    """Pergunta entendida: uma métrica do catálogo e os filtros dela."""

    metrica: str
    filtros: dict = field(default_factory=dict)
    # Nome escrito pela pessoa; vira código IBGE pela gold.dim_municipio antes da consulta.
    municipio_nome: str | None = None
    # A métrica de percentual devolve todas as situações; esta é a que a pergunta citou.
    situacao_destacada: str | None = None
    origem: str = "regras"


@dataclass(frozen=True)
class Recusa:
    motivo: str
    origem: str = "regras"


@dataclass(frozen=True)
class Esclarecimento:
    pergunta: str
    origem: str = "regras"


@dataclass(frozen=True)
class NaoEntendida:
    """As regras não cobrem a pergunta inteira; `termos` são as palavras que sobraram."""

    termos: tuple[str, ...] = ()


def conferir(pedido: Pedido, definicoes: dict[str, dict]) -> Pedido | Recusa | Esclarecimento:
    """Aplica as regras do catálogo que não dependem do banco. O servidor confere de novo na consulta."""
    if pedido.metrica not in definicoes:
        return Recusa(f"A métrica '{pedido.metrica}' não está entre as métricas ativas do catálogo.", pedido.origem)
    definicao = definicoes[pedido.metrica]
    interface = definicao["interface"]
    aceitos = set(interface["parametros"])
    filtros = {chave: valor for chave, valor in pedido.filtros.items() if valor is not None}

    desconhecidos = set(filtros) - set(FILTROS)
    if desconhecidos:
        return Recusa(f"Filtro fora do catálogo: {', '.join(sorted(desconhecidos))}.", pedido.origem)
    erro = _valor_invalido(filtros)
    if erro:
        return Recusa(erro, pedido.origem)

    destacada = pedido.situacao_destacada
    if "situacao" in filtros and "situacao" not in aceitos:
        destacada = filtros.pop("situacao")

    if "ano" not in filtros:
        return Esclarecimento("De qual ano? O catálogo não tem ano implícito; diga, por exemplo, 2024.", pedido.origem)

    fora = set(filtros) - aceitos
    if pedido.municipio_nome and "municipio" not in aceitos:
        fora.add("municipio")
    if fora:
        return Recusa(
            f"A métrica {pedido.metrica} não aceita o recorte por {', '.join(sorted(fora))}. "
            f"Filtros aceitos: {', '.join(interface['parametros'])}.",
            pedido.origem,
        )
    if interface["item_obrigatorio"] and "item" not in filtros:
        return Esclarecimento(f"Sobre qual item de infraestrutura? Opções: {', '.join(vocabulario.ITENS)}.", pedido.origem)
    if pedido.metrica == "media_enem_escolas" and ("item" in filtros) != ("situacao" in filtros):
        if "item" in filtros:
            item = vocabulario.ITENS[filtros["item"]].lower()
            return Esclarecimento(f"Escolas com ou sem {item}?", pedido.origem)
        return Esclarecimento("A situação vale para qual item de infraestrutura?", pedido.origem)

    return replace(pedido, filtros=filtros, situacao_destacada=destacada)


def _valor_invalido(filtros: dict) -> str | None:
    ano = filtros.get("ano")
    if ano is not None and (isinstance(ano, bool) or not isinstance(ano, int) or not 1 <= ano <= 9999):
        return f"Ano inválido: {ano}."
    dominios = {
        "uf": vocabulario.UFS, "rede": set(vocabulario.REDES.values()),
        "localizacao": set(vocabulario.LOCALIZACOES.values()), "area": vocabulario.AREAS,
        "item": vocabulario.ITENS, "situacao": vocabulario.SITUACOES,
    }
    for chave, dominio in dominios.items():
        if chave in filtros and filtros[chave] not in dominio:
            return f"Valor fora do catálogo para {chave}: {filtros[chave]}."
    municipio = filtros.get("municipio")
    if municipio is not None and (isinstance(municipio, bool) or not isinstance(municipio, int)):
        return f"Código de município inválido: {municipio}."
    return None
