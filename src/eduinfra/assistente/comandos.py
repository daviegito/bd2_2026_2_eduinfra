"""Comando do assistente registrado na CLI."""

import argparse
import json
import os

from eduinfra import assistente
from eduinfra.assistente.modelo import ModeloClaude, credencial_configurada
from eduinfra.nucleo.configuracao import Configuracao
from eduinfra.semantica import carregar_definicoes

CODIGOS_DE_SAIDA = {"resposta": 0, "erro": 1, "recusa": 3, "esclarecimento": 4}


def perguntar(opcoes: argparse.Namespace, configuracao: Configuracao) -> int:
    # Mesmo papel de leitura do consultar-metrica: o assistente não precisa de mais acesso que ele.
    dsn = configuracao.dsn_analise or os.environ.get("DATABASE_URL_ANALISE") or configuracao.dsn
    definicoes = carregar_definicoes()
    usar_modelo = credencial_configurada() and not opcoes.sem_modelo
    modelo = ModeloClaude(definicoes) if usar_modelo else None
    resposta = assistente.perguntar(opcoes.pergunta, dsn, modelo=modelo, definicoes=definicoes)
    print(json.dumps(resposta.como_dict(), ensure_ascii=False) if opcoes.json else resposta.texto)
    return CODIGOS_DE_SAIDA[resposta.tipo]


COMANDOS = {
    "perguntar": perguntar,
}
