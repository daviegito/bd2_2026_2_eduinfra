"""Fila de priorização de vistorias, destino do ETL reverso

Revision ID: 0011
Revises: 0010
Create Date: 2026-12-01
"""

from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None

TECNICOS = "eduinfra_tecnico_df, eduinfra_tecnico_sp"

CRIACAO = [
    """
    create table public.lote_priorizacao_vistoria (
        id bigint generated always as identity primary key,
        metrica text not null,
        versao_metrica text not null,
        status_metrica text not null,
        impressao text not null,
        calculado_em timestamptz not null,
        ultima_vistoria_na_gold bigint not null,
        publicado_em timestamptz not null default now(),
        escolas integer not null,
        constraint lote_priorizacao_escolas_nao_negativas check (escolas >= 0)
    )
    """,
    "comment on table public.lote_priorizacao_vistoria is 'Recibo de cada publicação do ETL reverso, com regra, versão e impressão SHA-256 da regra e das linhas.'",
    "comment on column public.lote_priorizacao_vistoria.calculado_em is 'Quando a Gold foi lida.'",
    "comment on column public.lote_priorizacao_vistoria.ultima_vistoria_na_gold is 'Maior vistoria.id presente na Gold lida. Vistoria presencial posterior a ela tira a escola das próximas.'",
    "comment on column public.lote_priorizacao_vistoria.impressao is 'Se for igual à do lote vigente, a publicação não grava nada.'",
    """
    create table public.fila_priorizacao_vistoria (
        lote_id bigint not null references public.lote_priorizacao_vistoria (id) on delete cascade,
        co_entidade integer not null references public.escola (co_entidade),
        sg_uf char(2) not null,
        rede text not null,
        posicao_na_uf integer not null,
        media_geral double precision not null,
        percentil double precision not null,
        primary key (lote_id, co_entidade),
        constraint fila_priorizacao_posicao_unica unique (lote_id, sg_uf, posicao_na_uf),
        constraint fila_priorizacao_posicao_positiva check (posicao_na_uf > 0),
        constraint fila_priorizacao_rede_publica check (rede in ('federal', 'estadual', 'municipal'))
    )
    """,
    "comment on table public.fila_priorizacao_vistoria is 'Escolas públicas a vistoriar primeiro, por UF, segundo metricas/prioridade_vistoria.yml. Escrita só pelo ETL reverso.'",
    """
    create view public.fila_priorizacao_vigente as
    select f.co_entidade, e.no_entidade, m.no_municipio, f.sg_uf, f.rede, f.posicao_na_uf, f.media_geral, f.percentil,
           l.id as lote_id, l.versao_metrica, l.status_metrica, l.calculado_em, l.publicado_em,
           exists (
               select 1 from public.vistoria v
               where v.co_entidade = f.co_entidade
                 and v.origem = 'vistoria_presencial'
                 and v.id > l.ultima_vistoria_na_gold
           ) as vistoriada
    from public.fila_priorizacao_vistoria f
    join public.lote_priorizacao_vistoria l on l.id = f.lote_id
    join public.escola e on e.co_entidade = f.co_entidade
    join public.municipio m on m.co_municipio = e.co_municipio
    where l.id = (select max(id) from public.lote_priorizacao_vistoria)
    """,
    "comment on view public.fila_priorizacao_vigente is 'Fila do último lote, de todas as UFs, lida pela coordenação.'",
    """
    create view public.fila_priorizacao_uf with (security_barrier) as
    select * from public.fila_priorizacao_vigente
    where sg_uf = public.uf_do_papel(current_user)
    """,
    "comment on view public.fila_priorizacao_uf is 'Fila do último lote na UF do papel conectado, lida pelo técnico.'",
    "grant select on public.lote_priorizacao_vistoria, public.fila_priorizacao_vistoria to eduinfra_carga",
    "alter view public.fila_priorizacao_vigente owner to eduinfra_carga",
    "alter view public.fila_priorizacao_uf owner to eduinfra_carga",
    "grant select, insert on public.lote_priorizacao_vistoria to eduinfra_orquestrador",
    "grant insert on public.fila_priorizacao_vistoria to eduinfra_orquestrador",
    f"grant select on public.lote_priorizacao_vistoria, public.fila_priorizacao_uf to {TECNICOS}",
]

REMOCAO = [
    "drop view public.fila_priorizacao_uf",
    "drop view public.fila_priorizacao_vigente",
    "drop table public.fila_priorizacao_vistoria",
    "drop table public.lote_priorizacao_vistoria",
]


def upgrade() -> None:
    for comando in CRIACAO:
        op.execute(comando)


def downgrade() -> None:
    for comando in REMOCAO:
        op.execute(comando)
