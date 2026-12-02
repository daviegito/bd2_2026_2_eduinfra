import os
import subprocess
import sys
from pathlib import Path

from dagster import (
    AssetExecutionContext,
    AssetSelection,
    Backoff,
    DefaultScheduleStatus,
    Definitions,
    Failure,
    MonthlyPartitionsDefinition,
    RetryPolicy,
    ScheduleDefinition,
    asset,
    define_asset_job,
)

RETRY = RetryPolicy(max_retries=3, delay=30, backoff=Backoff.EXPONENTIAL)

JANELAS_MENSAIS = MonthlyPartitionsDefinition(start_date="2024-01-01")
RAIZ = Path(__file__).resolve().parents[2]
TRANSFORMACAO = RAIZ / "transformacao" / "scripts" / "executar.py"


def _executar(comando: list[str], descricao: str) -> None:
    ambiente = {"PGCONNECT_TIMEOUT": "15", **os.environ}
    resultado = subprocess.run(comando, env=ambiente, cwd=RAIZ)
    if resultado.returncode != 0:
        raise Failure(f"{descricao} saiu com código {resultado.returncode}")


def rodar(*argumentos: str) -> None:
    _executar([sys.executable, "-m", "eduinfra.cli", *argumentos], f"eduinfra {' '.join(argumentos)}")


@asset(retry_policy=RETRY)
def ingerir() -> None:
    # O esquema é migrado pelo serviço de carga (que mantém DATABASE_URL_ADMIN).
    rodar("ingerir")


@asset(deps=[ingerir], retry_policy=RETRY)
def publicar_analitica() -> None:
    rodar("publicar-analitica")


@asset(group_name="ingestao", retry_policy=RETRY)
def preparar_slot_cdc() -> str:
    # O slot é criado com eduinfra_cdc; carga/orquestrador não têm REPLICATION.
    rodar("preparar-slot-cdc")
    return "slot lógico do CDC pronto"


@asset(deps=[ingerir, preparar_slot_cdc], retry_policy=RETRY)
def publicar_linha_de_base() -> None:
    # Carga inicial da fonte de eventos da Gold (ADR 0008). Quando a tabela já existe, não faz nada.
    rodar("publicar-analitico")


@asset(deps=[publicar_linha_de_base], retry_policy=RETRY)
def processar_janelas() -> None:
    rodar("processar-janelas")

@asset(deps=[processar_janelas], retry_policy=RETRY)
def construir_gold() -> None:
    # O script usa DATABASE_URL (orquestrador, para ingerir o ENEM) e
    # DATABASE_URL_TRANSFORMACAO (dbt, dono da Gold e das entradas).
    _executar([sys.executable, str(TRANSFORMACAO)], "transformação dbt")


@asset(deps=[construir_gold], retry_policy=RETRY)
def publicar_metricas() -> None:
    rodar("publicar-metricas")


# A auditoria do #63 só rodava dentro do construir-gold, que o pipeline não chama mais.
# Sem retry: uma verificação que falha aponta defeito na Gold, e repetir não corrige.
# A completude das definições de métricas (#82) roda no mesmo asset.
@asset(deps=[publicar_metricas])
def testar_gold() -> None:
    rodar("auditar-gold")
    _executar([sys.executable, "-m", "unittest", "tests.test_metricas"], "definições de métricas")


@asset(deps=[construir_gold])
def medir_frescor() -> None:
    rodar("medir-frescor")


@asset(deps=[testar_gold], retry_policy=RETRY)
def publicar_fila_vistoria() -> None:
    rodar("publicar-fila-vistoria")


@asset(partitions_def=JANELAS_MENSAIS, retry_policy=RETRY)
def reprocessar_janela(context: AssetExecutionContext) -> None:
    rodar("reprocessar-janela", "--mes", context.partition_key[:7])


ETAPAS_DO_PIPELINE = [
    ingerir,
    preparar_slot_cdc,
    publicar_analitica,
    publicar_linha_de_base,
    processar_janelas,
    construir_gold,
    publicar_metricas,
    testar_gold,
    medir_frescor,
    publicar_fila_vistoria,
]

pipeline = define_asset_job("pipeline", selection=AssetSelection.assets(*ETAPAS_DO_PIPELINE))

agenda = ScheduleDefinition(
    job=pipeline,
    cron_schedule=os.environ.get("AGENDA_ORQUESTRADOR", "0 3 * * *"),
    execution_timezone="America/Sao_Paulo",
    default_status=DefaultScheduleStatus.RUNNING,
)

defs = Definitions(
    assets=[*ETAPAS_DO_PIPELINE, reprocessar_janela],
    jobs=[pipeline],
    schedules=[agenda],
)
