"""Interpretador determinístico: só entende a pergunta quando cada palavra dela tem papel conhecido.

Uma palavra que sobra (um município pelo nome, "mediana", "nordeste") devolve `NaoEntendida`, em vez de
uma resposta sobre um recorte maior do que o perguntado. Quem decide o que fazer com isso é o assistente:
passar ao modelo, se houver, ou recusar.
"""

import re
import unicodedata

from eduinfra.assistente import vocabulario
from eduinfra.assistente.interpretacao import Esclarecimento, NaoEntendida, Pedido, Recusa

# Palavras sem efeito no recorte. "nao" fica de fora de propósito: só tem sentido junto de um item.
NEUTRAS = frozenset("""
    qual quais quanto quantos quantas o a os as um uma de do da dos das em no na nos nas ao aos por pelo
    pela pelos pelas para com sem e ou entre que se tem possuem possui sao foi foram eh esta estao ha existe
    existem escolas escola alunos estudantes participantes nota notas media medias desempenho pontuacao
    enem prova provas rede redes ensino zona area areas ano edicao brasil pais nacional todo toda todos
    todas geral censo escolar me mostre mostra diga informe calcule calcula sobre valor situacao situacoes
    item itens infraestrutura x vs versus comparando comparar comparacao diferenca diferencas percentual
    porcentagem proporcao quantidade numero distribuicao cobertura juncao encontradas encontrada uf estado
    municipio cidade codigo ibge segundo considerando apenas somente so dado dados resultado resultados
""".split())

PALAVRAS_COBERTURA = {"cobertura", "juncao"}
PALAVRAS_DIFERENCA = {"diferenca", "diferencas", "comparacao", "comparar", "comparando", "versus", "vs"}
PALAVRAS_PERCENTUAL = {"percentual", "porcentagem", "proporcao", "quantas", "quantidade", "numero", "distribuicao", "situacao"}
PALAVRAS_MEDIA = {"media", "medias", "nota", "notas", "desempenho", "pontuacao", "enem"}
# Perfil das faixas: "alto" e "baixo" só valem juntos ("nota alta" sozinha continua sem papel), ou "perfil" junto
# de desempenho/rendimento ("perfil de infraestrutura" não é esta métrica). "Superior" e "inferior" só contam
# depois de "quinto", "quintil" ou "faixa", para não pegar "ensino superior".
PALAVRAS_ALTO = {"alto", "alta", "altos", "altas"}
PALAVRAS_BAIXO = {"baixo", "baixa", "baixos", "baixas"}
PALAVRAS_PERFIL = {"perfil", "perfis", "faixa", "faixas", "quinto", "quintos", "quintil", "quintis", "diferencia",
                   "diferenciam", "caracteristica", "caracteristicas", "mais", "menos", "rendimento"}
UM_RECORTE_POR_PERGUNTA = {"perfil_alto_baixo_desempenho": "O perfil", "diferenca_media_com_sem_item": "A diferença"}
AGRUPAMENTOS = {"uf","ufs", "estado", "estados", "municipio", "municipios", "cidade", "cidades", "regiao", "regioes", "escola", "escolas", "ano", "anos"}

RECUSA_PRIORIDADE = ("A prioridade de vistoria (prioridade_vistoria) é uma lista de escolas entregue ao sistema "
                     "de vistorias pelo ETL reverso; o assistente não a responde.")
RECUSA_CAUSA = ("O catálogo mostra associações observadas entre infraestrutura e nota, sem interpretação causal. "
                "Pergunte, por exemplo, a diferença de média entre escolas com e sem um item.")
RECUSA_INSE = "O INSE não está integrado ao catálogo; as comparações não controlam o nível socioeconômico."
RECUSA_ESCOLA = "O catálogo não tem métricas por escola nem rankings; as métricas são de grupos de escolas."
RECUSA_SQL = "O assistente não executa SQL nem lê tabelas: responde só pelas métricas publicadas do catálogo."


def sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))


class _Frase:
    def __init__(self, texto: str):
        self.texto = texto
        self.originais = re.findall(r"\w+", texto)
        self.tokens = [sem_acento(t.lower()) for t in self.originais]
        self.usados = [False] * len(self.tokens)

    def achar(self, termo: str) -> list[int]:
        partes = termo.split()
        n = len(partes)
        return [i for i in range(len(self.tokens) - n + 1) if self.tokens[i:i + n] == partes and self.livre(i, n)]

    def livre(self, inicio: int, n: int) -> bool:
        return 0 <= inicio and inicio + n <= len(self.tokens) and not any(self.usados[inicio:inicio + n])

    def consumir(self, inicio: int, n: int = 1) -> None:
        for i in range(inicio, inicio + n):
            self.usados[i] = True

    def em(self, i: int) -> str:
        return self.tokens[i] if 0 <= i < len(self.tokens) else ""

    def extrair(self, termos: dict[str, str]) -> list[tuple[int, int, str]]:
        """Consome os termos, do mais longo ao mais curto, e devolve (início, tamanho, valor)."""
        achados = []
        for termo in sorted(termos, key=lambda t: -len(t.split())):
            n = len(termo.split())
            for inicio in self.achar(termo):
                if self.livre(inicio, n):
                    self.consumir(inicio, n)
                    achados.append((inicio, n, termos[termo]))
        return sorted(achados)

    def sobras(self) -> tuple[str, ...]:
        return tuple(t for t, usado in zip(self.tokens, self.usados) if not usado and t not in NEUTRAS)


def interpretar(texto: str) -> Pedido | Recusa | Esclarecimento | NaoEntendida:
    frase = _Frase(texto)
    recusa = _recusa_explicita(frase)
    if recusa:
        return recusa

    filtros: dict = {}
    etapas = (_ano, _municipio, _item, _area, _rede, _localizacao, _uf)
    comparar = False
    for etapa in etapas:
        resultado = etapa(frase, filtros)
        if isinstance(resultado, Esclarecimento):
            return resultado
        comparar = comparar or resultado is True

    palavras = set(frase.tokens)
    if {"publica", "publicas"} & set(_tokens_livres(frase)):
        return Esclarecimento("Escolas públicas somam três redes, e o catálogo filtra uma por vez: "
                              "federal, estadual ou municipal?")

    palavras_do_perfil = _perfil(frase)
    metrica = _metrica(frase, palavras, filtros, comparar, palavras_do_perfil is not None)
    # Só consome alto/baixo/perfil quando o perfil é a métrica escolhida; senão, as palavras sobram e a
    # pergunta não é respondida por um recorte maior (ex.: cobertura "das escolas de alto e baixo desempenho").
    if metrica == "perfil_alto_baixo_desempenho":
        for i in palavras_do_perfil:
            frase.consumir(i)
    if metrica in UM_RECORTE_POR_PERGUNTA and _agrupa_por_rede_ou_area(frase):
        return Esclarecimento(f"{UM_RECORTE_POR_PERGUNTA[metrica]} responde uma rede e uma área por pergunta. "
                              "Qual rede (federal, estadual, municipal ou privada) e qual área? Sem rede, a resposta "
                              "junta todas as redes; sem área, usa a média geral.")
    if metrica is None:
        return NaoEntendida(frase.sobras())
    sobras = frase.sobras()
    if sobras:
        return NaoEntendida(sobras)

    if metrica == "diferenca_media_com_sem_item":
        situacao = filtros.pop("situacao", None)
        if situacao not in (None, "existente", "inexistente"):
            return Esclarecimento("A diferença compara escolas com o item (existente) e sem ele (inexistente); "
                                  "para outra situação, pergunte a média ou o percentual.")
    return Pedido(metrica, filtros)


def _tokens_livres(frase: _Frase) -> list[str]:
    return [t for t, usado in zip(frase.tokens, frase.usados) if not usado]


def _recusa_explicita(frase: _Frase) -> Recusa | None:
    palavras = set(frase.tokens)
    if {"prioridade", "prioridades", "priorizar", "prioritaria", "prioritarias"} & palavras or (
            {"vistoriar", "vistoriada", "vistoriadas"} & palavras and {"primeiro", "primeiras", "antes"} & palavras):
        return Recusa(RECUSA_PRIORIDADE)
    if {"sql", "select", "query", "tabela", "tabelas", "drop", "delete", "insert", "update"} & palavras:
        return Recusa(RECUSA_SQL)
    if frase.achar("por que") or {"porque", "causa", "causam", "causou", "efeito", "efeitos", "impacto",
                                   "impacta", "influencia", "influenciam"} & palavras:
        return Recusa(RECUSA_CAUSA)
    if {"inse", "socioeconomico", "socioeconomica", "renda"} & palavras:
        return Recusa(RECUSA_INSE)
    if {"ranking", "melhor", "melhores", "pior", "piores", "top"} & palavras or any(
            frase.achar(termo) for termo in ("quais escolas", "qual escola", "que escolas", "lista de escolas")):
        return Recusa(RECUSA_ESCOLA)
    for i, token in enumerate(frase.tokens):
        if token == "por" and frase.em(i + 1) in AGRUPAMENTOS:
            return Recusa(f"O catálogo devolve um recorte por pergunta e não agrupa por {frase.originais[i + 1]}. "
                          "Pergunte por um recorte, por exemplo 'no DF'.")
    return None


def _agrupa_por_rede_ou_area(frase: _Frase) -> bool:
    """"Por rede" e "por área" pedem um agrupamento. O perfil e a diferença devolvem um recorte só: responder
    sem avisar daria a linha "todas" no lugar do que foi pedido."""
    return any(token == "por" and frase.em(i + 1) in ("rede", "redes", "area", "areas", "prova", "provas", "disciplina")
               for i, token in enumerate(frase.tokens))


def _perfil(frase: _Frase) -> list[int] | None:
    """Pergunta sobre o que diferencia as escolas de desempenho alto e baixo: devolve as posições das palavras
    do perfil, sem consumi-las, ou None."""
    altos, baixos = set(PALAVRAS_ALTO), set(PALAVRAS_BAIXO)
    for i, token in enumerate(frase.tokens):
        if token in ("superior", "inferior") and frase.em(i - 1) in ("quinto", "quintos", "quintil", "quintis", "faixa", "faixas"):
            (altos if token == "superior" else baixos).add(token)
    palavras = set(_tokens_livres(frase))
    perfil_do_desempenho = {"perfil", "perfis"} & palavras and {"desempenho", "rendimento"} & palavras
    if not (perfil_do_desempenho or (altos & palavras and baixos & palavras)):
        return None
    return [i for i, token in enumerate(frase.tokens)
            if not frase.usados[i] and token in altos | baixos | PALAVRAS_PERFIL]


def _ano(frase: _Frase, filtros: dict):
    anos = set()
    for i, token in enumerate(frase.tokens):
        if re.fullmatch(r"(19|20)\d\d", token):
            anos.add(int(token))
            frase.consumir(i)
    if len(anos) > 1:
        return Esclarecimento("O catálogo responde um ano por pergunta. Qual ano?")
    if anos:
        filtros["ano"] = anos.pop()


def _municipio(frase: _Frase, filtros: dict):
    codigos = set()
    for i, token in enumerate(frase.tokens):
        if re.fullmatch(r"\d{7}", token) and {"municipio", "cidade", "ibge"} & set(frase.tokens[max(0, i - 3):i]):
            codigos.add(int(token))
            frase.consumir(i)
    if len(codigos) > 1:
        return Esclarecimento("O catálogo responde um município por pergunta. Qual deles?")
    if codigos:
        filtros["municipio"] = codigos.pop()


def _item(frase: _Frase, filtros: dict):
    """Item e a situação dita junto dele. Devolve True quando a pergunta compara com e sem o item."""
    achados = frase.extrair(vocabulario.TERMOS_ITEM)
    itens = {item for _, _, item in achados}
    if len(itens) > 1:
        return Esclarecimento("O catálogo trata um item por pergunta. Qual deles: "
                              + ", ".join(vocabulario.ITENS[i].lower() for i in sorted(itens)) + "?")
    if not itens:
        return None
    filtros["item"] = itens.pop()

    situacoes = set()
    comparar = False
    for inicio, n, _ in achados:
        if frase.tokens[max(0, inicio - 3):inicio] in (["com", "e", "sem"], ["com", "ou", "sem"]):
            frase.consumir(inicio - 3, 3)
            comparar = True
            continue
        # A situação dita depois do item vence o "com" de antes: "com quadra em obra" é em_obra.
        fim = inicio + n
        depois = None
        if frase.em(fim) == "em" and frase.em(fim + 1) in ("obra", "obras"):
            depois = ("em_obra", 2)
        elif frase.em(fim) in ("inutilizavel", "inutilizaveis", "inutilizada", "inutilizadas"):
            depois = ("inutilizavel", 1)
        elif frase.em(fim) == "nao" and frase.em(fim + 1) in ("informado", "informada"):
            depois = ("nao_informado", 2)
        if depois:
            situacoes.add(depois[0])
            frase.consumir(fim, depois[1])

        antes, antes2 = frase.em(inicio - 1), frase.em(inicio - 2)
        if antes in ("tem", "possuem", "possui") and antes2 == "nao" and frase.livre(inicio - 2, 2):
            situacoes.add("inexistente")
            frase.consumir(inicio - 2, 2)
        elif antes == "sem" and frase.livre(inicio - 1, 1):
            situacoes.add("inexistente")
            frase.consumir(inicio - 1)
        elif antes in ("com", "tem", "possuem", "possui") and frase.livre(inicio - 1, 1):
            if not depois:
                situacoes.add("existente")
            frase.consumir(inicio - 1)
    for termo, situacao in (("inexistente", "inexistente"), ("existente", "existente")):
        for inicio in frase.achar(termo):
            situacoes.add(situacao)
            frase.consumir(inicio)

    if situacoes == {"existente", "inexistente"}:
        return True
    if len(situacoes) > 1:
        return Esclarecimento("Qual situação do item: " + ", ".join(sorted(situacoes)) + "?")
    if situacoes:
        filtros["situacao"] = situacoes.pop()
    return comparar


def _area(frase: _Frase, filtros: dict):
    return _um_valor(frase, filtros, "area", vocabulario.TERMOS_AREA, "Uma área do ENEM por pergunta. Qual delas?")


def _rede(frase: _Frase, filtros: dict):
    return _um_valor(frase, filtros, "rede", vocabulario.REDES, "Uma rede por pergunta: federal, estadual, municipal ou privada?")


def _localizacao(frase: _Frase, filtros: dict):
    return _um_valor(frase, filtros, "localizacao", vocabulario.LOCALIZACOES, "Escolas urbanas ou rurais?")


def _uf(frase: _Frase, filtros: dict):
    ufs = {valor for _, _, valor in frase.extrair(vocabulario.NOMES_UF)}
    for i, original in enumerate(frase.originais):
        if frase.usados[i]:
            continue
        sigla = (original in vocabulario.UFS and original) or (
            frase.em(i - 1) == "uf" and original.upper() in vocabulario.UFS and original.upper())
        nome = vocabulario.NOME_UF_COM_ACENTO.get(original.lower())
        if sigla or nome:
            ufs.add(sigla or nome)
            frase.consumir(i)
    for termo, sigla in vocabulario.NOMES_UF_AMBIGUOS.items():
        for inicio in frase.achar(termo):
            if frase.em(inicio - 1) == "uf" or (frase.em(inicio - 2) == "estado" and frase.em(inicio - 1) in ("de", "do")):
                ufs.add(sigla)
                frase.consumir(inicio, len(termo.split()))
    if len(ufs) > 1:
        return Esclarecimento("O catálogo responde uma UF por pergunta. Qual delas: " + ", ".join(sorted(ufs)) + "?")
    if ufs:
        filtros["uf"] = ufs.pop()


def _um_valor(frase: _Frase, filtros: dict, chave: str, termos: dict[str, str], duvida: str):
    valores = {valor for _, _, valor in frase.extrair(termos)}
    if len(valores) > 1:
        return Esclarecimento(duvida)
    if valores:
        filtros[chave] = valores.pop()


def _metrica(frase: _Frase, palavras: set[str], filtros: dict, comparar: bool, perfil: bool) -> str | None:
    if PALAVRAS_COBERTURA & palavras or ({"encontradas", "encontrada"} & palavras and "censo" in palavras):
        return "cobertura_enem_censo"
    if perfil:
        return "perfil_alto_baixo_desempenho"
    if comparar or PALAVRAS_DIFERENCA & palavras:
        return "diferenca_media_com_sem_item"
    if PALAVRAS_PERCENTUAL & palavras or "%" in frase.texto:
        return "pct_escolas_por_situacao_do_item"
    if PALAVRAS_MEDIA & palavras or "area" in filtros:
        return "media_enem_escolas"
    return None
