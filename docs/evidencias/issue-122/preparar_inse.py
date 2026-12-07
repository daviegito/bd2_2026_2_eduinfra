import csv
import sys

import openpyxl

COLUNAS = ("ID_ESCOLA", "TP_TIPO_REDE", "TP_LOCALIZACAO", "QTD_ALUNOS_INSE", "MEDIA_INSE", "INSE_CLASSIFICACAO")


def exportar(planilha: str, destino: str) -> int:
    linhas = openpyxl.load_workbook(planilha, read_only=True).worksheets[0].iter_rows(values_only=True)
    posicao = {nome: indice for indice, nome in enumerate(next(linhas))}
    escolas = 0
    with open(destino, "w", newline="", encoding="utf-8") as saida:
        escritor = csv.writer(saida)
        for linha in linhas:
            if linha[posicao["ID_ESCOLA"]] is None:
                continue
            valores = [linha[posicao[nome]] for nome in COLUNAS]
            valores[-1] = (valores[-1] or "").replace("Nível", "").strip()
            escritor.writerow(valores)
            escolas += 1
    return escolas


if __name__ == "__main__":
    print(exportar(sys.argv[1], sys.argv[2]))
