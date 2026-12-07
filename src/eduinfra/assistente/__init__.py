"""Assistente em linguagem natural sobre o catálogo de métricas (issue #92).

A pergunta vira uma métrica ativa do catálogo e os filtros dela, primeiro pelas regras e, se elas não
cobrirem a pergunta e houver credencial, pelo modelo. O valor sai de `semantica.consultar` e o texto da
resposta é montado aqui, com a definição e a versão da métrica. Nada fora do catálogo é respondido.
"""

from dataclasses import asdict, dataclass, field, replace

import psycopg

from eduinfra import semantica
from eduinfra.assistente import regras, vocabulario
from eduinfra.assistente.interpretacao import Esclarecimento, NaoEntendida, Pedido, Recusa, conferir
from eduinfra.assistente.modelo import ModeloIndisponivel

TAMANHO_MAXIMO = 400

EXEMPLOS = (
    "Exemplos do que o assistente responde:\n"
    "- Qual a média do ENEM das escolas do DF em 2024?\n"
    "- Qual a diferença de nota entre escolas com e sem biblioteca em 2024?\n"
    "- Qual o percentual de escolas por situação da internet em SP em 2024?\n"
    "- Qual a cobertura da junção ENEM e Censo em 2024?\n"
    "- O que diferencia as escolas de alto e baixo desempenho no ENEM 2024?"
)


def definicoes_do_assistente() -> dict[str, dict]:
    return {nome: d for nome, d in semantica.carregar_definicoes().items() if nome != "prioridade_vistoria"}


@dataclass(frozen=True)
class Resposta:
    tipo: str  # "resposta", "recusa", "esclarecimento" ou "erro"
    texto: str
    origem: str
    metrica: str | None = None
    versao: str | None = None
    filtros: dict = field(default_factory=dict)
    dados: list | None = None

    def como_dict(self) -> dict:
        return asdict(self)


def perguntar(pergunta: str, dsn: str, modelo=None, consultar=semantica.consultar,
              buscar_municipios=None, definicoes: dict | None = None) -> Resposta:
    """Responde uma pergunta pelo catálogo. `modelo` é opcional: sem ele, só as regras interpretam."""
    definicoes = definicoes or definicoes_do_assistente()
    pergunta = (pergunta or "").strip()
    if not pergunta:
        return Resposta("recusa", "Pergunta vazia.\n\n" + EXEMPLOS, "regras")
    if len(pergunta) > TAMANHO_MAXIMO:
        return Resposta("recusa", f"A pergunta passa de {TAMANHO_MAXIMO} caracteres; faça uma pergunta por vez.", "regras")

    interpretado = regras.interpretar(pergunta)
    if isinstance(interpretado, NaoEntendida):
        if modelo is None:
            return Resposta("recusa", _sem_regra(interpretado), "regras")
        try:
            interpretado = modelo.interpretar(pergunta)
        except ModeloIndisponivel as erro:
            return Resposta("erro", f"As regras não cobrem a pergunta e o modelo está indisponível: {erro}.", modelo.origem)
        if isinstance(interpretado, NaoEntendida):
            return Resposta("recusa", "Não consegui ligar a pergunta a uma métrica do catálogo.\n\n" + EXEMPLOS, modelo.origem)

    if not isinstance(interpretado, Pedido):
        return _sem_consulta(interpretado)
    pedido = conferir(interpretado, definicoes)
    if isinstance(pedido, Pedido) and pedido.municipio_nome:
        pedido = _resolver_municipio(pedido, dsn, buscar_municipios or municipios_da_gold)
    if isinstance(pedido, Resposta):
        return pedido
    if not isinstance(pedido, Pedido):
        return _sem_consulta(pedido)

    try:
        resultado = consultar(dsn, pedido.metrica, pedido.filtros)
    except (ValueError, RuntimeError, psycopg.Error) as erro:
        mensagem = (erro.diag.message_primary if isinstance(erro, psycopg.Error) else None) or str(erro)
        return Resposta("erro", f"A camada semântica não respondeu: {mensagem}", pedido.origem,
                        pedido.metrica, filtros=pedido.filtros)
    texto = formatar(pedido, resultado, definicoes[pedido.metrica])
    return Resposta("resposta", texto, pedido.origem, pedido.metrica, resultado["versao"], pedido.filtros, resultado["dados"])


def municipios_da_gold(dsn: str) -> list[tuple[int, str, str]]:
    with psycopg.connect(dsn) as conexao:
        return conexao.execute("select co_municipio, no_municipio, sg_uf from gold.dim_municipio").fetchall()


def _chave(nome: str) -> str:
    return " ".join(regras.sem_acento(nome).lower().replace("-", " ").split())


def _resolver_municipio(pedido: Pedido, dsn: str, buscar) -> Pedido | Recusa | Esclarecimento | Resposta:
    try:
        municipios = buscar(dsn)
    except psycopg.Error:
        return Resposta("erro", "Não consegui consultar os nomes de municípios na Gold; "
                                "pergunte pelo código IBGE (por exemplo, 'município 5300108').", pedido.origem)
    uf = pedido.filtros.get("uf")
    achados = [(codigo, nome, sigla) for codigo, nome, sigla in municipios
               if _chave(nome) == _chave(pedido.municipio_nome) and (uf is None or sigla == uf)]
    if not achados:
        return Recusa(f"Não encontrei o município '{pedido.municipio_nome}'"
                      + (f" na UF {uf}" if uf else "") + " na Gold.", pedido.origem)
    if len(achados) > 1:
        opcoes = ", ".join(f"{nome}/{sigla}" for _, nome, sigla in sorted(achados, key=lambda m: m[2]))
        return Esclarecimento(f"Há mais de um município com esse nome: {opcoes}. De qual UF?", pedido.origem)
    codigo, nome, _ = achados[0]
    return replace(pedido, filtros={**pedido.filtros, "municipio": codigo}, municipio_nome=nome)


def _sem_consulta(resultado: Recusa | Esclarecimento) -> Resposta:
    if isinstance(resultado, Esclarecimento):
        return Resposta("esclarecimento", resultado.pergunta, resultado.origem)
    return Resposta("recusa", resultado.motivo, resultado.origem)


def _sem_regra(nao_entendida: NaoEntendida) -> str:
    inicio = (f"Não reconheci no vocabulário do catálogo: {', '.join(nao_entendida.termos)}. "
              if nao_entendida.termos else "Não reconheci a pergunta no catálogo. ")
    return (inicio + "Sem a credencial do modelo, o assistente entende só perguntas com os termos do catálogo; "
            "município, por exemplo, vai pelo código IBGE.\n\n" + EXEMPLOS)


def _numero(valor, casas: int = 1) -> str:
    texto = f"{float(valor):,.{casas}f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def _inteiro(valor) -> str:
    return f"{int(valor):,}".replace(",", ".")


def descrever_recorte(pedido: Pedido) -> str:
    f = pedido.filtros
    partes = [f"ano {f['ano']}"]
    if "municipio" in f:
        partes.append(f"município {pedido.municipio_nome + ' ' if pedido.municipio_nome else ''}({f['municipio']})")
    partes.append(f"UF {f['uf']}" if "uf" in f else ("" if "municipio" in f else "Brasil"))
    if "rede" in f:
        partes.append(f"rede {f['rede']}")
    if "localizacao" in f:
        partes.append(f"localização {f['localizacao']}")
    if "area" in f:
        partes.append(f"área {vocabulario.AREAS[f['area']]}")
    if "item" in f:
        partes.append(f"item {vocabulario.ITENS[f['item']].lower()}"
                      + (f" ({f['situacao']})" if "situacao" in f else ""))
    return ", ".join(p for p in partes if p)


def formatar(pedido: Pedido, resultado: dict, definicao: dict) -> str:
    corpo = {
        "media_enem_escolas": _corpo_media,
        "diferenca_media_com_sem_item": _corpo_diferenca,
        "pct_escolas_por_situacao_do_item": _corpo_percentual,
        "cobertura_enem_censo": _corpo_cobertura,
        "perfil_alto_baixo_desempenho": _corpo_perfil,
    }[pedido.metrica](pedido, resultado["dados"])
    linhas = [corpo, "", f"Recorte: {descrever_recorte(pedido)}.",
              f"Métrica: {definicao['nome']} v{resultado['versao']} — {definicao['titulo']}. {definicao['descricao']}"]
    if int(definicao["supressao"]["minimo"]) > 0:
        linhas.append(f"Supressão: {definicao['supressao']['regra']}.")
    if pedido.metrica in ("media_enem_escolas", "diferenca_media_com_sem_item", "perfil_alto_baixo_desempenho"):
        linhas.append("Associação observada: não indica causa e não controla o nível socioeconômico (INSE).")
    linhas.append(f"Interpretado por: {pedido.origem}.")
    return "\n".join(linhas)


def _area(pedido: Pedido) -> str:
    return vocabulario.AREAS[pedido.filtros.get("area", "media_geral")]


def _corpo_media(pedido: Pedido, dados: list) -> str:
    if not dados:
        return "Sem valor para este recorte: nenhuma escola com nota ou menos de 10, e a média é suprimida."
    linha = dados[0]
    desvio = f", desvio padrão {_numero(linha['desvio_padrao'])}" if linha.get("desvio_padrao") is not None else ""
    return (f"Média das escolas no ENEM ({_area(pedido)}): {_numero(linha['media'])} pontos, "
            f"com {_inteiro(linha['n_escolas'])} escolas{desvio}.")


def _corpo_diferenca(pedido: Pedido, dados: list) -> str:
    item = vocabulario.ITENS[pedido.filtros["item"]].lower()
    if not dados:
        return f"Nenhuma escola com nota declarou ter ou não ter {item} neste recorte."
    linha = dados[0]
    if not linha["n_com"] or not linha["n_sem"]:
        return _sem_os_dois_lados(linha, item)
    return "\n".join([_diferenca_ajustada(pedido, linha, item), _diferenca_do_recorte(linha, item)])


def _sem_os_dois_lados(linha: dict, item: str) -> str:
    if linha["n_sem"]:
        lado = f"tem {item} ({_inteiro(linha['n_sem'])} não têm)"
    else:
        lado = f"está sem {item} ({_inteiro(linha['n_com'])} têm)"
    return f"Não há escolas dos dois lados para comparar: nenhuma escola com nota deste recorte {lado}."


def _diferenca_ajustada(pedido: Pedido, linha: dict, item: str) -> str:
    comparaveis = (f"{_inteiro(linha['n_escolas_comparaveis'])} escolas, "
                   f"{_numero(linha['pct_escolas_comparaveis'])}% do recorte")
    if linha["diferenca_ajustada"] is None:
        return (f"Sem comparação entre escolas parecidas: os grupos de mesma rede, estado e localização com "
                f"escolas suficientes dos dois lados reúnem {comparaveis}, abaixo do mínimo da métrica, "
                "e a diferença é suprimida.")
    diferenca = float(linha["diferenca_ajustada"])
    texto = (f"Comparando escolas da mesma rede, estado e localização, as que têm {item} têm média "
             f"{_numero(abs(diferenca))} pontos {'maior' if diferenca >= 0 else 'menor'} ({_area(pedido)}) "
             f"que as que não têm, com margem de erro de {_numero(linha['margem_ajustada'])} pontos "
             f"({comparaveis}).")
    if not linha["diferenca_clara"]:
        texto += " A diferença cabe na margem de erro, então não dá para dizer que ela existe."
    return texto


def _diferenca_do_recorte(linha: dict, item: str) -> str:
    if linha["diferenca"] is None:
        return (f"Sem o ajuste, a média simples fica suprimida, porque um dos lados tem menos escolas que o mínimo "
                f"({_inteiro(linha['n_com'])} com {item} e {_inteiro(linha['n_sem'])} sem).")
    return (f"Sem o ajuste, misturando redes, estados e localizações: com {_numero(linha['media_com'])} "
            f"({_inteiro(linha['n_com'])} escolas), sem {_numero(linha['media_sem'])} "
            f"({_inteiro(linha['n_sem'])} escolas), diferença de {_numero(linha['diferenca'])} pontos.")


def _corpo_percentual(pedido: Pedido, dados: list) -> str:
    item = vocabulario.ITENS[pedido.filtros["item"]].lower()
    if not dados:
        return "Nenhuma escola neste recorte."
    linhas = []
    destaque = next((l for l in dados if l["situacao"] == pedido.situacao_destacada), None)
    if pedido.situacao_destacada:
        if destaque:
            linhas.append(f"{_numero(destaque['percentual'])}% das escolas ({_inteiro(destaque['n_escolas'])}): "
                          f"{vocabulario.SITUACOES[destaque['situacao']]} ({item}).")
        else:
            linhas.append(f"Nenhuma escola do recorte está na situação {pedido.situacao_destacada} ({item}).")
    linhas.append(f"Escolas por situação de {item}:")
    linhas.extend(f"- {l['situacao']}: {_numero(l['percentual'])}% ({_inteiro(l['n_escolas'])} escolas)" for l in dados)
    return "\n".join(linhas)


def _corpo_cobertura(pedido: Pedido, dados: list) -> str:
    linha = dados[0] if dados else {}
    if not linha or linha.get("percentual") is None:
        return f"Não há escolas do ENEM {pedido.filtros['ano']} na entrada da transformação."
    return (f"{_numero(linha['percentual'])}% das escolas do ENEM {pedido.filtros['ano']} foram encontradas no Censo "
            f"({_inteiro(linha['encontradas'])} de {_inteiro(linha['escolas_enem'])}); "
            f"{_inteiro(linha['nao_encontradas'])} não encontradas e {_inteiro(linha['mascaradas'])} "
            "com código mascarado pelo INEP.")


# O perfil tem dezenas de características (uma por UF); a resposta mostra as primeiras na ordem da métrica.
CARACTERISTICAS_NA_RESPOSTA = 5


def _corpo_perfil(pedido: Pedido, dados: list) -> str:
    if not dados:
        return ("Nenhuma característica tem 10 ou mais escolas informadas nas faixas alta e baixa deste recorte, "
                "então o perfil é suprimido.")
    rede = f"rede {pedido.filtros['rede']}" if "rede" in pedido.filtros else "todas as redes"
    linhas = [f"Escolas da faixa alta (quinto superior da nota) e da faixa baixa (quinto inferior) no ENEM "
              f"({_area(pedido)}), {rede}; as {min(len(dados), CARACTERISTICAS_NA_RESPOSTA)} primeiras de "
              f"{len(dados)} características, na ordem da diferença ajustada (as sem ajuste vêm no fim):"]
    for linha in dados[:CARACTERISTICAS_NA_RESPOSTA]:
        texto = (f"- {linha['descricao']}: {_numero(linha['pct_alto'])}% na faixa alta e "
                 f"{_numero(linha['pct_baixo'])}% na baixa")
        if linha.get("diferenca_ajustada_pp") is not None:
            texto += (f"; diferença ajustada de {_numero(linha['diferenca_ajustada_pp'])} pontos percentuais "
                      f"(margem {_numero(linha['margem_ajustada_pp'])})")
        linhas.append(texto + ".")
    return "\n".join(linhas)
