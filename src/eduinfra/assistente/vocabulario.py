"""Termos em português que o assistente reconhece, com o valor que cada um tem no catálogo de métricas.

Os valores à direita são os aceitos por `metricas.validar_filtros`. O interpretador por regras procura
os termos da esquerda; o interpretador por modelo recebe os mesmos valores como enumeração fechada.
"""

UFS = (
    "AC", "AL", "AM", "AP", "BA", "CE", "DF", "ES", "GO", "MA", "MG", "MS", "MT", "PA", "PB", "PE", "PI",
    "PR", "RJ", "RN", "RO", "RR", "RS", "SC", "SE", "SP", "TO",
)

# Nome do estado, sem acento e em minúsculas. São Paulo e Rio de Janeiro também são municípios: sem a
# palavra "estado" antes, o nome fica ambíguo e as regras não o tratam como UF.
NOMES_UF = {
    "acre": "AC", "alagoas": "AL", "amazonas": "AM", "amapa": "AP", "bahia": "BA", "ceara": "CE",
    "distrito federal": "DF", "espirito santo": "ES", "goias": "GO", "maranhao": "MA",
    "minas gerais": "MG", "mato grosso do sul": "MS", "mato grosso": "MT", "paraiba": "PB",
    "pernambuco": "PE", "piaui": "PI", "parana": "PR", "rio grande do norte": "RN", "rondonia": "RO",
    "roraima": "RR", "rio grande do sul": "RS", "santa catarina": "SC", "sergipe": "SE",
    "tocantins": "TO",
}
# "para" sem acento é preposição; o estado só é reconhecido escrito "Pará" ou pela sigla.
NOME_UF_COM_ACENTO = {"pará": "PA"}
NOMES_UF_AMBIGUOS = {"sao paulo": "SP", "rio de janeiro": "RJ"}

REDES = {
    "federal": "federal", "federais": "federal",
    "estadual": "estadual", "estaduais": "estadual",
    "municipal": "municipal", "municipais": "municipal",
    "privada": "privada", "privadas": "privada", "particular": "privada", "particulares": "privada",
}

LOCALIZACOES = {"urbana": "urbana", "urbanas": "urbana", "rural": "rural", "rurais": "rural"}

AREAS = {
    "media_geral": "média geral das cinco notas",
    "media_cn": "Ciências da Natureza",
    "media_ch": "Ciências Humanas",
    "media_lc": "Linguagens e Códigos",
    "media_mt": "Matemática",
    "media_redacao": "Redação",
}
TERMOS_AREA = {
    "media geral": "media_geral", "nota geral": "media_geral",
    "ciencias da natureza": "media_cn", "natureza": "media_cn",
    "ciencias humanas": "media_ch", "humanas": "media_ch",
    "linguagens e codigos": "media_lc", "linguagens": "media_lc",
    "matematica": "media_mt",
    "redacao": "media_redacao",
}

# Mesmo catálogo de alembic/versions/0002_catalogo_infraestrutura.py; a camada semântica confere o item
# contra gold.dim_item.
ITENS = {
    "biblioteca": "Biblioteca",
    "sala_leitura": "Sala de leitura",
    "lab_ciencias": "Laboratório de ciências",
    "lab_informatica": "Laboratório de informática",
    "quadra_esportes": "Quadra de esportes",
    "parque_infantil": "Parque infantil",
    "patio_coberto": "Pátio coberto",
    "refeitorio": "Refeitório",
    "cozinha": "Cozinha",
    "almoxarifado": "Almoxarifado",
    "agua_potavel": "Água potável",
    "energia_rede_publica": "Energia da rede pública",
    "esgoto_rede_publica": "Esgoto da rede pública",
    "internet": "Acesso à internet",
    "internet_alunos": "Internet disponível para alunos",
    "acessibilidade_rampas": "Rampas ou vias de acesso acessíveis",
    "banheiro_pne": "Banheiro adaptado para PNE",
}
TERMOS_ITEM = {
    "biblioteca": "biblioteca", "bibliotecas": "biblioteca",
    "sala de leitura": "sala_leitura", "salas de leitura": "sala_leitura",
    "laboratorio de ciencias": "lab_ciencias", "laboratorios de ciencias": "lab_ciencias",
    "lab de ciencias": "lab_ciencias",
    "laboratorio de informatica": "lab_informatica", "laboratorios de informatica": "lab_informatica",
    "lab de informatica": "lab_informatica",
    "quadra de esportes": "quadra_esportes", "quadra esportiva": "quadra_esportes",
    "quadra": "quadra_esportes", "quadras": "quadra_esportes",
    "parque infantil": "parque_infantil", "patio coberto": "patio_coberto",
    "refeitorio": "refeitorio", "cozinha": "cozinha", "almoxarifado": "almoxarifado",
    "agua potavel": "agua_potavel",
    "energia da rede publica": "energia_rede_publica", "energia eletrica": "energia_rede_publica",
    "energia": "energia_rede_publica",
    "esgoto da rede publica": "esgoto_rede_publica", "esgoto": "esgoto_rede_publica",
    "internet para alunos": "internet_alunos", "internet para os alunos": "internet_alunos",
    "internet dos alunos": "internet_alunos", "internet para estudantes": "internet_alunos",
    "acesso a internet": "internet", "internet": "internet",
    "rampas": "acessibilidade_rampas", "rampa": "acessibilidade_rampas",
    "rampas de acesso": "acessibilidade_rampas",
    "banheiro adaptado": "banheiro_pne", "banheiro pne": "banheiro_pne",
    "banheiro acessivel": "banheiro_pne",
}

SITUACOES = {
    "existente": "o item existe",
    "inexistente": "o item não existe",
    "em_obra": "o item está em obra",
    "inutilizavel": "o item existe, mas não pode ser usado",
    "nao_informado": "a vistoria não informou o item",
}
